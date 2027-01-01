"""Enable live search fetch for Notion in source_definitions."""

from alembic import op

revision = "0015_enable_notion_live_fetch"
down_revision = "0014_workspace_live"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "UPDATE source_definitions SET supports_live_fetch = true WHERE provider = 'notion'"
    )


def downgrade() -> None:
    op.execute(
        "UPDATE source_definitions SET supports_live_fetch = false WHERE provider = 'notion'"
    )
