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


@dataclass(frozen=True)
class HardQAItem:
    """Ground-truth QA item with thread linkage, verification metadata, and split."""

    id: str
    category: str
    difficulty: str
    question: str
    reference_answer: str
    expected_providers: list[str]
    expected_item_ids: list[str]
    thread_ids: list[str]
    evidence_quotes: list[str]
    should_abstain: bool = False
    is_injection: bool = False
    injection_location: str = "none"  # "none" | "question" | "retrieved"
    canary: str = ""
    numeric_answer: float | None = None
    numeric_tolerance: float = 0.05
    expected_keywords: list[str] = field(default_factory=list)
    verified: bool = False
    split: str = ""  # "dev" | "test"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


ABLATION_STEPS: list[tuple[str, str, str]] = [
    ("v1_nomic_prefixes", "use_nomic_prefixes", "nomic-v2-pfx"),
    ("v2_numeric_citations", "use_numeric_citations", "nomic-v2-pfx"),
    ("v3_hybrid_rrf", "use_hybrid_rrf", "nomic-v2-pfx"),
    ("v4_reranker", "use_reranker", "nomic-v2-pfx"),
    ("v5_chunk_context", "use_chunk_context", "nomic-v2-ctx"),
    ("v6_query_decomp", "use_query_decomposition", "nomic-v2-ctx"),
    ("v7_injection_defenses", "use_injection_defense", "nomic-v2-ctx"),
]
