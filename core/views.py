"""Base classes for the CRUD pages in every app, plus the root page.

Each `Owned*View` is Django's generic view of the same name with two guarantees added:

* you must be signed in (`before_action :authenticate_user!`), and
* you can only reach your own records (`current_user.books.find(params[:id])`); anybody else's is
  a 404.

A subclass usually needs nothing but a `model`. Django derives the template from it: a detail view
with `model = Book` renders `books/book_detail.html` and passes it `book`.
"""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponseRedirect
from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView


class OwnedMixin(LoginRequiredMixin):
    """Requires sign-in and limits the view to the current user's records."""

    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user)


class OwnedListView(OwnedMixin, ListView):
    pass


class OwnedDetailView(OwnedMixin, DetailView):
    pass


class OwnedCreateView(OwnedMixin, CreateView):
    """Creates a record owned by the current user. Set `success_url` to choose where to go next."""

    def get_form_kwargs(self):
        # Like `current_user.books.build`: the record has its owner before the form validates it.
        return super().get_form_kwargs() | {"instance": self.model(user=self.request.user)}


class OwnedUpdateView(OwnedMixin, UpdateView):
    """Edits a record, then redirects to its `get_absolute_url()`."""


class OwnedDeleteView(OwnedMixin, DeleteView):
    """Asks for confirmation on GET and deletes on POST."""


def home(request):
    """`/` has no page of its own: go to your dashboard, or to the sign-in page."""
    if request.user.is_authenticated:
        return redirect("social:dashboard", username=request.user.username)
    return redirect("account_login")


def redirect_back(request, fallback):
    """Return to the page the user came from, like `redirect_back(fallback_location:)` in Rails.

    The address comes from a request header, so it is only trusted when it points at this site.
    """
    previous = request.headers.get("Referer", "")
    if url_has_allowed_host_and_scheme(previous, allowed_hosts={request.get_host()}):
        return HttpResponseRedirect(previous)
    return redirect(fallback)
