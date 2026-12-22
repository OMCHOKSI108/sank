from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import decrypt_secret
from app.db.models.user_integration import UserIntegration
from app.repositories import integration_repository
from app.services.integrations import clickup_service
from app.services.integrations.discord_service import (
    create_oauth_state_token,
    decode_oauth_state_token,
)
from tests.helpers import auth_header, create_user


@pytest.fixture
def clickup_env(monkeypatch: pytest.MonkeyPatch) -> None:
    key = Fernet.generate_key().decode("utf-8")
    monkeypatch.setattr("app.core.config.settings.integration_encryption_key", key)
    monkeypatch.setattr("app.core.config.settings.clickup_client_id", "cu-client-123")
    monkeypatch.setattr("app.core.config.settings.clickup_client_secret", "cu-secret")
    monkeypatch.setattr(
        "app.core.config.settings.clickup_redirect_uri",
        "http://127.0.0.1:8000/api/v1/integrations/clickup/callback",
    )

    async def fake_exchange(code: str) -> dict[str, object]:
        assert code == "cu-code-123"
        return {"access_token": "plain-clickup-token"}

    async def fake_user(access_token: str) -> dict[str, object]:
        assert access_token == "plain-clickup-token"
        return {
            "user": {
                "id": 778899,
                "username": "om_clickup",
                "email": "omchoksi99@gmail.com",
            }
        }

    async def fake_teams(access_token: str) -> list[dict[str, object]]:
        assert access_token == "plain-clickup-token"
        return [
            {"id": "111222", "name": "Sank Workspace"},
            {"id": "333444", "name": "Ops Workspace"},
        ]

    monkeypatch.setattr("app.integrations.clickup_client.exchange_code", fake_exchange)
    monkeypatch.setattr("app.integrations.clickup_client.get_current_user", fake_user)
    monkeypatch.setattr("app.integrations.clickup_client.get_authorized_teams", fake_teams)


def test_clickup_connect_returns_authorize_url_with_signed_state(
    client: TestClient,
    db: Session,
    clickup_env: None,
) -> None:
    user = create_user(db)
    assert client.get("/api/v1/integrations/clickup/connect").status_code == 401

    resp = client.get("/api/v1/integrations/clickup/connect", headers=auth_header(user))
    assert resp.status_code == 200
    parsed = urlparse(resp.json()["authorize_url"])
    assert parsed.netloc == "app.clickup.com"
    assert parsed.path == "/api"
    qs = parse_qs(parsed.query)
    assert qs["client_id"] == ["cu-client-123"]
    assert decode_oauth_state_token(qs["state"][0], "clickup") == user.id


def test_clickup_callback_stores_encrypted_token_and_workspaces(
    client: TestClient,
    db: Session,
    clickup_env: None,
) -> None:
    user = create_user(db)
    state = create_oauth_state_token(user.id, "clickup")

    resp = client.get(
        "/api/v1/integrations/clickup/callback",
        params={"code": "cu-code-123", "state": state},
        follow_redirects=False,
    )
    assert resp.status_code == 302
    assert "provider=clickup&status=connected" in resp.headers["location"]

    row = integration_repository.get_by_user_and_provider(db, user.id, "clickup")
    assert isinstance(row, UserIntegration)
    assert row.provider_account_id == "778899"
    assert row.provider_username == "om_clickup"
    assert row.external_workspace_id == "111222"
    assert row.external_workspace_name == "Sank Workspace"
    assert row.refresh_token_encrypted is None
    assert row.expires_at is None
    assert row.access_token_encrypted != "plain-clickup-token"
    assert decrypt_secret(row.access_token_encrypted) == "plain-clickup-token"
    assert clickup_service.get_access_token(db, user.id) == "plain-clickup-token"
    assert row.extra_metadata == {
        "email": "omchoksi99@gmail.com",
        "workspaces": [
            {"id": "111222", "name": "Sank Workspace"},
            {"id": "333444", "name": "Ops Workspace"},
        ],
    }

    listing = client.get("/api/v1/integrations", headers=auth_header(user))
    assert listing.status_code == 200
    body = listing.json()
    assert len(body) == 1
    assert body[0]["provider"] == "clickup"
    assert body[0]["external_workspace_id"] == "111222"
    assert body[0]["external_workspace_name"] == "Sank Workspace"
    assert "access_token" not in str(body)
    assert "plain-clickup-token" not in str(body)
    assert row.access_token_encrypted not in str(body)


def test_clickup_callback_rejects_invalid_wrong_provider_and_expired_state(
    client: TestClient,
    db: Session,
    clickup_env: None,
) -> None:
    user = create_user(db)
    bad = client.get(
        "/api/v1/integrations/clickup/callback",
        params={"code": "cu-code-123", "state": "tampered.jwt.token"},
    )
    assert bad.status_code == 400

    wrong_provider = create_oauth_state_token(user.id, "discord")
    wrong = client.get(
        "/api/v1/integrations/clickup/callback",
        params={"code": "cu-code-123", "state": wrong_provider},
    )
    assert wrong.status_code == 400

    expired = create_oauth_state_token(
        user.id, "clickup", issued_at=datetime.now(UTC) - timedelta(minutes=15)
    )
    exp = client.get(
        "/api/v1/integrations/clickup/callback",
        params={"code": "cu-code-123", "state": expired},
    )
    assert exp.status_code == 400


def test_clickup_disconnect_deletes_integration(
    client: TestClient,
    db: Session,
    clickup_env: None,
) -> None:
    user = create_user(db)
    state = create_oauth_state_token(user.id, "clickup")
    client.get(
        "/api/v1/integrations/clickup/callback",
        params={"code": "cu-code-123", "state": state},
        follow_redirects=False,
    )

    resp = client.delete("/api/v1/integrations/clickup", headers=auth_header(user))
    assert resp.status_code == 200
    assert integration_repository.get_by_user_and_provider(db, user.id, "clickup") is None
    assert (
        client.delete("/api/v1/integrations/clickup", headers=auth_header(user)).status_code == 404
    )
