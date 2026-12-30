"""Registry mapping provider keys to pluggable SourceAdapter instances."""

from app.services.memory.adapters.base import SourceAdapter
from app.services.memory.adapters.clickup_adapter import ClickUpSourceAdapter
from app.services.memory.adapters.discord_adapter import DiscordSourceAdapter

_ADAPTERS: dict[str, SourceAdapter] = {
    "discord": DiscordSourceAdapter(),
    "clickup": ClickUpSourceAdapter(),
}


def get_adapter(provider: str) -> SourceAdapter | None:
    """Return adapter for `provider`, or None to degrade gracefully to pgvector-only."""
    return _ADAPTERS.get(provider)
