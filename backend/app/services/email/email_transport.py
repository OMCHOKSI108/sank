import smtplib
import time
from email.mime.multipart import MIMEMultipart

from app.core.config import Settings
from app.core.logger import get_logger
from service_constants import (
    MAX_ATTEMPTS,
    PERMANENT_ERRORS,
    SMTP_TIMEOUT_SECONDS,
    TRANSIENT_ERRORS,
)

logger = get_logger(__name__)


def send_with_retry(
    message: MIMEMultipart,
    smtp_user: str,
    label: str,
    settings: Settings,
) -> None:
    recipient = str(message["To"])
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            _send_once(message, smtp_user, settings)
            logger.info("%s sent to %s", label, recipient)
            return
        except PERMANENT_ERRORS as exc:
            logger.error("Permanent SMTP failure for %s: %s", recipient, exc)
            raise
        except TRANSIENT_ERRORS as exc:
            if attempt == MAX_ATTEMPTS:
                logger.exception(
                    "%s failed after %s attempts for %s",
                    label,
                    attempt,
                    recipient,
                )
                raise
            delay = 2 ** (attempt - 1)
            logger.warning(
                "Transient SMTP error for %s (attempt %s/%s): %s; retrying in %ss",
                recipient,
                attempt,
                MAX_ATTEMPTS,
                exc,
                delay,
            )
            time.sleep(delay)
        except smtplib.SMTPException:
            logger.exception("SMTP failure while sending %s to %s", label.lower(), recipient)
            raise


def _send_once(message: MIMEMultipart, smtp_user: str, settings: Settings) -> None:
    with smtplib.SMTP(
        settings.smtp_host,
        settings.smtp_port,
        timeout=SMTP_TIMEOUT_SECONDS,
    ) as smtp:
        smtp.ehlo()
        if settings.smtp_use_tls:
            smtp.starttls()
            smtp.ehlo()
        smtp.login(smtp_user, settings.smtp_password)
        smtp.send_message(message)
