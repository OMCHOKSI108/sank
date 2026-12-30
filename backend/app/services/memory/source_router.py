"""Database-driven dynamic LLM query router with strict DB allowlist guardrails."""

from __future__ import annotations

import json
import time

from app.core.logger import get_logger
from app.services.memory.nvidia_llm import complete_json
from app.services.memory.schemas import ActiveSource, RouterDecision, SourceSelection

logger = get_logger(__name__)

_ROUTER_SCHEMA: dict[str, object] = {
    "type": "object",
    "properties": {
        "needs_sources": {"type": "boolean"},
        "selected": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "provider": {"type": "string"},
                    "mode": {"type": "string", "enum": ["indexed", "live", "both"]},
                    "search_query": {"type": "string"},
                    "reason": {"type": "string"},
                },
                "required": ["provider", "mode", "search_query", "reason"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["needs_sources", "selected"],
    "additionalProperties": False,
}

_ROUTER_SYSTEM_PROMPT = (
    "You route a user's question to ONLY the minimum relevant connected sources listed in the "
    "JSON catalog. Choose provider values verbatim from the catalog. Use mode='live' when the "
    "question asks for current/real-time status and supports_live_fetch is true; 'indexed' for "
    "historical memory when has_indexed_chunks is true; 'both' when uncertain."
)


def _fallback_all_indexed(sources: list[ActiveSource], question: str) -> RouterDecision:
    indexed = [s for s in sources if s.rag_enabled and s.supports_indexed_memory]
    return RouterDecision(
        needs_sources=bool(indexed),
        selected=[
            SourceSelection(
                provider=s.provider,
                mode="indexed",
                search_query=question[:500],
                reason="Fallback to enabled indexed sources.",
            )
            for s in indexed
        ],
    )


async def route_sources(question: str, sources: list[ActiveSource]) -> RouterDecision:
    """Select the minimal set of DB-connected sources needed to answer `question`."""
    eligible = [
        s
        for s in sources
        if (s.rag_enabled and s.supports_indexed_memory)
        or (s.live_query_enabled and s.supports_live_fetch)
    ]
    if not eligible:
        return RouterDecision(needs_sources=False, selected=[])
    if len(eligible) == 1:
        only = eligible[0]
        if only.live_query_enabled and only.supports_live_fetch and only.rag_enabled and only.supports_indexed_memory:
            mode = "both"
        elif only.live_query_enabled and only.supports_live_fetch:
            mode = "live"
        else:
            mode = "indexed"
        return RouterDecision(
            needs_sources=True,
            selected=[SourceSelection(provider=only.provider, mode=mode, search_query=question[:500], reason="Only active source.")],
        )

    catalog = [
        {
            "provider": s.provider,
            "display_name": s.display_name,
            "description": s.description,
            "routing_keywords": s.routing_keywords,
            "supports_indexed_memory": s.supports_indexed_memory and s.rag_enabled,
            "supports_live_fetch": s.supports_live_fetch and s.live_query_enabled,
            "has_indexed_chunks": s.has_indexed_chunks,
        }
        for s in eligible
    ]
    allowed_map = {s.provider: s for s in eligible}

    t0 = time.monotonic()
    try:
        raw = await complete_json(
            schema_name="RouterDecision",
            json_schema=_ROUTER_SCHEMA,
            system_prompt=_ROUTER_SYSTEM_PROMPT,
            user_prompt=f"Catalog:\n{json.dumps(catalog)}\n\nQuestion: {question}",
        )
        decision = RouterDecision.model_validate(raw)
    except Exception as exc:  # noqa: BLE001
        latency_ms = round((time.monotonic() - t0) * 1000)
        logger.warning(
            "Dynamic source router fallback in %dms (reason=%s); using enabled indexed sources.",
            latency_ms,
            type(exc).__name__,
        )
        return _fallback_all_indexed(eligible, question)

    latency_ms = round((time.monotonic() - t0) * 1000)
    sanitized: list[SourceSelection] = []
    seen: set[str] = set()
    for sel in decision.selected:
        src = allowed_map.get(sel.provider)
        if src is None or sel.provider in seen:
            continue
        seen.add(sel.provider)
        sanitized.append(sel)

    if decision.needs_sources and not sanitized:
        logger.warning(
            "Dynamic source router fallback in %dms (reason=no_valid_providers).",
            latency_ms,
        )
        return _fallback_all_indexed(eligible, question)
    logger.info(
        "Dynamic source router completed in %dms (selected=%s).",
        latency_ms,
        [s.provider for s in sanitized],
    )
    return RouterDecision(needs_sources=decision.needs_sources, selected=sanitized)
