"""Automated CLI for Sank's end-to-end RAG evaluation framework.

Usage:
    cd backend
    uv run python -m tests.rag_eval.cli --all --e2e-sample 100 --judge
"""

from __future__ import annotations

import argparse
import asyncio
import json

from tests.rag_eval.dataset_generator import (
    DATASET_PATH,
    DEFAULT_TARGET_COUNT,
    generate_golden_dataset,
    load_corpus,
    load_golden_dataset,
    save_golden_dataset,
)
from tests.rag_eval.fetch_corpus import CORPUS_PATH, fetch_and_save_corpus
from tests.rag_eval.report import build_summary, save_reports
from tests.rag_eval.runner import (
    RESULTS_DIR,
    evaluate_e2e,
    evaluate_retrieval,
    ingest_corpus,
    open_eval_session,
    stratified_sample,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Sank RAG Evaluation Suite")
    parser.add_argument("--all", action="store_true", help="Run fetch, dataset, ingest, retrieval, and e2e eval")
    parser.add_argument("--fetch", action="store_true", help="Fetch web documents and format as Discord/GChat corpus")
    parser.add_argument("--build-dataset", action="store_true", help="Generate the 1,000-item golden QA dataset")
    parser.add_argument("--dataset-size", type=int, default=DEFAULT_TARGET_COUNT)
    parser.add_argument("--ingest", action="store_true", help="Ingest corpus via Sank RAGPipeline")
    parser.add_argument("--force-ingest", action="store_true", help="Delete and re-ingest existing eval chunks")
    parser.add_argument("--eval-retrieval", action="store_true", help="Run retrieval eval on all golden items")
    parser.add_argument("--eval-router", action="store_true", help="Also run dynamic LLM source_router during retrieval")
    parser.add_argument("--eval-e2e", action="store_true", help="Run end-to-end generation/citation/safety eval")
    parser.add_argument("--e2e-sample", type=int, default=100, help="Stratified sample size for E2E (0 = all)")
    parser.add_argument("--judge", action="store_true", help="Score E2E answers with LLM-as-judge")
    parser.add_argument("--top-k", type=int, default=6)
    parser.add_argument("--database-url", type=str, default=None, help="Optional Postgres+pgvector URL")
    return parser.parse_args()
