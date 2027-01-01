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
VERIFICATION_EMAIL_SUBJECT = "Verify your Sank account"
WELCOME_EMAIL_SUBJECT = "Welcome to Sank"

MAX_ATTEMPTS = 3
SMTP_TIMEOUT_SECONDS = 15

JWT_PURPOSE_ACCESS = "access"
JWT_PURPOSE_REFRESH = "refresh"
JWT_PURPOSE_EMAIL_VERIFICATION = "email_verification"
JWT_PURPOSE_PASSWORD_RESET = "password_reset"
JWT_PURPOSE_MAGIC_LOGIN = "magic_login"
JWT_PURPOSE_OAUTH_STATE = "oauth_state"

OAUTH_STATE_WINDOW = timedelta(minutes=10)
OAUTH_REFRESH_BUFFER = timedelta(minutes=5)
HTTP_DEFAULT_TIMEOUT_SECONDS = 15.0
HTTP_RATE_LIMIT_MAX_RETRIES = 2
HTTP_RATE_LIMIT_MAX_SLEEP_SECONDS = 5.0

SUPPORTED_PROVIDERS: tuple[str, ...] = (
    "notion",
    "slack",
    "google_chat",
    "google_workspace",
    "discord",
    "clickup",
)
INTEGRATION_STATUSES: tuple[str, ...] = (
    "connected",
    "expired",
    "revoked",
    "error",
    "disconnected",
)
WORKSPACE_ROLES: tuple[str, ...] = ("admin", "team_member")

DISCORD_PROVIDER = "discord"
DISCORD_DEFAULT_SCOPES: tuple[str, ...] = ("identify", "guilds")
DISCORD_BOT_SCOPES: tuple[str, ...] = ("bot", "applications.commands")
# Minimal bot permissions: View Channels (1024) | Send Messages (2048) | Read Message History (65536)
DISCORD_BOT_MINIMAL_PERMISSIONS = 68608
DISCORD_AUTHORIZE_URL = "https://discord.com/oauth2/authorize"
DISCORD_API_BASE = "https://discord.com/api/v10"
DISCORD_TOKEN_URL = f"{DISCORD_API_BASE}/oauth2/token"
DISCORD_REVOKE_URL = f"{DISCORD_API_BASE}/oauth2/token/revoke"
DISCORD_USER_URL = f"{DISCORD_API_BASE}/users/@me"
DISCORD_REFRESH_BUFFER = timedelta(seconds=60)
DISCORD_HTTP_TIMEOUT_SECONDS = 15.0
DISCORD_INTERACTION_PING = 1
DISCORD_INTERACTION_COMMAND = 2
DISCORD_RESPONSE_PONG = 1
DISCORD_RESPONSE_CHANNEL_MESSAGE = 4
DISCORD_RESPONSE_DEFERRED_CHANNEL_MESSAGE = 5
DISCORD_EPHEMERAL_FLAG = 64
DISCORD_REPLY_MAX_CHARS = 1900

MEMORY_CHUNK_MAX_CHARS = 1200
MEMORY_CHUNK_OVERLAP = 150
MEMORY_DEFAULT_TOP_K = 6
DEFAULT_EMBEDDING_DIMENSION = 768
DEFAULT_EMBEDDING_BATCH_SIZE = 32
DEFAULT_LLM_TIMEOUT_SECONDS = 30.0
DEFAULT_LLM_MAX_RETRIES = 2
OPENROUTER_DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"
OPENROUTER_APP_TITLE = "Sank"
DISCORD_MAX_SHARE_EPHEMERAL_DEFAULT = True

CLICKUP_PROVIDER = "clickup"
CLICKUP_AUTHORIZE_URL = "https://app.clickup.com/api"
CLICKUP_TOKEN_URL = "https://api.clickup.com/api/v2/oauth/token"
CLICKUP_USER_URL = "https://api.clickup.com/api/v2/user"
CLICKUP_TEAMS_URL = "https://api.clickup.com/api/v2/team"
CLICKUP_HTTP_TIMEOUT_SECONDS = 15.0

NOTION_PROVIDER = "notion"
NOTION_API_BASE = "https://api.notion.com/v1"
NOTION_API_VERSION = "2022-06-28"
NOTION_AUTHORIZE_URL = f"{NOTION_API_BASE}/oauth/authorize"
NOTION_TOKEN_URL = f"{NOTION_API_BASE}/oauth/token"
NOTION_USER_URL = f"{NOTION_API_BASE}/users/me"
NOTION_SEARCH_URL = f"{NOTION_API_BASE}/search"
NOTION_HTTP_TIMEOUT_SECONDS = 15.0

SUPERADMIN_ROLE_NAMES = frozenset({"super admin", "superadmin", "super-admin"})
SUPERADMIN_ROLE_SLUGS = frozenset({"super-admin", "superadmin"})

FORGOT_PASSWORD_HTML_TEMPLATE = "forgot_password.html"
FORGOT_PASSWORD_TEXT_TEMPLATE = "forgot_password.txt"
FORGOT_PASSWORD_EMAIL_SUBJECT = "Reset your Sank password"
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
