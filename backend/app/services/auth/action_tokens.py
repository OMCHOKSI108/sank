"""Short-lived single-use tokens for password reset and magic login."""

from datetime import datetime, timedelta
from uuid import UUID, uuid4

from app.core.exceptions import AuthServiceError
from app.db.models.user import User
from app.services.auth.token_utils import decode, encode, now
from service_constants import (
    JWT_PURPOSE_MAGIC_LOGIN,
    JWT_PURPOSE_PASSWORD_RESET,
    OTP_WINDOW,
    PASSWORD_RESET_TOKEN_WINDOW,
)


def create_password_reset_token(
    user: User,
    issued_at: datetime | None = None,
) -> tuple[str, str, datetime]:
    issued_at = issued_at or now()
    expires_at = issued_at + PASSWORD_RESET_TOKEN_WINDOW
    jti = str(uuid4())
    payload: dict[str, object] = {
        "sub": str(user.id),
        "purpose": JWT_PURPOSE_PASSWORD_RESET,
        "jti": jti,
        "iat": issued_at,
        "exp": expires_at,
    }
    return encode(payload), jti, expires_at


def decode_password_reset_token(token: str) -> tuple[UUID, str]:
    payload = decode(
        token,
        JWT_PURPOSE_PASSWORD_RESET,
        status_code=400,
        message="Invalid or expired password reset token.",
    )
    try:
        user_id = UUID(str(payload["sub"]))
    except ValueError as exc:
        raise AuthServiceError("Invalid or expired password reset token.", 400) from exc
    jti = payload.get("jti")
    if not isinstance(jti, str) or not jti:
        raise AuthServiceError("Invalid or expired password reset token.", 400)
    return user_id, jti


def create_magic_login_token(
    user: User,
    issued_at: datetime | None = None,
    expires_delta: timedelta | None = None,
) -> tuple[str, str, datetime]:
    issued_at = issued_at or now()
    expires_at = issued_at + (expires_delta or OTP_WINDOW)
    jti = str(uuid4())
    payload: dict[str, object] = {
        "sub": str(user.id),
        "purpose": JWT_PURPOSE_MAGIC_LOGIN,
        "jti": jti,
        "iat": issued_at,
        "exp": expires_at,
    }
    return encode(payload), jti, expires_at


def decode_magic_login_token(token: str) -> tuple[UUID, str]:
    payload = decode(
        token,
        JWT_PURPOSE_MAGIC_LOGIN,
        status_code=401,
        message="Invalid or expired magic login link.",
    )
    try:
        user_id = UUID(str(payload["sub"]))
    except ValueError as exc:
        raise AuthServiceError("Invalid or expired magic login link.", 401) from exc
    jti = payload.get("jti")
    if not isinstance(jti, str) or not jti:
        raise AuthServiceError("Invalid or expired magic login link.", 401)
    return user_id, jti
