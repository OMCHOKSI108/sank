"""HTML and plain-text email template rendering."""

import html

from service_constants import (
    EMAIL_TEMPLATES_DIR,
    FORGOT_PASSWORD_HTML_TEMPLATE,
    FORGOT_PASSWORD_TEXT_TEMPLATE,
    VERIFICATION_HTML_TEMPLATE,
    VERIFICATION_TEXT_TEMPLATE,
    WELCOME_HTML_TEMPLATE,
    WELCOME_TEXT_TEMPLATE,
)


def _render(template_name: str, replacements: dict[str, str]) -> str:
    content = (EMAIL_TEMPLATES_DIR / template_name).read_text(encoding="utf-8")
    for key, value in replacements.items():
        content = content.replace("{{" + key + "}}", value)
    return content


def render_verification_text(code: str, url: str) -> str:
    """Render the plain-text alternative for verification emails."""
    return _render(VERIFICATION_TEXT_TEMPLATE, {"code": code, "url": url})


def render_verification_html(code: str, url: str) -> str:
    """Render the table-based HTML verification template."""
    return _render(
        VERIFICATION_HTML_TEMPLATE,
        {"code": html.escape(code), "url": html.escape(url, quote=True)},
    )


def render_welcome_text(username: str, url: str) -> str:
    """Render the plain-text alternative for welcome emails."""
    return _render(WELCOME_TEXT_TEMPLATE, {"username": username, "url": url})


def render_welcome_html(username: str, url: str) -> str:
    """Render the table-based HTML welcome template."""
    return _render(
        WELCOME_HTML_TEMPLATE,
        {"username": html.escape(username), "url": html.escape(url, quote=True)},
    )


def render_forgot_password_text(code: str, magic_url: str, expires_minutes: int) -> str:
    """Render the plain-text alternative for forgot password emails."""
    return _render(
        FORGOT_PASSWORD_TEXT_TEMPLATE,
        {
            "code": code,
            "magic_url": magic_url,
            "expires_minutes": str(expires_minutes),
        },
    )


def render_forgot_password_html(code: str, magic_url: str, expires_minutes: int) -> str:
    """Render the table-based HTML forgot password template."""
    return _render(
        FORGOT_PASSWORD_HTML_TEMPLATE,
        {
            "code": html.escape(code),
            "magic_url": html.escape(magic_url, quote=True),
            "expires_minutes": str(expires_minutes),
        },
    )
