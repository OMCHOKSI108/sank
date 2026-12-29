"""Add invitation and member onboarding lifecycle tracking fields.

Revision ID: 0009_add_onboarding_tracking
Revises: 0008_add_member_profile_fields
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009_add_onboarding_tracking"
down_revision: str | None = "0008_add_member_profile_fields"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("first_login_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("login_count", sa.Integer(), server_default="0", nullable=False))
    op.add_column("workspace_invitations", sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("workspace_invitations", sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("workspace_members", sa.Column("profile_setup_started_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("workspace_members", sa.Column("workspace_joined_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("workspace_members", "workspace_joined_at")
    op.drop_column("workspace_members", "profile_setup_started_at")
    op.drop_column("workspace_invitations", "revoked_at")
    op.drop_column("workspace_invitations", "sent_at")
    op.drop_column("users", "login_count")
    op.drop_column("users", "last_login_at")
    op.drop_column("users", "first_login_at")
