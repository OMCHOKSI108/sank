"""Shared JWT and token-hashing helpers for the auth service."""

import hashlib
from datetime import UTC, datetime

from jose import JWTError, jwt

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from app.db.models.user import User


def now() -> datetime:
    return datetime.now(UTC)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def password_fingerprint(user: User) -> str:
    return hashlib.sha256(user.hashed_password.encode("utf-8")).hexdigest()[:16]


def encode(payload: dict[str, object]) -> str:
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode(
    token: str,
    expected_purpose: str,
    *,
    status_code: int,
    message: str,
) -> dict[str, object]:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except (JWTError, TypeError, ValueError) as exc:
        raise AuthServiceError(message, status_code) from exc
    if payload.get("purpose") != expected_purpose or not payload.get("sub"):
        raise AuthServiceError(message, status_code)
    return payload
