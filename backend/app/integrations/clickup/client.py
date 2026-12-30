"""ClickUp OAuth2 and profile HTTP client."""

from __future__ import annotations

from typing import Any

from app.integrations.http_utils import request_with_retry
from service_constants import CLICKUP_HTTP_TIMEOUT_SECONDS, CLICKUP_TEAMS_URL, CLICKUP_USER_URL


async def get_current_user(access_token: str) -> dict[str, Any]:
    """Fetch the authenticated ClickUp user profile."""
    response = await request_with_retry(
        "GET",
        CLICKUP_USER_URL,
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=CLICKUP_HTTP_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    return response.json()


async def get_authorized_teams(access_token: str) -> list[dict[str, Any]]:
    """Fetch workspaces/teams authorized for the ClickUp access token."""
    response = await request_with_retry(
        "GET",
        CLICKUP_TEAMS_URL,
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=CLICKUP_HTTP_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    data = response.json()
    return list(data.get("teams") or [])
