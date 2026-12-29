"""Add workspace scoping and onboarding integration tracking fields.

Revision ID: 0010_add_integration_onboarding
Revises: 0009_add_onboarding_tracking
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010_add_integration_onboarding"
down_revision: str | None = "0009_add_onboarding_tracking"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("integrations_setup_completed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("integrations_skipped_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("user_integrations", sa.Column("workspace_id", sa.Uuid(), nullable=True))
    op.add_column("user_integrations", sa.Column("connected_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("user_integrations", sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True))
    op.create_foreign_key(
        "fk_user_integrations_workspace_id_workspaces",
        "user_integrations",
        "workspaces",
        ["workspace_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index("idx_user_integrations_workspace_id", "user_integrations", ["workspace_id"])


def downgrade() -> None:
    op.drop_index("idx_user_integrations_workspace_id", table_name="user_integrations")
    op.drop_constraint("fk_user_integrations_workspace_id_workspaces", "user_integrations", type_="foreignkey")
    op.drop_column("user_integrations", "last_synced_at")
    op.drop_column("user_integrations", "connected_at")
    op.drop_column("user_integrations", "workspace_id")
    op.drop_column("users", "integrations_skipped_at")
    op.drop_column("users", "integrations_setup_completed_at")
