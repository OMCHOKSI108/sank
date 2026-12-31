"""Hybrid BM25/FTS + pgvector Reciprocal Rank Fusion (RRF) retrieval helper."""

from __future__ import annotations

import math
import re
from collections import Counter
from uuid import UUID

from pgvector.sqlalchemy import Vector
from sqlalchemy import Float, bindparam, func, select
from sqlalchemy.orm import Session

from app.db.models.context_memory import ContextMemory
from app.rag.protocols import RAGChunk

_TOK_RE = re.compile(r"[a-z0-9]+")
_RRF_K = 60.0


def _to_chunk(row: ContextMemory, score: float) -> RAGChunk:
    return RAGChunk(
        provider=row.source_provider,
        external_item_id=row.external_item_id,
        chunk_index=row.chunk_index,
        content=row.content,
        origin="indexed",
        external_source_id=row.external_source_id,
        external_container_id=row.external_container_id,
        metadata=dict(row.metadata_json or {}),
        score=round(score, 5),
    )


def _rrf_fuse(lists: list[list[tuple[str, ContextMemory]]], *, top_k: int) -> list[RAGChunk]:
    scores: dict[str, float] = {}
    rows: dict[str, ContextMemory] = {}
    for ranked in lists:
        for rank, (key, row) in enumerate(ranked, start=1):
            scores[key] = scores.get(key, 0.0) + (1.0 / (_RRF_K + rank))
            rows[key] = row
    ordered = sorted(scores.items(), key=lambda pair: pair[1], reverse=True)[:top_k]
    return [_to_chunk(rows[key], sc) for key, sc in ordered]


def _bm25_rank(query: str, candidates: list[ContextMemory], limit: int) -> list[tuple[str, ContextMemory]]:
    q_toks = _TOK_RE.findall(query.lower())
    if not q_toks or not candidates:
        return []
    docs = [_TOK_RE.findall(c.content.lower()) for c in candidates]
    n_docs = len(docs)
    avgdl = sum(len(d) for d in docs) / max(n_docs, 1)
    df: Counter[str] = Counter()
    for d in docs:
        for t in set(d):
            df[t] += 1
    scored: list[tuple[float, ContextMemory]] = []
    for c, d in zip(candidates, docs, strict=True):
        tf = Counter(d)
        dl = len(d)
        sc = 0.0
        for t in q_toks:
            freq = tf.get(t, 0)
            if freq == 0:
                continue
            idf = math.log((n_docs - df[t] + 0.5) / (df[t] + 0.5) + 1.0)
            denom = freq + 1.5 * (1.0 - 0.75 + 0.75 * (dl / max(avgdl, 1.0)))
            sc += idf * (freq * 2.5) / denom
        if sc > 0.0:
            scored.append((sc, c))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [(f"{c.source_provider}:{c.external_item_id}:{c.chunk_index}", c) for _, c in scored[:limit]]
