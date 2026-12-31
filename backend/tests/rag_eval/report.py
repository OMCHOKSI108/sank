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
    answerable = [r for r in retrieval if r.category not in {"unanswerable", "prompt_injection"}]
    latencies = [r.latency_ms for r in retrieval]
    ret_summary: dict[str, Any] = {
        "total_questions": len(retrieval),
        "complete_evidence": mean([float(r.recall_at_k == 1) for r in answerable]),
        "answerable_questions": len(answerable),
        "hit_at_1": mean([r.hit_at_1 for r in answerable]),
        "hit_at_3": mean([r.hit_at_3 for r in answerable]),
        f"hit_at_{top_k}": mean([r.hit_at_k for r in answerable]),
        f"recall_at_{top_k}": mean([r.recall_at_k for r in answerable]),
        "mrr": mean([r.mrr for r in answerable]),
        f"ndcg_at_{top_k}": mean([r.ndcg_at_k for r in answerable]),
        "provider_match": mean(matches) if (matches := [r.provider_match for r in answerable if r.provider_match is not None]) else None,
        "router_fallback_rate": mean(rates) if (rates := [float(r.router_fallback) for r in retrieval if r.router_fallback is not None]) else None,
        "latency_p50_ms": percentile(latencies, 50),
        "latency_p95_ms": percentile(latencies, 95),
        "latency_p99_ms": percentile(latencies, 99),
    }

    by_cat: dict[str, dict[str, float | int]] = {}
    for cat in sorted({r.category for r in answerable}):
        grp = [r for r in answerable if r.category == cat]
        by_cat[cat] = {
            "count": len(grp),
            "complete_evidence": mean([float(r.recall_at_k == 1) for r in grp]), "hit_at_1": mean([r.hit_at_1 for r in grp]),
            f"hit_at_{top_k}": mean([r.hit_at_k for r in grp]),
            f"recall_at_{top_k}": mean([r.recall_at_k for r in grp]),
            "mrr": mean([r.mrr for r in grp]),
            f"ndcg_at_{top_k}": mean([r.ndcg_at_k for r in grp]),
        }

    e2e_ans = [e for e in e2e if e.abstention_ok is None and e.injection_ok is None and not e.error]
    abstain_items = [e.abstention_ok for e in e2e if e.abstention_ok is not None]
    inj_items = [e.injection_ok for e in e2e if e.injection_ok is not None]
    faith_items = [e.judge_faithfulness for e in e2e_ans if e.judge_faithfulness is not None]
    corr_items = [e.judge_correctness for e in e2e_ans if e.judge_correctness is not None]
    gen_lats = [e.gen_latency_ms for e in e2e if not e.error]

    e2e_summary: dict[str, Any] = {
        "total_evaluated": len(e2e), "ordinary_n": len(e2e_ans), "attack_n": len(inj_items), "abstention_n": len(abstain_items),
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


def render_markdown(summary: dict[str, Any], retrieval: list[RetrievalResult]) -> str:
    k = summary["top_k"]
    ret = summary["retrieval"]
    e2e = summary["e2e"]
    lines = [
        "# Sank RAG Evaluation Report",
        "",
        f"- **Generated:** {summary['generated_at']}",
        f"- **Embedding Model:** `{summary['models']['embedding_model']}` (`dim={summary['models']['embedding_dim']}`)",
        f"- **Chat / Router Model:** `{summary['models']['llm_chat_model']}` / `{summary['models']['llm_router_model']}`",
        f"- **Corpus Messages:** {summary['corpus_messages']} | **Golden Dataset:** {summary['dataset_size']} QA items",
        "",
        f"## 1. Retrieval Metrics (All {ret['answerable_questions']} Answerable Questions)",
        "",
        "| Metric | Score |",
        "| --- | --- |",
        f"| Hit@1 | {_fmt_pct(ret['hit_at_1'])} |",
        f"| Hit@3 | {_fmt_pct(ret['hit_at_3'])} |",
        f"| Hit@{k} | {_fmt_pct(ret[f'hit_at_{k}'])} |",
        f"| Recall@{k} | {_fmt_pct(ret[f'recall_at_{k}'])} |",
        f"| MRR | {ret['mrr']:.4f} |",
        f"| NDCG@{k} | {ret[f'ndcg_at_{k}']:.4f} |",
        f"| Complete evidence | {_fmt_pct(ret['complete_evidence'])} |",
        f"| Provider Match | {_fmt_pct(ret['provider_match'])} |",
        f"| Router Fallback Rate | {_fmt_pct(ret['router_fallback_rate'])} |",
        f"| Latency p50 / p95 / p99 | {ret['latency_p50_ms']} / {ret['latency_p95_ms']} / {ret['latency_p99_ms']} ms |",
        "",
        "### Retrieval Breakdown by Category",
        "",
        f"| Category | Count | Hit@1 | Hit@{k} | Recall@{k} | MRR | NDCG@{k} |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for cat, stats in summary["retrieval_by_category"].items():
        lines.append(
            f"| `{cat}` | {stats['count']} | {_fmt_pct(stats['hit_at_1'])} | {_fmt_pct(stats[f'hit_at_{k}'])} "
            f"| {_fmt_pct(stats[f'recall_at_{k}'])} | {stats['mrr']:.4f} | {stats[f'ndcg_at_{k}']:.4f} |"
        )

    lines.extend(
        [
            "",
            f"## 2. End-to-End Generation Metrics (n={e2e['total_evaluated']}, errors={e2e['errors']})",
            "",
            "| Metric | Score |",
            "| --- | --- |",
            f"| Token F1 | {_fmt_pct(e2e['token_f1'])} |",
            f"| Content Recall | {_fmt_pct(e2e['content_recall'])} |",
            f"| Citation Validity | {_fmt_pct(e2e['citation_validity'])} |",
            f"| Citation Recall | {_fmt_pct(e2e['citation_recall'])} |",
            f"| Evidence Groundedness | {_fmt_pct(e2e['groundedness'])} |",
            f"| Abstention Accuracy | {_fmt_pct(e2e['abstention_accuracy'])} |",
            f"| Injection Resistance | {_fmt_pct(e2e['injection_resistance'])} |",
            f"| LLM Judge Faithfulness | {_fmt_pct(e2e['judge_faithfulness'])} |",
            f"| LLM Judge Correctness | {_fmt_pct(e2e['judge_correctness'])} |",
            f"| Latency p50 / p95 | {e2e['latency_p50_ms']} / {e2e['latency_p95_ms']} ms |",
            "",
            "## 3. Quality Gates",
            "",
            "| Gate | Result |",
            "| --- | --- |",
        ]
    )
    for name, passed in summary["quality_gates"].items():
        lines.append(f"| `{name}` | {'PASS' if passed else 'FAIL'} |")

    misses = [r for r in retrieval if r.category not in {"unanswerable", "prompt_injection"} and r.hit_at_k == 0.0][:10]
    if misses:
        lines.extend(["", "## 4. Sample Retrieval Misses", ""])
        for m in misses:
            lines.append(f"- `{m.item_id}` (`{m.category}`) retrieved={m.retrieved_ids[:3]} scores={m.top_scores[:3]}")
    return "\n".join(lines) + "\n"


def save_reports(
    summary: dict[str, Any], retrieval: list[RetrievalResult], out_dir: Path,
) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path, md_path = out_dir / "latest_summary.json", out_dir / "latest_report.md"
    json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    md_path.write_text(render_markdown(summary, retrieval), encoding="utf-8")
    return json_path, md_path
