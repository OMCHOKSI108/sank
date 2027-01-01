"""Thin HTTP router for persisted chat threads, drafts, feedback, metrics, and live events."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.exceptions import AuthServiceError
from app.db.models.user import User
from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.schemas.chat import (
    ChatActionDraftDTO,
    ChatFeedbackDTO,
    ChatFeedbackRequest,
    ChatMetricsDTO,
    ChatThreadDetailDTO,
    ChatThreadSummaryDTO,
    CreateThreadRequest,
    UpdateDraftRequest,
)
from app.schemas.user import MessageResponse
from app.services import chat_draft_service, chat_service
from app.services.chat_events import subscribe_chat_events

router = APIRouter(prefix="/chat", tags=["chat"])


def _http_err(exc: AuthServiceError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=exc.message)


@router.get("/threads", response_model=list[ChatThreadSummaryDTO])
def list_threads(
    origin: str = Query(default="all", pattern="^(all|web|in_app)$"),
    q: str = Query(default="", max_length=200),
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> list[ChatThreadSummaryDTO]:
    try:
        return chat_service.list_threads(db, current_user, origin_filter=origin, q=q)
    except AuthServiceError as exc:
        raise _http_err(exc) from exc


@router.post("/threads", response_model=ChatThreadSummaryDTO, status_code=201)
def create_thread(
    body: CreateThreadRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> ChatThreadSummaryDTO:
    try:
        return chat_service.create_thread(db, current_user, title=body.title, origin=body.origin)
    except AuthServiceError as exc:
        raise _http_err(exc) from exc


@router.get("/threads/{thread_id}", response_model=ChatThreadDetailDTO)
def get_thread(
    thread_id: UUID,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> ChatThreadDetailDTO:
    try:
        return chat_service.get_thread_detail(db, current_user, thread_id)
    except AuthServiceError as exc:
        raise _http_err(exc) from exc


@router.delete("/threads/{thread_id}", response_model=MessageResponse)
def delete_thread(
    thread_id: UUID,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> MessageResponse:
    try:
        chat_service.delete_thread(db, current_user, thread_id)
    except AuthServiceError as exc:
        raise _http_err(exc) from exc
    return MessageResponse(message="Chat thread deleted.")


@router.get("/drafts", response_model=list[ChatActionDraftDTO])
def list_pending_drafts(
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> list[ChatActionDraftDTO]:
    try:
        return chat_draft_service.list_pending_drafts(db, current_user)
    except AuthServiceError as exc:
        raise _http_err(exc) from exc


@router.patch("/drafts/{draft_id}", response_model=ChatActionDraftDTO)
def edit_draft(
    draft_id: UUID,
    body: UpdateDraftRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> ChatActionDraftDTO:
    try:
        return chat_draft_service.update_draft(db, current_user, draft_id, body)
    except AuthServiceError as exc:
        raise _http_err(exc) from exc


@router.post("/drafts/{draft_id}/post", response_model=ChatActionDraftDTO)
async def post_draft(
    draft_id: UUID,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> ChatActionDraftDTO:
    try:
        return await chat_draft_service.post_draft(db, current_user, draft_id)
    except AuthServiceError as exc:
        raise _http_err(exc) from exc


@router.post("/drafts/{draft_id}/discard", response_model=ChatActionDraftDTO)
def discard_draft(
    draft_id: UUID,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> ChatActionDraftDTO:
    try:
        return chat_draft_service.discard_draft(db, current_user, draft_id)
    except AuthServiceError as exc:
        raise _http_err(exc) from exc


@router.put("/messages/{message_id}/feedback", response_model=ChatFeedbackDTO)
def submit_feedback(
    message_id: UUID,
    body: ChatFeedbackRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> ChatFeedbackDTO:
    try:
        return chat_draft_service.save_feedback(db, current_user, message_id, body)
    except AuthServiceError as exc:
        raise _http_err(exc) from exc


@router.get("/metrics", response_model=ChatMetricsDTO)
def get_metrics(
    current_user: User = Depends(get_current_user),  # noqa: B008
    db: Session = Depends(get_db),  # noqa: B008
) -> ChatMetricsDTO:
    try:
        return chat_draft_service.get_chat_metrics(db, current_user)
    except AuthServiceError as exc:
        raise _http_err(exc) from exc


@router.get("/events")
async def stream_chat_events(
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> StreamingResponse:
    if current_user.workspace_id is None:
        raise HTTPException(status_code=409, detail="Workspace setup is incomplete.")
    return StreamingResponse(
        subscribe_chat_events(current_user.workspace_id, current_user.id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"},
    )
