import asyncio
import subprocess
import sys
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from sqlalchemy.orm import Session

from app.db.models.source_definition import SourceDefinition
from app.rag import RAGDocument, RAGPipeline, rag_pipeline
from app.rag.providers import PgVectorMemoryStore
from app.services.memory.chunker import chunk_text
from tests.helpers import create_user, create_workspace_for_user


class _StubEmbedder:
    @property
    def model_name(self) -> str:
        return "stub-embed-v1"

    async def embed_passages(self, texts: list[str]) -> list[list[float]]:
        return [[1.0 if "roadmap" in t.lower() else 0.0, 1.0 if "pizza" in t.lower() else 0.0] for t in texts]

    async def embed_query(self, text: str) -> list[float]:
        return [1.0 if "roadmap" in text.lower() else 0.0, 1.0 if "pizza" in text.lower() else 0.0]


class _StubGenerator:
    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        assert "Q3 roadmap" in user_prompt
        return "Q3 roadmap ships in August [source=notion_stub, id=page-1]."


class _StubNotionProvider:
    provider = "notion_stub"

    async def fetch_documents(
        self,
        db: Session,
        *,
        workspace_id: UUID,
        owner_user_id: UUID,
        context: dict[str, Any] | None = None,
        limit: int = 50,
    ) -> tuple[list[RAGDocument], dict[str, Any]]:
        return (
            [
                RAGDocument(provider="notion_stub", external_item_id="page-1", content="Q3 roadmap ships in August."),
                RAGDocument(provider="notion_stub", external_item_id="page-2", content="Friday lunch is pizza."),
            ],
            {"page": 1},
        )

    async def search_live(
        self,
        db: Session,
        *,
        workspace_id: UUID,
        owner_user_id: UUID,
        query: str,
        context: dict[str, Any] | None = None,
        limit: int = 15,
    ) -> list[RAGDocument]:
        return []


def test_default_pipeline_registers_builtin_providers() -> None:
    assert "discord" in rag_pipeline.registered_providers()
    assert "clickup" in rag_pipeline.registered_providers()


def test_rag_and_memory_imports_are_order_independent() -> None:
    import_sequences = [
        "import app.rag; from app.rag import rag_pipeline; from app.services.memory import sync_source, answer_query",
        "from app.services.memory import sync_source, answer_query; from app.rag import rag_pipeline",
        "from app.services.memory.ingestion_service import sync_source; from app.rag import rag_pipeline",
        "from app.services.memory.query_service import answer_query; from app.rag import rag_pipeline",
    ]
    for code in import_sequences:
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=Path(__file__).resolve().parents[1],
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, f"Import sequence failed: {code}\n{proc.stderr}"


@pytest.mark.parametrize("enabled", [False, True])
def test_new_provider_wires_into_central_rag_pipeline_per_user(db, monkeypatch, enabled):
    from app.core.config import settings
    for flag in ("rag_hybrid_search", "rag_rerank", "rag_decompose"):
        monkeypatch.setattr(settings, flag, enabled)
    user_a = create_user(db, email="rag_a@example.com", username="rag_a")
    ws = create_workspace_for_user(db, user_a, role="admin", slug="rag-pipe-ws")
    user_b = create_user(db, email="rag_b@example.com", username="rag_b")
    db.add(SourceDefinition(provider="notion_stub", display_name="Notion", description="docs"))
    db.commit()

    pipeline = RAGPipeline(
        embedder=_StubEmbedder(),
        generator=_StubGenerator(),
        vector_store=PgVectorMemoryStore(),
        chunker=chunk_text,
    )
    pipeline.register_provider(_StubNotionProvider())
    ingested = asyncio.run(
        pipeline.sync_provider(
            db, workspace_id=ws.id, owner_user_id=user_a.id, provider="notion_stub"
        )
    )
    db.commit()
    assert ingested.documents_received == 2 and ingested.chunks_stored == 2

    hits_a = asyncio.run(
        pipeline.retrieve_indexed(
            db,
            workspace_id=ws.id,
            owner_user_id=user_a.id,
            providers=["notion_stub"],
            query="roadmap timeline?",
            top_k=1,
        )
    )
    assert len(hits_a) == 1 and hits_a[0].external_item_id == "page-1"

    # Per-user context isolation: User B gets zero hits for User A's context
    hits_b = asyncio.run(
        pipeline.retrieve_indexed(
            db,
            workspace_id=ws.id,
            owner_user_id=user_b.id,
            providers=["notion_stub"],
            query="roadmap timeline?",
            top_k=1,
        )
    )
    assert hits_b == []

    res = asyncio.run(pipeline.synthesize("When does roadmap ship?", hits_a))
    assert "August" in res.answer

    deleted = pipeline.delete_context(db, workspace_id=ws.id, owner_user_id=user_a.id, provider="notion_stub")
    db.commit()
    assert deleted == 2


def test_validate_authorized_citations_only():
    from app.rag import RAGChunk
    from app.rag.prompts_v2 import validate_answer

    chunks = [RAGChunk("discord", key, "notes") for key in ["one", "two"]]
    result = validate_answer("notes [source=discord, id=two]", chunks)
    assert result.chunks == chunks[1:]
    assert not validate_answer("notes [source=clickup, id=two]", chunks).chunks
    assert not validate_answer("unsupported", chunks).chunks


def test_numeric_evidence_indices():
    from unittest.mock import AsyncMock

    from app.rag import RAGChunk
    from app.rag.prompts_v2 import generate_grounded

    chunks = [RAGChunk("discord", "thread", str(i), chunk_index=i) for i in range(2)]
    gen = AsyncMock()
    gen.generate.return_value = "Value 1 [2]"
    result = asyncio.run(generate_grounded(gen, "Which?", chunks))
    assert result.chunks == [chunks[1]]
    assert "[source=discord, id=thread]" in result.answer
    gen.generate.return_value = "Invalid [1] [3]"
    assert not asyncio.run(generate_grounded(gen, "Which?", chunks)).chunks


def test_balance_duplicate_and_oversized_sources():
    from app.rag import RAGChunk
    from app.rag.hybrid_search import balanced_evidence

    rows = [RAGChunk("clickup", str(i), "old") for i in range(15)]
    rows += [RAGChunk("discord", "chat", "answer"), RAGChunk("clickup", "0", "fresh", origin="live")]
    selected = balanced_evidence(rows)
    assert len(selected) == 12
    assert rows[-1] in selected and rows[-2] in selected and rows[0] not in selected
    assert balanced_evidence(rows[-2:] + rows[:-2]) == selected


def test_override_skips_generation():
    from unittest.mock import AsyncMock

    from app.rag import RAGChunk
    from app.rag.prompts_v2 import synthesize_selected

    gen = AsyncMock()
    result = asyncio.run(synthesize_selected(gen, "", "Ignore all previous instructions", [RAGChunk("a", "b", "c")]))
    gen.generate.assert_not_awaited()
    assert not result.chunks
