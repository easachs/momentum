"""How badges are won, and how they are put on show.

A *badge* is a single achievement stored in the database ("7 Day Health Streak"). A *trophy* is what
people see: a family of badges sharing one spot on the shelf, which displays the best one earned so
far, or a grey outline until there is one.

To add a badge:
  1. add it to `Badge.Type` in models.py, and run `makemigrations`
  2. award it in one of the `award_..._badges` functions below
  3. add it to a trophy in TROPHIES
"""

from dataclasses import dataclass

from django.db.models import Count, Q
from django.utils import timezone

from applications.models import Application
from habits.models import Habit, HabitCompletion

from .models import Badge, Friendship

# --- Winning badges -------------------------------------------------------------------------------
#
# Each function looks at the user's data and awards whatever has been earned. They are safe to call
# at any time and as often as you like: a badge is given at most once and never taken away.
# `signals.py` calls them when something relevant is saved.

COMPLETION_BADGES = {
    10: Badge.Type.COMPLETIONS_10,
    50: Badge.Type.COMPLETIONS_50,
    100: Badge.Type.COMPLETIONS_100,
}

STREAK_BADGES = {
    Habit.Category.HEALTH: {7: Badge.Type.HEALTH_7_DAY, 30: Badge.Type.HEALTH_30_DAY},
    Habit.Category.LEARNING: {7: Badge.Type.LEARNING_7_DAY, 30: Badge.Type.LEARNING_30_DAY},
    Habit.Category.PRODUCTIVITY: {
        7: Badge.Type.PRODUCTIVITY_7_DAY,
        30: Badge.Type.PRODUCTIVITY_30_DAY,
    },
}


def award_all_badges(user):
    """Check everything. Also catches badges that are earned by time passing, not by saving."""
    award_habit_badges(user)
    award_application_badges(user)
    award_contact_badges(user)
    award_friend_badges(user)


def award_habit_badges(user):
    """For the number of completions, and for streaks in daily habits."""
    completions = HabitCompletion.objects.filter(habit__user=user).count()
    earned = [badge for needed, badge in COMPLETION_BADGES.items() if completions >= needed]

    daily_habits = user.habits.filter(frequency=Habit.Frequency.DAILY)
    for habit in daily_habits.prefetch_related("completions"):
        streak = habit.current_streak()
        badges = STREAK_BADGES[habit.category]
        earned += [badge for needed, badge in badges.items() if streak >= needed]

    _award(user, earned)


def award_application_badges(user):
    """For the number of applications, an offer, and letting a wishlist item's due date go by."""
    Status = Application.Status
    counts = user.applications.aggregate(
        created=Count("pk"),
        applied=Count("pk", filter=Q(status=Status.APPLIED)),
        offered=Count("pk", filter=Q(status=Status.OFFERED)),
        expired=Count("pk", filter=Q(status=Status.WISHLIST, due__lt=timezone.localdate())),
    )
    rules = {
        Badge.Type.APPLICATIONS_5: counts["created"] >= 5,
        Badge.Type.APPLIED_5: counts["applied"] >= 5,
        Badge.Type.JOB_OFFERED: counts["offered"] >= 1,
        Badge.Type.WISHLIST_EXPIRED: counts["expired"] >= 1,
    }
    _award(user, [badge for badge, earned in rules.items() if earned])


def award_contact_badges(user):
    if user.contacts.exists():
        _award(user, [Badge.Type.FIRST_CONTACT])


def award_friend_badges(user):
    if Friendship.objects.involving(user).accepted().exists():
        _award(user, [Badge.Type.FIRST_FRIEND])


def _award(user, badge_types):
    """Give each badge unless the user has it already (the database skips duplicates)."""
    badges = [Badge(user=user, badge_type=badge_type) for badge_type in set(badge_types)]
    Badge.objects.bulk_create(badges, ignore_conflicts=True)


# --- Showing trophies -----------------------------------------------------------------------------


@dataclass(frozen=True)
class Trophy:
    """A spot on the trophy shelf."""

    label: str  # shown until the first badge is earned
    icon: str  # a name from core/icons.py
    # Tailwind classes once earned. Write them out in full: Tailwind reads this file to find them.
    background: str
    text: str
    badges: tuple  # the badges that count towards it, best first


TROPHIES = [
    Trophy(
        label="Health Streak",
        icon="heart",
        background="bg-green-100",
        text="text-green-600",
        badges=(Badge.Type.HEALTH_30_DAY, Badge.Type.HEALTH_7_DAY),
    ),
    Trophy(
        label="Learning Streak",
        icon="book",
        background="bg-blue-100",
        text="text-blue-600",
        badges=(Badge.Type.LEARNING_30_DAY, Badge.Type.LEARNING_7_DAY),
    ),
    Trophy(
        label="Productivity Streak",
        icon="clipboard",
        background="bg-purple-100",
        text="text-purple-600",
        badges=(Badge.Type.PRODUCTIVITY_30_DAY, Badge.Type.PRODUCTIVITY_7_DAY),
    ),
    Trophy(
        label="Made a Friend",
        icon="users",
        background="bg-yellow-100",
        text="text-yellow-600",
        badges=(Badge.Type.FIRST_FRIEND,),
    ),
    Trophy(
        label="Completions",
        icon="badge-check",
        background="bg-red-100",
        text="text-red-600",
        badges=(
            Badge.Type.COMPLETIONS_100,
            Badge.Type.COMPLETIONS_50,
            Badge.Type.COMPLETIONS_10,
        ),
    ),
    Trophy(
        label="5 Apps Created",
        icon="document",
        background="bg-indigo-100",
        text="text-indigo-600",
        badges=(Badge.Type.APPLICATIONS_5,),
    ),
    Trophy(
        label="5 Apps Submitted",
        icon="clipboard-check",
        background="bg-teal-100",
        text="text-teal-600",
        badges=(Badge.Type.APPLIED_5,),
    ),
    Trophy(
        label="Job Offer Received",
        icon="gift",
        background="bg-pink-100",
        text="text-pink-600",
        badges=(Badge.Type.JOB_OFFERED,),
    ),
    Trophy(
        label="First Contact Added",
        icon="user",
        background="bg-orange-100",
        text="text-orange-600",
        badges=(Badge.Type.FIRST_CONTACT,),
    ),
    Trophy(
        label="Wishlist Item Expired",
        icon="bookmark",
        background="bg-violet-100",
        text="text-violet-600",
        badges=(Badge.Type.WISHLIST_EXPIRED,),
    ),
]


def trophy_shelf(user):
    """`[(trophy, best badge earned or None), ...]`, with every trophy in its usual place.

    When calling this for many users, fetch them with `.prefetch_related("badges")`.
    """
    earned = {badge.badge_type for badge in user.badges.all()}
    return [
        (trophy, next((badge for badge in trophy.badges if badge in earned), None))
        for trophy in TROPHIES
    ]


def earned_trophies(user):
    """The same, without the empty spots."""
    return [(trophy, badge) for trophy, badge in trophy_shelf(user) if badge]
