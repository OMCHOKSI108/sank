"""Unified OAuth 2.0 + PKCE integration service for onboarding platforms."""

from __future__ import annotations

import base64
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import hashlib
import secrets
from typing import Any
from urllib.parse import urlencode
from uuid import UUID, uuid4

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from app.core.logger import get_logger
from app.core.security import decrypt_secret, encrypt_secret
from app.db.models.user import User
from app.db.models.user_integration import UserIntegration
from app.repositories import integration_repository
from app.services.auth.token_utils import decode, encode, now
from app.services.otp.otp_policy import as_utc
from service_constants import JWT_PURPOSE_OAUTH_STATE, OAUTH_STATE_WINDOW

logger = get_logger(__name__)

TOKEN_REFRESH_BUFFER = timedelta(minutes=5)


@dataclass(frozen=True)
class ProviderSpec:
    key: str
    label: str
    authorize_url: str
    token_url: str
    userinfo_url: str
    scopes: tuple[str, ...]
    use_pkce: bool = True
    basic_auth_token: bool = False
    extra_authorize_params: tuple[tuple[str, str], ...] = ()


PROVIDER_SPECS: dict[str, ProviderSpec] = {
    "notion": ProviderSpec(
        key="notion",
        label="Notion",
        authorize_url="https://api.notion.com/v1/oauth/authorize",
        token_url="https://api.notion.com/v1/oauth/token",
        userinfo_url="https://api.notion.com/v1/users/me",
        scopes=(),
        use_pkce=False,
        basic_auth_token=True,
        extra_authorize_params=(("owner", "user"),),
    ),
    "slack": ProviderSpec(
        key="slack",
        label="Slack",
        authorize_url="https://slack.com/oauth/v2/authorize",
        token_url="https://slack.com/api/oauth.v2.access",
        userinfo_url="https://slack.com/api/auth.test",
        scopes=("channels:read", "users:read"),
        use_pkce=False,
    ),
    "gmail": ProviderSpec(
        key="gmail",
        label="Gmail",
        authorize_url="https://accounts.google.com/o/oauth2/v2/auth",
        token_url="https://oauth2.googleapis.com/token",
        userinfo_url="https://www.googleapis.com/oauth2/v2/userinfo",
        scopes=("https://www.googleapis.com/auth/gmail.readonly", "openid", "email"),
        use_pkce=True,
        extra_authorize_params=(("access_type", "offline"), ("prompt", "consent")),
    ),
    "google_drive": ProviderSpec(
        key="google_drive",
        label="Google Drive",
        authorize_url="https://accounts.google.com/o/oauth2/v2/auth",
        token_url="https://oauth2.googleapis.com/token",
        userinfo_url="https://www.googleapis.com/oauth2/v2/userinfo",
        scopes=("https://www.googleapis.com/auth/drive.readonly", "openid", "email"),
        use_pkce=True,
        extra_authorize_params=(("access_type", "offline"), ("prompt", "consent")),
    ),
    "outlook": ProviderSpec(
        key="outlook",
        label="Outlook",
        authorize_url="https://login.microsoftonline.com/common/oauth2/v2.0/authorize",
        token_url="https://login.microsoftonline.com/common/oauth2/v2.0/token",
        userinfo_url="https://graph.microsoft.com/v1.0/me",
        scopes=("offline_access", "User.Read", "Mail.Read"),
        use_pkce=True,
    ),
    "sharepoint": ProviderSpec(
        key="sharepoint",
        label="SharePoint",
        authorize_url="https://login.microsoftonline.com/common/oauth2/v2.0/authorize",
        token_url="https://login.microsoftonline.com/common/oauth2/v2.0/token",
        userinfo_url="https://graph.microsoft.com/v1.0/me",
        scopes=("offline_access", "User.Read", "Sites.Read.All"),
        use_pkce=True,
    ),
}


def is_supported_provider(provider: str) -> bool:
    return provider in PROVIDER_SPECS


def _get_credentials(provider: str) -> tuple[str, str, str]:
    spec = PROVIDER_SPECS.get(provider)
    if spec is None:
        raise AuthServiceError(f"Unsupported integration provider: {provider}.", 404)
    mapping: dict[str, tuple[str, str, str]] = {
        "notion": (settings.notion_client_id, settings.notion_client_secret, settings.notion_redirect_uri),
        "slack": (settings.slack_client_id, settings.slack_client_secret, settings.slack_redirect_uri),
        "gmail": (settings.google_client_id, settings.google_client_secret, settings.gmail_redirect_uri),
        "google_drive": (settings.google_client_id, settings.google_client_secret, settings.google_drive_redirect_uri),
        "outlook": (settings.microsoft_client_id, settings.microsoft_client_secret, settings.outlook_redirect_uri),
        "sharepoint": (settings.microsoft_client_id, settings.microsoft_client_secret, settings.sharepoint_redirect_uri),
    }
    client_id, client_secret, redirect_uri = mapping[provider]
    if not client_id or not client_secret:
        raise AuthServiceError(f"{spec.label} OAuth is not configured on this server.", 503)
    resolved_redirect = redirect_uri or f"{settings.backend_url.rstrip('/')}/api/v1/integrations/{provider}/callback"
    return client_id, client_secret, resolved_redirect


def _pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(48)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


def _create_state_token(
    *,
    user: User,
    provider: str,
    code_verifier: str | None = None,
    issued_at: datetime | None = None,
) -> str:
    issued = issued_at or now()
    payload: dict[str, object] = {
        "sub": str(user.id),
        "workspace_id": str(user.workspace_id) if user.workspace_id else None,
        "purpose": JWT_PURPOSE_OAUTH_STATE,
        "provider": provider,
        "jti": str(uuid4()),
        "iat": issued,
        "exp": issued + OAUTH_STATE_WINDOW,
    }
    if code_verifier:
        payload["cv"] = code_verifier
    return encode(payload)


def _decode_state_token(state: str, expected_provider: str) -> tuple[UUID, UUID | None, str | None]:
    payload = decode(
        state,
        JWT_PURPOSE_OAUTH_STATE,
        status_code=400,
        message="Invalid or expired OAuth state.",
    )
    if payload.get("provider") != expected_provider:
        raise AuthServiceError("Invalid or expired OAuth state.", 400)
    try:
        user_id = UUID(str(payload["sub"]))
        ws_raw = payload.get("workspace_id")
        workspace_id = UUID(str(ws_raw)) if ws_raw else None
    except ValueError as exc:
        raise AuthServiceError("Invalid or expired OAuth state.", 400) from exc
    cv = payload.get("cv")
    return user_id, workspace_id, str(cv) if isinstance(cv, str) else None


def get_connect_url(user: User, provider: str) -> str:
    spec = PROVIDER_SPECS[provider]
    client_id, _, redirect_uri = _get_credentials(provider)
    verifier: str | None = None
    challenge: str | None = None
    if spec.use_pkce:
        verifier, challenge = _pkce_pair()
    state = _create_state_token(user=user, provider=provider, code_verifier=verifier)
    params: dict[str, str] = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "state": state,
    }
    if spec.scopes:
        params["scope"] = " ".join(spec.scopes)
    if challenge:
        params["code_challenge"] = challenge
        params["code_challenge_method"] = "S256"
    for k, v in spec.extra_authorize_params:
        params[k] = v
    return f"{spec.authorize_url}?{urlencode(params)}"


async def handle_callback(
    db: Session,
    *,
    provider: str,
    code: str,
    state: str,
) -> UserIntegration:
    spec = PROVIDER_SPECS[provider]
    user_id, workspace_id, code_verifier = _decode_state_token(state, provider)
    user = db.get(User, user_id)
    if user is None or (workspace_id is not None and user.workspace_id != workspace_id):
        raise AuthServiceError("Unauthorized workspace integration callback.", 403)

    client_id, client_secret, redirect_uri = _get_credentials(provider)
    current_time = datetime.now(UTC)

    async with httpx.AsyncClient(timeout=15.0) as client:
        headers: dict[str, str] = {"Accept": "application/json"}
        data: dict[str, str] = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": redirect_uri,
        }
        if spec.basic_auth_token:
            basic = base64.b64encode(f"{client_id}:{client_secret}".encode("utf-8")).decode("ascii")
            headers["Authorization"] = f"Basic {basic}"
        else:
            data["client_id"] = client_id
            data["client_secret"] = client_secret
        if code_verifier:
            data["code_verifier"] = code_verifier

        token_resp = await client.post(spec.token_url, data=data, headers=headers)
        if token_resp.status_code >= 400:
            raise AuthServiceError(f"{spec.label} authorization exchange failed.", 502)
        token_data = token_resp.json()
        access_token = token_data.get("access_token") or (token_data.get("authed_user") or {}).get("access_token")
        if not isinstance(access_token, str) or not access_token:
            raise AuthServiceError(f"{spec.label} did not return an access token.", 502)

        refresh_token = token_data.get("refresh_token")
        expires_in = token_data.get("expires_in")
        expires_at = (
            current_time + timedelta(seconds=float(expires_in))
            if isinstance(expires_in, (int, float))
            else None
        )

        account_id, username, ext_ws_id, ext_ws_name = await _fetch_profile(
            client, spec, access_token, token_data
        )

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
        refresh_token_encrypted=encrypt_secret(refresh_token) if isinstance(refresh_token, str) and refresh_token else None,
        token_type=str(token_data.get("token_type") or "Bearer"),
        scopes=" ".join(spec.scopes) if spec.scopes else None,
        expires_at=expires_at,
        connected_at=current_time,
        status="connected",
    )
    db.commit()
    return record


async def _fetch_profile(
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
        await _refresh_token(db, record, now_dt)
    record.last_synced_at = now_dt
    record.status = "connected"
    db.commit()
    return True, "Connected"


async def _refresh_token(db: Session, record: UserIntegration, now_dt: datetime) -> None:
    spec = PROVIDER_SPECS[record.provider]
    client_id, client_secret, _ = _get_credentials(record.provider)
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


def disconnect_provider(db: Session, user: User, provider: str) -> None:
    record = integration_repository.get_by_user_and_provider(db, user.id, provider)
    if record is None:
        raise AuthServiceError(f"{PROVIDER_SPECS[provider].label} is not connected.", 404)
    if record.workspace_id is not None and user.workspace_id != record.workspace_id:
        raise AuthServiceError("Not authorized to disconnect this integration.", 403)
    integration_repository.delete_by_user_and_provider(db, user.id, provider)
    db.commit()
