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


def split_into_passages(
    text: str,
    *,
    min_chars: int = MIN_PASSAGE_CHARS,
    max_chars: int = MAX_PASSAGE_CHARS,
    max_passages: int = MAX_MESSAGES_PER_SOURCE,
) -> list[str]:
    """Pack paragraphs into retrieval-sized chat passages with complete sentences."""
    paragraphs = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", text)]
    paragraphs = [p for p in paragraphs if len(p) >= 40 and sum(c.isalpha() for c in p) >= 25]

    passages: list[str] = []
    buf = ""
    for para in paragraphs:
        if len(para) > max_chars:
            if len(buf) >= min_chars:
                passages.append(buf)
                buf = ""
            for start in range(0, len(para), max_chars - 80):
                piece = para[start : start + max_chars].strip()
                if len(piece) >= min_chars:
                    passages.append(piece)
                if len(passages) >= max_passages:
                    return passages[:max_passages]
            continue
        candidate = f"{buf} {para}".strip() if buf else para
        if len(candidate) <= max_chars:
            buf = candidate
        else:
            if len(buf) >= min_chars:
                passages.append(buf)
            buf = para
        if len(passages) >= max_passages:
            return passages[:max_passages]
    if len(buf) >= min_chars and len(passages) < max_passages:
        passages.append(buf)
    return passages


def format_source_as_messages(
    spec: SourceSpec,
    raw_text: str,
    *,
    base_time: datetime,
    source_index: int,
) -> tuple[list[CorpusMessage], str]:
    """Wrap cleaned web passages as realistic Discord or Google Chat messages."""
    digest = hashlib.sha256(raw_text.encode("utf-8", errors="ignore")).hexdigest()
    cleaned = clean_document_text(raw_text, spec.fmt)
    passages = split_into_passages(cleaned)
    messages: list[CorpusMessage] = []
    prefix = "dc" if spec.provider == "discord" else "gc"
    ext_source = "guild-sank-eval" if spec.provider == "discord" else "gchat-sank-eval"

    for idx, passage in enumerate(passages):
        ts = (base_time + timedelta(hours=source_index * 6, minutes=idx * 17)).isoformat()
        header = (
            f"[{spec.container_id}] {spec.author} sharing notes from {spec.title} "
            f"(part {idx + 1}/{len(passages)}): "
        )
        messages.append(
            CorpusMessage(
                external_item_id=f"{prefix}-{spec.source_id}-{idx + 1:03d}",
                provider=spec.provider,
                external_source_id=ext_source,
                external_container_id=spec.container_id,
                author=spec.author,
                timestamp=ts,
                title=spec.title,
                topic=spec.topic,
                content=f"{header}{passage}",
                source_url=spec.url,
                source_sha256=digest,
                chunk_hint=idx,
            )
        )
    return messages, digest


def _download(url: str, timeout: int = 20) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "sank-rag-eval/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def fetch_and_save_corpus(
    *,
    sources: tuple[SourceSpec, ...] = CORPUS_SOURCES,
    corpus_path: Path = CORPUS_PATH,
    manifest_path: Path = MANIFEST_PATH,
) -> dict[str, object]:
    """Download all configured web documents and write corpus.jsonl + manifest.json."""
    corpus_path.parent.mkdir(parents=True, exist_ok=True)
    base_time = datetime(2026, 11, 1, 9, 0, tzinfo=UTC)
    all_messages: list[CorpusMessage] = []
    manifest_sources: list[dict[str, object]] = []
    failures: list[dict[str, str]] = []

    for idx, spec in enumerate(sources):
        try:
            raw = _download(spec.url)
        except Exception as exc:  # noqa: BLE001
            failures.append({"source_id": spec.source_id, "url": spec.url, "error": str(exc)})
            continue
        msgs, digest = format_source_as_messages(spec, raw, base_time=base_time, source_index=idx)
        all_messages.extend(msgs)
        manifest_sources.append(
            {
                "source_id": spec.source_id,
                "title": spec.title,
                "url": spec.url,
                "provider": spec.provider,
                "container_id": spec.container_id,
                "bytes": len(raw.encode("utf-8")),
                "sha256": digest,
                "messages": len(msgs),
            }
        )

    with corpus_path.open("w", encoding="utf-8") as fh:
        for msg in all_messages:
            fh.write(json.dumps(msg.to_dict(), ensure_ascii=False) + "\n")

    manifest: dict[str, object] = {
        "fetched_at": datetime.now(UTC).isoformat(),
        "total_sources": len(manifest_sources),
        "total_messages": len(all_messages),
        "sources": manifest_sources,
        "failures": failures,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest
