"""Unified OAuth 2.0 + PKCE integration service for onboarding platforms."""

from __future__ import annotations

import base64
from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode

import httpx
from sqlalchemy.orm import Session

from app.core.exceptions import AuthServiceError
from app.core.security import encrypt_secret
from app.db.models.user import User
from app.db.models.user_integration import UserIntegration
from app.repositories import integration_repository
from app.services.integrations.oauth_tokens import (  # noqa: F401
    disconnect_provider,
    fetch_profile,
    verify_connection,
)
from app.services.integrations.provider_registry import (  # noqa: F401
    PROVIDER_SPECS,
    ProviderSpec,
    create_state_token,
    decode_state_token,
    get_credentials,
    is_supported_provider,
    pkce_pair,
)


def get_connect_url(user: User, provider: str) -> str:
    spec = PROVIDER_SPECS[provider]
    client_id, _, redirect_uri = get_credentials(provider)
    verifier: str | None = None
    challenge: str | None = None
    if spec.use_pkce:
        verifier, challenge = pkce_pair()
    state = create_state_token(user=user, provider=provider, code_verifier=verifier)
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
    user_id, workspace_id, code_verifier = decode_state_token(state, provider)
    user = db.get(User, user_id)
    if user is None or (workspace_id is not None and user.workspace_id != workspace_id):
        raise AuthServiceError("Unauthorized workspace integration callback.", 403)

    client_id, client_secret, redirect_uri = get_credentials(provider)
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

        account_id, username, ext_ws_id, ext_ws_name = await fetch_profile(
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
