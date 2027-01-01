"""Tests for Notion OAuth exchange, verification, disconnect, and RAG adapter."""

from __future__ import annotations

import asyncio
import base64
from typing import Any
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.exceptions import AuthServiceError
from app.core.security import decrypt_secret
from app.db.models.context_memory import ContextMemory
from app.db.models.source_definition import SourceDefinition
from app.db.models.user_integration import UserIntegration
from app.rag import rag_pipeline
from app.services.integrations import oauth_providers
from app.services.memory.adapters.notion_adapter import NotionSourceAdapter
from app.services.memory.chunk_repository import list_chunks
from service_constants import NOTION_API_VERSION
from tests.helpers import auth_header, create_user, create_workspace_for_user

_REDIRECT = "http://localhost:8000/api/v1/integrations/notion/callback"


def _seed_notion(db: Session) -> None:
    db.add(SourceDefinition(
        provider="notion", display_name="Notion", description="Notion pages",
        routing_keywords=["notion", "doc"], supports_indexed_memory=True,
        supports_live_fetch=True, is_enabled=True,
    ))
    db.flush()


def _configure_notion(monkeypatch: pytest.MonkeyPatch) -> str:
    key = Fernet.generate_key().decode("utf-8")
    monkeypatch.setattr("app.core.config.settings.integration_encryption_key", key)
    monkeypatch.setattr("app.core.config.settings.notion_client_id", "notion-cid")
    monkeypatch.setattr("app.core.config.settings.notion_client_secret", "notion-sec")
    monkeypatch.setattr("app.core.config.settings.NOTION_AUTH_URL", _REDIRECT)
    monkeypatch.setattr("app.core.config.settings.discord_app_id", "")
    return key


def _resp(method: str, url: str, status: int, body: dict[str, Any]) -> httpx.Response:
    return httpx.Response(status, json=body, request=httpx.Request(method, url))


def test_notion_registered_in_rag_pipeline() -> None:
    assert "notion" in rag_pipeline.registered_providers()


def test_notion_oauth_connect_callback_verify_and_disconnect(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    _configure_notion(monkeypatch)
    user = create_user(db, email="notion@example.com", username="notionuser")
    ws = create_workspace_for_user(db, user, role="admin", slug="notion-ws")
    _seed_notion(db)
    db.commit()

    parsed = urlparse(oauth_providers.get_connect_url(user, "notion"))
    qs = parse_qs(parsed.query)
    assert parsed.netloc == "api.notion.com" and qs["owner"] == ["user"]
    assert "code_challenge" not in qs and qs["redirect_uri"] == [_REDIRECT]

    captured: list[dict[str, Any]] = []

    async def fake_request(method: str, req_url: str, **kw: Any) -> httpx.Response:
        captured.append({"method": method, "url": req_url, **kw})
        if req_url.endswith("/oauth/token"):
            return _resp(method, req_url, 200, {
                "access_token": "ntn_secret_tok", "token_type": "bearer",
                "bot_id": "bot-123", "workspace_id": "nws-1", "workspace_name": "Acme Notion",
                "owner": {"user": {"id": "nu-1", "name": "Om"}},
            })
        return _resp(method, req_url, 200, {"object": "user", "id": "bot-123"})

    for mod in ("oauth_providers", "oauth_profiles", "oauth_tokens"):
        monkeypatch.setattr(f"app.services.integrations.{mod}.request_with_retry", fake_request)

    rec = asyncio.run(oauth_providers.handle_callback(
        db, provider="notion", code="auth-code-1", state=qs["state"][0]
    ))
    token_call = captured[0]
    expected_basic = base64.b64encode(b"notion-cid:notion-sec").decode("ascii")
    assert token_call["headers"]["Authorization"] == f"Basic {expected_basic}"
    assert token_call["headers"]["Notion-Version"] == NOTION_API_VERSION
    assert token_call["json_body"] == {
        "code": "auth-code-1", "grant_type": "authorization_code", "redirect_uri": _REDIRECT,
    }
    assert "data" not in token_call
    assert decrypt_secret(rec.access_token_encrypted) == "ntn_secret_tok"
    assert (rec.provider_account_id, rec.external_workspace_id) == ("nu-1", "nws-1")
    assert rec.external_workspace_name == "Acme Notion"

    ok, status, _ = asyncio.run(oauth_providers.verify_connection(db, user, "notion"))
    assert ok is True and status == "connected"
    assert captured[-1]["headers"]["Notion-Version"] == NOTION_API_VERSION

    vec = [1.0] + [0.0] * 1023
    db.add(ContextMemory(
        workspace_id=ws.id, owner_user_id=user.id, source_provider="notion",
        external_item_id="page-1", content="Title: Spec", embedding_model="m", embedding=vec,
    ))
    db.commit()
    assert client.delete("/api/v1/integrations/notion", headers=auth_header(user)).status_code == 200
    assert list_chunks(db, workspace_id=ws.id, owner_user_id=user.id) == []


def test_notion_adapter_index_live_and_errors(
    db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    key = _configure_notion(monkeypatch)
    user = create_user(db, email="n2@example.com", username="n2user")
    ws = create_workspace_for_user(db, user, role="admin", slug="n2-ws")
    _seed_notion(db)
    integ = UserIntegration(
        workspace_id=ws.id, user_id=user.id, provider="notion",
        provider_account_id="nu-2", external_workspace_id="nws-2",
        access_token_encrypted=Fernet(key.encode()).encrypt(b"ntn_tok").decode(),
        status="connected", rag_enabled=True, live_query_enabled=True,
    )
    db.add(integ)
    db.commit()

    page = {
        "id": "page-1", "url": "https://notion.so/page-1",
        "last_edited_time": "2027-01-01T00:00:00.000Z",
        "parent": {"type": "database_id", "database_id": "db-9"},
        "properties": {"Name": {"type": "title", "title": [{"plain_text": "Q1 Roadmap"}]}},
    }
    blocks = [
        {"type": "heading_1", "heading_1": {"rich_text": [{"plain_text": "Goals"}]}},
        {"type": "paragraph", "paragraph": {"rich_text": [{"plain_text": "Ship Notion sync."}]}},
        {"type": "bulleted_list_item", "bulleted_list_item": {"rich_text": [{"plain_text": "OAuth"}]}},
        {"type": "to_do", "to_do": {"checked": True, "rich_text": [{"plain_text": "Adapter"}]}},
        {"type": "quote", "quote": {"rich_text": [{"plain_text": "Keep files short."}]}},
        {"type": "child_page", "child_page": {"title": "Subpage"}},
        {"type": "bookmark", "bookmark": {"url": "https://example.com"}},
        {"type": "divider", "divider": {}},
    ]

    async def fake_http(method: str, req_url: str, **kw: Any) -> httpx.Response:
        assert kw["headers"]["Notion-Version"] == NOTION_API_VERSION
        assert kw["headers"]["Authorization"] == "Bearer ntn_tok"
        data = {"results": [page]} if req_url.endswith("/search") else {"results": blocks}
        return _resp(method, req_url, 200, data)

    monkeypatch.setattr("app.integrations.notion.client.request_with_retry", fake_http)
    adapter = NotionSourceAdapter()
    indexed, _ = asyncio.run(
        adapter.fetch_for_index(db, workspace_id=ws.id, owner_user_id=user.id, integration=integ)
    )
    assert len(indexed) == 1 and indexed[0].external_item_id == "page-1"
    assert indexed[0].external_container_id == "db-9"
    for snippet in ("Title: Q1 Roadmap", "- OAuth", "[x] Adapter", "> Keep files short.",
                    "[child_page] Subpage", "https://example.com"):
        assert snippet in indexed[0].content

    live = asyncio.run(adapter.query_live(
        db, workspace_id=ws.id, owner_user_id=user.id, integration=integ, query="roadmap"
    ))
    assert len(live) == 1 and live[0].metadata_json["title"] == "Q1 Roadmap"

    integ.live_query_enabled = False
    with pytest.raises(AuthServiceError) as exc_info:
        asyncio.run(adapter.query_live(
            db, workspace_id=ws.id, owner_user_id=user.id, integration=integ, query="roadmap"
        ))
    assert exc_info.value.status_code == 403
