import smtplib
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from fastapi import BackgroundTasks
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from app.core.logger import get_logger
from app.core.security import password_context
from app.db.models.role import Role
from app.db.models.user import User
from app.schemas.user import SignupRequest
from app.services.auth.password_reset_service import complete_otp_verification
from app.services.auth.token_utils import decode, encode
from app.services.email.email_service import send_verification_email, send_welcome_email
from app.services.otp import otp_store as otp_service
from app.services.otp.otp_policy import check_rate_limit, generate_otp
from app.services.role.role_service import get_or_create_role
from app.services.username.username_service import generate_username
from service_constants import (
    DEFAULT_SIGNUP_ROLE_NAME,
    JWT_PURPOSE_EMAIL_VERIFICATION,
    MAX_OTP_REQUESTS,
    OTP_PURPOSE_PASSWORD_RESET,
    OTP_PURPOSE_SIGNUP,
)

logger = get_logger(__name__)


def _now() -> datetime:
    return datetime.now(UTC)


def _create_verification_token(user: User) -> tuple[str, str]:
    issued_at = _now()
    expires_at = issued_at + timedelta(minutes=settings.jwt_verification_expire_minutes)
    jti = str(uuid4())
    payload = {
        "sub": str(user.id),
        "purpose": JWT_PURPOSE_EMAIL_VERIFICATION,
        "jti": jti,
        "iat": issued_at,
        "exp": expires_at,
    }
    return encode(payload), jti


def _create_otp() -> str:
    return generate_otp()


def _verification_url(token: str) -> str:
    return f"{settings.backend_url.rstrip('/')}/auth/verify-email?token={token}"


def signup(db: Session, request: SignupRequest) -> str:
    email = str(request.email).lower()
    now = _now()
    logger.info("Signup request received for %s", email)
    user = db.execute(select(User).where(User.email == email).with_for_update()).scalar_one_or_none()
    if user and user.is_verified:
        logger.warning("Signup rejected for %s: account is already verified", email)
        raise AuthServiceError("An account with this email already exists.", 409)

    if request.role_id is not None:
        role = db.get(Role, request.role_id)
        if role is None:
            logger.warning("Signup rejected for %s: role %s not found", email, request.role_id)
            raise AuthServiceError("Invalid role.", 400)
    else:
        role = get_or_create_role(db, DEFAULT_SIGNUP_ROLE_NAME)
    if user is None:
        user = User(email=email, verification_attempts=0)
        db.add(user)
    check_rate_limit(user, now)
    user.hashed_password = password_context.hash(request.password)
    user.first_name = request.first_name.strip()
    user.last_name = request.last_name.strip()
    user.phone_number = request.phone_number
    user.role = role
    user.organization_name = request.organization_name
    user.team_size = request.team_size
    user.is_verified = False
    db.flush()

    token, jti = _create_verification_token(user)
    user.email_verification_jti = jti
    otp = otp_service.issue_otp(
        db, user, OTP_PURPOSE_SIGNUP, now=now, code=_create_otp()
    )
    db.commit()
    try:
        send_verification_email(user.email, otp, _verification_url(token))
    except (OSError, smtplib.SMTPException) as exc:
        logger.exception("Verification email failed for %s", user.email)
        raise AuthServiceError("Unable to send verification email.", 503) from exc
    logger.info(
        "Verification email dispatched for %s (OTP request %s/%s)",
        user.email,
        user.verification_attempts,
        MAX_OTP_REQUESTS,
    )
    return token


def _send_welcome(user: User) -> None:
    welcome_url = settings.frontend_url.rstrip("/") or "http://localhost:3000"
    try:
        send_welcome_email(user.email, user.username or user.email.split("@")[0], welcome_url)
    except (OSError, smtplib.SMTPException):
        logger.exception("Welcome email failed for %s", user.email)
    else:
        logger.info("Welcome email dispatched for %s (username: %s)", user.email, user.username)


def _send_verification_safely(to_email: str, otp: str, url: str) -> None:
    try:
        send_verification_email(to_email, otp, url)
    except (OSError, smtplib.SMTPException):
        logger.exception("Verification email failed for %s", to_email)


def _mark_verified(db: Session, user: User, now: datetime) -> None:
    was_verified = user.is_verified
    user.is_verified = True
    user.verification_attempts = 0
    user.verification_cooldown_until = None
    user.last_verification_request_at = None
    user.email_verification_jti = None
    otp_service.invalidate_otps(db, user.id, OTP_PURPOSE_SIGNUP, now)
    if not user.username:
        user.username = generate_username(db, user.first_name, user.last_name, user.email)
    db.commit()
    logger.info("Email verified for user %s (%s); username=%s", user.id, user.email, user.username)
    if not was_verified:
        _send_welcome(user)


def verify_email(db: Session, token: str) -> None:
    payload = decode(
        token,
        JWT_PURPOSE_EMAIL_VERIFICATION,
        status_code=400,
        message="Invalid or expired verification token.",
    )
    jti = payload.get("jti")
    try:
        user = db.get(User, UUID(str(payload["sub"])))
    except ValueError as exc:
        raise AuthServiceError("Invalid verification token.", 400) from exc
    if user is None or not isinstance(jti, str) or user.email_verification_jti != jti:
        raise AuthServiceError("Invalid or expired verification token.", 400)
    _mark_verified(db, user, _now())


def verify_otp(db: Session, email: str, otp: str) -> str | None:
    user = db.execute(select(User).where(User.email == email.lower())).scalar_one_or_none()
    if user is None:
        raise AuthServiceError("Invalid or expired verification code.", 400)
    now = _now()
    record = otp_service.verify_otp_code(db, user, otp, now=now)
    if record.purpose == OTP_PURPOSE_PASSWORD_RESET:
        return complete_otp_verification(db, user, now=now)
    if record.purpose != OTP_PURPOSE_SIGNUP:
        raise AuthServiceError("Invalid or expired verification code.", 400)
    _mark_verified(db, user, now)
    return None


def resend_verification(
    db: Session,
    email: str,
    *,
    background_tasks: BackgroundTasks | None = None,
    now: datetime | None = None,
) -> None:
    issued_at = now or _now()
    user = db.execute(select(User).where(User.email == email.lower())).scalar_one_or_none()
    if user is None or user.is_verified or not user.is_active:
        logger.info("Resend verification skipped for %s", email.lower())
        return
    check_rate_limit(user, issued_at)
    token, jti = _create_verification_token(user)
    user.email_verification_jti = jti
    otp = otp_service.issue_otp(
        db, user, OTP_PURPOSE_SIGNUP, now=issued_at, code=_create_otp()
    )
    db.commit()
    url = _verification_url(token)
    if background_tasks is not None:
        background_tasks.add_task(_send_verification_safely, user.email, otp, url)
    else:
        _send_verification_safely(user.email, otp, url)
