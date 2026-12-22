"""Create roles table and link users to roles.

Revision ID: 0003_create_roles
Revises: 0002_add_username
"""
from collections.abc import Sequence
from uuid import uuid4

import sqlalchemy as sa
from alembic import op

revision: str = "0003_create_roles"
down_revision: str | None = "0002_add_username"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DEFAULT_ROLE_NAME = "Super Admin"


def _slugify_role(name: str) -> str:
    cleaned = "".join(character.lower() if character.isalnum() else " " for character in name)
    return "-".join(cleaned.split()) or "role"


def _ensure_role(bind: sa.Connection, roles: dict[str, object], name: str) -> object:
    if name in roles:
        return roles[name]
    base_slug = _slugify_role(name)
    slug = base_slug
    suffix = 2
    while bind.execute(sa.text("select 1 from roles where slug = :slug"), {"slug": slug}).first():
        slug = f"{base_slug}-{suffix}"
        suffix += 1
    role_id = uuid4()
    bind.execute(
        sa.text("insert into roles (id, name, slug) values (:id, :name, :slug)"),
        {"id": role_id, "name": name, "slug": slug},
    )
    roles[name] = role_id
    return role_id


def upgrade() -> None:
    op.create_table(
        "roles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=True),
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
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_roles_name", "roles", ["name"], unique=True)
    op.create_index("idx_roles_slug", "roles", ["slug"], unique=True)

    bind = op.get_bind()
    roles: dict[str, object] = {}
    default_role_id = _ensure_role(bind, roles, DEFAULT_ROLE_NAME)

    op.add_column("users", sa.Column("role_id", sa.Uuid(), nullable=True))
    rows = bind.execute(sa.text("select id, role from users")).fetchall()
    for user_id, role_name in rows:
        target_role_id = _ensure_role(bind, roles, role_name or DEFAULT_ROLE_NAME)
        bind.execute(
            sa.text("update users set role_id = :role_id where id = :user_id"),
            {"role_id": target_role_id, "user_id": user_id},
        )

    bind.execute(
        sa.text("update users set role_id = :role_id where role_id is null"),
        {"role_id": default_role_id},
    )
    op.alter_column("users", "role_id", existing_type=sa.Uuid(), nullable=False)
    op.create_foreign_key(
        "fk_users_role_id_roles",
        "users",
        "roles",
        ["role_id"],
        ["id"],
    )
    op.create_index("idx_users_role_id", "users", ["role_id"])
    op.drop_column("users", "role")


def downgrade() -> None:
    op.add_column("users", sa.Column("role", sa.String(length=100), nullable=True))
    op.execute(
        sa.text(
            "update users set role = roles.name from roles where roles.id = users.role_id"
        )
    )
    op.drop_index("idx_users_role_id", table_name="users")
    op.drop_constraint("fk_users_role_id_roles", "users", type_="foreignkey")
    op.drop_column("users", "role_id")
    op.drop_index("idx_roles_slug", table_name="roles")
    op.drop_index("idx_roles_name", table_name="roles")
    op.drop_table("roles")
