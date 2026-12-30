"""Provider-agnostic OpenAI-compatible async embedding client (OpenRouter/NVIDIA)."""

from __future__ import annotations

import asyncio
import math
from typing import Literal

import httpx

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from app.services.memory.constants import (
    BACKOFF_BASE_SECONDS,
    BACKOFF_MAX_SECONDS,
    normalize_openai_base_url,
)
from service_constants import OPENROUTER_APP_TITLE


def _backoff_seconds(response: httpx.Response, attempt: int) -> float:
    retry_after = response.headers.get("Retry-After")
    if retry_after:
        try:
            return min(max(float(retry_after), 0.1), BACKOFF_MAX_SECONDS)
        except ValueError:
            pass
    return min(BACKOFF_BASE_SECONDS * (2**attempt), BACKOFF_MAX_SECONDS)


def _normalize_vector(
    raw_vec: list[float],
    *,
    expected_dim: int,
    mrl_truncate: bool,
) -> list[float]:
    if not raw_vec or not all(isinstance(x, (int, float)) and math.isfinite(x) for x in raw_vec):
        raise AuthServiceError("Embedding vector contains non-finite values.", 502)
    if len(raw_vec) == expected_dim:
        norm = math.sqrt(sum(float(x) * float(x) for x in raw_vec))
        if norm == 0.0:
            raise AuthServiceError("Embedding vector has zero norm.", 502)
        return [float(x) for x in raw_vec]
    if len(raw_vec) > expected_dim and mrl_truncate:
        sliced = [float(x) for x in raw_vec[:expected_dim]]
        norm = math.sqrt(sum(x * x for x in sliced))
        if norm == 0.0:
            raise AuthServiceError("Truncated MRL embedding vector has zero norm.", 502)
        return [x / norm for x in sliced]
    raise AuthServiceError(
        f"Embedding dimension mismatch: expected {expected_dim}, got {len(raw_vec)}.",
        502,
    )


def _build_headers(url: str, api_key: str) -> dict[str, str]:
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    if "openrouter.ai" in url.lower():
        headers["HTTP-Referer"] = settings.frontend_url.rstrip("/")
        headers["X-Title"] = OPENROUTER_APP_TITLE
    return headers


def _extract_error_detail(response: httpx.Response) -> str:
    try:
        body = response.json()
        if isinstance(body, dict):
            err = body.get("error")
            if isinstance(err, dict) and err.get("message"):
                return str(err["message"])[:180]
            if body.get("detail"):
                return str(body["detail"])[:180]
    except ValueError:
        pass
    return ""


async def _embed_batch(
    texts: list[str],
    *,
    input_type: Literal["passage", "query"],
) -> list[list[float]]:
    api_key = settings.resolved_embedding_api_key
    if not api_key:
        raise AuthServiceError(
            "EMBEDDING_API_KEY / OPENROUTER_API_KEY / NVIDIA_API_KEY is not configured.",
            503,
        )

    url = f"{normalize_openai_base_url(settings.resolved_embedding_base_url)}/embeddings"
    payload: dict[str, object] = {
        "model": settings.embedding_model.strip(),
        "input": texts,
        "encoding_format": "float",
    }
    if settings.embedding_dim > 0:
        payload["dimensions"] = settings.embedding_dim
    if settings.embedding_send_input_type:
        payload["input_type"] = input_type
    if settings.embedding_send_truncate:
        payload["truncate"] = "END"

    headers = _build_headers(url, api_key)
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
        if response.status_code == 402:
            detail = _extract_error_detail(response)
            msg = "Insufficient embedding provider credits (HTTP 402)."
            raise AuthServiceError(f"{msg} {detail}".strip(), 402)
        if response.status_code == 429 or response.status_code >= 500:
            if attempt >= max_retries:
                break
            await asyncio.sleep(_backoff_seconds(response, attempt))
            continue
        if response.status_code >= 400:
            detail = _extract_error_detail(response)
            msg = f"Embedding API error ({response.status_code})."
            raise AuthServiceError(f"{msg} {detail}".strip(), 502)

        rows = sorted(response.json().get("data") or [], key=lambda item: item.get("index", 0))
        vectors = [row["embedding"] for row in rows if isinstance(row.get("embedding"), list)]
        if len(vectors) != len(texts):
            raise AuthServiceError("Embedding response count mismatch.", 502)
        return [
            _normalize_vector(
                vec,
                expected_dim=settings.embedding_dim,
                mrl_truncate=settings.embedding_mrl_truncate,
            )
            for vec in vectors
        ]

    raise AuthServiceError(f"Embedding API failed after retries ({last_status}).", 502)


async def embed_passages(texts: list[str]) -> list[list[float]]:
    """Embed text passages in batches."""
    if not texts:
        return []
    batch_size = settings.embedding_batch_size
    out: list[list[float]] = []
    for start in range(0, len(texts), batch_size):
        out.extend(await _embed_batch(texts[start : start + batch_size], input_type="passage"))
    return out


async def embed_query(text: str) -> list[float]:
    """Embed a single search query."""
    vectors = await _embed_batch([text], input_type="query")
    return vectors[0]
