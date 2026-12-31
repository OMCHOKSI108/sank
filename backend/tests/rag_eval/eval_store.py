"""Database session setup and RAGPipeline ingestion helpers for evaluation."""

from __future__ import annotations

import os
from uuid import UUID

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.base import Base
from app.db.models.context_memory import ContextMemory
from app.db.models.role import Role
from app.db.models.source_definition import SourceDefinition
from app.db.models.user import User
from app.db.models.user_integration import UserIntegration
from app.db.models.workspace import Workspace
from app.rag import RAGDocument, RAGPipeline, rag_pipeline
from tests.rag_eval.fetch_corpus import DATA_DIR
from tests.rag_eval.schemas import CorpusMessage

PG_EVAL_URL = os.getenv("RAG_EVAL_DATABASE_URL", "")
EVAL_DB_PATH = DATA_DIR / "eval_memory.db"
EVAL_PROVIDERS = ("discord", "google_chat")


def open_eval_session(database_url: str | None = None) -> tuple[Session, UUID, UUID]:
    """Open eval DB (SQLite file by default, or PostgreSQL+pgvector) and seed eval tenant."""
    if not database_url:
        EVAL_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    url = database_url or f"sqlite:///{EVAL_DB_PATH}"
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    engine = create_engine(url, connect_args=connect_args)
    Base.metadata.create_all(engine)
    db = Session(engine)

    role = db.execute(select(Role).where(Role.slug == "developer")).scalar_one_or_none()
    if role is None:
        role = Role(name="Developer", slug="developer", description="RAG Eval role")
        db.add(role)
        db.flush()

    user = db.execute(select(User).where(User.email == "rageval@sank.local")).scalar_one_or_none()
    if user is None:
        user = User(
            email="rageval@sank.local",
            username="rag.eval",
            hashed_password="not-used-in-eval",
            first_name="RAG",
            last_name="Eval",
            role_id=role.id,
            is_verified=True,
            is_active=True,
        )
        db.add(user)
        db.flush()

    ws = db.execute(select(Workspace).where(Workspace.slug == "rag-eval-ws")).scalar_one_or_none()
    if ws is None:
        ws = Workspace(
            name="RAG Eval Workspace",
            company_name="Sank Eval",
            slug="rag-eval-ws",
            industry="Software",
            company_size="1-10",
            primary_use_case="evaluation",
            created_by=user.id,
        )
        db.add(ws)
        db.flush()
    user.workspace_id = ws.id

    source_seeds = (
        ("discord", "Discord", "Team chat channels, discussions, and decisions.", ["discord", "channel", "chat"]),
        ("google_chat", "Google Chat", "Google Chat spaces, messages, and engineering notes.", ["google chat", "space", "chat"]),
    )
    for prov, name, desc, kws in source_seeds:
        if db.execute(select(SourceDefinition).where(SourceDefinition.provider == prov)).scalar_one_or_none() is None:
            db.add(SourceDefinition(
                provider=prov, display_name=name, description=desc,
                routing_keywords=kws, supports_indexed_memory=True,
                supports_live_fetch=False, is_enabled=True,
            ))
        if db.execute(select(UserIntegration).where(UserIntegration.user_id == user.id, UserIntegration.provider == prov)).scalar_one_or_none() is None:
            db.add(UserIntegration(
                workspace_id=ws.id, user_id=user.id, provider=prov,
                provider_account_id=f"eval-{prov}", access_token_encrypted="eval-only",
                status="connected", rag_enabled=True, live_query_enabled=False,
            ))
    db.commit()
    return db, ws.id, user.id


async def ingest_corpus(
    db: Session,
    *,
    workspace_id: UUID,
    owner_user_id: UUID,
    messages: list[CorpusMessage],
    pipeline: RAGPipeline = rag_pipeline,
    force: bool = False,
) -> dict[str, int]:
    """Ingest Discord & Google Chat corpus through Sank's real RAGPipeline."""
    existing = db.query(ContextMemory).filter(
        ContextMemory.workspace_id == workspace_id,
        ContextMemory.owner_user_id == owner_user_id,
        ContextMemory.embedding_model == settings.embedding_model.strip(),
    ).count()
    if existing > 0 and not force:
        return {"skipped_existing_chunks": existing, "chunks_stored": existing}

    by_provider: dict[str, list[RAGDocument]] = {}
    for msg in messages:
        by_provider.setdefault(msg.provider, []).append(
            RAGDocument(
                provider=msg.provider,
                external_item_id=msg.external_item_id,
                content=msg.content,
                external_source_id=msg.external_source_id,
                external_container_id=msg.external_container_id,
                metadata={"author": msg.author, "timestamp": msg.timestamp, "title": msg.title, "source_url": msg.source_url},
            )
        )
    stored_total = 0
    for prov, docs in by_provider.items():
        if force:
            pipeline.delete_context(db, workspace_id=workspace_id, owner_user_id=owner_user_id, provider=prov)
        res = await pipeline.ingest_documents(
            db, workspace_id=workspace_id, owner_user_id=owner_user_id, provider=prov, documents=docs,
        )
        db.commit()
        stored_total += res.chunks_stored
    return {"documents": len(messages), "chunks_stored": stored_total}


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
    for prov in EVAL_PROVIDERS:
        if db.execute(select(SourceDefinition).where(SourceDefinition.provider == prov)).scalar_one_or_none() is None:
            db.add(SourceDefinition(provider=prov, display_name=prov, description=prov, routing_keywords=[prov], supports_indexed_memory=True, supports_live_fetch=False, is_enabled=True))
        if db.execute(select(UserIntegration).where(UserIntegration.user_id == user.id, UserIntegration.provider == prov)).scalar_one_or_none() is None:
            db.add(UserIntegration(workspace_id=ws.id, user_id=user.id, provider=prov, provider_account_id=f"v2-{tag}-{prov}", access_token_encrypted="eval", status="connected", rag_enabled=True, live_query_enabled=False))
    db.commit()
    return db, ws.id, user.id
