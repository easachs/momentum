from datetime import date

import pytest
from django.core.exceptions import ValidationError

from books.models import Book

from .factories import BookFactory


def test_str_shows_title_and_status():
    assert str(Book(title="Kindred")) == "Kindred (To Be Read)"


def test_only_a_title_and_owner_are_needed(user):
    book = Book.objects.create(user=user, title="Kindred")
    book.full_clean()
    assert book.genre == Book.Genre.FICTION
    assert book.status == Book.Status.TO_BE_READ


@pytest.mark.parametrize(
    ("field", "value"),
    [("rating", 0), ("rating", 6), ("status", "NOPE"), ("genre", "NOPE"), ("pages", -1)],
)
def test_rejects_invalid_values(db, field, value):
    book = BookFactory()
    setattr(book, field, value)
    with pytest.raises(ValidationError) as error:
        book.full_clean()
    assert field in error.value.message_dict


def test_cannot_finish_before_starting(db):
    book = BookFactory(date_started=date(2025, 3, 2))
    book.date_finished = date(2025, 3, 1)
    with pytest.raises(ValidationError, match="cannot be before start date"):
        book.full_clean()

    book.date_finished = date(2025, 3, 2)
    book.full_clean()  # finishing the same day is fine
