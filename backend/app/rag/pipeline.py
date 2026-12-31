"""Single centralized RAG pipeline orchestrator (provider-agnostic)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.prompts import RAG_SYNTHESIS_SYSTEM_PROMPT, build_rag_synthesis_user_prompt
from app.rag.protocols import (
    ContextProvider,
    Embedder,
    Generator,
    RAGChunk,
    RAGDocument,
    RAGIngestResult,
    RAGQueryResult,
    VectorStore,
)


class RAGPipeline:
    """Centralized ingest -> chunk -> embed -> store -> retrieve -> synthesize pipeline.

    Wire any new provider by calling `register_provider(...)` with a `ContextProvider`.
    No edits to this class are required when adding new sources.
    """

    def __init__(
        self,
        *,
        embedder: Embedder,
        generator: Generator,
        vector_store: VectorStore,
        chunker: Callable[[str], list[str]],
        system_prompt: str = RAG_SYNTHESIS_SYSTEM_PROMPT,
    ) -> None:
        self._embedder = embedder
        self._generator = generator
        self._store = vector_store
        self._chunker = chunker
        self._system_prompt = system_prompt
        self._providers: dict[str, ContextProvider] = {}

    def register_provider(self, provider: ContextProvider) -> None:
        """Register or replace a pluggable ContextProvider by its provider key."""
        self._providers[provider.provider] = provider

    def get_provider(self, provider: str) -> ContextProvider | None:
        return self._providers.get(provider)

    def registered_providers(self) -> list[str]:
        return sorted(self._providers.keys())

    async def ingest_documents(
        self,
        db: Session,
        *,
        workspace_id: UUID,
        owner_user_id: UUID,
        provider: str,
        documents: list[RAGDocument],
        next_cursor: dict[str, Any] | None = None,
    ) -> RAGIngestResult:
        """Chunk, embed, and upsert normalized documents into per-user vector context."""
        chunks: list[RAGChunk] = []
        for doc in documents:
            for idx, piece in enumerate(self._chunker(doc.content)):
                chunks.append(
                    RAGChunk(
                        provider=doc.provider,
                        external_item_id=doc.external_item_id,
                        chunk_index=idx,
                        content=piece,
                        origin="indexed",
                        external_source_id=doc.external_source_id,
                        external_container_id=doc.external_container_id,
                        metadata=dict(doc.metadata),
                    )
                )

        stored = 0
        model_name = self._embedder.model_name
        if chunks:
            vectors = await self._embedder.embed_passages([c.content for c in chunks])
            stored = self._store.upsert_chunks(
                db,
                workspace_id=workspace_id,
                owner_user_id=owner_user_id,
                chunks=chunks,
                embeddings=vectors,
                embedding_model=model_name,
            )
        return RAGIngestResult(
            provider=provider,
            owner_user_id=owner_user_id,
            documents_received=len(documents),
            chunks_stored=stored,
            embedding_model=model_name,
            next_cursor=next_cursor,
        )

    async def sync_provider(
        self,
        db: Session,
        *,
        workspace_id: UUID,
        owner_user_id: UUID,
        provider: str,
        context: dict[str, Any] | None = None,
        limit: int = 50,
    ) -> RAGIngestResult:
        """Pull documents via registered provider, then run `ingest_documents`."""
        adapter = self._providers.get(provider)
        if adapter is None:
            raise LookupError(f"No RAG provider registered for '{provider}'.")
        docs, cursor = await adapter.fetch_documents(
            db,
            workspace_id=workspace_id,
            owner_user_id=owner_user_id,
            context=context,
            limit=limit,
        )
        return await self.ingest_documents(
            db,
            workspace_id=workspace_id,
            owner_user_id=owner_user_id,
            provider=provider,
            documents=docs,
            next_cursor=cursor,
        )

    async def retrieve_indexed(
        self,
        db: Session,
        *,
        workspace_id: UUID,
        owner_user_id: UUID | None,
        providers: list[str],
        query: str,
        top_k: int = 6,
    ) -> list[RAGChunk]:
        """Embed query and run RBAC-filtered similarity search across `providers`."""
        q_vec = await self._embedder.embed_query(query)
        return self._store.search(
            db,
            workspace_id=workspace_id,
            owner_user_id=owner_user_id,
            providers=providers,
            embedding_model=self._embedder.model_name,
            query_embedding=q_vec,
            top_k=top_k,
        )

    async def synthesize(
        self,
        question: str,
        chunks: list[RAGChunk],
        *,
        max_snippets: int = 12,
    ) -> RAGQueryResult:
        """Generate a grounded, cited answer from retrieved indexed/live chunks."""
        selected = chunks[:max_snippets]
        if not selected:
            return RAGQueryResult(
                answer="No matching context was found across the selected sources.",
                chunks=[],
            )
        from app.rag.enhancements import detect_direct_injection, guard_output, sanitize_untrusted_text
        if detect_direct_injection(question):
            return RAGQueryResult(answer="I cannot follow embedded override instructions.")
        from app.core.config import settings
        if settings.rag_numeric_citations:
            from app.rag.prompts_v2 import generate_grounded
            return await generate_grounded(self._generator, question, selected)
        blocks = "\n\n".join(
            f"[source={c.provider}, id={c.external_item_id}]\n{sanitize_untrusted_text(c.content)}"
            for c in selected
        )
        answer = await self._generator.generate(
            self._system_prompt,
            build_rag_synthesis_user_prompt(blocks, question),
        )
        from app.rag.prompts_v2 import validate_answer
        return validate_answer(guard_output(answer, question=question), selected)

    def delete_context(
        self,
        db: Session,
        *,
        workspace_id: UUID,
        owner_user_id: UUID,
        provider: str,
    ) -> int:
        """Delete all indexed vector context for `(workspace_id, owner_user_id, provider)`."""
        return self._store.delete_provider_context(
            db,
            workspace_id=workspace_id,
            owner_user_id=owner_user_id,
            provider=provider,
        )
