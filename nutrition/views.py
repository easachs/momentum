"""The food log, which doubles as the page for logging your weight."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.views import (
    OwnedCreateView,
    OwnedDeleteView,
    OwnedDetailView,
    OwnedListView,
    OwnedUpdateView,
)

from .forms import FoodForm, WeightForm
from .models import Food


class FoodListView(OwnedListView):
    model = Food
    context_object_name = "foods"

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            weight_form=WeightForm(initial={"date": timezone.localdate()}),
            latest_weight=self.request.user.weights.first(),
            **kwargs,
        )


class FoodDetailView(OwnedDetailView):
    model = Food


class FoodCreateView(OwnedCreateView):
    model = Food
    form_class = FoodForm
    success_url = reverse_lazy("nutrition:food_list")


class FoodUpdateView(OwnedUpdateView):
    model = Food
    form_class = FoodForm


class FoodDeleteView(OwnedDeleteView):
    model = Food
    success_url = reverse_lazy("nutrition:food_list")


@require_POST
@login_required
def log_weight(request):
    """Record a weigh-in, replacing any earlier one for the same day."""
    form = WeightForm(request.POST)
    if form.is_valid():
        _, created = request.user.weights.update_or_create(
            date=form.cleaned_data["date"], defaults={"weight": form.cleaned_data["weight"]}
        )
        messages.success(request, f"Weight {'logged' if created else 'updated'} successfully.")
    else:
        messages.error(request, "Please enter a valid date and weight.")
    return redirect("nutrition:food_list")
