"""CRUD pages for job applications and contacts, which share one list page."""

from django.urls import reverse_lazy

from core.views import (
    OwnedCreateView,
    OwnedDeleteView,
    OwnedDetailView,
    OwnedListView,
    OwnedUpdateView,
)

from .forms import ApplicationForm, ContactForm
from .models import Application, Contact


class ApplicationListView(OwnedListView):
    """Applications (optionally filtered with `?status=`), followed by contacts."""

    model = Application
    context_object_name = "applications"

    def get_queryset(self):
        applications = super().get_queryset().by_due_date()
        status = self.request.GET.get("status")
        if status and status != "all":
            applications = applications.filter(status=status)
        return applications

    def get_context_data(self, **kwargs):
        # Only offer filters that would find something.
        used = set(self.request.user.applications.values_list("status", flat=True))
        return super().get_context_data(
            status_choices=[choice for choice in Application.Status.choices if choice[0] in used],
            contacts=self.request.user.contacts.all(),
            **kwargs,
        )


class ApplicationDetailView(OwnedDetailView):
    model = Application


class ApplicationCreateView(OwnedCreateView):
    model = Application
    form_class = ApplicationForm
    success_url = reverse_lazy("applications:application_list")


class ApplicationUpdateView(OwnedUpdateView):
    model = Application
    form_class = ApplicationForm


class ApplicationDeleteView(OwnedDeleteView):
    model = Application
    success_url = reverse_lazy("applications:application_list")


class ContactDetailView(OwnedDetailView):
    model = Contact


class ContactCreateView(OwnedCreateView):
    model = Contact
    form_class = ContactForm
    success_url = reverse_lazy("applications:application_list")


class ContactUpdateView(OwnedUpdateView):
    model = Contact
    form_class = ContactForm


class ContactDeleteView(OwnedDeleteView):
    model = Contact
    success_url = reverse_lazy("applications:application_list")
