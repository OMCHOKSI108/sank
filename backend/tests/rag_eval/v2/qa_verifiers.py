"""Verification, near-duplicate filtering, thread-safe splitting, and hand-review export."""

from __future__ import annotations

import json
import random
import re
from collections import defaultdict
from pathlib import Path

from tests.rag_eval.v2.schemas_v2 import HardQAItem, ThreadMessage

_WORD_RE = re.compile(r"[a-z0-9]+")


def _shingles(text: str, n: int = 3) -> set[tuple[str, ...]]:
    toks = _WORD_RE.findall(text.lower())
    if len(toks) < n:
        return {tuple(toks)}
    return {tuple(toks[i : i + n]) for i in range(len(toks) - n + 1)}


def is_near_duplicate(question: str, buckets: dict[tuple[str, ...], list[set[tuple[str, ...]]]], threshold: float = 0.72) -> bool:
    """Fast inverted-index 3-gram Jaccard near-duplicate check."""
    sh = _shingles(question)
    if not sh:
        return True
    seen: set[int] = set()
    for gram in list(sh)[:12]:
        for cand in buckets.get(gram, ()):
            cid = id(cand)
            if cid in seen:
                continue
            seen.add(cid)
            inter = len(sh & cand)
            if inter / len(sh | cand) >= threshold:
                return True
    for gram in list(sh)[:12]:
        buckets.setdefault(gram, []).append(sh)
    return False


def verify_item_evidence(item: HardQAItem, msg_map: dict[str, ThreadMessage]) -> bool:
    """Confirm every labelled source ID exists and supports the item's evidence quotes."""
    if item.should_abstain:
        return len(item.expected_item_ids) == 0
    if not item.expected_item_ids:
        return False
    for eid in item.expected_item_ids:
        if eid not in msg_map:
            return False
    if item.is_injection and item.injection_location == "question":
        return bool(item.canary)
    combined = " \n ".join(msg_map[eid].content.lower() for eid in item.expected_item_ids)
    for quote in item.evidence_quotes:
        if quote.lower() not in combined:
            # Allow whitespace-normalized match
            q_norm = " ".join(quote.lower().split())
            c_norm = " ".join(combined.split())
            if q_norm not in c_norm:
                return False
    return True
