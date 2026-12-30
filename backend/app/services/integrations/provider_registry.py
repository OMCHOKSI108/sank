"""OAuth provider specifications, PKCE, and state token helpers."""

from __future__ import annotations

import base64
from dataclasses import dataclass
from datetime import datetime
import hashlib
import secrets
from uuid import UUID, uuid4

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from app.db.models.user import User
from app.services.auth.token_utils import decode, encode, now
from service_constants import JWT_PURPOSE_OAUTH_STATE, OAUTH_STATE_WINDOW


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
        use_pkce=True,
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
        use_pkce=True,
        extra_authorize_params=(("access_type", "offline"), ("prompt", "consent")),
    ),
    "outlook": ProviderSpec(
        key="outlook",
        label="Outlook",
        authorize_url="https://login.microsoftonline.com/common/oauth2/v2.0/authorize",
        token_url="https://login.microsoftonline.com/common/oauth2/v2.0/token",
        userinfo_url="https://graph.microsoft.com/v1.0/me",
        scopes=("offline_access", "User.Read", "Mail.Read"),
        use_pkce=True,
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
        "google_chat": (settings.google_client_id, settings.google_client_secret, settings.google_chat_redirect_uri),
        "google_workspace": (settings.google_client_id, settings.google_client_secret, settings.google_workspace_redirect_uri),
        "outlook": (settings.microsoft_client_id, settings.microsoft_client_secret, settings.outlook_redirect_uri),
    }
    client_id, client_secret, redirect_uri = mapping[provider]
    if not client_id or not client_secret:
        raise AuthServiceError(f"{spec.label} OAuth is not configured on this server.", 503)
    resolved_redirect = redirect_uri or f"{settings.backend_url.rstrip('/')}/api/v1/integrations/{provider}/callback"
    return client_id, client_secret, resolved_redirect


def pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(48)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


def create_state_token(
    *,
    user: User,
    provider: str,
    code_verifier: str | None = None,
    issued_at: datetime | None = None,
) -> str:
    issued = issued_at or now()
    payload: dict[str, object] = {
        "sub": str(user.id),
        "workspace_id": str(user.workspace_id) if user.workspace_id else None,
        "purpose": JWT_PURPOSE_OAUTH_STATE,
        "provider": provider,
        "jti": str(uuid4()),
        "iat": issued,
        "exp": issued + OAUTH_STATE_WINDOW,
    }
    if code_verifier:
        payload["cv"] = code_verifier
    return encode(payload)


def decode_state_token(state: str, expected_provider: str) -> tuple[UUID, UUID | None, str | None]:
    payload = decode(
        state,
        JWT_PURPOSE_OAUTH_STATE,
        status_code=400,
        message="Invalid or expired OAuth state.",
    )
    if payload.get("provider") != expected_provider:
        raise AuthServiceError("Invalid or expired OAuth state.", 400)
    try:
        user_id = UUID(str(payload["sub"]))
        ws_raw = payload.get("workspace_id")
        workspace_id = UUID(str(ws_raw)) if ws_raw else None
    except ValueError as exc:
        raise AuthServiceError("Invalid or expired OAuth state.", 400) from exc
    cv = payload.get("cv")
    return user_id, workspace_id, str(cv) if isinstance(cv, str) else None
