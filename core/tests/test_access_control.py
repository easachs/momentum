"""Who may see what, checked for every page that shows a user's data.

When you add a route, add it here. This file exists because one detail page forgot its login check and
was readable by anybody on the internet.
"""

import pytest
from django.urls import get_resolver, reverse

from applications.tests.factories import ApplicationFactory, ContactFactory
from books.tests.factories import BookFactory
from nutrition.tests.factories import FoodFactory

# Routes to one record: (route name, factory that makes the record). All are checked for visitors and
# for other members.
RECORD_ROUTES = [
    ("applications:application_detail", ApplicationFactory),
    ("applications:application_update", ApplicationFactory),
    ("applications:application_delete", ApplicationFactory),
    ("applications:contact_detail", ContactFactory),
    ("applications:contact_update", ContactFactory),
    ("applications:contact_delete", ContactFactory),
    ("books:book_detail", BookFactory),
    ("books:book_update", BookFactory),
    ("books:book_delete", BookFactory),
    ("nutrition:food_detail", FoodFactory),
    ("nutrition:food_update", FoodFactory),
    ("nutrition:food_delete", FoodFactory),
]

# Routes to a page of your own.
PAGE_ROUTES = [
    "applications:application_list",
    "applications:application_create",
    "applications:contact_create",
    "books:book_list",
    "books:book_create",
    "nutrition:food_list",
    "nutrition:food_create",
]

LOGIN_URL = "/accounts/login/"


@pytest.mark.parametrize("route", PAGE_ROUTES)
def test_pages_require_login(client, auth_client, route):
    assert auth_client.get(reverse(route)).status_code == 200
    auth_client.logout()
    assert auth_client.get(reverse(route)).url.startswith(LOGIN_URL)


@pytest.mark.parametrize(("route", "factory"), RECORD_ROUTES)
@pytest.mark.parametrize("method", ["get", "post"])
def test_records_belong_to_their_owner(client, user, other_user, route, factory, method):
    record = factory(user=user)
    request = getattr(client, method)
    url = reverse(route, args=[record.pk])

    assert request(url).url.startswith(LOGIN_URL)

    client.force_login(other_user)
    # 405 means the page takes no POST at all.
    assert request(url).status_code == 404 or (method, request(url).status_code) == ("post", 405)
    assert type(record).objects.filter(pk=record.pk).exists()

    client.force_login(user)
    assert client.get(url).status_code == 200


def test_lists_show_only_your_own_records(auth_client, other_user):
    ApplicationFactory(user=other_user, company="Secret Corp")
    ContactFactory(user=other_user, name="Secret Sam")
    BookFactory(user=other_user, title="Secret Book")
    FoodFactory(user=other_user, name="Secret Snack")
    for route in PAGE_ROUTES:
        assert "Secret" not in auth_client.get(reverse(route)).content.decode()


@pytest.mark.parametrize("app", ["applications", "books", "nutrition"])
def test_every_route_is_covered(app):
    """Fails when a route is added without being listed above."""
    exempt = {"nutrition:weight_create"}  # POST only; see nutrition/tests/test_views.py
    _, resolver = get_resolver().namespace_dict[app]
    routes = {f"{app}:{name}" for name in resolver.reverse_dict if isinstance(name, str)}
    covered = {route for route, _ in RECORD_ROUTES} | set(PAGE_ROUTES)
    assert routes - covered - exempt == set()
