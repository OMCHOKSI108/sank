import logging
from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

logger = logging.getLogger(__name__)

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def check_database_connection() -> bool:
    """Check PostgreSQL availability and log a useful startup message."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        logger.info("Database connection established")
        return True
    except ModuleNotFoundError:
        logger.error("Database check skipped: install psycopg[binary] to enable PostgreSQL")
    except Exception as exc:  # noqa: BLE001 - startup must continue when DB is unavailable
        logger.warning("Database is not connected: %s", exc)
    return False
