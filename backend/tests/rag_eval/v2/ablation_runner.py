"""PostgreSQL+pgvector ablation harness calling Sank's real RAG enhancements."""

from __future__ import annotations

import json
import os
import random
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

import httpx
from sqlalchemy import create_engine, delete, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.base import Base
from app.db.models.context_memory import ContextMemory
from app.db.models.role import Role
from app.db.models.source_definition import SourceDefinition
from app.db.models.user import User
from app.db.models.user_integration import UserIntegration
from app.db.models.workspace import Workspace
from app.prompts import RAG_SYNTHESIS_SYSTEM_PROMPT, build_rag_synthesis_user_prompt
from app.rag.enhancements import (
    RAGFeatureFlags,
    apply_embed_prefix,
    build_context_header,
    decompose_query,
    detect_direct_injection,
    format_numeric_context,
    guard_output,
    rerank_chunks,
    resolve_numeric_citations,
)
from app.rag.hybrid_search import hybrid_search_memories, rrf_merge_chunk_lists
from app.rag.prompts_v2 import (
    RAG_HARDENED_NUMERIC_SYSTEM_PROMPT,
    RAG_NUMERIC_CITATION_SYSTEM_PROMPT,
    build_hardened_user_prompt,
)
from app.rag.protocols import RAGChunk
from app.services.memory.chunk_repository import upsert_memory_chunk
from app.services.memory.retrieval import search_indexed_memories
from tests.rag_eval.v2.schemas_v2 import HardQAItem, ThreadMessage

PG_EVAL_URL = os.getenv("RAG_EVAL_DATABASE_URL", "")
CACHE_DIR = Path(__file__).resolve().parent.parent / "data" / "v2" / "cache"
REPORTS_V2_DIR = Path(__file__).resolve().parent.parent / "reports" / "v2"
PROVIDERS = ["discord", "google_chat"]


@dataclass(frozen=True)
class VariantConfig:
    name: str
    model_tag: str
    flags: RAGFeatureFlags


def open_pg_eval_session(url: str = PG_EVAL_URL, *, tag: str = "raw-v2") -> tuple[Session, UUID, UUID]:
    if not url:
        raise ValueError("Set RAG_EVAL_DATABASE_URL to a dedicated evaluation database")
    engine = create_engine(url)
    Base.metadata.create_all(engine)
    db = Session(engine)
    role = db.execute(select(Role).where(Role.slug == "developer")).scalar_one_or_none()
    if role is None:
        role = Role(name="Developer", slug="developer", description="Eval role")
        db.add(role)
        db.flush()
    email = f"rageval.{tag}@sank.local"
    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if user is None:
        user = User(
            email=email, username=f"rageval.{tag}", hashed_password="unused",
            first_name="RAG", last_name=tag[:20], role_id=role.id, is_verified=True, is_active=True,
        )
        db.add(user)
        db.flush()
    ws = db.execute(select(Workspace).where(Workspace.slug == "rag-eval-v2-ws")).scalar_one_or_none()
    if ws is None:
        ws = Workspace(
            name="RAG Eval V2", company_name="Sank Eval", slug="rag-eval-v2-ws",
            industry="Software", company_size="1-10", primary_use_case="eval", created_by=user.id,
        )
        db.add(ws)
        db.flush()
    user.workspace_id = ws.id
    for prov in PROVIDERS:
        if db.execute(select(SourceDefinition).where(SourceDefinition.provider == prov)).scalar_one_or_none() is None:
            db.add(SourceDefinition(provider=prov, display_name=prov, description=prov, routing_keywords=[prov], supports_indexed_memory=True, supports_live_fetch=False, is_enabled=True))
        if db.execute(select(UserIntegration).where(UserIntegration.user_id == user.id, UserIntegration.provider == prov)).scalar_one_or_none() is None:
            db.add(UserIntegration(workspace_id=ws.id, user_id=user.id, provider=prov, provider_account_id=f"v2-{tag}-{prov}", access_token_encrypted="eval", status="connected", rag_enabled=True, live_query_enabled=False))
    db.commit()
    return db, ws.id, user.id


def _doc_text(msg: ThreadMessage, flags: RAGFeatureFlags) -> str:
    body = msg.content
    if flags.use_chunk_context:
        status = "UPDATE (CURRENT)" if msg.msg_kind == "current" else ("OUTDATED" if msg.msg_kind == "outdated" else msg.msg_kind)
        body = build_context_header(
            title=msg.title, provider=msg.provider, container=msg.external_container_id,
            timestamp=msg.timestamp, status=status,
        ) + body
    return body


async def embed_texts_ollama(texts: list[str], *, batch_size: int = 32) -> list[list[float]]:
    url = f"{settings.resolved_embedding_base_url.rstrip('/')}/embeddings"
    out: list[list[float]] = []
    async with httpx.AsyncClient(timeout=90.0) as client:
        for i in range(0, len(texts), batch_size):
            resp = await client.post(url, json={"model": settings.embedding_model, "input": texts[i : i + batch_size]})
            resp.raise_for_status()
            rows = sorted(resp.json()["data"], key=lambda r: r["index"])
            out.extend(r["embedding"] for r in rows)
    return out
