"""Harden schema constraints, backfill user_integrations.workspace_id, and add discord_guild_configs.

Revision ID: 0011_harden_schema_and_guilds
Revises: 0010_add_integration_onboarding
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0011_harden_schema_and_guilds"
down_revision: str | None = "0010_add_integration_onboarding"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_PROVIDER_CHECK = (
    "provider IN ('notion', 'slack', 'google_chat', 'google_workspace', "
    "'outlook', 'discord', 'clickup')"
)
_STATUS_CHECK = "status IN ('connected', 'expired', 'revoked', 'error', 'disconnected')"
_ROLE_CHECK = "role IN ('admin', 'team_member')"


def upgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            """
            UPDATE user_integrations ui
            SET workspace_id = u.workspace_id
            FROM users u
            WHERE ui.user_id = u.id AND ui.workspace_id IS NULL AND u.workspace_id IS NOT NULL
            """
        )
    )
    orphans = bind.execute(
        sa.text("SELECT count(*) FROM user_integrations WHERE workspace_id IS NULL")
    ).scalar_one()
    if orphans:
        raise RuntimeError(
            f"Cannot enforce NOT NULL on user_integrations.workspace_id: {orphans} orphan row(s)."
        )

    op.alter_column("user_integrations", "workspace_id", existing_type=sa.Uuid(), nullable=False)
    op.create_index(
        "idx_user_integrations_ws_user_provider",
        "user_integrations",
        ["workspace_id", "user_id", "provider"],
    )
    op.create_check_constraint("ck_user_integrations_provider", "user_integrations", _PROVIDER_CHECK)
    op.create_check_constraint("ck_user_integrations_status", "user_integrations", _STATUS_CHECK)

    op.create_check_constraint("ck_workspace_members_role", "workspace_members", _ROLE_CHECK)
    op.create_check_constraint("ck_workspace_invitations_role", "workspace_invitations", _ROLE_CHECK)
    op.create_check_constraint(
        "ck_workspace_invitations_email_nonempty",
        "workspace_invitations",
        "length(trim(email)) > 3",
    )
    op.create_check_constraint(
        "ck_workspace_invitations_token_hash_len",
        "workspace_invitations",
        "length(token_hash) = 64",
    )

    json_type = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")
    op.create_table(
        "discord_guild_configs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("guild_id", sa.String(length=32), nullable=False),
        sa.Column("guild_name", sa.String(length=255), nullable=True),
        sa.Column("installed_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("allowed_channel_ids", json_type, server_default="[]", nullable=False),
        sa.Column("sync_cursors", json_type, server_default="{}", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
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
            ["workspace_id"],
            ["workspaces.id"],
            name="fk_discord_guild_configs_workspace_id_workspaces",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["installed_by_user_id"],
            ["users.id"],
            name="fk_discord_guild_configs_installed_by_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("guild_id", name="uq_discord_guild_configs_guild_id"),
    )
    op.create_index(
        "idx_discord_guild_configs_workspace_id",
        "discord_guild_configs",
        ["workspace_id"],
    )


def downgrade() -> None:
    op.drop_index("idx_discord_guild_configs_workspace_id", table_name="discord_guild_configs")
    op.drop_table("discord_guild_configs")

    op.drop_constraint(
        "ck_workspace_invitations_token_hash_len", "workspace_invitations", type_="check"
    )
    op.drop_constraint(
        "ck_workspace_invitations_email_nonempty", "workspace_invitations", type_="check"
    )
    op.drop_constraint("ck_workspace_invitations_role", "workspace_invitations", type_="check")
    op.drop_constraint("ck_workspace_members_role", "workspace_members", type_="check")

    op.drop_constraint("ck_user_integrations_status", "user_integrations", type_="check")
    op.drop_constraint("ck_user_integrations_provider", "user_integrations", type_="check")
    op.drop_index("idx_user_integrations_ws_user_provider", table_name="user_integrations")
    op.alter_column("user_integrations", "workspace_id", existing_type=sa.Uuid(), nullable=True)
