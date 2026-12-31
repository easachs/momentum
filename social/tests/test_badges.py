"""Winning badges and showing trophies.

Badges are won by saving things, so these tests save things and look at what was won. That also
proves that `social/signals.py` is connected.
"""

from datetime import timedelta

import pytest
from django.utils import timezone

from applications.tests.factories import ApplicationFactory, ContactFactory
from core.icons import ICONS
from habits.tests.factories import HabitFactory
from social.badges import TROPHIES, award_all_badges, earned_trophies, trophy_shelf
from social.models import Badge

from .factories import FriendshipFactory

pytestmark = pytest.mark.django_db


def badges(user):
    return set(user.badges.values_list("badge_type", flat=True))


def test_nothing_done_nothing_won(user):
    award_all_badges(user)
    assert badges(user) == set()


class TestHabitBadges:
    @pytest.mark.parametrize(
        ("completions", "expected"),
        [
            (9, set()),
            (10, {"completions_10"}),
            (50, {"completions_10", "completions_50"}),
            (100, {"completions_10", "completions_50", "completions_100"}),
        ],
    )
    def test_completions(self, user, completions, expected):
        HabitFactory(user=user, done=range(1, completions * 2, 2))  # every other day: no streak
        assert badges(user) == expected

    def test_completions_add_up_across_habits(self, user):
        HabitFactory.create_batch(2, user=user, done=range(1, 11, 2))
        assert badges(user) == {"completions_10"}

    @pytest.mark.parametrize("category", ["health", "learning", "productivity"])
    def test_streaks(self, user, category):
        HabitFactory(user=user, category=category, done=range(30))
        assert {f"{category}_7_day", f"{category}_30_day"} <= badges(user)

    def test_six_days_is_not_enough(self, user):
        HabitFactory(user=user, done=range(6))
        assert badges(user) == set()

    def test_weekly_habits_do_not_win_day_streaks(self, user):
        HabitFactory(user=user, frequency="weekly", done=range(0, 7 * 8, 7))
        assert badges(user) == set()

    def test_checking_off_the_seventh_day_wins(self, auth_client, user):
        habit = HabitFactory(user=user, done=range(1, 7))
        assert badges(user) == set()
        auth_client.post(f"/habits/{habit.pk}/toggle/")
        assert badges(user) == {"health_7_day"}


class TestApplicationBadges:
    def test_five_applications(self, user):
        ApplicationFactory.create_batch(4, user=user, status="interviewing")
        assert badges(user) == set()
        ApplicationFactory(user=user, status="interviewing")
        assert badges(user) == {"applications_5"}

    def test_five_submitted(self, user):
        ApplicationFactory.create_batch(5, user=user, status="applied")
        assert badges(user) == {"applications_5", "applied_5"}

    def test_offer(self, user):
        application = ApplicationFactory(user=user, status="interviewing")
        application.status = "offered"
        application.save()
        assert badges(user) == {"job_offered"}

    def test_contact(self, user):
        ContactFactory(user=user)
        assert badges(user) == {"first_contact"}

    @pytest.mark.parametrize(("days", "won"), [(-1, True), (0, False), (1, False)])
    def test_wishlist_past_its_due_date(self, user, days, won):
        due = timezone.localdate() + timedelta(days=days)
        ApplicationFactory(user=user, status="wishlist", due=due)
        assert ("wishlist_expired" in badges(user)) is won

    def test_wishlist_expiring_by_itself_is_noticed_on_the_dashboard(self, auth_client, user):
        application = ApplicationFactory(user=user, status="wishlist", due=None)
        # update() skips signals, as does a due date simply going by.
        yesterday = timezone.localdate() - timedelta(days=1)
        user.applications.filter(pk=application.pk).update(due=yesterday)
        assert badges(user) == set()
        auth_client.get(f"/{user.username}/")
        assert badges(user) == {"wishlist_expired"}


def test_both_people_win_the_friend_badge(user, other_user):
    friendship = FriendshipFactory(sender=user, receiver=other_user)
    assert badges(user) == badges(other_user) == set()
    friendship.accept()
    assert badges(user) == badges(other_user) == {"first_friend"}


class TestPermanence:
    def test_awarding_twice_changes_nothing(self, user):
        ContactFactory(user=user)
        award_all_badges(user)
        award_all_badges(user)
        assert user.badges.count() == 1

    def test_deleting_the_habit_keeps_the_badges(self, user):
        HabitFactory(user=user, done=range(7)).delete()
        award_all_badges(user)
        assert badges(user) == {"health_7_day"}


class TestTrophies:
    def test_every_badge_belongs_to_exactly_one_trophy(self):
        assert sorted(badge for trophy in TROPHIES for badge in trophy.badges) == sorted(Badge.Type)

    def test_every_icon_exists(self):
        assert {trophy.icon for trophy in TROPHIES} <= set(ICONS)

    def test_shelf_shows_the_best_badge_of_each_family(self, user):
        HabitFactory(user=user, done=range(30))
        shelf = {trophy.label: badge for trophy, badge in trophy_shelf(user)}
        assert len(shelf) == len(TROPHIES)
        assert shelf["Health Streak"] == "health_30_day"
        assert shelf["Completions"] == "completions_10"
        assert shelf["Learning Streak"] is None
        assert [badge for _, badge in earned_trophies(user)] == ["health_30_day", "completions_10"]

    def test_dashboard_names_what_is_earned_and_what_is_not(self, auth_client, user):
        HabitFactory(user=user, done=range(7))
        html = auth_client.get(f"/{user.username}/").content.decode()
        assert "Your Achievements" in html
        assert "7 Day Health Streak" in html
        assert "bg-green-100" in html  # earned, so in colour
        assert "Learning Streak" in html
        assert "bg-blue-100" not in html

    def test_leaderboard_shows_all_earned_trophies(self, auth_client, user):
        HabitFactory(user=user, done=range(7))
        ContactFactory(user=user)
        html = auth_client.get("/leaderboard/").content.decode()
        assert "7 Day Health Streak" in html
        assert "First Contact Added" in html
