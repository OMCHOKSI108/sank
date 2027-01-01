"""Tests for the SSE streaming RAG endpoint and typed events."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.models.source_definition import SourceDefinition
from app.db.models.user_integration import UserIntegration
from app.rag import RAGChunk
from app.rag.prompts_v2 import last_calc_events
from tests.helpers import auth_header, create_user, create_workspace_for_user


def _parse_sse(raw: str) -> list[tuple[str, dict[str, object]]]:
    events: list[tuple[str, dict[str, object]]] = []
    for frame in raw.split("\n\n"):
        if not frame.strip():
            continue
        ev = "message"
        data_lines: list[str] = []
        for line in frame.splitlines():
            if line.startswith("event:"):
                ev = line[6:].strip()
            elif line.startswith("data:"):
                data_lines.append(line[5:].strip())
        if data_lines:
            events.append((ev, json.loads("\n".join(data_lines))))
    return events


def test_memory_stream_emits_typed_events_and_action_proposal(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    user = create_user(db, email="sse@example.com", username="sseuser")
    ws = create_workspace_for_user(db, user, role="admin", slug="sse-ws")
    for p in ("slack", "notion"):
        db.add(
            SourceDefinition(
                provider=p,
                display_name=p.title(),
                description=f"{p} data",
                routing_keywords=[p],
                supports_indexed_memory=True,
                supports_live_fetch=True,
                is_enabled=True,
            )
        )
        db.add(
            UserIntegration(
                workspace_id=ws.id,
                user_id=user.id,
                provider=p,
                provider_account_id=f"acc-{p}",
                access_token_encrypted="enc",
                status="connected",
            )
        )
    db.commit()

    async def fake_route(question: str, sources: list[object]) -> object:
        from app.services.memory.schemas import RouterDecision, SourceSelection

        return RouterDecision(
            needs_sources=True,
            selected=[
                SourceSelection(provider="slack", mode="live", search_query="launch", reason="slack")
            ],
        )

    async def fake_fetch(db_: Session, **kw: object) -> tuple[object, list[RAGChunk]]:
        from app.services.memory.schemas import SourceTrace

        return (
            SourceTrace(provider="slack", mode="live", live_hits=1),
            [
                RAGChunk(
                    provider="slack",
                    external_item_id="C1:123",
                    origin="live",
                    content="Launch revenue grew to 1463.2 after 18% uplift.",
                    metadata={"title": "#engineering", "url": "https://slack.com/msg/123", "author": "om"},
                )
            ],
        )

    async def fake_synth(question: str, chunks: list[RAGChunk]) -> object:
        from app.rag.protocols import RAGQueryResult

        bucket = last_calc_events.get()
        if bucket is not None:
            bucket.append({"expression": "1240 * 1.18", "result": "1463.2", "ok": True})
        return RAGQueryResult(
            answer="Revenue is 1463.2 [1].",
            chunks=chunks,
        )

    monkeypatch.setattr("app.services.memory.stream_service.route_sources", fake_route)
    monkeypatch.setattr("app.services.memory.stream_service._fetch_selected", fake_fetch)
    monkeypatch.setattr("app.rag.rag_pipeline.synthesize", fake_synth)

    resp = client.post(
        "/api/v1/memory/query/stream",
        headers=auth_header(user),
        json={"question": "Draft a Slack post in C0123456789 about launch revenue", "providers": ["slack"]},
    )
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/event-stream")

    events = _parse_sse(resp.text)
    names = [name for name, _ in events]
    assert "route" in names
    assert "retrieve" in names
    assert "calc" in names
    assert "token" in names
    assert "citations" in names
    assert "action_proposal" in names
    assert names[-1] == "done"

    cite_payload = next(data for name, data in events if name == "citations")
    first_cite = cite_payload["items"][0]  # type: ignore[index]
    assert first_cite["title"] == "#engineering"
    assert first_cite["url"] == "https://slack.com/msg/123"
    assert first_cite["author"] == "om"

    action_payload = next(data for name, data in events if name == "action_proposal")
    assert action_payload["provider"] == "slack"
    assert action_payload["destination"] == "C0123456789"
