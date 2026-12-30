import asyncio
import json
from contextlib import contextmanager
from typing import Any

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.models.context_memory import ContextMemory
from app.db.models.discord_guild import DiscordGuildConfig
from app.db.models.source_definition import SourceDefinition
from app.db.models.user_integration import UserIntegration
from app.services.integrations import discord_bot_service
from app.services.memory.schemas import MemoryQueryResponse
from tests.helpers import create_user, create_workspace_for_user


def _sign(private_key: Ed25519PrivateKey, timestamp: str, body: bytes) -> str:
    return private_key.sign(timestamp.encode("utf-8") + body).hex()


def test_sank_deferred_ephemeral_and_share_flag(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pk = Ed25519PrivateKey.generate()
    pub = pk.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()
    monkeypatch.setattr("app.core.config.settings.discord_public_key", pub)
    dispatched: list[dict[str, Any]] = []
    monkeypatch.setattr(
        "app.services.integrations.discord_bot_service.dispatch_sank_query",
        lambda bg, payload: dispatched.append(payload),
    )

    ts = "1700000000"
    priv_body = json.dumps(
        {"type": 2, "data": {"name": "sank", "options": [{"name": "prompt", "value": "status"}]}}
    ).encode()
    r1 = client.post(
        "/api/v1/discord/bot/interactions",
        content=priv_body,
        headers={"X-Signature-Ed25519": _sign(pk, ts, priv_body), "X-Signature-Timestamp": ts},
    )
    assert r1.status_code == 200 and r1.json() == {"type": 5, "data": {"flags": 64}}

    share_body = json.dumps(
        {
            "type": 2,
            "data": {"name": "sank", "options": [{"name": "prompt", "value": "hi"}, {"name": "share", "value": True}]},
        }
    ).encode()
    r2 = client.post(
        "/api/v1/discord/bot/interactions",
        content=share_body,
        headers={"X-Signature-Ed25519": _sign(pk, ts, share_body), "X-Signature-Timestamp": ts},
    )
    assert r2.status_code == 200 and r2.json() == {"type": 5, "data": {}}
    assert len(dispatched) == 2


def test_fulfill_sank_command_patches_followup(
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    admin = create_user(db, email="sa_sank@example.com", username="sa_sank")
    ws = create_workspace_for_user(db, admin, role="admin", slug="sank-cmd-ws")
    db.add(SourceDefinition(provider="discord", display_name="Discord", description="chat", supports_live_fetch=True))
    db.add(DiscordGuildConfig(workspace_id=ws.id, guild_id="g-sank", allowed_channel_ids=[]))
    db.add(
        UserIntegration(
            workspace_id=ws.id,
            user_id=admin.id,
            provider="discord",
            provider_account_id="disc-linked",
            access_token_encrypted="enc",
            status="connected",
        )
    )
    db.add(
        ContextMemory(
            workspace_id=ws.id,
            owner_user_id=admin.id,
            source_provider="discord",
            external_item_id="m1",
            content="Standup moved to 10am IST.",
            embedding_model="nvidia/nemotron-3.5-embed-1b",
            embedding=[1.0] + [0.0] * 1023,
        )
    )
    db.commit()

    @contextmanager
    def fake_session_local() -> Any:
        yield db

    replies: list[tuple[str, str, str]] = []

    async def fake_followup(self: object, app_id: str, token: str, content: str) -> dict[str, Any]:
        replies.append((app_id, token, content))
        return {"id": "followup-1"}

    async def fake_answer(db_: Session, **kw: object) -> MemoryQueryResponse:
        return MemoryQueryResponse(answer="Standup is at 10am IST [source=discord, id=m1].")

    monkeypatch.setattr("app.services.integrations.discord_bot_service.SessionLocal", fake_session_local)
    monkeypatch.setattr("app.integrations.discord.bot_client.DiscordBotClient.edit_interaction_followup", fake_followup)
    monkeypatch.setattr("app.services.integrations.discord_bot_service.answer_query", fake_answer)

    asyncio.run(
        discord_bot_service.fulfill_sank_command(
            {
                "application_id": "app-1",
                "token": "tok-1",
                "guild_id": "g-sank",
                "member": {"user": {"id": "disc-linked"}},
                "data": {"name": "sank", "options": [{"name": "prompt", "value": "standup?"}]},
            }
        )
    )
    asyncio.run(
        discord_bot_service.fulfill_sank_command(
            {
                "application_id": "app-1",
                "token": "tok-2",
                "guild_id": "g-sank",
                "member": {"user": {"id": "disc-unlinked"}},
                "data": {"name": "sank", "options": [{"name": "prompt", "value": "standup?"}]},
            }
        )
    )
    assert replies[0] == ("app-1", "tok-1", "Standup is at 10am IST [source=discord, id=m1].")
    assert "Link your Discord account" in replies[1][2]
