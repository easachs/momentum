from datetime import timedelta
from django.db import models
from django.core.validators import MinLengthValidator
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.conf import settings

class Habit(models.Model):
    FREQUENCY_CHOICES = [
        ("daily", "Daily"),
        ("weekly", "Weekly"),
    ]

    CATEGORY_CHOICES = [
        ("health", "Health"),
        ("productivity", "Productivity"),
        ("learning", "Learning"),
    ]

    user = models.ForeignKey(
        get_user_model(),
        on_delete=models.CASCADE,
        related_name='habits',
        null=False,
        blank=False
    )

    name = models.CharField(
        max_length=100,
        validators=[MinLengthValidator(3)]
    )

    description = models.TextField(blank=True, null=True)

    frequency = models.CharField(
        max_length=10,
        choices=FREQUENCY_CHOICES,
        default="daily",
    )

    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES,
        default="health",
    )

    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = ['name', 'user']

    def __str__(self):
        return self.name

    def is_completed_for_date(self, date=None):
        if date is None:
            date = timezone.localtime(timezone.now()).date()

        if self.frequency == 'weekly':
            # For weekly habits, check if completed any time this week
            start_of_week = date - timedelta(days=date.weekday())
            return self.completions.filter(
                completed_at__gte=start_of_week,
                completed_at__lte=date
            ).exists()
        else:
            # For daily habits, check just this date
            return self.completions.filter(completed_at=date).exists()

    def toggle_completion(self, date=None):
        if date is None:
            date = timezone.localtime(timezone.now()).date()

        if self.frequency == 'weekly':
            # For weekly habits, find any completion this week
            start_of_week = date - timedelta(days=date.weekday())
            completion = self.completions.filter(
                completed_at__gte=start_of_week,
                completed_at__lte=date
            ).first()

            if completion:
                # If already completed this week, remove the completion
                completion.delete()
                return False
            else:
                # If not completed this week, create a completion
                self.completions.create(completed_at=date)
                return True
        else:
            # Handle daily habits as before
            completion, created = self.completions.get_or_create(completed_at=date)
            if not created:
                completion.delete()
            return created

    def current_streak(self):
        today = timezone.localtime(timezone.now()).date()
        streak = 0
        date = today

        if self.frequency == 'daily':
            while self.is_completed_for_date(date):
                streak += 1
                date -= timedelta(days=1)
        else: # weekly
            current_week_start = today - timedelta(days=today.weekday())
            week_start = current_week_start

            while True:
                week_end = week_start + timedelta(days=6)
                if self.completions.filter(
                    completed_at__gte=week_start,
                    completed_at__lte=week_end
                ).exists():
                    streak += 1
                    week_start -= timedelta(days=7)
                else:
                    break

        return streak

    def longest_streak(self):
        """Calculate the longest streak of habit completions"""
        completions = self.completions.order_by('completed_at').values_list('completed_at', flat=True)
        if not completions:
            return 0

        longest = current = 1
        if self.frequency == 'daily':
            dates = list(completions)  # Convert queryset to list
            for i in range(1, len(dates)):
                if (dates[i] - dates[i-1]).days == 1:
                    current += 1
                    longest = max(longest, current)
                else:
                    current = 1
        else: # weekly
            # Group completions by week
            week_completions = {}
            for completion in completions:
                week_start = completion - timedelta(days=completion.weekday())
                week_completions[week_start] = True

            # Sort weeks and count consecutive ones
            weeks = sorted(week_completions.keys())
            for i in range(1, len(weeks)):
                if (weeks[i] - weeks[i-1]).days == 7:
                    current += 1
                    longest = max(longest, current)
                else:
                    current = 1

        return longest

    def get_total_possible_completions(self):
        """Calculate total possible completions since habit creation"""
        today = timezone.localtime(timezone.now()).date()
        created_at_date = self.created_at.date() if hasattr(self.created_at, 'date') else self.created_at
        days_since_creation = (today - created_at_date).days + 1

        if self.frequency == 'daily':
            return max(1, days_since_creation)
        else: # weekly
            return max(1, (days_since_creation + 6) // 7)

    def get_current_week_completion(self):
        """Return completion for current week if it exists"""
        today = timezone.localtime(timezone.now()).date()
        start_of_week = today - timedelta(days=today.weekday())
        return self.completions.filter(
            completed_at__gte=start_of_week,
            completed_at__lte=today
        ).first()

class HabitCompletion(models.Model):
    habit = models.ForeignKey(
        Habit,
        on_delete=models.CASCADE,
        related_name='completions'
    )
    completed_at = models.DateField()

    class Meta:
        unique_together = ['habit', 'completed_at']
        ordering = ['-completed_at']

    def __str__(self):
        return f"{self.habit.name} completed on {self.completed_at}"

class AIHabitSummary(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
