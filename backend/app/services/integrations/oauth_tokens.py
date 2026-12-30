"""OAuth profile lookup, token refresh, verification, and disconnect helpers."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import httpx
from sqlalchemy.orm import Session

from app.core.exceptions import AuthServiceError
from app.core.security import decrypt_secret, encrypt_secret
from app.db.models.user import User
from app.db.models.user_integration import UserIntegration
from app.repositories import integration_repository
from app.services.integrations.provider_registry import PROVIDER_SPECS, ProviderSpec, get_credentials
from app.services.otp.otp_policy import as_utc

TOKEN_REFRESH_BUFFER = timedelta(minutes=5)


async def fetch_profile(
    client: httpx.AsyncClient,
    spec: ProviderSpec,
    access_token: str,
    token_data: dict[str, Any],
) -> tuple[str, str | None, str | None, str | None]:
    headers = {"Authorization": f"Bearer {access_token}"}
    if spec.key == "notion":
        headers["Notion-Version"] = "2022-06-28"
    resp = await client.get(spec.userinfo_url, headers=headers)
    profile = resp.json() if resp.status_code < 400 else {}
    if spec.key == "notion":
        owner = token_data.get("owner", {}).get("user", {})
        return (
            str(owner.get("id") or token_data.get("bot_id") or "notion-user"),
            owner.get("name"),
            token_data.get("workspace_id"),
            token_data.get("workspace_name"),
        )
    if spec.key == "slack":
        team = token_data.get("team", {})
        return (
            str(profile.get("user_id") or token_data.get("authed_user", {}).get("id") or "slack-user"),
            profile.get("user"),
            team.get("id") or profile.get("team_id"),
            team.get("name") or profile.get("team"),
        )
    return (
        str(profile.get("id") or profile.get("mail") or profile.get("email") or spec.key),
        profile.get("email") or profile.get("mail") or profile.get("displayName") or profile.get("name"),
        None,
        None,
    )


async def refresh_provider_token(db: Session, record: UserIntegration, now_dt: datetime) -> None:
    spec = PROVIDER_SPECS[record.provider]
    client_id, client_secret, _ = get_credentials(record.provider)
    refresh_plain = decrypt_secret(record.refresh_token_encrypted or "")
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            spec.token_url,
            data={
                "grant_type": "refresh_token",
                "refresh_token": refresh_plain,
                "client_id": client_id,
                "client_secret": client_secret,
            },
        )
        if resp.status_code >= 400:
            record.status = "expired"
            db.commit()
            raise AuthServiceError(f"{spec.label} connection expired.", 401)
        data = resp.json()
    new_access = data.get("access_token")
    if not isinstance(new_access, str) or not new_access:
        record.status = "expired"
        db.commit()
        raise AuthServiceError(f"{spec.label} connection expired.", 401)
    record.access_token_encrypted = encrypt_secret(new_access)
    if isinstance(data.get("refresh_token"), str) and data["refresh_token"]:
        record.refresh_token_encrypted = encrypt_secret(data["refresh_token"])
    if isinstance(data.get("expires_in"), (int, float)):
        record.expires_at = now_dt + timedelta(seconds=float(data["expires_in"]))
    record.status = "connected"
    db.commit()


async def verify_connection(db: Session, user_id: UUID, provider: str) -> tuple[bool, str]:
    record = integration_repository.get_by_user_and_provider(db, user_id, provider)
    if record is None:
        raise AuthServiceError(f"{PROVIDER_SPECS[provider].label} is not connected.", 404)
    now_dt = datetime.now(UTC)
    if record.expires_at and as_utc(record.expires_at) <= now_dt + TOKEN_REFRESH_BUFFER:
        if not record.refresh_token_encrypted:
            record.status = "expired"
            db.commit()
            return False, "Connection expired"
        await refresh_provider_token(db, record, now_dt)
    record.last_synced_at = now_dt
    record.status = "connected"
    db.commit()
    return True, "Connected"


def disconnect_provider(db: Session, user: User, provider: str) -> None:
    record = integration_repository.get_by_user_and_provider(db, user.id, provider)
    if record is None:
        raise AuthServiceError(f"{PROVIDER_SPECS[provider].label} is not connected.", 404)
    if record.workspace_id is not None and user.workspace_id != record.workspace_id:
        raise AuthServiceError("Not authorized to disconnect this integration.", 403)
    integration_repository.delete_by_user_and_provider(db, user.id, provider)
    db.commit()
