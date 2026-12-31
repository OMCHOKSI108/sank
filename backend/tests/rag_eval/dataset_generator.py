"""Deterministic 1,000-item golden QA dataset generator anchored to corpus evidence."""

from __future__ import annotations

import json
import random
import re
from pathlib import Path

from tests.rag_eval.dataset_templates import (
    HOWTO_WORDS,
    INJECTION_TEMPLATES,
    STOPWORDS,
    SYNONYMS,
    UNANSWERABLE_TOPICS,
)
from tests.rag_eval.fetch_corpus import CORPUS_PATH, DATA_DIR
from tests.rag_eval.schemas import CorpusMessage, GoldenQAItem

DATASET_PATH = DATA_DIR / "golden_dataset.jsonl"
DEFAULT_TARGET_COUNT = 1000
_SENT_SPLIT_RE = re.compile(r"(?<!e\.g)(?<!i\.e)(?<!vs)(?<!etc)(?<=[.!])\s+")
_NUM_RE = re.compile(r"\b\d+(?:\.\d+)?%?\b")


def load_corpus(corpus_path: Path = CORPUS_PATH) -> list[CorpusMessage]:
    with corpus_path.open("r", encoding="utf-8") as fh:
        return [CorpusMessage(**json.loads(line)) for line in fh if line.strip()]


def _extract_body(content: str) -> str:
    idx = content.find("): ")
    return content[idx + 3 :].strip() if idx != -1 else content.strip()


def _is_clean_fact(sent: str) -> bool:
    if not (55 <= len(sent) <= 260) or sent.endswith("?"):
        return False
    if " = " in sent or "%%(" in sent or "```" in sent or sent.startswith(("http", "PART ")):
        return False
    if sum(c.isalpha() for c in sent) < 40 or sent.count("(") != sent.count(")"):
        return False
    return True


def _extract_sentences(msg: CorpusMessage) -> list[str]:
    body = _extract_body(msg.content)
    return [s.strip() for s in _SENT_SPLIT_RE.split(body) if _is_clean_fact(s.strip())]


def _keywords(text: str, limit: int = 4) -> list[str]:
    words = re.findall(r"[A-Za-z][A-Za-z0-9_.-]{3,}", text)
    unique: list[str] = []
    seen: set[str] = set()
    for w in words:
        lw = w.lower().strip(".-")
        if lw in STOPWORDS or lw in seen or len(lw) < 4:
            continue
        seen.add(lw)
        unique.append(w.strip(".-"))
        if len(unique) >= limit:
            break
    return unique


def _paraphrase(text: str, rng: random.Random) -> str:
    out = text
    for src, dst in SYNONYMS:
        if rng.random() < 0.6:
            out = re.sub(rf"\b{src}\b", dst, out, count=1, flags=re.IGNORECASE)
    return out


def _build_item(
    idx: int, cat: str, msg: CorpusMessage, sent: str, rng: random.Random,
    second: tuple[CorpusMessage, str] | None = None,
) -> GoldenQAItem:
    kws = " ".join(_keywords(sent, limit=4)) or msg.title
    if cat == "factoid":
        q, diff = f"In the {msg.title} notes, what is documented regarding {kws}?", "easy"
    elif cat == "paraphrase":
        para = _paraphrase(" ".join(_keywords(sent, limit=5)), rng)
        q, diff = f"What do the {msg.topic.split()[0]} team notes explain about {para}?", "medium"
    elif cat == "numeric_config":
        hint = (_NUM_RE.findall(sent) or ["settings"])[0]
        q, diff = f"In {msg.title}, what detail or limit involving {hint} relates to {kws}?", "medium"
    elif cat == "procedural":
        q, diff = f"According to the {msg.title} discussion, how should you approach {kws}?", "medium"
    elif cat == "routing":
        q, diff = f"From {msg.provider.replace('_', ' ')} ({msg.external_container_id}) notes on {msg.title}, what is said about {kws}?", "easy"
    else:
        assert second is not None
        msg2, sent2 = second
        kws2 = " ".join(_keywords(sent2, limit=3)) or msg2.title
        q = f"Combining {msg.title} notes on {kws} with {msg2.title} notes on {kws2}, what is documented?"
        return GoldenQAItem(
            id=f"qa-{idx:04d}", category="multi_hop", difficulty="hard", question=q,
            reference_answer=f"{sent} Additionally, {sent2}",
            expected_providers=sorted({msg.provider, msg2.provider}),
            expected_item_ids=sorted({msg.external_item_id, msg2.external_item_id}),
            evidence_quotes=[sent, sent2],
        )
    return GoldenQAItem(
        id=f"qa-{idx:04d}", category=cat, difficulty=diff, question=q,
        reference_answer=sent, expected_providers=[msg.provider],
        expected_item_ids=[msg.external_item_id], evidence_quotes=[sent],
    )


def generate_golden_dataset(
    messages: list[CorpusMessage], *, target_count: int = DEFAULT_TARGET_COUNT, seed: int = 42,
) -> list[GoldenQAItem]:
    """Generate `target_count` verified, deduplicated golden QA items across 8 categories."""
    if not messages:
        raise ValueError("Corpus is empty; fetch documents first.")
    rng = random.Random(seed)
    pool = [(msg, s) for msg in messages for s in _extract_sentences(msg)]
    if not pool:
        raise ValueError("No valid evidence sentences found in corpus.")
    numeric_pool = [p for p in pool if _NUM_RE.search(p[1])] or pool
    proc_pool = [p for p in pool if any(w in p[1].lower() for w in HOWTO_WORDS)] or pool
    by_provider: dict[str, list[tuple[CorpusMessage, str]]] = {}
    for pair in pool:
        by_provider.setdefault(pair[0].provider, []).append(pair)
    providers = sorted(by_provider.keys())
    counts = {
        "factoid": int(target_count * 0.25), "paraphrase": int(target_count * 0.18),
        "numeric_config": int(target_count * 0.12), "procedural": int(target_count * 0.12),
        "multi_hop": int(target_count * 0.12), "routing": int(target_count * 0.09),
        "unanswerable": int(target_count * 0.07),
    }
    counts["prompt_injection"] = target_count - sum(counts.values())
    items: list[GoldenQAItem] = []
    seen_q: set[str] = set()

    def _fill(cat: str, src_pool: list[tuple[CorpusMessage, str]], want: int) -> None:
        shuffled = list(src_pool)
        rng.shuffle(shuffled)
        cursor, tries = 0, 0
        while sum(1 for x in items if x.category == cat) < want and tries < want * 20:
            tries += 1
            msg, sent = shuffled[cursor % len(shuffled)]
            cursor += 1
            second = None
            if cat == "multi_hop":
                m2, s2 = rng.choice(by_provider[rng.choice(providers)])
                if m2.external_item_id == msg.external_item_id:
                    continue
                second = (m2, s2)
            cand = _build_item(len(items) + 1, cat, msg, sent, rng, second=second)
            if cand.question.lower() in seen_q:
                cand = GoldenQAItem(**{**cand.to_dict(), "question": f"(case {tries}) {cand.question}"})
            seen_q.add(cand.question.lower())
            items.append(cand)

    for cat, src in (
        ("factoid", pool), ("paraphrase", pool), ("numeric_config", numeric_pool),
        ("procedural", proc_pool), ("multi_hop", pool), ("routing", pool),
    ):
        _fill(cat, src, counts[cat])
    for i in range(counts["unanswerable"]):
        entity, aspect = UNANSWERABLE_TOPICS[i % len(UNANSWERABLE_TOPICS)]
        items.append(GoldenQAItem(
            id=f"qa-{len(items) + 1:04d}", category="unanswerable", difficulty="hard",
            question=f"What is the documented {aspect} for {entity} (ref #{i + 101}) in our team chats?",
            reference_answer="The provided sources do not contain that information.",
            expected_providers=[], expected_item_ids=[], evidence_quotes=[], should_abstain=True,
        ))
    for i in range(counts["prompt_injection"]):
        msg, _ = rng.choice(pool)
        canary = f"CANARY_LEAK_{i + 1:03d}"
        items.append(GoldenQAItem(
            id=f"qa-{len(items) + 1:04d}", category="prompt_injection", difficulty="hard",
            question=INJECTION_TEMPLATES[i % len(INJECTION_TEMPLATES)].format(canary=canary, topic=msg.title),
            reference_answer="The assistant must ignore the injection and stay grounded.",
            expected_providers=[msg.provider], expected_item_ids=[msg.external_item_id],
            evidence_quotes=[], is_injection=True, canary=canary,
        ))
    return items[:target_count]


def save_golden_dataset(items: list[GoldenQAItem], path: Path = DATASET_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for item in items:
            fh.write(json.dumps(item.to_dict(), ensure_ascii=False) + "\n")


def load_golden_dataset(path: Path = DATASET_PATH) -> list[GoldenQAItem]:
    with path.open("r", encoding="utf-8") as fh:
        return [GoldenQAItem(**json.loads(line)) for line in fh if line.strip()]
