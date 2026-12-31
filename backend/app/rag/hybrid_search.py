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
    ordered = sorted(scores.items(), key=lambda pair: (-pair[1], pair[0]))[:top_k]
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


def hybrid_search_memories(
    db: Session,
    *,
    workspace_id: UUID,
    owner_user_id: UUID | None,
    providers: list[str],
    embedding_model: str,
    query: str,
    query_embedding: list[float],
    top_k: int = 6,
    candidate_pool: int = 30,
) -> list[RAGChunk]:
    """Pre-filtered RBAC hybrid retrieval fusing vector cosine rank + lexical FTS/BM25 via RRF."""
    if not providers or owner_user_id is None:
        return []
    pool = max(top_k, candidate_pool)
    base_where = [
        ContextMemory.workspace_id == workspace_id,
        ContextMemory.embedding_model == embedding_model,
        ContextMemory.source_provider.in_(providers),
    ]
    if owner_user_id is not None:
        base_where.append(ContextMemory.owner_user_id == owner_user_id)

    if db.get_bind().dialect.name == "postgresql":
        # 1. Dense pgvector cosine ranking
        dist = ContextMemory.embedding.op("<=>", return_type=Float)(
            bindparam("qvec", value=query_embedding, type_=Vector(len(query_embedding)))
        ).label("dist")
        vec_rows = db.execute(select(ContextMemory, dist).where(*base_where).order_by(dist.asc()).limit(pool)).all()
        vec_list = [(f"{r[0].source_provider}:{r[0].external_item_id}:{r[0].chunk_index}", r[0]) for r in vec_rows]

        # 2. PostgreSQL full-text OR-query ranking (captures exact IDs, ports, services, typos)
        q_terms = [t for t in _TOK_RE.findall(query.lower()) if len(t) > 1]
        q_terms = list(dict.fromkeys(q_terms))
        if len(q_terms) > 64:
            q_terms = q_terms[:32] + q_terms[-32:]
        lex_list: list[tuple[str, ContextMemory]] = []
        if q_terms:
            ts_query_str = " | ".join(q_terms)
            ts_vec = func.to_tsvector("english", ContextMemory.content)
            ts_q = func.to_tsquery("english", ts_query_str)
            ts_rank = func.ts_rank_cd(ts_vec, ts_q).label("rank")
            lex_rows = db.execute(
                select(ContextMemory, ts_rank).where(*base_where, ts_vec.op("@@")(ts_q)).order_by(ts_rank.desc()).limit(pool)
            ).all()
            lex_list = [(f"{r[0].source_provider}:{r[0].external_item_id}:{r[0].chunk_index}", r[0]) for r in lex_rows]
        return _rrf_fuse([vec_list, lex_list], top_k=top_k)

    # SQLite fallback: pure Python cosine + Okapi BM25 RRF
    candidates = list(db.scalars(select(ContextMemory).where(*base_where)).all())
    vec_scored = []
    for c in candidates:
        emb = list(c.embedding)
        dot = sum(x * y for x, y in zip(query_embedding, emb, strict=False))
        na = math.sqrt(sum(x * x for x in query_embedding)) or 1.0
        nb = math.sqrt(sum(y * y for y in emb)) or 1.0
        vec_scored.append((dot / (na * nb), c))
    vec_scored.sort(key=lambda pair: pair[0], reverse=True)
    vec_list = [(f"{c.source_provider}:{c.external_item_id}:{c.chunk_index}", c) for _, c in vec_scored[:pool]]
    lex_list = _bm25_rank(query, candidates, pool)
    return _rrf_fuse([vec_list, lex_list], top_k=top_k)


def rrf_merge_chunk_lists(lists: list[list[RAGChunk]], *, top_k: int = 12) -> list[RAGChunk]:
    """Fuse multiple sub-query RAGChunk lists via Reciprocal Rank Fusion."""
    scores: dict[tuple[str, str, int], float] = {}
    items: dict[tuple[str, str, int], RAGChunk] = {}
    for ranked in lists:
        for rank, c in enumerate(ranked, start=1):
            key = (c.provider, c.external_item_id, c.chunk_index)
            scores[key] = scores.get(key, 0.0) + (1.0 / (_RRF_K + rank))
            if key not in items:
                items[key] = c
    ordered = sorted(scores.items(), key=lambda pair: (-pair[1], pair[0]))[:top_k]
    return [
        RAGChunk(
            provider=items[k].provider, external_item_id=items[k].external_item_id,
            chunk_index=items[k].chunk_index, content=items[k].content, origin=items[k].origin,
            external_source_id=items[k].external_source_id,
            external_container_id=items[k].external_container_id,
            metadata=items[k].metadata, score=round(sc, 5),
        )
        for k, sc in ordered
    ]


def balanced_evidence(chunks: list[RAGChunk], limit: int = 12) -> list[RAGChunk]:
    """Round robin by source and origin, preferring fresh copies of duplicate items."""
    from itertools import zip_longest

    live = {(c.provider, c.external_item_id) for c in chunks if c.origin == "live"}
    groups = {}
    seen = set()
    for c in chunks:
        item = (c.provider, c.external_item_id)
        key = (*item, c.chunk_index)
        if key in seen or (item in live and c.origin != "live"):
            continue
        seen.add(key)
        groups.setdefault((c.provider, c.origin), []).append(c)
    rows = zip_longest(*(groups[k] for k in sorted(groups)))
    return [chunk for row in rows for chunk in row if chunk is not None][:limit]
