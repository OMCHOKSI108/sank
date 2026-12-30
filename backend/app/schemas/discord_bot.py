from pydantic import BaseModel, ConfigDict, Field


class SendDiscordMessageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: str = Field(min_length=1, max_length=2000)


class DiscordGuildResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    guild_id: str
    guild_name: str | None = None
    allowed_channel_ids: list[str]
    is_active: bool
