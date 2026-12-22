from typing import Any
from urllib.parse import urlencode

import httpx

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from service_constants import (
    CLICKUP_AUTHORIZE_URL,
    CLICKUP_HTTP_TIMEOUT_SECONDS,
    CLICKUP_TEAMS_URL,
    CLICKUP_TOKEN_URL,
    CLICKUP_USER_URL,
)


def _require_clickup_config() -> tuple[str, str, str]:
    client_id = settings.clickup_client_id.strip()
    client_secret = settings.clickup_client_secret.strip()
    redirect_uri = settings.clickup_redirect_uri.strip()
    if not client_id or not client_secret or not redirect_uri:
        raise AuthServiceError("ClickUp OAuth is not configured.", 503)
    return client_id, client_secret, redirect_uri


def build_authorize_url(state: str) -> str:
    """Build the ClickUp OAuth2 authorization URL with signed CSRF state."""
    client_id, _, redirect_uri = _require_clickup_config()
    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "state": state,
    }
    return f"{CLICKUP_AUTHORIZE_URL}?{urlencode(params)}"


async def exchange_code(code: str) -> dict[str, Any]:
    """Exchange a ClickUp authorization code for an access token."""
    client_id, client_secret, _ = _require_clickup_config()
    async with httpx.AsyncClient(timeout=CLICKUP_HTTP_TIMEOUT_SECONDS) as client:
        response = await client.post(
            CLICKUP_TOKEN_URL,
            json={
                "client_id": client_id,
                "client_secret": client_secret,
                "code": code,
            },
        )
    response.raise_for_status()
    return response.json()


async def get_current_user(access_token: str) -> dict[str, Any]:
    """Fetch the authenticated ClickUp user profile."""
    async with httpx.AsyncClient(timeout=CLICKUP_HTTP_TIMEOUT_SECONDS) as client:
        response = await client.get(
            CLICKUP_USER_URL,
            headers={"Authorization": f"Bearer {access_token}"},
        )
    response.raise_for_status()
    return response.json()


async def get_authorized_teams(access_token: str) -> list[dict[str, Any]]:
    """Fetch workspaces/teams authorized for the ClickUp access token."""
    async with httpx.AsyncClient(timeout=CLICKUP_HTTP_TIMEOUT_SECONDS) as client:
        response = await client.get(
            CLICKUP_TEAMS_URL,
            headers={"Authorization": f"Bearer {access_token}"},
        )
    response.raise_for_status()
    data = response.json()
    return list(data.get("teams") or [])
