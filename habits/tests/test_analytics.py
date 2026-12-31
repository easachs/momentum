from datetime import datetime, timedelta

import pytest
from django.utils import timezone
from freezegun import freeze_time

from habits.analytics import summarize, summarize_by_category
from habits.models import Habit

from .factories import HabitFactory

NOW = timezone.make_aware(datetime(2025, 1, 15, 12))  # a Wednesday


@pytest.fixture
def habits(user):
    """Four daily habits and a weekly one, all created yesterday and variously completed."""
    with freeze_time(NOW):
        yesterday = NOW - timedelta(days=1)
        for done in ([0, 1], [0, 1], [0], []):
            HabitFactory(user=user, created_at=yesterday, done=done)
        HabitFactory(
            user=user, created_at=yesterday, done=[0], frequency="weekly", category="learning"
        )
        yield user.habits.prefetch_related("completions")


def test_summarize(habits):
    assert summarize(habits) == {
        "total_habits": 5,
        "completed": 6,
        "possible": 9,  # four daily habits for two days, and one week
        "completion_rate": 66.7,
        "this_week": 6,
        "best_streak": 2,
    }


def test_summarize_nothing(db):
    summary = summarize(Habit.objects.none())
    assert (summary["total_habits"], summary["completion_rate"], summary["best_streak"]) == (
        0,
        0,
        0,
    )


def test_summarize_by_category_skips_unused_categories(habits):
    health, learning = summarize_by_category(habits)
    assert (health["label"], health["completed"], health["possible"]) == ("Health", 5, 8)
    assert (learning["label"], learning["completed"], learning["possible"]) == ("Learning", 1, 1)


def test_query_count_does_not_grow_with_habits(habits, django_assert_num_queries):
    with django_assert_num_queries(2):  # habits, then all of their completions
        summarize(habits)
