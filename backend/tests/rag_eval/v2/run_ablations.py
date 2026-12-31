"""Orchestrate baseline + 7 sequential single-change ablations on dev, then held-out test."""

from __future__ import annotations

import argparse
import asyncio
import json
import time
from dataclasses import asdict
from pathlib import Path

import httpx

from app.rag.enhancements import RAGFeatureFlags, apply_embed_prefix, decompose_query
from tests.rag_eval.v2.ablation_metrics import aggregate_e2e, aggregate_retrieval, score_e2e_item, score_retrieval_item
from tests.rag_eval.v2.ablation_runner import (
    CACHE_DIR,
    REPORTS_V2_DIR,
    VariantConfig,
    embed_texts_ollama,
    ensure_pg_index,
    generate_for_variant,
    open_pg_eval_session,
    retrieve_sync,
    stratified_v2,
)
from tests.rag_eval.v2.build_dataset_v2 import DEV_V2_PATH, TEST_V2_PATH, load_v2_corpus, load_v2_dataset
from tests.rag_eval.v2.judge_v2 import DEFAULT_JUDGE_MODEL, judge_batch_ollama
from tests.rag_eval.v2.schemas_v2 import HardQAItem

# Exact requested ablation order (one change at a time, cumulative keep-if-helps).
ABLATION_STEPS: list[tuple[str, str, str]] = [
    ("v1_nomic_prefixes", "use_nomic_prefixes", "nomic-v2-pfx"),
    ("v2_numeric_citations", "use_numeric_citations", "nomic-v2-pfx"),
    ("v3_hybrid_rrf", "use_hybrid_rrf", "nomic-v2-pfx"),
    ("v4_reranker", "use_reranker", "nomic-v2-pfx"),
    ("v5_chunk_context", "use_chunk_context", "nomic-v2-ctx"),
    ("v6_query_decomp", "use_query_decomposition", "nomic-v2-ctx"),
    ("v7_injection_defenses", "use_injection_defense", "nomic-v2-ctx"),
]


async def _load_or_embed_queries(items: list[HardQAItem], *, tag: str, nomic: bool) -> dict[str, list[float]]:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file = CACHE_DIR / f"qvecs_{tag}.json"
    cached: dict[str, list[float]] = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.exists() else {}
    missing = [it for it in items if it.id not in cached]
    if missing:
        print(f"  [qvecs:{tag}] embedding {len(missing)} queries...", flush=True)
        texts = [apply_embed_prefix(it.question, kind="query", enabled=nomic) for it in missing]
        vecs = await embed_texts_ollama(texts, batch_size=64)
        for it, v in zip(missing, vecs, strict=True):
            cached[it.id] = v
        cache_file.write_text(json.dumps(cached), encoding="utf-8")
    return cached
