"""Shared abstract models. Nothing here has a database table of its own."""

from django.db import models


class TimestampedModel(models.Model):
    """Adds `created_at` and `updated_at`, like `t.timestamps` in a Rails migration."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
