"""Pydantic v2 DTOs for dynamic source routing, RAG memory, and API responses."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

SourceMode = Literal["indexed", "live", "both"]


class ActiveSource(BaseModel):
    provider: str
    display_name: str
    description: str
    routing_keywords: list[str] = Field(default_factory=list)
    supports_indexed_memory: bool = True
    supports_live_fetch: bool = False
    rag_enabled: bool = True
    live_query_enabled: bool = True
    has_indexed_chunks: bool = False
    indexed_chunk_count: int = 0
    last_indexed_at: datetime | None = None
    external_workspace_id: str | None = None


class SourceSelection(BaseModel):
    provider: str
    mode: SourceMode = "indexed"
    search_query: str = Field(min_length=1, max_length=500)
    reason: str = Field(default="", max_length=300)


class RouterDecision(BaseModel):
    needs_sources: bool = True
    selected: list[SourceSelection] = Field(default_factory=list)


class MemoryChunkDTO(BaseModel):
    id: UUID | None = None
    source_provider: str
    external_source_id: str | None = None
    external_container_id: str | None = None
    external_item_id: str
    chunk_index: int = 0
    content: str
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    score: float | None = None
    created_at: datetime | None = None


class SourceTrace(BaseModel):
    provider: str
    mode: str
    indexed_hits: int = 0
    live_hits: int = 0
    status: str = "ok"
    error: str | None = None


class CitationDTO(BaseModel):
    source_provider: str
    external_item_id: str
    origin: Literal["indexed", "live"]
    snippet: str
    score: float | None = None
    title: str | None = None
    url: str | None = None
    author: str | None = None
    timestamp: str | None = None
    container: str | None = None


class MemoryQueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=2, max_length=2000)
    owner_user_id: UUID | None = None
    top_k: int = Field(default=6, ge=1, le=20)
    providers: list[str] | None = Field(default=None, max_length=20)
    thread_id: UUID | None = None
    client_request_id: str | None = Field(default=None, max_length=120)
    is_retry: bool = False


class MemoryQueryResponse(BaseModel):
    answer: str
    sources_consulted: list[SourceTrace] = Field(default_factory=list)
    citations: list[CitationDTO] = Field(default_factory=list)


class SourceToggleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rag_enabled: bool | None = None
    live_query_enabled: bool | None = None


class SourceSyncRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    owner_user_id: UUID | None = None
    limit: int = Field(default=50, ge=1, le=100)


class SourceSyncResponse(BaseModel):
    failed_apps: list[str] = Field(default_factory=list)
    provider: str
    owner_user_id: UUID
    items_fetched: int
    chunks_stored: int
    embedding_model: str
    last_indexed_at: datetime | None = None
