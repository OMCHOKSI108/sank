import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models.context_memory import ContextMemory
from app.db.models.discord_guild import DiscordGuildConfig
from app.db.models.user_integration import UserIntegration
from app.db.models.workspace_member import WorkspaceMember
from app.services.memory import chunk_text
from tests.helpers import auth_header, create_user, create_workspace_for_user


def _fake_vec(idx: int, dim: int = 768) -> list[float]:
    vec = [0.0] * dim
    vec[idx] = 1.0
    return vec


def test_chunk_text_splits_with_overlap() -> None:
    assert chunk_text("   ") == []
    assert chunk_text("short note") == ["short note"]
    text = " ".join(f"word{i}" for i in range(400))
    chunks = chunk_text(text, max_chars=200, overlap=40)
    assert len(chunks) > 5 and all(len(c) <= 200 for c in chunks)


def test_discord_ingest_query_and_workspace_member_isolation(
    client: TestClient,
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    admin_a = create_user(db, email="admin_a@example.com", username="admin_a", role_name="Super Admin")
    ws_a = create_workspace_for_user(db, admin_a, role="admin", slug="mem-ws-a")
    member_a = create_user(db, email="om99@example.com", username="om99", role_name="USER")
    member_a.workspace_id = ws_a.id
    db.add(WorkspaceMember(workspace_id=ws_a.id, user_id=member_a.id, role="team_member"))
    admin_b = create_user(db, email="admin_b@example.com", username="admin_b", role_name="Super Admin")
    ws_b = create_workspace_for_user(db, admin_b, role="admin", slug="mem-ws-b")

    db.add(
        DiscordGuildConfig(
            workspace_id=ws_a.id,
            guild_id="guild-1",
            guild_name="Sank Guild",
            allowed_channel_ids=["chan-allowed"],
        )
    )
    db.add(
        UserIntegration(
            workspace_id=ws_a.id,
            user_id=member_a.id,
            provider="discord",
            provider_account_id="disc-om99",
            access_token_encrypted="enc",
            status="connected",
        )
    )
    db.commit()

    async def fake_read(self: object, channel_id: str, limit: int = 50) -> list[dict[str, object]]:
        return [
            {"id": "101", "content": "Launch checklist ready for Friday.", "author": {"id": "disc-om99"}},
            {"id": "102", "content": "Unlinked teammate message", "author": {"id": "disc-stranger"}},
            {"id": "103", "content": "Bot echo ignored", "author": {"id": "bot-1", "bot": True}},
        ]

    async def fake_embed(texts: list[str]) -> list[list[float]]:
        return [_fake_vec(0 if "launch" in t.lower() or "friday" in t.lower() else 1) for t in texts]

    async def fake_llm(system_prompt: str, user_prompt: str, *, max_tokens: int = 400) -> str:
        assert "Launch checklist ready for Friday." in user_prompt
        return "Launch is ready for Friday [1]."

    monkeypatch.setattr("app.integrations.discord.bot_client.DiscordBotClient.read_messages", fake_read)
    monkeypatch.setattr("app.services.memory.memory_service.embed_texts", fake_embed)
    monkeypatch.setattr("app.services.memory.memory_service.generate_chat_reply", fake_llm)

    ingest_url = "/api/v1/memories/ingest/discord"
    assert client.post(ingest_url, headers=auth_header(member_a), json={"guild_id": "guild-1", "channel_id": "chan-allowed"}).status_code == 403
    assert client.post(ingest_url, headers=auth_header(admin_a), json={"guild_id": "guild-1", "channel_id": "chan-denied"}).status_code == 403

    ing = client.post(ingest_url, headers=auth_header(admin_a), json={"guild_id": "guild-1", "channel_id": "chan-allowed"})
    assert ing.status_code == 200
    assert ing.json()["chunks_stored"] == 1 and ing.json()["skipped_unlinked_authors"] == 1
    assert ing.json()["last_message_id"] == "101"

    ing2 = client.post(ingest_url, headers=auth_header(admin_a), json={"guild_id": "guild-1", "channel_id": "chan-allowed"})
    assert ing2.status_code == 200 and ing2.json()["chunks_stored"] == 0

    me_q = client.post("/api/v1/memories/me/query", headers=auth_header(member_a), json={"question": "When is launch?"})
    assert me_q.status_code == 200 and "Friday" in me_q.json()["answer"]

    adm_q = client.post(f"/api/v1/memories/members/{member_a.id}/query", headers=auth_header(admin_a), json={"question": "When is launch?"})
    assert adm_q.status_code == 200 and len(adm_q.json()["hits"]) == 1
    assert client.get(f"/api/v1/memories/members/{member_a.id}", headers=auth_header(admin_b)).status_code == 403
    assert client.get("/api/v1/memories/me", headers=auth_header(admin_a)).json() == []
    assert ws_b.id != ws_a.id


def test_context_memory_source_check_constraint(db: Session) -> None:
    user = create_user(db, email="ck_mem@example.com", username="ck_mem")
    ws = create_workspace_for_user(db, user, role="admin", slug="ck-mem-ws")
    with pytest.raises(IntegrityError):
        db.add(
            ContextMemory(
                workspace_id=ws.id,
                owner_user_id=user.id,
                source="invalid",
                external_id="x#0",
                content="bad",
                embedding=_fake_vec(0),
            )
        )
        db.flush()
    db.rollback()
