from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class MemorySourceEnum(StrEnum):
    discord = "discord"
    clickup = "clickup"
    notion = "notion"
    slack = "slack"
    manual = "manual"


class MemoryItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source: MemorySourceEnum
    external_id: str
    guild_id: str | None = None
    channel_id: str | None = None
    content: str
    chunk_index: int
    extra_metadata: dict[str, Any]
    created_at: datetime


class MemoryHitResponse(BaseModel):
    id: UUID
    source: MemorySourceEnum
    external_id: str
    channel_id: str | None = None
    content: str
    score: float


class MemoryQueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=2, max_length=2000)
    top_k: int = Field(default=6, ge=1, le=20)


class MemoryQueryResponse(BaseModel):
    answer: str
    hits: list[MemoryHitResponse]


class DiscordIngestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    guild_id: str = Field(min_length=1, max_length=32)
    channel_id: str = Field(min_length=1, max_length=32)
    limit: int = Field(default=50, ge=1, le=100)


class DiscordIngestResponse(BaseModel):
    guild_id: str
    channel_id: str
    messages_scanned: int
    chunks_stored: int
    skipped_unlinked_authors: int
    last_message_id: str | None = None
