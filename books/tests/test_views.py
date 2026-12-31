"""The reading list pages. Who may see them is covered by core/tests/test_access_control.py."""

from datetime import date

import pytest
from django.urls import reverse

from books.models import Book

from .factories import BookFactory

LIST_URL = reverse("books:book_list")
CREATE_URL = reverse("books:book_create")


def titles(response):
    return [book.title for book in response.context["books"]]


def test_list_filters_by_status(auth_client, user):
    BookFactory(user=user, title="Later")
    BookFactory(user=user, title="Now", status=Book.Status.READING)
    assert titles(auth_client.get(LIST_URL, {"status": "RDG"})) == ["Now"]


@pytest.mark.parametrize(
    ("sort", "expected"),
    [
        ("author", ["Short", "Long"]),
        ("pages", ["Long", "Short"]),
        ("date_started", ["Long", "Short"]),
        ("status", ["Short", "Long"]),
        ("not-a-column", ["Long", "Short"]),  # ignored: falls back to the default order
    ],
)
def test_list_sorting(auth_client, user, sort, expected):
    BookFactory(
        user=user,
        title="Short",
        author="Adams",
        pages=90,
        date_started=date(2025, 1, 1),
        status="CMP",
    )
    BookFactory(
        user=user,
        title="Long",
        author="Tolstoy",
        pages=900,
        date_started=date(2025, 2, 1),
        status="RDG",
    )
    assert titles(auth_client.get(LIST_URL, {"sort": sort})) == expected


def test_create(auth_client, user):
    response = auth_client.post(
        CREATE_URL,
        {
            "title": "Dawn",
            "genre": "FIC",
            "status": "CMP",
            "date_started": "2025-01-01",
            "date_finished": "2025-01-10",
        },
    )
    assert response.url == LIST_URL
    book = user.books.get()
    assert (book.title, book.date_finished) == ("Dawn", date(2025, 1, 10))


def test_create_with_errors_shows_the_form_again(auth_client):
    response = auth_client.post(
        CREATE_URL,
        {
            "title": "",
            "genre": "FIC",
            "status": "TBR",
            "date_started": "2025-01-10",
            "date_finished": "2025-01-01",
        },
    )
    assert response.status_code == 200
    assert response.context["form"].errors == {
        "title": ["This field is required."],
        "date_finished": ["Finish date cannot be before start date"],
    }
    assert not Book.objects.exists()


def test_edit_form_is_filled_in(auth_client, user):
    book = BookFactory(user=user, title="Dawn", date_started=date(2025, 1, 1))
    html = auth_client.get(reverse("books:book_update", args=[book.pk])).content.decode()
    assert 'value="Dawn"' in html
    assert 'value="2025-01-01"' in html  # the format a browser's date picker needs


def test_update_returns_to_the_book(auth_client, user):
    book = BookFactory(user=user)
    response = auth_client.post(
        reverse("books:book_update", args=[book.pk]),
        {"title": "Imago", "genre": "FIC", "status": "RDG"},
    )
    assert response.url == reverse("books:book_detail", args=[book.pk])
    book.refresh_from_db()
    assert (book.title, book.status) == ("Imago", "RDG")


def test_delete_asks_first(auth_client, user):
    book = BookFactory(user=user, title="Dawn")
    url = reverse("books:book_delete", args=[book.pk])

    assert "Are you sure" in auth_client.get(url).content.decode()
    assert user.books.exists()

    assert auth_client.post(url).url == LIST_URL
    assert not user.books.exists()
