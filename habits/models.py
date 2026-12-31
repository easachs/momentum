"""Habits, the days they were completed, and saved AI insights.

The idea to grasp first is the *period*. A daily habit is meant to be done once per day and a weekly
habit once per week (Monday to Sunday), so a day or a week is that habit's period. Streaks, completion
rates and "is it done?" are all answered by looking at which periods contain a completion. That is why
hardly anything below needs to ask whether a habit is daily or weekly.

The calculations run in Python over `self.completions.all()`. When showing several habits, fetch them
with `.prefetch_related("completions")` so that this costs one query in total rather than one per habit.
"""

from datetime import timedelta

from django.conf import settings
from django.core.validators import MinLengthValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone


def percentage(completed, possible):
    """`completed` out of `possible`, as a percentage with one decimal."""
    return round(completed * 100 / possible, 1) if possible else 0.0


class Habit(models.Model):
    """Something to do every day or every week."""

    class Frequency(models.TextChoices):
        DAILY = "daily", "Daily"
        WEEKLY = "weekly", "Weekly"

    class Category(models.TextChoices):
        HEALTH = "health", "Health"
        PRODUCTIVITY = "productivity", "Productivity"
        LEARNING = "learning", "Learning"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="habits"
    )
    name = models.CharField(max_length=100, validators=[MinLengthValidator(3)])
    description = models.TextField(blank=True, null=True)
    frequency = models.CharField(max_length=10, choices=Frequency, default=Frequency.DAILY)
    category = models.CharField(max_length=20, choices=Category, default=Category.HEALTH)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "name"],
                name="unique_habit_name_per_user",
                violation_error_message="You already have a habit with this name.",
            )
        ]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("habits:habit_detail", args=[self.pk])

    # --- Periods ---------------------------------------------------------------------------------

    @property
    def is_weekly(self):
        return self.frequency == self.Frequency.WEEKLY

    @property
    def period_name(self):
        return "week" if self.is_weekly else "day"

    @property
    def current_period_label(self):
        return "this week" if self.is_weekly else "today"

    @property
    def period_length(self):
        return timedelta(days=7) if self.is_weekly else timedelta(days=1)

    def period_start(self, date):
        """The first day of the period containing `date`: that Monday, or for a daily habit itself."""
        return date - timedelta(days=date.weekday()) if self.is_weekly else date

    def completed_periods(self):
        """The set of periods with at least one completion, each identified by its first day."""
        return {self.period_start(completion.completed_at) for completion in self.completions.all()}

    # --- Checking off ----------------------------------------------------------------------------

    def is_completed(self, date=None):
        """Whether the habit is done for the day (or week) containing `date`, by default today."""
        return self.period_start(date or timezone.localdate()) in self.completed_periods()

    def toggle_completion(self, date=None):
        """Check the habit off, or undo that if it already was. Returns True if it is now done."""
        date = date or timezone.localdate()
        start = self.period_start(date)
        end = start + self.period_length
        in_period = self.completions.filter(completed_at__gte=start, completed_at__lt=end)
        undone, _ = in_period.delete()
        if undone:
            return False
        self.completions.get_or_create(completed_at=date)  # a double click must not be an error
        return True

    # --- Statistics ------------------------------------------------------------------------------

    def current_streak(self):
        """Consecutive completed periods up to and including the current one."""
        completed = self.completed_periods()
        period = self.period_start(timezone.localdate())
        streak = 0
        while period in completed:
            streak += 1
            period -= self.period_length
        return streak

    def longest_streak(self):
        """The most consecutive periods ever completed."""
        longest = current = 0
        previous = None
        for period in sorted(self.completed_periods()):
            follows_on = previous is not None and period - previous == self.period_length
            current = current + 1 if follows_on else 1
            longest = max(longest, current)
            previous = period
        return longest

    def possible_count(self):
        """How many periods there have been to complete, from the first one to the current one."""
        first = self.period_start(timezone.localdate(self.created_at))
        current = self.period_start(timezone.localdate())
        return max(1, (current - first) // self.period_length + 1)

    def completed_count(self):
        """How many of those were completed. Never more than `possible_count()`."""
        first = self.period_start(timezone.localdate(self.created_at))
        current = self.period_start(timezone.localdate())
        return sum(first <= period <= current for period in self.completed_periods())

    def completion_rate(self):
        """Completed periods as a percentage of possible ones, with one decimal."""
        return percentage(self.completed_count(), self.possible_count())

    def completions_this_week(self):
        """Days checked off since Monday."""
        today = timezone.localdate()
        monday = today - timedelta(days=today.weekday())
        return sum(monday <= done.completed_at <= today for done in self.completions.all())


class HabitCompletion(models.Model):
    """A day on which a habit was done. There is no row for a day it was not."""

    habit = models.ForeignKey(Habit, on_delete=models.CASCADE, related_name="completions")
    completed_at = models.DateField()

    class Meta:
        ordering = ["-completed_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["habit", "completed_at"], name="one_completion_per_habit_per_day"
            )
        ]

    def __str__(self):
        return f"{self.habit.name} completed on {self.completed_at}"


class AIHabitSummary(models.Model):
    """A Markdown pep talk written by a language model. The dashboard shows the newest one."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ai_summaries"
    )
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "AI habit summaries"

    def __str__(self):
        return f"Insights for {self.user} on {timezone.localdate(self.created_at)}"
