"""RAG query orchestrator: dynamic source router -> parallel retrievers -> synthesis."""

from __future__ import annotations

import asyncio
from typing import Literal
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.config import settings
from app.services.memory.adapters import get_adapter
from app.services.memory.constants import DEFAULT_TOP_K, LIVE_FETCH_DEFAULT_LIMIT
from app.services.memory.nvidia_embeddings import embed_query
from app.services.memory.nvidia_llm import complete_text
from app.services.memory.retrieval import search_indexed_memories
from app.services.memory.schemas import (
    CitationDTO,
    MemoryChunkDTO,
    MemoryQueryResponse,
    SourceSelection,
    SourceTrace,
)
from app.services.memory.source_repository import get_active_sources, get_user_source_integration
from app.services.memory.source_router import route_sources

_SYNTHESIS_PROMPT = (
    "You are Sank, a concise enterprise context memory assistant. Answer strictly from the "
    "provided context snippets. Cite sources inline as [source=<provider>, id=<id>]. "
    "If the context does not contain the answer, state that clearly in one sentence."
)


async def _run_indexed(
    db: Session,
    *,
    workspace_id: UUID,
    owner_user_id: UUID,
    provider: str,
    query: str,
    top_k: int,
) -> list[MemoryChunkDTO]:
    q_vec = await embed_query(query)
    return search_indexed_memories(
        db,
        workspace_id=workspace_id,
        owner_user_id=owner_user_id,
        source_providers=[provider],
        embedding_model=settings.embedding_model.strip(),
        query_embedding=q_vec,
        top_k=top_k,
    )


async def _run_live(
    db: Session,
    *,
    workspace_id: UUID,
    owner_user_id: UUID,
    provider: str,
    query: str,
) -> list[MemoryChunkDTO]:
    adapter = get_adapter(provider)
    if adapter is None:
        return []
    integration = get_user_source_integration(
        db, workspace_id=workspace_id, owner_user_id=owner_user_id, provider=provider
    )
    return await adapter.query_live(
        db,
        workspace_id=workspace_id,
        owner_user_id=owner_user_id,
        integration=integration,
        query=query,
        limit=LIVE_FETCH_DEFAULT_LIMIT,
    )


async def _fetch_selected(
    db: Session,
    *,
    workspace_id: UUID,
    owner_user_id: UUID,
    sel: SourceSelection,
    top_k: int,
    allow_indexed: bool,
    allow_live: bool,
) -> tuple[SourceTrace, list[tuple[Literal["indexed", "live"], MemoryChunkDTO]]]:
    trace = SourceTrace(provider=sel.provider, mode=sel.mode)
    collected: list[tuple[Literal["indexed", "live"], MemoryChunkDTO]] = []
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
            collected.extend(("indexed", h) for h in hits)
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
            collected.extend(("live", h) for h in hits)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"live: {exc}")

    if errors:
        trace.status = "partial" if collected else "error"
        trace.error = "; ".join(errors)[:240]
    return trace, collected


async def answer_query(
    db: Session,
    *,
    workspace_id: UUID,
    owner_user_id: UUID,
    question: str,
    top_k: int = DEFAULT_TOP_K,
) -> MemoryQueryResponse:
    sources = get_active_sources(db, workspace_id=workspace_id, owner_user_id=owner_user_id)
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
                allow_indexed=bool(source_map[sel.provider].rag_enabled and source_map[sel.provider].supports_indexed_memory),
                allow_live=bool(source_map[sel.provider].live_query_enabled and source_map[sel.provider].supports_live_fetch),
            )
            for sel in decision.selected
            if sel.provider in source_map
        ]
    )

    traces: list[SourceTrace] = []
    evidence: list[tuple[Literal["indexed", "live"], MemoryChunkDTO]] = []
    for trace, items in results:
        traces.append(trace)
        evidence.extend(items)

    if not evidence:
        return MemoryQueryResponse(
            answer="No matching context was found across the selected sources.",
            sources_consulted=traces,
        )

    citations = [
        CitationDTO(
            source_provider=item.source_provider,
            external_item_id=item.external_item_id,
            origin=origin,
            snippet=item.content[:280],
            score=item.score,
        )
        for origin, item in evidence[:12]
    ]
    blocks = "\n\n".join(
        f"[source={item.source_provider}, id={item.external_item_id}, origin={origin}]\n{item.content}"
        for origin, item in evidence[:12]
    )
    answer = await complete_text(
        _SYNTHESIS_PROMPT,
        f"Context:\n{blocks}\n\nQuestion: {question}",
    )
    return MemoryQueryResponse(
        answer=answer,
        sources_consulted=traces,
        citations=citations,
    )
