import asyncio
import json
from typing import Self

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.models.context_memory import ContextMemory
from app.db.models.source_definition import SourceDefinition
from app.db.models.user_integration import UserIntegration
from app.db.models.workspace_member import WorkspaceMember
from app.services.memory import constants, nvidia_embeddings, source_router
from app.services.memory.chunk_repository import list_chunks
from app.services.memory.schemas import MemoryChunkDTO
from app.services.memory.source_repository import get_active_sources
from tests.helpers import auth_header, create_user, create_workspace_for_user


def _vec(idx: int, dim: int = 1024) -> list[float]:
    v = [0.0] * dim
    v[idx] = 1.0
    return v


def _seed_sources(db: Session, providers: list[str]) -> None:
    for p in providers:
        db.add(
            SourceDefinition(
                provider=p,
                display_name=p.replace("_", " ").title(),
                description=f"Data stored in {p}.",
                routing_keywords=[p],
                supports_indexed_memory=True,
                supports_live_fetch=p in {"discord", "clickup"},
                is_enabled=True,
            )
        )
    db.flush()


def _connect(db: Session, ws_id: object, user_id: object, provider: str) -> None:
    db.add(
        UserIntegration(
            workspace_id=ws_id,
            user_id=user_id,
            provider=provider,
            provider_account_id=f"acc-{provider}",
            access_token_encrypted="enc",
            status="connected",
        )
    )


def test_dynamic_db_source_discovery_zero_code_edits(client: TestClient, db: Session) -> None:
    user = create_user(db, email="dyn@example.com", username="dyn")
    ws = create_workspace_for_user(db, user, role="admin", slug="dyn-ws")
    _seed_sources(db, ["custom_crm"])
    _connect(db, ws.id, user.id, "custom_crm")
    db.commit()

    resp = client.get("/api/v1/memory/sources", headers=auth_header(user))
    assert resp.status_code == 200
    assert [s["provider"] for s in resp.json()] == ["custom_crm"]
    sources = get_active_sources(db, workspace_id=ws.id, owner_user_id=user.id)
    decision = asyncio.run(source_router.route_sources("show CRM notes", sources))
    assert decision.needs_sources is True and [s.provider for s in decision.selected] == ["custom_crm"]


def test_router_selects_only_clickup_and_drops_hallucinated_providers(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    user = create_user(db, email="route@example.com", username="route")
    ws = create_workspace_for_user(db, user, role="admin", slug="route-ws")
    five = ["discord", "clickup", "notion", "slack", "outlook"]
    _seed_sources(db, five)
    for p in five:
        _connect(db, ws.id, user.id, p)
    db.commit()

    called: dict[str, list[str]] = {"indexed": [], "live": []}

    async def fake_json(**kwargs: object) -> dict[str, object]:
        return {
            "needs_sources": True,
            "selected": [
                {"provider": "clickup", "mode": "live", "search_query": "overdue tasks", "reason": "tasks"},
                {"provider": "hallucinated_db", "mode": "both", "search_query": "secret", "reason": "fake"},
            ],
        }

    async def fake_run_indexed(db_: Session, **kw: object) -> list[MemoryChunkDTO]:
        called["indexed"].append(str(kw["provider"]))
        return []

    async def fake_run_live(db_: Session, **kw: object) -> list[MemoryChunkDTO]:
        prov = str(kw["provider"])
        called["live"].append(prov)
        return [MemoryChunkDTO(source_provider=prov, external_item_id="t-1", content="Task: Ship v2 | Status: overdue")]

    async def fake_text(sys_p: str, usr_p: str, **kw: object) -> str:
        return "Ship v2 is overdue [source=clickup, id=t-1]."

    monkeypatch.setattr("app.services.memory.source_router.complete_json", fake_json)
    monkeypatch.setattr("app.services.memory.query_service._run_indexed", fake_run_indexed)
    monkeypatch.setattr("app.services.memory.query_service._run_live", fake_run_live)
    monkeypatch.setattr("app.services.memory.query_service.complete_text", fake_text)

    resp = client.post("/api/v1/memory/query", headers=auth_header(user), json={"question": "What ClickUp tasks are overdue?"})
    assert resp.status_code == 200
    assert called["live"] == ["clickup"] and called["indexed"] == []
    assert [s["provider"] for s in resp.json()["sources_consulted"]] == ["clickup"]


def test_nvidia_embeddings_payload_and_base_url_normalization(monkeypatch: pytest.MonkeyPatch) -> None:
    assert constants.normalize_openai_base_url("https://integrate.api.nvidia.com/v1/") == "https://integrate.api.nvidia.com/v1"
    assert constants.normalize_openai_base_url("https://integrate.api.nvidia.com/v1/v1/") == "https://integrate.api.nvidia.com/v1"
    assert constants.normalize_openai_base_url("https://integrate.api.nvidia.com") == "https://integrate.api.nvidia.com/v1"

    captured: list[tuple[str, dict[str, object]]] = []

    class FakeResp:
        def __init__(self) -> None:
            self.status_code = 200
            self.headers: dict[str, str] = {}

        def json(self) -> dict[str, object]:
            return {"data": [{"index": 0, "embedding": _vec(0, 1024)}]}

    class FakeClient:
        def __init__(self, *a: object, **kw: object) -> None:
            pass

        async def __aenter__(self) -> Self:
            return self

        async def __aexit__(self, *a: object) -> None:
            return None

        async def post(self, url: str, headers: dict[str, str], json: dict[str, object]) -> FakeResp:
            captured.append((url, json))
            return FakeResp()

    monkeypatch.setattr("app.core.config.settings.nvidia_api_key", "nvapi-test")
    monkeypatch.setattr("app.core.config.settings.nvidia_base_url", "https://integrate.api.nvidia.com/v1/v1/")
    monkeypatch.setattr("app.core.config.settings.embedding_base_url", "")
    monkeypatch.setattr("app.core.config.settings.embedding_api_key", "")
    monkeypatch.setattr("app.core.config.settings.embedding_dim", 1024)
    monkeypatch.setattr("app.core.config.settings.embedding_send_input_type", True)
    monkeypatch.setattr("app.core.config.settings.embedding_send_truncate", True)
    monkeypatch.setattr("app.services.memory.nvidia_embeddings.httpx.AsyncClient", FakeClient)

    assert len(asyncio.run(nvidia_embeddings.embed_passages(["doc"]))[0]) == 1024
    assert len(asyncio.run(nvidia_embeddings.embed_query("q"))) == 1024
    assert captured[0][0] == "https://integrate.api.nvidia.com/v1/embeddings"
    assert captured[0][1]["input_type"] == "passage" and captured[0][1]["dimensions"] == 1024 and captured[0][1]["truncate"] == "END"
    assert captured[1][1]["input_type"] == "query" and captured[1][1]["truncate"] == "END"


def test_rbac_and_disconnect_purges_provider_memories(
    client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    key = Fernet.generate_key().decode("utf-8")
    monkeypatch.setattr("app.core.config.settings.integration_encryption_key", key)
    monkeypatch.setattr("app.core.config.settings.discord_client_id", "id")
    monkeypatch.setattr("app.core.config.settings.discord_client_secret", "sec")

    admin_a = create_user(db, email="aa@example.com", username="aa", role_name="Super Admin")
    ws_a = create_workspace_for_user(db, admin_a, role="admin", slug="rbac-a")
    mem_a = create_user(db, email="ma@example.com", username="ma", role_name="USER")
    mem_a.workspace_id = ws_a.id
    db.add(WorkspaceMember(workspace_id=ws_a.id, user_id=mem_a.id, role="team_member"))
    admin_b = create_user(db, email="ab@example.com", username="ab", role_name="Super Admin")
    create_workspace_for_user(db, admin_b, role="admin", slug="rbac-b")

    _seed_sources(db, ["discord", "clickup"])
    enc = Fernet(key.encode()).encrypt(b"tok").decode()
    for p in ("discord", "clickup"):
        db.add(UserIntegration(workspace_id=ws_a.id, user_id=mem_a.id, provider=p, provider_account_id=p, access_token_encrypted=enc, status="connected"))
        db.add(ContextMemory(workspace_id=ws_a.id, owner_user_id=mem_a.id, source_provider=p, external_item_id=f"{p}-1", content=f"hi {p}", embedding_model="m", embedding=_vec(0)))
    db.commit()

    assert client.get(f"/api/v1/memory/chunks?owner_user_id={mem_a.id}", headers=auth_header(mem_a)).status_code == 403
    assert client.get(f"/api/v1/memory/chunks?owner_user_id={mem_a.id}", headers=auth_header(admin_b)).status_code == 403
    assert len(client.get(f"/api/v1/memory/chunks?owner_user_id={mem_a.id}", headers=auth_header(admin_a)).json()) == 2
    assert client.post("/api/v1/memory/query", headers=auth_header(mem_a), json={"question": "hi", "owner_user_id": str(admin_a.id)}).status_code == 403

    async def fake_revoke(tok: str) -> None:
        return None

    monkeypatch.setattr("app.integrations.discord.oauth_client.revoke_token", fake_revoke)
    assert client.delete("/api/v1/integrations/discord", headers=auth_header(mem_a)).status_code == 200
    remaining = list_chunks(db, workspace_id=ws_a.id, owner_user_id=mem_a.id)
    assert [r.source_provider for r in remaining] == ["clickup"]
    assert json.dumps(remaining[0].metadata_json) == "{}"
