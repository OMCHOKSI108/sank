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
