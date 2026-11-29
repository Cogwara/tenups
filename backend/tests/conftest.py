import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

from apps.accounts.models import Role, User, UserProfile


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def seeded_db(db):
    call_command("seed_tenups")
    return {
        "admin": User.objects.get(email="admin@tenups.com"),
        "editor": User.objects.get(email="editor@tenups.com"),
        "author": User.objects.get(email="amara.okafor@tenups.com"),
        "reader": User.objects.get(email="reader@tenups.com"),
    }


def auth_client(user) -> APIClient:
    from apps.accounts.services import get_tokens_for_user

    client = APIClient()
    tokens = get_tokens_for_user(user)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
    return client
