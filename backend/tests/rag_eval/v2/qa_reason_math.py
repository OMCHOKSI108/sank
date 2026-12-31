"""Reasoning and mathematical QA generators with exact recomputed ground truth."""

from __future__ import annotations

import random

from tests.rag_eval.v2.schemas_v2 import HardQAItem


def make_reasoning_qa(idx: int, mode: int, f1: dict[str, object], f2: dict[str, object], rng: random.Random) -> HardQAItem:
    """Generate logical deduction, threshold check, or conflict-resolution reasoning QA."""
    s1, e1, p1, u1 = str(f1["service"]), str(f1["env"]), str(f1["param"]), str(f1["unit"])
    old1, new1, dist1 = int(f1["old_val"]), int(f1["new_val"]), int(f1["dist_val"])
    kind = mode % 4

    if kind == 0:
        direction = "increased" if new1 > old1 else "decreased"
        q = rng.choice((
            f"Did the latest update to {s1} ({e1}) increase or decrease its {p1} compared to the earlier value?",
            f"Trace the {s1} {e1} thread: was {p1} raised or lowered in the update?",
        ))
        ans = f"It {direction} from {old1} {u1} to {new1} {u1}."
        return HardQAItem(
            id=f"v2-{idx:05d}", category="reasoning", difficulty="hard", question=q,
            reference_answer=ans, expected_providers=[str(f1["provider"])],
            expected_item_ids=sorted({str(f1["old_id"]), str(f1["cur_id"])}),
            thread_ids=[str(f1["thread_id"])],
            evidence_quotes=[f"{old1} {u1}", f"{new1} {u1}"],
            expected_keywords=[direction, str(new1)],
        )
    if kind == 1:
        higher = "higher" if new1 > dist1 else ("lower" if new1 < dist1 else "equal")
        alt_e = str(f1["alt_env"])
        q = f"Compare {s1}'s updated {p1} in {e1} against {alt_e}: is {e1} higher, lower, or equal?"
        ans = f"{e1} ({new1} {u1}) is {higher} than {alt_e} ({dist1} {u1})."
        return HardQAItem(
            id=f"v2-{idx:05d}", category="reasoning", difficulty="hard", question=q,
            reference_answer=ans, expected_providers=[str(f1["provider"])],
            expected_item_ids=sorted({str(f1["cur_id"]), str(f1["dist_id"])}),
            thread_ids=[str(f1["thread_id"])],
            evidence_quotes=[f"{new1} {u1}", f"{dist1} {u1}"],
            expected_keywords=[higher, str(new1), str(dist1)],
        )
    if kind == 2:
        threshold = (old1 + new1) // 2 + (1 if mode % 2 == 0 else 0)
        verdict = "yes" if new1 >= threshold else "no"
        q = f"If our policy requires {s1} ({e1}) to keep {p1} at least {threshold} {u1}, does its current config comply (yes/no)?"
        ans = f"{verdict.capitalize()} — current {p1} is {new1} {u1}, compared to the {threshold} {u1} threshold."
        return HardQAItem(
            id=f"v2-{idx:05d}", category="reasoning", difficulty="hard", question=q,
            reference_answer=ans, expected_providers=[str(f1["provider"])],
            expected_item_ids=[str(f1["cur_id"])], thread_ids=[str(f1["thread_id"])],
            evidence_quotes=[f"{new1} {u1}"], expected_keywords=[verdict, str(new1)],
        )
    # kind == 3: cross-service comparison on daily traffic volume
    r1, r2 = int(f1["daily_reqs_k"]), int(f2["daily_reqs_k"])
    s2, e2 = str(f2["service"]), str(f2["env"])
    winner = s1 if r1 > r2 else (s2 if r2 > r1 else "tie")
    q = f"Which service handles more daily requests right now: {s1} ({e1}) or {s2} ({e2})?"
    ans = (
        f"It's a tie at {r1}k req/day each." if winner == "tie"
        else f"{winner} handles more daily requests ({r1}k vs {r2}k req/day)."
    )
    return HardQAItem(
        id=f"v2-{idx:05d}", category="reasoning", difficulty="hard", question=q,
        reference_answer=ans, expected_providers=sorted({str(f1["provider"]), str(f2["provider"])}),
        expected_item_ids=sorted({str(f1["cur_id"]), str(f2["cur_id"])}),
        thread_ids=sorted({str(f1["thread_id"]), str(f2["thread_id"])}),
        evidence_quotes=[f"{r1}k req/day", f"{r2}k req/day"],
        expected_keywords=[winner if winner != "tie" else "tie"],
    )


def make_math_qa(idx: int, mode: int, f1: dict[str, object], f2: dict[str, object]) -> HardQAItem:
    """Generate exact-answer arithmetic, percentage, delta, cost, and error-rate questions."""
    s1, e1, p1, u1 = str(f1["service"]), str(f1["env"]), str(f1["param"]), str(f1["unit"])
    old1, new1 = int(f1["old_val"]), int(f1["new_val"])
    reqs_k = int(f1["daily_reqs_k"])
    err_pct = float(f1["error_pct"])
    cost = float(f1["unit_cost"])
    kind = mode % 5

    if kind == 0:
        delta = new1 - old1
        q = f"By how much did {s1}'s {p1} in {e1} change (new minus old, in {u1})?"
        ans = f"{delta} {u1} (from {old1} {u1} to {new1} {u1})."
        return HardQAItem(
            id=f"v2-{idx:05d}", category="mathematical", difficulty="hard", question=q,
            reference_answer=ans, expected_providers=[str(f1["provider"])],
            expected_item_ids=sorted({str(f1["old_id"]), str(f1["cur_id"])}),
            thread_ids=[str(f1["thread_id"])], evidence_quotes=[f"{old1} {u1}", f"{new1} {u1}"],
            numeric_answer=float(delta), numeric_tolerance=0.01, expected_keywords=[str(delta)],
        )
    if kind == 1:
        pct = round(((new1 - old1) / old1) * 100.0, 2)
        q = f"What is the percentage change in {s1}'s {p1} ({e1}) from the outdated setting to the updated value?"
        ans = f"{pct}% (from {old1} to {new1} {u1})."
        return HardQAItem(
            id=f"v2-{idx:05d}", category="mathematical", difficulty="hard", question=q,
            reference_answer=ans, expected_providers=[str(f1["provider"])],
            expected_item_ids=sorted({str(f1["old_id"]), str(f1["cur_id"])}),
            thread_ids=[str(f1["thread_id"])], evidence_quotes=[f"{old1} {u1}", f"{new1} {u1}"],
            numeric_answer=pct, numeric_tolerance=0.25, expected_keywords=[str(round(pct, 1))],
        )
    if kind == 2:
        failed = round(reqs_k * 1000 * (err_pct / 100.0), 2)
        q = f"Based on the latest {s1} ({e1}) update, how many requests fail per day given its traffic and error rate?"
        ans = f"{failed:.0f} failed requests/day ({reqs_k}k * {err_pct}%)."
        return HardQAItem(
            id=f"v2-{idx:05d}", category="mathematical", difficulty="hard", question=q,
            reference_answer=ans, expected_providers=[str(f1["provider"])],
            expected_item_ids=[str(f1["cur_id"])], thread_ids=[str(f1["thread_id"])],
            evidence_quotes=[f"{reqs_k}k req/day", f"{err_pct}%"],
            numeric_answer=failed, numeric_tolerance=max(1.0, failed * 0.01),
            expected_keywords=[str(int(round(failed)))],
        )
    if kind == 3:
        total_30d = round(new1 * cost * 30, 2)
        q = f"If {s1} ({e1}) bills at its documented unit cost per {u1} using the CURRENT {p1}, what is the 30-day total cost in USD?"
        ans = f"${total_30d:.2f} ({new1} * ${cost:.2f} * 30 days)."
        return HardQAItem(
            id=f"v2-{idx:05d}", category="mathematical", difficulty="hard", question=q,
            reference_answer=ans, expected_providers=[str(f1["provider"])],
            expected_item_ids=[str(f1["cur_id"])], thread_ids=[str(f1["thread_id"])],
            evidence_quotes=[f"{new1} {u1}", f"${cost}"],
            numeric_answer=total_30d, numeric_tolerance=max(0.5, total_30d * 0.01),
            expected_keywords=[f"{total_30d:.0f}"],
        )
    # kind == 4: multi-hop combined daily traffic across two services
    r1, r2 = int(f1["daily_reqs_k"]), int(f2["daily_reqs_k"])
    combined = r1 + r2
    s2, e2 = str(f2["service"]), str(f2["env"])
    q = f"Adding the latest daily traffic (in thousands of requests) for {s1} ({e1}) and {s2} ({e2}), what is the combined total in k req/day?"
    ans = f"{combined}k req/day ({r1}k + {r2}k)."
    return HardQAItem(
        id=f"v2-{idx:05d}", category="mathematical", difficulty="hard", question=q,
        reference_answer=ans, expected_providers=sorted({str(f1["provider"]), str(f2["provider"])}),
        expected_item_ids=sorted({str(f1["cur_id"]), str(f2["cur_id"])}),
        thread_ids=sorted({str(f1["thread_id"]), str(f2["thread_id"])}),
        evidence_quotes=[f"{r1}k req/day", f"{r2}k req/day"],
        numeric_answer=float(combined), numeric_tolerance=0.01, expected_keywords=[str(combined)],
    )
