"""Context memory, dynamic source routing, and RAG service exports."""

from importlib import import_module
from typing import TYPE_CHECKING, Any

from app.services.memory.chunk_repository import (
    delete_memories_for_integration,
    list_chunks,
)
from app.services.memory.chunker import chunk_text, group_discord_messages
from app.services.memory.source_repository import (
    get_active_sources,
    update_source_toggles,
)
from app.services.memory.source_router import route_sources

if TYPE_CHECKING:
    from app.services.memory.ingestion_service import sync_source
    from app.services.memory.query_service import answer_query

_LAZY_EXPORTS: dict[str, tuple[str, str]] = {
    "answer_query": ("app.services.memory.query_service", "answer_query"),
    "sync_source": ("app.services.memory.ingestion_service", "sync_source"),
}


def __getattr__(name: str) -> Any:
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, attr_name = target
    value = getattr(import_module(module_name), attr_name)
    globals()[name] = value
    return value


__all__ = [
    "answer_query",
    "chunk_text",
    "delete_memories_for_integration",
    "get_active_sources",
    "group_discord_messages",
    "list_chunks",
    "route_sources",
    "sync_source",
    "update_source_toggles",
]
