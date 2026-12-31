"""The dashboard: what it shows, and to whom."""

from datetime import datetime, timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from freezegun import freeze_time

from applications.tests.factories import ApplicationFactory
from habits.tests.factories import AIHabitSummaryFactory, HabitFactory
from social.models import Friendship

NOW = timezone.make_aware(datetime(2025, 1, 15, 12))  # a Wednesday


def dashboard_url(user):
    return reverse("social:dashboard", args=[user.username])


def page(client, user):
    response = client.get(dashboard_url(user))
    assert response.status_code == 200
    return response.content.decode()


class TestPrivacy:
    def test_requires_login(self, client, user):
        assert client.get(dashboard_url(user)).url.startswith("/accounts/login/")

    def test_your_own(self, auth_client, user):
        html = page(auth_client, user)
        assert "Your Habit Analytics" in html
        assert "Get Insights" in html

    @pytest.mark.parametrize("status", [None, "pending", "declined"])
    def test_hidden_from_everybody_who_is_not_a_friend(self, auth_client, user, other_user, status):
        if status:
            Friendship.objects.create(sender=user, receiver=other_user, status=status)
        response = auth_client.get(dashboard_url(other_user))
        assert "Analytics" not in response.content.decode()
        # Not merely hidden by the template: the data is never fetched.
        assert "habit_summary" not in response.context

    @pytest.mark.parametrize("they_asked", [True, False])
    def test_shown_to_friends(self, auth_client, user, other_user, they_asked):
        sender, receiver = (other_user, user) if they_asked else (user, other_user)
        Friendship.objects.create(sender=sender, receiver=receiver, status="accepted")
        html = page(auth_client, other_user)
        # (An apostrophe is escaped in HTML.)
        assert "blair&#x27;s Habit Analytics" in html
        assert "blair&#x27;s Application Analytics" in html
        assert "Get Insights" not in html

    def test_unknown_user(self, auth_client):
        assert auth_client.get("/nobody/").status_code == 404


class TestContent:
    @freeze_time(NOW)
    def test_habit_statistics(self, auth_client, user):
        HabitFactory(user=user, created_at=NOW - timedelta(days=3), done=[0, 1, 2])
        html = page(auth_client, user)
        assert "75.0%" in html
        assert "3/4" in html

    def test_streak_means_consecutive_days(self, auth_client, user):
        """It used to count every completion there had ever been."""
        HabitFactory(user=user, done=[0, 1, 5, 6, 7])
        context = auth_client.get(dashboard_url(user)).context
        assert context["habit_summary"]["best_streak"] == 2

    def test_application_statistics(self, auth_client, user):
        ApplicationFactory(user=user, status="offered")
        context = auth_client.get(dashboard_url(user)).context
        assert context["application_summary"] == {"total": 1, "week": 1, "offers": 1}

    def test_shows_the_newest_ai_summary(self, auth_client, user):
        AIHabitSummaryFactory(user=user, content="Old news")
        AIHabitSummaryFactory(user=user, content="You are **great**")
        html = page(auth_client, user)
        assert "You are <strong>great</strong>" in html
        assert "Old news" not in html

    def test_query_count_does_not_grow_with_habits(
        self, auth_client, user, django_assert_max_num_queries
    ):
        HabitFactory.create_batch(20, user=user, done=[0, 1, 2])
        with django_assert_max_num_queries(30):
            auth_client.get(dashboard_url(user))
