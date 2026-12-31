"""Enable live Slack and Google sources and expand Workspace routing."""
from alembic import op

revision = "0014_workspace_live"
down_revision = "0013_switch_embedding_dim_768"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""UPDATE source_definitions SET supports_live_fetch = true
                  WHERE provider IN ('slack','google_chat','google_workspace')""")
    op.execute("""UPDATE source_definitions
                  SET description = 'Gmail, Drive files, Docs, Sheets, Slides, Forms, Calendar, Chat, Meet, Contacts, Tasks and Classroom',
                  routing_keywords = '["google","gmail","email","drive","file","docs","sheets","slides","forms","calendar","chat","meet","contacts","tasks","classroom"]'
                  WHERE provider = 'google_workspace'""")


def downgrade():
    op.execute("""UPDATE source_definitions SET supports_live_fetch = false
                  WHERE provider IN ('slack','google_chat','google_workspace')""")
    op.execute("""UPDATE source_definitions
                  SET description = 'Gmail threads, Google Drive files, and Calendar events.',
                  routing_keywords = '["gmail","drive","email","calendar","file"]'
                  WHERE provider = 'google_workspace'""")
