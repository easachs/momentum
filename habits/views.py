import logging
from datetime import datetime, timedelta

from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import models
from django.db.models import Case, Count, Q, Value, When
from django.db.models.functions import Cast
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods, require_POST
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from habits.templatetags.markdown.filters import markdown_filter
from social.services.badges.badge_service import BadgeService

from .forms import HabitForm
from .models import Habit
from .services.ai.ai_service import AIHabitService
from .services.analytics.analytics_service import HabitAnalyticsService
from .services.habits.habit_service import HabitService
from .services.navigation.navigation_service import NavigationService

logger = logging.getLogger(__name__)


class HabitListView(LoginRequiredMixin, ListView):
    model = Habit
    template_name = "habits/habit_list.html"
    context_object_name = "habits"

    def get_queryset(self):
        queryset = Habit.objects.filter(user=self.request.user)

        # Apply filters
        category = self.request.GET.get("category")
        frequency = self.request.GET.get("frequency")

        if category:
            queryset = queryset.filter(category=category)
        if frequency:
            queryset = queryset.filter(frequency=frequency)

        return self._annotate_habits(queryset)

    def _annotate_habits(self, queryset):
        today = timezone.localtime(timezone.now()).date()
        start_of_week = today - timedelta(days=today.weekday())

        return (
            queryset.select_related("user")
            .annotate(
                completed_today=Count("completions", filter=Q(completions__completed_at=today)),
                completed_this_week=Count(
                    "completions", filter=Q(completions__completed_at__gte=start_of_week)
                ),
                needs_completion_daily=Case(
                    When(frequency="daily", completed_today=0, then=Value(1)),
                    default=Value(0),
                    output_field=models.IntegerField(),
                ),
                needs_completion_weekly=Case(
                    When(frequency="weekly", completed_this_week=0, then=Value(1)),
                    default=Value(0),
                    output_field=models.IntegerField(),
                ),
            )
            .prefetch_related("completions")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        analytics_service = HabitAnalyticsService(self.request.user)
        analytics_service.request = self.request

        context.update(
            analytics_service.get_list_view_data(
                selected_category=self.request.GET.get("category", "")
            )
        )

        context.update(
            {
                "current_category": self.request.GET.get("category", ""),
                "current_frequency": self.request.GET.get("frequency", ""),
            }
        )

        return context


class HabitDetailView(LoginRequiredMixin, DetailView):
    model = Habit
    template_name = "habits/habit_detail.html"

    def get_queryset(self):
        return Habit.objects.filter(user=self.request.user).prefetch_related("completions")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        habit = self.get_object()

        # Get analytics data from service
        analytics_service = HabitAnalyticsService(self.request.user)
        context.update(analytics_service.get_habit_detail_data(habit))
        context["habit"] = habit

        return context


class HabitCreateView(LoginRequiredMixin, CreateView):
    model = Habit
    form_class = HabitForm
    template_name = "habits/habit_form.html"

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("habits:habit_list")


class HabitUpdateView(LoginRequiredMixin, UpdateView):
    model = Habit
    form_class = HabitForm
    template_name = "habits/habit_form.html"

    def get_queryset(self):
        return Habit.objects.filter(user=self.request.user)

    def get_success_url(self):
        return reverse("habits:habit_detail", kwargs={"pk": self.object.pk})


class HabitDeleteView(LoginRequiredMixin, DeleteView):
    model = Habit
    template_name = "habits/habit_confirm_delete.html"

    def get_success_url(self):
        return reverse("habits:habit_list")

    def get_queryset(self):
        return Habit.objects.filter(user=self.request.user)


@require_POST
@login_required
def toggle_habit_completion(request, pk):
    habit = get_object_or_404(Habit.objects.select_related("user"), pk=pk, user=request.user)

    # Get the date to toggle (today by default)
    date_str = request.POST.get("date")
    if date_str:
        toggle_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    else:
        toggle_date = timezone.localtime(timezone.now()).date()

    # Use service to handle completion logic
    habit_service = HabitService(request.user)
    was_completed = habit_service.toggle_completion(habit, toggle_date)

    # Only check badges if we completed (not uncompleted)
    if was_completed:
        badge_service = BadgeService(request.user)
        badge_service.check_completion_badges()

    referer = request.META.get("HTTP_REFERER")
    if referer:
        return redirect(referer)
    return redirect("habits:habit_detail", pk=pk)


def root_redirect(request):
    """Redirect root URL to either dashboard or login page"""
    nav_service = NavigationService()
    return redirect(nav_service.get_home_redirect_url(request.user))


@login_required
@csrf_protect
@require_http_methods(["POST"])
def generate_ai_summary(request):
    service = AIHabitService()
    summary, error = service.create_summary(request.user)

    if error:
        return JsonResponse({"error": error}, status=500)

    # Render the markdown to HTML before sending
    rendered_content = markdown_filter(summary.content)

    return JsonResponse(
        {
            "content": rendered_content,
            "raw_content": summary.content,
            "created_at": summary.created_at.isoformat(),
        }
    )
