import pytest
from django.contrib.auth.hashers import identify_hasher
from django.test import Client


@pytest.mark.django_db
def test_health():
    client = Client()
    res = client.get("/api/v1/health/")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"
    assert "X-Request-ID" in res.headers


@pytest.mark.django_db
def test_register_login_uses_argon2():
    client = Client()
    res = client.post(
        "/api/v1/auth/register/",
        data={
            "email": "user@example.com",
            "username": "user1",
            "password": "Str0ng-Passw0rd!",
            "display_name": "User One",
        },
        content_type="application/json",
    )
    assert res.status_code == 201, res.content
    from apps.accounts.models import User

    user = User.objects.get(email="user@example.com")
    assert identify_hasher(user.password).algorithm == "argon2"

    client.post("/api/v1/auth/logout/")
    login = client.post(
        "/api/v1/auth/login/",
        data={"email": "user@example.com", "password": "Str0ng-Passw0rd!"},
        content_type="application/json",
    )
    assert login.status_code == 200
    me = client.get("/api/v1/auth/me/")
    assert me.status_code == 200
    assert me.json()["email"] == "user@example.com"


@pytest.mark.django_db
def test_tools_catalog():
    client = Client()
    res = client.get("/api/v1/tools/")
    assert res.status_code == 200
    ids = {t["id"] for t in res.json()["tools"]}
    assert {
        "merge_pdf",
        "split_pdf",
        "rotate_pdf",
        "compress_pdf",
        "remove_pages",
        "extract_pages",
        "organize_pdf",
        "images_to_pdf",
        "pdf_to_images",
        "protect_pdf",
        "unlock_pdf",
    } <= ids
