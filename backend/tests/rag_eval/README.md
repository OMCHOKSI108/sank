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


## V2 development workflow

Use an isolated PostgreSQL database with pgvector enabled. Set `RAG_EVAL_DATABASE_URL` in your environment. The runner creates tables and synthetic users and replaces evaluation rows. Keep it separate from application data. Configure compatible embedding and chat endpoints before running. The corpus builder downloads public documentation. Regenerate older fixtures to include deployment identifiers.

From the backend directory run

```bash
python -c 'from tests.rag_eval.v2.build_corpus_v2 import build_v2_corpus, save_v2_corpus; save_v2_corpus(*build_v2_corpus())'
python -c 'from tests.rag_eval.v2.build_dataset_v2 import build_and_save_v2_dataset; print(build_and_save_v2_dataset())'
python -m tests.rag_eval.v2.run_ablations --mode dev-ablations
```

Use `--mode test-final` only after freezing a winner. Keep reports, caches and generated data local. The component harness uses cached embeddings, so its timing excludes query embedding. Compare production latency separately. Review indirect exposure counts alongside resistance and inspect useful answers for false refusals.

## Application switches

All switches default to false. Test one change at a time.

- `RAG_NUMERIC_CITATIONS` requests numbered evidence with server-side resolution.
- `RAG_HYBRID_SEARCH` combines full text and vector ranks within the caller's source and owner scope.
- `RAG_DECOMPOSE` adds focused searches for compound questions.
- `RAG_RERANK` reorders candidates using query terms, entities and revision cues.
- `RAG_NOMIC_PREFIXES` changes passage and query inputs. Use only with a compatible model. Back up the index and fully resync in an isolated environment before switching traffic. Reverting also requires restoring or resyncing the original embeddings.

Default generation now returns only verified source references. An answer with an unknown reference or missing attribution can produce a verification refusal. Reference membership alone cannot establish factual support.
