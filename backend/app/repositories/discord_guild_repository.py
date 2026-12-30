from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.discord_guild import DiscordGuildConfig


def list_by_workspace(db: Session, workspace_id: UUID) -> list[DiscordGuildConfig]:
    return list(
        db.scalars(
            select(DiscordGuildConfig)
            .where(DiscordGuildConfig.workspace_id == workspace_id)
            .order_by(DiscordGuildConfig.created_at.desc())
        ).all()
    )


def get_active_by_workspace_and_guild(
    db: Session,
    workspace_id: UUID,
    guild_id: str,
) -> DiscordGuildConfig | None:
    return db.execute(
        select(DiscordGuildConfig).where(
            DiscordGuildConfig.workspace_id == workspace_id,
            DiscordGuildConfig.guild_id == guild_id,
            DiscordGuildConfig.is_active.is_(True),
        )
    ).scalar_one_or_none()


def find_active_by_workspace_and_channel(
    db: Session,
    workspace_id: UUID,
    channel_id: str,
) -> DiscordGuildConfig | None:
    guilds = db.scalars(
        select(DiscordGuildConfig).where(
            DiscordGuildConfig.workspace_id == workspace_id,
            DiscordGuildConfig.is_active.is_(True),
        )
    ).all()
    for guild in guilds:
        if channel_id in (guild.allowed_channel_ids or []):
            return guild
    return None
