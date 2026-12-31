import factory

from books.models import Book
from core.tests.factories import UserFactory


class BookFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Book

    user = factory.SubFactory(UserFactory)
    title = factory.Sequence(lambda n: f"Book {n}")
    author = "Octavia Butler"
