"""Enable pgvector and create context_memories table (768-dim nomic-embed-text).

Revision ID: 0012_pgvector_context_memories
Revises: 0011_harden_schema_and_guilds
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision: str = "0012_pgvector_context_memories"
down_revision: str | None = "0011_harden_schema_and_guilds"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_SOURCE_CHECK = "source IN ('discord', 'clickup', 'notion', 'slack', 'manual')"


def upgrade() -> None:
    bind = op.get_bind()
    has_vector = bind.execute(
        sa.text("SELECT 1 FROM pg_extension WHERE extname = 'vector'")
    ).scalar()
    if not has_vector:
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    json_type = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")
    embedding_type = sa.JSON().with_variant(Vector(768), "postgresql")
    op.create_table(
        "context_memories",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("owner_user_id", sa.Uuid(), nullable=False),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("external_id", sa.String(length=128), nullable=False),
        sa.Column("guild_id", sa.String(length=32), nullable=True),
        sa.Column("channel_id", sa.String(length=32), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("chunk_index", sa.Integer(), server_default="0", nullable=False),
        sa.Column("extra_metadata", json_type, server_default="{}", nullable=False),
        sa.Column("embedding", embedding_type, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(_SOURCE_CHECK, name="ck_context_memories_source"),
        sa.ForeignKeyConstraint(
            ["workspace_id"],
            ["workspaces.id"],
            name="fk_context_memories_workspace_id_workspaces",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["owner_user_id"],
            ["users.id"],
            name="fk_context_memories_owner_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "workspace_id",
            "owner_user_id",
            "source",
            "external_id",
            name="uq_context_memories_owner_source_ext",
        ),
    )
    op.create_index("idx_context_memories_ws_owner", "context_memories", ["workspace_id", "owner_user_id"])
    op.create_index(
        "idx_context_memories_ws_channel",
        "context_memories",
        ["workspace_id", "guild_id", "channel_id"],
    )
    op.execute(
        "CREATE INDEX idx_context_memories_embedding_hnsw "
        "ON context_memories USING hnsw (embedding vector_cosine_ops)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS idx_context_memories_embedding_hnsw")
    op.drop_index("idx_context_memories_ws_channel", table_name="context_memories")
    op.drop_index("idx_context_memories_ws_owner", table_name="context_memories")
    op.drop_table("context_memories")
