"""Persist workspace setup and primary use case for each user account.

Revision ID: 0007_add_workspace_onboarding
Revises: 0006_create_user_integrations
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007_add_workspace_onboarding"
down_revision: str | None = "0006_create_user_integrations"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "workspaces",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("company_name", sa.String(length=255), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("industry", sa.String(length=100), nullable=False),
        sa.Column("company_size", sa.String(length=50), nullable=False),
        sa.Column("primary_use_case", sa.String(length=80), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_workspaces_slug", "workspaces", ["slug"], unique=True)
    op.add_column("users", sa.Column("workspace_name", sa.String(length=255), nullable=True))
    op.add_column("users", sa.Column("workspace_slug", sa.String(length=120), nullable=True))
    op.add_column("users", sa.Column("industry", sa.String(length=100), nullable=True))
    op.add_column("users", sa.Column("company_size", sa.String(length=50), nullable=True))
    op.add_column("users", sa.Column("primary_use_case", sa.String(length=80), nullable=True))
    op.add_column("users", sa.Column("onboarding_completed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("workspace_id", sa.Uuid(), nullable=True))
    op.create_foreign_key("fk_users_workspace_id_workspaces", "users", "workspaces", ["workspace_id"], ["id"])
    op.create_index("idx_users_workspace_slug", "users", ["workspace_slug"], unique=True)
    op.create_table(
        "workspace_members",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(length=30), server_default="team_member", nullable=False),
        sa.Column("joined_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("workspace_id", "user_id", name="uq_workspace_members_workspace_user"),
    )
    op.create_index("idx_workspace_members_workspace", "workspace_members", ["workspace_id"])
    op.create_index("idx_workspace_members_user", "workspace_members", ["user_id"])
    op.create_table(
        "workspace_invitations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("invited_by", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("role", sa.String(length=30), server_default="team_member", nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["invited_by"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_workspace_invitations_token", "workspace_invitations", ["token_hash"], unique=True)


def downgrade() -> None:
    op.drop_index("idx_workspace_invitations_token", table_name="workspace_invitations")
    op.drop_table("workspace_invitations")
    op.drop_index("idx_workspace_members_user", table_name="workspace_members")
    op.drop_index("idx_workspace_members_workspace", table_name="workspace_members")
    op.drop_table("workspace_members")
    op.drop_index("idx_users_workspace_slug", table_name="users")
    op.drop_constraint("fk_users_workspace_id_workspaces", "users", type_="foreignkey")
    op.drop_column("users", "workspace_id")
    op.drop_column("users", "onboarding_completed_at")
    op.drop_column("users", "primary_use_case")
    op.drop_column("users", "company_size")
    op.drop_column("users", "industry")
    op.drop_column("users", "workspace_slug")
    op.drop_column("users", "workspace_name")
    op.drop_index("idx_workspaces_slug", table_name="workspaces")
    op.drop_table("workspaces")
