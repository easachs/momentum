"""Statistics over a group of habits, used by the dashboard and the leaderboard.

Statistics about a single habit are methods on `Habit`. These functions add them up. Pass habits that
were fetched with `.prefetch_related("completions")`.
"""

from .models import Habit, percentage


def summarize(habits):
    """Totals for any group of habits, including none at all."""
    habits = list(habits)
    completed = sum(habit.completed_count() for habit in habits)
    possible = sum(habit.possible_count() for habit in habits)
    return {
        "total_habits": len(habits),
        "completed": completed,
        "possible": possible,
        "completion_rate": percentage(completed, possible),
        "this_week": sum(habit.completions_this_week() for habit in habits),
        "best_streak": max((habit.current_streak() for habit in habits), default=0),
    }


def summarize_by_category(habits):
    """One summary, plus a `label`, for each category that has any habits."""
    habits = list(habits)
    return [
        {"label": label} | summarize(in_category)
        for category, label in Habit.Category.choices
        if (in_category := [habit for habit in habits if habit.category == category])
    ]
