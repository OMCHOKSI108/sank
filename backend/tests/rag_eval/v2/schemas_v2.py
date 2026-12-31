"""Dataclasses for v2 threaded chat corpus and 5,000-item hard RAG eval dataset."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class ThreadMessage:
    """Single message belonging to a realistic Discord or Google Chat thread."""

    external_item_id: str
    provider: str  # "discord" | "google_chat"
    external_source_id: str
    external_container_id: str  # channel or space
    thread_id: str
    reply_to_id: str | None
    author: str
    timestamp: str
    title: str
    topic: str
    content: str
    msg_kind: str  # "doc" | "reply" | "short_reply" | "outdated" | "current" | "distractor" | "injection" | "ops"
    source_url: str
    supersedes_id: str | None = None
    fact_key: str | None = None
    injection_canary: str | None = None
    is_corrupted_typo: bool = False
    meta: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
