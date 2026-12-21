"""Table-based HTML and plain-text templates for verification emails."""

import html

PREHEADER_TEXT = "Your Sank Cortex verification code expires in 10 minutes."
FONT_STACK = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
MONO_STACK = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Courier New', monospace"


def render_verification_text(code: str, url: str) -> str:
    """Build the plain-text alternative for verification emails."""
    return (
        "Verify your email address\n\n"
        "Enter the code below to activate your Sank Cortex account.\n"
        f"Verification code: {code}\n\n"
        f"Or open this link: {url}\n\n"
        "The code and link expire in 10 minutes.\n"
        "Didn't request this? You can safely ignore this email.\n"
    )


def render_verification_html(code: str, url: str) -> str:
    """Build the email-client-safe, table-based HTML verification template."""
    safe_code = html.escape(code)
    safe_url = html.escape(url, quote=True)
    preheader = html.escape(PREHEADER_TEXT)
    return f"""<!doctype html>
<html lang="en" xmlns="http://www.w3.org/1999/xhtml">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="x-apple-disable-message-reformatting">
  <title>Verify your Sank Cortex account</title>
  <style>
    @media only screen and (max-width: 620px) {{
      .email-container {{ width: 100% !important; }}
      .email-padding {{ padding: 24px !important; }}
      .code-text {{ font-size: 28px !important; letter-spacing: 6px !important; }}
    }}
  </style>
</head>
<body style="margin:0;padding:0;background-color:#F9FAFB;color:#111827;font-family:{FONT_STACK};-webkit-text-size-adjust:100%;">
  <span style="display:none!important;visibility:hidden;mso-hide:all;font-size:1px;line-height:1px;max-height:0;max-width:0;opacity:0;overflow:hidden;">{preheader}</span>
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:#F9FAFB;padding:40px 0;">
    <tr>
      <td align="center" style="padding:0 12px;">
        <!--[if mso]>
        <table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" align="center"><tr><td>
        <![endif]-->
        <table role="presentation" class="email-container" width="600" cellpadding="0" cellspacing="0" border="0" style="width:600px;max-width:600px;background-color:#FFFFFF;border:1px solid #E5E7EB;border-radius:8px;box-shadow:0 1px 3px rgba(0,0,0,0.06);border-collapse:separate;">
          <tr>
            <td style="padding:28px 40px;border-bottom:1px solid #E5E7EB;text-align:center;">
              <img src="cid:sank-logo" alt="Sank Cortex" width="40" height="40" style="display:inline-block;vertical-align:middle;border:0;outline:none;text-decoration:none;">
              <span style="display:inline-block;vertical-align:middle;margin-left:10px;font-size:18px;font-weight:700;color:#111827;">Sank Cortex</span>
            </td>
          </tr>
          <tr>
            <td class="email-padding" style="padding:40px;">
              <h1 style="margin:0 0 16px;font-size:24px;line-height:1.3;font-weight:700;color:#111827;">Verify your email address</h1>
              <p style="margin:0 0 24px;font-size:16px;line-height:1.6;color:#111827;">Enter the code below to activate your Sank Cortex account. The code expires in 10 minutes.</p>
              <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 16px;">
                <tr>
                  <td align="center" style="background-color:#F9FAFB;border:1px solid #E5E7EB;border-radius:6px;padding:20px;">
                    <p style="margin:0 0 8px;font-size:12px;line-height:1.4;color:#6B7280;text-transform:uppercase;letter-spacing:1px;">Verification code</p>
                    <p class="code-text" style="margin:0;font-family:{MONO_STACK};font-size:32px;line-height:1.3;font-weight:700;letter-spacing:8px;color:#111827;">{safe_code}</p>
                  </td>
                </tr>
              </table>
              <p style="margin:0 0 24px;font-size:13px;line-height:1.5;color:#6B7280;">This code expires in 10 minutes.</p>
              <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 24px;">
                <tr>
                  <td align="center" bgcolor="#2563EB" style="border-radius:6px;">
                    <a href="{safe_url}" style="display:inline-block;padding:12px 32px;font-size:15px;line-height:1.4;font-weight:600;color:#FFFFFF;text-decoration:none;border-radius:6px;">Verify email address</a>
                  </td>
                </tr>
              </table>
              <p style="margin:0;font-size:13px;line-height:1.6;color:#6B7280;word-break:break-all;">Or paste this link: <a href="{safe_url}" style="color:#2563EB;text-decoration:underline;">{safe_url}</a></p>
            </td>
          </tr>
          <tr>
            <td style="padding:20px 40px;border-top:1px solid #E5E7EB;text-align:center;">
              <p style="margin:0;font-size:12px;line-height:1.6;color:#6B7280;">Didn't request this? You can safely ignore this email.</p>
            </td>
          </tr>
          <tr>
            <td style="padding:20px 40px;background-color:#F9FAFB;border-top:1px solid #E5E7EB;border-radius:0 0 8px 8px;text-align:center;">
              <p style="margin:0 0 8px;font-size:12px;line-height:1.6;color:#6B7280;">Sank Cortex · Agentic knowledge fabric for enterprise.</p>
              <p style="margin:0;font-size:12px;line-height:1.6;color:#6B7280;">Don't want these emails? <a href="mailto:unsubscribe@sankcortex.com?subject=Unsubscribe" style="color:#2563EB;text-decoration:underline;">Unsubscribe</a></p>
            </td>
          </tr>
        </table>
        <!--[if mso]>
        </td></tr></table>
        <![endif]-->
      </td>
    </tr>
  </table>
</body>
</html>"""
