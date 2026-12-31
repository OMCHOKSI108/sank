"""OAuth token refresh, upstream verification, and disconnect helpers."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

import httpx
from sqlalchemy.orm import Session

from app.core.exceptions import AuthServiceError
from app.core.logger import get_logger
from app.core.security import decrypt_secret, encrypt_secret
from app.db.models.user import User
from app.db.models.user_integration import UserIntegration
from app.integrations.clickup import client as clickup_client
from app.integrations.discord import oauth_client as discord_oauth_client
from app.integrations.http_utils import request_with_retry
from app.repositories import integration_repository
from app.services.integrations.oauth_profiles import fetch_profile
from app.services.integrations.provider_registry import PROVIDER_SPECS, get_credentials
from app.services.memory.chunk_repository import delete_memories_for_integration
from app.services.otp.otp_policy import as_utc
from service_constants import CLICKUP_PROVIDER, DISCORD_PROVIDER

logger = get_logger(__name__)
__all__ = [
    "disconnect_provider",
    "fetch_profile",
    "get_valid_access_token",
    "verify_connection",
]


async def _refresh_record(db: Session, record: UserIntegration, now_dt: datetime) -> str:
    spec = PROVIDER_SPECS[record.provider]
    if not record.refresh_token_encrypted:
        record.status = "expired"
        db.commit()
        raise AuthServiceError(f"{spec.label} token expired; please reconnect.", 401)
    refresh_plain = decrypt_secret(record.refresh_token_encrypted)
    try:
        if spec.key == DISCORD_PROVIDER:
            data = await discord_oauth_client.refresh_access_token(refresh_plain)
        else:
            client_id, client_secret, _ = get_credentials(record.provider)
            resp = await request_with_retry(
                "POST",
                spec.token_url,
                data={
                    "grant_type": "refresh_token",
                    "refresh_token": refresh_plain,
                    "client_id": client_id,
                    "client_secret": client_secret,
                },
            )
            resp.raise_for_status()
            data = resp.json()
    except httpx.HTTPError as exc:
        record.status = "expired"
        db.commit()
        raise AuthServiceError(
            f"Failed to refresh {spec.label} token; please reconnect.", 401
        ) from exc

    new_access = data.get("access_token")
    if not isinstance(new_access, str) or not new_access:
        record.status = "expired"
        db.commit()
        raise AuthServiceError(f"{spec.label} connection expired.", 401)
    record.access_token_encrypted = encrypt_secret(new_access)
    if isinstance(data.get("refresh_token"), str) and data["refresh_token"]:
        record.refresh_token_encrypted = encrypt_secret(data["refresh_token"])
    if not spec.key.startswith("google_") and isinstance(data.get("scope"), str) and data["scope"]:
        record.scopes = data["scope"]
    if isinstance(data.get("token_type"), str) and data["token_type"]:
        record.token_type = data["token_type"]
    if isinstance(data.get("expires_in"), (int, float)):
        record.expires_at = now_dt + timedelta(seconds=float(data["expires_in"]))
    record.status = "connected"
    db.commit()
    return new_access


async def get_valid_access_token(
    db: Session,
    user_id: UUID,
    provider: str,
    *,
    current_time: datetime | None = None,
) -> str:
    record = integration_repository.get_by_user_and_provider(db, user_id, provider)
    if record is None or record.status != "connected":
        raise AuthServiceError(f"{PROVIDER_SPECS[provider].label} integration is not connected.", 404)
    now_dt = current_time or datetime.now(UTC)
    buffer = PROVIDER_SPECS[provider].refresh_buffer
    if record.expires_at is None or as_utc(record.expires_at) > now_dt + buffer:
        return decrypt_secret(record.access_token_encrypted)
    return await _refresh_record(db, record, now_dt)


async def verify_connection(db: Session, user: User, provider: str) -> tuple[bool, str, str]:
    spec = PROVIDER_SPECS[provider]
    record = integration_repository.get_by_user_and_provider(db, user.id, provider)
    if record is None:
        raise AuthServiceError(f"{spec.label} is not connected.", 404)
    if user.workspace_id is None or record.workspace_id != user.workspace_id:
        raise AuthServiceError("Not authorized to access this integration.", 403)
    now_dt = datetime.now(UTC)
    token = await get_valid_access_token(db, user.id, provider, current_time=now_dt)
    try:
        if spec.key == DISCORD_PROVIDER:
            profile = await discord_oauth_client.get_current_user(token)
            ok = bool(profile.get("id"))
        elif spec.key == CLICKUP_PROVIDER:
            profile = await clickup_client.get_current_user(token)
            ok = bool(profile)
        else:
            headers = {"Authorization": f"Bearer {token}"}
            if spec.key == "notion":
                headers["Notion-Version"] = "2022-06-28"
            resp = await request_with_retry("GET", spec.userinfo_url, headers=headers)
            if resp.status_code in (401, 403):
                record.status = "expired"
                db.commit()
                return False, "expired", f"{spec.label} connection expired or revoked."
            ok = resp.status_code < 400
            if ok and provider == "slack":
                body = resp.json()
                ok = body.get("ok") and body.get("user_id") == record.provider_account_id
            if ok and provider.startswith("google_"):
                ok = resp.json().get("id") == record.provider_account_id
    except httpx.HTTPStatusError as exc:
        status = "expired" if exc.response.status_code in (401, 403) else "error"
        record.status = status
        db.commit()
        return False, status, f"{spec.label} verification failed ({exc.response.status_code})."
    except httpx.HTTPError:
        record.status = "error"
        db.commit()
        return False, "error", f"Could not verify {spec.label} connection upstream."

    record.status = "connected" if ok else "error"
    if ok:
        record.last_synced_at = now_dt
    db.commit()
    msg = f"{spec.label} account verified" if ok else f"{spec.label} returned an invalid profile."
    return ok, record.status, msg


async def disconnect_provider(db: Session, user: User, provider: str) -> None:
    spec = PROVIDER_SPECS[provider]
    record = integration_repository.get_by_user_and_provider(db, user.id, provider)
    if record is None:
        raise AuthServiceError(f"{spec.label} is not connected.", 404)
    if user.workspace_id is None or record.workspace_id != user.workspace_id:
        raise AuthServiceError("Not authorized to disconnect this integration.", 403)
    if spec.revoke_url:
        token_plain = decrypt_secret(record.access_token_encrypted)
        try:
            if spec.key == DISCORD_PROVIDER:
                await discord_oauth_client.revoke_token(token_plain)
            elif provider == "slack":
                await request_with_retry("POST", spec.revoke_url, headers={"Authorization": f"Bearer {token_plain}"})
            else:
                client_id, client_secret, _ = get_credentials(provider)
                await request_with_retry(
                    "POST",
                    spec.revoke_url,
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    data={
                        "client_id": client_id,
                        "client_secret": client_secret,
                        "token": token_plain,
                    },
                )
        except httpx.HTTPError as exc:
            logger.warning("%s token revoke failed for user %s: %s", spec.label, user.id, exc)
    delete_memories_for_integration(
        db,
        workspace_id=user.workspace_id,
        user_id=user.id,
        provider=provider,
    )
    integration_repository.delete_by_user_and_provider(db, user.id, provider)
    db.commit()
