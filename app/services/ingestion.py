"""
IngestionService – loads the knowledge base text file, splits it into overlapping
chunks, embeds each chunk using OpenAI, and upserts them into a ChromaDB collection.
Ingestion is skipped if the collection already contains documents (idempotent).
"""

import os
import logging
from typing import List

import chromadb
from openai import OpenAI

from app.core.config import settings

logger = logging.getLogger(__name__)


class IngestionService:
    """Handles one-time ingestion of the knowledge base into ChromaDB."""

    def __init__(self) -> None:
        self._client = OpenAI(api_key=settings.openai_api_key)
        self._chroma = chromadb.PersistentClient(path=settings.chroma_persist_dir)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def ingest(self) -> None:
        """Ingest the knowledge base unless already present in the collection."""
        collection = self._chroma.get_or_create_collection(
            name=settings.chroma_collection,
            metadata={"hnsw:space": "cosine"},
        )

        if collection.count() > 0:
            logger.info(
                "Collection '%s' already contains %d chunks – skipping ingestion.",
                settings.chroma_collection,
                collection.count(),
            )
            return

        text = self._load_knowledge_base()
        chunks = self._split_text(text)
        embeddings = self._embed_chunks(chunks)

        collection.add(
            documents=chunks,
            embeddings=embeddings,
            ids=[f"chunk_{i}" for i in range(len(chunks))],
        )
        logger.info(
            "Knowledge base ingestion complete – %d chunks stored in '%s'.",
            len(chunks),
            settings.chroma_collection,
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _load_knowledge_base(self) -> str:
        """Read the knowledge base text file from disk."""
        path = settings.knowledge_base_path
        if not os.path.exists(path):
            raise FileNotFoundError(f"Knowledge base not found at: {path}")
        with open(path, "r", encoding="utf-8") as f:
            return f.read()

    def _split_text(self, text: str) -> List[str]:
        """
        Split text into overlapping chunks.
        Uses a simple character-based sliding-window approach.
        """
        size = settings.chunk_size
        overlap = settings.chunk_overlap
        chunks: List[str] = []
        start = 0

        while start < len(text):
            end = start + size
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            start += size - overlap  # advance with overlap

        return chunks

    def _embed_chunks(self, chunks: List[str]) -> List[List[float]]:
        """Embed a list of text chunks using the OpenAI embedding API."""
        logger.info("Embedding %d chunks …", len(chunks))
        response = self._client.embeddings.create(
            model=settings.embedding_model,
            input=chunks,
        )
        return [item.embedding for item in response.data]
