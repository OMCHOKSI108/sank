"""SSE streaming endpoint for unified cross-platform RAG chat."""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.v1.memories import _is_privileged_for_workspace, _require_workspace_id
from app.core.exceptions import AuthServiceError
from app.db.models.user import User
from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.services.memory.schemas import MemoryQueryRequest
from app.services.memory.source_repository import assert_member_in_workspace
from app.services.memory.stream_service import stream_query

router = APIRouter(prefix="/memory", tags=["memory"])


@router.post("/query/stream")
async def stream_context_memory(
    body: MemoryQueryRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> StreamingResponse:
    ws_id = _require_workspace_id(current_user)
    target_user_id = body.owner_user_id or current_user.id
    if target_user_id != current_user.id:
        if not _is_privileged_for_workspace(db, current_user):
            raise HTTPException(
                status_code=403,
                detail="Not authorized to query another member's memory.",
            )
        try:
            assert_member_in_workspace(db, ws_id, target_user_id)
        except AuthServiceError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    generator = stream_query(
        db,
        workspace_id=ws_id,
        owner_user_id=target_user_id,
        question=body.question,
        top_k=body.top_k,
        providers=body.providers,
        thread_id=body.thread_id,
        client_request_id=body.client_request_id,
        is_retry=body.is_retry,
    )
    return StreamingResponse(
        generator,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
