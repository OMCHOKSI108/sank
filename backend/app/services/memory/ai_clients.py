"""Embedding and LLM HTTP clients (Ollama + NVIDIA OpenAI-compatible API)."""

from __future__ import annotations

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from app.integrations.http_utils import request_with_retry
from service_constants import EMBEDDING_HTTP_TIMEOUT_SECONDS, LLM_HTTP_TIMEOUT_SECONDS


async def embed_texts(texts: list[str]) -> list[list[float]]:
    """Generate vector embeddings for one or more texts via configured provider."""
    if not texts:
        return []
    provider = settings.embedding_provider.strip().lower()
    base_url = settings.embedding_base_url.rstrip("/")
    model = settings.embedding_model.strip()

    if provider == "ollama":
        response = await request_with_retry(
            "POST",
            f"{base_url}/api/embed",
            json_body={"model": model, "input": texts},
            timeout=EMBEDDING_HTTP_TIMEOUT_SECONDS,
        )
        if response.status_code >= 400:
            raise AuthServiceError(f"Ollama embedding error ({response.status_code}).", 502)
        vectors = response.json().get("embeddings") or []
    elif provider == "openai_compatible":
        api_key = (settings.embedding_api_key or settings.nvidia_api_key).strip()
        if not api_key:
            raise AuthServiceError("EMBEDDING_API_KEY is not configured.", 503)
        response = await request_with_retry(
            "POST",
            f"{base_url}/embeddings",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json_body={"model": model, "input": texts, "encoding_format": "float"},
            timeout=EMBEDDING_HTTP_TIMEOUT_SECONDS,
        )
        if response.status_code >= 400:
            raise AuthServiceError(f"Embedding API error ({response.status_code}).", 502)
        rows = sorted(response.json().get("data") or [], key=lambda item: item.get("index", 0))
        vectors = [row["embedding"] for row in rows if isinstance(row.get("embedding"), list)]
    else:
        raise AuthServiceError(f"Unsupported embedding provider: {provider}", 503)

    if len(vectors) != len(texts):
        raise AuthServiceError("Embedding response count mismatch.", 502)
    expected_dim = settings.embedding_dimension
    if any(len(vec) != expected_dim for vec in vectors):
        raise AuthServiceError(
            f"Embedding dimension mismatch: expected {expected_dim}.",
            502,
        )
    return vectors


async def generate_chat_reply(system_prompt: str, user_prompt: str, *, max_tokens: int = 400) -> str:
    """Generate a concise reply from NVIDIA's OpenAI-compatible chat endpoint."""
    api_key = settings.nvidia_api_key.strip()
    if not api_key:
        raise AuthServiceError("NVIDIA_API_KEY is not configured.", 503)
    base_url = settings.nvidia_base_url.rstrip("/")
    response = await request_with_retry(
        "POST",
        f"{base_url}/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json_body={
            "model": settings.nvidia_llm_model.strip(),
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "max_tokens": max_tokens,
            "temperature": 0.2,
        },
        timeout=LLM_HTTP_TIMEOUT_SECONDS,
    )
    if response.status_code >= 400:
        raise AuthServiceError(f"LLM API error ({response.status_code}).", 502)
    choices = response.json().get("choices") or []
    message = choices[0].get("message", {}) if choices else {}
    content = (message.get("content") or "").strip()
    if not content:
        raise AuthServiceError("LLM returned an empty response.", 502)
    return content
