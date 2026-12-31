import pytest
from django.db import IntegrityError

from core.tests.factories import UserFactory
from social.models import Badge, Friendship

from .factories import FriendshipFactory

pytestmark = pytest.mark.django_db


class TestFriendshipQueries:
    def test_between_ignores_direction(self, user, other_user):
        friendship = FriendshipFactory(sender=user, receiver=other_user)
        FriendshipFactory(sender=user)
        FriendshipFactory(receiver=other_user)
        assert Friendship.objects.between(user, other_user).get() == friendship
        assert Friendship.objects.between(other_user, user).get() == friendship

    def test_involving(self, user):
        sent, received = FriendshipFactory(sender=user), FriendshipFactory(receiver=user)
        FriendshipFactory()
        assert set(Friendship.objects.involving(user)) == {sent, received}

    def test_by_status(self):
        pending, accepted = FriendshipFactory(), FriendshipFactory(status="accepted")
        FriendshipFactory(status="declined")
        assert Friendship.objects.pending().get() == pending
        assert Friendship.objects.accepted().get() == accepted


def test_other_user():
    friendship = FriendshipFactory()
    assert friendship.other_user(friendship.sender) == friendship.receiver
    assert friendship.other_user(friendship.receiver) == friendship.sender


def test_only_the_person_who_declined_can_ask_again():
    friendship = FriendshipFactory()
    assert not friendship.blocks_request_from(friendship.sender)
    friendship.decline()
    assert friendship.blocks_request_from(friendship.sender)
    assert not friendship.blocks_request_from(friendship.receiver)


def test_no_duplicate_requests(user, other_user):
    FriendshipFactory(sender=user, receiver=other_user)
    with pytest.raises(IntegrityError):
        FriendshipFactory(sender=user, receiver=other_user)


def test_nobody_befriends_themselves(user):
    with pytest.raises(IntegrityError):
        FriendshipFactory(sender=user, receiver=user)


def test_str():
    alex = UserFactory(username="alex-1")
    assert str(FriendshipFactory(sender=alex)).startswith("alex-1 -> ")
    assert str(Badge(user=alex, badge_type="first_friend")) == "Made a Friend - alex-1"
