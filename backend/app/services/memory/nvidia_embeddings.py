"""OpenAI-compatible async embedding client with Retry-After and 5xx backoff."""

from __future__ import annotations

import asyncio
from typing import Literal

import httpx

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from app.services.memory.constants import (
    BACKOFF_BASE_SECONDS,
    BACKOFF_MAX_SECONDS,
    normalize_openai_base_url,
)


def _backoff_seconds(response: httpx.Response, attempt: int) -> float:
    retry_after = response.headers.get("Retry-After")
    if retry_after:
        try:
            return min(max(float(retry_after), 0.1), BACKOFF_MAX_SECONDS)
        except ValueError:
            pass
    return min(BACKOFF_BASE_SECONDS * (2**attempt), BACKOFF_MAX_SECONDS)


async def _embed_batch(
    texts: list[str],
    *,
    input_type: Literal["passage", "query"],
) -> list[list[float]]:
    api_key = settings.resolved_embedding_api_key
    if not api_key:
        raise AuthServiceError("EMBEDDING_API_KEY / NVIDIA_API_KEY is not configured.", 503)

    url = f"{normalize_openai_base_url(settings.resolved_embedding_base_url)}/embeddings"
    payload: dict[str, object] = {
        "model": settings.embedding_model.strip(),
        "input": texts,
        "dimensions": settings.embedding_dim,
        "encoding_format": "float",
    }
    if settings.embedding_send_input_type:
        payload["input_type"] = input_type
        payload["truncate"] = "END"

    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    max_retries = settings.llm_max_retries
    last_status = 502

    for attempt in range(max_retries + 1):
        try:
            async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
                response = await client.post(url, headers=headers, json=payload)
        except httpx.HTTPError as exc:
            if attempt >= max_retries:
                raise AuthServiceError("Embedding service request failed.", 502) from exc
            await asyncio.sleep(min(BACKOFF_BASE_SECONDS * (2**attempt), BACKOFF_MAX_SECONDS))
            continue

        last_status = response.status_code
        if response.status_code == 429 or response.status_code >= 500:
            if attempt >= max_retries:
                break
            await asyncio.sleep(_backoff_seconds(response, attempt))
            continue
        if response.status_code >= 400:
            raise AuthServiceError(f"Embedding API error ({response.status_code}).", 502)

        rows = sorted(response.json().get("data") or [], key=lambda item: item.get("index", 0))
        vectors = [row["embedding"] for row in rows if isinstance(row.get("embedding"), list)]
        if len(vectors) != len(texts):
            raise AuthServiceError("Embedding response count mismatch.", 502)
        expected = settings.embedding_dim
        for vec in vectors:
            if len(vec) != expected:
                raise AuthServiceError(
                    f"Embedding dimension mismatch: expected {expected}, got {len(vec)}.",
                    502,
                )
        return vectors

    raise AuthServiceError(f"Embedding API failed after retries ({last_status}).", 502)


async def embed_passages(texts: list[str]) -> list[list[float]]:
    """Embed text passages in batches using `input_type='passage'` when enabled."""
    if not texts:
        return []
    batch_size = settings.embedding_batch_size
    out: list[list[float]] = []
    for start in range(0, len(texts), batch_size):
        out.extend(await _embed_batch(texts[start : start + batch_size], input_type="passage"))
    return out


async def embed_query(text: str) -> list[float]:
    """Embed a single search query using `input_type='query'` when enabled."""
    vectors = await _embed_batch([text], input_type="query")
    return vectors[0]
