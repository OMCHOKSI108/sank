"""Dataclasses for the Sank RAG evaluation framework."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class SourceSpec:
    """Definition of a public web document to fetch and format as chat messages."""

    source_id: str
    title: str
    url: str
    provider: str  # "discord" | "google_chat"
    container_id: str  # channel or space identifier
    topic: str
    author: str
    fmt: str = "markdown"  # "markdown" | "rst" | "wiki_json"
