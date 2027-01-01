"""Unified thin HTTP router for OAuth provider integrations."""

from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from app.db.models.user import User
from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.schemas.integration import (
    IntegrationConnectResponse,
    IntegrationHealthResponse,
    IntegrationResponse,
    IntegrationStatusEnum,
    ProviderEnum,
)
from app.schemas.user import MessageResponse
from app.services.integrations import oauth_providers
from app.services.integrations.slack_bot import SlackMessage, send_message

router = APIRouter(prefix="/integrations", tags=["integrations"])


@router.get("", response_model=list[IntegrationResponse])
def list_integrations(
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> list[IntegrationResponse]:
    rows = oauth_providers.list_user_integrations(db, current_user)
    return [IntegrationResponse.model_validate(row) for row in rows]


@router.get("/{provider}/connect", response_model=IntegrationConnectResponse)
def connect_provider(
    provider: ProviderEnum,
    apps: str | None = Query(None, max_length=160),
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> IntegrationConnectResponse:
    try:
        authorize_url = oauth_providers.get_connect_url(current_user, provider.value, apps=apps)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return IntegrationConnectResponse(authorize_url=authorize_url)


@router.get("/{provider}/callback")
async def provider_callback(
    provider: ProviderEnum,
    code: str | None = Query(default=None),
    state: str | None = Query(default=None),
    guild_id: str | None = Query(default=None),
    error: str | None = Query(default=None),
    db: Session = Depends(get_db),  # noqa: B008
) -> RedirectResponse:
    base = f"{settings.frontend_url.rstrip('/')}/member-setup/integrations"
    if error or not code or not state:
        reason = quote(error or "Authorization cancelled or invalid.")
        return RedirectResponse(
            url=f"{base}?provider={provider.value}&status=error&reason={reason}",
            status_code=302,
        )
    try:
        await oauth_providers.handle_callback(
            db,
            provider=provider.value,
            code=code,
            state=state,
            guild_id=guild_id,
        )
    except AuthServiceError as exc:
        return RedirectResponse(
            url=f"{base}?provider={provider.value}&status=error&reason={quote(exc.message)}",
            status_code=302,
        )
    return RedirectResponse(
        url=f"{base}?provider={provider.value}&status=connected",
        status_code=302,
    )


@router.get("/{provider}/verify", response_model=IntegrationHealthResponse)
async def verify_integration(
    provider: ProviderEnum,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> IntegrationHealthResponse:
    try:
        verified, status, message = await oauth_providers.verify_connection(
            db, current_user, provider.value
        )
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return IntegrationHealthResponse(
        provider=provider,
        status=IntegrationStatusEnum(status),
        verified=verified,
        message=message,
    )


@router.delete("/{provider}", response_model=MessageResponse)
async def disconnect_provider(
    provider: ProviderEnum,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> MessageResponse:
    try:
        await oauth_providers.disconnect_provider(db, current_user, provider.value)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return MessageResponse(message=f"{provider.value.replace('_', ' ').title()} disconnected successfully")


@router.post("/slack/messages", response_model=MessageResponse)
async def post_slack_message(
    body: SlackMessage,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> MessageResponse:
    try:
        await send_message(db, current_user, body)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return MessageResponse(message=f"Sent as the Sank bot to {body.channel}.")
