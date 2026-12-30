"""Thin HTTP router for workspace-scoped context memory and RAG queries."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.exceptions import AuthServiceError
from app.db.models.user import User
from app.db.models.workspace import Workspace
from app.db.session import get_db
from app.dependencies.auth import get_current_user, require_workspace_admin
from app.schemas.memory import (
    DiscordIngestRequest,
    DiscordIngestResponse,
    MemoryItemResponse,
    MemoryQueryRequest,
    MemoryQueryResponse,
)
from app.services import memory as memory_service

router = APIRouter(prefix="/memories", tags=["memories"])


@router.get("/me", response_model=list[MemoryItemResponse])
def list_my_memories(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> list[MemoryItemResponse]:
    if current_user.workspace_id is None:
        raise HTTPException(status_code=409, detail="Workspace setup is incomplete.")
    rows = memory_service.list_member_memories(
        db, workspace_id=current_user.workspace_id, owner_user_id=current_user.id, limit=limit
    )
    return [MemoryItemResponse.model_validate(row) for row in rows]


@router.post("/me/query", response_model=MemoryQueryResponse)
async def query_my_memories(
    body: MemoryQueryRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> MemoryQueryResponse:
    if current_user.workspace_id is None:
        raise HTTPException(status_code=409, detail="Workspace setup is incomplete.")
    try:
        return await memory_service.query_memory(
            db,
            workspace_id=current_user.workspace_id,
            owner_user_id=current_user.id,
            question=body.question,
            top_k=body.top_k,
        )
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("/members/{member_user_id}", response_model=list[MemoryItemResponse])
def list_member_memories(
    member_user_id: UUID,
    limit: int = Query(default=50, ge=1, le=200),
    workspace: Workspace = Depends(require_workspace_admin),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> list[MemoryItemResponse]:
    try:
        memory_service.resolve_member_in_workspace(db, workspace.id, member_user_id)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    rows = memory_service.list_member_memories(
        db, workspace_id=workspace.id, owner_user_id=member_user_id, limit=limit
    )
    return [MemoryItemResponse.model_validate(row) for row in rows]


@router.post("/members/{member_user_id}/query", response_model=MemoryQueryResponse)
async def query_member_memories(
    member_user_id: UUID,
    body: MemoryQueryRequest,
    workspace: Workspace = Depends(require_workspace_admin),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> MemoryQueryResponse:
    try:
        memory_service.resolve_member_in_workspace(db, workspace.id, member_user_id)
        return await memory_service.query_memory(
            db,
            workspace_id=workspace.id,
            owner_user_id=member_user_id,
            question=body.question,
            top_k=body.top_k,
        )
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/ingest/discord", response_model=DiscordIngestResponse)
async def ingest_discord_messages(
    body: DiscordIngestRequest,
    workspace: Workspace = Depends(require_workspace_admin),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> DiscordIngestResponse:
    try:
        return await memory_service.ingest_discord_channel(
            db,
            workspace=workspace,
            guild_id=body.guild_id,
            channel_id=body.channel_id,
            limit=body.limit,
        )
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
