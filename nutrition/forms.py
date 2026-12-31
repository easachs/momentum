from django import forms

from core.forms import DateInput, OwnedModelForm

from .models import Food, Weight


class FoodForm(OwnedModelForm):
    class Meta:
        model = Food
        fields = ["date", "name", "calories", "protein", "carbs"]
        widgets = {
            "date": DateInput(),
            "name": forms.TextInput(attrs={"placeholder": "Food name"}),
            "calories": forms.NumberInput(attrs={"placeholder": "Calories"}),
            "protein": forms.NumberInput(attrs={"placeholder": "Protein (g)"}),
            "carbs": forms.NumberInput(attrs={"placeholder": "Carbs (g)"}),
        }


class WeightForm(forms.ModelForm):
    """Not an OwnedModelForm: logging a second weight for a day replaces the first (see the view)."""

    class Meta:
        model = Weight
        fields = ["date", "weight"]
        widgets = {
            "date": DateInput(),
            "weight": forms.NumberInput(attrs={"placeholder": "Weight (lbs)", "min": 1}),
        }
