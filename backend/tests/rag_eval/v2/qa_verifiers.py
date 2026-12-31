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


def group_split_by_thread(
    items: list[HardQAItem],
    *,
    dev_ratio: float = 0.70,
    seed: int = 2026,
) -> tuple[list[HardQAItem], list[HardQAItem], dict[str, object]]:
    """Split items into dev (70%) and test (30%) keeping shared threads strictly together."""
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for it in items:
        tids = it.thread_ids or [it.id]
        for other in tids[1:]:
            union(tids[0], other)

    groups: dict[str, list[HardQAItem]] = defaultdict(list)
    for it in items:
        root = find((it.thread_ids or [it.id])[0])
        groups[root].append(it)

    rng = random.Random(seed)
    group_keys = list(groups.keys())
    rng.shuffle(group_keys)
    # Sort largest components first only? Shuffled random order gives balanced ratios across categories.
    target_dev = int(len(items) * dev_ratio)
    dev_items: list[HardQAItem] = []
    test_items: list[HardQAItem] = []
    for key in group_keys:
        bucket = groups[key]
        if len(dev_items) + len(bucket) <= target_dev or not test_items:
            dev_items.extend(HardQAItem(**{**x.to_dict(), "split": "dev"}) for x in bucket)
        else:
            test_items.extend(HardQAItem(**{**x.to_dict(), "split": "test"}) for x in bucket)

    dev_threads = {t for x in dev_items for t in x.thread_ids}
    test_threads = {t for x in test_items for t in x.thread_ids}
    overlap = dev_threads & test_threads
    stats = {
        "total": len(items),
        "dev_count": len(dev_items),
        "test_count": len(test_items),
        "dev_ratio": round(len(dev_items) / len(items), 4),
        "dev_threads": len(dev_threads),
        "test_threads": len(test_threads),
        "thread_overlap": len(overlap),
    }
    assert len(overlap) == 0, f"Thread leakage detected: {len(overlap)} shared threads"
    return dev_items, test_items, stats


def export_hand_review(
    items: list[HardQAItem],
    msg_map: dict[str, ThreadMessage],
    out_dir: Path,
    *,
    count: int = 100,
    seed: int = 99,
) -> tuple[Path, Path]:
    """Export 100 random stratified items for human verification."""
    rng = random.Random(seed)
    by_cat: dict[str, list[HardQAItem]] = defaultdict(list)
    for it in items:
        by_cat[it.category].append(it)
    sample: list[HardQAItem] = []
    for _, grp in sorted(by_cat.items()):
        rng.shuffle(grp)
        quota = max(4, round(count * len(grp) / len(items)))
        sample.extend(grp[: min(quota, len(grp))])
    rng.shuffle(sample)
    sample = sample[:count]

    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / "hand_review_100.jsonl"
    md_path = out_dir / "hand_review_100.md"
    with jsonl_path.open("w", encoding="utf-8") as fh:
        for it in sample:
            fh.write(json.dumps({
                **it.to_dict(),
                "source_excerpts": {eid: msg_map[eid].content[:320] for eid in it.expected_item_ids if eid in msg_map},
            }, ensure_ascii=False) + "\n")

    lines = [
        "# 100-Item Random Hand-Review Sample (v2 Golden Dataset)",
        "",
        "Check each item's question, gold answer, and labelled source excerpt. Mark `[x] Agree` or `[x] Disagree`.",
        "",
    ]
    for i, it in enumerate(sample, start=1):
        lines.extend([
            f"## {i}. `{it.id}` — `{it.category}` (`{it.split}`, `{it.difficulty}`)",
            f"- **Question:** {it.question}",
            f"- **Reference Answer:** {it.reference_answer}",
            f"- **Source IDs:** {it.expected_item_ids or '*(none — unanswerable)*'}",
            f"- **Numeric Answer:** `{it.numeric_answer}`" if it.numeric_answer is not None else f"- **Verified:** `{it.verified}`",
        ])
        for eid in it.expected_item_ids:
            if eid in msg_map:
                lines.append(f"  - `{eid}`: {msg_map[eid].content[:280]}")
        lines.extend(["- **Review:** `[ ] Agree`  `[ ] Disagree`  Notes: ________", ""])
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return jsonl_path, md_path
