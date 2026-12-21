import logging
from pathlib import Path

from alembic import command
from alembic.config import Config

from app.core.config import settings

logger = logging.getLogger(__name__)
ALEMBIC_CONFIG_PATH = Path(__file__).resolve().parents[2] / "alembic.ini"


def upgrade_database() -> None:
    """Apply all pending migrations before the API starts serving requests."""
    alembic_config = Config(str(ALEMBIC_CONFIG_PATH))
    alembic_config.set_main_option("sqlalchemy.url", settings.database_url.replace("%", "%%"))
    logger.info("Applying database migrations")
    command.upgrade(alembic_config, "head")
    logger.info("Database schema is up to date")
