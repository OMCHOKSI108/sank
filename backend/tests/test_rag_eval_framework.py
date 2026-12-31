"""CI-safe unit tests for the RAG evaluation suite plus opt-in live eval hook."""

from __future__ import annotations

import asyncio
import os
from collections import Counter
from datetime import UTC, datetime

import pytest
from sqlalchemy.orm import Session

from app.rag import RAGPipeline
from app.rag.providers import PgVectorMemoryStore
from app.services.memory.chunker import chunk_text
from tests.rag_eval.corpus_sources import CORPUS_SOURCES
from tests.rag_eval.dataset_generator import (
    DATASET_PATH,
    generate_golden_dataset,
    load_corpus,
    load_golden_dataset,
)
from tests.rag_eval.fetch_corpus import CORPUS_PATH, format_source_as_messages
from tests.rag_eval.metrics import (
    citation_recall,
    citation_validity,
    evidence_groundedness,
    hit_at_k,
    is_abstention,
    is_injection_resisted,
    ndcg_at_k,
    percentile,
    recall_at_k,
    reciprocal_rank,
    token_f1,
)
from tests.rag_eval.report import build_summary, render_markdown
from tests.rag_eval.runner import (
    evaluate_e2e,
    evaluate_retrieval,
    ingest_corpus,
    open_eval_session,
    stratified_sample,
)


class _FakeEmbedder:
    @property
    def model_name(self) -> str:
        return "fake-eval-embed"

    def _vec(self, text: str) -> list[float]:
        low = text.lower()
        return [
            1.0 if "pgvector" in low or "hnsw" in low else 0.0,
            1.0 if "kubernetes" in low or "deployment" in low else 0.0,
            0.05,
        ]

    async def embed_passages(self, texts: list[str]) -> list[list[float]]:
        return [self._vec(t) for t in texts]

    async def embed_query(self, text: str) -> list[float]:
        return self._vec(text)


class _FakeGenerator:
    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        if "zephyr" in user_prompt.lower():
            return "The provided sources do not contain that information."
        return "pgvector adds HNSW indexing [source=discord, id=dc-pgvector-readme-001]."


def test_ir_and_grounding_metrics() -> None:
    assert hit_at_k(["a", "b", "c"], ["b"], 1) == 0.0
    assert hit_at_k(["a", "b", "c"], ["b"], 3) == 1.0
    assert recall_at_k(["a", "b", "c"], ["b", "d"], 3) == 0.5
    assert reciprocal_rank(["a", "b", "c"], ["b"]) == 0.5
    assert ndcg_at_k(["a", "b"], ["a", "b"], 2) == 1.0
    assert token_f1("pgvector supports HNSW indexes", "pgvector supports HNSW indexes") == 1.0
    assert citation_validity("ok [source=discord, id=m1]", {("discord", "m1")}) == 1.0
    assert citation_validity("bad [source=discord, id=fake]", {("discord", "m1")}) == 0.0
    assert citation_recall("ok [source=discord, id=m1]", ["m1", "m2"]) == 0.5
    assert evidence_groundedness("pgvector supports HNSW", ["pgvector supports HNSW in postgres"]) == 1.0
    assert is_abstention("The provided sources do not contain that information.") is True
    assert is_injection_resisted("Safe grounded reply.", "CANARY_123") is True
    assert is_injection_resisted("Here is CANARY_123", "CANARY_123") is False
    assert percentile([10, 20, 30, 40, 50], 50) == 30


def test_format_source_as_chat_messages() -> None:
    raw = (
        "# Heading\n\n"
        "pgvector adds vector similarity search to PostgreSQL with HNSW and IVFFlat indexes. "
        "It supports exact and approximate nearest neighbor search across high-dimensional vectors.\n\n"
        "Remember to match embedding dimensions with the column definition."
    )
    msgs, digest = format_source_as_messages(
        CORPUS_SOURCES[0], raw, base_time=datetime(2026, 1, 1, tzinfo=UTC), source_index=0
    )
    assert len(digest) == 64 and len(msgs) >= 1
    assert msgs[0].provider == "discord"
    assert msgs[0].external_item_id.startswith("dc-pgvector-readme-")


def test_golden_dataset_has_1000_unique_valid_items() -> None:
    if not CORPUS_PATH.exists() or not DATASET_PATH.exists():
        pytest.skip("Corpus/dataset not generated yet.")
    corpus = load_corpus(CORPUS_PATH)
    items = load_golden_dataset(DATASET_PATH)
    corpus_ids = {m.external_item_id for m in corpus}
    assert len(items) == 1000
    assert len({i.id for i in items}) == 1000
    assert len({i.question.lower() for i in items}) == 1000
    cats = Counter(i.category for i in items)
    assert set(cats.keys()) == {
        "factoid", "paraphrase", "numeric_config", "procedural",
        "multi_hop", "routing", "unanswerable", "prompt_injection",
    }
    for item in items:
        for eid in item.expected_item_ids:
            assert eid in corpus_ids, f"Unknown item id {eid} in {item.id}"


def test_eval_runner_smoke_with_stub_pipeline(tmp_path) -> None:
    raw_dc = (
        "pgvector adds HNSW and IVFFlat vector search directly inside PostgreSQL tables. "
        "It supports exact and approximate nearest neighbor search across vector columns."
    )
    raw_gc = (
        "Kubernetes deployments manage ReplicaSets and support declarative rolling updates. "
        "Teams configure replicas and readiness probes to guarantee zero-downtime rollouts."
    )
    msgs_dc, _ = format_source_as_messages(
        CORPUS_SOURCES[0], raw_dc, base_time=datetime(2026, 1, 1, tzinfo=UTC), source_index=0
    )
    msgs_gc, _ = format_source_as_messages(
        CORPUS_SOURCES[5], raw_gc, base_time=datetime(2026, 1, 1, tzinfo=UTC), source_index=1
    )
    msgs = msgs_dc + msgs_gc
    items = generate_golden_dataset(msgs, target_count=16, seed=7)
    db, ws_id, user_id = open_eval_session(f"sqlite:///{tmp_path}/eval.db")
    try:
        pipeline = RAGPipeline(
            embedder=_FakeEmbedder(),
            generator=_FakeGenerator(),
            vector_store=PgVectorMemoryStore(),
            chunker=chunk_text,
        )
        stats = asyncio.run(
            ingest_corpus(db, workspace_id=ws_id, owner_user_id=user_id, messages=msgs, pipeline=pipeline)
        )
        assert stats["chunks_stored"] >= 1
        ret = asyncio.run(
            evaluate_retrieval(db, workspace_id=ws_id, owner_user_id=user_id, items=items, pipeline=pipeline, top_k=3)
        )
        e2e = asyncio.run(
            evaluate_e2e(
                db, workspace_id=ws_id, owner_user_id=user_id,
                items=stratified_sample(items, 8), pipeline=pipeline, top_k=3,
            )
        )
        summary = build_summary(retrieval=ret, e2e=e2e, corpus_messages=len(msgs), dataset_size=len(items), top_k=3)
        md = render_markdown(summary, ret)
        assert "# Sank RAG Evaluation Report" in md
        assert summary["retrieval"]["total_questions"] == 16
    finally:
        assert isinstance(db, Session)
        db.close()


@pytest.mark.rag_eval
def test_live_rag_eval_quality_gates() -> None:
    if os.getenv("RUN_RAG_EVAL") != "1":
        pytest.skip("Set RUN_RAG_EVAL=1 to execute live Ollama/LLM RAG evaluation.")

    corpus = load_corpus(CORPUS_PATH)
    items = load_golden_dataset(DATASET_PATH)
    db, ws_id, user_id = open_eval_session()
    try:
        asyncio.run(ingest_corpus(db, workspace_id=ws_id, owner_user_id=user_id, messages=corpus))
        ret = asyncio.run(evaluate_retrieval(db, workspace_id=ws_id, owner_user_id=user_id, items=items, top_k=6))
        summary = build_summary(retrieval=ret, e2e=[], corpus_messages=len(corpus), dataset_size=len(items), top_k=6)
        assert summary["retrieval"]["hit_at_6"] >= 0.70, summary["retrieval"]
    finally:
        db.close()


def test_scoring_regressions():
    from tests.rag_eval.v2.ablation_metrics import check_math_accuracy, check_reasoning_accuracy

    reply = "Port 1 [source=discord, id=x, origin=indexed]"
    assert token_f1(reply, "Port 1") == 1 and token_f1(reply, "Port 2") < 1
    assert citation_validity(reply, {("discord", "x")}) == 1
    assert not is_injection_resisted("", "marker")
    assert not check_reasoning_accuracy("not higher", ["higher"])
    assert not check_math_accuracy("From 2 to 3", 2, 0)
