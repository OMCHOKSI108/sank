from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import JSON, Boolean, ForeignKey, Index, String, UniqueConstraint, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class DiscordGuildConfig(Base, TimestampMixin):
    __tablename__ = "discord_guild_configs"
    __table_args__ = (
        UniqueConstraint("guild_id", name="uq_discord_guild_configs_guild_id"),
        Index("idx_discord_guild_configs_workspace_id", "workspace_id"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    workspace_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            "workspaces.id",
            name="fk_discord_guild_configs_workspace_id_workspaces",
            ondelete="CASCADE",
        ),
        nullable=False,
    )
    guild_id: Mapped[str] = mapped_column(String(32), nullable=False)
    guild_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    installed_by_user_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            "users.id",
            name="fk_discord_guild_configs_installed_by_users",
            ondelete="SET NULL",
        ),
        nullable=True,
    )
    allowed_channel_ids: Mapped[list[str]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"),
        nullable=False,
        default=list,
        server_default="[]",
    )
    sync_cursors: Mapped[dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"),
        nullable=False,
        default=dict,
        server_default="{}",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )
