"""SSE streaming orchestrator with persistence, dedupe, TTFT, and privacy checks."""

from __future__ import annotations

import asyncio
import json
import time
from collections.abc import AsyncIterator
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from app.rag import rag_pipeline
from app.rag.hybrid_search import balanced_evidence
from app.rag.prompts_v2 import last_calc_events
from app.services.chat_events import publish_chat_event
from app.services.memory.constants import DEFAULT_TOP_K
from app.services.memory.query_service import _fetch_selected, build_citation_dto
from app.services.memory.source_repository import get_active_sources
from app.services.memory.source_router import route_sources
from app.services.memory.stream_store import (
    INSUFFICIENT_MARKERS,
    ensure_turn,
    insufficient_suggestions,
    persist_slack_draft,
)


def _sse(seq: int, event: str, payload: dict[str, Any]) -> str:
    return f"id: {seq}\nevent: {event}\ndata: {json.dumps(payload, default=str)}\n\n"


def _chunk_tokens(text: str) -> list[str]:
    words = text.split(" ")
    if len(words) <= 1:
        return [text] if text else []
    out = [" ".join(words[i : i + 3]) + (" " if i + 3 < len(words) else "") for i in range(0, len(words), 3)]
    return out if len(out) <= 120 else [text[i : i + 18] for i in range(0, len(text), 18)]


def _needs_reconnect(err: str | None) -> bool:
    low = (err or "").lower()
    return any(t in low for t in ("401", "403", "expired", "reconnect", "revoked", "permission"))


async def stream_query(
    db: Session,
    *,
    workspace_id: UUID,
    owner_user_id: UUID,
    question: str,
    top_k: int = DEFAULT_TOP_K,
    providers: list[str] | None = None,
    thread_id: UUID | None = None,
    client_request_id: str | None = None,
    is_retry: bool = False,
) -> AsyncIterator[str]:
    started = time.perf_counter()
    seq = 0
    req_id = (client_request_id or str(uuid4()))[:120]
    thread, user_msg, asst_msg = ensure_turn(db, workspace_id, owner_user_id, thread_id, req_id, question, is_retry)

    def emit(ev: str, data: dict[str, Any]) -> str:
        nonlocal seq
        seq += 1
        return _sse(seq, ev, data)

    try:
        yield emit("init", {"thread_id": str(thread.id), "user_message_id": str(user_msg.id), "message_id": str(asst_msg.id), "client_request_id": req_id})
        if asst_msg.status == "done" and asst_msg.content:
            meta = dict(asst_msg.meta_json or {})
            for key, ev in (("routes", "route"), ("retrieve", "retrieve")):
                if meta.get(key):
                    yield emit(ev, {"selected": meta[key]} if ev == "route" else meta[key])
            for piece in _chunk_tokens(asst_msg.content):
                yield emit("token", {"text": piece})
            for key, ev in (("citations", "citations"), ("suggestions", "suggestions")):
                if meta.get(key):
                    yield emit(ev, {"items": meta[key]})
            yield emit("done", {"elapsed_ms": asst_msg.elapsed_ms or 0, "ttft_ms": asst_msg.ttft_ms, "sources_consulted": []})
            return

        publish_chat_event(workspace_id, owner_user_id, "thread_updated", {"thread_id": str(thread.id), "origin": thread.origin})
        all_sources = get_active_sources(db, workspace_id=workspace_id, owner_user_id=owner_user_id)
        active_set = {s.provider for s in all_sources}
        sources = [s for s in all_sources if s.provider in set(providers)] if providers is not None else all_sources
        if not sources:
            asst_msg.status = "error"
            db.commit()
            yield emit("error", {"message": "No selected apps are connected. Connect an app in Integrations or toggle one on."})
            yield emit("done", {"elapsed_ms": int((time.perf_counter() - started) * 1000), "sources_consulted": []})
            return

        decision = await route_sources(question, sources)
        source_map = {s.provider: s for s in sources}
        selected = [sel for sel in decision.selected if sel.provider in source_map]
        if not decision.needs_sources or not selected:
            ans = "No connected sources matched this question."
            asst_msg.content, asst_msg.status, asst_msg.insufficient_evidence = ans, "done", True
            db.commit()
            yield emit("route", {"selected": []})
            yield emit("token", {"text": ans})
            yield emit("suggestions", {"items": insufficient_suggestions(active_set)})
            yield emit("done", {"elapsed_ms": int((time.perf_counter() - started) * 1000), "sources_consulted": []})
            return

        route_list = [{"provider": s.provider, "mode": s.mode, "reason": s.reason, "search_query": s.search_query} for s in selected]
        yield emit("route", {"selected": route_list})
        yield emit("retrieve", {"phase": "start", "sources": [{"provider": s.provider, "mode": s.mode} for s in selected]})
        ret_t0 = time.perf_counter()
        results = await asyncio.gather(*[
            _fetch_selected(
                db, workspace_id=workspace_id, owner_user_id=owner_user_id, sel=sel, top_k=top_k,
                allow_indexed=bool(source_map[sel.provider].rag_enabled and source_map[sel.provider].supports_indexed_memory),
                allow_live=bool(source_map[sel.provider].live_query_enabled and source_map[sel.provider].supports_live_fetch),
            )
            for sel in selected
        ])
        traces, evidence = [], []
        for trace, items in results:
            traces.append(trace)
            evidence.extend(items)
            if trace.status == "error" and _needs_reconnect(trace.error):
                yield emit("error", {"provider": trace.provider, "message": trace.error or f"{trace.provider} access expired.", "needs_reconnect": True})
        ret_payload = {"phase": "done", "elapsed_ms": int((time.perf_counter() - ret_t0) * 1000), "total_chunks": len(evidence), "sources": [t.model_dump() for t in traces]}
        yield emit("retrieve", ret_payload)

        calc_bucket: list[dict[str, Any]] = []
        tok = last_calc_events.set(calc_bucket)
        try:
            synthesized = await rag_pipeline.synthesize(question, balanced_evidence(evidence))
        finally:
            last_calc_events.reset(tok)
        ok_calcs = [c for c in calc_bucket if c.get("ok")]
        for entry in ok_calcs:
            yield emit("calc", entry)

        ttft_ms: int | None = None
        for piece in _chunk_tokens(synthesized.answer):
            if ttft_ms is None:
                ttft_ms = int((time.perf_counter() - started) * 1000)
            yield emit("token", {"text": piece})
            await asyncio.sleep(0.012)

        citations = [build_citation_dto(c).model_dump() for c in synthesized.chunks]
        low_evidence = not citations or any(m in synthesized.answer.lower() for m in INSUFFICIENT_MARKERS)
        suggestions = insufficient_suggestions(active_set) if low_evidence else []
        yield emit("citations", {"items": citations})
        if suggestions:
            yield emit("suggestions", {"items": suggestions})

        cited_providers = [c["source_provider"] for c in citations]
        proposal = persist_slack_draft(db, thread, asst_msg, question, synthesized.answer, active_set, cited_providers, req_id)
        if proposal is not None:
            yield emit("action_proposal", proposal)

        elapsed_ms = int((time.perf_counter() - started) * 1000)
        asst_msg.content, asst_msg.status, asst_msg.ttft_ms, asst_msg.elapsed_ms = synthesized.answer, "done", ttft_ms, elapsed_ms
        asst_msg.insufficient_evidence = low_evidence
        asst_msg.meta_json = {"routes": route_list, "retrieve": ret_payload, "calcs": ok_calcs, "citations": citations, "suggestions": suggestions}
        db.commit()
        yield emit("done", {"elapsed_ms": elapsed_ms, "ttft_ms": ttft_ms, "sources_consulted": [t.model_dump() for t in traces]})
    except asyncio.CancelledError:
        asst_msg.status = "stopped"
        db.commit()
        raise
    except Exception as exc:  # noqa: BLE001
        asst_msg.status = "error"
        asst_msg.meta_json = {"errors": [{"message": str(exc)[:300]}]}
        db.commit()
        yield emit("error", {"message": str(exc)[:300] or "Streaming query failed."})
        yield emit("done", {"elapsed_ms": int((time.perf_counter() - started) * 1000), "sources_consulted": []})
