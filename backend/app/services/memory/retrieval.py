"""Mandatory RBAC-filtered pgvector cosine similarity retrieval."""

from __future__ import annotations

import math
from uuid import UUID

from pgvector.sqlalchemy import Vector
from sqlalchemy import Float, bindparam, select
from sqlalchemy.orm import Session

from app.db.models.context_memory import ContextMemory
from app.services.memory.constants import DEFAULT_TOP_K, MIN_SIMILARITY_THRESHOLD
from app.services.memory.schemas import MemoryChunkDTO


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def _to_dto(row: ContextMemory, score: float) -> MemoryChunkDTO:
    return MemoryChunkDTO(
        id=row.id,
        source_provider=row.source_provider,
        external_source_id=row.external_source_id,
        external_container_id=row.external_container_id,
        external_item_id=row.external_item_id,
        chunk_index=row.chunk_index,
        content=row.content,
        metadata_json=dict(row.metadata_json or {}),
        score=round(score, 4),
        created_at=row.created_at,
    )


def search_indexed_memories(
    db: Session,
    *,
    workspace_id: UUID,
    owner_user_id: UUID | None,
    source_providers: list[str],
    embedding_model: str,
    query_embedding: list[float],
    top_k: int = DEFAULT_TOP_K,
    min_similarity: float = MIN_SIMILARITY_THRESHOLD,
) -> list[MemoryChunkDTO]:
    """Filter by workspace, owner, provider, and embedding model BEFORE cosine ranking."""
    if not source_providers:
        return []
    clamped = max(1, min(top_k, 25))
    stmt = select(ContextMemory).where(
        ContextMemory.workspace_id == workspace_id,
        ContextMemory.embedding_model == embedding_model,
        ContextMemory.source_provider.in_(source_providers),
    )
    if owner_user_id is not None:
        stmt = stmt.where(ContextMemory.owner_user_id == owner_user_id)

    if db.get_bind().dialect.name == "postgresql":
        distance = ContextMemory.embedding.op("<=>", return_type=Float)(
            bindparam("qvec", value=query_embedding, type_=Vector(len(query_embedding)))
        ).label("distance")
        rows = db.execute(
            stmt.add_columns(distance).order_by(distance.asc()).limit(clamped)
        ).all()
        hits = [_to_dto(row[0], max(0.0, 1.0 - float(row[1]))) for row in rows]
        return [h for h in hits if (h.score or 0.0) >= min_similarity]

    candidates = db.scalars(stmt).all()
    scored = [(item, _cosine_similarity(query_embedding, list(item.embedding))) for item in candidates]
    scored = [pair for pair in scored if pair[1] >= min_similarity]
    scored.sort(key=lambda pair: pair[1], reverse=True)
    return [_to_dto(item, score) for item, score in scored[:clamped]]
