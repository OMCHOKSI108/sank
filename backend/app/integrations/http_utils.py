"""Shared async HTTP helper with explicit timeouts and 429 Retry-After handling."""

from __future__ import annotations

import asyncio
from typing import Any

import httpx

from service_constants import (
    HTTP_DEFAULT_TIMEOUT_SECONDS,
    HTTP_RATE_LIMIT_MAX_RETRIES,
    HTTP_RATE_LIMIT_MAX_SLEEP_SECONDS,
)


def _retry_delay_seconds(response: httpx.Response, attempt: int) -> float:
    raw_header = response.headers.get("Retry-After")
    if raw_header:
        try:
            return min(max(float(raw_header), 0.0), HTTP_RATE_LIMIT_MAX_SLEEP_SECONDS)
        except ValueError:
            pass
    try:
        payload = response.json()
        if isinstance(payload, dict) and isinstance(payload.get("retry_after"), (int, float)):
            return min(max(float(payload["retry_after"]), 0.0), HTTP_RATE_LIMIT_MAX_SLEEP_SECONDS)
    except ValueError:
        pass
    return min(0.5 * (attempt + 1), HTTP_RATE_LIMIT_MAX_SLEEP_SECONDS)


async def request_with_retry(
    method: str,
    url: str,
    *,
    headers: dict[str, str] | None = None,
    params: dict[str, Any] | None = None,
    data: dict[str, Any] | None = None,
    json_body: dict[str, Any] | list[dict[str, Any]] | None = None,
    timeout: float = HTTP_DEFAULT_TIMEOUT_SECONDS,
    max_retries: int = HTTP_RATE_LIMIT_MAX_RETRIES,
) -> httpx.Response:
    """Execute an async HTTP request with timeout and bounded 429 retry handling."""
    last_response: httpx.Response | None = None
    for attempt in range(max_retries + 1):
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.request(
                method,
                url,
                headers=headers,
                params=params,
                data=data,
                json=json_body,
            )
        if response.status_code != 429 or attempt >= max_retries:
            return response
        last_response = response
        await asyncio.sleep(_retry_delay_seconds(response, attempt))
    assert last_response is not None
    return last_response
