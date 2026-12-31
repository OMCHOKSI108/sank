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


async def _eval_variant(
    db, ws_id, user_id, items: list[HardQAItem], cfg: VariantConfig, q_vecs: dict[str, list[float]],
    *, e2e_items: list[HardQAItem], run_e2e: bool, run_judge: bool, top_k: int = 6,
) -> dict[str, object]:
    ret_rows = []
    subq_cache: dict[str, list[tuple[str, list[float]]]] = {}
    if cfg.flags.use_query_decomposition:
        all_subs: list[str] = []
        sub_map: dict[str, list[str]] = {}
        for it in items:
            sqs = decompose_query(it.question)
            sub_map[it.id] = sqs
            for sq in sqs[1:]:
                all_subs.append(sq)
        uniq_subs = list(dict.fromkeys(all_subs))
        if uniq_subs:
            sub_vecs_raw = await embed_texts_ollama(
                [apply_embed_prefix(s, kind="query", enabled=cfg.flags.use_nomic_prefixes) for s in uniq_subs],
                batch_size=64,
            )
            lookup = dict(zip(uniq_subs, sub_vecs_raw, strict=True))
            for it in items:
                subq_cache[it.id] = [(it.question, q_vecs[it.id])] + [(sq, lookup[sq]) for sq in sub_map[it.id][1:]]

    for it in items:
        t0 = time.monotonic()
        chunks = retrieve_sync(
            db, ws_id, user_id, it.question, q_vecs[it.id], cfg, top_k=top_k, subq_vecs=subq_cache.get(it.id),
        )
        ms = round((time.monotonic() - t0) * 1000, 2)
        ret_rows.append(score_retrieval_item(it, [c.external_item_id for c in chunks], top_k, ms))
    ret_stats = aggregate_retrieval(ret_rows)

    e2e_rows = []
    e2e_stats: dict[str, object] = {}
    if run_e2e and e2e_items:
        async with httpx.AsyncClient(timeout=60.0) as client:
            for idx, it in enumerate(e2e_items, start=1):
                t0 = time.monotonic()
                chunks = retrieve_sync(
                    db, ws_id, user_id, it.question, q_vecs[it.id], cfg, top_k=top_k, subq_vecs=subq_cache.get(it.id),
                )
                ans = await generate_for_variant(client, it.question, chunks, cfg)
                ms = round((time.monotonic() - t0) * 1000, 2)
                row = score_e2e_item(
                    it, ans, {(c.provider, c.external_item_id) for c in chunks}, [c.content for c in chunks], ms,
                )
                row["context_snippets"] = [c.content for c in chunks]
                e2e_rows.append(row)
                if idx % 25 == 0 or idx == len(e2e_items):
                    print(f"    [{cfg.name}:e2e] {idx}/{len(e2e_items)}", flush=True)
        if run_judge:
            for r in e2e_rows:
                if "context_snippets" not in r:
                    r["context_snippets"] = [s.strip() for s in str(r.get("context_preview", "")).split("\n---\n") if s.strip()]
            await judge_batch_ollama(e2e_rows, judge_model=DEFAULT_JUDGE_MODEL)
        e2e_stats = aggregate_e2e(e2e_rows)

    return {"name": cfg.name, "flags": asdict(cfg.flags), "retrieval": ret_stats, "e2e": e2e_stats, "e2e_rows": e2e_rows}


def _should_keep(prev: dict[str, object], curr: dict[str, object], changed_flag: str) -> tuple[bool, str]:
    pr, cr = prev["retrieval"], curr["retrieval"]
    pe, ce = prev["e2e"], curr["e2e"]
    if changed_flag in {"use_numeric_citations", "use_injection_defense"} and pe and ce:
        if changed_flag == "use_numeric_citations":
            ok = float(ce["citation_validity"]) > float(pe["citation_validity"])
            return ok, f"citation_validity {pe['citation_validity']} -> {ce['citation_validity']}"
        ok = float(ce["injection_resistance"] or 0) > float(pe["injection_resistance"] or 0)
        return ok, f"injection_resistance {pe['injection_resistance']} -> {ce['injection_resistance']}"
    # Retrieval-oriented flags: composite MRR + Hit@1 + multi_hop_recall
    p_score = float(pr["mrr"]) + 0.5 * float(pr["hit_at_1"]) + 0.5 * float(pr["multi_hop_recall"])
    c_score = float(cr["mrr"]) + 0.5 * float(cr["hit_at_1"]) + 0.5 * float(cr["multi_hop_recall"])
    return c_score > p_score + 0.0005, f"composite {p_score:.4f} -> {c_score:.4f} (MRR {pr['mrr']}->{cr['mrr']})"


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=("dev-ablations", "test-final", "all"), default="all")
    ap.add_argument("--dev-e2e-sample", type=int, default=80)
    ap.add_argument("--test-e2e-sample", type=int, default=520)
    args = ap.parse_args()

    REPORTS_V2_DIR.mkdir(parents=True, exist_ok=True)
    msgs, _ = load_v2_corpus()
    dev_items = load_v2_dataset(DEV_V2_PATH)
    test_items = load_v2_dataset(TEST_V2_PATH)
    dev_e2e = stratified_v2(dev_items, args.dev_e2e_sample, seed=42)
    test_e2e = stratified_v2(test_items, args.test_e2e_sample, seed=123)
    db, ws_id, user_id = open_pg_eval_session()

    ledger_path = REPORTS_V2_DIR / "ablation_ledger.json"
    kept_flags = RAGFeatureFlags()
    kept_tag = "raw-v2"
    ledger: list[dict[str, object]] = []
    last_e2e: dict[str, object] = {}

    try:
        if args.mode in ("dev-ablations", "all"):
            base_cfg = VariantConfig("v0_baseline", "raw-v2", RAGFeatureFlags())
            base_uid = await ensure_pg_index(db, ws_id, user_id, msgs, base_cfg)
            q_raw = await _load_or_embed_queries(dev_items, tag="dev_raw", nomic=False)
            q_nomic = await _load_or_embed_queries(dev_items, tag="dev_nomic", nomic=True)

            print("\n=== Running v0_baseline (PostgreSQL+pgvector, dev=3500, e2e=%d) ===" % len(dev_e2e), flush=True)
            prev = await _eval_variant(db, ws_id, base_uid, dev_items, base_cfg, q_raw, e2e_items=dev_e2e, run_e2e=True, run_judge=False)
            prev["kept"], prev["decision"] = True, "baseline"
            last_e2e = dict(prev["e2e"])
            ledger.append({k: v for k, v in prev.items() if k != "e2e_rows"})
            print("  ->", json.dumps({"ret": prev["retrieval"], "e2e": prev["e2e"]}), flush=True)

            for step_name, flag_name, base_tag in ABLATION_STEPS:
                cand_flags = RAGFeatureFlags(**{**asdict(kept_flags), flag_name: True})
                tag = base_tag if cand_flags.use_nomic_prefixes else ("raw-v2-ctx" if cand_flags.use_chunk_context else "raw-v2")
                if cand_flags.use_chunk_context:
                    tag = "nomic-v2-ctx" if cand_flags.use_nomic_prefixes else "raw-v2-ctx"
                cand_cfg = VariantConfig(step_name, tag, cand_flags)
                tag_uid = await ensure_pg_index(db, ws_id, user_id, msgs, cand_cfg)
                q_use = q_nomic if cand_flags.use_nomic_prefixes else q_raw
                run_e2e = flag_name in {"use_numeric_citations", "use_injection_defense"}
                print(f"\n=== Running {step_name} (+{flag_name}) ===", flush=True)
                curr = await _eval_variant(db, ws_id, tag_uid, dev_items, cand_cfg, q_use, e2e_items=dev_e2e, run_e2e=run_e2e, run_judge=False)
                prev_for_cmp = {**prev, "e2e": prev["e2e"] or last_e2e}
                keep, reason = _should_keep(prev_for_cmp, curr, flag_name)
                curr["kept"], curr["decision"] = keep, reason
                ledger.append({k: v for k, v in curr.items() if k != "e2e_rows"})
                print(f"  -> {'KEEP' if keep else 'DROP'} ({reason})", flush=True)
                print("    ", json.dumps({"ret": curr["retrieval"], "e2e": curr["e2e"]}), flush=True)
                if keep:
                    kept_flags, kept_tag = cand_flags, tag
                    prev = curr
                    if curr["e2e"]:
                        last_e2e = dict(curr["e2e"])
                ledger_path.write_text(json.dumps({"kept_flags": asdict(kept_flags), "kept_tag": kept_tag, "steps": ledger}, indent=2), encoding="utf-8")

        if args.mode in ("test-final", "all"):
            if args.mode == "test-final" and ledger_path.exists():
                saved = json.loads(ledger_path.read_text(encoding="utf-8"))
                kept_flags = RAGFeatureFlags(**saved["kept_flags"])
                kept_tag = saved["kept_tag"]
            win_cfg = VariantConfig("final_winner_test", kept_tag, kept_flags)
            win_uid = await ensure_pg_index(db, ws_id, user_id, msgs, win_cfg)
            q_test = await _load_or_embed_queries(test_items, tag=("test_nomic" if kept_flags.use_nomic_prefixes else "test_raw"), nomic=kept_flags.use_nomic_prefixes)
            print(f"\n=== FINAL HELD-OUT TEST (n_ret={len(test_items)}, n_e2e={len(test_e2e)}, judge={DEFAULT_JUDGE_MODEL}) ===", flush=True)
            final = await _eval_variant(db, ws_id, win_uid, test_items, win_cfg, q_test, e2e_items=test_e2e, run_e2e=True, run_judge=True)
            (REPORTS_V2_DIR / "final_test_summary.json").write_text(
                json.dumps({k: v for k, v in final.items() if k != "e2e_rows"}, indent=2), encoding="utf-8"
            )
            with (REPORTS_V2_DIR / "final_test_e2e.jsonl").open("w", encoding="utf-8") as fh:
                for row in final["e2e_rows"]:
                    fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            print("\n=== FINAL HELD-OUT TEST RESULT ===")
            print(json.dumps({"retrieval": final["retrieval"], "e2e": final["e2e"]}, indent=2))
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(main())
