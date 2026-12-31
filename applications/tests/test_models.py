from datetime import date, datetime

import pytest
from django.db import IntegrityError
from django.utils import timezone
from freezegun import freeze_time

from applications.models import Application, Contact, StatusChange

from .factories import ApplicationFactory, ContactFactory

Status = Application.Status


def history(application):
    return list(application.status_changes.values_list("old_status", "new_status"))


class TestStatusHistory:
    def test_starts_empty_on_the_wishlist(self, db):
        assert history(ApplicationFactory(status=Status.WISHLIST)) == []

    def test_created_further_along_counts_as_coming_from_the_wishlist(self, db):
        assert history(ApplicationFactory(status=Status.APPLIED)) == [("wishlist", "applied")]

    def test_records_every_change_in_order(self, db):
        application = ApplicationFactory()
        for status in [Status.APPLIED, Status.INTERVIEWING, Status.OFFERED]:
            application.status = status
            application.save()
        assert history(application) == [
            ("wishlist", "applied"),
            ("applied", "interviewing"),
            ("interviewing", "offered"),
        ]

    def test_ignores_other_edits(self, db):
        application = ApplicationFactory()
        application.notes = "Heard good things"
        application.save()
        assert history(application) == []


@pytest.mark.parametrize(
    ("due", "due_soon", "overdue"),
    [
        (None, False, False),
        (date(2025, 1, 14), True, True),
        (date(2025, 1, 15), True, False),
        (date(2025, 1, 22), True, False),
        (date(2025, 1, 23), False, False),
    ],
)
@freeze_time("2025-01-16 04:00")  # UTC, which is still the evening of the 15th in Denver
def test_due_dates(due, due_soon, overdue):
    application = Application(due=due)
    assert application.is_due_soon() is due_soon
    assert application.is_overdue() is overdue


def test_active_applications_are_the_ones_waiting_on_somebody(user):
    for status in Status:
        ApplicationFactory(user=user, status=status)
    active = user.applications.active().values_list("status", flat=True)
    assert set(active) == {"applied", "interviewing"}


def test_by_due_date_puts_undated_applications_last(user):
    ApplicationFactory(user=user, company="No date")
    ApplicationFactory(user=user, company="Later", due=date(2025, 6, 1))
    ApplicationFactory(user=user, company="Sooner", due=date(2025, 1, 1))
    companies = [application.company for application in user.applications.by_due_date()]
    assert companies == ["Sooner", "Later", "No date"]


def test_summary(user, other_user):
    now = timezone.make_aware(datetime(2025, 1, 20, 12))
    with freeze_time(now) as clock:
        clock.move_to("2025-01-01")
        ApplicationFactory(user=user, status=Status.OFFERED)
        clock.move_to("2025-01-18")
        ApplicationFactory(user=user)
        ApplicationFactory(user=other_user, status=Status.OFFERED)
        clock.move_to(now)
        assert user.applications.summary() == {"total": 2, "week": 1, "offers": 1}


def test_str(user):
    application = ApplicationFactory.build(title="Developer", company="Acme")
    assert str(application) == "Developer at Acme"
    change = StatusChange(application=application, old_status="applied", new_status="offered")
    assert str(change) == "Developer at Acme: applied → offered"
    assert str(Contact(name="Sam", role="recruiter")) == "Sam (Recruiter)"
    assert str(Contact(name="Sam", role="recruiter", company="Acme")) == "Sam (Recruiter at Acme)"


class TestContactUniqueness:
    @pytest.mark.parametrize("field", ["email", "phone"])
    def test_per_user(self, user, other_user, field):
        details = {"email": "sam@example.com"} if field == "email" else {"phone": "555-123-4567"}
        ContactFactory(user=user, **details)
        ContactFactory(user=other_user, **details)
        with pytest.raises(IntegrityError):
            ContactFactory(user=user, **details)

    def test_blanks_are_not_duplicates(self, user):
        ContactFactory.create_batch(2, user=user)
        assert user.contacts.count() == 2


def test_contacts_are_alphabetical(user):
    for name in ["Charlie", "Alice", "Bob"]:
        ContactFactory(user=user, name=name)
    assert [contact.name for contact in user.contacts.all()] == ["Alice", "Bob", "Charlie"]
