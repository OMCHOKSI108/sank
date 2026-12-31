"""Default Sank wiring for RAGPipeline (env-swappable embeddings/LLM + pgvector + providers)."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.core.config import settings
from app.rag.adapter_bridge import SourceAdapterBridge
from app.rag.enhancements import apply_embed_prefix
from app.rag.pipeline import RAGPipeline
from app.rag.protocols import RAGChunk
from app.services.memory.adapters.clickup_adapter import ClickUpSourceAdapter
from app.services.memory.adapters.discord_adapter import DiscordSourceAdapter
from app.services.memory.chunk_repository import (
    delete_memories_for_integration,
    upsert_memory_chunk,
)
from app.services.memory.chunker import chunk_text
from app.services.memory.nvidia_embeddings import embed_passages, embed_query
from app.services.memory.nvidia_llm import complete_text
from app.services.memory.retrieval import search_indexed_memories


class OpenAICompatEmbedder:
    """Uses configured EMBEDDING_* endpoint (Ollama, NVIDIA, or OpenRouter)."""

    @property
    def model_name(self) -> str:
        return settings.embedding_model.strip() + (":prefixed" if settings.rag_nomic_prefixes else "")

    async def embed_passages(self, texts: list[str]) -> list[list[float]]:
        return await embed_passages([apply_embed_prefix(t, kind="passage", enabled=settings.rag_nomic_prefixes) for t in texts])

    async def embed_query(self, text: str) -> list[float]:
        return await embed_query(apply_embed_prefix(text, kind="query", enabled=settings.rag_nomic_prefixes))


class OpenAICompatGenerator:
    """Uses configured LLM_* endpoint (Ollama or NVIDIA)."""

    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        return await complete_text(system_prompt, user_prompt)


class PgVectorMemoryStore:
    """Stores and searches per-(workspace_id, owner_user_id) context in context_memories."""

    def upsert_chunks(
        self,
        db: Session,
        *,
        workspace_id: UUID,
        owner_user_id: UUID,
        chunks: list[RAGChunk],
        embeddings: list[list[float]],
        embedding_model: str,
    ) -> int:
        for chunk, vec in zip(chunks, embeddings, strict=True):
            upsert_memory_chunk(
                db,
                workspace_id=workspace_id,
                owner_user_id=owner_user_id,
                source_provider=chunk.provider,
                external_item_id=chunk.external_item_id,
                chunk_index=chunk.chunk_index,
                content=chunk.content,
                embedding_model=embedding_model,
                embedding=vec,
                external_source_id=chunk.external_source_id,
                external_container_id=chunk.external_container_id,
                metadata_json=chunk.metadata,
            )
        return len(chunks)

    def search(
        self,
        db: Session,
        *,
        workspace_id: UUID,
        owner_user_id: UUID | None,
        providers: list[str],
        embedding_model: str,
        query_embedding: list[float],
        top_k: int,
    ) -> list[RAGChunk]:
        dtos = search_indexed_memories(
            db,
            workspace_id=workspace_id,
            owner_user_id=owner_user_id,
            source_providers=providers,
            embedding_model=embedding_model,
            query_embedding=query_embedding,
            top_k=top_k,
        )
        return [
            RAGChunk(
                provider=d.source_provider,
                external_item_id=d.external_item_id,
                chunk_index=d.chunk_index,
                content=d.content,
                origin="indexed",
                external_source_id=d.external_source_id,
                external_container_id=d.external_container_id,
                metadata=d.metadata_json,
                score=d.score,
            )
            for d in dtos
        ]

    def delete_provider_context(
        self,
        db: Session,
        *,
        workspace_id: UUID,
        owner_user_id: UUID,
        provider: str,
    ) -> int:
        return delete_memories_for_integration(
            db,
            workspace_id=workspace_id,
            user_id=owner_user_id,
            provider=provider,
        )


def build_default_pipeline() -> RAGPipeline:
    """Create the default Sank RAGPipeline with built-in providers wired in."""
    pipeline = RAGPipeline(
        embedder=OpenAICompatEmbedder(),
        generator=OpenAICompatGenerator(),
        vector_store=PgVectorMemoryStore(),
        chunker=chunk_text,
    )
    # Wire any new provider in one line via `register_provider(...)`.
    pipeline.register_provider(SourceAdapterBridge(DiscordSourceAdapter()))
    pipeline.register_provider(SourceAdapterBridge(ClickUpSourceAdapter()))
    return pipeline


rag_pipeline = build_default_pipeline()
