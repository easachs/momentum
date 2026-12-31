"""Fixtures available to every test. A test asks for one by naming it as a parameter.

If you know RSpec: a fixture is a `let`, and the factories they use are FactoryBot's Python twin.
"""

import pytest

from core.tests.factories import UserFactory


@pytest.fixture
def user(db):
    """The person using the app. Asking for a user also switches on database access."""
    return UserFactory(username="alex")


@pytest.fixture
def other_user(db):
    """Somebody else, for checking that people cannot reach each other's data."""
    return UserFactory(username="blair")


@pytest.fixture
def auth_client(client, user):
    """A test browser signed in as `user`. Use pytest-django's plain `client` for a visitor."""
    client.force_login(user)
    return client
