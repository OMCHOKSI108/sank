"""Centralized, pluggable RAG pipeline package."""

from app.rag.pipeline import RAGPipeline
from app.rag.protocols import (
    ContextProvider,
    Embedder,
    Generator,
    RAGChunk,
    RAGDocument,
    RAGIngestResult,
    RAGQueryResult,
    VectorStore,
)
from app.rag.providers import build_default_pipeline, rag_pipeline

__all__ = [
    "ContextProvider",
    "Embedder",
    "Generator",
    "RAGChunk",
    "RAGDocument",
    "RAGIngestResult",
    "RAGPipeline",
    "RAGQueryResult",
    "VectorStore",
    "build_default_pipeline",
    "rag_pipeline",
]
