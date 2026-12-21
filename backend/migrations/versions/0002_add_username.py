"""Add username column and backfill existing users.

Revision ID: 0002_add_username
Revises: 0001_create_users
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_add_username"
down_revision: str | None = "0001_create_users"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _username_base(first_name: str | None, last_name: str | None, email: str) -> str:
    first = "".join(ch for ch in (first_name or "").lower() if ch.isalnum())
    last = "".join(ch for ch in (last_name or "").lower() if ch.isalnum())
    local = "".join(ch for ch in email.split("@")[0].lower() if ch.isalnum())
    base = f"{first}.{last}" if first and last else (first or last or local or "user")
    return base[:90]


def upgrade() -> None:
    op.add_column("users", sa.Column("username", sa.String(length=100), nullable=True))
    bind = op.get_bind()
    used = {
        row[0]
        for row in bind.execute(sa.text("select username from users where username is not null"))
    }
    rows = bind.execute(
        sa.text("select id, email, first_name, last_name from users where username is null")
    ).fetchall()
    for user_id, email, first_name, last_name in rows:
        base = _username_base(first_name, last_name, email)
        candidate = base
        suffix = 2
        while candidate in used:
            candidate = f"{base}{suffix}"[:100]
            suffix += 1
        used.add(candidate)
        bind.execute(
            sa.text("update users set username = :username where id = :user_id"),
            {"username": candidate, "user_id": user_id},
        )
    op.create_index("idx_users_username", "users", ["username"], unique=True)


def downgrade() -> None:
    op.drop_index("idx_users_username", table_name="users")
    op.drop_column("users", "username")
