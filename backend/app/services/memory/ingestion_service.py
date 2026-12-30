"""Ingestion pipeline: extract (adapter) -> chunk -> embed -> upsert pgvector."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from app.services.memory.adapters import get_adapter
from app.services.memory.chunk_repository import upsert_memory_chunk
from app.services.memory.chunker import chunk_text
from app.services.memory.nvidia_embeddings import embed_passages
from app.services.memory.schemas import MemoryChunkDTO, SourceSyncResponse
from app.services.memory.source_repository import (
    get_user_source_integration,
    mark_source_indexed,
)


async def sync_source(
    db: Session,
    *,
    workspace_id: UUID,
    owner_user_id: UUID,
    provider: str,
    limit: int = 50,
) -> SourceSyncResponse:
    integration = get_user_source_integration(
        db, workspace_id=workspace_id, owner_user_id=owner_user_id, provider=provider
    )
    adapter = get_adapter(provider)
    if adapter is None:
        raise AuthServiceError(f"No sync adapter configured for '{provider}'.", 501)

    raw_items, next_cursor = await adapter.fetch_for_index(
        db,
        workspace_id=workspace_id,
        owner_user_id=owner_user_id,
        integration=integration,
        limit=limit,
    )
    pending: list[tuple[MemoryChunkDTO, int, str]] = []
    for item in raw_items:
        for idx, piece in enumerate(chunk_text(item.content)):
            pending.append((item, idx, piece))

    stored = 0
    model_name = settings.embedding_model.strip()
    if pending:
        vectors = await embed_passages([row[2] for row in pending])
        for (item, idx, piece), vec in zip(pending, vectors, strict=True):
            upsert_memory_chunk(
                db,
                workspace_id=workspace_id,
                owner_user_id=owner_user_id,
                source_provider=provider,
                external_item_id=item.external_item_id,
                chunk_index=idx,
                content=piece,
                embedding_model=model_name,
                embedding=vec,
                external_source_id=item.external_source_id,
                external_container_id=item.external_container_id,
                metadata_json=item.metadata_json,
            )
            stored += 1

    now_dt = datetime.now(UTC)
    mark_source_indexed(db, integration, now_dt, sync_cursor=next_cursor)
    db.commit()
    return SourceSyncResponse(
        provider=provider,
        owner_user_id=owner_user_id,
        items_fetched=len(raw_items),
        chunks_stored=stored,
        embedding_model=model_name,
        last_indexed_at=now_dt,
    )
