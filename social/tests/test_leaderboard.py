import pytest
from django.urls import reverse

from core.tests.factories import UserFactory
from habits.tests.factories import HabitFactory

URL = reverse("social:leaderboard")


def ranking(response):
    return [row["member"].username for row in response.context["rows"]]


def test_requires_login(client):
    assert client.get(URL).url.startswith("/accounts/login/")


def test_ranks_by_completion_rate_then_completions(auth_client, user, other_user):
    casey = UserFactory(username="casey")
    HabitFactory(user=user, done=[0])
    HabitFactory(user=other_user, done=[0, 1, 2])
    # The same rate as blair, from twice the effort.
    HabitFactory.create_batch(2, user=casey, done=[0, 1, 2])
    assert ranking(auth_client.get(URL)) == ["casey", "blair", "alex"]


def test_leaves_out_people_without_habits(auth_client, user, other_user):
    HabitFactory(user=user)
    assert ranking(auth_client.get(URL)) == ["alex"]


def test_category_filter_counts_only_that_category(auth_client, user, other_user):
    HabitFactory(user=user, category="health", done=[0])
    HabitFactory(user=user, category="learning")
    HabitFactory(user=other_user, category="learning", done=[0])
    response = auth_client.get(URL, {"category": "health"})
    assert ranking(response) == ["alex"]
    assert response.context["rows"][0]["completed"] == 1


@pytest.mark.parametrize("category", ["", "all", "nonsense"])
def test_other_values_mean_every_category(auth_client, user, category):
    HabitFactory(user=user)
    assert ranking(auth_client.get(URL, {"category": category})) == ["alex"]
