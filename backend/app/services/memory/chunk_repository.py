"""Database persistence helpers for context_memories chunks."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db.models.context_memory import ContextMemory


def upsert_memory_chunk(
    db: Session,
    *,
    workspace_id: UUID,
    owner_user_id: UUID,
    source_provider: str,
    external_item_id: str,
    chunk_index: int,
    content: str,
    embedding_model: str,
    embedding: list[float],
    external_source_id: str | None = None,
    external_container_id: str | None = None,
    metadata_json: dict[str, Any] | None = None,
) -> ContextMemory:
    row = db.execute(
        select(ContextMemory).where(
            ContextMemory.workspace_id == workspace_id,
            ContextMemory.owner_user_id == owner_user_id,
            ContextMemory.source_provider == source_provider,
            ContextMemory.external_item_id == external_item_id,
            ContextMemory.chunk_index == chunk_index,
        )
    ).scalar_one_or_none()
    if row is None:
        row = ContextMemory(
            workspace_id=workspace_id,
            owner_user_id=owner_user_id,
            source_provider=source_provider,
            external_item_id=external_item_id,
            chunk_index=chunk_index,
            content=content,
            embedding_model=embedding_model,
            embedding=embedding,
        )
        db.add(row)
    row.external_source_id = external_source_id
    row.external_container_id = external_container_id
    row.content = content
    row.metadata_json = metadata_json or {}
    row.embedding_model = embedding_model
    row.embedding = embedding
    db.flush()
    return row


def list_chunks(
    db: Session,
    *,
    workspace_id: UUID,
    owner_user_id: UUID | None = None,
    source_provider: str | None = None,
    limit: int = 50,
) -> list[ContextMemory]:
    stmt = select(ContextMemory).where(ContextMemory.workspace_id == workspace_id)
    if owner_user_id is not None:
        stmt = stmt.where(ContextMemory.owner_user_id == owner_user_id)
    if source_provider:
        stmt = stmt.where(ContextMemory.source_provider == source_provider)
    return list(
        db.scalars(
            stmt.order_by(ContextMemory.created_at.desc()).limit(max(1, min(limit, 200)))
        ).all()
    )


def delete_memories_for_integration(
    db: Session,
    *,
    workspace_id: UUID,
    user_id: UUID,
    provider: str,
) -> int:
    res = db.execute(
        delete(ContextMemory).where(
            ContextMemory.workspace_id == workspace_id,
            ContextMemory.owner_user_id == user_id,
            ContextMemory.source_provider == provider,
        )
    )
    return int(res.rowcount or 0)
