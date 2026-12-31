"""The habit pages. Who may see them is covered by core/tests/test_access_control.py."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from .factories import HabitFactory

LIST_URL = reverse("habits:habit_list")
HABIT_DATA = {"name": "Read Books", "frequency": "daily", "category": "learning"}


def toggle_url(habit):
    return reverse("habits:toggle_completion", args=[habit.pk])


class TestList:
    def test_groups_habits_by_category(self, auth_client, user):
        run = HabitFactory(user=user, category="health")
        read = HabitFactory(user=user, category="learning")
        groups = auth_client.get(LIST_URL).context["habits_by_category"]
        assert groups == [("Health", [run]), ("Learning", [read])]

    def test_empty(self, auth_client):
        assert "No habits yet." in auth_client.get(LIST_URL).content.decode()

    def test_filters_combine(self, auth_client, user):
        HabitFactory(user=user, name="Daily run", category="health", frequency="daily")
        HabitFactory(user=user, name="Weekly swim", category="health", frequency="weekly")
        HabitFactory(user=user, name="Weekly review", category="learning", frequency="weekly")
        response = auth_client.get(LIST_URL, {"category": "health", "frequency": "weekly"})
        assert [habit.name for habit in response.context["habits"]] == ["Weekly swim"]
        # Clearing one filter keeps the other.
        assert 'href="?frequency=weekly"' in response.content.decode()

    def test_offers_only_filters_that_would_find_something(self, auth_client, user):
        HabitFactory(user=user, category="health")
        context = auth_client.get(LIST_URL).context
        assert context["category_choices"] == [("health", "Health")]
        assert "Filter by Frequency" not in auth_client.get(LIST_URL).content.decode()

    def test_reminder_counts_what_is_left_to_do(self, auth_client, user):
        HabitFactory(user=user, frequency="daily", done=[0])
        HabitFactory.create_batch(2, user=user, frequency="daily", done=[1])
        HabitFactory(user=user, frequency="weekly")
        html = " ".join(auth_client.get(LIST_URL).content.decode().split())
        assert "You have 2 incomplete daily habits and 1 incomplete weekly habit" in html

    def test_no_reminder_when_everything_is_done(self, auth_client, user):
        HabitFactory(user=user, done=[0])
        assert "incomplete" not in auth_client.get(LIST_URL).content.decode()

    def test_shows_streaks(self, auth_client, user):
        HabitFactory(user=user, done=[0])
        HabitFactory(user=user, done=[0, 1, 2])
        html = auth_client.get(LIST_URL).content.decode()
        assert "Streak: 1 day<" in html
        assert "Streak: 3 days<" in html

    def test_query_count_does_not_grow_with_habits(
        self, auth_client, user, django_assert_max_num_queries
    ):
        HabitFactory.create_batch(15, user=user, done=[0, 1, 2])
        with django_assert_max_num_queries(6):
            auth_client.get(LIST_URL)


class TestDetail:
    def test_shows_statistics(self, auth_client, user):
        five_days_ago = timezone.now() - timedelta(days=5)
        habit = HabitFactory(user=user, created_at=five_days_ago, done=[0, 1, 2])
        html = auth_client.get(habit.get_absolute_url()).content.decode()
        assert "Total Completions: 3/6" in html
        assert "Completion Rate: 50.0%" in html
        assert "Current Streak: 3 days" in html

    @pytest.mark.parametrize(
        ("frequency", "age_in_days", "offered"),
        [("daily", 1, True), ("daily", 0, False), ("weekly", 30, False)],
    )
    def test_yesterday_button(self, auth_client, user, frequency, age_in_days, offered):
        created = timezone.now() - timedelta(days=age_in_days)
        habit = HabitFactory(user=user, frequency=frequency, created_at=created)
        html = auth_client.get(habit.get_absolute_url()).content.decode()
        assert ("Done yesterday" in html) is offered


class TestSaving:
    def test_create(self, auth_client, user):
        response = auth_client.post(reverse("habits:habit_create"), HABIT_DATA)
        assert response.url == LIST_URL
        assert user.habits.get().name == "Read Books"

    def test_update_returns_to_the_habit(self, auth_client, user):
        habit = HabitFactory(user=user)
        response = auth_client.post(reverse("habits:habit_update", args=[habit.pk]), HABIT_DATA)
        assert response.url == habit.get_absolute_url()
        habit.refresh_from_db()
        assert habit.name == "Read Books"

    @pytest.mark.parametrize("name", ["", "Ab", "Taken"])
    def test_invalid_names_show_the_form_again(self, auth_client, user, name):
        HabitFactory(user=user, name="Taken")
        response = auth_client.post(reverse("habits:habit_create"), HABIT_DATA | {"name": name})
        assert response.status_code == 200
        assert response.context["form"].errors
        assert user.habits.count() == 1

    def test_a_duplicate_name_is_explained(self, auth_client, user):
        HabitFactory(user=user, name="Read Books")
        response = auth_client.post(reverse("habits:habit_create"), HABIT_DATA)
        assert "You already have a habit with this name." in response.content.decode()

    def test_delete(self, auth_client, user):
        habit = HabitFactory(user=user)
        assert auth_client.post(reverse("habits:habit_delete", args=[habit.pk])).url == LIST_URL
        assert not user.habits.exists()


class TestToggle:
    def test_today_by_default(self, auth_client, user):
        habit = HabitFactory(user=user)
        assert auth_client.post(toggle_url(habit)).url == habit.get_absolute_url()
        assert habit.is_completed()
        auth_client.post(toggle_url(habit))
        assert not habit.is_completed()

    def test_given_date(self, auth_client, user):
        habit = HabitFactory(user=user)
        yesterday = timezone.localdate() - timedelta(days=1)
        auth_client.post(toggle_url(habit), {"date": yesterday.isoformat()})
        assert habit.is_completed(yesterday)
        assert not habit.is_completed()

    def test_rejects_nonsense_and_the_future(self, auth_client, user):
        habit = HabitFactory(user=user)
        tomorrow = timezone.localdate() + timedelta(days=1)
        for date in ["soon", tomorrow.isoformat()]:
            assert auth_client.post(toggle_url(habit), {"date": date}).status_code == 400
        assert not habit.completions.exists()

    def test_returns_to_the_page_you_were_on(self, auth_client, user):
        habit = HabitFactory(user=user)
        previous = "http://testserver/habits/?category=health"
        assert auth_client.post(toggle_url(habit), headers={"referer": previous}).url == previous

    def test_does_not_redirect_to_other_sites(self, auth_client, user):
        habit = HabitFactory(user=user)
        response = auth_client.post(toggle_url(habit), headers={"referer": "https://evil.example"})
        assert response.url == habit.get_absolute_url()

    def test_is_post_only(self, auth_client, user):
        assert auth_client.get(toggle_url(HabitFactory(user=user))).status_code == 405
