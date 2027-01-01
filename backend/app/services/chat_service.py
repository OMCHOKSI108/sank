"""RBAC-scoped service for chat threads, messages, and shared-channel privacy guards."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthServiceError
from app.db.models.chat import ChatActionDraft, ChatFeedback, ChatMessage, ChatThread
from app.db.models.user import User
from app.schemas.chat import (
    ChatActionDraftDTO,
    ChatFeedbackDTO,
    ChatMessageDTO,
    ChatThreadDetailDTO,
    ChatThreadSummaryDTO,
)
from app.services.chat_events import publish_chat_event

_PRIVATE_SOURCES = frozenset({"google_workspace", "google_chat", "notion", "clickup", "discord"})


def compute_privacy_warning(target_provider: str, source_providers: list[str]) -> str | None:
    """Flag drafts destined for a shared channel that cite other/private sources."""
    if target_provider != "slack":
        return None
    cross = sorted({p for p in source_providers if p != "slack" and p in _PRIVATE_SOURCES})
    if not cross:
        return None
    names = ", ".join(p.replace("_", " ").title() for p in cross)
    return (
        f"Uses content from {names}. Review before posting to a shared Slack channel "
        "so members only see information they are allowed to access."
    )


def draft_dto(row: ChatActionDraft) -> ChatActionDraftDTO:
    return ChatActionDraftDTO(
        id=row.id, thread_id=row.thread_id, message_id=row.message_id,
        provider=row.provider, action_type=row.action_type, action_label=row.action_label,
        destination=row.destination, payload_text=row.payload_text, posting_as=row.posting_as,
        source_providers=list(row.source_providers_json or []), privacy_warning=row.privacy_warning,
        idempotency_key=row.idempotency_key, status=row.status,  # type: ignore[arg-type]
        external_url=row.external_url, error_message=row.error_message,
        error_fix_hint=row.error_fix_hint, posted_at=row.posted_at, created_at=row.created_at,
    )


def require_ws(user: User) -> UUID:
    if user.workspace_id is None:
        raise AuthServiceError("Complete workspace setup before using chat.", 409)
    return user.workspace_id


def owned_thread(db: Session, user: User, thread_id: UUID) -> ChatThread:
    ws_id = require_ws(user)
    row = db.get(ChatThread, thread_id)
    if row is None or row.workspace_id != ws_id or row.owner_user_id != user.id:
        raise AuthServiceError("Chat thread not found.", 404)
    return row


def sync_thread_pending(db: Session, thread_id: UUID) -> None:
    count = db.scalar(
        select(func.count()).select_from(ChatActionDraft)
        .where(ChatActionDraft.thread_id == thread_id, ChatActionDraft.status == "draft")
    ) or 0
    thread = db.get(ChatThread, thread_id)
    if thread is not None:
        thread.has_pending_action = count > 0


def list_threads(
    db: Session, user: User, *, origin_filter: str = "all", q: str = ""
) -> list[ChatThreadSummaryDTO]:
    ws_id = require_ws(user)
    stmt = select(ChatThread).where(
        ChatThread.workspace_id == ws_id, ChatThread.owner_user_id == user.id
    )
    if origin_filter == "web":
        stmt = stmt.where(ChatThread.origin == "web")
    elif origin_filter == "in_app":
        stmt = stmt.where(ChatThread.origin != "web")
    term = q.strip()
    if term:
        like = f"%{term}%"
        msg_match = select(ChatMessage.thread_id).where(
            ChatMessage.workspace_id == ws_id, ChatMessage.owner_user_id == user.id,
            ChatMessage.content.ilike(like),
        )
        stmt = stmt.where(or_(ChatThread.title.ilike(like), ChatThread.id.in_(msg_match)))
    rows = db.scalars(stmt.order_by(ChatThread.updated_at.desc()).limit(100)).all()
    return [
        ChatThreadSummaryDTO(
            id=r.id, title=r.title, origin=r.origin,  # type: ignore[arg-type]
            has_pending_action=r.has_pending_action, updated_at=r.updated_at, created_at=r.created_at,
        )
        for r in rows
    ]


def create_thread(
    db: Session, user: User, *, title: str = "New chat", origin: str = "web"
) -> ChatThreadSummaryDTO:
    ws_id = require_ws(user)
    row = ChatThread(workspace_id=ws_id, owner_user_id=user.id, title=title[:200], origin=origin)
    db.add(row)
    db.commit()
    db.refresh(row)
    publish_chat_event(ws_id, user.id, "thread_updated", {"thread_id": str(row.id), "origin": row.origin})
    return ChatThreadSummaryDTO(
        id=row.id, title=row.title, origin=row.origin,  # type: ignore[arg-type]
        has_pending_action=False, updated_at=row.updated_at, created_at=row.created_at,
    )


def get_thread_detail(db: Session, user: User, thread_id: UUID) -> ChatThreadDetailDTO:
    thread = owned_thread(db, user, thread_id)
    msgs = db.scalars(
        select(ChatMessage).where(ChatMessage.thread_id == thread.id)
        .order_by(ChatMessage.created_at.asc())
    ).all()
    msg_ids = [m.id for m in msgs]
    fb_map: dict[UUID, ChatFeedbackDTO] = {}
    draft_map: dict[UUID, list[ChatActionDraftDTO]] = {}
    if msg_ids:
        for fb in db.scalars(
            select(ChatFeedback).where(
                ChatFeedback.message_id.in_(msg_ids), ChatFeedback.owner_user_id == user.id
            )
        ).all():
            fb_map[fb.message_id] = ChatFeedbackDTO(
                rating=fb.rating, reasons=list(fb.reasons_json or []), note=fb.note  # type: ignore[arg-type]
            )
    for dr in db.scalars(
        select(ChatActionDraft).where(ChatActionDraft.thread_id == thread.id)
        .order_by(ChatActionDraft.created_at.asc())
    ).all():
        if dr.message_id:
            draft_map.setdefault(dr.message_id, []).append(draft_dto(dr))
    return ChatThreadDetailDTO(
        id=thread.id, title=thread.title, origin=thread.origin,  # type: ignore[arg-type]
        has_pending_action=thread.has_pending_action, updated_at=thread.updated_at, created_at=thread.created_at,
        messages=[
            ChatMessageDTO(
                id=m.id, thread_id=m.thread_id, client_request_id=m.client_request_id,
                role=m.role, content=m.content, status=m.status,  # type: ignore[arg-type]
                ttft_ms=m.ttft_ms, elapsed_ms=m.elapsed_ms, is_retry=m.is_retry,
                insufficient_evidence=m.insufficient_evidence, meta=dict(m.meta_json or {}),
                feedback=fb_map.get(m.id), drafts=draft_map.get(m.id, []), created_at=m.created_at,
            )
            for m in msgs
        ],
    )


def delete_thread(db: Session, user: User, thread_id: UUID) -> None:
    thread = owned_thread(db, user, thread_id)
    ws_id = thread.workspace_id
    db.delete(thread)
    db.commit()
    publish_chat_event(ws_id, user.id, "thread_deleted", {"thread_id": str(thread_id)})
