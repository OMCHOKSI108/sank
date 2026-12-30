"""Protocols for plugging any embedder, LLM, vector store, or data provider into RAGPipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol
from uuid import UUID

from sqlalchemy.orm import Session


@dataclass(frozen=True)
class RAGDocument:
    """Normalized document/item produced by any connected provider before chunking."""

    provider: str
    external_item_id: str
    content: str
    external_source_id: str | None = None
    external_container_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class RAGChunk:
    """Chunked, ranked, or retrieved piece of per-user context."""

    provider: str
    external_item_id: str
    content: str
    chunk_index: int = 0
    origin: str = "indexed"
    external_source_id: str | None = None
    external_container_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    score: float | None = None


@dataclass(frozen=True)
class RAGIngestResult:
    provider: str
    owner_user_id: UUID
    documents_received: int
    chunks_stored: int
    embedding_model: str
    next_cursor: dict[str, Any] | None = None


@dataclass(frozen=True)
class RAGQueryResult:
    answer: str
    chunks: list[RAGChunk] = field(default_factory=list)


class Embedder(Protocol):
    @property
    def model_name(self) -> str: ...

    async def embed_passages(self, texts: list[str]) -> list[list[float]]: ...

    async def embed_query(self, text: str) -> list[float]: ...


class Generator(Protocol):
    async def generate(self, system_prompt: str, user_prompt: str) -> str: ...


class VectorStore(Protocol):
    def upsert_chunks(
        self,
        db: Session,
        *,
        workspace_id: UUID,
        owner_user_id: UUID,
        chunks: list[RAGChunk],
        embeddings: list[list[float]],
        embedding_model: str,
    ) -> int: ...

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
    ) -> list[RAGChunk]: ...

    def delete_provider_context(
        self,
        db: Session,
        *,
        workspace_id: UUID,
        owner_user_id: UUID,
        provider: str,
    ) -> int: ...


class ContextProvider(Protocol):
    """Implement this single interface to wire any new data source into RAGPipeline."""

    provider: str

    async def fetch_documents(
        self,
        db: Session,
        *,
        workspace_id: UUID,
        owner_user_id: UUID,
        context: dict[str, Any] | None = None,
        limit: int = 50,
    ) -> tuple[list[RAGDocument], dict[str, Any]]: ...

    async def search_live(
        self,
        db: Session,
        *,
        workspace_id: UUID,
        owner_user_id: UUID,
        query: str,
        context: dict[str, Any] | None = None,
        limit: int = 15,
    ) -> list[RAGDocument]: ...
