import smtplib
from collections.abc import Callable
from datetime import UTC, datetime

from fastapi import BackgroundTasks
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from app.core.logger import get_logger
from app.core.security import password_context
from app.db.models.user import User
from app.schemas.user import ChangePasswordRequest, ForgotPasswordRequest, ResetPasswordRequest
from app.services.auth import action_tokens, token_service
from app.services.email import email_service
from app.services.otp import otp_store
from app.services.otp.otp_policy import as_utc
from service_constants import FRONTEND_MAGIC_LOGIN_PATH, OTP_PURPOSE_PASSWORD_RESET, OTP_WINDOW

logger = get_logger(__name__)


def _send_forgot_email_safely(
    to_email: str, code: str, magic_url: str, expires_minutes: int
) -> None:
    try:
        email_service.send_forgot_password_email(to_email, code, magic_url, expires_minutes)
    except (OSError, smtplib.SMTPException):
        logger.exception("Forgot password email failed for %s", to_email)


def complete_otp_verification(
    db: Session,
    user: User,
    *,
    now: datetime | None = None,
) -> str:
    issued_at = now or datetime.now(UTC)
    token, jti, expires_at = action_tokens.create_password_reset_token(user, issued_at)
    user.password_reset_verified_until = expires_at
    user.password_reset_jti = jti
    otp_store.invalidate_otps(db, user.id, OTP_PURPOSE_PASSWORD_RESET, issued_at)
    db.commit()
    logger.info("Password reset OTP verified for %s; reset token issued", user.email)
    return token


def forgot_password(
    db: Session,
    request: ForgotPasswordRequest,
    *,
    background_tasks: BackgroundTasks | None = None,
    now: datetime | None = None,
) -> None:
    issued_at = now or datetime.now(UTC)
    email = str(request.email).lower()
    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if user is None:
        logger.info("Forgot password rejected for unknown email %s", email)
        raise AuthServiceError("User not found.", 404)
    if not user.is_active:
        logger.info("Forgot password rejected for inactive account %s", email)
        raise AuthServiceError("This account is inactive.", 403)
    if not user.is_verified:
        logger.info("Forgot password rejected for unverified account %s", email)
        raise AuthServiceError("Please verify your email address first.", 403)

    otp = otp_store.issue_otp(
        db, user, OTP_PURPOSE_PASSWORD_RESET, now=issued_at
    )
    magic_token, jti, expires_at = action_tokens.create_magic_login_token(user, issued_at)
    user.magic_login_jti = jti
    user.magic_login_expires_at = expires_at
    user.password_reset_verified_until = None
    db.commit()

    magic_url = (
        f"{settings.frontend_url.rstrip('/')}{FRONTEND_MAGIC_LOGIN_PATH}?token={magic_token}"
    )
    expires_minutes = int(OTP_WINDOW.total_seconds() // 60)
    args = (user.email, otp, magic_url, expires_minutes)
    if background_tasks is not None:
        background_tasks.add_task(_send_forgot_email_safely, *args)
    else:
        _send_forgot_email_safely(*args)
    logger.info(
        "Forgot password email queued for %s; OTP and magic link expire in %s minutes",
        user.email,
        expires_minutes,
    )
def _apply_new_password(
    db: Session,
    user: User,
    new_password: str,
    issued_at: datetime,
) -> None:
    if password_context.verify(new_password, user.hashed_password):
        raise AuthServiceError("New password must be different from the current password.", 400)
    user.hashed_password = password_context.hash(new_password)
    user.password_reset_verified_until = None
    user.password_reset_jti = None
    user.magic_login_jti = None
    user.magic_login_expires_at = None
    otp_store.invalidate_otps(db, user.id, OTP_PURPOSE_PASSWORD_RESET, issued_at)
    token_service.revoke_user_refresh_tokens(db, user.id, issued_at)
    db.commit()


def reset_password(
    db: Session,
    request: ResetPasswordRequest,
    *,
    now: datetime | None = None,
) -> None:
    issued_at = now or datetime.now(UTC)
    user_id, jti = action_tokens.decode_password_reset_token(request.reset_token)
    user = db.get(User, user_id)
    if (
        user is None
        or not user.is_active
        or user.password_reset_verified_until is None
        or as_utc(user.password_reset_verified_until) <= issued_at
        or user.password_reset_jti != jti
    ):
        raise AuthServiceError("Invalid or expired password reset token.", 400)
    _apply_new_password(db, user, request.new_password, issued_at)
    logger.info("Password updated for user %s (%s); sessions revoked", user.id, user.email)


def change_password(
    db: Session,
    user: User,
    request: ChangePasswordRequest,
    *,
    now: datetime | None = None,
) -> None:
    issued_at = now or datetime.now(UTC)
    if not password_context.verify(request.current_password, user.hashed_password):
        raise AuthServiceError("Current password is incorrect.", 401)
    _apply_new_password(db, user, request.new_password, issued_at)
    logger.info("Password changed for user %s (%s); sessions revoked", user.id, user.email)
