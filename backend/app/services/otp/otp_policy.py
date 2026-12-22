import secrets
from datetime import UTC, datetime, timedelta
from math import ceil

from app.core.exceptions import AuthServiceError
from app.core.logger import get_logger
from app.db.models.user import User
from service_constants import (
    COOLDOWN_WINDOW,
    FIRST_RESEND_DELAY,
    MAX_OTP_REQUESTS,
    OTP_LENGTH,
    SECOND_RESEND_DELAY,
)

logger = get_logger(__name__)


def generate_otp() -> str:
    """Generate a numeric OTP using the configured OTP length."""
    return f"{secrets.randbelow(10**OTP_LENGTH):0{OTP_LENGTH}d}"


def as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _wait_error(wait: timedelta) -> AuthServiceError:
    seconds = max(1, ceil(wait.total_seconds()))
    if seconds >= 120:
        minutes = ceil(seconds / 60)
        unit = "minute" if minutes == 1 else "minutes"
        return AuthServiceError(
            f"Please wait {minutes} {unit} before requesting another verification code.",
            429,
        )
    unit = "second" if seconds == 1 else "seconds"
    return AuthServiceError(
        f"Please wait {seconds} {unit} before requesting another verification code.",
        429,
    )


def check_rate_limit(user: User, now: datetime) -> None:
    cooldown_until = user.verification_cooldown_until
    if cooldown_until and as_utc(cooldown_until) > now:
        wait = as_utc(cooldown_until) - now
        logger.warning(
            "OTP request blocked for %s: 15-minute cooldown active (%ss remaining)",
            user.email,
            ceil(wait.total_seconds()),
        )
        raise _wait_error(wait)
    if cooldown_until and as_utc(cooldown_until) <= now:
        logger.info("OTP cooldown expired for %s; starting a new OTP request cycle", user.email)
        user.verification_cooldown_until = None
        user.verification_attempts = 0
        user.last_verification_request_at = None

    attempts = user.verification_attempts or 0
    last_request_at = user.last_verification_request_at
    if last_request_at and attempts == 1:
        wait = FIRST_RESEND_DELAY - (now - as_utc(last_request_at))
        if wait > timedelta(0):
            logger.warning(
                "OTP resend blocked for %s: 20-second delay not met (%ss remaining)",
                user.email,
                ceil(wait.total_seconds()),
            )
            raise _wait_error(wait)
    elif last_request_at and attempts == 2:
        wait = SECOND_RESEND_DELAY - (now - as_utc(last_request_at))
        if wait > timedelta(0):
            logger.warning(
                "OTP resend blocked for %s: 90-second delay not met (%ss remaining)",
                user.email,
                ceil(wait.total_seconds()),
            )
            raise _wait_error(wait)
    elif attempts >= MAX_OTP_REQUESTS:
        logger.warning(
            "OTP request blocked for %s: maximum %s requests reached",
            user.email,
            MAX_OTP_REQUESTS,
        )
        user.verification_cooldown_until = now + COOLDOWN_WINDOW
        raise _wait_error(COOLDOWN_WINDOW)

    user.verification_attempts = attempts + 1
    user.last_verification_request_at = now
    if user.verification_attempts >= MAX_OTP_REQUESTS:
        user.verification_cooldown_until = now + COOLDOWN_WINDOW
        logger.info(
            "OTP request %s/%s accepted for %s; 15-minute cooldown until %s",
            user.verification_attempts,
            MAX_OTP_REQUESTS,
            user.email,
            user.verification_cooldown_until.isoformat(),
        )
    else:
        delay = FIRST_RESEND_DELAY if user.verification_attempts == 1 else SECOND_RESEND_DELAY
        logger.info(
            "OTP request %s/%s accepted for %s; next resend allowed in %ss",
            user.verification_attempts,
            MAX_OTP_REQUESTS,
            user.email,
            int(delay.total_seconds()),
        )
