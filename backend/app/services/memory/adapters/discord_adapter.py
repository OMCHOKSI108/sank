"""Discord source adapter pinned strictly to workspace discord_guild_configs."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.db.models.user_integration import UserIntegration
from app.integrations.discord.bot_client import DiscordBotClient
from app.repositories import discord_guild_repository
from app.services.memory.chunker import group_discord_messages
from app.services.memory.schemas import MemoryChunkDTO


class DiscordSourceAdapter:
    provider = "discord"

    def _allowed_guilds(self, db: Session, workspace_id: UUID) -> list[Any]:
        return [
            g for g in discord_guild_repository.list_by_workspace(db, workspace_id) if g.is_active
        ]

    async def fetch_for_index(
        self,
        db: Session,
        *,
        workspace_id: UUID,
        owner_user_id: UUID,
        integration: UserIntegration,
        limit: int = 50,
    ) -> tuple[list[MemoryChunkDTO], dict[str, Any]]:
        guilds = self._allowed_guilds(db, workspace_id)
        if not guilds:
            return [], dict(integration.sync_cursor or {})

        bot = DiscordBotClient()
        cursor = dict(integration.sync_cursor or {})
        items: list[MemoryChunkDTO] = []
        discord_author_id = integration.provider_account_id

        for guild in guilds:
            for channel_id in guild.allowed_channel_ids or []:
                last_seen_raw = cursor.get(channel_id)
                last_seen = int(last_seen_raw) if isinstance(last_seen_raw, str) and last_seen_raw.isdigit() else 0
                raw_msgs = await bot.read_messages(channel_id, limit=limit)
                owned: list[dict[str, Any]] = []
                max_id = last_seen
                for msg in raw_msgs:
                    mid = str(msg.get("id") or "")
                    author = msg.get("author") or {}
                    if author.get("bot") or str(author.get("id") or "") != discord_author_id:
                        continue
                    if mid.isdigit() and int(mid) <= last_seen:
                        continue
                    owned.append(msg)
                    if mid.isdigit() and int(mid) > max_id:
                        max_id = int(mid)
                for item_id, joined, meta in group_discord_messages(owned):
                    items.append(
                        MemoryChunkDTO(
                            source_provider=self.provider,
                            external_source_id=guild.guild_id,
                            external_container_id=channel_id,
                            external_item_id=item_id,
                            content=joined,
                            metadata_json=meta,
                        )
                    )
                if max_id > 0:
                    cursor[channel_id] = str(max_id)
        return items, cursor

    async def query_live(
        self,
        db: Session,
        *,
        workspace_id: UUID,
        owner_user_id: UUID,
        integration: UserIntegration,
        query: str,
        limit: int = 15,
    ) -> list[MemoryChunkDTO]:
        guilds = self._allowed_guilds(db, workspace_id)
        if not guilds:
            return []
        bot = DiscordBotClient()
        terms = [t for t in query.lower().split() if len(t) > 2]
        hits: list[MemoryChunkDTO] = []
        for guild in guilds:
            for channel_id in (guild.allowed_channel_ids or [])[:3]:
                raw_msgs = await bot.read_messages(channel_id, limit=min(limit, 25))
                for msg in raw_msgs:
                    author = msg.get("author") or {}
                    if author.get("bot") or str(author.get("id") or "") != integration.provider_account_id:
                        continue
                    text = str(msg.get("content") or "").strip()
                    if not text:
                        continue
                    if terms and not any(t in text.lower() for t in terms):
                        continue
                    hits.append(
                        MemoryChunkDTO(
                            source_provider=self.provider,
                            external_source_id=guild.guild_id,
                            external_container_id=channel_id,
                            external_item_id=str(msg.get("id") or "live"),
                            content=text,
                            metadata_json={"timestamp": msg.get("timestamp"), "live": True},
                        )
                    )
        return hits[:limit]
