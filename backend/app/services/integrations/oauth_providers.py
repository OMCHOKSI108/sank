"""Unified OAuth 2.0 + PKCE integration orchestration service."""

from __future__ import annotations

import base64
from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from app.core.logger import get_logger
from app.core.security import encrypt_secret
from app.db.models.user import User
from app.db.models.user_integration import UserIntegration
from app.integrations.discord.bot_client import build_bot_install_url
from app.integrations.http_utils import request_with_retry
from app.repositories import discord_guild_repository, integration_repository
from app.services.email.email_service import send_discord_bot_install_email
from app.services.integrations.oauth_state import (
    consume_state_jti,
    create_state_token,
    decode_state_token,
    pkce_pair,
)
from app.services.integrations.oauth_tokens import (
    disconnect_provider,
    fetch_profile,
    get_valid_access_token,
    verify_connection,
)
from app.services.integrations.provider_registry import PROVIDER_SPECS, get_credentials
from app.services.integrations.workspace_oauth import google_scopes, reset_changed_grant, user_grant
from service_constants import NOTION_API_VERSION, NOTION_PROVIDER

logger = get_logger(__name__)

__all__ = [
    "disconnect_provider",
    "get_connect_url",
    "get_valid_access_token",
    "handle_callback",
    "list_user_integrations",
    "verify_connection",
]


def list_user_integrations(db: Session, user: User) -> list[UserIntegration]:
    return integration_repository.list_by_user(db, user.id)


def get_connect_url(user: User, provider: str, *, apps: str | None = None) -> str:
    if user.workspace_id is None:
        raise AuthServiceError("Complete workspace setup before connecting integrations.", 409)
    spec = PROVIDER_SPECS[provider]
    client_id, _, redirect_uri = get_credentials(provider)
    verifier: str | None = None
    challenge: str | None = None
    if spec.use_pkce:
        verifier, challenge = pkce_pair()
    scopes = google_scopes(apps) if provider == "google_workspace" and apps is not None else spec.scopes
    grants = scopes if provider.startswith("google_") else ()
    state = create_state_token(user=user, provider=provider, code_verifier=verifier, scopes=grants)
    params: dict[str, str] = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "state": state,
    }
    if provider == "slack":
        params["scope"] = "chat:write"
        params["user_scope"] = ",".join(scopes)
    elif scopes:
        params["scope"] = " ".join(scopes)
    if challenge:
        params["code_challenge"] = challenge
        params["code_challenge_method"] = "S256"
    for key, val in spec.extra_authorize_params:
        params[key] = val
    return f"{spec.authorize_url}?{urlencode(params)}"


async def handle_callback(
    db: Session,
    *,
    provider: str,
    code: str,
    state: str,
    guild_id: str | None = None,
) -> UserIntegration:
    spec = PROVIDER_SPECS[provider]
    requested: list[str] = []
    user_id, workspace_id, code_verifier, jti, exp = decode_state_token(state, provider, requested)
    user = db.get(User, user_id)
    if user is None or user.workspace_id is None or user.workspace_id != workspace_id:
        raise AuthServiceError("Unauthorized workspace integration callback.", 403)
    consume_state_jti(jti, exp)

    client_id, client_secret, redirect_uri = get_credentials(provider)
    current_time = datetime.now(UTC)
    try:
        headers: dict[str, str] = {"Accept": "application/json"}
        body: dict[str, str] = {"code": code}
        if spec.json_token_request and not spec.basic_auth_token:
            body.update({"client_id": client_id, "client_secret": client_secret})
        else:
            body.update({"grant_type": "authorization_code", "redirect_uri": redirect_uri})
            if spec.basic_auth_token:
                raw = f"{client_id}:{client_secret}".encode()
                headers["Authorization"] = f"Basic {base64.b64encode(raw).decode('ascii')}"
            else:
                body.update({"client_id": client_id, "client_secret": client_secret})
            if code_verifier:
                body["code_verifier"] = code_verifier
        if provider == NOTION_PROVIDER:
            headers["Notion-Version"] = NOTION_API_VERSION
        req_kw = {"json_body": body} if spec.json_token_request else {"data": body}
        token_resp = await request_with_retry("POST", spec.token_url, headers=headers, **req_kw)
        if token_resp.status_code >= 400:
            raise AuthServiceError(f"{spec.label} authorization exchange failed.", 502)
        exchange = token_resp.json()
        token_data = user_grant(provider, exchange, requested or spec.scopes)
        access_token = token_data.get("access_token") or (token_data.get("authed_user") or {}).get("access_token")
        if not isinstance(access_token, str) or not access_token:
            raise AuthServiceError(f"{spec.label} did not return an access token.", 502)
        account_id, username, ext_ws_id, ext_ws_name, metadata = await fetch_profile(
            spec, access_token, token_data, guild_id=guild_id
        )
        if (provider == "slack" and "chat:write" in (exchange.get("scope") or "").split(",")
                and exchange.get("token_type") == "bot" and exchange.get("access_token")):
            metadata = {"bot_encrypted": encrypt_secret(exchange["access_token"])}
            token_data["scope"] = (token_data.get("scope") or "") + " chat:write"
    except httpx.HTTPError as exc:
        raise AuthServiceError(f"Failed to complete {spec.label} authorization.", 502) from exc

    refresh_token = token_data.get("refresh_token")
    expires_in = token_data.get("expires_in")
    expires_at = (
        current_time + timedelta(seconds=float(expires_in))
        if isinstance(expires_in, (int, float))
        else None
    )
    granted_scopes = token_data.get("scope") or (" ".join(spec.scopes) if spec.scopes else None)
    prior = None
    if provider in {"slack", "google_chat", "google_workspace"}:
        prior = reset_changed_grant(db, user, provider, account_id, ext_ws_id, granted_scopes, refresh_token)
    record = integration_repository.upsert_integration(
        db,
        user_id=user.id,
        workspace_id=user.workspace_id,
        provider=provider,
        provider_account_id=account_id,
        provider_username=username,
        external_workspace_id=ext_ws_id,
        external_workspace_name=ext_ws_name,
        access_token_encrypted=encrypt_secret(access_token),
        refresh_token_encrypted=(
            encrypt_secret(refresh_token) if isinstance(refresh_token, str) and refresh_token else prior
        ),
        token_type=str(token_data.get("token_type") or "Bearer"),
        scopes=granted_scopes,
        expires_at=expires_at,
        connected_at=current_time,
        status="connected",
        extra_metadata=metadata,
    )
    db.commit()
    db.refresh(record)
    if provider not in {"slack", "google_workspace", "google_chat"}:
        _maybe_send_bot_install_email(db, user, spec.label, guild_id)
    return record


def _maybe_send_bot_install_email(
    db: Session,
    user: User,
    provider_label: str,
    guild_id: str | None,
) -> None:
    """Email the Discord bot install link after OAuth if no guild is linked yet."""
    if not settings.discord_app_id.strip() or user.workspace_id is None:
        return
    try:
        guilds = discord_guild_repository.list_by_workspace(db, user.workspace_id)
        if any(g.is_active for g in guilds):
            return
        install_url = build_bot_install_url(guild_id=guild_id)
        ws_name = user.workspace_name or (user.workspace.name if user.workspace else "your workspace")
        send_discord_bot_install_email(user.email, ws_name, install_url, provider_label)
    except Exception:  # noqa: BLE001
        logger.warning("Failed sending Discord bot install email to %s", user.email)
