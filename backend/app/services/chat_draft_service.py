"""Service layer for idempotent action drafts, feedback storage, and chat metrics."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.exceptions import AuthServiceError
from app.db.models.chat import ChatActionDraft, ChatFeedback, ChatMessage
from app.db.models.user import User
from app.schemas.chat import (
    ChatActionDraftDTO,
    ChatFeedbackDTO,
    ChatFeedbackRequest,
    ChatMetricsDTO,
    UpdateDraftRequest,
)
from app.services.chat_events import publish_chat_event
from app.services.chat_service import draft_dto, require_ws, sync_thread_pending
from app.services.integrations.slack_bot import SlackMessage, send_message


def _fix_hint_for_error(status: int, message: str) -> str:
    low = message.lower()
    if "not_in_channel" in low or "invite" in low or "channel id" in low:
        return "Invite the Sank bot to that Slack channel and verify the channel ID (starts with C or G)."
    if status == 403 or "reconnect" in low or "permission" in low:
        return "Open Integrations, reconnect Slack with chat:write permission, then try posting again."
    if status == 429 or "rate limit" in low:
        return "Slack rate limit hit. Wait a few seconds and retry."
    return "Verify Slack channel access and try again."


def _owned_draft(db: Session, user: User, draft_id: UUID) -> ChatActionDraft:
    ws_id = require_ws(user)
    row = db.get(ChatActionDraft, draft_id)
    if row is None or row.workspace_id != ws_id or row.owner_user_id != user.id:
        raise AuthServiceError("Draft not found.", 404)
    return row


def list_pending_drafts(db: Session, user: User) -> list[ChatActionDraftDTO]:
    ws_id = require_ws(user)
    rows = db.scalars(
        select(ChatActionDraft).where(
            ChatActionDraft.workspace_id == ws_id,
            ChatActionDraft.owner_user_id == user.id,
            ChatActionDraft.status == "draft",
        ).order_by(ChatActionDraft.created_at.desc()).limit(50)
    ).all()
    return [draft_dto(r) for r in rows]


def update_draft(
    db: Session, user: User, draft_id: UUID, body: UpdateDraftRequest
) -> ChatActionDraftDTO:
    row = _owned_draft(db, user, draft_id)
    if row.status == "posted":
        raise AuthServiceError("This draft has already been posted and cannot be edited.", 409)
    if body.destination is not None:
        row.destination = body.destination.strip()
    if body.payload_text is not None:
        row.payload_text = body.payload_text.strip()
    row.error_message = None
    row.error_fix_hint = None
    if row.status == "failed":
        row.status = "draft"
    sync_thread_pending(db, row.thread_id)
    db.commit()
    db.refresh(row)
    publish_chat_event(row.workspace_id, user.id, "draft_updated", {"draft_id": str(row.id), "status": row.status})
    return draft_dto(row)


def discard_draft(db: Session, user: User, draft_id: UUID) -> ChatActionDraftDTO:
    row = _owned_draft(db, user, draft_id)
    if row.status == "posted":
        raise AuthServiceError("Already posted messages cannot be discarded.", 409)
    row.status = "discarded"
    sync_thread_pending(db, row.thread_id)
    db.commit()
    db.refresh(row)
    publish_chat_event(row.workspace_id, user.id, "draft_updated", {"draft_id": str(row.id), "status": row.status})
    return draft_dto(row)


async def post_draft(db: Session, user: User, draft_id: UUID) -> ChatActionDraftDTO:
    """Post a draft exactly once; returns existing receipt if already posted."""
    row = _owned_draft(db, user, draft_id)
    if row.status == "posted":
        return draft_dto(row)
    if row.status == "sending":
        raise AuthServiceError("This message is already being posted.", 409)
    if row.status == "discarded":
        raise AuthServiceError("Discarded drafts cannot be posted.", 409)
    # Atomic compare-and-swap prevents duplicate posts even under concurrent requests.
    claim = db.execute(
        update(ChatActionDraft)
        .where(
            ChatActionDraft.id == row.id,
            ChatActionDraft.status.in_(("draft", "failed")),
        )
        .values(status="sending", error_message=None, error_fix_hint=None)
    )
    db.commit()
    if claim.rowcount == 0:
        db.refresh(row)
        if row.status == "posted":
            return draft_dto(row)
        if row.status == "sending":
            raise AuthServiceError("This message is already being posted.", 409)
        raise AuthServiceError("Discarded drafts cannot be posted.", 409)
    db.refresh(row)
    try:
        if row.provider != "slack":
            raise AuthServiceError(f"Direct posting for {row.provider.replace('_', ' ').title()} is not enabled yet.", 501)
        try:
            payload = SlackMessage(channel=row.destination, text=row.payload_text)
        except ValidationError as exc:
            raise AuthServiceError("Enter a valid Slack channel ID (starts with C or G) and message text.", 400) from exc
        permalink = await send_message(db, user, payload)
        row.status = "posted"
        row.external_url = permalink
        row.posted_at = datetime.now(UTC)
    except AuthServiceError as exc:
        row.status = "failed"
        row.error_message = exc.message
        row.error_fix_hint = _fix_hint_for_error(exc.status_code, exc.message)
    sync_thread_pending(db, row.thread_id)
    db.commit()
    db.refresh(row)
    publish_chat_event(row.workspace_id, user.id, "draft_updated", {"draft_id": str(row.id), "status": row.status})
    return draft_dto(row)


def save_feedback(
    db: Session, user: User, message_id: UUID, body: ChatFeedbackRequest
) -> ChatFeedbackDTO:
    ws_id = require_ws(user)
    msg = db.get(ChatMessage, message_id)
    if msg is None or msg.workspace_id != ws_id or msg.owner_user_id != user.id:
        raise AuthServiceError("Message not found.", 404)
    row = db.scalar(
        select(ChatFeedback).where(ChatFeedback.message_id == message_id, ChatFeedback.owner_user_id == user.id)
    )
    if row is None:
        row = ChatFeedback(
            message_id=message_id, workspace_id=ws_id, owner_user_id=user.id,
            rating=body.rating, reasons_json=list(body.reasons), note=body.note,
        )
        db.add(row)
    else:
        row.rating = body.rating
        row.reasons_json = list(body.reasons)
        row.note = body.note
    db.commit()
    return ChatFeedbackDTO(rating=row.rating, reasons=list(row.reasons_json or []), note=row.note)  # type: ignore[arg-type]


def get_chat_metrics(db: Session, user: User) -> ChatMetricsDTO:
    ws_id = require_ws(user)
    base = (ChatMessage.workspace_id == ws_id, ChatMessage.owner_user_id == user.id, ChatMessage.role == "assistant")
    total_answers = db.scalar(select(func.count()).select_from(ChatMessage).where(*base)) or 0
    retry_count = db.scalar(select(func.count()).select_from(ChatMessage).where(*base, ChatMessage.is_retry.is_(True))) or 0
    avg_ttft = db.scalar(select(func.avg(ChatMessage.ttft_ms)).where(*base, ChatMessage.ttft_ms.is_not(None)))
    fb_base = (ChatFeedback.workspace_id == ws_id, ChatFeedback.owner_user_id == user.id)
    up_count = db.scalar(select(func.count()).select_from(ChatFeedback).where(*fb_base, ChatFeedback.rating == "up")) or 0
    down_count = db.scalar(select(func.count()).select_from(ChatFeedback).where(*fb_base, ChatFeedback.rating == "down")) or 0
    dr_base = (ChatActionDraft.workspace_id == ws_id, ChatActionDraft.owner_user_id == user.id)
    failed_posts = db.scalar(select(func.count()).select_from(ChatActionDraft).where(*dr_base, ChatActionDraft.status == "failed")) or 0
    pending = db.scalar(select(func.count()).select_from(ChatActionDraft).where(*dr_base, ChatActionDraft.status == "draft")) or 0
    total_fb = up_count + down_count
    return ChatMetricsDTO(
        total_answers=total_answers, total_feedback=total_fb,
        thumbs_up_count=up_count, thumbs_down_count=down_count,
        thumbs_up_rate=round(up_count / total_fb, 4) if total_fb else None,
        retry_count=retry_count,
        retry_rate=round(retry_count / total_answers, 4) if total_answers else None,
        avg_ttft_ms=round(float(avg_ttft), 1) if avg_ttft is not None else None,
        failed_posts=failed_posts, pending_approvals=pending,
    )
