import asyncio
import json
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse

import httpx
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
        self.headers: dict[str, str] = {}

    def json(self) -> object:
        return self._data

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            req = httpx.Request("POST", "https://discord.com/api/v10/oauth2/token")
            raise httpx.HTTPStatusError("error", request=req, response=httpx.Response(self.status_code))


@pytest.fixture
def discord_env(monkeypatch: pytest.MonkeyPatch) -> dict[str, object]:
    reset_consumed_state_jtis()
    key = Fernet.generate_key().decode("utf-8")
    monkeypatch.setattr("app.core.config.settings.integration_encryption_key", key)
    monkeypatch.setattr("app.core.config.settings.discord_client_id", "123456789")
    monkeypatch.setattr("app.core.config.settings.discord_client_secret", "test-secret")
    monkeypatch.setattr(
        "app.core.config.settings.discord_redirect_uri",
        "http://127.0.0.1:8000/api/v1/integrations/discord/callback",
    )
    calls: dict[str, object] = {"revoked": [], "refreshed": 0, "profile_status": 200}

    async def fake_request(method: str, url: str, **kwargs: object) -> _FakeResp:
        calls["last_token_data"] = kwargs.get("data")
        return _FakeResp(
            200,
            {
                "access_token": "plain-access-token",
                "refresh_token": "plain-refresh-token",
                "token_type": "Bearer",
                "expires_in": 604800,
                "scope": "identify guilds",
            },
        )

    async def fake_refresh(refresh_token: str) -> dict[str, object]:
        calls["refreshed"] = int(calls["refreshed"]) + 1
        calls["refresh_input"] = refresh_token
        return {
            "access_token": "refreshed-access-token",
            "refresh_token": "refreshed-refresh-token",
            "token_type": "Bearer",
            "expires_in": 604800,
            "scope": "identify guilds",
        }

    async def fake_revoke(token: str) -> None:
        calls["revoked"].append(token)  # type: ignore[union-attr]

    async def fake_profile(access_token: str) -> dict[str, object]:
        calls["profile_calls"] = int(calls.get("profile_calls", 0)) + 1
        status = int(calls["profile_status"])
        if status >= 400:
            req = httpx.Request("GET", "https://discord.com/api/v10/users/@me")
            raise httpx.HTTPStatusError("unauth", request=req, response=httpx.Response(status))
        return {"id": "9988776655", "username": "om_discord", "avatar": "abc123"}

    monkeypatch.setattr("app.services.integrations.oauth_providers.request_with_retry", fake_request)
    monkeypatch.setattr("app.integrations.discord.oauth_client.refresh_access_token", fake_refresh)
    monkeypatch.setattr("app.integrations.discord.oauth_client.revoke_token", fake_revoke)
    monkeypatch.setattr("app.integrations.discord.oauth_client.get_current_user", fake_profile)
    return calls


def test_connect_uses_pkce_and_workspace_state(
    client: TestClient, db: Session, discord_env: dict[str, object]
) -> None:
    user = create_user(db)
    assert client.get("/api/v1/integrations/discord/connect").status_code == 401
    assert client.get("/api/v1/integrations/discord/connect", headers=auth_header(user)).status_code == 409

    ws = create_workspace_for_user(db, user)
    resp = client.get("/api/v1/integrations/discord/connect", headers=auth_header(user))
    assert resp.status_code == 200
    parsed = urlparse(resp.json()["authorize_url"])
    qs = parse_qs(parsed.query)
    assert parsed.netloc == "discord.com"
    assert qs["scope"] == ["identify guilds"]
    assert qs["code_challenge_method"] == ["S256"]
    assert qs["code_challenge"][0]
    uid, ws_id, verifier, jti, _ = decode_state_token(qs["state"][0], "discord")
    assert uid == user.id and ws_id == ws.id and verifier and jti
    assert client.get("/api/v1/integrations/unknown_app/connect", headers=auth_header(user)).status_code == 422


def test_callback_stores_encrypted_tokens_scopes_and_guild(
    client: TestClient, db: Session, discord_env: dict[str, object]
) -> None:
    user = create_user(db)
    ws = create_workspace_for_user(db, user)
    state = create_state_token(user=user, provider="discord", code_verifier="pkce-verifier-123")

    resp = client.get(
        "/api/v1/integrations/discord/callback",
        params={"code": "auth-code-123", "state": state, "guild_id": "guild-42"},
        follow_redirects=False,
    )
    assert resp.status_code == 302
    assert "/member-setup/integrations?provider=discord&status=connected" in resp.headers["location"]
    assert discord_env["last_token_data"]["code_verifier"] == "pkce-verifier-123"  # type: ignore[index]

    row = integration_repository.get_by_user_and_provider(db, user.id, "discord")
    assert isinstance(row, UserIntegration)
    assert row.workspace_id == ws.id and row.connected_at is not None
    assert row.provider_account_id == "9988776655" and row.external_workspace_id == "guild-42"
    assert row.scopes == "identify guilds" and row.extra_metadata == {"avatar": "abc123"}
    assert decrypt_secret(row.access_token_encrypted) == "plain-access-token"
    assert decrypt_secret(row.refresh_token_encrypted or "") == "plain-refresh-token"

    replay = client.get(
        "/api/v1/integrations/discord/callback",
        params={"code": "auth-code-123", "state": state},
        follow_redirects=False,
    )
    assert replay.status_code == 302 and "status=error" in replay.headers["location"]


def test_verify_calls_upstream_and_marks_expired_on_401(
    client: TestClient, db: Session, discord_env: dict[str, object]
) -> None:
    user = create_user(db)
    create_workspace_for_user(db, user)
    state = create_state_token(user=user, provider="discord")
    client.get("/api/v1/integrations/discord/callback", params={"code": "c", "state": state}, follow_redirects=False)

    ok_resp = client.get("/api/v1/integrations/discord/verify", headers=auth_header(user))
    assert ok_resp.status_code == 200 and ok_resp.json()["verified"] is True
    assert discord_env["profile_calls"] == 2

    discord_env["profile_status"] = 401
    bad_resp = client.get("/api/v1/integrations/discord/verify", headers=auth_header(user))
    assert bad_resp.status_code == 200
    assert bad_resp.json()["verified"] is False and bad_resp.json()["status"] == "expired"


def test_refresh_and_disconnect_revoke_upstream(
    client: TestClient, db: Session, discord_env: dict[str, object]
) -> None:
    user = create_user(db)
    create_workspace_for_user(db, user)
    state = create_state_token(user=user, provider="discord")
    client.get("/api/v1/integrations/discord/callback", params={"code": "c", "state": state}, follow_redirects=False)
    row = integration_repository.get_by_user_and_provider(db, user.id, "discord")
    assert row is not None
    row.expires_at = datetime.now(UTC) + timedelta(seconds=30)
    db.commit()

    assert asyncio.run(oauth_providers.get_valid_access_token(db, user.id, "discord")) == "refreshed-access-token"
    assert discord_env["refreshed"] == 1 and discord_env["refresh_input"] == "plain-refresh-token"

    resp = client.delete("/api/v1/integrations/discord", headers=auth_header(user))
    assert resp.status_code == 200 and discord_env["revoked"] == ["refreshed-access-token"]
    assert integration_repository.get_by_user_and_provider(db, user.id, "discord") is None
