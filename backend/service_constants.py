"""Centralized constants shared by backend services."""

import smtplib
from datetime import timedelta
from pathlib import Path

OTP_LENGTH = 6
FIRST_RESEND_DELAY = timedelta(seconds=20)
SECOND_RESEND_DELAY = timedelta(seconds=90)
COOLDOWN_WINDOW = timedelta(minutes=15)
MAX_OTP_REQUESTS = 3
OTP_WINDOW = timedelta(minutes=10)
PASSWORD_RESET_TOKEN_WINDOW = timedelta(minutes=15)

MAX_USERNAME_LENGTH = 100
MAX_BASE_LENGTH = 90

DEFAULT_ROLES: tuple[tuple[str, str, str], ...] = (
    (
        "Super Admin",
        "super-admin",
        "Full access to workspace settings, users, roles, and billing.",
    ),
    (
        "Developer",
        "developer",
        "Builds and integrates applications with Sank Cortex APIs and workspace features.",
    ),
    (
        "USER",
        "user",
        "Standard workspace member with access to core features.",
    ),
)
DEFAULT_ROLE_NAME = DEFAULT_ROLES[0][0]
DEFAULT_SIGNUP_ROLE_NAME = "USER"
OTP_PURPOSE_SIGNUP = "signup"
OTP_PURPOSE_PASSWORD_RESET = "password_reset"
OTP_MAX_ATTEMPTS = 5

BACKEND_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BACKEND_DIR / "app" / "templates"
EMAIL_TEMPLATES_DIR = TEMPLATES_DIR / "email"
LOGO_PATH = TEMPLATES_DIR / "assets" / "logo.png"

VERIFICATION_HTML_TEMPLATE = "verification.html"
VERIFICATION_TEXT_TEMPLATE = "verification.txt"
WELCOME_HTML_TEMPLATE = "welcome.html"
WELCOME_TEXT_TEMPLATE = "welcome.txt"
VERIFICATION_EMAIL_SUBJECT = "Verify your Sank Cortex account"
WELCOME_EMAIL_SUBJECT = "Welcome to Sank Cortex"

MAX_ATTEMPTS = 3
SMTP_TIMEOUT_SECONDS = 15

JWT_PURPOSE_ACCESS = "access"
JWT_PURPOSE_REFRESH = "refresh"
JWT_PURPOSE_EMAIL_VERIFICATION = "email_verification"
JWT_PURPOSE_PASSWORD_RESET = "password_reset"
JWT_PURPOSE_MAGIC_LOGIN = "magic_login"
JWT_PURPOSE_OAUTH_STATE = "oauth_state"

OAUTH_STATE_WINDOW = timedelta(minutes=10)
DISCORD_PROVIDER = "discord"
DISCORD_DEFAULT_SCOPES: tuple[str, ...] = ("identify", "guilds")
DISCORD_AUTHORIZE_URL = "https://discord.com/oauth2/authorize"
DISCORD_API_BASE = "https://discord.com/api/v10"
DISCORD_REFRESH_BUFFER = timedelta(seconds=60)
DISCORD_HTTP_TIMEOUT_SECONDS = 15.0

CLICKUP_PROVIDER = "clickup"
CLICKUP_AUTHORIZE_URL = "https://app.clickup.com/api"
CLICKUP_TOKEN_URL = "https://api.clickup.com/api/v2/oauth/token"
CLICKUP_USER_URL = "https://api.clickup.com/api/v2/user"
CLICKUP_TEAMS_URL = "https://api.clickup.com/api/v2/team"
CLICKUP_HTTP_TIMEOUT_SECONDS = 15.0

SUPERADMIN_ROLE_NAMES = frozenset({"super admin", "superadmin", "super-admin"})
SUPERADMIN_ROLE_SLUGS = frozenset({"super-admin", "superadmin"})

FORGOT_PASSWORD_HTML_TEMPLATE = "forgot_password.html"
FORGOT_PASSWORD_TEXT_TEMPLATE = "forgot_password.txt"
FORGOT_PASSWORD_EMAIL_SUBJECT = "Reset your Sank Cortex password"
FORGOT_PASSWORD_GENERIC_MESSAGE = "If an account exists, we've sent an email."
RESEND_VERIFICATION_GENERIC_MESSAGE = (
    "If an account exists, we've sent a verification email."
)
RATE_LIMIT_MESSAGE = "Too many requests. Please try again later."
RATE_LIMIT_WINDOW_SECONDS = 60
RATE_LIMIT_LOGIN_PER_ACCOUNT = 5
RATE_LIMIT_LOGIN_PER_IP = 20
RATE_LIMIT_SIGNUP_PER_ACCOUNT = 5
RATE_LIMIT_SIGNUP_PER_IP = 5
RATE_LIMIT_VERIFY_OTP_PER_ACCOUNT = 10
RATE_LIMIT_VERIFY_OTP_PER_IP = 20
RATE_LIMIT_FORGOT_PER_ACCOUNT = 3
RATE_LIMIT_FORGOT_PER_IP = 10
RATE_LIMIT_RESEND_PER_ACCOUNT = 3
RATE_LIMIT_RESEND_PER_IP = 10
FRONTEND_MAGIC_LOGIN_PATH = "/magic-login"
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
