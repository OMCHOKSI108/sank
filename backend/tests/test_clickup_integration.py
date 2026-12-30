import asyncio
import json
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import decrypt_secret
from app.db.models.user_integration import UserIntegration
from app.repositories import integration_repository
from app.services.integrations import oauth_providers
from app.services.integrations.oauth_state import (
    create_state_token,
    decode_state_token,
    reset_consumed_state_jtis,
)
from tests.helpers import auth_header, create_user, create_workspace_for_user


class _FakeResp:
    def __init__(self, status_code: int, data: object) -> None:
        self.status_code = status_code
        self._data = data
        self.content = json.dumps(data).encode("utf-8")

    def json(self) -> object:
        return self._data


@pytest.fixture
def clickup_env(monkeypatch: pytest.MonkeyPatch) -> dict[str, object]:
    reset_consumed_state_jtis()
    key = Fernet.generate_key().decode("utf-8")
    monkeypatch.setattr("app.core.config.settings.integration_encryption_key", key)
    monkeypatch.setattr("app.core.config.settings.clickup_client_id", "cu-client-123")
    monkeypatch.setattr("app.core.config.settings.clickup_client_secret", "cu-secret")
    monkeypatch.setattr(
        "app.core.config.settings.clickup_redirect_uri",
        "http://127.0.0.1:8000/api/v1/integrations/clickup/callback",
    )
    calls: dict[str, object] = {"user_calls": 0}

    async def fake_request(method: str, url: str, **kwargs: object) -> _FakeResp:
        calls["json_body"] = kwargs.get("json_body")
        return _FakeResp(200, {"access_token": "plain-clickup-token"})

    async def fake_user(access_token: str) -> dict[str, object]:
        assert access_token == "plain-clickup-token"
        calls["user_calls"] = int(calls["user_calls"]) + 1
        return {"user": {"id": 778899, "username": "om_clickup", "email": "omchoksi99@gmail.com"}}

    async def fake_teams(access_token: str) -> list[dict[str, object]]:
        assert access_token == "plain-clickup-token"
        return [
            {"id": "111222", "name": "Sank Workspace"},
            {"id": "333444", "name": "Ops Workspace"},
        ]

    monkeypatch.setattr("app.services.integrations.oauth_providers.request_with_retry", fake_request)
    monkeypatch.setattr("app.integrations.clickup.client.get_current_user", fake_user)
    monkeypatch.setattr("app.integrations.clickup.client.get_authorized_teams", fake_teams)
    return calls


def test_clickup_connect_returns_authorize_url_with_signed_state(
    client: TestClient,
    db: Session,
    clickup_env: dict[str, object],
) -> None:
    user = create_user(db)
    ws = create_workspace_for_user(db, user)
    assert client.get("/api/v1/integrations/clickup/connect").status_code == 401

    resp = client.get("/api/v1/integrations/clickup/connect", headers=auth_header(user))
    assert resp.status_code == 200
    parsed = urlparse(resp.json()["authorize_url"])
    assert parsed.netloc == "app.clickup.com" and parsed.path == "/api"
    qs = parse_qs(parsed.query)
    assert qs["client_id"] == ["cu-client-123"]
    uid, ws_id, _, _, _ = decode_state_token(qs["state"][0], "clickup")
    assert uid == user.id and ws_id == ws.id


def test_clickup_callback_stores_encrypted_token_and_workspaces(
    client: TestClient,
    db: Session,
    clickup_env: dict[str, object],
) -> None:
    user = create_user(db)
    ws = create_workspace_for_user(db, user)
    state = create_state_token(user=user, provider="clickup")

    resp = client.get(
        "/api/v1/integrations/clickup/callback",
        params={"code": "cu-code-123", "state": state},
        follow_redirects=False,
    )
    assert resp.status_code == 302
    assert "/member-setup/integrations?provider=clickup&status=connected" in resp.headers["location"]
    assert clickup_env["json_body"] == {
        "client_id": "cu-client-123",
        "client_secret": "cu-secret",
        "code": "cu-code-123",
    }

    row = integration_repository.get_by_user_and_provider(db, user.id, "clickup")
    assert isinstance(row, UserIntegration)
    assert row.workspace_id == ws.id and row.connected_at is not None
    assert row.provider_account_id == "778899"
    assert row.external_workspace_id == "111222"
    assert row.external_workspace_name == "Sank Workspace"
    assert decrypt_secret(row.access_token_encrypted) == "plain-clickup-token"
    assert asyncio.run(oauth_providers.get_valid_access_token(db, user.id, "clickup")) == "plain-clickup-token"
    assert row.extra_metadata == {
        "email": "omchoksi99@gmail.com",
        "workspaces": [
            {"id": "111222", "name": "Sank Workspace"},
            {"id": "333444", "name": "Ops Workspace"},
        ],
    }

    verify = client.get("/api/v1/integrations/clickup/verify", headers=auth_header(user))
    assert verify.status_code == 200 and verify.json()["verified"] is True
    assert clickup_env["user_calls"] == 2


def test_clickup_callback_rejects_bad_state_and_disconnects(
    client: TestClient,
    db: Session,
    clickup_env: dict[str, object],
) -> None:
    user = create_user(db)
    create_workspace_for_user(db, user)

    bad = client.get(
        "/api/v1/integrations/clickup/callback",
        params={"code": "cu-code-123", "state": "tampered.jwt.token"},
        follow_redirects=False,
    )
    assert bad.status_code == 302 and "status=error" in bad.headers["location"]

    expired = create_state_token(
        user=user, provider="clickup", issued_at=datetime.now(UTC) - timedelta(minutes=15)
    )
    exp = client.get(
        "/api/v1/integrations/clickup/callback",
        params={"code": "cu-code-123", "state": expired},
        follow_redirects=False,
    )
    assert exp.status_code == 302 and "status=error" in exp.headers["location"]

    valid = create_state_token(user=user, provider="clickup")
    client.get(
        "/api/v1/integrations/clickup/callback",
        params={"code": "cu-code-123", "state": valid},
        follow_redirects=False,
    )
    assert client.delete("/api/v1/integrations/clickup", headers=auth_header(user)).status_code == 200
    assert integration_repository.get_by_user_and_provider(db, user.id, "clickup") is None
    assert client.delete("/api/v1/integrations/clickup", headers=auth_header(user)).status_code == 404
