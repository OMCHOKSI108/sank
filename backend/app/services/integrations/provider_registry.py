"""Unified OAuth provider specifications and credential lookup."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from service_constants import (
    CLICKUP_AUTHORIZE_URL,
    CLICKUP_PROVIDER,
    CLICKUP_TOKEN_URL,
    CLICKUP_USER_URL,
    DISCORD_AUTHORIZE_URL,
    DISCORD_DEFAULT_SCOPES,
    DISCORD_PROVIDER,
    DISCORD_REFRESH_BUFFER,
    DISCORD_REVOKE_URL,
    DISCORD_TOKEN_URL,
    DISCORD_USER_URL,
    OAUTH_REFRESH_BUFFER,
)


@dataclass(frozen=True)
class ProviderSpec:
    key: str
    label: str
    authorize_url: str
    token_url: str
    userinfo_url: str
    scopes: tuple[str, ...]
    use_pkce: bool = True
    basic_auth_token: bool = False
    json_token_request: bool = False
    revoke_url: str | None = None
    refresh_buffer: timedelta = OAUTH_REFRESH_BUFFER
    extra_authorize_params: tuple[tuple[str, str], ...] = ()


PROVIDER_SPECS: dict[str, ProviderSpec] = {
    "notion": ProviderSpec(
        key="notion",
        label="Notion",
        authorize_url="https://api.notion.com/v1/oauth/authorize",
        token_url="https://api.notion.com/v1/oauth/token",
        userinfo_url="https://api.notion.com/v1/users/me",
        scopes=(),
        use_pkce=False,
        basic_auth_token=True,
        extra_authorize_params=(("owner", "user"),),
    ),
    "slack": ProviderSpec(
        key="slack",
        label="Slack",
        authorize_url="https://slack.com/oauth/v2/authorize",
        token_url="https://slack.com/api/oauth.v2.access",
        userinfo_url="https://slack.com/api/auth.test",
        scopes=("channels:read", "users:read"),
        use_pkce=False,
    ),
    "google_chat": ProviderSpec(
        key="google_chat",
        label="Google Chat",
        authorize_url="https://accounts.google.com/o/oauth2/v2/auth",
        token_url="https://oauth2.googleapis.com/token",
        userinfo_url="https://www.googleapis.com/oauth2/v2/userinfo",
        scopes=("https://www.googleapis.com/auth/chat.spaces.readonly", "openid", "email"),
        extra_authorize_params=(("access_type", "offline"), ("prompt", "consent")),
    ),
    "google_workspace": ProviderSpec(
        key="google_workspace",
        label="Google Workspace",
        authorize_url="https://accounts.google.com/o/oauth2/v2/auth",
        token_url="https://oauth2.googleapis.com/token",
        userinfo_url="https://www.googleapis.com/oauth2/v2/userinfo",
        scopes=(
            "https://www.googleapis.com/auth/gmail.readonly",
            "https://www.googleapis.com/auth/drive.readonly",
            "openid",
            "email",
        ),
        extra_authorize_params=(("access_type", "offline"), ("prompt", "consent")),
    ),
    "outlook": ProviderSpec(
        key="outlook",
        label="Outlook",
        authorize_url="https://login.microsoftonline.com/common/oauth2/v2.0/authorize",
        token_url="https://login.microsoftonline.com/common/oauth2/v2.0/token",
        userinfo_url="https://graph.microsoft.com/v1.0/me",
        scopes=("offline_access", "User.Read", "Mail.Read"),
    ),
    DISCORD_PROVIDER: ProviderSpec(
        key=DISCORD_PROVIDER,
        label="Discord",
        authorize_url=DISCORD_AUTHORIZE_URL,
        token_url=DISCORD_TOKEN_URL,
        userinfo_url=DISCORD_USER_URL,
        scopes=DISCORD_DEFAULT_SCOPES,
        use_pkce=True,
        revoke_url=DISCORD_REVOKE_URL,
        refresh_buffer=DISCORD_REFRESH_BUFFER,
    ),
    CLICKUP_PROVIDER: ProviderSpec(
        key=CLICKUP_PROVIDER,
        label="ClickUp",
        authorize_url=CLICKUP_AUTHORIZE_URL,
        token_url=CLICKUP_TOKEN_URL,
        userinfo_url=CLICKUP_USER_URL,
        scopes=(),
        use_pkce=False,
        json_token_request=True,
    ),
}


def is_supported_provider(provider: str) -> bool:
    return provider in PROVIDER_SPECS


def get_credentials(provider: str) -> tuple[str, str, str]:
    spec = PROVIDER_SPECS.get(provider)
    if spec is None:
        raise AuthServiceError(f"Unsupported integration provider: {provider}.", 404)
    mapping: dict[str, tuple[str, str, str]] = {
        "notion": (settings.notion_client_id, settings.notion_client_secret, settings.notion_redirect_uri),
        "slack": (settings.slack_client_id, settings.slack_client_secret, settings.slack_redirect_uri),
        "google_chat": (
            settings.google_client_id,
            settings.google_client_secret,
            settings.google_chat_redirect_uri,
        ),
        "google_workspace": (
            settings.google_client_id,
            settings.google_client_secret,
            settings.google_workspace_redirect_uri,
        ),
        "outlook": (settings.microsoft_client_id, settings.microsoft_client_secret, settings.outlook_redirect_uri),
        DISCORD_PROVIDER: (
            settings.discord_client_id.strip(),
            settings.discord_client_secret.strip(),
            settings.discord_redirect_uri.strip(),
        ),
        CLICKUP_PROVIDER: (
            settings.clickup_client_id.strip(),
            settings.clickup_client_secret.strip(),
            settings.clickup_redirect_uri.strip(),
        ),
    }
    client_id, client_secret, redirect_uri = mapping[provider]
    if not client_id or not client_secret:
        raise AuthServiceError(f"{spec.label} OAuth is not configured on this server.", 503)
    resolved_redirect = (
        redirect_uri or f"{settings.backend_url.rstrip('/')}/api/v1/integrations/{provider}/callback"
    )
    return client_id, client_secret, resolved_redirect
