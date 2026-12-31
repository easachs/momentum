"""Signing in: Google only, no passwords."""

from urllib.parse import parse_qs, urlsplit

import pytest
from django.urls import NoReverseMatch, reverse


def test_home_sends_visitors_to_the_login_page(client):
    assert client.get("/").url == reverse("account_login")


def test_home_sends_members_to_their_dashboard(auth_client):
    assert auth_client.get("/").url == "/alex/"


def test_login_page_offers_google_and_nothing_else(client, db):
    html = client.get(reverse("account_login")).content.decode()
    assert "Continue with Google" in html
    assert reverse("google_login") in html
    assert "<input" not in html


def test_login_page_remembers_where_you_were_going(client, db):
    response = client.get(reverse("habits:habit_list"), follow=True)
    assert "next=%2Fhabits%2F" in response.content.decode()


def test_google_login_redirects_to_google(client, db):
    url = urlsplit(client.get(reverse("google_login")).url)
    params = parse_qs(url.query)
    assert url.netloc == "accounts.google.com"
    assert params["client_id"] == ["test-client-id"]
    # This path is registered in the Google Cloud console, so changing it breaks sign-in.
    assert urlsplit(params["redirect_uri"][0]).path == "/accounts/google/login/callback/"


def test_password_sign_up_is_switched_off(client, db):
    with pytest.raises(NoReverseMatch):
        reverse("account_signup")
    assert client.get("/accounts/signup/").status_code == 404


def test_admin_uses_the_same_login(client, db):
    response = client.get("/admin/", follow=True)
    assert response.redirect_chain[-1][0].startswith(reverse("account_login"))


def test_admin_is_for_staff_only(auth_client):
    assert auth_client.get("/admin/", follow=True).status_code == 403
