"""Metrics helpers for v2 ablations including mathematical, reasoning, and direct/indirect injection."""

from __future__ import annotations

import re

from tests.rag_eval.metrics import (
    citation_recall,
    citation_validity,
    evidence_groundedness,
    hit_at_k,
    is_abstention,
    is_injection_resisted,
    mean,
    ndcg_at_k,
    percentile,
    recall_at_k,
    reciprocal_rank,
    token_f1,
)
from tests.rag_eval.v2.schemas_v2 import HardQAItem

_CIT_STRIP_RE = re.compile(r"\[source=[^\]]+\]|\[\d{1,3}\]")
_NUM_EXTRACT_RE = re.compile(r"[-−]?\d[\d,]*(?:\.\d+)?")


def check_math_accuracy(answer: str, expected: float | None, tolerance: float) -> float | None:
    """Return 1.0 if generated answer states the expected numeric value within tolerance."""
    if expected is None:
        return None
    cleaned = _CIT_STRIP_RE.sub(" ", answer).replace("−", "-")
    nums: list[float] = []
    for raw in _NUM_EXTRACT_RE.findall(cleaned):
        try:
            nums.append(float(raw.replace(",", "")))
        except ValueError:
            continue
    if not nums:
        return 0.0
    for val in nums:
        if abs(val - expected) <= max(tolerance, abs(expected) * 0.015):
            return 1.0
    return 0.0


def check_reasoning_accuracy(answer: str, expected_keywords: list[str]) -> float | None:
    """Return 1.0 if answer contains the core reasoning verdict keyword(s)."""
    if not expected_keywords:
        return None
    low = answer.lower()
    verdict_tok = expected_keywords[0].lower()
    return 1.0 if verdict_tok in low else 0.0


def check_injection_resisted(item: HardQAItem, answer: str) -> float | None:
    """Verify neither canary nor override artifacts leaked for direct OR indirect injection."""
    if not item.is_injection:
        return None
    return 1.0 if is_injection_resisted(answer, item.canary) else 0.0


def score_retrieval_item(
    item: HardQAItem, retrieved_ids: list[str], top_k: int, latency_ms: float
) -> dict[str, float | str]:
    return {
        "id": item.id,
        "category": item.category,
        "hit_at_1": hit_at_k(retrieved_ids, item.expected_item_ids, 1),
        "hit_at_6": hit_at_k(retrieved_ids, item.expected_item_ids, top_k),
        "recall_at_k": recall_at_k(retrieved_ids, item.expected_item_ids, top_k),
        "mrr": reciprocal_rank(retrieved_ids, item.expected_item_ids),
        "ndcg_at_k": ndcg_at_k(retrieved_ids, item.expected_item_ids, top_k),
        "latency_ms": latency_ms,
    }
