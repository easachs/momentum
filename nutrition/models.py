"""The food log and weigh-ins."""

from django.conf import settings
from django.db import models
from django.urls import reverse

from core.models import TimestampedModel


class Food(TimestampedModel):
    """Something eaten on a given day."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="foods"
    )
    date = models.DateField()
    name = models.CharField(max_length=200)
    calories = models.IntegerField()
    protein = models.IntegerField()
    carbs = models.IntegerField()

    class Meta:
        ordering = ["-date", "-created_at"]
        indexes = [models.Index(fields=["user", "date"])]

    def __str__(self):
        return f"{self.name} ({self.date})"

    def get_absolute_url(self):
        return reverse("nutrition:food_detail", args=[self.pk])


class Weight(TimestampedModel):
    """A weigh-in, in pounds. There is at most one per person per day."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="weights"
    )
    date = models.DateField()
    weight = models.IntegerField()

    class Meta:
        ordering = ["-date"]
        constraints = [
            models.UniqueConstraint(fields=["user", "date"], name="one_weight_per_user_per_day")
        ]

    def __str__(self):
        return f"{self.weight}lbs on {self.date}"
