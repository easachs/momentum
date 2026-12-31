"""Streaks and completion rates.

"Today" is Wednesday 15 January 2025 throughout, so this week began on Monday the 13th (2 days ago) and
last week was the 6th to the 12th (9 to 3 days ago).
"""

from datetime import date, datetime, timedelta

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.utils import timezone
from freezegun import freeze_time

from habits.models import Habit

from .factories import HabitFactory

pytestmark = pytest.mark.django_db

DAILY = Habit.Frequency.DAILY
WEEKLY = Habit.Frequency.WEEKLY
TODAY = date(2025, 1, 15)


def local(*args):
    """A datetime on the clock in Denver."""
    return timezone.make_aware(datetime(*args))


@pytest.fixture(autouse=True)
def wednesday():
    with freeze_time(local(2025, 1, 15, 12)):
        yield


@pytest.mark.parametrize(
    ("frequency", "done", "expected"),
    [
        (DAILY, [], 0),
        (DAILY, [0], 1),
        (DAILY, [0, 1, 2], 3),
        (DAILY, [0, 1, 3, 4], 2),  # a missed day ends it
        (DAILY, [1, 2, 3], 0),  # not done yet today
        (WEEKLY, [], 0),
        (WEEKLY, [2], 1),  # Monday counts for the week
        (WEEKLY, [0, 3], 2),  # Sunday belongs to last week
        (WEEKLY, [0, 9, 10], 3),  # Monday last week, and the Sunday before that
        (WEEKLY, [0, 10], 1),  # nothing last week
        (WEEKLY, [3, 10], 0),  # not done yet this week
    ],
)
def test_current_streak(frequency, done, expected):
    assert HabitFactory(frequency=frequency, done=done).current_streak() == expected


@pytest.mark.parametrize(
    ("frequency", "done", "expected"),
    [
        (DAILY, [], 0),
        (DAILY, [5], 1),
        (DAILY, [0, 1, 10, 11, 12], 3),
        (WEEKLY, [0, 1, 2], 1),  # one week, however many days
        (WEEKLY, [0, 21, 28, 35], 3),
    ],
)
def test_longest_streak(frequency, done, expected):
    assert HabitFactory(frequency=frequency, done=done).longest_streak() == expected


def test_streak_costs_one_query_however_long_it_is(django_assert_num_queries):
    habit = HabitFactory(done=range(60))
    with django_assert_num_queries(1):
        assert habit.current_streak() == 60


class TestCompletionRate:
    @pytest.mark.parametrize(
        ("frequency", "created", "possible"),
        [
            (DAILY, local(2025, 1, 15, 9), 1),
            (DAILY, local(2025, 1, 10, 9), 6),
            # 8pm in Denver is already the next day in UTC. It must still count as the 14th.
            (DAILY, local(2025, 1, 14, 20), 2),
            (WEEKLY, local(2025, 1, 13, 9), 1),
            # Created on Sunday: that week could be completed, and so can this one.
            (WEEKLY, local(2025, 1, 12, 9), 2),
        ],
    )
    def test_possible_count(self, frequency, created, possible):
        assert HabitFactory(frequency=frequency, created_at=created).possible_count() == possible

    def test_rate(self):
        habit = HabitFactory(created_at=local(2025, 1, 10, 9), done=[0, 1, 2])
        assert (habit.completed_count(), habit.possible_count()) == (3, 6)
        assert habit.completion_rate() == 50.0

    def test_never_exceeds_100_percent(self):
        sunday = local(2025, 1, 12, 9)
        both_weeks = HabitFactory(frequency=WEEKLY, created_at=sunday, done=[0, 3])
        # Completions from when this was a daily habit, and from before it was created.
        was_daily = HabitFactory(frequency=WEEKLY, created_at=sunday, done=[0, 1, 2, 3, 30])
        assert both_weeks.completion_rate() == 100.0
        assert was_daily.completion_rate() == 100.0

    def test_completions_this_week(self):
        assert HabitFactory(done=[0, 1, 2, 3, 4]).completions_this_week() == 3


class TestToggle:
    def test_daily(self):
        habit = HabitFactory()
        assert habit.toggle_completion() is True
        assert habit.is_completed()
        assert habit.toggle_completion() is False
        assert not habit.is_completed()

    def test_another_day(self):
        habit = HabitFactory()
        yesterday = TODAY - timedelta(days=1)
        habit.toggle_completion(yesterday)
        assert habit.is_completed(yesterday)
        assert not habit.is_completed()

    def test_weekly_undoes_a_completion_from_any_day_this_week(self):
        habit = HabitFactory(frequency=WEEKLY, done=[2, 9])
        assert habit.is_completed()
        assert habit.toggle_completion() is False
        assert not habit.is_completed()
        assert habit.is_completed(TODAY - timedelta(days=7))  # last week is untouched

    def test_today_is_the_local_day(self):
        habit = HabitFactory()
        with freeze_time("2025-01-16 04:00"):  # UTC, which is still the evening of the 15th here
            habit.toggle_completion()
        assert habit.completions.get().completed_at == TODAY


class TestValidation:
    @pytest.mark.parametrize(
        ("field", "value"), [("name", "Ab"), ("frequency", "monthly"), ("category", "chores")]
    )
    def test_rejects_invalid_values(self, field, value):
        habit = HabitFactory()
        setattr(habit, field, value)
        with pytest.raises(ValidationError) as error:
            habit.full_clean()
        assert field in error.value.message_dict

    def test_description_is_optional(self):
        HabitFactory(description="").full_clean()
        HabitFactory(description=None).full_clean()

    def test_name_is_unique_per_user(self, user, other_user):
        HabitFactory(user=user, name="Exercise")
        HabitFactory(user=other_user, name="Exercise")
        with pytest.raises(IntegrityError):
            HabitFactory(user=user, name="Exercise")

    def test_one_completion_per_day(self):
        habit = HabitFactory(done=[0])
        with pytest.raises(IntegrityError):
            habit.completions.create(completed_at=TODAY)


def test_str():
    habit = HabitFactory(name="Exercise", done=[0])
    assert str(habit) == "Exercise"
    assert str(habit.completions.get()) == "Exercise completed on 2025-01-15"
