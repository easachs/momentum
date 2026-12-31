"""Awards badges when something noteworthy is saved anywhere in the app.

This is the project's only use of signals (Rails: `after_save` callbacks, but declared by the listener).
They keep the dependency pointing one way: habits and applications know nothing about badges.

Signals fire on `save()` and `create()`, but not on `bulk_create()` or `queryset.update()`.
"""

from django.db.models.signals import post_save
from django.dispatch import receiver

from applications.models import Application, Contact
from habits.models import HabitCompletion

from .services.badges.badge_service import BadgeService


@receiver(post_save, sender=Application)
def award_application_badges(instance, **kwargs):
    BadgeService(instance.user).check_application_badges()


@receiver(post_save, sender=Contact)
def award_contact_badges(instance, **kwargs):
    BadgeService(instance.user).check_contact_badges()


@receiver(post_save, sender=HabitCompletion)
def award_habit_badges(instance, **kwargs):
    service = BadgeService(instance.habit.user)
    service.check_completion_badges()
    service.check_streak_badges()
