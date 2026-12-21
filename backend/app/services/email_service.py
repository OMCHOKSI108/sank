# DELIVERABILITY SETUP (Required before sending):
# 1. SPF record: v=spf1 include:_spf.sendgrid.net ~all
# 2. DKIM: Generate via your ESP (SendGrid/Resend/AWS SES)
# 3. DMARC: v=DMARC1; p=none; rua=mailto:dmarc@sankcortex.com
# 4. Use a real domain (sankcortex.com), NOT gmail.com for sending
# 5. Warm up the domain gradually if new
# 6. Test at https://www.mail-tester.com before going live
# 7. Recommended providers: Resend (dev), SendGrid (scale), AWS SES (cheap)

import smtplib
import time
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr, formatdate, make_msgid
from pathlib import Path

from app.core.config import settings
from app.core.logger import get_logger
from app.services.email_template import render_verification_html, render_verification_text
from app.services.welcome_template import render_welcome_html, render_welcome_text

logger = get_logger(__name__)
LOGO_PATH = Path(__file__).resolve().parent / "email" / "assets" / "logo.png"
MAX_ATTEMPTS = 3
SMTP_TIMEOUT_SECONDS = 15
PERMANENT_ERRORS = (
    smtplib.SMTPAuthenticationError,
    smtplib.SMTPRecipientsRefused,
    smtplib.SMTPSenderRefused,
    smtplib.SMTPDataError,
)
TRANSIENT_ERRORS = (
    smtplib.SMTPServerDisconnected,
    smtplib.SMTPConnectError,
    smtplib.SMTPHeloError,
    ConnectionError,
    TimeoutError,
    OSError,
)


class EmailService:
    """Sends transactional verification and welcome emails through the configured SMTP relay."""

    def __init__(self) -> None:
        self.settings = settings

    def send_verification_email(self, to_email: str, code: str, url: str) -> None:
        """Send the verification email; retry transient SMTP failures."""
        message = self._build_message(
            to_email=to_email,
            subject="Verify your Sank Cortex account",
            text=render_verification_text(code, url),
            html=render_verification_html(code, url),
        )
        dev_detail = f"verification code for {to_email}: {code} | link: {url}"
        self._deliver(message, to_email, "Verification email", dev_detail)

    def send_welcome_email(self, to_email: str, username: str, url: str) -> None:
        """Send the welcome email after successful email verification."""
        message = self._build_message(
            to_email=to_email,
            subject="Welcome to Sank Cortex",
            text=render_welcome_text(username, url),
            html=render_welcome_html(username, url),
        )
        dev_detail = f"welcome link for {to_email} (username: {username}): {url}"
        self._deliver(message, to_email, "Welcome email", dev_detail)

    def _build_message(
        self,
        *,
        to_email: str,
        subject: str,
        text: str,
        html: str,
    ) -> MIMEMultipart:
        message = MIMEMultipart("related")
        message["MIME-Version"] = "1.0"
        message["From"] = formataddr((self.settings.smtp_from_name, self.settings.smtp_from_email))
        message["To"] = to_email
        message["Subject"] = subject
        message["Reply-To"] = self.settings.smtp_from_email
        message["Date"] = formatdate(localtime=True)
        domain = self.settings.smtp_from_email.split("@")[-1]
        message["Message-ID"] = make_msgid(domain=domain)
        message["X-Mailer"] = "Sank Cortex Mailer"
        message["List-Unsubscribe"] = f"<mailto:unsubscribe@{domain}?subject=unsubscribe>"
        message["List-Unsubscribe-Post"] = "List-Unsubscribe=One-Click"
        message["Auto-Submitted"] = "auto-generated"

        alternative = MIMEMultipart("alternative")
        alternative.attach(MIMEText(text, "plain", "utf-8"))
        alternative.attach(MIMEText(html, "html", "utf-8"))
        message.attach(alternative)

        if LOGO_PATH.exists():
            image = MIMEImage(LOGO_PATH.read_bytes(), _subtype="png")
            image.add_header("Content-ID", "<sank-logo>")
            image.add_header("Content-Disposition", "inline", filename="sank-logo.png")
            message.attach(image)
        else:
            logger.warning("Email logo missing at %s", LOGO_PATH)
        return message

    def _deliver(
        self,
        message: MIMEMultipart,
        to_email: str,
        label: str,
        dev_detail: str,
    ) -> None:
        if not self.settings.smtp_enabled:
            if self.settings.environment.lower() == "production":
                logger.warning("SMTP disabled; %s not sent to %s", label.lower(), to_email)
            else:
                logger.info("SMTP disabled; %s", dev_detail)
            return
        smtp_user = self.settings.smtp_user or self.settings.smtp_username
        if not smtp_user or not self.settings.smtp_password:
            raise smtplib.SMTPException(
                "SMTP_USER and SMTP_PASSWORD are required when SMTP is enabled"
            )
        self._send_with_retry(message, smtp_user, label)

    def _send_with_retry(self, message: MIMEMultipart, smtp_user: str, label: str) -> None:
        recipient = str(message["To"])
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                self._send_once(message, smtp_user)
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

    def _send_once(self, message: MIMEMultipart, smtp_user: str) -> None:
        with smtplib.SMTP(
            self.settings.smtp_host,
            self.settings.smtp_port,
            timeout=SMTP_TIMEOUT_SECONDS,
        ) as smtp:
            smtp.ehlo()
            if self.settings.smtp_use_tls:
                smtp.starttls()
                smtp.ehlo()
            smtp.login(smtp_user, self.settings.smtp_password)
            smtp.send_message(message)


def send_verification_email(to_email: str, code: str, url: str) -> None:
    """Module-level helper for callers that do not need to reuse EmailService."""
    EmailService().send_verification_email(to_email, code, url)


def send_welcome_email(to_email: str, username: str, url: str) -> None:
    """Module-level helper for welcome emails."""
    EmailService().send_welcome_email(to_email, username, url)
