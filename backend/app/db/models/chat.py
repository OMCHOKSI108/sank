"""SQLAlchemy models for persisted chat threads, messages, drafts, and feedback."""

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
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

_JSON = JSON().with_variant(JSONB(), "postgresql")


class ChatThread(Base, TimestampMixin):
    __tablename__ = "chat_threads"
    __table_args__ = (
        Index("idx_chat_threads_ws_owner_updated", "workspace_id", "owner_user_id", "updated_at"),
        CheckConstraint("origin IN ('web', 'slack', 'discord', 'google_chat')", name="ck_chat_threads_origin"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    workspace_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    owner_user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False, default="New chat")
    origin: Mapped[str] = mapped_column(String(32), nullable=False, default="web", server_default="web")
    external_thread_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    has_pending_action: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )


class ChatMessage(Base, TimestampMixin):
    __tablename__ = "chat_messages"
    __table_args__ = (
        Index("idx_chat_messages_thread_created", "thread_id", "created_at"),
        Index("idx_chat_messages_ws_owner", "workspace_id", "owner_user_id"),
        UniqueConstraint("thread_id", "client_request_id", "role", name="uq_chat_messages_req_role"),
        CheckConstraint("role IN ('user', 'assistant')", name="ck_chat_messages_role"),
        CheckConstraint(
            "status IN ('streaming', 'done', 'stopped', 'error')", name="ck_chat_messages_status"
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    thread_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("chat_threads.id", ondelete="CASCADE"), nullable=False
    )
    workspace_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    owner_user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    client_request_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="done", server_default="done")
    ttft_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    elapsed_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_retry: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    insufficient_evidence: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    meta_json: Mapped[dict[str, Any]] = mapped_column(
        _JSON, nullable=False, default=dict, server_default="{}"
    )


class ChatActionDraft(Base, TimestampMixin):
    __tablename__ = "chat_action_drafts"
    __table_args__ = (
        Index("idx_chat_action_drafts_ws_owner_status", "workspace_id", "owner_user_id", "status"),
        UniqueConstraint("idempotency_key", name="uq_chat_action_drafts_idempotency_key"),
        CheckConstraint(
            "status IN ('draft', 'sending', 'posted', 'discarded', 'failed')",
            name="ck_chat_action_drafts_status",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    thread_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("chat_threads.id", ondelete="CASCADE"), nullable=False
    )
    message_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("chat_messages.id", ondelete="SET NULL"), nullable=True
    )
    workspace_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    owner_user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    provider: Mapped[str] = mapped_column(String(50), nullable=False)
    action_type: Mapped[str] = mapped_column(String(50), nullable=False, default="post_message")
    action_label: Mapped[str] = mapped_column(String(120), nullable=False)
    destination: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    payload_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    posting_as: Mapped[str] = mapped_column(String(80), nullable=False, default="Sank Bot")
    source_providers_json: Mapped[list[str]] = mapped_column(
        _JSON, nullable=False, default=list, server_default="[]"
    )
    privacy_warning: Mapped[str | None] = mapped_column(Text, nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="draft", server_default="draft")
    external_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_fix_hint: Mapped[str | None] = mapped_column(Text, nullable=True)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ChatFeedback(Base, TimestampMixin):
    __tablename__ = "chat_feedback"
    __table_args__ = (
        Index("idx_chat_feedback_ws_owner", "workspace_id", "owner_user_id"),
        UniqueConstraint("message_id", "owner_user_id", name="uq_chat_feedback_msg_user"),
        CheckConstraint("rating IN ('up', 'down')", name="ck_chat_feedback_rating"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    message_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("chat_messages.id", ondelete="CASCADE"), nullable=False
    )
    workspace_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    owner_user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    rating: Mapped[str] = mapped_column(String(8), nullable=False)
    reasons_json: Mapped[list[str]] = mapped_column(
        _JSON, nullable=False, default=list, server_default="[]"
    )
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
