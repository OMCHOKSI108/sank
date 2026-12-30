from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class ProviderEnum(StrEnum):
    notion = "notion"
    slack = "slack"
    google_chat = "google_chat"
    google_workspace = "google_workspace"
    outlook = "outlook"
    discord = "discord"
    clickup = "clickup"


class IntegrationStatusEnum(StrEnum):
    connected = "connected"
    expired = "expired"
    revoked = "revoked"
    error = "error"
    disconnected = "disconnected"


class IntegrationResponse(BaseModel):
    """Public view of a connected integration; never exposes OAuth tokens."""

    model_config = ConfigDict(from_attributes=True)

    provider: ProviderEnum
    status: IntegrationStatusEnum
    provider_username: str | None = None
    external_workspace_id: str | None = None
    external_workspace_name: str | None = None
    scopes: str | None = None
    expires_at: datetime | None = None
    connected_at: datetime | None = None
    last_synced_at: datetime | None = None
    created_at: datetime


class IntegrationConnectResponse(BaseModel):
    authorize_url: str


class IntegrationHealthResponse(BaseModel):
    provider: ProviderEnum
    status: IntegrationStatusEnum
    verified: bool
    message: str
