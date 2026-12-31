"""Awards badges when something noteworthy is saved anywhere in the app.

This is the project's only use of signals (Rails: `after_save` callbacks, but declared by the
listener). They keep the dependency pointing one way: habits and applications know nothing about
badges.

Signals fire on `save()` and `create()`, but not on `bulk_create()` or `queryset.update()`.
"""

from django.db.models.signals import post_save
from django.dispatch import receiver

from applications.models import Application, Contact
from habits.models import HabitCompletion

from . import badges
from .models import Friendship


@receiver(post_save, sender=HabitCompletion)
def habit_completed(instance, **kwargs):
    badges.award_habit_badges(instance.habit.user)


@receiver(post_save, sender=Application)
def application_saved(instance, **kwargs):
    badges.award_application_badges(instance.user)


@receiver(post_save, sender=Contact)
def contact_saved(instance, **kwargs):
    badges.award_contact_badges(instance.user)


@receiver(post_save, sender=Friendship)
def friendship_saved(instance, **kwargs):
    if instance.status == Friendship.Status.ACCEPTED:
        badges.award_friend_badges(instance.sender)
        badges.award_friend_badges(instance.receiver)
