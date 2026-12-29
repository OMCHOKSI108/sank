"""Add secondary_email and profile_photo to users.

Revision ID: 0008_add_member_profile_fields
Revises: 0007_add_workspace_onboarding
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008_add_member_profile_fields"
down_revision: str | None = "0007_add_workspace_onboarding"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("secondary_email", sa.String(length=320), nullable=True))
    op.add_column("users", sa.Column("profile_photo", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "profile_photo")
    op.drop_column("users", "secondary_email")
