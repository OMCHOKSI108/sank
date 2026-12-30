"""Switch context_memories.embedding from vector(1024) to vector(768) for local nomic-embed-text.

Revision ID: 0013_switch_embedding_dim_768
Revises: 0012_pgvector_sources_memory
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0013_switch_embedding_dim_768"
down_revision: str | None = "0012_pgvector_sources_memory"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _alter_dim(dim: int) -> None:
    bind = op.get_bind()
    row_count = bind.execute(sa.text("SELECT count(*) FROM context_memories")).scalar_one()
    if row_count:
        raise RuntimeError(
            f"Cannot alter context_memories.embedding to vector({dim}) with {row_count} existing row(s)."
        )
    op.execute("DROP INDEX IF EXISTS idx_context_memories_embedding_hnsw")
    op.execute(f"ALTER TABLE context_memories ALTER COLUMN embedding TYPE vector({dim})")
    op.execute(
        "CREATE INDEX idx_context_memories_embedding_hnsw "
        "ON context_memories USING hnsw (embedding vector_cosine_ops)"
    )


def upgrade() -> None:
    _alter_dim(768)


def downgrade() -> None:
    _alter_dim(1024)
