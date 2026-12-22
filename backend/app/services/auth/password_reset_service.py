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
from app.schemas.user import ForgotPasswordRequest
from app.services.auth import action_tokens, otp_store
from app.services.email import email_service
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
    user.password_reset_verified_until = issued_at + OTP_WINDOW
    user.password_reset_jti = None
    otp_store.invalidate_otps(db, user.id, OTP_PURPOSE_PASSWORD_RESET, issued_at)
    db.commit()
    logger.info("Password reset OTP verified for %s; reset token issued", user.email)
    return "reset-token-placeholder"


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
    if user is None or not user.is_active or not user.is_verified:
        logger.info("Forgot password skipped for ineligible account %s", email)
        return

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
def reset_password(
    db: Session,
    request: ResetPasswordRequest,
    *,
    now: datetime | None = None,
) -> None:
    issued_at = now or datetime.now(UTC)
    user = db.execute(
        select(User).where(User.email == request.email.lower())
    ).scalar_one_or_none()
    if user is None:
        raise AuthServiceError("Invalid or expired password reset request.", 400)
    if user.password_reset_verified_until is None or \
       user.password_reset_verified_until <= issued_at:
        raise AuthServiceError("OTP verification is required before resetting password.", 400)
    if user.password_reset_jti != request.reset_token.split(".")[-1] if "." in request.reset_token else request.reset_token:
        raise AuthServiceError("Invalid or expired password reset token.", 400)
    if password_context.verify(request.new_password, user.hashed_password):
        raise AuthServiceError("New password must be different from the current password.", 400)
    user.hashed_password = password_context.hash(request.new_password)
    user.password_reset_verified_until = None
    user.password_reset_jti = None
    otp_store.invalidate_otps(db, user.id, OTP_PURPOSE_PASSWORD_RESET, issued_at)
    token_service.revoke_user_refresh_tokens(db, user.id, issued_at)
    db.commit()
    logger.info("Password updated for user %s (%s); sessions revoked", user.id, user.email)
