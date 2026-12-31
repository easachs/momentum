"""The food log pages. Who may see them is covered by core/tests/test_access_control.py."""

from datetime import date

import pytest
from django.urls import reverse
from freezegun import freeze_time

from .factories import FoodFactory, WeightFactory

LIST_URL = reverse("nutrition:food_list")
WEIGHT_URL = reverse("nutrition:weight_create")
FOOD_DATA = {"date": "2025-01-15", "name": "Pho", "calories": 450, "protein": 25, "carbs": 60}


def test_list_shows_newest_day_first(auth_client, user):
    FoodFactory(user=user, name="Older", date=date(2025, 1, 14))
    FoodFactory(user=user, name="Newer", date=date(2025, 1, 15))
    foods = auth_client.get(LIST_URL).context["foods"]
    assert [food.name for food in foods] == ["Newer", "Older"]


def test_create(auth_client, user):
    response = auth_client.post(reverse("nutrition:food_create"), FOOD_DATA)
    assert response.url == LIST_URL
    assert user.foods.get().name == "Pho"


def test_update_returns_to_the_entry(auth_client, user):
    food = FoodFactory(user=user)
    response = auth_client.post(reverse("nutrition:food_update", args=[food.pk]), FOOD_DATA)
    assert response.url == reverse("nutrition:food_detail", args=[food.pk])
    food.refresh_from_db()
    assert (food.name, food.calories) == ("Pho", 450)


def test_delete(auth_client, user):
    food = FoodFactory(user=user)
    assert auth_client.post(reverse("nutrition:food_delete", args=[food.pk])).url == LIST_URL
    assert not user.foods.exists()


@freeze_time("2025-01-16 04:00")  # UTC, which is still the evening of the 15th in Denver
def test_weight_form_starts_on_todays_local_date(auth_client):
    assert 'value="2025-01-15"' in auth_client.get(LIST_URL).content.decode()


def test_logging_a_weight(auth_client, user):
    response = auth_client.post(WEIGHT_URL, {"date": "2025-01-15", "weight": 180}, follow=True)
    assert "Weight logged successfully." in response.content.decode()
    assert "Latest Weight: 180lbs" in response.content.decode()


def test_logging_again_the_same_day_replaces_the_weight(auth_client, user):
    WeightFactory(user=user, date=date(2025, 1, 15), weight=180)
    auth_client.post(WEIGHT_URL, {"date": "2025-01-15", "weight": 185})
    assert user.weights.get().weight == 185


def test_two_people_can_log_a_weight_on_the_same_day(auth_client, user, other_user):
    WeightFactory(user=other_user, date=date(2025, 1, 15), weight=140)
    auth_client.post(WEIGHT_URL, {"date": "2025-01-15", "weight": 180})
    assert user.weights.get().weight == 180
    assert other_user.weights.get().weight == 140


@pytest.mark.parametrize(
    "data", [{}, {"date": "yesterday", "weight": 180}, {"date": "2025-01-15", "weight": "heavy"}]
)
def test_invalid_weight_is_rejected_politely(auth_client, user, data):
    response = auth_client.post(WEIGHT_URL, data, follow=True)
    assert "Please enter a valid date and weight." in response.content.decode()
    assert not user.weights.exists()
