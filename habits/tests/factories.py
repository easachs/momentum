from datetime import timedelta

import factory
from django.utils import timezone

from core.tests.factories import UserFactory
from habits.models import AIHabitSummary, Habit


class HabitFactory(factory.django.DjangoModelFactory):
    """A habit. `HabitFactory(done=[0, 1])` also completes it today and yesterday.

    By default a habit is a year old, so that past completions fall within its lifetime.
    """

    class Meta:
        model = Habit
        skip_postgeneration_save = True

    user = factory.SubFactory(UserFactory)
    name = factory.Sequence(lambda n: f"Habit {n}")
    created_at = factory.LazyFunction(lambda: timezone.now() - timedelta(days=365))

    @factory.post_generation
    def done(habit, create, days_ago, **kwargs):  # noqa: N805
        for days in days_ago or []:
            date = timezone.localdate() - timedelta(days=days)
            habit.completions.create(completed_at=date)


class AIHabitSummaryFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = AIHabitSummary

    user = factory.SubFactory(UserFactory)
    content = "You are doing **great**"
