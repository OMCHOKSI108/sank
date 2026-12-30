"""ClickUp source adapter using encrypted OAuth token scoped to stored team ID."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.security import decrypt_secret
from app.db.models.user_integration import UserIntegration
from app.integrations.http_utils import request_with_retry
from app.services.memory.schemas import MemoryChunkDTO
from service_constants import CLICKUP_HTTP_TIMEOUT_SECONDS


def _format_task(task: dict[str, Any]) -> str:
    name = str(task.get("name") or "Untitled task")
    status = (task.get("status") or {}).get("status") or "unknown"
    due = task.get("due_date") or "none"
    desc = str(task.get("text_content") or task.get("description") or "").strip()
    parts = [f"Task: {name}", f"Status: {status}", f"Due: {due}"]
    if desc:
        parts.append(f"Details: {desc[:800]}")
    return " | ".join(parts)


class ClickUpSourceAdapter:
    provider = "clickup"

    async def _fetch_tasks(self, integration: UserIntegration, limit: int) -> list[dict[str, Any]]:
        team_id = (integration.external_workspace_id or "").strip()
        if not team_id:
            return []
        token = decrypt_secret(integration.access_token_encrypted)
        resp = await request_with_retry(
            "GET",
            f"https://api.clickup.com/api/v2/team/{team_id}/task",
            headers={"Authorization": token},
            params={"include_closed": "false", "subtasks": "true"},
            timeout=CLICKUP_HTTP_TIMEOUT_SECONDS,
        )
        resp.raise_for_status()
        tasks = list(resp.json().get("tasks") or [])
        return tasks[:limit]

    async def fetch_for_index(
        self,
        db: Session,
        *,
        workspace_id: UUID,
        owner_user_id: UUID,
        integration: UserIntegration,
        limit: int = 50,
    ) -> tuple[list[MemoryChunkDTO], dict[str, Any]]:
        tasks = await self._fetch_tasks(integration, limit=limit)
        items: list[MemoryChunkDTO] = []
        for task in tasks:
            tid = str(task.get("id") or "").strip()
            if not tid:
                continue
            list_obj = task.get("list") or {}
            items.append(
                MemoryChunkDTO(
                    source_provider=self.provider,
                    external_source_id=integration.external_workspace_id,
                    external_container_id=str(list_obj.get("id") or "") or None,
                    external_item_id=tid,
                    content=_format_task(task),
                    metadata_json={
                        "url": task.get("url"),
                        "status": (task.get("status") or {}).get("status"),
                        "due_date": task.get("due_date"),
                    },
                )
            )
        return items, dict(integration.sync_cursor or {})

    async def query_live(
        self,
        db: Session,
        *,
        workspace_id: UUID,
        owner_user_id: UUID,
        integration: UserIntegration,
        query: str,
        limit: int = 15,
    ) -> list[MemoryChunkDTO]:
        items, _ = await self.fetch_for_index(
            db,
            workspace_id=workspace_id,
            owner_user_id=owner_user_id,
            integration=integration,
            limit=limit,
        )
        return items
