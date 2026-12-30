"""Thin HTTP router for Discord interactions and workspace-locked bot routes."""

import json
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.core.exceptions import AuthServiceError
from app.db.models.workspace import Workspace
from app.db.session import get_db
from app.dependencies.auth import require_workspace_admin
from app.integrations.discord import handle_interaction, verify_discord_signature
from app.schemas.discord_bot import DiscordGuildResponse, SendDiscordMessageRequest
from app.services.integrations import discord_bot_service
from service_constants import DISCORD_INTERACTION_COMMAND

router = APIRouter(prefix="/discord/bot", tags=["discord-bot"])


@router.post("/interactions")
async def discord_interactions(
    request: Request,
    background_tasks: BackgroundTasks,
    x_signature_ed25519: str = Header(default=""),
    x_signature_timestamp: str = Header(default=""),
) -> dict[str, Any]:
    raw_body = await request.body()
    try:
        valid = verify_discord_signature(
            signature_hex=x_signature_ed25519,
            timestamp=x_signature_timestamp,
            body=raw_body,
        )
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    if not valid:
        raise HTTPException(status_code=401, detail="Invalid Discord request signature.")
    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid JSON payload.") from exc
    cmd_name = str((payload.get("data") or {}).get("name") or "").lower()
    if payload.get("type") == DISCORD_INTERACTION_COMMAND and cmd_name == "sank":
        background_tasks.add_task(discord_bot_service.fulfill_sank_command, payload)
    return handle_interaction(payload)


@router.get("/guilds", response_model=list[DiscordGuildResponse])
def list_bot_guilds(
    workspace: Workspace = Depends(require_workspace_admin),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> list[DiscordGuildResponse]:
    rows = discord_bot_service.list_workspace_guilds(db, workspace)
    return [DiscordGuildResponse.model_validate(row) for row in rows]


@router.get("/guilds/{guild_id}/channels")
async def list_bot_channels(
    guild_id: str,
    workspace: Workspace = Depends(require_workspace_admin),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> list[dict[str, Any]]:
    try:
        return await discord_bot_service.list_guild_channels(db, workspace, guild_id)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("/channels/{channel_id}/messages")
async def read_channel_messages(
    channel_id: str,
    limit: int = Query(default=25, ge=1, le=100),
    workspace: Workspace = Depends(require_workspace_admin),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> list[dict[str, Any]]:
    try:
        return await discord_bot_service.read_channel_messages(
            db, workspace, channel_id, limit=limit
        )
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/channels/{channel_id}/messages", status_code=201)
async def post_channel_message(
    channel_id: str,
    body: SendDiscordMessageRequest,
    workspace: Workspace = Depends(require_workspace_admin),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    try:
        return await discord_bot_service.send_channel_message(
            db, workspace, channel_id, body.content
        )
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
