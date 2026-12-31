from django import forms

from core.forms import DateInput, OwnedModelForm

from .models import Book


class BookForm(OwnedModelForm):
    class Meta:
        model = Book
        fields = [
            "title",
            "author",
            "pages",
            "genre",
            "date_started",
            "date_finished",
            "status",
            "rating",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "Book title"}),
            "author": forms.TextInput(attrs={"placeholder": "Author name"}),
            "pages": forms.NumberInput(attrs={"placeholder": "Number of pages"}),
            "date_started": DateInput(),
            "date_finished": DateInput(),
            "rating": forms.NumberInput(attrs={"placeholder": "Rating (1-5)", "min": 1, "max": 5}),
        }
