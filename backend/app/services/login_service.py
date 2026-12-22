from datetime import UTC, datetime, timedelta

from jose import jwt
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from app.core.logger import get_logger
from app.core.security import password_context
from app.db.models.user import User
from app.schemas.user import LoginRequest, LoginResponse, UserResponse

logger = get_logger(__name__)


def _now() -> datetime:
    return datetime.now(UTC)


def _create_access_token(user: User) -> str:
    issued_at = _now()
    expires_at = issued_at + timedelta(minutes=settings.jwt_access_expire_minutes)
    payload = {
        "sub": str(user.id),
        "purpose": "access",
        "iat": issued_at,
        "exp": expires_at,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def authenticate_user(db: Session, request: LoginRequest) -> LoginResponse:
    identifier = request.identifier.strip().lower()
    logger.info("Login request received for identifier=%s", identifier)
    user = db.execute(
        select(User).where(or_(User.email == identifier, User.username == identifier))
    ).scalar_one_or_none()
    if user is None or not password_context.verify(request.password, user.hashed_password):
        logger.warning("Login failed for identifier=%s: invalid credentials", identifier)
        raise AuthServiceError("Invalid username/email or password.", 401)
    if not user.is_verified:
        logger.warning("Login failed for %s: email address is not verified", user.email)
        raise AuthServiceError("Please verify your email address before logging in.", 403)
    if not user.is_active:
        logger.warning("Login failed for %s: account is inactive", user.email)
        raise AuthServiceError("This account is inactive.", 403)

    token = _create_access_token(user)
    logger.info(
        "Login successful for user %s (%s); access token expires in %s minutes",
        user.id,
        user.email,
        settings.jwt_access_expire_minutes,
    )
    return LoginResponse(
        access_token=token,
        token_type="bearer",
        expires_in=settings.jwt_access_expire_minutes * 60,
        user=UserResponse(
            id=user.id,
            email=user.email,
            username=user.username,
            role=user.role.name if user.role else None,
            is_active=user.is_active,
        ),
    )
