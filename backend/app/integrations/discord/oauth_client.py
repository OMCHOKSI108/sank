"""Discord OAuth2 HTTP client (identity link, refresh, revoke, and profile lookup)."""

from __future__ import annotations

from typing import Any

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from app.integrations.http_utils import request_with_retry
from service_constants import (
    DISCORD_HTTP_TIMEOUT_SECONDS,
    DISCORD_REVOKE_URL,
    DISCORD_TOKEN_URL,
    DISCORD_USER_URL,
)

_FORM_HEADERS = {"Content-Type": "application/x-www-form-urlencoded"}


def _require_discord_oauth_config() -> tuple[str, str]:
    client_id = settings.discord_client_id.strip()
    client_secret = settings.discord_client_secret.strip()
    if not client_id or not client_secret:
        raise AuthServiceError("Discord OAuth is not configured on this server.", 503)
    return client_id, client_secret


async def revoke_token(token: str) -> None:
    """Revoke a Discord access or refresh token upstream."""
    client_id, client_secret = _require_discord_oauth_config()
    response = await request_with_retry(
        "POST",
        DISCORD_REVOKE_URL,
        headers=_FORM_HEADERS,
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "token": token,
        },
        timeout=DISCORD_HTTP_TIMEOUT_SECONDS,
    )
    response.raise_for_status()


async def refresh_access_token(refresh_token: str) -> dict[str, Any]:
    """Refresh an expired Discord access token using a refresh token."""
    client_id, client_secret = _require_discord_oauth_config()
    response = await request_with_retry(
        "POST",
        DISCORD_TOKEN_URL,
        headers=_FORM_HEADERS,
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        },
        timeout=DISCORD_HTTP_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    return response.json()


async def get_current_user(access_token: str) -> dict[str, Any]:
    """Fetch the authenticated Discord user profile from /users/@me."""
    response = await request_with_retry(
        "GET",
        DISCORD_USER_URL,
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=DISCORD_HTTP_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    return response.json()
