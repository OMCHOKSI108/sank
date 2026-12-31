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
