from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import AuthServiceError
from app.core.logger import get_logger
from app.db.models.user import User
from app.services.auth import token_service
from service_constants import SUPERADMIN_ROLE_NAMES, SUPERADMIN_ROLE_SLUGS

logger = get_logger(__name__)


def is_superadmin(user: User) -> bool:
    role = user.role
    if role is None:
        return False
    role_name = role.name.strip().lower()
    role_slug = role.slug.strip().lower()
    return role_name in SUPERADMIN_ROLE_NAMES or role_slug in SUPERADMIN_ROLE_SLUGS


def delete_account(db: Session, current_user: User, user_id: UUID) -> None:
    if not is_superadmin(current_user):
        logger.warning(
            "Account deletion forbidden for %s: role=%s",
            current_user.email,
            current_user.role.name if current_user.role else None,
        )
        raise AuthServiceError("Only Superadmin can delete accounts.", 403)
    if current_user.id == user_id:
        raise AuthServiceError("You cannot delete your own account.", 400)
    target = db.get(User, user_id)
    if target is None:
        raise AuthServiceError("User not found.", 404)
    token_service.delete_user_refresh_tokens(db, user_id)
    db.delete(target)
    db.commit()
    logger.info("Account %s (%s) deleted by %s", user_id, target.email, current_user.email)
