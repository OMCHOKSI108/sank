"""Tests for persisted chat threads, idempotent drafts, privacy guard, feedback, and RBAC."""

from __future__ import annotations

import json
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.exceptions import AuthServiceError
from app.db.models.chat import ChatActionDraft, ChatMessage, ChatThread
from app.db.models.source_definition import SourceDefinition
from app.db.models.user_integration import UserIntegration
from app.db.models.workspace_member import WorkspaceMember
from app.rag import RAGChunk
from tests.helpers import auth_header, create_user, create_workspace_for_user


def _parse_sse(raw: str) -> list[tuple[str, dict[str, object]]]:
    events: list[tuple[str, dict[str, object]]] = []
    for frame in raw.split("\n\n"):
        if not frame.strip():
            continue
        ev, lines = "message", []
        for line in frame.splitlines():
            if line.startswith("event:"):
                ev = line[6:].strip()
            elif line.startswith("data:"):
                lines.append(line[5:].strip())
        if lines:
            events.append((ev, json.loads("\n".join(lines))))
    return events


def _seed_user_sources(db: Session, ws_id: object, user_id: object, providers: tuple[str, ...]) -> None:
    for p in providers:
        if db.query(SourceDefinition).filter_by(provider=p).first() is None:
            db.add(SourceDefinition(
                provider=p, display_name=p.title(), description=f"{p} docs",
                routing_keywords=[p], supports_indexed_memory=True, supports_live_fetch=True, is_enabled=True,
            ))
        db.add(UserIntegration(
            workspace_id=ws_id, user_id=user_id, provider=p,
            provider_account_id=f"acc-{p}", access_token_encrypted="enc", status="connected",
        ))
    db.flush()


def test_stream_dedupe_privacy_warning_and_rbac(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    user_a = create_user(db, email="ca@example.com", username="chata")
    ws_a = create_workspace_for_user(db, user_a, role="admin", slug="chat-a")
    user_b = create_user(db, email="cb@example.com", username="chatb")
    user_b.workspace_id = ws_a.id
    db.add(WorkspaceMember(workspace_id=ws_a.id, user_id=user_b.id, role="team_member"))
    _seed_user_sources(db, ws_a.id, user_a.id, ("slack", "notion"))
    db.commit()

    calls = {"synth": 0}

    async def fake_route(q: str, sources: list[object]) -> object:
        from app.services.memory.schemas import RouterDecision, SourceSelection
        return RouterDecision(needs_sources=True, selected=[
            SourceSelection(provider="notion", mode="live", search_query="q1", reason="doc")
        ])

    async def fake_fetch(db_: Session, **kw: object) -> tuple[object, list[RAGChunk]]:
        from app.services.memory.schemas import SourceTrace
        return SourceTrace(provider="notion", mode="live", live_hits=1), [
            RAGChunk(provider="notion", external_item_id="pg-1", origin="live", content="Secret roadmap", metadata={"title": "Q1"})
        ]

    async def fake_synth(q: str, chunks: list[RAGChunk]) -> object:
        from app.rag.protocols import RAGQueryResult
        calls["synth"] += 1
        return RAGQueryResult(answer="Roadmap is ready [1].", chunks=chunks)

    monkeypatch.setattr("app.services.memory.stream_service.route_sources", fake_route)
    monkeypatch.setattr("app.services.memory.stream_service._fetch_selected", fake_fetch)
    monkeypatch.setattr("app.rag.rag_pipeline.synthesize", fake_synth)

    payload = {"question": "Draft a Slack post in C0123456789 from Notion roadmap", "client_request_id": "req-dedupe-1"}
    r1 = client.post("/api/v1/memory/query/stream", headers=auth_header(user_a), json=payload)
    assert r1.status_code == 200
    evs1 = _parse_sse(r1.text)
    init = next(d for n, d in evs1 if n == "init")
    tid = str(init["thread_id"])
    draft = next(d for n, d in evs1 if n == "action_proposal")
    assert "Notion" in str(draft["privacy_warning"])

    # Reconnect with same client_request_id must NOT re-run synth or duplicate text.
    r2 = client.post("/api/v1/memory/query/stream", headers=auth_header(user_a), json={**payload, "thread_id": tid})
    assert r2.status_code == 200 and calls["synth"] == 1
    assert db.query(ChatMessage).filter_by(thread_id=UUID(tid)).count() == 2

    # Another user in the same workspace cannot read, edit, post, or rate User A's chat.
    assert client.get(f"/api/v1/chat/threads/{tid}", headers=auth_header(user_b)).status_code == 404
    assert client.get("/api/v1/chat/drafts", headers=auth_header(user_b)).json() == []
    assert client.post(f"/api/v1/chat/drafts/{draft['id']}/post", headers=auth_header(user_b)).status_code == 404
    assert client.put(
        f"/api/v1/chat/messages/{init['message_id']}/feedback", headers=auth_header(user_b), json={"rating": "up"}
    ).status_code == 404


def test_draft_edit_idempotent_post_failure_feedback_and_metrics(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    user = create_user(db, email="cm@example.com", username="chatm")
    ws = create_workspace_for_user(db, user, role="admin", slug="chat-m")
    thread = ChatThread(workspace_id=ws.id, owner_user_id=user.id, title="Launch", origin="web")
    db.add(thread); db.flush()
    msg = ChatMessage(
        thread_id=thread.id, workspace_id=ws.id, owner_user_id=user.id,
        role="assistant", content="Launch ready", status="done", ttft_ms=420, is_retry=True,
    )
    db.add(msg); db.flush()
    draft = ChatActionDraft(
        thread_id=thread.id, message_id=msg.id, workspace_id=ws.id, owner_user_id=user.id,
        provider="slack", action_label="Slack · Post message", destination="C0123456789",
        payload_text="Hello team", idempotency_key="idem-1", status="draft",
    )
    db.add(draft)
    failed = ChatActionDraft(
        thread_id=thread.id, message_id=msg.id, workspace_id=ws.id, owner_user_id=user.id,
        provider="slack", action_label="Slack · Post message", destination="C0999999999",
        payload_text="Fail test", idempotency_key="idem-2", status="draft",
    )
    db.add(failed); db.commit()

    sent_calls = {"n": 0}

    async def fake_send(db_: Session, u: object, body: object) -> str | None:
        sent_calls["n"] += 1
        if getattr(body, "channel", "") == "C0999999999":
            raise AuthServiceError("not_in_channel", 400)
        return "https://slack.com/archives/C0123456789/p123"

    monkeypatch.setattr("app.services.chat_draft_service.send_message", fake_send)

    # Edit then post twice -> Slack called ONLY ONCE.
    assert client.patch(
        f"/api/v1/chat/drafts/{draft.id}", headers=auth_header(user), json={"payload_text": "Edited hello"}
    ).status_code == 200
    p1 = client.post(f"/api/v1/chat/drafts/{draft.id}/post", headers=auth_header(user)).json()
    p2 = client.post(f"/api/v1/chat/drafts/{draft.id}/post", headers=auth_header(user)).json()
    assert p1["status"] == "posted" and p2["status"] == "posted"
    assert p1["external_url"] == "https://slack.com/archives/C0123456789/p123"
    assert sent_calls["n"] == 1

    # Failed post records fix hint & increments metric.
    pf = client.post(f"/api/v1/chat/drafts/{failed.id}/post", headers=auth_header(user)).json()
    assert pf["status"] == "failed" and "Invite the Sank bot" in pf["error_fix_hint"]

    # Feedback + metrics.
    fb = client.put(
        f"/api/v1/chat/messages/{msg.id}/feedback", headers=auth_header(user),
        json={"rating": "down", "reasons": ["outdated", "too_slow"]},
    )
    assert fb.status_code == 200 and fb.json()["reasons"] == ["outdated", "too_slow"]
    metrics = client.get("/api/v1/chat/metrics", headers=auth_header(user)).json()
    assert metrics["thumbs_up_rate"] == 0.0
    assert metrics["retry_rate"] == 1.0
    assert metrics["avg_ttft_ms"] == 420.0
    assert metrics["failed_posts"] == 1
