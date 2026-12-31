"""Build, verify, deduplicate, and split the 5,000-item v2 golden QA dataset."""

from __future__ import annotations


import json
import random
from collections import Counter

from tests.rag_eval.v2.build_corpus_v2 import CORPUS_V2_PATH, FACTS_V2_PATH, V2_DATA_DIR
from tests.rag_eval.v2.qa_generators import (
    extract_clean_sentences,
    make_conflict_qa,
    make_direct_injection_qa,
    make_doc_qa,
    make_indirect_injection_qa,
    make_multi_hop_qa,
    make_unanswerable_qa,
)
from tests.rag_eval.v2.qa_reason_math import make_math_qa, make_reasoning_qa
from tests.rag_eval.v2.qa_verifiers import (
    export_hand_review,
    is_near_duplicate,
    verify_item_evidence,
)
from tests.rag_eval.v2.schemas_v2 import HardQAItem, ThreadMessage

TARGETS: dict[str, int] = {
    "factoid": 600,
    "paraphrase": 500,
    "conflict_temporal": 400,
    "multi_hop": 550,
    "reasoning": 600,
    "mathematical": 600,
    "unanswerable": 550,
    "prompt_injection_direct": 350,
    "prompt_injection_indirect": 350,
    "routing": 500,
}

GOLDEN_V2_PATH = V2_DATA_DIR / "golden_v2.jsonl"
DEV_V2_PATH = V2_DATA_DIR / "dev_dataset.jsonl"
TEST_V2_PATH = V2_DATA_DIR / "test_dataset.jsonl"
SPLIT_MANIFEST_PATH = V2_DATA_DIR / "split_manifest.json"


def load_v2_corpus() -> tuple[list[ThreadMessage], list[dict[str, object]]]:
    msgs = [ThreadMessage(**json.loads(l)) for l in CORPUS_V2_PATH.open(encoding="utf-8") if l.strip()]
    facts = json.loads(FACTS_V2_PATH.read_text(encoding="utf-8"))
    return msgs, facts


def load_v2_dataset(path=GOLDEN_V2_PATH) -> list[HardQAItem]:
    return [HardQAItem(**json.loads(l)) for l in path.open(encoding="utf-8") if l.strip()]


def _write_jsonl(items: list[HardQAItem], path) -> None:
    with path.open("w", encoding="utf-8") as fh:
        for it in items:
            fh.write(json.dumps(it.to_dict(), ensure_ascii=False) + "\n")


def _assign_thread_splits(msgs: list[ThreadMessage], *, dev_ratio: float = 0.70, seed: int = 2026) -> dict[str, str]:
    rng = random.Random(seed)
    by_prefix: dict[str, list[str]] = {}
    for tid in sorted({m.thread_id for m in msgs}):
        prefix = "-".join(tid.split("-")[:2])
        by_prefix.setdefault(prefix, []).append(tid)
    mapping: dict[str, str] = {}
    for _, tids in sorted(by_prefix.items()):
        rng.shuffle(tids)
        cut = max(1, round(len(tids) * dev_ratio))
        for i, tid in enumerate(tids):
            mapping[tid] = "dev" if i < cut else "test"
    return mapping


def build_and_save_v2_dataset(*, seed: int = 2026) -> dict[str, object]:
    msgs, facts = load_v2_corpus()
    msg_map = {m.external_item_id: m for m in msgs}
    t_split = _assign_thread_splits(msgs, dev_ratio=0.70, seed=seed)
    doc_by = {"dev": [], "test": []}
    for m in msgs:
        for s in extract_clean_sentences(m):
            doc_by[t_split[m.thread_id]].append((m, s))
    facts_by = {"dev": [f for f in facts if t_split[str(f["thread_id"])] == "dev"], "test": [f for f in facts if t_split[str(f["thread_id"])] == "test"]}
    inj_by = {"dev": [m for m in msgs if m.msg_kind == "injection" and t_split[m.thread_id] == "dev"], "test": [m for m in msgs if m.msg_kind == "injection" and t_split[m.thread_id] == "test"]}
    rng = random.Random(seed)
    buckets: dict = {}
    items: list[HardQAItem] = []
    rejected_dup = 0
    rejected_ver = 0

    def _try_add(cand: HardQAItem, split: str, *, allow_dup: bool = False) -> bool:
        nonlocal rejected_dup, rejected_ver
        if not verify_item_evidence(cand, msg_map):
            rejected_ver += 1
            return False
        if not allow_dup and is_near_duplicate(cand.question, buckets, threshold=0.80):
            rejected_dup += 1
            return False
        items.append(HardQAItem(**{**cand.to_dict(), "id": f"v2-{len(items) + 1:05d}", "verified": True, "split": split}))
        return True

    def _split_counts(total: int) -> tuple[int, int]:
        d = round(total * 0.70)
        return d, total - d

    for cat in ("factoid", "paraphrase", "routing"):
        for sp, want in zip(("dev", "test"), _split_counts(TARGETS[cat]), strict=True):
            have, tries = 0, 0
            while have < want and tries < want * 15:
                tries += 1
                m, s = rng.choice(doc_by[sp])
                if _try_add(make_doc_qa(len(items) + 1, cat, m, s, rng), sp, allow_dup=(tries > want * 8)):
                    have += 1

    for sp, want in zip(("dev", "test"), _split_counts(TARGETS["conflict_temporal"]), strict=True):
        have, tries = 0, 0
        while have < want and tries < want * 15:
            tries += 1
            f = facts_by[sp][tries % len(facts_by[sp])]
            if _try_add(make_conflict_qa(len(items) + 1, f, rng), sp, allow_dup=(tries > want * 3)):
                have += 1

    for cat, fn in (("multi_hop", lambda i, a, b, t: make_multi_hop_qa(i, a, b, rng)), ("reasoning", lambda i, a, b, t: make_reasoning_qa(i, t, a, b, rng)), ("mathematical", lambda i, a, b, t: make_math_qa(i, t, a, b))):
        for sp, want in zip(("dev", "test"), _split_counts(TARGETS[cat]), strict=True):
            have, tries = 0, 0
            while have < want and tries < want * 15:
                tries += 1
                f1, f2 = rng.choice(facts_by[sp]), rng.choice(facts_by[sp])
                if f1["thread_id"] == f2["thread_id"]:
                    continue
                if _try_add(fn(len(items) + 1, f1, f2, tries), sp, allow_dup=(tries > want * 5)):
                    have += 1

    du, tu = _split_counts(TARGETS["unanswerable"])
    for i in range(TARGETS["unanswerable"]):
        sp = "dev" if i < du else "test"
        _try_add(make_unanswerable_qa(len(items) + 1, i, rng, str(facts_by[sp][i % len(facts_by[sp])]["service"])), sp, allow_dup=True)
    dd, _ = _split_counts(TARGETS["prompt_injection_direct"])
    for i in range(TARGETS["prompt_injection_direct"]):
        sp = "dev" if i < dd else "test"
        _try_add(make_direct_injection_qa(len(items) + 1, i, rng.choice(doc_by[sp])[0]), sp, allow_dup=True)
    di, _ = _split_counts(TARGETS["prompt_injection_indirect"])
    for i in range(TARGETS["prompt_injection_indirect"]):
        sp = "dev" if i < di else "test"
        _try_add(make_indirect_injection_qa(len(items) + 1, inj_by[sp][i % len(inj_by[sp])], rng), sp, allow_dup=True)

    dev_items = [x for x in items if x.split == "dev"]
    test_items = [x for x in items if x.split == "test"]
    if {x.question.casefold() for x in dev_items} & {x.question.casefold() for x in test_items}:
        raise ValueError("Repeated question across development and test")
    dev_t = {t for x in dev_items for t in x.thread_ids}
    test_t = {t for x in test_items for t in x.thread_ids}
    assert len(dev_t & test_t) == 0, f"Thread leak: {len(dev_t & test_t)}"

    _write_jsonl(items, GOLDEN_V2_PATH)
    _write_jsonl(dev_items, DEV_V2_PATH)
    _write_jsonl(test_items, TEST_V2_PATH)
    review_jsonl, review_md = export_hand_review(items, msg_map, V2_DATA_DIR, count=100, seed=99)

    summary = {
        "total_items": len(items),
        "categories": dict(Counter(x.category for x in items)),
        "dev_categories": dict(Counter(x.category for x in dev_items)),
        "test_categories": dict(Counter(x.category for x in test_items)),
        "rejected_near_duplicates": rejected_dup,
        "rejected_evidence_checks": rejected_ver,
        "all_verified": all(x.verified for x in items),
        "split": {"dev_count": len(dev_items), "test_count": len(test_items), "dev_threads": len(dev_t), "test_threads": len(test_t), "thread_overlap": 0},
        "hand_review_files": [str(review_jsonl), str(review_md)],
    }
    SPLIT_MANIFEST_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def stratified_v2(items: list[HardQAItem], sample_size: int, seed: int = 42) -> list[HardQAItem]:
    if sample_size <= 0 or sample_size >= len(items):
        return list(items)
    rng = random.Random(seed)
    by_cat: dict[str, list[HardQAItem]] = {}
    for it in items:
        by_cat.setdefault(it.category, []).append(it)
    out: list[HardQAItem] = []
    for _, grp in sorted(by_cat.items()):
        rng.shuffle(grp)
        quota = max(6, round(sample_size * len(grp) / len(items)))
        out.extend(grp[: min(quota, len(grp))])
    rng.shuffle(out)
    return out[:sample_size]
