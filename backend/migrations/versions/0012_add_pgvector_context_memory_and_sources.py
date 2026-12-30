"""Add pgvector, source_definitions catalog, user_integrations RAG fields, and context_memories.

Revision ID: 0012_pgvector_sources_memory
Revises: 0011_harden_schema_and_guilds
"""
import json
from collections.abc import Sequence
from uuid import uuid4

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision: str = "0012_pgvector_sources_memory"
down_revision: str | None = "0011_harden_schema_and_guilds"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_SEED_SOURCES = (
    ("discord", "Discord", "Team chat channels, discussions, decisions, and announcements.", ["chat", "channel", "discord", "message", "decision"], True, True),
    ("clickup", "ClickUp", "Project tasks, statuses, assignees, due dates, and comments.", ["task", "ticket", "clickup", "overdue", "sprint", "due"], True, True),
    ("notion", "Notion", "Workspace docs, wikis, specs, meeting notes, and databases.", ["doc", "wiki", "notion", "spec", "notes", "page"], True, False),
    ("slack", "Slack", "Slack channels, threads, and direct team conversations.", ["slack", "thread", "channel", "chat"], True, False),
    ("google_chat", "Google Chat", "Google Chat spaces, messages, and summaries.", ["google chat", "space", "chat"], True, False),
    ("google_workspace", "Google Workspace", "Gmail threads, Google Drive files, and Calendar events.", ["gmail", "drive", "email", "calendar", "file"], True, False),
    ("outlook", "Outlook", "Microsoft Outlook email messages and calendar invites.", ["outlook", "email", "mail", "calendar", "invite"], True, False),
)


def upgrade() -> None:
    bind = op.get_bind()
    if not bind.execute(sa.text("SELECT 1 FROM pg_extension WHERE extname = 'vector'")).scalar():
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    json_type = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")
    op.create_table(
        "source_definitions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("provider", sa.String(length=50), nullable=False),
        sa.Column("display_name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("routing_keywords", json_type, server_default="[]", nullable=False),
        sa.Column("supports_indexed_memory", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("supports_live_fetch", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("is_enabled", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider", name="uq_source_definitions_provider"),
    )
    op.create_index("idx_source_definitions_enabled", "source_definitions", ["is_enabled"])

    for provider, name, desc, keywords, indexed, live in _SEED_SOURCES:
        bind.execute(
            sa.text(
                "INSERT INTO source_definitions "
                "(id, provider, display_name, description, routing_keywords, supports_indexed_memory, supports_live_fetch, is_enabled) "
                "VALUES (:id, :p, :n, :d, CAST(:kw AS jsonb), :idx, :live, true) "
                "ON CONFLICT (provider) DO NOTHING"
            ),
            {"id": str(uuid4()), "p": provider, "n": name, "d": desc, "kw": json.dumps(keywords), "idx": indexed, "live": live},
        )

    unknown = bind.execute(
        sa.text(
            "SELECT DISTINCT provider FROM user_integrations "
            "WHERE provider NOT IN (SELECT provider FROM source_definitions)"
        )
    ).fetchall()
    if unknown:
        raise RuntimeError(f"Unknown user_integrations providers before FK: {unknown}")

    op.drop_constraint("ck_user_integrations_provider", "user_integrations", type_="check")
    op.create_foreign_key(
        "fk_user_integrations_provider_source_definitions",
        "user_integrations",
        "source_definitions",
        ["provider"],
        ["provider"],
        ondelete="RESTRICT",
    )
    op.add_column("user_integrations", sa.Column("rag_enabled", sa.Boolean(), server_default="true", nullable=False))
    op.add_column("user_integrations", sa.Column("live_query_enabled", sa.Boolean(), server_default="true", nullable=False))
    op.add_column("user_integrations", sa.Column("last_indexed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("user_integrations", sa.Column("sync_cursor", json_type, server_default="{}", nullable=False))

    op.create_table(
        "context_memories",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("owner_user_id", sa.Uuid(), nullable=False),
        sa.Column("source_provider", sa.String(length=50), nullable=False),
        sa.Column("external_source_id", sa.String(length=128), nullable=True),
        sa.Column("external_container_id", sa.String(length=128), nullable=True),
        sa.Column("external_item_id", sa.String(length=255), nullable=False),
        sa.Column("chunk_index", sa.Integer(), server_default="0", nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("metadata_json", json_type, server_default="{}", nullable=False),
        sa.Column("embedding_model", sa.String(length=128), nullable=False),
        sa.Column("embedding", sa.JSON().with_variant(Vector(1024), "postgresql"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], name="fk_context_memories_workspace_id_workspaces", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], name="fk_context_memories_owner_user_id_users", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_provider"], ["source_definitions.provider"], name="fk_context_memories_source_provider_source_definitions", ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("workspace_id", "owner_user_id", "source_provider", "external_item_id", "chunk_index", name="uq_context_memories_upsert"),
    )
    op.create_index("idx_context_memories_rbac", "context_memories", ["workspace_id", "owner_user_id", "source_provider", "embedding_model"])
    ext_ver = bind.execute(sa.text("SELECT extversion FROM pg_extension WHERE extname = 'vector'")).scalar() or "0.0"
    major, minor = (int(p) for p in ext_ver.split(".")[:2])
    if (major, minor) >= (0, 5):
        op.execute("CREATE INDEX idx_context_memories_embedding_hnsw ON context_memories USING hnsw (embedding vector_cosine_ops)")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS idx_context_memories_embedding_hnsw")
    op.drop_index("idx_context_memories_rbac", table_name="context_memories")
    op.drop_table("context_memories")
    op.drop_column("user_integrations", "sync_cursor")
    op.drop_column("user_integrations", "last_indexed_at")
    op.drop_column("user_integrations", "live_query_enabled")
    op.drop_column("user_integrations", "rag_enabled")
    op.drop_constraint("fk_user_integrations_provider_source_definitions", "user_integrations", type_="foreignkey")
    op.create_check_constraint(
        "ck_user_integrations_provider",
        "user_integrations",
        "provider IN ('notion', 'slack', 'google_chat', 'google_workspace', 'outlook', 'discord', 'clickup')",
    )
    op.drop_index("idx_source_definitions_enabled", table_name="source_definitions")
    op.drop_table("source_definitions")
