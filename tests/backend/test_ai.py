import pytest
from django.test import Client, override_settings


@pytest.mark.django_db
@override_settings(ENABLE_LOCAL_AI=False)
def test_ai_status_disabled():
    client = Client()
    assert (
        client.post(
            "/api/v1/auth/register/",
            data={"email": "ai@example.com", "username": "aiuser", "password": "Str0ng-Passw0rd!"},
            content_type="application/json",
        ).status_code
        == 201
    )
    res = client.get("/api/v1/ai/status/")
    assert res.status_code == 200
    body = res.json()
    assert body["enabled"] is False
    assert body["available"] is False


@pytest.mark.django_db
@override_settings(ENABLE_LOCAL_AI=False)
def test_ai_chat_disabled_returns_503():
    client = Client()
    assert (
        client.post(
            "/api/v1/auth/register/",
            data={"email": "ai2@example.com", "username": "aiuser2", "password": "Str0ng-Passw0rd!"},
            content_type="application/json",
        ).status_code
        == 201
    )
    res = client.post(
        "/api/v1/ai/chat/",
        data={"prompt": "Hello"},
        content_type="application/json",
    )
    assert res.status_code == 503
    assert res.json()["error"]["code"] == "AI_DISABLED"
