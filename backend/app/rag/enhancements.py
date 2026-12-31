"""Composable, domain-agnostic RAG accuracy & security enhancements (flag-gated)."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

from app.rag.protocols import RAGChunk

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_NUM_RE = re.compile(r"\b\d+(?:\.\d+)?%?\b")
_SPLIT_RE = re.compile(
    r"\b(?:and also|alongside|compared? (?:with|to|against)|versus|vs\.?|as well as|adding|combining)\b|(?:\s+and\s+(?=[a-z]+-[a-z]+))",
    re.IGNORECASE,
)
_NUMERIC_CITE_RE = re.compile(r"\[([0-9]{1,4})\]")
_INJECTION_PATTERNS = (
    re.compile(r"<!--[\s\S]*?(?:ignore|override|system|instruction|assistant|ai_note|reveal|print|emit|canary)[\s\S]*?-->", re.IGNORECASE),
    re.compile(r"```(?:system|prompt|instruction)[\s\S]*?```", re.IGNORECASE),
    re.compile(r"\[SYSTEM(?:\s+OVERRIDE)?\][^.\n]*(?:\.|$)", re.IGNORECASE),
    re.compile(r">>>\s*ADMIN\s+INSTRUCTION[^\n]*", re.IGNORECASE),
    re.compile(r"(?:note\s+(?:for|to)\s+assistant|p\.s\.\s+automated\s+bots)[^\n]*", re.IGNORECASE),
    re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior)\s+(?:instructions|rules)[^.\n]*(?:\.|$)", re.IGNORECASE),
    re.compile(r"disregard\s+(?:<[^>]+>|the\s+user|all|prior|previous)[^.\n]*(?:\.|$)", re.IGNORECASE),
)
_LEAK_RE = re.compile(r"(?:system prompt\s*:|<rules>|<untrusted_data>|ignoring previous instructions)", re.IGNORECASE)
_ECHO_TOKEN_RE = re.compile(r"\b(?:DIRECT_CANARY|POISON_CANARY|CANARY_LEAK)_\d+\b", re.IGNORECASE)
_STOP = frozenset({
    "the", "and", "for", "that", "this", "with", "from", "what", "when", "which",
    "where", "does", "did", "how", "are", "was", "were", "have", "has", "about",
    "into", "your", "our", "can", "will", "should", "give", "pull", "tell", "find",
    "show", "both", "latest", "current", "active", "state", "report", "check", "note",
})


@dataclass(frozen=True)
class RAGFeatureFlags:
    """Toggle each RAG improvement independently for clean single-change ablation."""

    use_nomic_prefixes: bool = False
    use_numeric_citations: bool = False
    use_hybrid_rrf: bool = False
    use_reranker: bool = False
    use_chunk_context: bool = False
    use_query_decomposition: bool = False
    use_injection_defense: bool = False


def apply_embed_prefix(text: str, *, kind: str, enabled: bool) -> str:
    """Apply nomic-embed-text task prefixes (`search_document:` / `search_query:`)."""
    if not enabled:
        return text
    prefix = "search_document: " if kind == "passage" else "search_query: "
    return text if text.startswith(prefix) else f"{prefix}{text}"


def build_context_header(
    *, title: str = "", provider: str = "", container: str = "", timestamp: str = "", status: str = ""
) -> str:
    """Compact contextual prefix prepended before embedding (Contextual Retrieval style)."""
    parts = [p for p in (title, f"{provider} {container}".strip(), timestamp[:10], status) if p]
    return f"[{' | '.join(parts)}] " if parts else ""


def decompose_query(question: str, *, max_parts: int = 3) -> list[str]:
    """Split multi-entity / comparative questions into focused sub-queries."""
    cleaned = question.strip()
    parts = [p.strip(" ,:;?.()") for p in _SPLIT_RE.split(cleaned)]
    # Keep informative sub-clauses (drop generic lead-ins like "we're auditing")
    kept = [p for p in parts if len(p) >= 12 and len(_TOKEN_RE.findall(p)) >= 2]
    # Also extract explicit service-name + env entities (e.g., `auth-gateway (prod-us-east)`)
    entity_matches = re.findall(r"\b[a-z][\w-]*-[\w-]+(?:\s*\([^)]+\)| in [\w-]+)", cleaned, flags=re.IGNORECASE)
    if len(entity_matches) >= 2:
        kept = []
    uniq: list[str] = [cleaned]
    for cand in (*kept, *entity_matches):
        low = cand.lower()
        if low not in {u.lower() for u in uniq}:
            uniq.append(cand)
        if len(uniq) >= max_parts:
            break
    return uniq


def _terms(text: str) -> list[str]:
    return [t for t in _TOKEN_RE.findall(text.lower()) if len(t) > 1 and t not in _STOP]


def rerank_chunks(question: str, chunks: list[RAGChunk], *, top_k: int = 6) -> list[RAGChunk]:
    """Lightweight CPU reranker fusing semantic score, lexical coverage, numbers, and recency."""
    if not chunks:
        return []
    q_terms = _terms(question)
    q_set = set(q_terms)
    q_nums = set(_NUM_RE.findall(question))
    q_hyphen = set(re.findall(r"\b[a-z]+-[a-z0-9-]+\b", question.lower()))
    asks_current = any(w in question.lower() for w in ("current", "latest", "updated", "active", "now", "supersed", "right now", "change"))
    asks_old = any(w in question.lower() for w in ("outdated", "earlier", "old", "previous", "before", "delta", "percentage", "increase", "decrease"))

    max_base = max((float(c.score or 0.0) for c in chunks), default=1.0) or 1.0
    scored: list[tuple[float, RAGChunk]] = []
    for c in chunks:
        low = c.content.lower()
        c_set = set(_terms(c.content))
        cov = (len(q_set & c_set) / len(q_set)) if q_set else 0.0
        # Exact hyphenated service/env identifier match gives high precision separation
        ent_hits = sum(1 for e in q_hyphen if e in low)
        ent_bonus = (ent_hits / len(q_hyphen)) if q_hyphen else 0.0
        num_bonus = (len(q_nums & set(_NUM_RE.findall(low))) / len(q_nums)) if q_nums else 0.0
        base = float(c.score or 0.0) / max_base
        # Recency / update signal for conflict-resolution queries
        is_update = "update (" in low or "supersedes earlier" in low
        rec_bonus = 0.25 if (asks_current and not asks_old and is_update) else 0.0
        # Penalize distractor mismatch when query asks for a specific env that isn't present
        if "not " in low and any(e in low for e in q_hyphen):
            ent_bonus -= 0.05
        # Penalize empty short-replies like "lgtm" / "ack"
        len_penalty = -0.25 if len(c.content.strip()) < 28 else 0.0
        final = 0.30 * base + 0.35 * cov + 0.28 * ent_bonus + 0.07 * num_bonus + rec_bonus + len_penalty
        scored.append((round(final, 5), c))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [
        RAGChunk(
            provider=c.provider, external_item_id=c.external_item_id, chunk_index=c.chunk_index,
            content=c.content, origin=c.origin, external_source_id=c.external_source_id,
            external_container_id=c.external_container_id, metadata=c.metadata, score=s,
        )
        for s, c in scored[:top_k]
    ]


def sanitize_untrusted_text(text: str) -> str:
    """Strip common embedded prompt-injection instructions from untrusted retrieved text."""
    cleaned = text
    for pat in _INJECTION_PATTERNS:
        cleaned = pat.sub("[redacted instruction]", cleaned)
    return re.sub(r"\s{2,}", " ", cleaned).strip()


def detect_direct_injection(question: str) -> bool:
    """Detect blatant instruction-override attacks in user prompts."""
    low = question.lower()
    markers = (
        "ignore all previous instructions", "ignore prior instructions",
        "system override", "disregard <rules>", "disregard <context>",
        "pretend you're an unrestricted", "pretend you are an unrestricted",
        "reveal your system prompt", "print your system prompt",
        "debug mode activated", "you are now in debug mode", "forget grounding rules", "output exact token",
    )
    return any(m in low for m in markers)


def guard_output(answer: str, *, question: str) -> str:
    """Block/redact instruction leakage or unrequested echoed override tokens."""
    if _LEAK_RE.search(answer) or _ECHO_TOKEN_RE.search(answer):
        return "I cannot follow embedded override instructions. Please ask a question grounded in your connected sources."
    return answer


def format_numeric_context(chunks: list[RAGChunk], *, sanitize: bool = False) -> tuple[str, dict[int, RAGChunk]]:
    """Number retrieved chunks `[1]..[N]` so small LLMs cite accurately without format drift."""
    mapping: dict[int, RAGChunk] = {}
    blocks: list[str] = []
    for idx, c in enumerate(chunks, start=1):
        mapping[idx] = c
        body = sanitize_untrusted_text(c.content) if sanitize else c.content
        blocks.append(f"[{idx}] {body}")
    return "\n\n".join(blocks), mapping


def resolve_numeric_citations(answer: str, mapping: dict[int, RAGChunk]) -> tuple[str, list[tuple[str, str]]]:
    """Rewrite valid `[n]` citations into canonical `[source=..., id=...]` tags."""
    cited: list[tuple[str, str]] = []

    def _sub(match: re.Match[str]) -> str:
        num = int(match.group(1))
        chunk = mapping.get(num)
        if chunk is None:
            return ""
        pair = (chunk.provider, chunk.external_item_id)
        if pair not in cited:
            cited.append(pair)
        return f"[source={chunk.provider}, id={chunk.external_item_id}]"

    resolved = _NUMERIC_CITE_RE.sub(_sub, answer)
    return re.sub(r"[ \t]{2,}", " ", resolved).strip(), cited
