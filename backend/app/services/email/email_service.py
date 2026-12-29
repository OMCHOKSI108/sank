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


def _render_branded_card_html(
    *,
    title: str,
    preheader: str,
    heading: str,
    body_html: str,
    cta_label: str,
    cta_url: str,
) -> str:
    return f"""<!doctype html>
<html lang="en" xmlns="http://www.w3.org/1999/xhtml">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="x-apple-disable-message-reformatting">
  <title>{title}</title>
</head>
<body style="margin:0;padding:0;background-color:#F9FAFB;color:#111827;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;">
  <span style="display:none!important;visibility:hidden;mso-hide:all;font-size:1px;line-height:1px;max-height:0;max-width:0;opacity:0;overflow:hidden;">{preheader}</span>
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:#F9FAFB;padding:36px 0;">
    <tr>
      <td align="center" style="padding:0 12px;">
        <table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" style="width:600px;max-width:100%;background-color:#FFFFFF;border:1px solid #E5E7EB;border-radius:10px;border-collapse:separate;">
          <tr>
            <td style="padding:24px 36px;border-bottom:1px solid #E5E7EB;text-align:center;">
              <img src="cid:sank-logo" alt="Sank" width="36" height="36" style="display:inline-block;vertical-align:middle;border:0;outline:none;text-decoration:none;">
              <span style="display:inline-block;vertical-align:middle;margin-left:10px;font-size:18px;font-weight:700;color:#111827;">Sank</span>
            </td>
          </tr>
          <tr>
            <td style="padding:36px;">
              <h1 style="margin:0 0 14px;font-size:22px;line-height:1.3;font-weight:700;color:#111827;">{heading}</h1>
              {body_html}
              <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:24px 0;">
                <tr>
                  <td align="center" bgcolor="#6D5DFC" style="border-radius:8px;">
                    <a href="{cta_url}" style="display:inline-block;padding:12px 28px;font-size:15px;line-height:1.4;font-weight:600;color:#FFFFFF;text-decoration:none;border-radius:8px;">{cta_label}</a>
                  </td>
                </tr>
              </table>
              <p style="margin:0;font-size:12px;line-height:1.6;color:#6B7280;word-break:break-all;">Or open this link: <a href="{cta_url}" style="color:#6D5DFC;text-decoration:underline;">{cta_url}</a></p>
            </td>
          </tr>
          <tr>
            <td style="padding:18px 36px;background-color:#F9FAFB;border-top:1px solid #E5E7EB;border-radius:0 0 10px 10px;text-align:center;">
              <p style="margin:0;font-size:12px;line-height:1.6;color:#6B7280;">Sank · Workspace collaboration &amp; enterprise AI</p>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""


def send_workspace_invitation_email(to_email: str, workspace_name: str, inviter_name: str, url: str) -> None:
    subject = f"You have been invited to {workspace_name} on Sank"
    text = (
        f"Hey {inviter_name} invited you to join {workspace_name} on Sank.\n\n"
        f"Create your account securely here: {url}\n\nThis invitation expires in 7 days."
    )
    body_html = (
        f'<p style="margin:0 0 16px;font-size:15px;line-height:1.6;color:#374151;">'
        f"<strong>{inviter_name}</strong> invited you to join <strong>{workspace_name}</strong> on Sank.</p>"
        f'<p style="margin:0;font-size:14px;line-height:1.6;color:#6B7280;">This invitation expires in 7 days.</p>'
    )
    html = _render_branded_card_html(
        title=subject,
        preheader=f"{inviter_name} invited you to {workspace_name} on Sank.",
        heading=f"Join {workspace_name} on Sank",
        body_html=body_html,
        cta_label="Accept invitation",
        cta_url=url,
    )
    message = EmailService()._build_message(to_email=to_email, subject=subject, text=text, html=html)
    EmailService()._deliver(message, to_email, "Workspace invitation", f"workspace invitation for {to_email}: {url}")


def send_team_member_credentials_email(
    to_email: str,
    inviter_username: str,
    workspace_name: str,
    password: str,
    login_url: str,
) -> None:
    subject = f"{inviter_username} invited you to {workspace_name} on Sank"
    text = (
        f"Heyy, {inviter_username} has invited you in his workspace ({workspace_name}).\n\n"
        f"Here is your login link: {login_url}\n"
        f"Email: {to_email}\n"
        f"Password: {password}\n"
    )
    body_html = (
        f'<p style="margin:0 0 20px;font-size:15px;line-height:1.6;color:#374151;">'
        f"Heyy, <strong>{inviter_username}</strong> has invited you to their workspace "
        f"(<strong>{workspace_name}</strong>).</p>"
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
        f'style="background-color:#F9FAFB;border:1px solid #E5E7EB;border-radius:8px;margin:0 0 8px;">'
        f'<tr><td style="padding:16px 20px;font-size:14px;line-height:1.7;color:#111827;">'
        f'<div><span style="color:#6B7280;">Email:</span> <strong>{to_email}</strong></div>'
        f'<div><span style="color:#6B7280;">Password:</span> '
        f'<code style="background:#EEF2FF;color:#4338CA;padding:2px 8px;border-radius:4px;font-size:13px;">{password}</code></div>'
        f"</td></tr></table>"
    )
    html = _render_branded_card_html(
        title=subject,
        preheader=f"{inviter_username} invited you to {workspace_name} on Sank.",
        heading=f"You're invited to {workspace_name}",
        body_html=body_html,
        cta_label="Log in to Sank",
        cta_url=login_url,
    )
    message = EmailService()._build_message(to_email=to_email, subject=subject, text=text, html=html)
    EmailService()._deliver(
        message,
        to_email,
        "Team member invite",
        f"team member invite for {to_email}: {login_url}",
    )
