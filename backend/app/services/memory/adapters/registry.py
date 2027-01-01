"""Registry mapping provider keys to pluggable SourceAdapter instances."""

from app.services.memory.adapters.base import SourceAdapter
from app.services.memory.adapters.clickup_adapter import ClickUpSourceAdapter
from app.services.memory.adapters.discord_adapter import DiscordSourceAdapter
from app.services.memory.adapters.notion_adapter import NotionSourceAdapter
from app.services.memory.adapters.workspace import WorkspaceAdapter

_ADAPTERS: dict[str, SourceAdapter] = {
    **{key: WorkspaceAdapter(key) for key in ("slack", "google_chat", "google_workspace")},
    "discord": DiscordSourceAdapter(),
    "clickup": ClickUpSourceAdapter(),
    "notion": NotionSourceAdapter(),
}


def get_adapter(provider: str) -> SourceAdapter | None:
    """Return adapter for `provider`, or None to degrade gracefully to pgvector-only."""
    return _ADAPTERS.get(provider)


def registered_adapters() -> tuple[SourceAdapter, ...]:
    return tuple(_ADAPTERS.values())
