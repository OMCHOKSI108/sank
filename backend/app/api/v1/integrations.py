from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from app.db.models.user import User
from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.repositories import integration_repository
from app.schemas.integration import IntegrationConnectResponse, IntegrationHealthResponse, IntegrationResponse
from app.schemas.user import MessageResponse
from app.services.integrations import clickup_service, discord_service, oauth_providers

router = APIRouter(prefix="/integrations", tags=["integrations"])


@router.get("/{provider}/verify", response_model=IntegrationHealthResponse)
async def verify_integration(
    provider: str,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> IntegrationHealthResponse:
    try:
        if provider == "discord":
            verified, message = await discord_service.verify_connection(db, current_user.id)
        elif provider == "clickup":
            verified, message = await clickup_service.verify_connection(db, current_user.id)
        elif oauth_providers.is_supported_provider(provider):
            verified, message = await oauth_providers.verify_connection(db, current_user.id, provider)
        else:
            raise AuthServiceError(f"{provider.title()} verification is not configured yet.", 501)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Could not verify {provider} connection.") from exc
    return IntegrationHealthResponse(provider=provider, status="connected" if verified else "error", verified=verified, message=message)


@router.get("", response_model=list[IntegrationResponse])
def list_integrations(
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> list[IntegrationResponse]:
    rows = integration_repository.list_by_user(db, current_user.id)
    return [IntegrationResponse.model_validate(row) for row in rows]


@router.get("/discord/connect", response_model=IntegrationConnectResponse)
def connect_discord(
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> IntegrationConnectResponse:
    try:
        authorize_url = discord_service.get_connect_url(current_user.id)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return IntegrationConnectResponse(authorize_url=authorize_url)


@router.get("/discord/callback")
async def discord_callback(
    code: str = Query(..., min_length=1),
    state: str = Query(..., min_length=1),
    guild_id: str | None = Query(default=None),
    db: Session = Depends(get_db),  # noqa: B008
) -> RedirectResponse:
    try:
        await discord_service.handle_callback(db, code=code, state=state, guild_id=guild_id)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    target = f"{settings.frontend_url.rstrip('/')}/integrations?provider=discord&status=connected"
    return RedirectResponse(url=target, status_code=302)


@router.delete("/discord", response_model=MessageResponse)
async def disconnect_discord(
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> MessageResponse:
    try:
        await discord_service.disconnect_discord(db, current_user.id)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return MessageResponse(message="Discord disconnected successfully")


@router.get("/clickup/connect", response_model=IntegrationConnectResponse)
def connect_clickup(
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> IntegrationConnectResponse:
    try:
        authorize_url = clickup_service.get_connect_url(current_user.id)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return IntegrationConnectResponse(authorize_url=authorize_url)


@router.get("/clickup/callback")
async def clickup_callback(
    code: str = Query(..., min_length=1),
    state: str = Query(..., min_length=1),
    db: Session = Depends(get_db),  # noqa: B008
) -> RedirectResponse:
    try:
        await clickup_service.handle_callback(db, code=code, state=state)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    target = f"{settings.frontend_url.rstrip('/')}/integrations?provider=clickup&status=connected"
    return RedirectResponse(url=target, status_code=302)


@router.delete("/clickup", response_model=MessageResponse)
def disconnect_clickup(
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> MessageResponse:
    try:
        clickup_service.disconnect_clickup(db, current_user.id)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return MessageResponse(message="ClickUp disconnected successfully")


@router.get("/{provider}/connect", response_model=IntegrationConnectResponse)
def connect_provider(
    provider: str,
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> IntegrationConnectResponse:
    if not oauth_providers.is_supported_provider(provider):
        raise HTTPException(status_code=404, detail=f"Unsupported provider: {provider}")
    try:
        authorize_url = oauth_providers.get_connect_url(current_user, provider)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return IntegrationConnectResponse(authorize_url=authorize_url)


@router.get("/{provider}/callback")
async def provider_callback(
    provider: str,
    code: str | None = Query(default=None),
    state: str | None = Query(default=None),
    error: str | None = Query(default=None),
    db: Session = Depends(get_db),  # noqa: B008
) -> RedirectResponse:
    base = f"{settings.frontend_url.rstrip('/')}/member-setup/integrations"
    if error or not code or not state or not oauth_providers.is_supported_provider(provider):
        reason = quote(error or "Authorization cancelled or invalid.")
        return RedirectResponse(url=f"{base}?provider={provider}&status=error&reason={reason}", status_code=302)
    try:
        await oauth_providers.handle_callback(db, provider=provider, code=code, state=state)
    except AuthServiceError as exc:
        return RedirectResponse(url=f"{base}?provider={provider}&status=error&reason={quote(exc.message)}", status_code=302)
    return RedirectResponse(url=f"{base}?provider={provider}&status=connected", status_code=302)


@router.delete("/{provider}", response_model=MessageResponse)
def disconnect_provider(
    provider: str,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> MessageResponse:
    if not oauth_providers.is_supported_provider(provider):
        raise HTTPException(status_code=404, detail=f"Unsupported provider: {provider}")
    try:
        oauth_providers.disconnect_provider(db, current_user, provider)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return MessageResponse(message=f"{provider.replace('_', ' ').title()} disconnected successfully")
