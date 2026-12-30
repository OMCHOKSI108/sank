"""Workspace invitation and team-member credential emails."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.services.email.email_service import EmailService


def render_branded_card_html(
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


def send_workspace_invitation(
    mailer: EmailService,
    to_email: str,
    workspace_name: str,
    inviter_name: str,
    url: str,
) -> None:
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
    html = render_branded_card_html(
        title=subject,
        preheader=f"{inviter_name} invited you to {workspace_name} on Sank.",
        heading=f"Join {workspace_name} on Sank",
        body_html=body_html,
        cta_label="Accept invitation",
        cta_url=url,
    )
    message = mailer._build_message(to_email=to_email, subject=subject, text=text, html=html)
    mailer._deliver(message, to_email, "Workspace invitation", f"workspace invitation for {to_email}: {url}")


def send_team_member_credentials(
    mailer: EmailService,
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
    html = render_branded_card_html(
        title=subject,
        preheader=f"{inviter_username} invited you to {workspace_name} on Sank.",
        heading=f"You're invited to {workspace_name}",
        body_html=body_html,
        cta_label="Log in to Sank",
        cta_url=login_url,
    )
    message = mailer._build_message(to_email=to_email, subject=subject, text=text, html=html)
    mailer._deliver(
        message,
        to_email,
        "Team member invite",
        f"team member invite for {to_email}: {login_url}",
    )


def send_discord_bot_install(
    mailer: EmailService,
    to_email: str,
    workspace_name: str,
    install_url: str,
    connected_provider_label: str,
) -> None:
    subject = f"Install the Sank Discord bot for {workspace_name}"
    text = (
        f"You connected {connected_provider_label} to {workspace_name} on Sank.\n\n"
        f"Next step: install the Sank Discord bot in your server so /sank can answer "
        f"questions from your connected tools and ingest allowed channels.\n\n"
        f"Install link: {install_url}\n"
        f"(Minimal permissions: View Channels, Send Messages, Read Message History.)\n"
    )
    body_html = (
        f'<p style="margin:0 0 14px;font-size:15px;line-height:1.6;color:#374151;">'
        f"You connected <strong>{connected_provider_label}</strong> to "
        f"<strong>{workspace_name}</strong> on Sank.</p>"
        f'<p style="margin:0 0 16px;font-size:15px;line-height:1.6;color:#374151;">'
        f"To use <code>/sank</code> inside Discord and sync allowed channels, install the "
        f"Sank Discord bot in your server:</p>"
        f'<p style="margin:0;font-size:13px;line-height:1.6;color:#6B7280;">'
        f"Minimal permissions requested: View Channels, Send Messages, Read Message History.</p>"
    )
    html = render_branded_card_html(
        title=subject,
        preheader=f"Finish setting up /sank in Discord for {workspace_name}.",
        heading="Install the Sank Discord bot",
        body_html=body_html,
        cta_label="Install Discord Bot",
        cta_url=install_url,
    )
    message = mailer._build_message(to_email=to_email, subject=subject, text=text, html=html)
    mailer._deliver(
        message,
        to_email,
        "Discord bot install reminder",
        f"discord bot install for {to_email}: {install_url}",
    )
