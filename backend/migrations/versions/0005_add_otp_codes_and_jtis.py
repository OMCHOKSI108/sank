"""Add purpose-scoped OTP table and single-use verification/reset JTIs.

Revision ID: 0005_otp_codes_and_jtis
Revises: 0004_reset_refresh_tokens
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005_otp_codes_and_jtis"
down_revision: str | None = "0004_reset_refresh_tokens"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "otp_codes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("purpose", sa.String(length=32), nullable=False),
        sa.Column("otp_hash", sa.String(length=255), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attempts", sa.Integer(), server_default="0", nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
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
            name="fk_otp_codes_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_otp_codes_user_purpose", "otp_codes", ["user_id", "purpose"])
    op.add_column("users", sa.Column("email_verification_jti", sa.String(length=64), nullable=True))
    op.add_column("users", sa.Column("password_reset_jti", sa.String(length=64), nullable=True))
    op.drop_column("users", "verification_otp_hash")
    op.drop_column("users", "verification_otp_expires_at")


def downgrade() -> None:
    op.add_column("users", sa.Column("verification_otp_hash", sa.String(length=255), nullable=True))
    op.add_column(
        "users",
        sa.Column("verification_otp_expires_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.drop_column("users", "password_reset_jti")
    op.drop_column("users", "email_verification_jti")
    op.drop_index("idx_otp_codes_user_purpose", table_name="otp_codes")
    op.drop_table("otp_codes")
