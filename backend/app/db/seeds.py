from app.core.logger import get_logger
from app.db.session import SessionLocal
from app.services.role.role_service import seed_default_roles

logger = get_logger(__name__)


def seed_database() -> None:
    """Seed required rows whenever the application boots."""
    with SessionLocal() as db:
        roles = seed_default_roles(db)
        role_names = [role.name for role in roles]
    logger.info("Default roles ensured: %s", ", ".join(role_names))
