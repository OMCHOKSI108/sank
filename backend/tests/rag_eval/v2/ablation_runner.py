"""PostgreSQL+pgvector ablation harness calling Sank's real RAG enhancements."""

from __future__ import annotations

import json
import os
import random
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

import httpx
from sqlalchemy import create_engine, delete, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.base import Base
from app.db.models.context_memory import ContextMemory
from app.db.models.role import Role
from app.db.models.source_definition import SourceDefinition
from app.db.models.user import User
from app.db.models.user_integration import UserIntegration
from app.db.models.workspace import Workspace
from app.prompts import RAG_SYNTHESIS_SYSTEM_PROMPT, build_rag_synthesis_user_prompt
from app.rag.enhancements import (
    RAGFeatureFlags,
    apply_embed_prefix,
    build_context_header,
    decompose_query,
    detect_direct_injection,
    format_numeric_context,
    guard_output,
    rerank_chunks,
    resolve_numeric_citations,
)
from app.rag.hybrid_search import hybrid_search_memories, rrf_merge_chunk_lists
from app.rag.prompts_v2 import (
    RAG_HARDENED_NUMERIC_SYSTEM_PROMPT,
    RAG_NUMERIC_CITATION_SYSTEM_PROMPT,
    build_hardened_user_prompt,
)
from app.rag.protocols import RAGChunk
from app.services.memory.chunk_repository import upsert_memory_chunk
from app.services.memory.retrieval import search_indexed_memories
from tests.rag_eval.v2.schemas_v2 import HardQAItem, ThreadMessage

PG_EVAL_URL = os.getenv("RAG_EVAL_DATABASE_URL", "")
CACHE_DIR = Path(__file__).resolve().parent.parent / "data" / "v2" / "cache"
REPORTS_V2_DIR = Path(__file__).resolve().parent.parent / "reports" / "v2"
PROVIDERS = ["discord", "google_chat"]


@dataclass(frozen=True)
class VariantConfig:
    name: str
    model_tag: str
    flags: RAGFeatureFlags
