"""Provider-specific profile and workspace metadata fetchers."""

from __future__ import annotations

from typing import Any

from app.core.exceptions import AuthServiceError
from app.integrations.clickup import client as clickup_client
from app.integrations.discord import oauth_client as discord_oauth_client
from app.integrations.http_utils import request_with_retry
from app.services.integrations.provider_registry import ProviderSpec
from service_constants import CLICKUP_PROVIDER, DISCORD_PROVIDER

ProfileTuple = tuple[str, str | None, str | None, str | None, dict[str, Any] | None]


async def fetch_profile(
    spec: ProviderSpec,
    access_token: str,
    token_data: dict[str, Any],
    *,
    guild_id: str | None = None,
) -> ProfileTuple:
    if spec.key == DISCORD_PROVIDER:
        profile = await discord_oauth_client.get_current_user(access_token)
        account_id = str(profile.get("id", "")).strip()
        if not account_id:
            raise AuthServiceError("Discord profile did not include a user ID.", 502)
        meta = {
            k: profile.get(k)
            for k in ("avatar", "global_name", "discriminator")
            if profile.get(k)
        }
        return account_id, profile.get("username"), guild_id, None, meta or None

    if spec.key == CLICKUP_PROVIDER:
        payload = await clickup_client.get_current_user(access_token)
        teams = await clickup_client.get_authorized_teams(access_token)
        user_data = payload.get("user", payload)
        account_id = str(user_data.get("id", "")).strip()
        if not account_id:
            raise AuthServiceError("ClickUp profile did not include a user ID.", 502)
        first = teams[0] if teams else None
        ws_id = str(first["id"]) if first and first.get("id") is not None else None
        ws_name = first.get("name") if first else None
        workspaces = [
            {"id": str(t["id"]), "name": t.get("name")}
            for t in teams
            if t.get("id") is not None
        ]
        meta = {"email": user_data.get("email"), "workspaces": workspaces}
        return account_id, user_data.get("username") or user_data.get("email"), ws_id, ws_name, meta

    headers = {"Authorization": f"Bearer {access_token}"}
    if spec.key == "notion":
        headers["Notion-Version"] = "2022-06-28"
    resp = await request_with_retry("GET", spec.userinfo_url, headers=headers)
    profile = resp.json() if resp.status_code < 400 and resp.content else {}

    if spec.key == "notion":
        owner = token_data.get("owner", {}).get("user", {})
        return (
            str(owner.get("id") or token_data.get("bot_id") or "notion-user"),
            owner.get("name"),
            token_data.get("workspace_id"),
            token_data.get("workspace_name"),
            None,
        )
    if spec.key == "slack":
        team = token_data.get("team") or {}
        if not profile.get("team_id") or (team.get("id") and team["id"] != profile["team_id"]):
            raise AuthServiceError("Slack workspace did not match the authorization.", 403)
        if not profile.get("ok") or not profile.get("user_id") or profile["user_id"] != token_data["authed_user"]["id"]:
            raise AuthServiceError("Could not verify Slack user.", 403)
        return (
            str(
                profile.get("user_id")
                or token_data.get("authed_user", {}).get("id")
                or "slack-user"
            ),
            profile.get("user"),
            team.get("id") or profile.get("team_id"),
            team.get("name") or profile.get("team"),
            None,
        )
    if spec.key.startswith("google_") and not profile.get("id"):
        raise AuthServiceError("Google did not verify the connected account.", 403)
    return (
        str(profile.get("id") or profile.get("mail") or profile.get("email") or spec.key),
        profile.get("email")
        or profile.get("mail")
        or profile.get("displayName")
        or profile.get("name"),
        None,
        None,
        None,
    )
