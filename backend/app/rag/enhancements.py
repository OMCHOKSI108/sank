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
_NUMERIC_CITE_RE = re.compile(r"\[(\d+)\]")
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
    entity_matches = re.findall(r"[a-z]+-[a-z0-9]+(?:\s*\([^)]+\))?", cleaned, flags=re.IGNORECASE)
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
