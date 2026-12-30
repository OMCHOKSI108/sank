# DELIVERABILITY SETUP (Required before sending):
# 1. SPF record: v=spf1 include:_spf.sendgrid.net ~all
# 2. DKIM: Generate via your ESP (SendGrid/Resend/AWS SES)
# 3. DMARC: v=DMARC1; p=none; rua=mailto:dmarc@sankcortex.com
# 4. Use a real domain (sankcortex.com), NOT gmail.com for sending
# 5. Warm up the domain gradually if new
# 6. Test at https://www.mail-tester.com before going live
# 7. Recommended providers: Resend (dev), SendGrid (scale), AWS SES (cheap)

import smtplib
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr, formatdate, make_msgid

from app.core.config import settings
from app.core.logger import get_logger
from app.services.email.email_templates import (
    render_forgot_password_html,
    render_forgot_password_text,
    render_verification_html,
    render_verification_text,
    render_welcome_html,
    render_welcome_text,
)
from app.services.email.email_transport import send_with_retry
from service_constants import (
    FORGOT_PASSWORD_EMAIL_SUBJECT,
    LOGO_PATH,
    VERIFICATION_EMAIL_SUBJECT,
    WELCOME_EMAIL_SUBJECT,
)

logger = get_logger(__name__)


class EmailService:
    """Sends transactional verification and welcome emails through the configured SMTP relay."""

    def __init__(self) -> None:
        self.settings = settings

    def send_verification_email(self, to_email: str, code: str, url: str) -> None:
        """Send the verification email; retry transient SMTP failures."""
        message = self._build_message(
            to_email=to_email,
            subject=VERIFICATION_EMAIL_SUBJECT,
            text=render_verification_text(code, url),
            html=render_verification_html(code, url),
        )
        dev_detail = f"verification code for {to_email}: {code} | link: {url}"
        self._deliver(message, to_email, "Verification email", dev_detail)

    def send_welcome_email(self, to_email: str, username: str, url: str) -> None:
        """Send the welcome email after successful email verification."""
        message = self._build_message(
            to_email=to_email,
            subject=WELCOME_EMAIL_SUBJECT,
            text=render_welcome_text(username, url),
            html=render_welcome_html(username, url),
        )
        dev_detail = f"welcome link for {to_email} (username: {username}): {url}"
        self._deliver(message, to_email, "Welcome email", dev_detail)

    def send_forgot_password_email(
        self,
        to_email: str,
        code: str,
        magic_url: str,
        expires_minutes: int,
    ) -> None:
        """Send the forgot password alert with OTP and magic login link."""
        message = self._build_message(
            to_email=to_email,
            subject=FORGOT_PASSWORD_EMAIL_SUBJECT,
            text=render_forgot_password_text(code, magic_url, expires_minutes),
            html=render_forgot_password_html(code, magic_url, expires_minutes),
        )
        dev_detail = f"forgot password code for {to_email}: {code} | link: {magic_url}"
        self._deliver(message, to_email, "Forgot password email", dev_detail)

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
        send_with_retry(message, smtp_user, label, self.settings)


def send_verification_email(to_email: str, code: str, url: str) -> None:
    """Module-level helper for callers that do not need to reuse EmailService."""
    EmailService().send_verification_email(to_email, code, url)


def send_welcome_email(to_email: str, username: str, url: str) -> None:
    """Module-level helper for welcome emails."""
    EmailService().send_welcome_email(to_email, username, url)


def send_forgot_password_email(
    to_email: str,
    code: str,
    magic_url: str,
    expires_minutes: int,
) -> None:
    """Module-level helper for forgot password emails."""
    EmailService().send_forgot_password_email(to_email, code, magic_url, expires_minutes)


from app.services.email.workspace_emails import (
    send_discord_bot_install,
    send_team_member_credentials,
    send_workspace_invitation,
)


def send_discord_bot_install_email(
    to_email: str,
    workspace_name: str,
    install_url: str,
    connected_provider_label: str,
) -> None:
    send_discord_bot_install(
        EmailService(), to_email, workspace_name, install_url, connected_provider_label
    )


def send_workspace_invitation_email(to_email: str, workspace_name: str, inviter_name: str, url: str) -> None:
    send_workspace_invitation(EmailService(), to_email, workspace_name, inviter_name, url)


def send_team_member_credentials_email(
    to_email: str,
    inviter_username: str,
    workspace_name: str,
    password: str,
    login_url: str,
) -> None:
    send_team_member_credentials(
        EmailService(), to_email, inviter_username, workspace_name, password, login_url
    )
