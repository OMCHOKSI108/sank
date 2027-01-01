import asyncio
import math
from typing import Self

import pytest

from app.core.config import Settings
from app.core.exceptions import AuthServiceError
from app.services.memory import nvidia_embeddings, source_router
from app.services.memory.schemas import ActiveSource


class _FakeResp:
    def __init__(self, status_code: int, body: dict[str, object], headers: dict[str, str] | None = None) -> None:
        self.status_code = status_code
        self._body = body
        self.headers = headers or {}

    def json(self) -> dict[str, object]:
        return self._body


def test_openrouter_key_resolution_and_headers_without_input_type(monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = Settings(
        app_name="T",
        environment="test",
        debug=False,
        log_level="INFO",
        database_url="sqlite://",
        jwt_secret="s",
        jwt_algorithm="HS256",
        jwt_verification_expire_minutes=30,
        backend_url="http://localhost:8000",
        smtp_enabled=False,
        smtp_host="localhost",
        smtp_port=25,
        smtp_use_tls=False,
        smtp_password="",
        smtp_from_name="Sank",
        smtp_from_email="a@example.com",
        openrouter_api_key="or-secret-key",
        nvidia_api_key="nv-secret-key",
        embedding_base_url="https://openrouter.ai/api/v1",
        embedding_api_key="",
        llm_base_url="https://integrate.api.nvidia.com/v1",
        llm_api_key="",
    )
    assert cfg.resolved_embedding_api_key == "or-secret-key"
    assert cfg.resolved_llm_api_key == "nv-secret-key"

    captured: list[tuple[str, dict[str, str], dict[str, object]]] = []

    class FakeClient:
        def __init__(self, *a: object, **kw: object) -> None:
            pass

        async def __aenter__(self) -> Self:
            return self

        async def __aexit__(self, *a: object) -> None:
            return None

        async def post(self, url: str, headers: dict[str, str], json: dict[str, object]) -> _FakeResp:
            captured.append((url, headers, json))
            return _FakeResp(200, {"data": [{"index": 0, "embedding": [1.0] * 1024}]})

    monkeypatch.setattr("app.core.config.settings.openrouter_api_key", "or-test")
    monkeypatch.setattr("app.core.config.settings.embedding_api_key", "")
    monkeypatch.setattr("app.core.config.settings.embedding_base_url", "https://openrouter.ai/api/v1/v1/")
    monkeypatch.setattr("app.core.config.settings.embedding_dim", 1024)
    monkeypatch.setattr("app.core.config.settings.embedding_send_input_type", False)
    monkeypatch.setattr("app.core.config.settings.embedding_send_truncate", False)
    monkeypatch.setattr("app.services.memory.nvidia_embeddings.httpx.AsyncClient", FakeClient)

    vecs = asyncio.run(nvidia_embeddings.embed_passages(["hello"]))
    assert len(vecs[0]) == 1024
    url, headers, body = captured[0]
    assert url == "https://openrouter.ai/api/v1/embeddings"
    assert headers["X-Title"] == "Sank" and "HTTP-Referer" in headers
    assert body["dimensions"] == 1024
    assert "input_type" not in body and "truncate" not in body


def test_mrl_truncate_normalizes_and_non_mrl_rejects(monkeypatch: pytest.MonkeyPatch) -> None:
    raw_2048 = [2.0] * 1024 + [9.0] * 1024
    sliced = nvidia_embeddings._normalize_vector(raw_2048, expected_dim=1024, mrl_truncate=True)
    assert len(sliced) == 1024
    norm = math.sqrt(sum(x * x for x in sliced))
    assert abs(norm - 1.0) < 1e-6

    with pytest.raises(AuthServiceError, match="dimension mismatch"):
        nvidia_embeddings._normalize_vector(raw_2048, expected_dim=1024, mrl_truncate=False)

    with pytest.raises(AuthServiceError, match="zero norm"):
        nvidia_embeddings._normalize_vector([0.0] * 2048, expected_dim=1024, mrl_truncate=True)


def test_openrouter_402_fails_immediately_without_retry(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {"n": 0}

    class FakeClient:
        def __init__(self, *a: object, **kw: object) -> None:
            pass

        async def __aenter__(self) -> Self:
            return self

        async def __aexit__(self, *a: object) -> None:
            return None

        async def post(self, url: str, headers: dict[str, str], json: dict[str, object]) -> _FakeResp:
            calls["n"] += 1
            return _FakeResp(402, {"error": {"message": "Insufficient credits"}})

    monkeypatch.setattr("app.core.config.settings.openrouter_api_key", "or-secret-never-leak")
    monkeypatch.setattr("app.core.config.settings.embedding_api_key", "")
    monkeypatch.setattr("app.core.config.settings.embedding_base_url", "https://openrouter.ai/api/v1")
    monkeypatch.setattr("app.core.config.settings.llm_max_retries", 2)
    monkeypatch.setattr("app.services.memory.nvidia_embeddings.httpx.AsyncClient", FakeClient)

    with pytest.raises(AuthServiceError) as exc_info:
        asyncio.run(nvidia_embeddings.embed_query("test"))
    assert exc_info.value.status_code == 402
    assert "or-secret-never-leak" not in exc_info.value.message
    assert calls["n"] == 1


def test_router_malformed_json_falls_back_cleanly(monkeypatch: pytest.MonkeyPatch) -> None:
    sources = [
        ActiveSource(provider="clickup", display_name="ClickUp", description="tasks", supports_indexed_memory=True, supports_live_fetch=True),
        ActiveSource(provider="discord", display_name="Discord", description="chat", supports_indexed_memory=True, supports_live_fetch=True),
    ]

    async def broken_json(**kwargs: object) -> dict[str, object]:
        raise ValueError("truncated JSON")

    monkeypatch.setattr("app.services.memory.source_router.complete_json", broken_json)
    decision = asyncio.run(source_router.route_sources("tasks?", sources))
    assert decision.needs_sources is True
    assert [s.provider for s in decision.selected] == ["clickup", "discord"]
    assert all(s.mode == "indexed" for s in decision.selected)


def test_docker_litellm_url_resolves_local_proxy_key() -> None:
    cfg = Settings(
        app_name="T",
        environment="test",
        debug=False,
        log_level="INFO",
        database_url="sqlite://",
        jwt_secret="s",
        jwt_algorithm="HS256",
        jwt_verification_expire_minutes=30,
        backend_url="http://localhost:8000",
        smtp_enabled=False,
        smtp_host="localhost",
        smtp_port=25,
        smtp_use_tls=False,
        smtp_password="",
        smtp_from_name="Sank",
        smtp_from_email="a@example.com",
        embedding_base_url="http://litellm:4000/v1",
        embedding_api_key="",
        llm_base_url="http://litellm:4000/v1",
        llm_api_key="",
    )
    assert cfg.resolved_embedding_api_key == "sk-sank-local"
    assert cfg.resolved_llm_api_key == "sk-sank-local"
