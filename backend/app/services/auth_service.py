import secrets
import smtplib
from datetime import UTC, datetime, timedelta
from uuid import UUID

from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from app.core.logger import get_logger
from app.core.security import password_context
from app.db.models.user import User
from app.schemas.user import SignupRequest
from app.services.email_service import send_verification_email, send_welcome_email
from app.services.otp_policy import MAX_OTP_REQUESTS, OTP_WINDOW, as_utc, check_rate_limit
from app.services.role_service import get_or_create_role
from app.services.username_service import generate_username

logger = get_logger(__name__)
OTP_LENGTH = 6


def _now() -> datetime:
    return datetime.now(UTC)


def _create_verification_token(user: User) -> str:
    issued_at = _now()
    expires_at = issued_at + timedelta(minutes=settings.jwt_verification_expire_minutes)
    payload = {"sub": str(user.id), "purpose": "email_verification", "iat": issued_at, "exp": expires_at}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def _create_otp() -> str:
    return f"{secrets.randbelow(10**OTP_LENGTH):0{OTP_LENGTH}d}"


def signup(db: Session, request: SignupRequest) -> str:
    email = str(request.email).lower()
    logger.info("Signup request received for %s", email)
    user = db.execute(select(User).where(User.email == email).with_for_update()).scalar_one_or_none()

    if user and user.is_verified:
        logger.warning("Signup rejected for %s: account is already verified", email)
        raise AuthServiceError("An account with this email already exists.", 409)

    role = get_or_create_role(db, request.role)

    if user is None:
        logger.info("Creating new unverified user for %s", email)
        user = User(email=email, verification_attempts=0)
        db.add(user)
    else:
        logger.info("Existing unverified user %s requested a new OTP", email)

    check_rate_limit(user, _now())
    user.hashed_password = password_context.hash(request.password)
    user.first_name = request.first_name.strip()
    user.last_name = request.last_name.strip()
    user.phone_number = request.phone_number
    user.role = role
    user.organization_name = request.organization_name
    user.team_size = request.team_size
    user.is_verified = False
    db.commit()
    db.refresh(user)

    token = _create_verification_token(user)
    otp = _create_otp()
    user.verification_otp_hash = password_context.hash(otp)
    user.verification_otp_expires_at = _now() + OTP_WINDOW
    db.commit()
    logger.info(
        "OTP generated for %s; OTP expires at %s; link token expires in %s minutes",
        user.email,
        user.verification_otp_expires_at.isoformat(),
        settings.jwt_verification_expire_minutes,
    )
    try:
        verification_url = f"{settings.backend_url.rstrip('/')}/auth/verify-email?token={token}"
        send_verification_email(user.email, otp, verification_url)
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


def _mark_verified(db: Session, user: User) -> None:
    was_verified = user.is_verified
    user.is_verified = True
    user.verification_attempts = 0
    user.verification_cooldown_until = None
    user.verification_otp_hash = None
    user.verification_otp_expires_at = None
    if not user.username:
        user.username = generate_username(db, user.first_name, user.last_name, user.email)
    db.commit()
    logger.info(
        "Email verified for user %s (%s); username=%s; resend counters reset",
        user.id,
        user.email,
        user.username,
    )
    if not was_verified:
        _send_welcome(user)


def verify_email(db: Session, token: str | None = None, email: str | None = None, otp: str | None = None) -> None:
    if token:
        try:
            payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
            if payload.get("purpose") != "email_verification" or not payload.get("sub"):
                logger.warning("Email verification failed: token purpose or subject is invalid")
                raise AuthServiceError("Invalid verification token.", 400)
            user = db.get(User, UUID(payload["sub"]))
        except (JWTError, TypeError, ValueError) as exc:
            logger.warning("Email verification failed: invalid or expired token (%s)", type(exc).__name__)
            raise AuthServiceError("Invalid or expired verification token.", 400) from exc
        if user is None:
            logger.warning("Email verification failed: token user not found")
            raise AuthServiceError("Invalid verification token.", 400)
        _mark_verified(db, user)
        return
    if email and otp:
        verify_otp(db, email=email, otp=otp)
        return
    logger.warning("Email verification failed: no token or email/OTP provided")
    raise AuthServiceError("Provide a verification token or email and OTP.", 400)


def verify_otp(db: Session, email: str, otp: str) -> None:
    email = email.lower()
    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if user is None or not user.verification_otp_hash or not user.verification_otp_expires_at:
        logger.warning("OTP verification failed for %s: no active OTP found", email)
        raise AuthServiceError("Invalid or expired verification code.", 400)
    if as_utc(user.verification_otp_expires_at) <= _now():
        logger.warning(
            "OTP verification failed for %s: code expired at %s",
            email,
            user.verification_otp_expires_at.isoformat(),
        )
        raise AuthServiceError("Invalid or expired verification code.", 400)
    if not password_context.verify(otp, user.verification_otp_hash):
        logger.warning("OTP verification failed for %s: incorrect code", email)
        raise AuthServiceError("Invalid or expired verification code.", 400)
    _mark_verified(db, user)
