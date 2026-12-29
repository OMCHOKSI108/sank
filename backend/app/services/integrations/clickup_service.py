from uuid import UUID

import httpx
from sqlalchemy.orm import Session

from app.core.exceptions import AuthServiceError
from app.core.logger import get_logger
from app.core.security import decrypt_secret, encrypt_secret
from app.db.models.user_integration import UserIntegration
from app.integrations import clickup_client
from app.repositories import integration_repository
from app.services.integrations.discord_service import (
    create_oauth_state_token,
    decode_oauth_state_token,
)
from service_constants import CLICKUP_PROVIDER

logger = get_logger(__name__)


def get_connect_url(user_id: UUID) -> str:
    state = create_oauth_state_token(user_id, CLICKUP_PROVIDER)
    return clickup_client.build_authorize_url(state)


async def handle_callback(db: Session, *, code: str, state: str) -> UserIntegration:
    user_id = decode_oauth_state_token(state, CLICKUP_PROVIDER)
    try:
        token_data = await clickup_client.exchange_code(code)
        access_token = token_data.get("access_token")
        if not isinstance(access_token, str) or not access_token:
            raise AuthServiceError("ClickUp token response did not include an access token.", 502)
        profile_payload = await clickup_client.get_current_user(access_token)
        teams = await clickup_client.get_authorized_teams(access_token)
    except httpx.HTTPError as exc:
        logger.warning("ClickUp OAuth callback failed for user %s: %s", user_id, exc)
        raise AuthServiceError("Failed to complete ClickUp authorization.", 502) from exc

    user_data = profile_payload.get("user", profile_payload)
    account_id = str(user_data.get("id", "")).strip()
    if not account_id:
        raise AuthServiceError("ClickUp profile did not include a user ID.", 502)

    first_team = teams[0] if teams else None
    workspace_id = str(first_team["id"]) if first_team and first_team.get("id") is not None else None
    workspace_name = first_team.get("name") if first_team else None
    workspaces = [
        {"id": str(team["id"]), "name": team.get("name")}
        for team in teams
        if team.get("id") is not None
    ]
    metadata = {"email": user_data.get("email"), "workspaces": workspaces}

    record = integration_repository.upsert_integration(
        db,
        user_id=user_id,
        provider=CLICKUP_PROVIDER,
        provider_account_id=account_id,
        provider_username=user_data.get("username") or user_data.get("email"),
        external_workspace_id=workspace_id,
        external_workspace_name=workspace_name,
        access_token_encrypted=encrypt_secret(access_token),
        refresh_token_encrypted=None,
        token_type="Bearer",
        scopes=None,
        expires_at=None,
        status="connected",
        extra_metadata=metadata,
    )
    db.commit()
    db.refresh(record)
    logger.info("ClickUp connected for user %s (account_id=%s)", user_id, account_id)
    return record


def get_access_token(db: Session, user_id: UUID) -> str:
    record = integration_repository.get_by_user_and_provider(db, user_id, CLICKUP_PROVIDER)
    if record is None or record.status != "connected":
        raise AuthServiceError("ClickUp integration is not connected.", 404)
    return decrypt_secret(record.access_token_encrypted)


def disconnect_clickup(db: Session, user_id: UUID) -> None:
    deleted = integration_repository.delete_by_user_and_provider(db, user_id, CLICKUP_PROVIDER)
    if not deleted:
        raise AuthServiceError("ClickUp integration is not connected.", 404)
    db.commit()
    logger.info("ClickUp disconnected for user %s", user_id)


async def verify_connection(db: Session, user_id: UUID) -> tuple[bool, str]:
    token = get_access_token(db, user_id)
    profile = await clickup_client.get_current_user(token)
    if not profile:
        raise AuthServiceError("ClickUp returned an invalid account profile.", 502)
    return True, "ClickUp account verified"
