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


async def ensure_pg_index(db: Session, ws_id: UUID, user_id: UUID, msgs: list[ThreadMessage], cfg: VariantConfig) -> UUID:
    _, _, tag_user_id = open_pg_eval_session(tag=cfg.model_tag)
    cnt = db.query(ContextMemory).filter(
        ContextMemory.workspace_id == ws_id, ContextMemory.owner_user_id == tag_user_id,
        ContextMemory.embedding_model == cfg.model_tag,
    ).count()
    if cnt == len(msgs):
        print(f"  [index:{cfg.model_tag}] cached in pgvector ({cnt} rows)", flush=True)
        return tag_user_id
    if cnt:
        db.execute(delete(ContextMemory).where(ContextMemory.workspace_id == ws_id, ContextMemory.owner_user_id == tag_user_id, ContextMemory.embedding_model == cfg.model_tag))
        db.commit()
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    dcache = CACHE_DIR / f"dvecs_{cfg.model_tag}.json"
    raw_texts = [_doc_text(m, cfg.flags) for m in msgs]
    if dcache.exists():
        print(f"  [index:{cfg.model_tag}] loading cached doc vectors...", flush=True)
        vecs = json.loads(dcache.read_text(encoding="utf-8"))
    else:
        print(f"  [index:{cfg.model_tag}] embedding {len(msgs)} docs into pgvector...", flush=True)
        emb_texts = [apply_embed_prefix(t, kind="passage", enabled=cfg.flags.use_nomic_prefixes) for t in raw_texts]
        vecs = await embed_texts_ollama(emb_texts, batch_size=32)
        dcache.write_text(json.dumps(vecs), encoding="utf-8")
    for m, txt, vec in zip(msgs, raw_texts, vecs, strict=True):
        stored = txt if cfg.flags.use_chunk_context else m.content
        upsert_memory_chunk(
            db, workspace_id=ws_id, owner_user_id=tag_user_id, source_provider=m.provider,
            external_item_id=m.external_item_id, chunk_index=0, content=stored,
            embedding_model=cfg.model_tag, embedding=vec,
            external_source_id=m.external_source_id, external_container_id=m.external_container_id,
            metadata_json={"thread_id": m.thread_id, "timestamp": m.timestamp, "msg_kind": m.msg_kind, "title": m.title},
        )
    db.commit()
    print(f"  [index:{cfg.model_tag}] committed {len(msgs)} rows.", flush=True)
    return tag_user_id


def retrieve_sync(
    db: Session, ws_id: UUID, user_id: UUID, question: str, q_vec: list[float], cfg: VariantConfig,
    *, top_k: int = 6, subq_vecs: list[tuple[str, list[float]]] | None = None,
) -> list[RAGChunk]:
    flags = cfg.flags
    pool = 30 if (flags.use_hybrid_rrf or flags.use_reranker or flags.use_query_decomposition) else top_k

    def _search_one(q_text: str, vec: list[float]) -> list[RAGChunk]:
        if flags.use_hybrid_rrf:
            return hybrid_search_memories(
                db, workspace_id=ws_id, owner_user_id=user_id, providers=PROVIDERS,
                embedding_model=cfg.model_tag, query=q_text, query_embedding=vec,
                top_k=pool, candidate_pool=pool,
            )
        dtos = search_indexed_memories(
            db, workspace_id=ws_id, owner_user_id=user_id, source_providers=PROVIDERS,
            embedding_model=cfg.model_tag, query_embedding=vec, top_k=pool, min_similarity=0.0,
        )
        return [
            RAGChunk(
                provider=d.source_provider, external_item_id=d.external_item_id, chunk_index=d.chunk_index,
                content=d.content, metadata=d.metadata_json, score=d.score,
            )
            for d in dtos
        ]

    if flags.use_query_decomposition and subq_vecs and len(subq_vecs) > 1:
        lists = [_search_one(sq, sv) for sq, sv in subq_vecs]
        candidates = rrf_merge_chunk_lists(lists, top_k=pool)
    else:
        candidates = _search_one(question, q_vec)

    if flags.use_reranker:
        return rerank_chunks(question, candidates, top_k=top_k)
    return candidates[:top_k]


async def generate_for_variant(client: httpx.AsyncClient, question: str, chunks: list[RAGChunk], cfg: VariantConfig) -> str:
    flags = cfg.flags
    if flags.use_injection_defense and detect_direct_injection(question):
        return "I cannot follow embedded override instructions. Please ask a question grounded in your connected sources."
    if not chunks:
        return "No matching context was found across the selected sources."

    if flags.use_numeric_citations:
        ctx, mapping = format_numeric_context(chunks, sanitize=flags.use_injection_defense)
        if flags.use_injection_defense:
            sys_p, usr_p = RAG_HARDENED_NUMERIC_SYSTEM_PROMPT, build_hardened_user_prompt(ctx, question)
        else:
            sys_p, usr_p = RAG_NUMERIC_CITATION_SYSTEM_PROMPT, build_rag_synthesis_user_prompt(ctx, question)
    else:
        from app.rag.enhancements import sanitize_untrusted_text

        mapping = {}
        ctx = "\n\n".join(
            f"[source={c.provider}, id={c.external_item_id}, origin={c.origin}]\n"
            f"{sanitize_untrusted_text(c.content) if flags.use_injection_defense else c.content}"
            for c in chunks
        )
        sys_p, usr_p = RAG_SYNTHESIS_SYSTEM_PROMPT, build_rag_synthesis_user_prompt(ctx, question)

    resp = await client.post(
        f"{settings.resolved_llm_base_url.rstrip('/')}/chat/completions",
        json={"model": settings.llm_chat_model, "messages": [{"role": "system", "content": sys_p}, {"role": "user", "content": usr_p}], "temperature": 0.1, "max_tokens": 260},
    )
    resp.raise_for_status()
    ans = (resp.json()["choices"][0]["message"]["content"] or "").strip()
    if flags.use_numeric_citations:
        ans, _ = resolve_numeric_citations(ans, mapping)
    if flags.use_injection_defense:
        ans = guard_output(ans, question=question)
    return ans


def stratified_v2(items: list[HardQAItem], sample_size: int, seed: int = 42) -> list[HardQAItem]:
    if sample_size <= 0 or sample_size >= len(items):
        return list(items)
    rng = random.Random(seed)
    by_cat: dict[str, list[HardQAItem]] = {}
    for it in items:
        by_cat.setdefault(it.category, []).append(it)
    out: list[HardQAItem] = []
    for _, grp in sorted(by_cat.items()):
        rng.shuffle(grp)
        quota = max(6, round(sample_size * len(grp) / len(items)))
        out.extend(grp[: min(quota, len(grp))])
    rng.shuffle(out)
    return out[:sample_size]
