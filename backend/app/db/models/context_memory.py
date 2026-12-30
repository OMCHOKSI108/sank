from typing import Any
from uuid import UUID, uuid4

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    JSON,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin
from service_constants import DEFAULT_EMBEDDING_DIMENSION

_SOURCE_CHECK = "source IN ('discord', 'clickup', 'notion', 'slack', 'manual')"


class ContextMemory(Base, TimestampMixin):
    __tablename__ = "context_memories"
    __table_args__ = (
        UniqueConstraint(
            "workspace_id",
            "owner_user_id",
            "source",
            "external_id",
            name="uq_context_memories_owner_source_ext",
        ),
        Index("idx_context_memories_ws_owner", "workspace_id", "owner_user_id"),
        Index("idx_context_memories_ws_channel", "workspace_id", "guild_id", "channel_id"),
        CheckConstraint(_SOURCE_CHECK, name="ck_context_memories_source"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    workspace_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("workspaces.id", name="fk_context_memories_workspace_id_workspaces", ondelete="CASCADE"),
        nullable=False,
    )
    owner_user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", name="fk_context_memories_owner_user_id_users", ondelete="CASCADE"),
        nullable=False,
    )
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    external_id: Mapped[str] = mapped_column(String(128), nullable=False)
    guild_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    channel_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    extra_metadata: Mapped[dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"),
        nullable=False,
        default=dict,
        server_default="{}",
    )
    embedding: Mapped[list[float]] = mapped_column(
        JSON().with_variant(Vector(DEFAULT_EMBEDDING_DIMENSION), "postgresql"),
        nullable=False,
    )
