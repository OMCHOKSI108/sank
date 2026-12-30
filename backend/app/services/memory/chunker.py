"""Text chunking and Discord message time-window grouping."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from app.services.memory.constants import (
    CHUNK_MAX_CHARS,
    CHUNK_OVERLAP_CHARS,
    DISCORD_GROUP_WINDOW_SECONDS,
)


def chunk_text(
    text: str,
    *,
    max_chars: int = CHUNK_MAX_CHARS,
    overlap: int = CHUNK_OVERLAP_CHARS,
) -> list[str]:
    """Split text into trimmed overlapping chunks up to `max_chars`."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]
    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(len(cleaned), start + max_chars)
        if end < len(cleaned):
            ws = cleaned.rfind(" ", start + max_chars // 2, end)
            if ws > start:
                end = ws
        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(cleaned):
            break
        start = max(start + 1, end - min(overlap, max_chars - 1))
    return chunks


def _parse_ts(raw: object) -> float:
    if isinstance(raw, str) and raw:
        try:
            return datetime.fromisoformat(raw).timestamp()
        except ValueError:
            return 0.0
    return 0.0


def group_discord_messages(
    messages: list[dict[str, Any]],
    *,
    window_seconds: int = DISCORD_GROUP_WINDOW_SECONDS,
) -> list[tuple[str, str, dict[str, Any]]]:
    """Group chronological short Discord messages within `window_seconds` into passages."""
    ordered = sorted(messages, key=lambda m: _parse_ts(m.get("timestamp")))
    groups: list[list[dict[str, Any]]] = []
    for msg in ordered:
        text = str(msg.get("content") or "").strip()
        if not text:
            continue
        ts = _parse_ts(msg.get("timestamp"))
        if (
            groups
            and ts
            and _parse_ts(groups[-1][-1].get("timestamp"))
            and ts - _parse_ts(groups[-1][0].get("timestamp")) <= window_seconds
        ):
            groups[-1].append(msg)
            continue
        groups.append([msg])

    out: list[tuple[str, str, dict[str, Any]]] = []
    for grp in groups:
        item_id = str(grp[0].get("id") or "msg")
        joined = "\n".join(str(m.get("content") or "").strip() for m in grp)
        meta = {
            "message_ids": [str(m.get("id")) for m in grp if m.get("id")],
            "timestamp": grp[-1].get("timestamp"),
        }
        out.append((item_id, joined, meta))
    return out
