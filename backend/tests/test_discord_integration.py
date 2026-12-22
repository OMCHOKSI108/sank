import asyncio
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import decrypt_secret
from app.db.models.user_integration import UserIntegration
from app.repositories import integration_repository
from app.services.integrations import discord_service
from tests.helpers import auth_header, create_user


@pytest.fixture
def discord_env(monkeypatch: pytest.MonkeyPatch) -> dict[str, object]:
    key = Fernet.generate_key().decode("utf-8")
    monkeypatch.setattr("app.core.config.settings.integration_encryption_key", key)
    monkeypatch.setattr("app.core.config.settings.discord_client_id", "123456789")
    monkeypatch.setattr("app.core.config.settings.discord_client_secret", "test-secret")
    monkeypatch.setattr(
        "app.core.config.settings.discord_redirect_uri",
        "http://127.0.0.1:8000/api/v1/integrations/discord/callback",
    )
    calls: dict[str, object] = {"revoked": [], "refreshed": 0}

    async def fake_exchange(code: str) -> dict[str, object]:
        calls["code"] = code
        return {
            "access_token": "plain-access-token",
            "refresh_token": "plain-refresh-token",
            "token_type": "Bearer",
            "expires_in": 604800,
            "scope": "identify guilds",
        }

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
        assert access_token == "plain-access-token"
        return {"id": "9988776655", "username": "om_discord", "avatar": "abc123"}

    monkeypatch.setattr("app.integrations.discord_client.exchange_code", fake_exchange)
    monkeypatch.setattr("app.integrations.discord_client.refresh_access_token", fake_refresh)
    monkeypatch.setattr("app.integrations.discord_client.revoke_token", fake_revoke)
    monkeypatch.setattr("app.integrations.discord_client.get_current_user", fake_profile)
    return calls


def test_connect_returns_authorize_url_with_signed_state(
    client: TestClient,
    db: Session,
    discord_env: dict[str, object],
) -> None:
    user = create_user(db)
    assert client.get("/api/v1/integrations/discord/connect").status_code == 401

    resp = client.get("/api/v1/integrations/discord/connect", headers=auth_header(user))
    assert resp.status_code == 200
    url = resp.json()["authorize_url"]
    parsed = urlparse(url)
    assert parsed.netloc == "discord.com"
    qs = parse_qs(parsed.query)
    assert qs["client_id"] == ["123456789"]
    assert qs["scope"] == ["identify guilds"]
    assert discord_service.decode_oauth_state_token(qs["state"][0], "discord") == user.id


def test_callback_stores_encrypted_tokens_and_list_hides_secrets(
    client: TestClient,
    db: Session,
    discord_env: dict[str, object],
) -> None:
    user = create_user(db)
    state = discord_service.create_oauth_state_token(user.id, "discord")

    resp = client.get(
        "/api/v1/integrations/discord/callback",
        params={"code": "auth-code-123", "state": state, "guild_id": "guild-42"},
        follow_redirects=False,
    )
    assert resp.status_code == 302
    assert "provider=discord&status=connected" in resp.headers["location"]

    row = integration_repository.get_by_user_and_provider(db, user.id, "discord")
    assert isinstance(row, UserIntegration)
    assert row.provider_account_id == "9988776655"
    assert row.provider_username == "om_discord"
    assert row.external_workspace_id == "guild-42"
    assert row.access_token_encrypted != "plain-access-token"
    assert row.refresh_token_encrypted != "plain-refresh-token"
    assert decrypt_secret(row.access_token_encrypted) == "plain-access-token"
    assert decrypt_secret(row.refresh_token_encrypted or "") == "plain-refresh-token"

    listing = client.get("/api/v1/integrations", headers=auth_header(user))
    assert listing.status_code == 200
    body = listing.json()
    assert len(body) == 1
    assert body[0]["provider"] == "discord"
    assert body[0]["provider_username"] == "om_discord"
    assert "access_token" not in str(body)
    assert "refresh_token" not in str(body)
    assert "plain-access-token" not in str(body)
    assert row.access_token_encrypted not in str(body)


def test_callback_rejects_invalid_and_wrong_provider_state(
    client: TestClient,
    db: Session,
    discord_env: dict[str, object],
) -> None:
    user = create_user(db)
    bad = client.get(
        "/api/v1/integrations/discord/callback",
        params={"code": "code", "state": "tampered.jwt.token"},
    )
    assert bad.status_code == 400

    wrong_provider = discord_service.create_oauth_state_token(user.id, "slack")
    wrong = client.get(
        "/api/v1/integrations/discord/callback",
        params={"code": "code", "state": wrong_provider},
    )
    assert wrong.status_code == 400

    expired = discord_service.create_oauth_state_token(
        user.id, "discord", issued_at=datetime.now(UTC) - timedelta(minutes=15)
    )
    exp = client.get(
        "/api/v1/integrations/discord/callback",
        params={"code": "code", "state": expired},
    )
    assert exp.status_code == 400


def test_get_valid_access_token_auto_refreshes_when_expiring(
    client: TestClient,
    db: Session,
    discord_env: dict[str, object],
) -> None:
    user = create_user(db)
    state = discord_service.create_oauth_state_token(user.id, "discord")
    client.get(
        "/api/v1/integrations/discord/callback",
        params={"code": "code", "state": state},
        follow_redirects=False,
    )
    row = integration_repository.get_by_user_and_provider(db, user.id, "discord")
    assert row is not None
    row.expires_at = datetime.now(UTC) + timedelta(seconds=30)
    db.commit()

    token = asyncio.run(discord_service.get_valid_access_token(db, user.id))
    assert token == "refreshed-access-token"
    assert discord_env["refreshed"] == 1
    assert discord_env["refresh_input"] == "plain-refresh-token"
    db.refresh(row)
    assert decrypt_secret(row.access_token_encrypted) == "refreshed-access-token"
    assert decrypt_secret(row.refresh_token_encrypted or "") == "refreshed-refresh-token"


def test_disconnect_revokes_and_deletes_integration(
    client: TestClient,
    db: Session,
    discord_env: dict[str, object],
) -> None:
    user = create_user(db)
    state = discord_service.create_oauth_state_token(user.id, "discord")
    client.get(
        "/api/v1/integrations/discord/callback",
        params={"code": "code", "state": state},
        follow_redirects=False,
    )

    resp = client.delete("/api/v1/integrations/discord", headers=auth_header(user))
    assert resp.status_code == 200
    assert discord_env["revoked"] == ["plain-access-token"]
    assert integration_repository.get_by_user_and_provider(db, user.id, "discord") is None
    assert client.delete("/api/v1/integrations/discord", headers=auth_header(user)).status_code == 404
