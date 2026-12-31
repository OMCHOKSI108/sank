"""Fetch public web docs and transform them into Discord & Google Chat message streams."""

from __future__ import annotations

import hashlib
import json
import re
import urllib.request
from datetime import UTC, datetime, timedelta
from pathlib import Path

from tests.rag_eval.corpus_sources import CORPUS_SOURCES
from tests.rag_eval.schemas import CorpusMessage, SourceSpec

DATA_DIR = Path(__file__).resolve().parent / "data"
CORPUS_PATH = DATA_DIR / "corpus.jsonl"
MANIFEST_PATH = DATA_DIR / "manifest.json"
MIN_PASSAGE_CHARS = 120
MAX_PASSAGE_CHARS = 950
MAX_MESSAGES_PER_SOURCE = 24

_CODE_FENCE_RE = re.compile(r"```[\s\S]*?```", re.MULTILINE)
_HTML_COMMENT_RE = re.compile(r"<!--[\s\S]*?-->")
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_FRONTMATTER_RE = re.compile(r"\A---\s*\n[\s\S]*?\n---\s*\n")
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")
_RST_REF_RE = re.compile(r":[a-z]+:`([^`<]+)(?:<[^>]+>)?`")
_IMAGE_RE = re.compile(r"!\[[^\]]*\]\([^)]+\)")
_BAD_LINE_RE = re.compile(r"^(?:\{\*|```|\.\.|::|\s*\||\s*[-=*_~]{3,}\s*$|#+\s*$)")


def clean_document_text(raw: str, fmt: str) -> str:
    """Convert raw Markdown, RST, or Wikipedia summary JSON into clean prose paragraphs."""
    if fmt == "wiki_json":
        payload = json.loads(raw)
        title = str(payload.get("title") or "").strip()
        extract = str(payload.get("extract") or "").strip()
        return f"{title}\n\n{extract}".strip()

    text = _FRONTMATTER_RE.sub("", raw)
    text = _HTML_COMMENT_RE.sub(" ", text)
    text = _CODE_FENCE_RE.sub("\n", text)
    text = _IMAGE_RE.sub(" ", text)
    text = _MD_LINK_RE.sub(r"\1", text)
    text = _RST_REF_RE.sub(r"\1", text)
    text = _HTML_TAG_RE.sub(" ", text)
    text = re.sub(r"\{\{[^}]+\}\}", " ", text)
    text = re.sub(r"\{#[^}]+\}", " ", text)
    text = re.sub(r"^\s*///.*$", "", text, flags=re.MULTILINE)

    lines: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or _BAD_LINE_RE.match(stripped):
            lines.append("")
            continue
        if stripped.startswith(("http://", "https://")) and " " not in stripped:
            continue
        cleaned = re.sub(r"^#{1,6}\s+", "", stripped)
        cleaned = cleaned.replace("**", "").replace("__", "").replace("`", "")
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        lines.append(cleaned)
    return "\n".join(lines)
