from datetime import date

import factory

from core.tests.factories import UserFactory
from nutrition.models import Food, Weight


class FoodFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Food

    user = factory.SubFactory(UserFactory)
    date = date(2025, 1, 15)
    name = "Burrito"
    calories = 700
    protein = 30
    carbs = 80


class WeightFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Weight

    user = factory.SubFactory(UserFactory)
    date = date(2025, 1, 15)
    weight = 180
