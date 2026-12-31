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
