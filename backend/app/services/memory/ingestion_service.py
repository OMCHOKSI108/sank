"""Ingestion service delegating to the centralized RAGPipeline."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import AuthServiceError
from app.rag import rag_pipeline
from app.services.memory.schemas import SourceSyncResponse
from app.services.memory.source_repository import get_user_source_integration, mark_source_indexed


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
    try:
        result = await rag_pipeline.sync_provider(
            db,
            workspace_id=workspace_id,
            owner_user_id=owner_user_id,
            provider=provider,
            context={"integration": integration},
            limit=limit,
        )
    except LookupError as exc:
        raise AuthServiceError(f"No sync adapter configured for '{provider}'.", 501) from exc

    now_dt = datetime.now(UTC)
    mark_source_indexed(db, integration, now_dt, sync_cursor=result.next_cursor)
    db.commit()
    return SourceSyncResponse(
        failed_apps=(result.next_cursor or {}).get("failed_apps", []),
        provider=result.provider,
        owner_user_id=result.owner_user_id,
        items_fetched=result.documents_received,
        chunks_stored=result.chunks_stored,
        embedding_model=result.embedding_model,
        last_indexed_at=now_dt,
    )
