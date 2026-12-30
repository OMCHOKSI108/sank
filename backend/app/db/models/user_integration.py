from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.db.models.user import User

_STATUS_CHECK = "status IN ('connected', 'expired', 'revoked', 'error', 'disconnected')"


class UserIntegration(Base, TimestampMixin):
    __tablename__ = "user_integrations"
    __table_args__ = (
        Index("idx_user_integrations_user_id", "user_id"),
        Index("idx_user_integrations_workspace_id", "workspace_id"),
        Index("idx_user_integrations_provider", "provider"),
        Index("idx_user_integrations_ws_user_provider", "workspace_id", "user_id", "provider"),
        UniqueConstraint("user_id", "provider", name="uq_user_integrations_user_provider"),
        CheckConstraint(_STATUS_CHECK, name="ck_user_integrations_status"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    workspace_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            "workspaces.id",
            name="fk_user_integrations_workspace_id_workspaces",
            ondelete="CASCADE",
        ),
        nullable=False,
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", name="fk_user_integrations_user_id_users", ondelete="CASCADE"),
        nullable=False,
    )
    user: Mapped["User"] = relationship(back_populates="integrations")
    provider: Mapped[str] = mapped_column(
        String(50),
        ForeignKey(
            "source_definitions.provider",
            name="fk_user_integrations_provider_source_definitions",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )
    provider_account_id: Mapped[str] = mapped_column(String(128), nullable=False)
    provider_username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    external_workspace_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    external_workspace_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    access_token_encrypted: Mapped[str] = mapped_column(Text, nullable=False)
    refresh_token_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    token_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="Bearer", server_default="Bearer"
    )
    scopes: Mapped[str | None] = mapped_column(Text, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    connected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_indexed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rag_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    live_query_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    sync_cursor: Mapped[dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"),
        nullable=False,
        default=dict,
        server_default="{}",
    )
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="connected", server_default="connected"
    )
    extra_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"),
        nullable=True,
    )
