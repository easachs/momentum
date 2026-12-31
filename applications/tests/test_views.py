"""Applications and contacts. Who may see them is covered by core/tests/test_access_control.py."""

import pytest
from django.urls import reverse
from freezegun import freeze_time

from .factories import ApplicationFactory, ContactFactory

LIST_URL = reverse("applications:application_list")
CONTACT_CREATE_URL = reverse("applications:contact_create")
APPLICATION_DATA = {"company": "Acme", "title": "Developer", "status": "applied"}


def companies(response):
    return [application.company for application in response.context["applications"]]


class TestList:
    def test_filters_by_status(self, auth_client, user):
        ApplicationFactory(user=user, company="Dreaming", status="wishlist")
        ApplicationFactory(user=user, company="Waiting", status="applied")
        assert companies(auth_client.get(LIST_URL, {"status": "applied"})) == ["Waiting"]
        assert len(companies(auth_client.get(LIST_URL, {"status": "all"}))) == 2

    def test_only_offers_filters_that_would_find_something(self, auth_client, user):
        ApplicationFactory(user=user, status="offered")
        ApplicationFactory(user=user, status="applied")
        # The current filter must not narrow the choices, or you could never switch.
        response = auth_client.get(LIST_URL, {"status": "applied"})
        assert response.context["status_choices"] == [
            ("applied", "Applied"),
            ("offered", "Offered"),
        ]

    def test_includes_contacts(self, auth_client, user):
        ContactFactory(user=user, name="Sam Lee")
        assert "Sam Lee" in auth_client.get(LIST_URL).content.decode()


class TestApplications:
    def test_create(self, auth_client, user):
        response = auth_client.post(reverse("applications:application_create"), APPLICATION_DATA)
        assert response.url == LIST_URL
        assert user.applications.get().company == "Acme"

    def test_link_may_omit_https(self, auth_client, user):
        data = APPLICATION_DATA | {"link": "example.com/jobs/1"}
        auth_client.post(reverse("applications:application_create"), data)
        assert user.applications.get().link == "https://example.com/jobs/1"

    @freeze_time("2025-01-15 12:00")
    def test_detail_shows_history_and_due_date(self, auth_client, user):
        application = ApplicationFactory(user=user, due="2025-01-01")
        application.status = "applied"
        application.save()
        html = auth_client.get(application.get_absolute_url()).content.decode()
        assert "(Overdue)" in html
        assert "Status changed from" in html

    def test_update_returns_to_the_application(self, auth_client, user):
        application = ApplicationFactory(user=user)
        url = reverse("applications:application_update", args=[application.pk])
        response = auth_client.post(url, APPLICATION_DATA)
        assert response.url == application.get_absolute_url()
        assert application.status_changes.get().new_status == "applied"

    def test_delete(self, auth_client, user):
        application = ApplicationFactory(user=user)
        url = reverse("applications:application_delete", args=[application.pk])
        assert auth_client.post(url).url == LIST_URL
        assert not user.applications.exists()


class TestContacts:
    def test_create(self, auth_client, user):
        response = auth_client.post(CONTACT_CREATE_URL, {"name": "Sam", "role": "recruiter"})
        assert response.url == LIST_URL
        contact = user.contacts.get()
        # Stored as NULL, not "", so that several contacts can leave these blank.
        assert (contact.email, contact.phone) == (None, None)

    @pytest.mark.parametrize(
        ("details", "message"),
        [
            ({"email": "sam@example.com"}, "You already have a contact with this email."),
            ({"phone": "555-123-4567"}, "You already have a contact with this phone number."),
        ],
    )
    def test_duplicates_are_explained(self, auth_client, user, details, message):
        ContactFactory(user=user, **details)
        other = ContactFactory(user=user)
        data = {"name": "Sam", "role": "recruiter"} | details

        created = auth_client.post(CONTACT_CREATE_URL, data)
        updated = auth_client.post(reverse("applications:contact_update", args=[other.pk]), data)

        for response in [created, updated]:
            assert response.status_code == 200
            assert message in response.content.decode()

    def test_saving_a_contact_unchanged_is_not_a_duplicate(self, auth_client, user):
        contact = ContactFactory(user=user, email="sam@example.com")
        response = auth_client.post(
            reverse("applications:contact_update", args=[contact.pk]),
            {"name": "Sam", "role": "recruiter", "email": "sam@example.com"},
        )
        assert response.url == contact.get_absolute_url()

    def test_delete(self, auth_client, user):
        contact = ContactFactory(user=user)
        url = reverse("applications:contact_delete", args=[contact.pk])
        assert auth_client.post(url).url == LIST_URL
        assert not user.contacts.exists()
