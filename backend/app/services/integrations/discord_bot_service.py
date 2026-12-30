"""Workspace-scoped Discord bot service enforcing DB guild/channel ownership."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.core.exceptions import AuthServiceError
from app.db.models.discord_guild import DiscordGuildConfig
from app.db.models.workspace import Workspace
from app.integrations.discord.bot_client import DiscordBotClient
from app.repositories import discord_guild_repository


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
