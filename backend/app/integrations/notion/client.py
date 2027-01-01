"""Async Notion REST API client and block-to-text helpers."""

from __future__ import annotations

from typing import Any

from app.integrations.http_utils import request_with_retry
from service_constants import (
    NOTION_API_BASE,
    NOTION_API_VERSION,
    NOTION_HTTP_TIMEOUT_SECONDS,
    NOTION_SEARCH_URL,
    NOTION_USER_URL,
)

_RICH_TEXT_BLOCKS = (
    "paragraph",
    "heading_1",
    "heading_2",
    "heading_3",
    "bulleted_list_item",
    "numbered_list_item",
    "to_do",
    "toggle",
    "quote",
    "callout",
    "code",
)


def notion_headers(access_token: str) -> dict[str, str]:
    """Return standard headers for Notion REST API requests."""
    return {
        "Authorization": f"Bearer {access_token}",
        "Notion-Version": NOTION_API_VERSION,
        "Accept": "application/json",
    }


async def get_current_user(access_token: str) -> dict[str, Any]:
    """Fetch the authenticated Notion bot/user profile."""
    response = await request_with_retry(
        "GET",
        NOTION_USER_URL,
        headers=notion_headers(access_token),
        timeout=NOTION_HTTP_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    return response.json()


async def search_pages(
    access_token: str,
    *,
    query: str = "",
    page_size: int = 50,
) -> list[dict[str, Any]]:
    """Search Notion pages shared with the integration, newest edits first."""
    payload: dict[str, Any] = {
        "filter": {"value": "page", "property": "object"},
        "sort": {"direction": "descending", "timestamp": "last_edited_time"},
        "page_size": max(1, min(page_size, 100)),
    }
    if query.strip():
        payload["query"] = query.strip()
    response = await request_with_retry(
        "POST",
        NOTION_SEARCH_URL,
        headers=notion_headers(access_token),
        json_body=payload,
        timeout=NOTION_HTTP_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    return list(response.json().get("results") or [])


async def get_block_children(
    access_token: str,
    block_id: str,
    *,
    page_size: int = 100,
) -> list[dict[str, Any]]:
    """Fetch top-level child blocks for a Notion page or block."""
    response = await request_with_retry(
        "GET",
        f"{NOTION_API_BASE}/blocks/{block_id}/children",
        headers=notion_headers(access_token),
        params={"page_size": max(1, min(page_size, 100))},
        timeout=NOTION_HTTP_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    return list(response.json().get("results") or [])


def _plain_text(rich_text: Any) -> str:
    if not isinstance(rich_text, list):
        return ""
    return "".join(
        str(item.get("plain_text") or "")
        for item in rich_text
        if isinstance(item, dict)
    ).strip()


def extract_page_title(page: dict[str, Any]) -> str:
    """Extract plain-text page title from Notion page properties."""
    properties = page.get("properties")
    if isinstance(properties, dict):
        for prop in properties.values():
            if isinstance(prop, dict) and prop.get("type") == "title":
                title = _plain_text(prop.get("title"))
                if title:
                    return title
    return "Untitled page"


def extract_blocks_text(blocks: list[dict[str, Any]]) -> str:
    """Convert supported Notion blocks into concise plain text lines."""
    lines: list[str] = []
    for block in blocks:
        if not isinstance(block, dict):
            continue
        btype = str(block.get("type") or "")
        data = block.get(btype)
        if not isinstance(data, dict):
            continue
        if btype in _RICH_TEXT_BLOCKS:
            text = _plain_text(data.get("rich_text"))
            if not text:
                continue
            if btype == "to_do":
                mark = "[x]" if data.get("checked") else "[ ]"
                lines.append(f"{mark} {text}")
            elif btype in ("bulleted_list_item", "numbered_list_item"):
                lines.append(f"- {text}")
            elif btype == "quote":
                lines.append(f"> {text}")
            else:
                lines.append(text)
        elif btype in ("child_page", "child_database"):
            title = str(data.get("title") or "").strip()
            if title:
                lines.append(f"[{btype}] {title}")
        elif btype == "bookmark":
            url = str(data.get("url") or "").strip()
            if url:
                lines.append(url)
    return "\n".join(lines)


def extract_parent_id(page: dict[str, Any]) -> str | None:
    """Return parent database/page/workspace identifier if present."""
    parent = page.get("parent")
    if not isinstance(parent, dict):
        return None
    ptype = parent.get("type")
    if isinstance(ptype, str) and ptype in parent and parent[ptype] is not True:
        val = str(parent[ptype] or "").strip()
        return val or None
    return None
