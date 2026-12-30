"""Deterministic overlapping text chunker for context memory ingestion."""

from service_constants import MEMORY_CHUNK_MAX_CHARS, MEMORY_CHUNK_OVERLAP


def chunk_text(
    text: str,
    *,
    max_chars: int = MEMORY_CHUNK_MAX_CHARS,
    overlap: int = MEMORY_CHUNK_OVERLAP,
) -> list[str]:
    """Split text into trimmed overlapping chunks up to `max_chars` characters."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]
    step = max(1, max_chars - min(overlap, max_chars - 1))
    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(len(cleaned), start + max_chars)
        if end < len(cleaned):
            ws = cleaned.rfind(" ", start + max_chars // 2, end)
            if ws > start:
                end = ws
        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(cleaned):
            break
        start = max(start + 1, end - overlap) if step else end
    return chunks
