"""CRUD pages for the reading list. The base classes in `core/views.py` do most of the work."""

from django.urls import reverse_lazy

from core.views import (
    OwnedCreateView,
    OwnedDeleteView,
    OwnedDetailView,
    OwnedListView,
    OwnedUpdateView,
)

from .forms import BookForm
from .models import Book


class BookListView(OwnedListView):
    """The reading list, optionally filtered with `?status=` and ordered with `?sort=`."""

    model = Book
    context_object_name = "books"

    # What `?sort=` accepts: value -> (label in the dropdown, ordering).
    SORTS = {
        "date_started": ("Date Started", ["-date_started", "title"]),
        "date_finished": ("Date Finished", ["-date_finished", "title"]),
        "author": ("Author", ["author", "title"]),
        "pages": ("Pages", ["-pages", "title"]),
        "status": ("Status", ["status", "title"]),
    }

    def get_queryset(self):
        books = super().get_queryset()
        if status := self.request.GET.get("status"):
            books = books.filter(status=status)
        if sort := self.SORTS.get(self.request.GET.get("sort")):
            _, ordering = sort
            books = books.order_by(*ordering)
        return books

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            status_choices=Book.Status.choices,
            sort_choices=[(value, label) for value, (label, _) in self.SORTS.items()],
            **kwargs,
        )


class BookDetailView(OwnedDetailView):
    model = Book


class BookCreateView(OwnedCreateView):
    model = Book
    form_class = BookForm
    success_url = reverse_lazy("books:book_list")


class BookUpdateView(OwnedUpdateView):
    model = Book
    form_class = BookForm


class BookDeleteView(OwnedDeleteView):
    model = Book
    success_url = reverse_lazy("books:book_list")
