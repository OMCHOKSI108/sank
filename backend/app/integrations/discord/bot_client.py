"""Stateless async Discord REST v10 bot client and bot install URL helper."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlencode

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from app.integrations.http_utils import request_with_retry
from service_constants import (
    DISCORD_API_BASE,
    DISCORD_AUTHORIZE_URL,
    DISCORD_BOT_MINIMAL_PERMISSIONS,
    DISCORD_BOT_SCOPES,
    DISCORD_HTTP_TIMEOUT_SECONDS,
    DISCORD_REPLY_MAX_CHARS,
)


def build_bot_install_url(
    *,
    guild_id: str | None = None,
    state: str | None = None,
    permissions: int = DISCORD_BOT_MINIMAL_PERMISSIONS,
) -> str:
    """Build the Discord bot installation URL (separate from user OAuth identity link)."""
    app_id = settings.discord_app_id.strip()
    if not app_id:
        raise AuthServiceError("DISCORD_APP_ID is not configured.", 503)
    params: dict[str, str] = {
        "client_id": app_id,
        "scope": " ".join(DISCORD_BOT_SCOPES),
        "permissions": str(permissions),
    }
    if guild_id:
        params["guild_id"] = guild_id
        params["disable_guild_select"] = "true"
    if state:
        params["state"] = state
    return f"{DISCORD_AUTHORIZE_URL}?{urlencode(params)}"


class DiscordBotClient:
    """Stateless Discord REST v10 bot client backed by `settings.discord_bot_token`."""

    def __init__(self, token: str | None = None, base_url: str = DISCORD_API_BASE) -> None:
        self._token = (token if token is not None else settings.discord_bot_token).strip()
        self._base_url = base_url.rstrip("/")

    def _headers(self) -> dict[str, str]:
        if not self._token:
            raise AuthServiceError("Discord bot token is not configured.", 503)
        return {"Authorization": f"Bot {self._token}"}

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | list[dict[str, Any]] | None = None,
    ) -> Any:
        response = await request_with_retry(
            method,
            f"{self._base_url}{path}",
            headers=self._headers(),
            params=params,
            json_body=json_body,
            timeout=DISCORD_HTTP_TIMEOUT_SECONDS,
        )
        if response.status_code >= 400:
            raise AuthServiceError(f"Discord API error ({response.status_code}).", 502)
        return response.json() if response.content else None

    async def list_channels(self, guild_id: str) -> list[dict[str, Any]]:
        return await self._request("GET", f"/guilds/{guild_id}/channels")

    async def read_messages(self, channel_id: str, limit: int = 25) -> list[dict[str, Any]]:
        clamped = max(1, min(limit, 100))
        return await self._request(
            "GET",
            f"/channels/{channel_id}/messages",
            params={"limit": clamped},
        )

    async def send_message(self, channel_id: str, content: str) -> dict[str, Any]:
        text = content.strip()
        if not text:
            raise AuthServiceError("Message content cannot be empty.", 422)
        return await self._request(
            "POST",
            f"/channels/{channel_id}/messages",
            json_body={"content": text},
        )

    async def register_commands(
        self,
        application_id: str,
        commands: list[dict[str, Any]],
        guild_id: str | None = None,
    ) -> list[dict[str, Any]]:
        path = (
            f"/applications/{application_id}/guilds/{guild_id}/commands"
            if guild_id
            else f"/applications/{application_id}/commands"
        )
        return await self._request("PUT", path, json_body=commands)

    async def edit_interaction_followup(
        self,
        application_id: str,
        interaction_token: str,
        content: str,
    ) -> dict[str, Any]:
        text = content.strip()[:DISCORD_REPLY_MAX_CHARS] or "No response generated."
        return await self._request(
            "PATCH",
            f"/webhooks/{application_id}/{interaction_token}/messages/@original",
            json_body={"content": text},
        )
