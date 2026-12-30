import asyncio
import json
from typing import Self
from urllib.parse import parse_qs, urlparse

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.models.discord_guild import DiscordGuildConfig
from app.integrations.discord import build_bot_install_url
from app.integrations.http_utils import request_with_retry
from service_constants import DISCORD_BOT_MINIMAL_PERMISSIONS
from tests.helpers import auth_header, create_user, create_workspace_for_user


def _sign(private_key: Ed25519PrivateKey, timestamp: str, body: bytes) -> str:
    return private_key.sign(timestamp.encode("utf-8") + body).hex()


def test_discord_interactions_ping_and_sank_defer(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    private_key = Ed25519PrivateKey.generate()
    pub_hex = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw, format=serialization.PublicFormat.Raw
    ).hex()
    monkeypatch.setattr("app.core.config.settings.discord_public_key", pub_hex)

    ts = "1700000000"
    ping_body = json.dumps({"type": 1}).encode("utf-8")
    ping_resp = client.post(
        "/api/v1/discord/bot/interactions",
        content=ping_body,
        headers={
            "X-Signature-Ed25519": _sign(private_key, ts, ping_body),
            "X-Signature-Timestamp": ts,
        },
    )
    assert ping_resp.status_code == 200 and ping_resp.json() == {"type": 1}

    bad_resp = client.post(
        "/api/v1/discord/bot/interactions",
        content=ping_body,
        headers={"X-Signature-Ed25519": "00" * 64, "X-Signature-Timestamp": ts},
    )
    assert bad_resp.status_code == 401

    sank_body = json.dumps({"type": 2, "data": {"name": "sank"}}).encode("utf-8")
    sank_resp = client.post(
        "/api/v1/discord/bot/interactions",
        content=sank_body,
        headers={
            "X-Signature-Ed25519": _sign(private_key, ts, sank_body),
            "X-Signature-Timestamp": ts,
        },
    )
    assert sank_resp.status_code == 200
    assert sank_resp.json() == {"type": 5, "data": {"flags": 64}}


def test_bot_install_url_and_removed_debug_routes(
    client: TestClient,
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user = create_user(db)
    create_workspace_for_user(db, user, role="admin")
    monkeypatch.setattr("app.core.config.settings.discord_app_id", "999888777")
    url = build_bot_install_url(guild_id="12345", state="st-1")
    qs = parse_qs(urlparse(url).query)
    assert qs["client_id"] == ["999888777"]
    assert qs["scope"] == ["bot applications.commands"]
    assert qs["permissions"] == [str(DISCORD_BOT_MINIMAL_PERMISSIONS)]
    assert qs["guild_id"] == ["12345"] and qs["disable_guild_select"] == ["true"]

    assert client.get("/api/v1/discord/bot/me", headers=auth_header(user)).status_code == 404
    assert client.delete("/api/v1/discord/bot/cache", headers=auth_header(user)).status_code == 404


def test_discord_bot_routes_enforce_workspace_admin_and_guild_ownership(
    client: TestClient,
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    admin_a = create_user(db, email="a@example.com", username="admin_a")
    ws_a = create_workspace_for_user(db, admin_a, role="admin", slug="ws-a")
    member_a = create_user(db, email="m@example.com", username="member_a")
    member_a.workspace_id = ws_a.id
    from app.db.models.workspace_member import WorkspaceMember

    db.add(WorkspaceMember(workspace_id=ws_a.id, user_id=member_a.id, role="team_member"))

    admin_b = create_user(db, email="b@example.com", username="admin_b")
    ws_b = create_workspace_for_user(db, admin_b, role="admin", slug="ws-b")

    db.add_all(
        [
            DiscordGuildConfig(
                workspace_id=ws_a.id,
                guild_id="g-a",
                guild_name="Alpha Guild",
                allowed_channel_ids=["c-a-allowed"],
            ),
            DiscordGuildConfig(
                workspace_id=ws_b.id,
                guild_id="g-b",
                guild_name="Beta Guild",
                allowed_channel_ids=["c-b-allowed"],
            ),
        ]
    )
    db.commit()
    monkeypatch.setattr("app.core.config.settings.discord_bot_token", "bot-token-test")

    class FakeResp:
        def __init__(self, status_code: int, data: object, headers: dict[str, str] | None = None) -> None:
            self.status_code = status_code
            self._data = data
            self.content = json.dumps(data).encode("utf-8")
            self.headers = headers or {}

        def json(self) -> object:
            return self._data

    attempts = {"count": 0}

    class FakeAsyncClient:
        def __init__(self, *args: object, **kwargs: object) -> None:
            pass

        async def __aenter__(self) -> Self:
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

        async def request(self, method: str, url: str, **kwargs: object) -> FakeResp:
            if url.endswith("/guilds/g-a/channels"):
                return FakeResp(200, [{"id": "c-a-allowed", "name": "general"}])
            if method == "GET" and url.endswith("/channels/c-a-allowed/messages"):
                return FakeResp(200, [{"id": "m1", "content": "hi"}])
            if method == "POST" and url.endswith("/channels/c-a-allowed/messages"):
                return FakeResp(201, {"id": "m2", "content": "hello"})
            attempts["count"] += 1
            if attempts["count"] == 1:
                return FakeResp(429, {"retry_after": 0}, headers={"Retry-After": "0"})
            return FakeResp(200, {"ok": True})

    monkeypatch.setattr("app.integrations.http_utils.httpx.AsyncClient", FakeAsyncClient)

    assert client.get("/api/v1/discord/bot/guilds").status_code == 401
    assert client.get("/api/v1/discord/bot/guilds", headers=auth_header(member_a)).status_code == 403

    guilds_a = client.get("/api/v1/discord/bot/guilds", headers=auth_header(admin_a))
    assert guilds_a.status_code == 200 and [g["guild_id"] for g in guilds_a.json()] == ["g-a"]

    assert client.get("/api/v1/discord/bot/guilds/g-b/channels", headers=auth_header(admin_a)).status_code == 403
    assert client.get("/api/v1/discord/bot/channels/c-b-allowed/messages", headers=auth_header(admin_a)).status_code == 403
    assert client.get("/api/v1/discord/bot/channels/c-a-denied/messages", headers=auth_header(admin_a)).status_code == 403

    assert client.get("/api/v1/discord/bot/guilds/g-a/channels", headers=auth_header(admin_a)).status_code == 200
    assert client.get("/api/v1/discord/bot/channels/c-a-allowed/messages", headers=auth_header(admin_a)).status_code == 200
    sent = client.post(
        "/api/v1/discord/bot/channels/c-a-allowed/messages",
        headers=auth_header(admin_a),
        json={"content": "hello"},
    )
    assert sent.status_code == 201 and sent.json()["id"] == "m2"

    retried = asyncio.run(request_with_retry("GET", "https://example.test/retry"))
    assert retried.status_code == 200 and attempts["count"] == 2
