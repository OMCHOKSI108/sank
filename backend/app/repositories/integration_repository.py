from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.user_integration import UserIntegration


def get_by_user_and_provider(
    db: Session,
    user_id: UUID,
    provider: str,
) -> UserIntegration | None:
    return db.execute(
        select(UserIntegration).where(
            UserIntegration.user_id == user_id,
            UserIntegration.provider == provider,
        )
    ).scalar_one_or_none()


def list_by_user(db: Session, user_id: UUID) -> list[UserIntegration]:
    return list(
        db.scalars(
            select(UserIntegration)
            .where(UserIntegration.user_id == user_id)
            .order_by(UserIntegration.created_at.desc())
        ).all()
    )


def upsert_integration(
    db: Session,
    *,
    user_id: UUID,
    workspace_id: UUID | None = None,
    provider: str,
    provider_account_id: str,
    provider_username: str | None = None,
    external_workspace_id: str | None = None,
    external_workspace_name: str | None = None,
    access_token_encrypted: str,
    refresh_token_encrypted: str | None = None,
    token_type: str = "Bearer",
    scopes: str | None = None,
    expires_at: datetime | None = None,
    connected_at: datetime | None = None,
    status: str = "connected",
    extra_metadata: dict[str, Any] | None = None,
) -> UserIntegration:
    record = get_by_user_and_provider(db, user_id, provider)
    if record is None:
        record = UserIntegration(
            user_id=user_id,
            provider=provider,
            provider_account_id=provider_account_id,
            access_token_encrypted=access_token_encrypted,
        )
        db.add(record)
    record.workspace_id = workspace_id
    record.provider_account_id = provider_account_id
    record.provider_username = provider_username
    record.external_workspace_id = external_workspace_id
    record.external_workspace_name = external_workspace_name
    record.access_token_encrypted = access_token_encrypted
    record.refresh_token_encrypted = refresh_token_encrypted
    record.token_type = token_type
    record.scopes = scopes
    record.expires_at = expires_at
    if connected_at is not None:
        record.connected_at = connected_at
    record.status = status
    record.extra_metadata = extra_metadata
    db.flush()
    return record


def delete_by_user_and_provider(db: Session, user_id: UUID, provider: str) -> bool:
    record = get_by_user_and_provider(db, user_id, provider)
    if record is None:
        return False
    db.delete(record)
    db.flush()
    return True
