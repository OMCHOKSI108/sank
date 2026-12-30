"""Database queries for DB-driven sources and workspace membership checks."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthServiceError
from app.db.models.context_memory import ContextMemory
from app.db.models.source_definition import SourceDefinition
from app.db.models.user_integration import UserIntegration
from app.db.models.workspace_member import WorkspaceMember
from app.services.memory.schemas import ActiveSource


def get_active_sources(
    db: Session,
    *,
    workspace_id: UUID,
    owner_user_id: UUID,
) -> list[ActiveSource]:
    """Load enabled, connected DB sources for `(workspace_id, owner_user_id)`."""
    count_subq = (
        select(func.count(ContextMemory.id))
        .where(
            ContextMemory.workspace_id == workspace_id,
            ContextMemory.owner_user_id == owner_user_id,
            ContextMemory.source_provider == SourceDefinition.provider,
        )
        .correlate(SourceDefinition)
        .scalar_subquery()
    )
    rows = db.execute(
        select(UserIntegration, SourceDefinition, count_subq)
        .join(SourceDefinition, SourceDefinition.provider == UserIntegration.provider)
        .where(
            UserIntegration.workspace_id == workspace_id,
            UserIntegration.user_id == owner_user_id,
            UserIntegration.status == "connected",
            SourceDefinition.is_enabled.is_(True),
        )
        .order_by(SourceDefinition.provider.asc())
    ).all()
    out: list[ActiveSource] = []
    for ui, sd, cnt in rows:
        chunk_count = int(cnt or 0)
        out.append(
            ActiveSource(
                provider=sd.provider,
                display_name=sd.display_name,
                description=sd.description,
                routing_keywords=list(sd.routing_keywords or []),
                supports_indexed_memory=sd.supports_indexed_memory,
                supports_live_fetch=sd.supports_live_fetch,
                rag_enabled=ui.rag_enabled,
                live_query_enabled=ui.live_query_enabled,
                has_indexed_chunks=chunk_count > 0,
                indexed_chunk_count=chunk_count,
                last_indexed_at=ui.last_indexed_at,
                external_workspace_id=ui.external_workspace_id,
            )
        )
    return out


def get_user_source_integration(
    db: Session,
    *,
    workspace_id: UUID,
    owner_user_id: UUID,
    provider: str,
) -> UserIntegration:
    record = db.execute(
        select(UserIntegration).where(
            UserIntegration.workspace_id == workspace_id,
            UserIntegration.user_id == owner_user_id,
            UserIntegration.provider == provider,
        )
    ).scalar_one_or_none()
    if record is None:
        raise AuthServiceError(f"Source '{provider}' is not connected for this user.", 404)
    return record


def update_source_toggles(
    db: Session,
    *,
    workspace_id: UUID,
    owner_user_id: UUID,
    provider: str,
    rag_enabled: bool | None = None,
    live_query_enabled: bool | None = None,
) -> UserIntegration:
    record = get_user_source_integration(
        db, workspace_id=workspace_id, owner_user_id=owner_user_id, provider=provider
    )
    if rag_enabled is not None:
        record.rag_enabled = rag_enabled
    if live_query_enabled is not None:
        record.live_query_enabled = live_query_enabled
    db.commit()
    db.refresh(record)
    return record


def mark_source_indexed(
    db: Session,
    record: UserIntegration,
    indexed_at: datetime,
    sync_cursor: dict[str, Any] | None = None,
) -> None:
    record.last_indexed_at = indexed_at
    if sync_cursor is not None:
        record.sync_cursor = sync_cursor
    db.flush()


def assert_member_in_workspace(db: Session, workspace_id: UUID, member_user_id: UUID) -> None:
    membership = db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == member_user_id,
        )
    ).scalar_one_or_none()
    if membership is None:
        raise AuthServiceError("User is not a member of your workspace.", 403)


def find_user_by_discord_id(
    db: Session,
    *,
    workspace_id: UUID,
    discord_user_id: str,
) -> UUID | None:
    return db.execute(
        select(UserIntegration.user_id).where(
            UserIntegration.workspace_id == workspace_id,
            UserIntegration.provider == "discord",
            UserIntegration.provider_account_id == discord_user_id,
            UserIntegration.status == "connected",
        )
    ).scalar_one_or_none()
