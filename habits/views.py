"""CRUD pages for habits, plus the check-off button and the AI insights endpoint."""

from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.templatetags.ui import markdown
from core.views import (
    OwnedCreateView,
    OwnedDeleteView,
    OwnedDetailView,
    OwnedListView,
    OwnedUpdateView,
    redirect_back,
)

from .ai_summary import SummaryError, create_summary
from .forms import HabitForm, ToggleForm
from .models import Habit


class HabitListView(OwnedListView):
    """Habits grouped by category, optionally filtered with `?category=` and `?frequency=`."""

    model = Habit
    context_object_name = "habits"

    def get_queryset(self):
        habits = super().get_queryset().prefetch_related("completions")
        if category := self.request.GET.get("category"):
            habits = habits.filter(category=category)
        if frequency := self.request.GET.get("frequency"):
            habits = habits.filter(frequency=frequency)
        return habits

    def get_context_data(self, **kwargs):
        incomplete = [habit for habit in self.object_list if not habit.is_completed()]
        incomplete_weekly = sum(habit.is_weekly for habit in incomplete)
        return super().get_context_data(
            habits_by_category=self.group_by_category(self.object_list),
            incomplete_daily=len(incomplete) - incomplete_weekly,
            incomplete_weekly=incomplete_weekly,
            category_choices=self.choices_in_use("category", Habit.Category),
            frequency_choices=self.choices_in_use("frequency", Habit.Frequency),
            **kwargs,
        )

    def group_by_category(self, habits):
        """`[("Health", [habit, ...]), ...]`, leaving out empty categories."""
        groups = [
            (label, [habit for habit in habits if habit.category == category])
            for category, label in Habit.Category.choices
        ]
        return [(label, habits) for label, habits in groups if habits]

    def choices_in_use(self, field, choices):
        """Only offer filters that would find something, whatever is filtered at the moment."""
        used = set(self.request.user.habits.values_list(field, flat=True))
        return [(value, label) for value, label in choices.choices if value in used]


class HabitDetailView(OwnedDetailView):
    model = Habit

    def get_queryset(self):
        return super().get_queryset().prefetch_related("completions")

    def get_context_data(self, **kwargs):
        # A daily habit can also be checked off for yesterday, if it existed by then.
        yesterday = timezone.localdate() - timedelta(days=1)
        existed = timezone.localdate(self.object.created_at) <= yesterday
        return super().get_context_data(
            yesterday=yesterday if existed and not self.object.is_weekly else None,
            completed_yesterday=self.object.is_completed(yesterday),
            **kwargs,
        )


class HabitCreateView(OwnedCreateView):
    model = Habit
    form_class = HabitForm
    success_url = reverse_lazy("habits:habit_list")


class HabitUpdateView(OwnedUpdateView):
    model = Habit
    form_class = HabitForm


class HabitDeleteView(OwnedDeleteView):
    model = Habit
    success_url = reverse_lazy("habits:habit_list")


@require_POST
@login_required
def toggle_completion(request, pk):
    """Check a habit off, or undo it. Badges are awarded by `social/signals.py`."""
    habit = get_object_or_404(request.user.habits, pk=pk)
    form = ToggleForm(request.POST)
    if not form.is_valid():
        return HttpResponseBadRequest(form.errors.as_text())
    habit.toggle_completion(form.cleaned_data["date"])
    return redirect_back(request, fallback=habit)


@require_POST
@login_required
def generate_ai_summary(request):
    """Called by `social/static/social/ai_insights.js`. Answers `{"content": html}` or an error."""
    try:
        summary = create_summary(request.user)
    except SummaryError as error:
        return JsonResponse({"error": str(error)}, status=503)
    return JsonResponse({"content": markdown(summary.content)})
