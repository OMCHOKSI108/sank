"""Remove Outlook from source_definitions."""

from alembic import op

revision = "0016_remove_outlook_source"
down_revision = "0015_enable_notion_live_fetch"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("DELETE FROM context_memories WHERE source_provider = 'outlook'")
    op.execute("DELETE FROM user_integrations WHERE provider = 'outlook'")
    op.execute("DELETE FROM source_definitions WHERE provider = 'outlook'")


def downgrade() -> None:
    op.execute(
        "INSERT INTO source_definitions "
        "(id, provider, display_name, description, routing_keywords, "
        "supports_indexed_memory, supports_live_fetch, is_enabled) "
        "VALUES (gen_random_uuid(), 'outlook', 'Outlook', "
        "'Outlook email threads and calendar events.', "
        "'[\"outlook\",\"email\",\"mail\",\"calendar\"]'::jsonb, true, false, true) "
        "ON CONFLICT (provider) DO NOTHING"
    )
