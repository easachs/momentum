"""The reading list."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse

from core.models import TimestampedModel


class Book(TimestampedModel):
    """A book somebody has read, is reading or means to read."""

    class Status(models.TextChoices):
        TO_BE_READ = "TBR", "To Be Read"
        READING = "RDG", "Reading"
        COMPLETED = "CMP", "Completed"
        DID_NOT_FINISH = "DNF", "Did Not Finish"

    class Genre(models.TextChoices):
        FICTION = "FIC", "Fiction"
        NON_FICTION = "NON", "Non-Fiction"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="books"
    )
    title = models.CharField(max_length=255)
    author = models.CharField(max_length=255, blank=True)
    pages = models.PositiveIntegerField(null=True, blank=True)
    genre = models.CharField(max_length=3, choices=Genre, default=Genre.FICTION)
    date_started = models.DateField(null=True, blank=True)
    date_finished = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=3, choices=Status, default=Status.TO_BE_READ)
    rating = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(1, "Rating must be between 1 and 5"),
            MaxValueValidator(5, "Rating must be between 1 and 5"),
        ],
    )

    class Meta:
        ordering = ["-date_started", "-date_finished", "title"]
        indexes = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["user", "date_started"]),
            models.Index(fields=["user", "date_finished"]),
        ]

    def __str__(self):
        return f"{self.title} ({self.get_status_display()})"

    def get_absolute_url(self):
        return reverse("books:book_detail", args=[self.pk])

    def clean(self):
        """Checks that involve more than one field. Forms run this along with the validators above."""
        if self.date_started and self.date_finished and self.date_finished < self.date_started:
            raise ValidationError({"date_finished": "Finish date cannot be before start date"})
