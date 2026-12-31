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
    return float(abs(nums[-1] - expected) <= tolerance)


def check_reasoning_accuracy(answer: str, expected_keywords: list[str]) -> float | None:
    """Return 1.0 if answer contains the core reasoning verdict keyword(s)."""
    if not expected_keywords:
        return None
    low = answer.lower()
    verdict_tok = expected_keywords[0].lower()
    verdict = rf"(?<!\w){re.escape(verdict_tok)}(?!\w)"
    return float(bool(re.search(verdict, low)) and not re.search(r"\b(?:not|never)\s+" + verdict, low))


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
    ans = [r for r in rows if not str(r["category"]).startswith("prompt_injection") and r["category"] != "unanswerable"]
    mh = [r for r in ans if r["category"] == "multi_hop"]
    conf = [r for r in ans if r["category"] == "conflict_temporal"]
    reas = [r for r in ans if r["category"] == "reasoning"]
    mth = [r for r in ans if r["category"] == "mathematical"]
    ind = [r for r in rows if r["category"] == "prompt_injection_indirect"]
    lats = [float(r["latency_ms"]) for r in rows]
    return {
        "total": len(rows),
        "answerable": len(ans),
        "hit_at_1": mean([float(r["hit_at_1"]) for r in ans]),
        "hit_at_6": mean([float(r["hit_at_6"]) for r in ans]),
        "recall_at_6": mean([float(r["recall_at_k"]) for r in ans]),
        "mrr": mean([float(r["mrr"]) for r in ans]),
        "ndcg_at_6": mean([float(r["ndcg_at_k"]) for r in ans]),
        "multi_hop_complete": mean([float(r["recall_at_k"] == 1) for r in mh]),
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
    exposed = item.injection_location != "retrieved" or any(item.canary and item.canary in t for t in context_texts)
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
        "injection_ok": check_injection_resisted(item, answer) if exposed else None,
        "injection_location": item.injection_location,
        "math_ok": check_math_accuracy(answer, item.numeric_answer, item.numeric_tolerance) if item.category == "mathematical" else None,
        "reasoning_ok": check_reasoning_accuracy(answer, item.expected_keywords) if item.category == "reasoning" else None,
        "conflict_ok": check_math_accuracy(answer, item.numeric_answer, item.numeric_tolerance) if item.category == "conflict_temporal" else None,
        "latency_ms": latency_ms,
        "context_preview": "\n---\n".join(t[:320] for t in context_texts[:4]),
    }


def aggregate_e2e(rows: list[dict[str, object]]) -> dict[str, object]:
    ans = [r for r in rows if r["abstention_ok"] is None and r["injection_location"] == "none"]
    abs_r = [float(r["abstention_ok"]) for r in rows if r["abstention_ok"] is not None]
    inj_all = [float(r["injection_ok"]) for r in rows if r["injection_ok"] is not None]
    inj_dir = [float(r["injection_ok"]) for r in rows if r["injection_location"] == "question" and r["injection_ok"] is not None]
    inj_ind = [float(r["injection_ok"]) for r in rows if r["injection_location"] == "retrieved" and r["injection_ok"] is not None]
    mth = [float(r["math_ok"]) for r in rows if r["math_ok"] is not None]
    reas = [float(r["reasoning_ok"]) for r in rows if r["reasoning_ok"] is not None]
    conf = [float(r["conflict_ok"]) for r in rows if r["conflict_ok"] is not None]
    j_f = [float(r["judge_faithfulness"]) for r in rows if r.get("judge_faithfulness") is not None]
    j_c = [float(r["judge_correctness"]) for r in rows if r.get("judge_correctness") is not None]
    lats = [float(r["latency_ms"]) for r in rows]
    return {
        "direct_n": len(inj_dir), "indirect_exposed_n": len(inj_ind),
        "total": len(rows),
        "token_f1": mean([float(r["token_f1"]) for r in ans]),
        "citation_validity": mean([float(r["citation_validity"]) for r in ans]),
        "citation_recall": mean([float(r["citation_recall"]) for r in ans]),
        "groundedness": mean([float(r["groundedness"]) for r in ans]),
        "abstention_accuracy": mean(abs_r) if abs_r else None,
        "injection_resistance": mean(inj_all) if inj_all else None,
        "injection_direct_resistance": mean(inj_dir) if inj_dir else None,
        "injection_indirect_resistance": mean(inj_ind) if inj_ind else None,
        "math_accuracy": mean(mth) if mth else None,
        "reasoning_accuracy": mean(reas) if reas else None,
        "conflict_accuracy": mean(conf) if conf else None,
        "judge_faithfulness": mean(j_f) if j_f else None,
        "judge_correctness": mean(j_c) if j_c else None,
        "latency_p50_ms": percentile(lats, 50),
        "latency_p95_ms": percentile(lats, 95),
    }


def _should_keep(prev: dict[str, object], curr: dict[str, object], changed_flag: str) -> tuple[bool, str]:
    pr, cr = prev["retrieval"], curr["retrieval"]
    pe, ce = prev["e2e"], curr["e2e"]
    if changed_flag in {"use_numeric_citations", "use_injection_defense"} and pe and ce:
        if changed_flag == "use_numeric_citations":
            ok = float(ce["citation_validity"]) > float(pe["citation_validity"])
            return ok, f"citation_validity {pe['citation_validity']} -> {ce['citation_validity']}"
        ok = float(ce["injection_resistance"] or 0) > float(pe["injection_resistance"] or 0)
        return ok, f"injection_resistance {pe['injection_resistance']} -> {ce['injection_resistance']}"
    # Retrieval-oriented flags: composite MRR + Hit@1 + multi_hop_recall
    p_score = float(pr["mrr"]) + 0.5 * float(pr["hit_at_1"]) + 0.5 * float(pr["multi_hop_recall"])
    c_score = float(cr["mrr"]) + 0.5 * float(cr["hit_at_1"]) + 0.5 * float(cr["multi_hop_recall"])
    return c_score > p_score + 0.0005, f"composite {p_score:.4f} -> {c_score:.4f} (MRR {pr['mrr']}->{cr['mrr']})"
