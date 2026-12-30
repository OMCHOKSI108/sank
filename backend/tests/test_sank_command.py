import asyncio
from contextlib import contextmanager
from typing import Any

import pytest
from sqlalchemy.orm import Session

from app.db.models.context_memory import ContextMemory
from app.db.models.discord_guild import DiscordGuildConfig
from app.db.models.user_integration import UserIntegration
from app.services.integrations import discord_bot_service
from tests.helpers import create_user, create_workspace_for_user


def _fake_vec(idx: int, dim: int = 768) -> list[float]:
    vec = [0.0] * dim
    vec[idx] = 1.0
    return vec


def test_fulfill_sank_command_posts_ephemeral_rag_and_unlinked_notice(
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    admin = create_user(db, email="sa_sank@example.com", username="sa_sank")
    ws = create_workspace_for_user(db, admin, role="admin", slug="sank-cmd-ws")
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
            source="discord",
            external_id="m1#0",
            content="Standup moved to 10am IST.",
            embedding=_fake_vec(0),
        )
    )
    db.commit()

    @contextmanager
    def fake_session_local() -> Any:
        yield db

    replies: list[str] = []

    async def fake_followup(self: object, app_id: str, token: str, content: str) -> dict[str, Any]:
        replies.append(content)
        return {"id": "followup-1"}

    async def fake_embed(texts: list[str]) -> list[list[float]]:
        return [_fake_vec(0) for _ in texts]

    async def fake_llm(system_prompt: str, user_prompt: str, *, max_tokens: int = 400) -> str:
        return "Standup is at 10am IST [1]."

    monkeypatch.setattr("app.services.integrations.discord_bot_service.SessionLocal", fake_session_local)
    monkeypatch.setattr(
        "app.integrations.discord.bot_client.DiscordBotClient.edit_interaction_followup",
        fake_followup,
    )
    monkeypatch.setattr("app.services.memory.memory_service.embed_texts", fake_embed)
    monkeypatch.setattr("app.services.memory.memory_service.generate_chat_reply", fake_llm)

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
    assert replies[0] == "Standup is at 10am IST [1]."
    assert "Link your Discord account" in replies[1]
