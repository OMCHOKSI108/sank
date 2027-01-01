"""Notion source adapter using encrypted OAuth tokens for indexing and live search."""

from __future__ import annotations

import asyncio
from typing import Any
from uuid import UUID

import httpx
from sqlalchemy.orm import Session

from app.core.exceptions import AuthServiceError
from app.db.models.user_integration import UserIntegration
from app.integrations.notion import client as notion_client
from app.services.integrations.oauth_tokens import get_valid_access_token
from app.services.memory.schemas import MemoryChunkDTO
from service_constants import NOTION_PROVIDER

_MAX_PAGE_CHARS = 4000
_MAX_CONCURRENT_BLOCK_FETCHES = 3


def _map_http_error(exc: httpx.HTTPStatusError) -> AuthServiceError:
    status = exc.response.status_code
    if status in (401, 403):
        return AuthServiceError(
            "Notion authorization expired or lacks page access. Reconnect Notion.",
            status,
        )
    if status == 429:
        return AuthServiceError("Notion rate limit reached. Retry later.", 429)
    return AuthServiceError("Notion API request failed.", 502)


class NotionSourceAdapter:
    provider = NOTION_PROVIDER

    def _validate(
        self,
        workspace_id: UUID,
        owner_user_id: UUID,
        integration: UserIntegration,
        *,
        is_live: bool,
    ) -> None:
        if (
            integration.workspace_id,
            integration.user_id,
            integration.provider,
            integration.status,
        ) != (workspace_id, owner_user_id, self.provider, "connected"):
            raise AuthServiceError(
                "Connection does not belong to this workspace member.", 403
            )
        allowed = integration.live_query_enabled if is_live else integration.rag_enabled
        if not allowed:
            raise AuthServiceError("Notion source access is disabled.", 403)

    async def _page_to_dto(
        self,
        token: str,
        page: dict[str, Any],
        integration: UserIntegration,
        semaphore: asyncio.Semaphore,
    ) -> MemoryChunkDTO | None:
        page_id = str(page.get("id") or "").strip()
        if not page_id:
            return None
        title = notion_client.extract_page_title(page)
        body = ""
        async with semaphore:
            try:
                blocks = await notion_client.get_block_children(token, page_id)
                body = notion_client.extract_blocks_text(blocks)
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code in (401, 429):
                    raise
            except httpx.HTTPError:
                body = ""
        text = f"Title: {title}\n{body}".strip() if body else f"Title: {title}"
        return MemoryChunkDTO(
            source_provider=self.provider,
            external_source_id=integration.external_workspace_id,
            external_container_id=notion_client.extract_parent_id(page),
            external_item_id=page_id,
            content=text[:_MAX_PAGE_CHARS],
            metadata_json={
                "title": title,
                "url": page.get("url"),
                "last_edited_time": page.get("last_edited_time"),
            },
        )

    async def _read(
        self,
        db: Session,
        *,
        workspace_id: UUID,
        owner_user_id: UUID,
        integration: UserIntegration,
        query: str,
        limit: int,
    ) -> list[MemoryChunkDTO]:
        self._validate(workspace_id, owner_user_id, integration, is_live=bool(query))
        token = await get_valid_access_token(db, owner_user_id, self.provider)
        bounded = max(1, min(limit, 100))
        try:
            pages = await notion_client.search_pages(
                token, query=query, page_size=bounded
            )
            semaphore = asyncio.Semaphore(_MAX_CONCURRENT_BLOCK_FETCHES)
            dtos = await asyncio.gather(
                *(self._page_to_dto(token, page, integration, semaphore) for page in pages)
            )
        except httpx.HTTPStatusError as exc:
            raise _map_http_error(exc) from exc
        except httpx.HTTPError as exc:
            raise AuthServiceError("Could not reach Notion API.", 502) from exc
        return [dto for dto in dtos if dto is not None]

    async def fetch_for_index(
        self,
        db: Session,
        *,
        workspace_id: UUID,
        owner_user_id: UUID,
        integration: UserIntegration,
        limit: int = 50,
    ) -> tuple[list[MemoryChunkDTO], dict[str, Any]]:
        items = await self._read(
            db,
            workspace_id=workspace_id,
            owner_user_id=owner_user_id,
            integration=integration,
            query="",
            limit=limit,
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
        return await self._read(
            db,
            workspace_id=workspace_id,
            owner_user_id=owner_user_id,
            integration=integration,
            query=query,
            limit=min(limit, 20),
        )
