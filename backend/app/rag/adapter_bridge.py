"""Bridge from legacy SourceAdapter instances to the centralized ContextProvider protocol."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.rag.protocols import RAGDocument
from app.services.memory.adapters.base import SourceAdapter
from app.services.memory.source_repository import get_user_source_integration


class SourceAdapterBridge:
    """Bridges a `SourceAdapter` into the centralized `ContextProvider` protocol."""

    def __init__(self, adapter: SourceAdapter) -> None:
        self._adapter = adapter
        self.provider = adapter.provider

    async def fetch_documents(
        self,
        db: Session,
        *,
        workspace_id: UUID,
        owner_user_id: UUID,
        context: dict[str, Any] | None = None,
        limit: int = 50,
    ) -> tuple[list[RAGDocument], dict[str, Any]]:
        integration = (context or {}).get("integration") or get_user_source_integration(
            db, workspace_id=workspace_id, owner_user_id=owner_user_id, provider=self.provider
        )
        items, cursor = await self._adapter.fetch_for_index(
            db,
            workspace_id=workspace_id,
            owner_user_id=owner_user_id,
            integration=integration,
            limit=limit,
        )
        docs = [
            RAGDocument(
                provider=item.source_provider,
                external_item_id=item.external_item_id,
                content=item.content,
                external_source_id=item.external_source_id,
                external_container_id=item.external_container_id,
                metadata=dict(item.metadata_json),
            )
            for item in items
        ]
        return docs, cursor

    async def search_live(
        self,
        db: Session,
        *,
        workspace_id: UUID,
        owner_user_id: UUID,
        query: str,
        context: dict[str, Any] | None = None,
        limit: int = 15,
    ) -> list[RAGDocument]:
        integration = (context or {}).get("integration") or get_user_source_integration(
            db, workspace_id=workspace_id, owner_user_id=owner_user_id, provider=self.provider
        )
        items = await self._adapter.query_live(
            db,
            workspace_id=workspace_id,
            owner_user_id=owner_user_id,
            integration=integration,
            query=query,
            limit=limit,
        )
        return [
            RAGDocument(
                provider=item.source_provider,
                external_item_id=item.external_item_id,
                content=item.content,
                external_source_id=item.external_source_id,
                external_container_id=item.external_container_id,
                metadata=dict(item.metadata_json),
            )
            for item in items
        ]
