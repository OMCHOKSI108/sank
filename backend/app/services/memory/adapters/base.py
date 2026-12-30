"""Pluggable source adapter protocol for indexing and live queries."""

from __future__ import annotations

from typing import Any, Protocol
from uuid import UUID

from sqlalchemy.orm import Session

from app.db.models.user_integration import UserIntegration
from app.services.memory.schemas import MemoryChunkDTO


class SourceAdapter(Protocol):
    provider: str

    async def fetch_for_index(
        self,
        db: Session,
        *,
        workspace_id: UUID,
        owner_user_id: UUID,
        integration: UserIntegration,
        limit: int = 50,
    ) -> tuple[list[MemoryChunkDTO], dict[str, Any]]: ...

    async def query_live(
        self,
        db: Session,
        *,
        workspace_id: UUID,
        owner_user_id: UUID,
        integration: UserIntegration,
        query: str,
        limit: int = 15,
    ) -> list[MemoryChunkDTO]: ...
