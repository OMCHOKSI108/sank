from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from app.db.models.user import User
from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.repositories import integration_repository
from app.schemas.integration import IntegrationConnectResponse, IntegrationResponse
from app.schemas.user import MessageResponse
from app.services.integrations import clickup_service, discord_service

router = APIRouter(prefix="/integrations", tags=["integrations"])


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
