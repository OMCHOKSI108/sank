"""Create user_integrations table for external OAuth connections.

Revision ID: 0006_create_user_integrations
Revises: 0005_otp_codes_and_jtis
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0006_create_user_integrations"
down_revision: str | None = "0005_otp_codes_and_jtis"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "user_integrations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("provider", sa.String(length=50), nullable=False),
        sa.Column("provider_account_id", sa.String(length=128), nullable=False),
        sa.Column("provider_username", sa.String(length=255), nullable=True),
        sa.Column("external_workspace_id", sa.String(length=128), nullable=True),
        sa.Column("external_workspace_name", sa.String(length=255), nullable=True),
        sa.Column("access_token_encrypted", sa.Text(), nullable=False),
        sa.Column("refresh_token_encrypted", sa.Text(), nullable=True),
        sa.Column("token_type", sa.String(length=32), server_default="Bearer", nullable=False),
        sa.Column("scopes", sa.Text(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=32), server_default="connected", nullable=False),
        sa.Column(
            "extra_metadata",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"),
            nullable=True,
        ),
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
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_user_integrations_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "provider", name="uq_user_integrations_user_provider"),
    )
    op.create_index("idx_user_integrations_user_id", "user_integrations", ["user_id"])
    op.create_index("idx_user_integrations_provider", "user_integrations", ["provider"])


def downgrade() -> None:
    op.drop_index("idx_user_integrations_provider", table_name="user_integrations")
    op.drop_index("idx_user_integrations_user_id", table_name="user_integrations")
    op.drop_table("user_integrations")
