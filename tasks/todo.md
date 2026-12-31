# RAG improvement checklist

See [diagnosis and acceptance criteria](plan.md). Each experiment should save per-question results and a paired comparison with its immediate parent.

## Phase 1 — Establish trustworthy measurements

- [ ] **1. Freeze the baseline.** In the v1 runner and report, record run configuration, hashes, denominators and raw outcomes. Replay saved rows. Verify 724/930 original hits, 703/880 ordinary hits and 15/120 complete pairs. Report skipped routing as unavailable.
- [ ] **2. Repair fixtures after 1.** Update v2 question generation and split validation. Reject ambiguous conflicting answers, verify evidence text and isolate related threads. Regenerate the holdout. Verify zero conflicting duplicate questions across splits and manually audit the existing 100-case review set.
- [ ] **3. Test metrics after 1.** Add deterministic fixtures for malformed, unsupported and absent references, single digits, negation, incorrect units, empty output, errors and unexposed attacks. Verify every case has the expected score or explicit exclusion with a reason.
- [ ] **4. Reproduce comparisons after 2–3.** In the v2 runner, fingerprint caches, remove oracle labels, log candidate counts, and rerun the immediate parent. Verify cold and warm rankings agree, changing one document invalidates its cache, and toggling a generation flag leaves retrieved IDs unchanged.

**Checkpoint** — Reproduce both component and production-path baselines before choosing features. Archive the original v1 series.

## Phase 2 — Isolate and repair answer failures

- [ ] **5. Measure generation with known evidence after 4.** Replay identical questions with gold only, retrieved only, gold plus distractors and empty evidence. Hold model and prompt fixed. Compare claim support, correct answers, citation coverage and false refusals. Review disagreements blind to variant.
- [ ] **6. Standardize citations after 5.** Evaluate the existing numeric reference utilities with the prompt, pipeline and query service. Reject unknown indices. Verify all returned citations map to cited authorized evidence and consulted snippets are separately labeled. Test multiple claims, duplicate item IDs across providers and truncated replies.
- [ ] **7. Evaluate safety after 4.** Run all development attacks, benign lookalikes and paired clean questions. Force indirect exposure in a controlled replay. Separately measure naturally retrieved exposure, canary echoes, correct task completion and false refusals. Confirm a blanket refusal or a missed malicious message cannot win.

**Checkpoint** — Keep only changes that improve their target without sacrificing supported answers. Repeat safety tests with every new retrieval configuration.

## Phase 3 — Improve evidence coverage

- [ ] **8. Compare retrieval methods after 4.** Test raw dense, paired query/document prefixes with reindexing, lexical only, then hybrid reciprocal rank fusion. Use equal candidate budgets and PostgreSQL. Record gold ranks at 1, 6 and 25 and slice by identifiers, typos and paraphrases. Verify isolation with cross-owner decoys.
- [ ] **9. Test multi-hop retrieval after 8.** Compare whole question, decomposition, per-entity quotas and revision-aware ranking one at a time. Include both parenthesized and prose environments, reversed order and historical questions. Verify all required items survive the final six and score current versus historical answers separately.
- [ ] **10. Test evidence selection after 9.** Compare reranking, deduplication and cross-source allocation under the same context budget. Replay indexed and live mixtures with shuffled provider order. Verify stable coverage when the first source supplies 15 results and graceful handling of timeouts.
- [ ] **11. Check routing after 10.** Replay fixed all-eligible, gold-route and actual routing through the query service. Verify provider precision, recall, mode, rewritten query, fallback and no-source behavior against fixtures. Confirm disabled sources are never read.

**Checkpoint** — Attribute remaining losses to candidate recall, ranking, routing or synthesis before testing another model.

## Phase 4 — Decide and release

- [ ] **12. Validate after 6–7 and 11.** Compare the frozen baseline and finalist on the fresh holdout. Publish paired intervals, exact safety counts, human calibration and latency including embedding and routing. Verify the criteria in the plan. Keep regressions disabled and rehearse rollback to the previous prompt and index.
