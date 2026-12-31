from datetime import date

import pytest
from django.db import IntegrityError

from nutrition.models import Food, Weight

from .factories import WeightFactory


def test_str():
    assert str(Food(name="Burrito", date=date(2025, 1, 15))) == "Burrito (2025-01-15)"
    assert str(Weight(weight=180, date=date(2025, 1, 15))) == "180lbs on 2025-01-15"


def test_one_weight_per_person_per_day(user, other_user):
    WeightFactory(user=user)
    WeightFactory(user=other_user)  # the same day for somebody else is fine
    with pytest.raises(IntegrityError):
        WeightFactory(user=user)
