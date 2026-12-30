"""OpenAI-compatible async chat & structured JSON client for NVIDIA endpoints."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import httpx

from app.core.config import settings
from app.core.exceptions import AuthServiceError
from app.services.memory.constants import (
    BACKOFF_BASE_SECONDS,
    BACKOFF_MAX_SECONDS,
    CHAT_MAX_TOKENS,
    ROUTER_MAX_TOKENS,
    normalize_openai_base_url,
)


def _retry_delay(response: httpx.Response, attempt: int) -> float:
    raw = response.headers.get("Retry-After")
    if raw:
        try:
            return min(max(float(raw), 0.1), BACKOFF_MAX_SECONDS)
        except ValueError:
            pass
    return min(BACKOFF_BASE_SECONDS * (2**attempt), BACKOFF_MAX_SECONDS)


async def _chat_request(payload: dict[str, Any]) -> str:
    api_key = settings.resolved_llm_api_key
    if not api_key:
        raise AuthServiceError("LLM_API_KEY / NVIDIA_API_KEY is not configured.", 503)

    url = f"{normalize_openai_base_url(settings.resolved_llm_base_url)}/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    max_retries = settings.llm_max_retries
    last_status = 502

    for attempt in range(max_retries + 1):
        try:
            async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
                response = await client.post(url, headers=headers, json=payload)
        except httpx.HTTPError as exc:
            if attempt >= max_retries:
                raise AuthServiceError("LLM service request failed.", 502) from exc
            await asyncio.sleep(min(BACKOFF_BASE_SECONDS * (2**attempt), BACKOFF_MAX_SECONDS))
            continue

        last_status = response.status_code
        if response.status_code == 429 or response.status_code >= 500:
            if attempt >= max_retries:
                break
            await asyncio.sleep(_retry_delay(response, attempt))
            continue
        if response.status_code >= 400:
            raise AuthServiceError(f"LLM API error ({response.status_code}).", 502)

        choices = response.json().get("choices") or []
        message = choices[0].get("message", {}) if choices else {}
        content = (message.get("content") or "").strip()
        if not content:
            raise AuthServiceError("LLM returned an empty response.", 502)
        return content

    raise AuthServiceError(f"LLM API failed after retries ({last_status}).", 502)


async def complete_text(
    system_prompt: str,
    user_prompt: str,
    *,
    model: str | None = None,
    max_tokens: int = CHAT_MAX_TOKENS,
    temperature: float = 0.2,
) -> str:
    """Generate a grounded text reply using `LLM_CHAT_MODEL` by default."""
    payload: dict[str, Any] = {
        "model": (model or settings.llm_chat_model).strip(),
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    return await _chat_request(payload)


async def complete_json(
    *,
    schema_name: str,
    json_schema: dict[str, Any],
    system_prompt: str,
    user_prompt: str,
    model: str | None = None,
    disable_thinking: bool | None = None,
    max_tokens: int = ROUTER_MAX_TOKENS,
) -> dict[str, Any]:
    """Generate structured JSON using OpenAI `response_format.json_schema` (never nvext)."""
    use_no_think = (
        settings.llm_router_disable_thinking if disable_thinking is None else disable_thinking
    )
    payload: dict[str, Any] = {
        "model": (model or settings.llm_router_model).strip(),
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": schema_name, "schema": json_schema},
        },
        "max_tokens": max_tokens,
        "temperature": 0,
    }
    if use_no_think:
        payload["chat_template_kwargs"] = {"enable_thinking": False}
    raw = await _chat_request(payload)
    return json.loads(raw)
