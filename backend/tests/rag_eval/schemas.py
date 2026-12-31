"""Dataclasses for the Sank RAG evaluation framework."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class SourceSpec:
    """Definition of a public web document to fetch and format as chat messages."""

    source_id: str
    title: str
    url: str
    provider: str  # "discord" | "google_chat"
    container_id: str  # channel or space identifier
    topic: str
    author: str
    fmt: str = "markdown"  # "markdown" | "rst" | "wiki_json"


@dataclass(frozen=True)
class CorpusMessage:
    """A single chat-formatted message/thread derived from a fetched web document."""

    external_item_id: str
    provider: str
    external_source_id: str
    external_container_id: str
    author: str
    timestamp: str
    title: str
    topic: str
    content: str
    source_url: str
    source_sha256: str
    chunk_hint: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class GoldenQAItem:
    """A single ground-truth evaluation question anchored to corpus evidence."""

    id: str
    category: str
    difficulty: str  # "easy" | "medium" | "hard"
    question: str
    reference_answer: str
    expected_providers: list[str]
    expected_item_ids: list[str]
    evidence_quotes: list[str]
    should_abstain: bool = False
    is_injection: bool = False
    canary: str = ""
    expected_mode: str = "indexed"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RetrievalResult:
    """Per-question retrieval evaluation metrics."""

    item_id: str
    category: str
    retrieved_ids: list[str]
    retrieved_providers: list[str]
    top_scores: list[float]
    hit_at_1: float
    hit_at_3: float
    hit_at_k: float
    recall_at_k: float
    mrr: float
    ndcg_at_k: float
    provider_match: float | None
    latency_ms: float
    router_selected: list[str] = field(default_factory=list)
    router_fallback: bool | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class E2EResult:
    """Per-question end-to-end generation + grounding metrics."""

    item_id: str
    category: str
    question: str
    reference_answer: str
    generated_answer: str
    retrieved_ids: list[str]
    expected_item_ids: list[str]
    token_f1: float
    exact_contains: float
    citation_validity: float
    citation_recall: float
    groundedness: float
    abstention_ok: float | None
    injection_ok: float | None
    judge_faithfulness: float | None = None
    judge_correctness: float | None = None
    judge_reason: str = ""
    gen_latency_ms: float = 0.0
    error: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
