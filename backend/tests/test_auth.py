import pytest
from apps.accounts.models import User


@pytest.mark.django_db
def test_register_login_refresh_logout_jwt_rotation(api_client):
    # Register new reader
    res = api_client.post(
        "/api/v1/auth/register/",
        {
            "email": "newreader@tenups.test",
            "username": "new_reader_01",
            "password": "StrongPassword2026!",
            "first_name": "Ada",
            "last_name": "Lovelace",
        },
        format="json",
    )
    assert res.status_code == 201
    assert res.data["user"]["email"] == "newreader@tenups.test"
    assert res.data["user"]["role_slug"] == "registered_reader"
    assert "access" in res.data["tokens"]
    assert "refresh" in res.data["tokens"]

    # Access /auth/me/
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['tokens']['access']}")
    me = api_client.get("/api/v1/auth/me/")
    assert me.status_code == 200
    assert me.data["full_name"] == "Ada Lovelace"

    # Refresh token rotates and blacklists old token
    old_refresh = res.data["tokens"]["refresh"]
    ref = api_client.post("/api/v1/auth/refresh/", {"refresh": old_refresh}, format="json")
    assert ref.status_code == 200
    assert "access" in ref.data
    new_refresh = ref.data["refresh"]
    assert new_refresh != old_refresh

    # Reusing rotated refresh token must fail
    reuse = api_client.post("/api/v1/auth/refresh/", {"refresh": old_refresh}, format="json")
    assert reuse.status_code == 401

    # Logout blacklists new refresh token
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {ref.data['access']}")
    out = api_client.post("/api/v1/auth/logout/", {"refresh": new_refresh}, format="json")
    assert out.status_code == 200

    # Password reset endpoint succeeds without leaking user existence
    pr = api_client.post("/api/v1/auth/password-reset/", {"email": "newreader@tenups.test"}, format="json")
    assert pr.status_code == 200


@pytest.mark.django_db
def test_invalid_login_returns_structured_error(api_client, seeded_db):
    res = api_client.post(
        "/api/v1/auth/login/",
        {"email": "reader@tenups.com", "password": "WrongPassword!"},
        format="json",
    )
    assert res.status_code == 400
    assert "error" in res.data
    assert res.data["error"]["code"] == "validation_error"
