"""Workspace-scoped Discord bot service enforcing DB guild/channel ownership."""

from __future__ import annotations

from typing import Any

from fastapi import BackgroundTasks
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from app.core.logger import get_logger
from app.db.models.chat import ChatMessage, ChatThread
from app.db.models.discord_guild import DiscordGuildConfig
from app.db.models.workspace import Workspace
from app.db.session import SessionLocal
from app.integrations.discord.bot_client import DiscordBotClient
from app.repositories import discord_guild_repository
from app.services.chat_events import publish_chat_event
from app.services.memory.query_service import answer_query
from app.services.memory.source_repository import find_user_by_discord_id
from service_constants import DISCORD_REPLY_MAX_CHARS

logger = get_logger(__name__)


def list_workspace_guilds(db: Session, workspace: Workspace) -> list[DiscordGuildConfig]:
    return discord_guild_repository.list_by_workspace(db, workspace.id)


async def list_guild_channels(
    db: Session,
    workspace: Workspace,
    guild_id: str,
) -> list[dict[str, Any]]:
    guild = discord_guild_repository.get_active_by_workspace_and_guild(db, workspace.id, guild_id)
    if guild is None:
        raise AuthServiceError("Guild is not linked to your workspace.", 403)
    return await DiscordBotClient().list_channels(guild_id)


async def read_channel_messages(
    db: Session,
    workspace: Workspace,
    channel_id: str,
    limit: int = 25,
) -> list[dict[str, Any]]:
    guild = discord_guild_repository.find_active_by_workspace_and_channel(db, workspace.id, channel_id)
    if guild is None:
        raise AuthServiceError("Channel is not allowed for your workspace.", 403)
    return await DiscordBotClient().read_messages(channel_id, limit=limit)


async def send_channel_message(
    db: Session,
    workspace: Workspace,
    channel_id: str,
    content: str,
) -> dict[str, Any]:
    guild = discord_guild_repository.find_active_by_workspace_and_channel(db, workspace.id, channel_id)
    if guild is None:
        raise AuthServiceError("Channel is not allowed for your workspace.", 403)
    return await DiscordBotClient().send_message(channel_id, content)


def _extract_sank_prompt(payload: dict[str, Any]) -> str:
    options = (payload.get("data") or {}).get("options") or []
    for opt in options:
        if str(opt.get("name") or "").lower() in {"prompt", "query", "question"}:
            return str(opt.get("value") or "").strip()
    return ""


def _extract_discord_user_id(payload: dict[str, Any]) -> str:
    member_user = (payload.get("member") or {}).get("user") or {}
    direct_user = payload.get("user") or {}
    return str(member_user.get("id") or direct_user.get("id") or "").strip()


def dispatch_sank_query(background_tasks: BackgroundTasks, payload: dict[str, Any]) -> None:
    """Single dispatch seam for /sank queries (FastAPI BackgroundTasks; swap to Celery later)."""
    background_tasks.add_task(fulfill_sank_command, payload)


def _record_discord_turn(
    db: Session,
    workspace_id: Any,
    owner_id: Any,
    guild_id: str,
    prompt: str,
    reply: str,
    citations: list[Any],
) -> None:
    """Persist inbound Discord /sank queries so history updates live in /dashboard/chat."""
    thread = ChatThread(
        workspace_id=workspace_id,
        owner_user_id=owner_id,
        title=prompt[:46] or "Discord query",
        origin="discord",
        external_thread_id=guild_id,
    )
    db.add(thread)
    db.flush()
    db.add(ChatMessage(
        thread_id=thread.id, workspace_id=workspace_id, owner_user_id=owner_id,
        role="user", content=prompt, status="done",
    ))
    db.add(ChatMessage(
        thread_id=thread.id, workspace_id=workspace_id, owner_user_id=owner_id,
        role="assistant", content=reply, status="done",
        meta_json={"citations": [c.model_dump() for c in citations]},
    ))
    db.commit()
    publish_chat_event(workspace_id, owner_id, "thread_updated", {"thread_id": str(thread.id), "origin": "discord"})


async def fulfill_sank_command(payload: dict[str, Any]) -> None:
    """Resolve Discord caller -> (workspace_id, owner_user_id), run RAG, PATCH @original."""
    app_id = str(payload.get("application_id") or settings.discord_app_id).strip()
    interaction_token = str(payload.get("token") or "").strip()
    if not app_id or not interaction_token:
        return

    bot = DiscordBotClient()
    guild_id = str(payload.get("guild_id") or "").strip()
    discord_user_id = _extract_discord_user_id(payload)
    prompt = _extract_sank_prompt(payload)
    if not prompt:
        await bot.edit_interaction_followup(app_id, interaction_token, "Provide a prompt for /sank.")
        return
    if not guild_id or not discord_user_id:
        await bot.edit_interaction_followup(
            app_id, interaction_token, "Run /sank inside a server linked to your Sank workspace."
        )
        return

    try:
        with SessionLocal() as db:
            guild = db.execute(
                select(DiscordGuildConfig).where(
                    DiscordGuildConfig.guild_id == guild_id,
                    DiscordGuildConfig.is_active.is_(True),
                )
            ).scalar_one_or_none()
            if guild is None:
                reply = "This Discord server is not linked to a Sank workspace yet."
            else:
                owner_id = find_user_by_discord_id(
                    db, workspace_id=guild.workspace_id, discord_user_id=discord_user_id
                )
                if owner_id is None:
                    reply = "Link your Discord account in Sank before running /sank."
                else:
                    result = await answer_query(
                        db,
                        workspace_id=guild.workspace_id,
                        owner_user_id=owner_id,
                        question=prompt,
                    )
                    reply = result.answer[:DISCORD_REPLY_MAX_CHARS]
                    _record_discord_turn(db, guild.workspace_id, owner_id, guild_id, prompt, reply, result.citations)
    except AuthServiceError as exc:
        reply = exc.message
    except Exception:
        logger.exception("Failed fulfilling /sank interaction")
        reply = "Could not query Sank context memory right now."

    await bot.edit_interaction_followup(app_id, interaction_token, reply)
