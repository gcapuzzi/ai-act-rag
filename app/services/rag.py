"""
RAGService – embeds a user query and retrieves the top-k most semantically
similar chunks from the ChromaDB knowledge-base collection.
"""

import logging
from typing import List

import chromadb
from openai import OpenAI

from app.core.config import settings

logger = logging.getLogger(__name__)


class RAGService:
    """Retrieval-Augmented Generation: fetches relevant context chunks."""

    def __init__(self) -> None:
        self._client = OpenAI(api_key=settings.openai_api_key)
        self._chroma = chromadb.PersistentClient(path=settings.chroma_persist_dir)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def retrieve(self, query: str) -> str:
        """
        Embed `query`, query ChromaDB, and return the top-k chunks
        concatenated as a single context string.
        """
        collection = self._chroma.get_or_create_collection(
            name=settings.chroma_collection,
            metadata={"hnsw:space": "cosine"},
        )

        if collection.count() == 0:
            logger.warning("Knowledge-base collection is empty – context will be blank.")
            return ""

        query_embedding = self._embed_query(query)
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=min(settings.top_k, collection.count()),
        )

        documents: List[str] = results.get("documents", [[]])[0]
        context = "\n\n---\n\n".join(documents)
        logger.debug("Retrieved %d chunks for query: %s", len(documents), query[:60])
        return context

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _embed_query(self, query: str) -> List[float]:
        """Embed a single query string."""
        response = self._client.embeddings.create(
            model=settings.embedding_model,
            input=[query],
        )
        return response.data[0].embedding
