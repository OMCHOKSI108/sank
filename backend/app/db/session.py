import logging

from app.core.config import settings


logger = logging.getLogger(__name__)


def check_database_connection() -> bool:
    """Check PostgreSQL availability and log a useful startup message."""
    try:
        import psycopg

        database_url = settings.database_url.replace("postgresql+psycopg://", "postgresql://")
        with psycopg.connect(database_url, connect_timeout=3):
            logger.info("Database connection established")
        return True
    except ModuleNotFoundError:
        logger.error("Database check skipped: install psycopg[binary] to enable PostgreSQL")
    except Exception as exc:  # noqa: BLE001 - startup must continue when DB is unavailable
        logger.warning("Database is not connected: %s", exc)
    return False

