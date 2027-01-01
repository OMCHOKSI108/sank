"""Pydantic v2 DTOs for persisted chat threads, drafts, feedback, and metrics."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

ThreadOrigin = Literal["web", "slack", "discord", "google_chat"]
FeedbackReason = Literal["wrong", "outdated", "missing_source", "too_slow"]


class CreateThreadRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(default="New chat", min_length=1, max_length=200)
    origin: ThreadOrigin = "web"


class ChatFeedbackDTO(BaseModel):
    rating: Literal["up", "down"]
    reasons: list[str] = Field(default_factory=list)
    note: str | None = None


class ChatFeedbackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rating: Literal["up", "down"]
    reasons: list[FeedbackReason] = Field(default_factory=list, max_length=4)
    note: str | None = Field(default=None, max_length=1000)


class ChatActionDraftDTO(BaseModel):
    id: UUID
    thread_id: UUID
    message_id: UUID | None = None
    provider: str
    action_type: str
    action_label: str
    destination: str
    payload_text: str
    posting_as: str
    source_providers: list[str] = Field(default_factory=list)
    privacy_warning: str | None = None
    idempotency_key: str
    status: Literal["draft", "sending", "posted", "discarded", "failed"]
    external_url: str | None = None
    error_message: str | None = None
    error_fix_hint: str | None = None
    posted_at: datetime | None = None
    created_at: datetime


class UpdateDraftRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    destination: str | None = Field(default=None, max_length=255)
    payload_text: str | None = Field(default=None, min_length=1, max_length=4000)


class ChatMessageDTO(BaseModel):
    id: UUID
    thread_id: UUID
    client_request_id: str | None = None
    role: Literal["user", "assistant"]
    content: str
    status: Literal["streaming", "done", "stopped", "error"]
    ttft_ms: int | None = None
    elapsed_ms: int | None = None
    is_retry: bool = False
    insufficient_evidence: bool = False
    meta: dict[str, Any] = Field(default_factory=dict)
    feedback: ChatFeedbackDTO | None = None
    drafts: list[ChatActionDraftDTO] = Field(default_factory=list)
    created_at: datetime


class ChatThreadSummaryDTO(BaseModel):
    id: UUID
    title: str
    origin: ThreadOrigin
    has_pending_action: bool = False
    updated_at: datetime
    created_at: datetime


class ChatThreadDetailDTO(ChatThreadSummaryDTO):
    messages: list[ChatMessageDTO] = Field(default_factory=list)


class ChatMetricsDTO(BaseModel):
    total_answers: int = 0
    total_feedback: int = 0
    thumbs_up_count: int = 0
    thumbs_down_count: int = 0
    thumbs_up_rate: float | None = None
    retry_count: int = 0
    retry_rate: float | None = None
    avg_ttft_ms: float | None = None
    failed_posts: int = 0
    pending_approvals: int = 0
