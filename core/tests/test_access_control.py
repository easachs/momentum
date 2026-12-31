"""Who may see what, checked for every page that shows a user's data.

When you add a route, add it here. This file exists because one detail page forgot its login check
and was readable by anybody on the internet.
"""

import pytest
from django.urls import get_resolver, reverse

from applications.tests.factories import ApplicationFactory, ContactFactory
from books.tests.factories import BookFactory
from habits.tests.factories import HabitFactory
from nutrition.tests.factories import FoodFactory

# Routes to one record: (methods it accepts, route name, factory that makes the record).
RECORD_ROUTES = [
    ("get", "applications:application_detail", ApplicationFactory),
    ("get post", "applications:application_update", ApplicationFactory),
    ("get post", "applications:application_delete", ApplicationFactory),
    ("get", "applications:contact_detail", ContactFactory),
    ("get post", "applications:contact_update", ContactFactory),
    ("get post", "applications:contact_delete", ContactFactory),
    ("get", "books:book_detail", BookFactory),
    ("get post", "books:book_update", BookFactory),
    ("get post", "books:book_delete", BookFactory),
    ("get", "habits:habit_detail", HabitFactory),
    ("get post", "habits:habit_update", HabitFactory),
    ("get post", "habits:habit_delete", HabitFactory),
    ("post", "habits:toggle_completion", HabitFactory),
    ("get", "nutrition:food_detail", FoodFactory),
    ("get post", "nutrition:food_update", FoodFactory),
    ("get post", "nutrition:food_delete", FoodFactory),
]

# Routes to a page of your own.
PAGE_ROUTES = [
    "applications:application_list",
    "applications:application_create",
    "applications:contact_create",
    "books:book_list",
    "books:book_create",
    "habits:habit_list",
    "habits:habit_create",
    "nutrition:food_list",
    "nutrition:food_create",
    "social:friends_list",
    "social:leaderboard",
]

LOGIN_URL = "/accounts/login/"


@pytest.mark.parametrize("route", PAGE_ROUTES)
def test_pages_require_login(client, auth_client, route):
    assert auth_client.get(reverse(route)).status_code == 200
    auth_client.logout()
    assert auth_client.get(reverse(route)).url.startswith(LOGIN_URL)


@pytest.mark.parametrize(
    ("method", "route", "factory"),
    [
        (method, route, factory)
        for methods, route, factory in RECORD_ROUTES
        for method in methods.split()
    ],
)
def test_records_belong_to_their_owner(client, user, other_user, method, route, factory):
    record = factory(user=user)
    url = reverse(route, args=[record.pk])
    request = getattr(client, method)

    assert request(url).url.startswith(LOGIN_URL)

    client.force_login(other_user)
    assert request(url).status_code == 404
    assert type(record).objects.filter(pk=record.pk).exists()

    client.force_login(user)
    assert request(url).status_code in (200, 302)


def test_lists_show_only_your_own_records(auth_client, other_user):
    ApplicationFactory(user=other_user, company="Secret Corp")
    ContactFactory(user=other_user, name="Secret Sam")
    BookFactory(user=other_user, title="Secret Book")
    FoodFactory(user=other_user, name="Secret Snack")
    HabitFactory(user=other_user, name="Secret Habit")
    for route in PAGE_ROUTES:
        assert "Secret" not in auth_client.get(reverse(route)).content.decode()


@pytest.mark.parametrize("app", ["applications", "books", "habits", "nutrition", "social"])
def test_every_route_is_covered(app):
    """Fails when a route is added without being listed above."""
    exempt = {
        # These act on whoever is signed in, so there is no other person's record to reach.
        "nutrition:weight_create",
        "habits:generate_ai_summary",
        # Seen or changed by two people, so they have rules of their own. See social/tests/.
        "social:dashboard",
        "social:send_friend_request",
        "social:handle_friend_request",
        "social:unfriend",
    }
    _, resolver = get_resolver().namespace_dict[app]
    routes = {f"{app}:{name}" for name in resolver.reverse_dict if isinstance(name, str)}
    covered = {route for _, route, _ in RECORD_ROUTES} | set(PAGE_ROUTES)
    assert routes - covered - exempt == set()
