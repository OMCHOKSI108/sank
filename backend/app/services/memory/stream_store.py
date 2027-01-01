"""Persistence, dedupe, and draft helpers for SSE streaming RAG turns."""

from __future__ import annotations

import re
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.chat import ChatActionDraft, ChatMessage, ChatThread
from app.services.chat_events import publish_chat_event
from app.services.chat_service import compute_privacy_warning, draft_dto, sync_thread_pending

_SLACK_WRITE_RE = re.compile(
    r"\b(post|send|message|reply|announce|notify|draft)\b.*\bslack\b|\bslack\b.*\b(post|send|message|reply)\b",
    re.IGNORECASE,
)
_CHANNEL_ID_RE = re.compile(r"\b([CG][A-Z0-9]{8,15})\b")
_ALL_PROVIDERS = ("slack", "discord", "google_chat", "google_workspace", "notion", "clickup")
INSUFFICIENT_MARKERS = ("do not contain", "no matching context", "could not verify", "no connected sources")


def insufficient_suggestions(active_providers: set[str]) -> list[str]:
    missing = [p.replace("_", " ").title() for p in _ALL_PROVIDERS if p not in active_providers][:2]
    tips = [f"Connect {m} in Integrations to expand searchable context." for m in missing]
    tips.append("Try rephrasing with exact project names, channel names, or click Sync on a source.")
    return tips


def ensure_turn(
    db: Session,
    ws_id: UUID,
    owner_id: UUID,
    thread_id: UUID | None,
    req_id: str,
    question: str,
    is_retry: bool,
) -> tuple[ChatThread, ChatMessage, ChatMessage]:
    thread = db.get(ChatThread, thread_id) if thread_id else None
    if thread is None or thread.workspace_id != ws_id or thread.owner_user_id != owner_id:
        title = re.sub(r"\s+", " ", question).strip()[:46] or "New chat"
        thread = ChatThread(workspace_id=ws_id, owner_user_id=owner_id, title=title, origin="web")
        db.add(thread)
        db.flush()
    user_msg = db.scalar(
        select(ChatMessage).where(
            ChatMessage.thread_id == thread.id,
            ChatMessage.client_request_id == req_id,
            ChatMessage.role == "user",
        )
    )
    if user_msg is None:
        user_msg = ChatMessage(
            thread_id=thread.id, workspace_id=ws_id, owner_user_id=owner_id,
            client_request_id=req_id, role="user", content=question, status="done",
        )
        db.add(user_msg)
    asst_msg = db.scalar(
        select(ChatMessage).where(
            ChatMessage.thread_id == thread.id,
            ChatMessage.client_request_id == req_id,
            ChatMessage.role == "assistant",
        )
    )
    if asst_msg is None:
        asst_msg = ChatMessage(
            thread_id=thread.id, workspace_id=ws_id, owner_user_id=owner_id,
            client_request_id=req_id, role="assistant", content="", status="streaming", is_retry=is_retry,
        )
        db.add(asst_msg)
    db.commit()
    db.refresh(thread)
    db.refresh(user_msg)
    db.refresh(asst_msg)
    return thread, user_msg, asst_msg


def persist_slack_draft(
    db: Session,
    thread: ChatThread,
    msg: ChatMessage,
    question: str,
    answer: str,
    active_set: set[str],
    cited_providers: list[str],
    req_id: str,
) -> dict[str, Any] | None:
    if "slack" not in active_set or not _SLACK_WRITE_RE.search(question):
        return None
    idem_key = f"slack:{thread.id}:{req_id}"
    existing = db.scalar(select(ChatActionDraft).where(ChatActionDraft.idempotency_key == idem_key))
    if existing is not None:
        return draft_dto(existing).model_dump(mode="json")
    ch = _CHANNEL_ID_RE.search(question)
    body = answer.strip()
    if not body or any(m in body.lower() for m in INSUFFICIENT_MARKERS):
        body = re.sub(r"\s+", " ", question).strip()
    warning = compute_privacy_warning("slack", cited_providers)
    row = ChatActionDraft(
        thread_id=thread.id, message_id=msg.id, workspace_id=thread.workspace_id,
        owner_user_id=thread.owner_user_id, provider="slack", action_type="post_message",
        action_label="Slack · Post message", destination=ch.group(1) if ch else "",
        payload_text=re.sub(r"\s*\[source=[^\]]+\]", "", body)[:3000], posting_as="Sank Bot",
        source_providers_json=sorted(set(cited_providers)), privacy_warning=warning,
        idempotency_key=idem_key, status="draft",
    )
    db.add(row)
    db.flush()
    sync_thread_pending(db, thread.id)
    db.commit()
    db.refresh(row)
    publish_chat_event(
        thread.workspace_id, thread.owner_user_id, "draft_updated", {"draft_id": str(row.id), "status": "draft"}
    )
    return draft_dto(row).model_dump(mode="json")
