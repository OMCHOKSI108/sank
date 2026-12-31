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


async def _run(args: argparse.Namespace) -> None:
    do_fetch = args.all or args.fetch
    do_build = args.all or args.build_dataset
    do_ingest = args.all or args.ingest or args.force_ingest
    do_ret = args.all or args.eval_retrieval
    do_e2e = args.all or args.eval_e2e

    if do_fetch or not CORPUS_PATH.exists():
        print("[1/5] Fetching public web docs and formatting as Discord & Google Chat...")
        manifest = fetch_and_save_corpus()
        print(f"      Saved {manifest['total_messages']} messages from {manifest['total_sources']} sources "
              f"(failures={len(manifest['failures'])}).")

    messages = load_corpus()
    if do_build or not DATASET_PATH.exists():
        print(f"[2/5] Generating {args.dataset_size}-item golden QA dataset...")
        items = generate_golden_dataset(messages, target_count=args.dataset_size)
        save_golden_dataset(items)
        print(f"      Saved {len(items)} items to {DATASET_PATH}.")
    else:
        items = load_golden_dataset()

    if not (do_ingest or do_ret or do_e2e):
        return

    db, ws_id, user_id = open_eval_session(args.database_url)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    try:
        if do_ingest:
            print("[3/5] Ingesting corpus through Sank RAGPipeline...")
            stats = await ingest_corpus(
                db, workspace_id=ws_id, owner_user_id=user_id, messages=messages, force=args.force_ingest
            )
            print(f"      Ingest complete: {stats}")

        ret_results = []
        if do_ret:
            print(f"[4/5] Running retrieval eval on {len(items)} items (top_k={args.top_k})...")
            ret_results = await evaluate_retrieval(
                db, workspace_id=ws_id, owner_user_id=user_id, items=items,
                top_k=args.top_k, eval_router=args.eval_router,
                out_path=RESULTS_DIR / "latest_retrieval.jsonl",
            )

        e2e_results = []
        if do_e2e:
            subset = stratified_sample(items, args.e2e_sample)
            print(f"[5/5] Running E2E generation eval on {len(subset)} stratified items (judge={args.judge})...")
            e2e_results = await evaluate_e2e(
                db, workspace_id=ws_id, owner_user_id=user_id, items=subset,
                top_k=args.top_k, use_judge=args.judge,
                out_path=RESULTS_DIR / "latest_e2e.jsonl",
            )

        summary = build_summary(
            retrieval=ret_results, e2e=e2e_results,
            corpus_messages=len(messages), dataset_size=len(items), top_k=args.top_k,
        )
        json_path, md_path = save_reports(summary, ret_results, RESULTS_DIR)
        print(f"\nReport written to:\n  - {md_path}\n  - {json_path}\n")
        print(json.dumps({"retrieval": summary["retrieval"], "e2e": summary["e2e"], "gates": summary["quality_gates"]}, indent=2))
    finally:
        db.close()


def main() -> None:
    asyncio.run(_run(_parse_args()))


if __name__ == "__main__":
    main()
