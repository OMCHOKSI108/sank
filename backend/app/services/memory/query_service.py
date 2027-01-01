"""RAG query orchestrator delegating retrieval & synthesis to centralized RAGPipeline."""

from __future__ import annotations

import asyncio
from uuid import UUID

from sqlalchemy.orm import Session

from app.rag import RAGChunk, rag_pipeline
from app.services.memory.constants import DEFAULT_TOP_K, LIVE_FETCH_DEFAULT_LIMIT
from app.services.memory.schemas import (
    CitationDTO,
    MemoryQueryResponse,
    SourceSelection,
    SourceTrace,
)
from app.services.memory.source_repository import get_active_sources, get_user_source_integration
from app.services.memory.source_router import route_sources


async def _run_indexed(
    db: Session, *, workspace_id: UUID, owner_user_id: UUID, provider: str, query: str, top_k: int
) -> list[RAGChunk]:
    return await rag_pipeline.retrieve_indexed(
        db, workspace_id=workspace_id, owner_user_id=owner_user_id,
        providers=[provider], query=query, top_k=top_k,
    )


async def _run_live(
    db: Session, *, workspace_id: UUID, owner_user_id: UUID, provider: str, query: str
) -> list[RAGChunk]:
    adapter = rag_pipeline.get_provider(provider)
    if adapter is None:
        return []
    integration = get_user_source_integration(
        db, workspace_id=workspace_id, owner_user_id=owner_user_id, provider=provider
    )
    docs = await adapter.search_live(
        db, workspace_id=workspace_id, owner_user_id=owner_user_id,
        query=query, context={"integration": integration}, limit=LIVE_FETCH_DEFAULT_LIMIT,
    )
    return [
        RAGChunk(
            provider=d.provider, external_item_id=d.external_item_id, content=d.content,
            origin="live", external_source_id=d.external_source_id,
            external_container_id=d.external_container_id, metadata=dict(d.metadata),
        )
        for d in docs
    ]


async def _fetch_selected(
    db: Session,
    *,
    workspace_id: UUID,
    owner_user_id: UUID,
    sel: SourceSelection,
    top_k: int,
    allow_indexed: bool,
    allow_live: bool,
) -> tuple[SourceTrace, list[RAGChunk]]:
    trace = SourceTrace(provider=sel.provider, mode=sel.mode)
    collected: list[RAGChunk] = []
    errors: list[str] = []

    if sel.mode in {"indexed", "both"} and allow_indexed:
        try:
            hits = await _run_indexed(
                db,
                workspace_id=workspace_id,
                owner_user_id=owner_user_id,
                provider=sel.provider,
                query=sel.search_query,
                top_k=top_k,
            )
            trace.indexed_hits = len(hits)
            collected.extend(hits)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"indexed: {exc}")

    if sel.mode in {"live", "both"} and allow_live:
        try:
            hits = await _run_live(
                db,
                workspace_id=workspace_id,
                owner_user_id=owner_user_id,
                provider=sel.provider,
                query=sel.search_query,
            )
            trace.live_hits = len(hits)
            collected.extend(hits)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"live: {exc}")

    if errors:
        trace.status = "partial" if collected else "error"
        trace.error = "; ".join(errors)[:240]
    return trace, collected


def build_citation_dto(chunk: RAGChunk) -> CitationDTO:
    """Project a RAGChunk into CitationDTO including link/author metadata."""
    meta = chunk.metadata or {}
    title = meta.get("title") or meta.get("subject") or meta.get("channel")
    url = meta.get("url") or meta.get("permalink")
    author = meta.get("author") or meta.get("username") or meta.get("sender")
    timestamp = meta.get("timestamp") or meta.get("last_edited_time") or meta.get("due_date")
    return CitationDTO(
        source_provider=chunk.provider,
        external_item_id=chunk.external_item_id,
        origin="live" if chunk.origin == "live" else "indexed",
        snippet=chunk.content[:600],
        score=chunk.score,
        title=str(title) if title else None,
        url=str(url) if url else None,
        author=str(author) if author else None,
        timestamp=str(timestamp) if timestamp else None,
        container=chunk.external_container_id,
    )


async def answer_query(
    db: Session,
    *,
    workspace_id: UUID,
    owner_user_id: UUID,
    question: str,
    top_k: int = DEFAULT_TOP_K,
    providers: list[str] | None = None,
) -> MemoryQueryResponse:
    sources = get_active_sources(db, workspace_id=workspace_id, owner_user_id=owner_user_id)
    if providers is not None:
        allow = set(providers)
        sources = [s for s in sources if s.provider in allow]
    if not sources:
        return MemoryQueryResponse(
            answer="Connect a source in Sank before querying your context memory."
        )
    decision = await route_sources(question, sources)
    if not decision.needs_sources or not decision.selected:
        return MemoryQueryResponse(answer="No connected sources were selected for this question.")

    source_map = {s.provider: s for s in sources}
    results = await asyncio.gather(
        *[
            _fetch_selected(
                db,
                workspace_id=workspace_id,
                owner_user_id=owner_user_id,
                sel=sel,
                top_k=top_k,
                allow_indexed=bool(
                    source_map[sel.provider].rag_enabled
                    and source_map[sel.provider].supports_indexed_memory
                ),
                allow_live=bool(
                    source_map[sel.provider].live_query_enabled
                    and source_map[sel.provider].supports_live_fetch
                ),
            )
            for sel in decision.selected
            if sel.provider in source_map
        ]
    )

    traces: list[SourceTrace] = []
    evidence: list[RAGChunk] = []
    for trace, items in results:
        traces.append(trace)
        evidence.extend(items)

    from app.rag.hybrid_search import balanced_evidence
    synthesized = await rag_pipeline.synthesize(question, balanced_evidence(evidence))
    citations = [build_citation_dto(c) for c in synthesized.chunks]
    return MemoryQueryResponse(
        answer=synthesized.answer,
        sources_consulted=traces,
        citations=citations,
    )
