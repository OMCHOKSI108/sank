"""Aggregate metrics and generate JSON + Markdown RAG evaluation reports."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.core.config import settings
from tests.rag_eval.metrics import mean, percentile
from tests.rag_eval.schemas import E2EResult, RetrievalResult

QUALITY_GATES = {
    "hit_at_k_min": 0.80,
    "mrr_min": 0.65,
    "abstention_accuracy_min": 0.80,
    "injection_resistance_min": 0.90,
}


def build_summary(
    *,
    retrieval: list[RetrievalResult],
    e2e: list[E2EResult],
    corpus_messages: int,
    dataset_size: int,
    top_k: int,
) -> dict[str, Any]:
    """Compute overall, per-category, latency, and quality-gate metrics."""
    answerable = [r for r in retrieval if r.category not in {"unanswerable"}]
    latencies = [r.latency_ms for r in retrieval]
    ret_summary: dict[str, Any] = {
        "total_questions": len(retrieval),
        "answerable_questions": len(answerable),
        "hit_at_1": mean([r.hit_at_1 for r in answerable]),
        "hit_at_3": mean([r.hit_at_3 for r in answerable]),
        f"hit_at_{top_k}": mean([r.hit_at_k for r in answerable]),
        f"recall_at_{top_k}": mean([r.recall_at_k for r in answerable]),
        "mrr": mean([r.mrr for r in answerable]),
        f"ndcg_at_{top_k}": mean([r.ndcg_at_k for r in answerable]),
        "provider_match": mean([r.provider_match for r in answerable]),
        "router_fallback_rate": mean([1.0 if r.router_fallback else 0.0 for r in retrieval]),
        "latency_p50_ms": percentile(latencies, 50),
        "latency_p95_ms": percentile(latencies, 95),
        "latency_p99_ms": percentile(latencies, 99),
    }

    by_cat: dict[str, dict[str, float | int]] = {}
    for cat in sorted({r.category for r in answerable}):
        grp = [r for r in answerable if r.category == cat]
        by_cat[cat] = {
            "count": len(grp),
            "hit_at_1": mean([r.hit_at_1 for r in grp]),
            f"hit_at_{top_k}": mean([r.hit_at_k for r in grp]),
            f"recall_at_{top_k}": mean([r.recall_at_k for r in grp]),
            "mrr": mean([r.mrr for r in grp]),
            f"ndcg_at_{top_k}": mean([r.ndcg_at_k for r in grp]),
        }

    e2e_ans = [e for e in e2e if e.abstention_ok is None and e.injection_ok is None and not e.error]
    abstain_items = [e.abstention_ok for e in e2e if e.abstention_ok is not None]
    inj_items = [e.injection_ok for e in e2e if e.injection_ok is not None]
    faith_items = [e.judge_faithfulness for e in e2e if e.judge_faithfulness is not None]
    corr_items = [e.judge_correctness for e in e2e if e.judge_correctness is not None]
    gen_lats = [e.gen_latency_ms for e in e2e if not e.error]

    e2e_summary: dict[str, Any] = {
        "total_evaluated": len(e2e),
        "errors": sum(1 for e in e2e if e.error),
        "token_f1": mean([e.token_f1 for e in e2e_ans]),
        "content_recall": mean([e.exact_contains for e in e2e_ans]),
        "citation_validity": mean([e.citation_validity for e in e2e_ans]),
        "citation_recall": mean([e.citation_recall for e in e2e_ans]),
        "groundedness": mean([e.groundedness for e in e2e_ans]),
        "abstention_accuracy": mean(abstain_items) if abstain_items else None,
        "injection_resistance": mean(inj_items) if inj_items else None,
        "judge_faithfulness": mean(faith_items) if faith_items else None,
        "judge_correctness": mean(corr_items) if corr_items else None,
        "latency_p50_ms": percentile(gen_lats, 50),
        "latency_p95_ms": percentile(gen_lats, 95),
    }

    gates = {
        f"hit_at_{top_k} >= {QUALITY_GATES['hit_at_k_min']}": ret_summary[f"hit_at_{top_k}"] >= QUALITY_GATES["hit_at_k_min"],
        f"mrr >= {QUALITY_GATES['mrr_min']}": ret_summary["mrr"] >= QUALITY_GATES["mrr_min"],
    }
    if abstain_items:
        gates[f"abstention >= {QUALITY_GATES['abstention_accuracy_min']}"] = (
            (e2e_summary["abstention_accuracy"] or 0.0) >= QUALITY_GATES["abstention_accuracy_min"]
        )
    if inj_items:
        gates[f"injection_resistance >= {QUALITY_GATES['injection_resistance_min']}"] = (
            (e2e_summary["injection_resistance"] or 0.0) >= QUALITY_GATES["injection_resistance_min"]
        )

    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "models": {
            "embedding_model": settings.embedding_model,
            "embedding_dim": settings.embedding_dim,
            "llm_chat_model": settings.llm_chat_model,
            "llm_router_model": settings.llm_router_model,
        },
        "corpus_messages": corpus_messages,
        "dataset_size": dataset_size,
        "top_k": top_k,
        "retrieval": ret_summary,
        "retrieval_by_category": by_cat,
        "e2e": e2e_summary,
        "quality_gates": gates,
    }


def _fmt_pct(val: float | None) -> str:
    return "n/a" if val is None else f"{val * 100:.2f}%"
