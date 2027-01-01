"""Add persisted chat threads, messages, action drafts, and feedback tables."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0017_add_chat_tables"
down_revision = "0016_remove_outlook_source"
branch_labels = None
depends_on = None

_JSON = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "chat_threads",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("workspace_id", sa.Uuid(), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("owner_user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False, server_default="New chat"),
        sa.Column("origin", sa.String(32), nullable=False, server_default="web"),
        sa.Column("external_thread_id", sa.String(255), nullable=True),
        sa.Column("has_pending_action", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("origin IN ('web', 'slack', 'discord', 'google_chat')", name="ck_chat_threads_origin"),
    )
    op.create_index("idx_chat_threads_ws_owner_updated", "chat_threads", ["workspace_id", "owner_user_id", "updated_at"])

    op.create_table(
        "chat_messages",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("thread_id", sa.Uuid(), sa.ForeignKey("chat_threads.id", ondelete="CASCADE"), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("owner_user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("client_request_id", sa.String(120), nullable=True),
        sa.Column("role", sa.String(16), nullable=False),
        sa.Column("content", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(24), nullable=False, server_default="done"),
        sa.Column("ttft_ms", sa.Integer(), nullable=True),
        sa.Column("elapsed_ms", sa.Integer(), nullable=True),
        sa.Column("is_retry", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("insufficient_evidence", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("meta_json", _JSON, nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("thread_id", "client_request_id", "role", name="uq_chat_messages_req_role"),
        sa.CheckConstraint("role IN ('user', 'assistant')", name="ck_chat_messages_role"),
        sa.CheckConstraint("status IN ('streaming', 'done', 'stopped', 'error')", name="ck_chat_messages_status"),
    )
    op.create_index("idx_chat_messages_thread_created", "chat_messages", ["thread_id", "created_at"])
    op.create_index("idx_chat_messages_ws_owner", "chat_messages", ["workspace_id", "owner_user_id"])

    op.create_table(
        "chat_action_drafts",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("thread_id", sa.Uuid(), sa.ForeignKey("chat_threads.id", ondelete="CASCADE"), nullable=False),
        sa.Column("message_id", sa.Uuid(), sa.ForeignKey("chat_messages.id", ondelete="SET NULL"), nullable=True),
        sa.Column("workspace_id", sa.Uuid(), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("owner_user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("provider", sa.String(50), nullable=False),
        sa.Column("action_type", sa.String(50), nullable=False, server_default="post_message"),
        sa.Column("action_label", sa.String(120), nullable=False),
        sa.Column("destination", sa.String(255), nullable=False, server_default=""),
        sa.Column("payload_text", sa.Text(), nullable=False, server_default=""),
        sa.Column("posting_as", sa.String(80), nullable=False, server_default="Sank Bot"),
        sa.Column("source_providers_json", _JSON, nullable=False, server_default="[]"),
        sa.Column("privacy_warning", sa.Text(), nullable=True),
        sa.Column("idempotency_key", sa.String(128), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="draft"),
        sa.Column("external_url", sa.String(500), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("error_fix_hint", sa.Text(), nullable=True),
        sa.Column("posted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("idempotency_key", name="uq_chat_action_drafts_idempotency_key"),
        sa.CheckConstraint(
            "status IN ('draft', 'sending', 'posted', 'discarded', 'failed')",
            name="ck_chat_action_drafts_status",
        ),
    )
    op.create_index(
        "idx_chat_action_drafts_ws_owner_status",
        "chat_action_drafts",
        ["workspace_id", "owner_user_id", "status"],
    )

    op.create_table(
        "chat_feedback",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("message_id", sa.Uuid(), sa.ForeignKey("chat_messages.id", ondelete="CASCADE"), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("owner_user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("rating", sa.String(8), nullable=False),
        sa.Column("reasons_json", _JSON, nullable=False, server_default="[]"),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("message_id", "owner_user_id", name="uq_chat_feedback_msg_user"),
        sa.CheckConstraint("rating IN ('up', 'down')", name="ck_chat_feedback_rating"),
    )
    op.create_index("idx_chat_feedback_ws_owner", "chat_feedback", ["workspace_id", "owner_user_id"])


def downgrade() -> None:
    op.drop_table("chat_feedback")
    op.drop_table("chat_action_drafts")
    op.drop_table("chat_messages")
    op.drop_table("chat_threads")
