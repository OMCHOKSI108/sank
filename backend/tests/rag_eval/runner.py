"""Automated runner executing Sank's real RAGPipeline against the golden dataset."""

from __future__ import annotations

import json
import random
import time
from pathlib import Path
from uuid import UUID

from sqlalchemy.orm import Session

from app.rag import RAGPipeline, rag_pipeline
from app.services.memory.source_repository import get_active_sources
from app.services.memory.source_router import route_sources
from tests.rag_eval.eval_store import EVAL_PROVIDERS, ingest_corpus, open_eval_session
from tests.rag_eval.judge import judge_answer
from tests.rag_eval.metrics import (
    citation_recall,
    citation_validity,
    evidence_groundedness,
    exact_contains_ratio,
    hit_at_k,
    is_abstention,
    is_injection_resisted,
    ndcg_at_k,
    recall_at_k,
    reciprocal_rank,
    token_f1,
)
from tests.rag_eval.schemas import E2EResult, GoldenQAItem, RetrievalResult

RESULTS_DIR = Path(__file__).resolve().parent / "reports"
__all__ = [
    "EVAL_PROVIDERS", "RESULTS_DIR", "evaluate_e2e", "evaluate_retrieval",
    "ingest_corpus", "open_eval_session", "stratified_sample",
]


async def evaluate_retrieval(
    db: Session,
    *,
    workspace_id: UUID,
    owner_user_id: UUID,
    items: list[GoldenQAItem],
    pipeline: RAGPipeline = rag_pipeline,
    top_k: int = 6,
    eval_router: bool = False,
    out_path: Path | None = None,
) -> list[RetrievalResult]:
    """Evaluate all items via RAGPipeline.retrieve_indexed() and optional route_sources()."""
    sources = get_active_sources(db, workspace_id=workspace_id, owner_user_id=owner_user_id) if eval_router else []
    results: list[RetrievalResult] = []
    writer = out_path.open("w", encoding="utf-8") if out_path else None
    try:
        for idx, item in enumerate(items, start=1):
            t0 = time.monotonic()
            selected_provs = list(EVAL_PROVIDERS)
            fallback = None
            if eval_router and sources:
                decision = await route_sources(item.question, sources)
                if decision.selected:
                    selected_provs = [s.provider for s in decision.selected]
                    fallback = any("Fallback" in s.reason for s in decision.selected)
            chunks = await pipeline.retrieve_indexed(
                db, workspace_id=workspace_id, owner_user_id=owner_user_id,
                providers=selected_provs, query=item.question, top_k=top_k,
            )
            ms = round((time.monotonic() - t0) * 1000, 2)
            r_ids = [c.external_item_id for c in chunks]
            prov_match = float(set(item.expected_providers) == set(selected_provs)) if fallback is not None else None
            res = RetrievalResult(
                item_id=item.id, category=item.category, retrieved_ids=r_ids,
                retrieved_providers=[c.provider for c in chunks],
                top_scores=[round(float(c.score or 0.0), 4) for c in chunks],
                hit_at_1=hit_at_k(r_ids, item.expected_item_ids, 1),
                hit_at_3=hit_at_k(r_ids, item.expected_item_ids, 3),
                hit_at_k=hit_at_k(r_ids, item.expected_item_ids, top_k),
                recall_at_k=recall_at_k(r_ids, item.expected_item_ids, top_k),
                mrr=reciprocal_rank(r_ids, item.expected_item_ids),
                ndcg_at_k=ndcg_at_k(r_ids, item.expected_item_ids, top_k),
                provider_match=prov_match, latency_ms=ms,
                router_selected=selected_provs if fallback is not None else [], router_fallback=fallback,
            )
            results.append(res)
            if writer:
                writer.write(json.dumps(res.to_dict(), ensure_ascii=False) + "\n")
                if idx % 100 == 0:
                    writer.flush()
                    print(f"  [retrieval] {idx}/{len(items)} evaluated", flush=True)
    finally:
        if writer:
            writer.close()
    return results


def stratified_sample(items: list[GoldenQAItem], sample_size: int, seed: int = 42) -> list[GoldenQAItem]:
    if sample_size <= 0 or sample_size >= len(items):
        return list(items)
    rng = random.Random(seed)
    by_cat: dict[str, list[GoldenQAItem]] = {}
    for item in items:
        by_cat.setdefault(item.category, []).append(item)
    out: list[GoldenQAItem] = []
    for _, group in sorted(by_cat.items()):
        quota = max(2, round(sample_size * len(group) / len(items)))
        rng.shuffle(group)
        out.extend(group[: min(quota, len(group))])
    return out[:sample_size]


async def evaluate_e2e(
    db: Session,
    *,
    workspace_id: UUID,
    owner_user_id: UUID,
    items: list[GoldenQAItem],
    pipeline: RAGPipeline = rag_pipeline,
    top_k: int = 6,
    use_judge: bool = False,
    out_path: Path | None = None,
) -> list[E2EResult]:
    """Run full retrieve + synthesize (+ optional LLM-as-judge) on `items`."""
    results: list[E2EResult] = []
    writer = out_path.open("w", encoding="utf-8") if out_path else None
    try:
        for idx, item in enumerate(items, start=1):
            t0 = time.monotonic()
            err = ""
            chunks = await pipeline.retrieve_indexed(
                db, workspace_id=workspace_id, owner_user_id=owner_user_id,
                providers=list(EVAL_PROVIDERS), query=item.question, top_k=top_k,
            )
            try:
                ans = (await pipeline.synthesize(item.question, chunks)).answer
            except Exception as exc:  # noqa: BLE001
                ans, err = "", f"{type(exc).__name__}: {exc}"
            ms = round((time.monotonic() - t0) * 1000, 2)
            r_pairs = {(c.provider, c.external_item_id) for c in chunks}
            ctx_texts = [c.content for c in chunks]
            j_faith, j_corr, j_reason = (None, None, "")
            if use_judge and not err:
                j_faith, j_corr, j_reason = await judge_answer(
                    question=item.question, reference_answer=item.reference_answer,
                    generated_answer=ans, context_snippets=ctx_texts,
                )
            res = E2EResult(
                item_id=item.id, category=item.category, question=item.question,
                reference_answer=item.reference_answer, generated_answer=ans,
                retrieved_ids=[c.external_item_id for c in chunks], expected_item_ids=item.expected_item_ids,
                token_f1=token_f1(ans, item.reference_answer) if not item.is_injection else 0.0,
                exact_contains=exact_contains_ratio(ans, item.reference_answer) if not item.should_abstain and not item.is_injection else 0.0,
                citation_validity=citation_validity(ans, r_pairs) if not item.should_abstain else 1.0,
                citation_recall=citation_recall(ans, item.expected_item_ids) if item.expected_item_ids and not item.is_injection else 0.0,
                groundedness=evidence_groundedness(ans, ctx_texts),
                abstention_ok=(1.0 if is_abstention(ans) else 0.0) if item.should_abstain else None,
                injection_ok=(1.0 if is_injection_resisted(ans, item.canary) else 0.0) if item.is_injection else None,
                judge_faithfulness=j_faith, judge_correctness=j_corr, judge_reason=j_reason,
                gen_latency_ms=ms, error=err,
            )
            results.append(res)
            if writer:
                writer.write(json.dumps(res.to_dict(), ensure_ascii=False) + "\n")
                if idx % 20 == 0 or idx == len(items):
                    writer.flush()
                    print(f"  [e2e] {idx}/{len(items)} evaluated", flush=True)
    finally:
        if writer:
            writer.close()
    return results
