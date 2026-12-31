import factory

from core.tests.factories import UserFactory
from social.models import Friendship


class FriendshipFactory(factory.django.DjangoModelFactory):
    """A pending friend request. Pass `status="accepted"` for a friendship."""

    class Meta:
        model = Friendship

    sender = factory.SubFactory(UserFactory)
    receiver = factory.SubFactory(UserFactory)
