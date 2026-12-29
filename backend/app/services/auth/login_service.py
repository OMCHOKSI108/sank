from datetime import UTC, datetime

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthServiceError
from app.core.logger import get_logger
from app.core.security import password_context
from app.db.models.user import User
from app.db.models.workspace_invitation import WorkspaceInvitation
from app.schemas.user import LoginRequest, LoginResponse
from app.services.auth import action_tokens, token_service
from app.services.otp import otp_store
from app.services.otp.otp_policy import as_utc
from service_constants import OTP_PURPOSE_PASSWORD_RESET

logger = get_logger(__name__)


def _now() -> datetime:
    return datetime.now(UTC)


def _record_login_and_accept_invitation(db: Session, user: User, login_at: datetime) -> None:
    if user.first_login_at is None:
        user.first_login_at = login_at
    user.last_login_at = login_at
    user.login_count = (user.login_count or 0) + 1
    if user.workspace_id is not None:
        pending_invite = db.scalar(
            select(WorkspaceInvitation)
            .where(
                WorkspaceInvitation.workspace_id == user.workspace_id,
                WorkspaceInvitation.email == user.email.lower(),
                WorkspaceInvitation.accepted_at.is_(None),
                WorkspaceInvitation.revoked_at.is_(None),
                WorkspaceInvitation.expires_at > login_at,
            )
            .order_by(WorkspaceInvitation.created_at.desc())
        )
        if pending_invite is not None:
            pending_invite.accepted_at = login_at


def authenticate_user(
    db: Session,
    request: LoginRequest,
    now: datetime | None = None,
) -> LoginResponse:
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

    login_at = now or _now()
    _record_login_and_accept_invitation(db, user, login_at)
    result = token_service.issue_auth_tokens(db, user, login_at)
    db.commit()
    logger.info("Login successful for user %s (%s)", user.id, user.email)
    return result


def login_with_magic_token(
    db: Session,
    token: str,
    now: datetime | None = None,
) -> LoginResponse:
    issued_at = now or _now()
    user_id, jti = action_tokens.decode_magic_login_token(token)
    user = db.execute(
        select(User).where(User.id == user_id).with_for_update()
    ).scalar_one_or_none()
    if (
        user is None
        or not user.magic_login_jti
        or user.magic_login_jti != jti
        or not user.magic_login_expires_at
        or as_utc(user.magic_login_expires_at) <= issued_at
    ):
        raise AuthServiceError("Invalid or expired magic login link.", 401)
    if not user.is_active:
        logger.warning("Magic login failed for %s: account is inactive", user.email)
        raise AuthServiceError("This account is inactive.", 403)
    if not user.is_verified:
        logger.warning("Magic login failed for %s: email address is not verified", user.email)
        raise AuthServiceError("Please verify your email address before logging in.", 403)

    user.magic_login_jti = None
    user.magic_login_expires_at = None
    user.password_reset_jti = None
    user.password_reset_verified_until = None
    otp_store.invalidate_otps(db, user.id, OTP_PURPOSE_PASSWORD_RESET, issued_at)
    _record_login_and_accept_invitation(db, user, issued_at)
    result = token_service.issue_auth_tokens(db, user, issued_at)
    db.commit()
    logger.info("Magic login successful for user %s (%s); link and OTP invalidated", user.id, user.email)
    return result


def refresh_access_token(
    db: Session,
    token: str,
    now: datetime | None = None,
) -> LoginResponse:
    result = token_service.rotate_refresh_token(db, token, now or _now())
    db.commit()
    logger.info("Refresh token rotated for user %s", result.user.id)
    return result
