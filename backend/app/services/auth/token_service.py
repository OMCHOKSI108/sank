"""Access and refresh token lifecycle for authenticated sessions."""

from datetime import datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from app.db.models.refresh_token import RefreshToken
from app.db.models.user import User
from app.db.models.workspace_member import WorkspaceMember
from app.schemas.user import LoginResponse, UserResponse
from app.services.auth.token_utils import (
    decode,
    encode,
    hash_token,
    now,
    password_fingerprint,
)
from app.services.otp.otp_policy import as_utc
from service_constants import (
    JWT_PURPOSE_ACCESS,
    JWT_PURPOSE_REFRESH,
)


def create_access_token(user: User, issued_at: datetime | None = None) -> tuple[str, int]:
    issued_at = issued_at or now()
    expires_minutes = settings.jwt_access_expire_minutes
    expires_at = issued_at + timedelta(minutes=expires_minutes)
    payload: dict[str, object] = {
        "sub": str(user.id),
        "purpose": JWT_PURPOSE_ACCESS,
        "iat": issued_at,
        "exp": expires_at,
        "pwf": password_fingerprint(user),
    }
    return encode(payload), expires_minutes * 60


def create_refresh_token(
    db: Session,
    user: User,
    issued_at: datetime | None = None,
) -> tuple[str, int]:
    issued_at = issued_at or now()
    expires_minutes = settings.jwt_refresh_expire_minutes
    expires_at = issued_at + timedelta(minutes=expires_minutes)
    payload: dict[str, object] = {
        "sub": str(user.id),
        "purpose": JWT_PURPOSE_REFRESH,
        "jti": str(uuid4()),
        "iat": issued_at,
        "exp": expires_at,
    }
    token = encode(payload)
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(token),
            expires_at=expires_at,
        )
    )
    return token, expires_minutes * 60


def issue_auth_tokens(
    db: Session,
    user: User,
    issued_at: datetime | None = None,
) -> LoginResponse:
    issued_at = issued_at or now()
    access_token, expires_in = create_access_token(user, issued_at)
    refresh_token, refresh_expires_in = create_refresh_token(db, user, issued_at)
    ws_role = (
        db.scalar(
            select(WorkspaceMember.role).where(
                WorkspaceMember.workspace_id == user.workspace_id,
                WorkspaceMember.user_id == user.id,
            )
        )
        if user.workspace_id
        else None
    )
    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=expires_in,
        refresh_expires_in=refresh_expires_in,
        user=UserResponse(
            id=user.id,
            email=user.email,
            username=user.username,
            role=user.role.name if user.role else None,
            is_active=user.is_active,
            onboarding_complete=user.onboarding_completed_at is not None,
            workspace_id=user.workspace_id,
            workspace_role=ws_role,
        ),
    )


def get_user_from_access_token(db: Session, token: str) -> User:
    payload = decode(
        token,
        JWT_PURPOSE_ACCESS,
        status_code=401,
        message="Invalid or expired access token.",
    )
    try:
        user_id = UUID(str(payload["sub"]))
    except ValueError as exc:
        raise AuthServiceError("Invalid or expired access token.", 401) from exc
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise AuthServiceError("Invalid or expired access token.", 401)
    if payload.get("pwf") != password_fingerprint(user):
        raise AuthServiceError("Invalid or expired access token.", 401)
    return user


def rotate_refresh_token(
    db: Session,
    token: str,
    issued_at: datetime | None = None,
) -> LoginResponse:
    issued_at = issued_at or now()
    payload = decode(
        token,
        JWT_PURPOSE_REFRESH,
        status_code=401,
        message="Invalid or expired refresh token.",
    )
    record = db.execute(
        select(RefreshToken)
        .where(RefreshToken.token_hash == hash_token(token))
        .with_for_update()
    ).scalar_one_or_none()
    if (
        record is None
        or record.revoked_at is not None
        or as_utc(record.expires_at) <= issued_at
        or str(record.user_id) != str(payload["sub"])
    ):
        raise AuthServiceError("Invalid or expired refresh token.", 401)
    user = db.get(User, record.user_id)
    if user is None or not user.is_active:
        raise AuthServiceError("Invalid or expired refresh token.", 401)
    record.revoked_at = issued_at
    return issue_auth_tokens(db, user, issued_at)


def revoke_refresh_token(
    db: Session,
    token: str,
    revoked_at: datetime | None = None,
) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.token_hash == hash_token(token), RefreshToken.revoked_at.is_(None))
        .values(revoked_at=revoked_at or now())
    )


def revoke_user_refresh_tokens(
    db: Session,
    user_id: UUID,
    revoked_at: datetime | None = None,
) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=revoked_at or now())
    )


def delete_user_refresh_tokens(db: Session, user_id: UUID) -> None:
    db.execute(delete(RefreshToken).where(RefreshToken.user_id == user_id))
