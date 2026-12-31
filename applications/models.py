"""Job applications, their status history, and the people met along the way."""

from datetime import timedelta

from django.conf import settings
from django.db import models, transaction
from django.db.models import Count, F, Q
from django.urls import reverse
from django.utils import timezone

from core.models import TimestampedModel


class ApplicationQuerySet(models.QuerySet):
    """Reusable queries (Rails would call these scopes): `user.applications.active()`."""

    def active(self):
        """Applications that are waiting on somebody."""
        return self.filter(status__in=[Application.Status.APPLIED, Application.Status.INTERVIEWING])

    def by_due_date(self):
        """Soonest due first. Those without a due date come last, newest first."""
        return self.order_by(F("due").asc(nulls_last=True), "-created_at")

    def summary(self):
        """The three numbers on the dashboard, in one query."""
        week_ago = timezone.now() - timedelta(days=7)
        return self.aggregate(
            total=Count("pk"),
            week=Count("pk", filter=Q(created_at__gte=week_ago)),
            offers=Count("pk", filter=Q(status=Application.Status.OFFERED)),
        )


class Application(TimestampedModel):
    """A job somebody is interested in, from wishlist to offer."""

    class Status(models.TextChoices):
        WISHLIST = "wishlist", "Wishlist"
        APPLIED = "applied", "Applied"
        INTERVIEWING = "interviewing", "Interviewing"
        OFFERED = "offered", "Offered"
        REJECTED = "rejected", "Rejected"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="applications"
    )
    company = models.CharField(max_length=255)
    title = models.CharField(max_length=255)
    status = models.CharField(max_length=15, choices=Status, default=Status.WISHLIST)
    due = models.DateField(null=True, blank=True)
    link = models.URLField(null=True, blank=True)
    notes = models.TextField(null=True, blank=True)

    objects = ApplicationQuerySet.as_manager()

    def __str__(self):
        return f"{self.title} at {self.company}"

    def get_absolute_url(self):
        return reverse("applications:application_detail", args=[self.pk])

    @transaction.atomic
    def save(self, *args, **kwargs):
        """Save, and add to the status history if the status changed.

        Every application is considered to start on the wishlist, so one created as "applied" gets a
        "Wishlist to Applied" entry, and one created on the wishlist gets none.
        """
        saved_status = Application.objects.filter(pk=self.pk).values_list("status", flat=True)
        old_status = saved_status.first() or self.Status.WISHLIST
        super().save(*args, **kwargs)
        if self.status != old_status:
            self.status_changes.create(old_status=old_status, new_status=self.status)

    def is_overdue(self):
        return self.due is not None and self.due < timezone.localdate()

    def is_due_soon(self):
        """Due within a week, or already overdue."""
        return self.due is not None and self.due <= timezone.localdate() + timedelta(days=7)


class StatusChange(models.Model):
    """One entry in an application's history. Created by `Application.save()`."""

    application = models.ForeignKey(
        Application, on_delete=models.CASCADE, related_name="status_changes"
    )
    old_status = models.CharField(max_length=15, choices=Application.Status, null=True, blank=True)
    new_status = models.CharField(max_length=15, choices=Application.Status)
    changed_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(null=True, blank=True)

    class Meta:
        ordering = ["changed_at"]

    def __str__(self):
        return f"{self.application}: {self.old_status or 'Initial'} → {self.new_status}"


class Contact(TimestampedModel):
    """Somebody met during the job search."""

    class Role(models.TextChoices):
        HIRING_MANAGER = "hiring_manager", "Hiring Manager"
        REFERENCE = "reference", "Reference"
        RECRUITER = "recruiter", "Recruiter"
        INTERVIEWER = "interviewer", "Interviewer"
        OTHER = "other", "Other"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="contacts"
    )
    name = models.CharField(max_length=255)
    company = models.CharField(max_length=255, null=True, blank=True)
    role = models.CharField(max_length=50, choices=Role, default=Role.HIRING_MANAGER)
    email = models.EmailField(null=True, blank=True)
    phone = models.CharField(max_length=20, null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]
        # Any number of contacts may have no email or phone; those that do must differ.
        constraints = [
            models.UniqueConstraint(
                fields=["user", "email"],
                condition=Q(email__isnull=False),
                name="unique_user_email_if_exists",
                violation_error_message="You already have a contact with this email.",
            ),
            models.UniqueConstraint(
                fields=["user", "phone"],
                condition=Q(phone__isnull=False),
                name="unique_user_phone_if_exists",
                violation_error_message="You already have a contact with this phone number.",
            ),
        ]

    def __str__(self):
        company = f" at {self.company}" if self.company else ""
        return f"{self.name} ({self.get_role_display()}{company})"

    def get_absolute_url(self):
        return reverse("applications:contact_detail", args=[self.pk])
