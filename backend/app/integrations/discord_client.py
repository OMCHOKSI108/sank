from typing import Any
from urllib.parse import urlencode

import httpx

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from service_constants import (
    DISCORD_API_BASE,
    DISCORD_AUTHORIZE_URL,
    DISCORD_HTTP_TIMEOUT_SECONDS,
)

_FORM_HEADERS = {"Content-Type": "application/x-www-form-urlencoded"}


def _require_discord_config() -> tuple[str, str, str]:
    client_id = settings.discord_client_id.strip()
    client_secret = settings.discord_client_secret.strip()
    redirect_uri = settings.discord_redirect_uri.strip()
    if not client_id or not client_secret or not redirect_uri:
        raise AuthServiceError("Discord OAuth is not configured.", 503)
    return client_id, client_secret, redirect_uri


def build_authorize_url(state: str, scopes: list[str] | tuple[str, ...]) -> str:
    """Build the Discord OAuth2 authorization URL with signed CSRF state."""
    client_id, _, redirect_uri = _require_discord_config()
    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": " ".join(scopes),
        "state": state,
    }
    return f"{DISCORD_AUTHORIZE_URL}?{urlencode(params)}"


async def _post_form(url: str, data: dict[str, str]) -> httpx.Response:
    async with httpx.AsyncClient(timeout=DISCORD_HTTP_TIMEOUT_SECONDS) as client:
        response = await client.post(url, data=data, headers=_FORM_HEADERS)
    response.raise_for_status()
    return response


async def exchange_code(code: str) -> dict[str, Any]:
    """Exchange an authorization code for Discord access and refresh tokens."""
    client_id, client_secret, redirect_uri = _require_discord_config()
    response = await _post_form(
        f"{DISCORD_API_BASE}/oauth2/token",
        {
            "client_id": client_id,
            "client_secret": client_secret,
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": redirect_uri,
        },
    )
    return response.json()


async def refresh_access_token(refresh_token: str) -> dict[str, Any]:
    """Refresh an expired Discord access token using a refresh token."""
    client_id, client_secret, _ = _require_discord_config()
    response = await _post_form(
        f"{DISCORD_API_BASE}/oauth2/token",
        {
            "client_id": client_id,
            "client_secret": client_secret,
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        },
    )
    return response.json()


async def revoke_token(token: str) -> None:
    """Revoke a Discord access or refresh token."""
    client_id, client_secret, _ = _require_discord_config()
    await _post_form(
        f"{DISCORD_API_BASE}/oauth2/token/revoke",
        {
            "client_id": client_id,
            "client_secret": client_secret,
            "token": token,
        },
    )


async def get_current_user(access_token: str) -> dict[str, Any]:
    """Fetch the authenticated Discord user profile from /users/@me."""
    async with httpx.AsyncClient(timeout=DISCORD_HTTP_TIMEOUT_SECONDS) as client:
        response = await client.get(
            f"{DISCORD_API_BASE}/users/@me",
            headers={"Authorization": f"Bearer {access_token}"},
        )
    response.raise_for_status()
    return response.json()
