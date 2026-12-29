from datetime import datetime

from pydantic import BaseModel, ConfigDict


class IntegrationResponse(BaseModel):
    """Public view of a connected integration; never exposes OAuth tokens."""

    model_config = ConfigDict(from_attributes=True)

    provider: str
    status: str
    provider_username: str | None = None
    external_workspace_id: str | None = None
    external_workspace_name: str | None = None
    scopes: str | None = None
    expires_at: datetime | None = None
    created_at: datetime


class IntegrationConnectResponse(BaseModel):
    authorize_url: str


class IntegrationHealthResponse(BaseModel):
    provider: str
    status: str
    verified: bool
    message: str
