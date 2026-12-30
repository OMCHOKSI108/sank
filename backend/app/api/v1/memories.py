"""Thin HTTP router for DB-driven context memory sources, sync, RAG query, and chunk audit."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.exceptions import AuthServiceError
from app.db.models.user import User
from app.db.models.workspace import Workspace
from app.db.session import get_db
from app.dependencies.auth import get_current_user, require_workspace_admin
from app.services.auth.account_service import is_superadmin
from app.services.memory import (
    answer_query,
    get_active_sources,
    list_chunks,
    sync_source,
    update_source_toggles,
)
from app.services.memory.schemas import (
    ActiveSource,
    MemoryChunkDTO,
    MemoryQueryRequest,
    MemoryQueryResponse,
    SourceSyncRequest,
    SourceSyncResponse,
    SourceToggleRequest,
)
from app.services.memory.source_repository import assert_member_in_workspace
from app.services.workspace_service import get_workspace_for_admin

router = APIRouter(prefix="/memory", tags=["memory"])


def _require_workspace_id(user: User) -> UUID:
    if user.workspace_id is None:
        raise HTTPException(status_code=409, detail="Workspace setup is incomplete.")
    return user.workspace_id


def _is_privileged_for_workspace(db: Session, user: User) -> bool:
    if is_superadmin(user):
        return True
    try:
        get_workspace_for_admin(db, user)
        return True
    except AuthServiceError:
        return False


@router.get("/sources", response_model=list[ActiveSource])
def list_memory_sources(
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> list[ActiveSource]:
    ws_id = _require_workspace_id(current_user)
    return get_active_sources(db, workspace_id=ws_id, owner_user_id=current_user.id)


@router.patch("/sources/{provider}", response_model=ActiveSource)
def toggle_memory_source(
    provider: str,
    body: SourceToggleRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> ActiveSource:
    ws_id = _require_workspace_id(current_user)
    try:
        update_source_toggles(
            db,
            workspace_id=ws_id,
            owner_user_id=current_user.id,
            provider=provider,
            rag_enabled=body.rag_enabled,
            live_query_enabled=body.live_query_enabled,
        )
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    sources = get_active_sources(db, workspace_id=ws_id, owner_user_id=current_user.id)
    found = next((s for s in sources if s.provider == provider), None)
    if found is None:
        raise HTTPException(status_code=404, detail=f"Source '{provider}' is not active.")
    return found


@router.post("/sources/{provider}/sync", response_model=SourceSyncResponse)
async def sync_memory_source(
    provider: str,
    body: SourceSyncRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> SourceSyncResponse:
    ws_id = _require_workspace_id(current_user)
    target_user_id = body.owner_user_id or current_user.id
    if target_user_id != current_user.id:
        if not _is_privileged_for_workspace(db, current_user):
            raise HTTPException(status_code=403, detail="Only workspace admins can sync another member.")
        try:
            assert_member_in_workspace(db, ws_id, target_user_id)
        except AuthServiceError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    try:
        return await sync_source(
            db,
            workspace_id=ws_id,
            owner_user_id=target_user_id,
            provider=provider,
            limit=body.limit,
        )
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/query", response_model=MemoryQueryResponse)
async def query_context_memory(
    body: MemoryQueryRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> MemoryQueryResponse:
    ws_id = _require_workspace_id(current_user)
    target_user_id = body.owner_user_id or current_user.id
    if target_user_id != current_user.id:
        if not _is_privileged_for_workspace(db, current_user):
            raise HTTPException(status_code=403, detail="Not authorized to query another member's memory.")
        try:
            assert_member_in_workspace(db, ws_id, target_user_id)
        except AuthServiceError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    try:
        return await answer_query(
            db,
            workspace_id=ws_id,
            owner_user_id=target_user_id,
            question=body.question,
            top_k=body.top_k,
        )
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("/chunks", response_model=list[MemoryChunkDTO])
def inspect_memory_chunks(
    owner_user_id: UUID | None = Query(default=None),  # noqa: B008
    source_provider: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    workspace: Workspace = Depends(require_workspace_admin),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> list[MemoryChunkDTO]:
    if owner_user_id is not None:
        try:
            assert_member_in_workspace(db, workspace.id, owner_user_id)
        except AuthServiceError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    rows = list_chunks(
        db,
        workspace_id=workspace.id,
        owner_user_id=owner_user_id,
        source_provider=source_provider,
        limit=limit,
    )
    return [
        MemoryChunkDTO(
            id=row.id,
            source_provider=row.source_provider,
            external_source_id=row.external_source_id,
            external_container_id=row.external_container_id,
            external_item_id=row.external_item_id,
            chunk_index=row.chunk_index,
            content=row.content,
            metadata_json=dict(row.metadata_json or {}),
            created_at=row.created_at,
        )
        for row in rows
    ]
