"""Persistence and cosine similarity search for context memories."""

from __future__ import annotations

import math
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.context_memory import ContextMemory


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def upsert_memory(
    db: Session,
    *,
    workspace_id: UUID,
    owner_user_id: UUID,
    source: str,
    external_id: str,
    content: str,
    embedding: list[float],
    chunk_index: int = 0,
    guild_id: str | None = None,
    channel_id: str | None = None,
    extra_metadata: dict[str, Any] | None = None,
) -> ContextMemory:
    record = db.execute(
        select(ContextMemory).where(
            ContextMemory.workspace_id == workspace_id,
            ContextMemory.owner_user_id == owner_user_id,
            ContextMemory.source == source,
            ContextMemory.external_id == external_id,
        )
    ).scalar_one_or_none()
    if record is None:
        record = ContextMemory(
            workspace_id=workspace_id,
            owner_user_id=owner_user_id,
            source=source,
            external_id=external_id,
            content=content,
            embedding=embedding,
        )
        db.add(record)
    record.guild_id = guild_id
    record.channel_id = channel_id
    record.content = content
    record.chunk_index = chunk_index
    record.extra_metadata = extra_metadata or {}
    record.embedding = embedding
    db.flush()
    return record


def list_by_owner(
    db: Session,
    *,
    workspace_id: UUID,
    owner_user_id: UUID,
    limit: int = 50,
) -> list[ContextMemory]:
    clamped = max(1, min(limit, 200))
    return list(
        db.scalars(
            select(ContextMemory)
            .where(
                ContextMemory.workspace_id == workspace_id,
                ContextMemory.owner_user_id == owner_user_id,
            )
            .order_by(ContextMemory.created_at.desc())
            .limit(clamped)
        ).all()
    )


def search_similar(
    db: Session,
    *,
    workspace_id: UUID,
    owner_user_id: UUID,
    query_embedding: list[float],
    top_k: int = 6,
) -> list[tuple[ContextMemory, float]]:
    clamped = max(1, min(top_k, 25))
    dialect = db.get_bind().dialect.name
    if dialect == "postgresql":
        distance = ContextMemory.embedding.cosine_distance(query_embedding).label("distance")
        rows = db.execute(
            select(ContextMemory, distance)
            .where(
                ContextMemory.workspace_id == workspace_id,
                ContextMemory.owner_user_id == owner_user_id,
            )
            .order_by(distance.asc())
            .limit(clamped)
        ).all()
        return [(row[0], max(0.0, 1.0 - float(row[1]))) for row in rows]

    candidates = db.scalars(
        select(ContextMemory).where(
            ContextMemory.workspace_id == workspace_id,
            ContextMemory.owner_user_id == owner_user_id,
        )
    ).all()
    scored = [(item, _cosine_similarity(query_embedding, list(item.embedding))) for item in candidates]
    scored.sort(key=lambda pair: pair[1], reverse=True)
    return scored[:clamped]
