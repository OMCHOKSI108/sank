from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import httpx
from sqlalchemy.orm import Session

from app.core.exceptions import AuthServiceError
from app.core.logger import get_logger
from app.core.security import decrypt_secret, encrypt_secret
from app.db.models.user_integration import UserIntegration
from app.integrations import discord_client
from app.repositories import integration_repository
from app.services.auth.token_utils import decode, encode, now
from app.services.otp.otp_policy import as_utc
from service_constants import (
    DISCORD_DEFAULT_SCOPES,
    DISCORD_PROVIDER,
    DISCORD_REFRESH_BUFFER,
    JWT_PURPOSE_OAUTH_STATE,
    OAUTH_STATE_WINDOW,
)

logger = get_logger(__name__)


def create_oauth_state_token(
    user_id: UUID,
    provider: str = DISCORD_PROVIDER,
    issued_at: datetime | None = None,
) -> str:
    """Create a short-lived signed JWT state bound to user_id and provider."""
    issued = issued_at or now()
    payload: dict[str, object] = {
        "sub": str(user_id),
        "purpose": JWT_PURPOSE_OAUTH_STATE,
        "provider": provider,
        "jti": str(uuid4()),
        "iat": issued,
        "exp": issued + OAUTH_STATE_WINDOW,
    }
    return encode(payload)


def decode_oauth_state_token(state: str, expected_provider: str = DISCORD_PROVIDER) -> UUID:
    """Validate an OAuth state JWT and return the bound user UUID."""
    payload = decode(
        state,
        JWT_PURPOSE_OAUTH_STATE,
        status_code=400,
        message="Invalid or expired OAuth state.",
    )
    if payload.get("provider") != expected_provider:
        raise AuthServiceError("Invalid or expired OAuth state.", 400)
    try:
        return UUID(str(payload["sub"]))
    except ValueError as exc:
        raise AuthServiceError("Invalid or expired OAuth state.", 400) from exc


def get_connect_url(user_id: UUID, scopes: list[str] | tuple[str, ...] | None = None) -> str:
    state = create_oauth_state_token(user_id, DISCORD_PROVIDER)
    return discord_client.build_authorize_url(state, scopes or DISCORD_DEFAULT_SCOPES)


def _expires_at(token_data: dict[str, Any], issued_at: datetime) -> datetime | None:
    expires_in = token_data.get("expires_in")
    if isinstance(expires_in, (int, float)):
        return issued_at + timedelta(seconds=float(expires_in))
    return None


def _encrypt_tokens(token_data: dict[str, Any]) -> tuple[str, str | None]:
    access_token = token_data.get("access_token")
    if not isinstance(access_token, str) or not access_token:
        raise AuthServiceError("Discord token response did not include an access token.", 502)
    refresh_token = token_data.get("refresh_token")
    encrypted_refresh = (
        encrypt_secret(refresh_token) if isinstance(refresh_token, str) and refresh_token else None
    )
    return encrypt_secret(access_token), encrypted_refresh


async def handle_callback(
    db: Session,
    *,
    code: str,
    state: str,
    guild_id: str | None = None,
    issued_at: datetime | None = None,
) -> UserIntegration:
    user_id = decode_oauth_state_token(state, DISCORD_PROVIDER)
    current_time = issued_at or datetime.now(UTC)
    try:
        token_data = await discord_client.exchange_code(code)
        access_enc, refresh_enc = _encrypt_tokens(token_data)
        profile = await discord_client.get_current_user(str(token_data["access_token"]))
    except httpx.HTTPError as exc:
        logger.warning("Discord OAuth callback failed for user %s: %s", user_id, exc)
        raise AuthServiceError("Failed to complete Discord authorization.", 502) from exc

    account_id = str(profile.get("id", "")).strip()
    if not account_id:
        raise AuthServiceError("Discord profile did not include a user ID.", 502)
    metadata = {
        k: profile.get(k) for k in ("avatar", "global_name", "discriminator") if profile.get(k)
    }
    record = integration_repository.upsert_integration(
        db,
        user_id=user_id,
        provider=DISCORD_PROVIDER,
        provider_account_id=account_id,
        provider_username=profile.get("username"),
        external_workspace_id=guild_id,
        access_token_encrypted=access_enc,
        refresh_token_encrypted=refresh_enc,
        token_type=str(token_data.get("token_type") or "Bearer"),
        scopes=token_data.get("scope"),
        expires_at=_expires_at(token_data, current_time),
        status="connected",
        extra_metadata=metadata or None,
    )
    db.commit()
    db.refresh(record)
    logger.info("Discord connected for user %s (account_id=%s)", user_id, account_id)
    return record


async def get_valid_access_token(
    db: Session,
    user_id: UUID,
    *,
    current_time: datetime | None = None,
) -> str:
    record = integration_repository.get_by_user_and_provider(db, user_id, DISCORD_PROVIDER)
    if record is None or record.status != "connected":
        raise AuthServiceError("Discord integration is not connected.", 404)
    now_ts = current_time or datetime.now(UTC)
    if (
        record.expires_at is None
        or as_utc(record.expires_at) > now_ts + DISCORD_REFRESH_BUFFER
    ):
        return decrypt_secret(record.access_token_encrypted)

    if not record.refresh_token_encrypted:
        record.status = "expired"
        db.commit()
        raise AuthServiceError("Discord token expired; please reconnect.", 401)
    try:
        refreshed = await discord_client.refresh_access_token(
            decrypt_secret(record.refresh_token_encrypted)
        )
    except httpx.HTTPError as exc:
        record.status = "expired"
        db.commit()
        logger.warning("Discord token refresh failed for user %s: %s", user_id, exc)
        raise AuthServiceError("Failed to refresh Discord token; please reconnect.", 401) from exc

    access_enc, refresh_enc = _encrypt_tokens(refreshed)
    record.access_token_encrypted = access_enc
    if refresh_enc is not None:
        record.refresh_token_encrypted = refresh_enc
    record.token_type = str(refreshed.get("token_type") or record.token_type)
    if refreshed.get("scope"):
        record.scopes = refreshed["scope"]
    record.expires_at = _expires_at(refreshed, now_ts)
    record.status = "connected"
    db.commit()
    return str(refreshed["access_token"])


async def disconnect_discord(db: Session, user_id: UUID) -> None:
    record = integration_repository.get_by_user_and_provider(db, user_id, DISCORD_PROVIDER)
    if record is None:
        raise AuthServiceError("Discord integration is not connected.", 404)
    token_to_revoke = decrypt_secret(record.access_token_encrypted)
    try:
        await discord_client.revoke_token(token_to_revoke)
    except httpx.HTTPError as exc:
        logger.warning("Discord token revoke failed for user %s: %s", user_id, exc)
    integration_repository.delete_by_user_and_provider(db, user_id, DISCORD_PROVIDER)
    db.commit()
    logger.info("Discord disconnected for user %s", user_id)


async def verify_connection(db: Session, user_id: UUID) -> tuple[bool, str]:
    token = await get_valid_access_token(db, user_id)
    profile = await discord_client.get_current_user(token)
    if not profile.get("id"):
        raise AuthServiceError("Discord returned an invalid account profile.", 502)
    return True, "Discord account verified"
