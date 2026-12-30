from typing import Any
from uuid import UUID, uuid4

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    JSON,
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


class ContextMemory(Base, TimestampMixin):
    __tablename__ = "context_memories"
    __table_args__ = (
        UniqueConstraint(
            "workspace_id",
            "owner_user_id",
            "source_provider",
            "external_item_id",
            "chunk_index",
            name="uq_context_memories_upsert",
        ),
        Index(
            "idx_context_memories_rbac",
            "workspace_id",
            "owner_user_id",
            "source_provider",
            "embedding_model",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    workspace_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            "workspaces.id",
            name="fk_context_memories_workspace_id_workspaces",
            ondelete="CASCADE",
        ),
        nullable=False,
    )
    owner_user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            "users.id",
            name="fk_context_memories_owner_user_id_users",
            ondelete="CASCADE",
        ),
        nullable=False,
    )
    source_provider: Mapped[str] = mapped_column(
        String(50),
        ForeignKey(
            "source_definitions.provider",
            name="fk_context_memories_source_provider_source_definitions",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )
    external_source_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    external_container_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    external_item_id: Mapped[str] = mapped_column(String(255), nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    content: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"),
        nullable=False,
        default=dict,
        server_default="{}",
    )
    embedding_model: Mapped[str] = mapped_column(String(128), nullable=False)
    embedding: Mapped[list[float]] = mapped_column(
        JSON().with_variant(Vector(DEFAULT_EMBEDDING_DIMENSION), "postgresql"),
        nullable=False,
    )
