from django import forms

from core.forms import DateInput, OwnedModelForm

from .models import Application, Contact


class ApplicationForm(OwnedModelForm):
    # Declared by hand only to choose what "example.com" without a scheme turns into.
    link = forms.URLField(
        required=False,
        assume_scheme="https",
        empty_value=None,
        help_text="Add a link to the application (optional)",
        widget=forms.URLInput(attrs={"placeholder": "https://"}),
    )

    class Meta:
        model = Application
        fields = ["company", "title", "status", "due", "link", "notes"]
        widgets = {"due": DateInput(), "notes": forms.Textarea(attrs={"rows": 5})}
        help_texts = {
            "company": "What company is this application for?",
            "title": "What is the title of this application?",
            "status": "What is the status of this application?",
            "due": "When is this application due?",
            "notes": "Add any additional details about this application (optional)",
        }


class ContactForm(OwnedModelForm):
    class Meta:
        model = Contact
        fields = ["name", "role", "company", "email", "phone", "notes"]
        widgets = {
            "email": forms.EmailInput(attrs={"placeholder": "email@example.com"}),
            # The browser checks the pattern before submitting; the server accepts any format.
            "phone": forms.TextInput(
                attrs={
                    "type": "tel",
                    "pattern": "[0-9]{3}-[0-9]{3}-[0-9]{4}",
                    "placeholder": "123-456-7890",
                }
            ),
            "notes": forms.Textarea(attrs={"rows": 5}),
        }
        help_texts = {
            "name": "Full name of the contact",
            "role": "Their role in the hiring process",
            "company": "Company they work for (optional)",
            "email": "Email address for the contact (optional)",
            "phone": "Phone number in format: 123-456-7890 (optional)",
            "notes": "Any additional information about this contact (optional)",
        }
