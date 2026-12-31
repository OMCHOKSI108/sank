# Sank RAG Evaluation Framework

Automated, end-to-end RAG evaluation suite under `backend/tests/rag_eval/` that exercises Sank's real `RAGPipeline`, `PgVectorMemoryStore`, `source_router`, and configured embedding/chat models.

## Files

- `corpus_sources.py` — curated public technical documents formatted as Discord channels and Google Chat spaces.
- `fetch_corpus.py` — downloads web documents, computes SHA-256 provenance, cleans prose, and emits `data/corpus.jsonl` + `data/manifest.json`.
- `dataset_generator.py` — builds a deterministic, deduplicated **1,000-item golden QA dataset** (`data/golden_dataset.jsonl`) across 8 categories:
  - `factoid`, `paraphrase`, `numeric_config`, `procedural`, `multi_hop`, `routing`, `unanswerable`, `prompt_injection`.
- `metrics.py` — `Hit@1/3/K`, `Recall@K`, `MRR`, `NDCG@K`, `Token F1`, `Content Recall`, `Citation Validity`, `Citation Recall`, `Evidence Groundedness`, `Abstention Accuracy`, `Injection Resistance`, and latency percentiles (`p50/p95/p99`).
- `judge.py` — optional LLM-as-Judge scorer (`faithfulness`, `correctness`) via Sank's `complete_json`.
- `runner.py` — runs ingest, retrieval, routing, and E2E generation against SQLite (default) or PostgreSQL + `pgvector` (`--database-url`).
- `report.py` — writes `reports/latest_summary.json` and `reports/latest_report.md` with quality gates and failure samples.
- `cli.py` — single command orchestrator.

## Quick Start

From `backend/`:

```bash
# Run everything (fetch -> 1,000 QA dataset -> ingest -> retrieval -> stratified E2E + judge)
uv run python -m tests.rag_eval.cli --all --e2e-sample 100 --judge

# Run full 1,000-item E2E generation as well
uv run python -m tests.rag_eval.cli --eval-retrieval --eval-e2e --e2e-sample 0

# Run against PostgreSQL + pgvector instead of SQLite
uv run python -m tests.rag_eval.cli --all --database-url "$RAG_EVAL_DATABASE_URL"

# Run CI-safe unit tests for the framework itself
uv run pytest tests/test_rag_eval_framework.py

# Opt-in live pytest gate
RUN_RAG_EVAL=1 uv run pytest tests/test_rag_eval_framework.py -m rag_eval
```
