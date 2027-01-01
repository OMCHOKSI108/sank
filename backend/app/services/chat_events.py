"""Per-(workspace, user) in-process SSE event hub for live chat history updates."""

from __future__ import annotations

import asyncio
import json
from collections import defaultdict
from collections.abc import AsyncIterator
from typing import Any
from uuid import UUID

_SUBSCRIBERS: dict[tuple[UUID, UUID], set[asyncio.Queue[str]]] = defaultdict(set)


def publish_chat_event(
    workspace_id: UUID,
    owner_user_id: UUID,
    event: str,
    payload: dict[str, Any],
) -> None:
    """Broadcast a lightweight invalidation/update event to one user's open tabs."""
    frame = f"event: {event}\ndata: {json.dumps(payload, default=str)}\n\n"
    key = (workspace_id, owner_user_id)
    for queue in list(_SUBSCRIBERS.get(key, ())):
        try:
            queue.put_nowait(frame)
        except asyncio.QueueFull:
            pass


async def subscribe_chat_events(
    workspace_id: UUID,
    owner_user_id: UUID,
) -> AsyncIterator[str]:
    """Yield live SSE events (plus keepalive pings) scoped strictly to one user."""
    queue: asyncio.Queue[str] = asyncio.Queue(maxsize=64)
    key = (workspace_id, owner_user_id)
    _SUBSCRIBERS[key].add(queue)
    try:
        yield f"event: connected\ndata: {json.dumps({'ok': True})}\n\n"
        while True:
            try:
                frame = await asyncio.wait_for(queue.get(), timeout=20.0)
                yield frame
            except TimeoutError:
                yield ": ping\n\n"
    finally:
        subs = _SUBSCRIBERS.get(key)
        if subs is not None:
            subs.discard(queue)
            if not subs:
                _SUBSCRIBERS.pop(key, None)
