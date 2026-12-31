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
