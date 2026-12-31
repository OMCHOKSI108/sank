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
