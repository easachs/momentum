"""Making, answering and ending friendships."""

import pytest
from django.contrib.messages import get_messages
from django.urls import reverse

from social.models import Friendship

from .factories import FriendshipFactory

LIST_URL = reverse("social:friends_list")


def request_url(user):
    return reverse("social:send_friend_request", args=[user.username])


def answer_url(friendship, action):
    return reverse("social:handle_friend_request", args=[friendship.pk, action])


def unfriend_url(friendship):
    return reverse("social:unfriend", args=[friendship.pk])


def message(response):
    """The text of the one flash message set by `response`."""
    (flash,) = get_messages(response.wsgi_request)
    return str(flash)


class TestAsking:
    def test_creates_a_pending_request(self, auth_client, user, other_user):
        response = auth_client.post(request_url(other_user))
        assert response.url == reverse("social:dashboard", args=["blair"])
        assert message(response) == "Friend request sent to blair! 🤝"
        friendship = Friendship.objects.get()
        assert (friendship.sender, friendship.receiver) == (user, other_user)
        assert friendship.status == "pending"

    def test_not_yourself(self, auth_client, user):
        response = auth_client.post(request_url(user))
        assert message(response) == "You can't send a friend request to yourself!"
        assert not Friendship.objects.exists()

    @pytest.mark.parametrize("they_asked_first", [True, False])
    @pytest.mark.parametrize(
        ("status", "text"),
        [("pending", "already have a pending request"), ("accepted", "already friends")],
    )
    def test_not_twice(self, auth_client, user, other_user, they_asked_first, status, text):
        sender, receiver = (other_user, user) if they_asked_first else (user, other_user)
        FriendshipFactory(sender=sender, receiver=receiver, status=status)
        assert text in message(auth_client.post(request_url(other_user)))
        assert Friendship.objects.get().status == status

    def test_not_after_they_declined(self, auth_client, user, other_user):
        FriendshipFactory(sender=user, receiver=other_user).decline()
        response = auth_client.post(request_url(other_user))
        assert message(response) == "Cannot send friend request to blair"
        assert Friendship.objects.get().status == "declined"

    def test_after_you_declined_you_may_change_your_mind(self, auth_client, user, other_user):
        FriendshipFactory(sender=other_user, receiver=user).decline()
        auth_client.post(request_url(other_user))
        friendship = Friendship.objects.get()
        assert (friendship.sender, friendship.status) == (user, "pending")

    def test_unknown_user(self, auth_client):
        assert auth_client.post("/friend-request/nobody/").status_code == 404


class TestAnswering:
    @pytest.mark.parametrize(
        ("action", "status", "text"),
        [
            ("accept", "accepted", "You are now friends with blair! 🎉"),
            ("decline", "declined", "Friend request from blair declined"),
        ],
    )
    def test_answer(self, auth_client, user, other_user, action, status, text):
        friendship = FriendshipFactory(sender=other_user, receiver=user)
        response = auth_client.post(answer_url(friendship, action))
        assert response.url == reverse("social:dashboard", args=["alex"])
        assert message(response) == text
        friendship.refresh_from_db()
        assert friendship.status == status

    def test_you_cannot_accept_your_own_request(self, auth_client, user):
        friendship = FriendshipFactory(sender=user)
        assert auth_client.post(answer_url(friendship, "accept")).status_code == 404
        friendship.refresh_from_db()
        assert friendship.status == "pending"

    def test_only_once(self, auth_client, user):
        friendship = FriendshipFactory(receiver=user, status="declined")
        assert auth_client.post(answer_url(friendship, "accept")).status_code == 404

    def test_only_accept_or_decline(self, auth_client, user):
        friendship = FriendshipFactory(receiver=user)
        assert auth_client.post(f"/handle-request/{friendship.pk}/delete/").status_code == 404

    def test_dashboard_offers_both(self, auth_client, user, other_user):
        friendship = FriendshipFactory(sender=other_user, receiver=user)
        html = auth_client.get(reverse("social:dashboard", args=["alex"])).content.decode()
        assert "blair wants to be your friend" in html
        assert answer_url(friendship, "accept") in html
        assert answer_url(friendship, "decline") in html


class TestUnfriending:
    @pytest.mark.parametrize("they_asked", [True, False])
    def test_either_side_can(self, auth_client, user, other_user, they_asked):
        sender, receiver = (other_user, user) if they_asked else (user, other_user)
        friendship = FriendshipFactory(sender=sender, receiver=receiver, status="accepted")
        response = auth_client.post(unfriend_url(friendship))
        assert response.url == reverse("social:dashboard", args=["alex"])
        assert message(response) == "You are no longer friends with blair"
        assert not Friendship.objects.exists()

    def test_not_other_peoples_friendships(self, auth_client):
        friendship = FriendshipFactory(status="accepted")
        assert auth_client.post(unfriend_url(friendship)).status_code == 404

    def test_does_not_erase_a_declined_request(self, auth_client, user):
        """Otherwise unfriending would be a way around having been declined."""
        friendship = FriendshipFactory(sender=user, status="declined")
        assert auth_client.post(unfriend_url(friendship)).status_code == 404


def test_friends_list(auth_client, user):
    asked, was_asked = (
        FriendshipFactory(sender=user, status="accepted"),
        FriendshipFactory(receiver=user, status="accepted"),
    )
    incoming, outgoing = FriendshipFactory(receiver=user), FriendshipFactory(sender=user)
    FriendshipFactory()

    context = auth_client.get(LIST_URL).context
    assert context["friends"] == [(asked, asked.receiver), (was_asked, was_asked.sender)]
    assert list(context["incoming_requests"]) == [incoming]
    assert list(context["outgoing_requests"]) == [outgoing]


@pytest.mark.parametrize("signed_in", [True, False])
def test_changes_need_a_signed_in_post(client, user, other_user, signed_in):
    friendship = FriendshipFactory(sender=other_user, receiver=user)
    urls = [request_url(other_user), answer_url(friendship, "accept"), unfriend_url(friendship)]
    if signed_in:
        client.force_login(user)
    for url in urls:
        if signed_in:
            assert client.get(url).status_code == 405
        else:
            assert client.post(url).url.startswith("/accounts/login/")
    friendship.refresh_from_db()
    assert friendship.status == "pending"
