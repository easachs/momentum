from django import forms
from django.utils import timezone

from core.forms import OwnedModelForm

from .models import Habit


class HabitForm(OwnedModelForm):
    class Meta:
        model = Habit
        fields = ["name", "category", "frequency", "description"]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Exercise, Read, Meditate..."}),
            "description": forms.Textarea(
                attrs={"rows": 5, "placeholder": "Optional description of your habit..."}
            ),
        }
        help_texts = {
            "name": "Give your habit a clear, actionable name",
            "category": "Choose a category to help organize your habits",
            "frequency": "How often do you want to do this habit?",
            "description": "Add any additional details about your habit (optional)",
        }


class ToggleForm(forms.Form):
    """Validates the check-off buttons, which post nothing (meaning today) or a date."""

    date = forms.DateField(required=False)

    def clean_date(self):
        date = self.cleaned_data["date"] or timezone.localdate()
        if date > timezone.localdate():
            raise forms.ValidationError("You can't complete a habit in the future.")
        return date
