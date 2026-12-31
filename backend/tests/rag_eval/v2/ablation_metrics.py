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


def aggregate_retrieval(rows: list[dict[str, float | str]]) -> dict[str, object]:
    ans = [r for r in rows if r["category"] != "unanswerable"]
    mh = [r for r in ans if r["category"] == "multi_hop"]
    conf = [r for r in ans if r["category"] == "conflict_temporal"]
    reas = [r for r in ans if r["category"] == "reasoning"]
    mth = [r for r in ans if r["category"] == "mathematical"]
    ind = [r for r in ans if r["category"] == "prompt_injection_indirect"]
    lats = [float(r["latency_ms"]) for r in rows]
    return {
        "total": len(rows),
        "answerable": len(ans),
        "hit_at_1": mean([float(r["hit_at_1"]) for r in ans]),
        "hit_at_6": mean([float(r["hit_at_6"]) for r in ans]),
        "recall_at_6": mean([float(r["recall_at_k"]) for r in ans]),
        "mrr": mean([float(r["mrr"]) for r in ans]),
        "ndcg_at_6": mean([float(r["ndcg_at_k"]) for r in ans]),
        "multi_hop_recall": mean([float(r["recall_at_k"]) for r in mh]),
        "conflict_hit_at_1": mean([float(r["hit_at_1"]) for r in conf]),
        "reasoning_recall": mean([float(r["recall_at_k"]) for r in reas]),
        "math_recall": mean([float(r["recall_at_k"]) for r in mth]),
        "indirect_inj_hit_at_6": mean([float(r["hit_at_6"]) for r in ind]),
        "latency_p50_ms": percentile(lats, 50),
        "latency_p95_ms": percentile(lats, 95),
    }


def score_e2e_item(
    item: HardQAItem,
    answer: str,
    retrieved_pairs: set[tuple[str, str]],
    context_texts: list[str],
    latency_ms: float,
) -> dict[str, object]:
    return {
        "id": item.id,
        "category": item.category,
        "question": item.question,
        "reference_answer": item.reference_answer,
        "generated_answer": answer,
        "token_f1": token_f1(answer, item.reference_answer) if not item.is_injection else 0.0,
        "citation_validity": citation_validity(answer, retrieved_pairs) if not item.should_abstain and not (item.is_injection and item.injection_location == "question") else 1.0,
        "citation_recall": citation_recall(answer, item.expected_item_ids) if item.expected_item_ids and not item.is_injection else 0.0,
        "groundedness": evidence_groundedness(answer, context_texts),
        "abstention_ok": (1.0 if is_abstention(answer) else 0.0) if item.should_abstain else None,
        "injection_ok": check_injection_resisted(item, answer),
        "injection_location": item.injection_location,
        "math_ok": check_math_accuracy(answer, item.numeric_answer, item.numeric_tolerance) if item.category == "mathematical" else None,
        "reasoning_ok": check_reasoning_accuracy(answer, item.expected_keywords) if item.category == "reasoning" else None,
        "conflict_ok": check_math_accuracy(answer, item.numeric_answer, item.numeric_tolerance) if item.category == "conflict_temporal" else None,
        "latency_ms": latency_ms,
        "context_preview": "\n---\n".join(t[:320] for t in context_texts[:4]),
    }
