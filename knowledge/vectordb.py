"""
Vector Database
Owner: Dev (Coder Agent)

Vector store for embeddings and similarity search.
"""

import logging
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from .models import Chunk, SearchResult

logger = logging.getLogger(__name__)


class VectorStore(ABC):
    """Abstract base class for vector stores."""

    @abstractmethod
    async def add(
        self,
        chunks: List[Chunk],
        collection: str = "default",
    ) -> List[str]:
        """Add chunks with embeddings to the store."""
        pass

    @abstractmethod
    async def search(
        self,
        query_embedding: List[float],
        collection: str = "default",
        top_k: int = 5,
        filter: Dict[str, Any] = None,
    ) -> List[SearchResult]:
        """Search for similar chunks."""
        pass

    @abstractmethod
    async def delete(
        self,
        chunk_ids: List[str],
        collection: str = "default",
    ) -> int:
        """Delete chunks by ID."""
        pass

    @abstractmethod
    async def get(
        self,
        chunk_id: str,
        collection: str = "default",
    ) -> Optional[Chunk]:
        """Get a chunk by ID."""
        pass


class InMemoryVectorStore(VectorStore):
    """
    In-memory vector store for development and testing.

    Uses brute-force cosine similarity search.
    """

    def __init__(self):
        self._collections: Dict[str, Dict[str, Chunk]] = {}
        self._stats = {"adds": 0, "searches": 0, "deletes": 0}

    async def add(
        self,
        chunks: List[Chunk],
        collection: str = "default",
    ) -> List[str]:
        """Add chunks to the store."""
        if collection not in self._collections:
            self._collections[collection] = {}

        added_ids = []
        for chunk in chunks:
            if chunk.embedding is None:
                logger.warning(f"Chunk {chunk.id} has no embedding, skipping")
                continue

            self._collections[collection][chunk.id] = chunk
            added_ids.append(chunk.id)

        self._stats["adds"] += len(added_ids)
        logger.debug(f"Added {len(added_ids)} chunks to collection '{collection}'")

        return added_ids

    async def search(
        self,
        query_embedding: List[float],
        collection: str = "default",
        top_k: int = 5,
        filter: Dict[str, Any] = None,
    ) -> List[SearchResult]:
        """Search for similar chunks using cosine similarity."""
        self._stats["searches"] += 1

        if collection not in self._collections:
            return []

        chunks = self._collections[collection]
        results = []

        for chunk in chunks.values():
            if chunk.embedding is None:
                continue

            # Apply filter
            if filter:
                match = all(
                    chunk.metadata.get(k) == v
                    for k, v in filter.items()
                )
                if not match:
                    continue

            # Calculate cosine similarity
            similarity = self._cosine_similarity(query_embedding, chunk.embedding)

            results.append(SearchResult(
                chunk_id=chunk.id,
                document_id=chunk.document_id,
                content=chunk.content,
                score=similarity,
                chunk_index=chunk.chunk_index,
                metadata=chunk.metadata,
            ))

        # Sort by similarity and return top_k
        results.sort(key=lambda x: x.score, reverse=True)
        return results[:top_k]

    def _cosine_similarity(self, a: List[float], b: List[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        if len(a) != len(b):
            return 0.0

        dot_product = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(x * x for x in b))

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return dot_product / (norm_a * norm_b)

    async def delete(
        self,
        chunk_ids: List[str],
        collection: str = "default",
    ) -> int:
        """Delete chunks by ID."""
        if collection not in self._collections:
            return 0

        deleted = 0
        for chunk_id in chunk_ids:
            if chunk_id in self._collections[collection]:
                del self._collections[collection][chunk_id]
                deleted += 1

        self._stats["deletes"] += deleted
        return deleted

    async def get(
        self,
        chunk_id: str,
        collection: str = "default",
    ) -> Optional[Chunk]:
        """Get a chunk by ID."""
        if collection not in self._collections:
            return None
        return self._collections[collection].get(chunk_id)

    async def list_collections(self) -> List[str]:
        """List all collections."""
        return list(self._collections.keys())

    async def collection_stats(self, collection: str) -> Dict[str, Any]:
        """Get statistics for a collection."""
        if collection not in self._collections:
            return {"exists": False}

        chunks = self._collections[collection]
        return {
            "exists": True,
            "chunk_count": len(chunks),
            "document_ids": list(set(c.document_id for c in chunks.values())),
        }

    def get_stats(self) -> Dict[str, Any]:
        """Get store statistics."""
        total_chunks = sum(len(c) for c in self._collections.values())
        return {
            "collections": len(self._collections),
            "total_chunks": total_chunks,
            **self._stats,
        }


class PineconeVectorStore(VectorStore):
    """
    Pinecone vector store integration.

    Placeholder for production use.
    """

    def __init__(
        self,
        api_key: str,
        environment: str,
        index_name: str,
    ):
        self.api_key = api_key
        self.environment = environment
        self.index_name = index_name
        self._client = None
        self._index = None

    async def _ensure_connection(self):
        """Ensure connection to Pinecone."""
        if self._client is None:
            # Would initialize Pinecone client here
            logger.info(f"Would connect to Pinecone index: {self.index_name}")

    async def add(
        self,
        chunks: List[Chunk],
        collection: str = "default",
    ) -> List[str]:
        """Add chunks to Pinecone."""
        await self._ensure_connection()

        vectors = [
            {
                "id": chunk.id,
                "values": chunk.embedding,
                "metadata": {
                    "document_id": chunk.document_id,
                    "content": chunk.content[:1000],
                    "chunk_index": chunk.chunk_index,
                    "collection": collection,
                    **chunk.metadata,
                },
            }
            for chunk in chunks
            if chunk.embedding
        ]

        # Would upsert to Pinecone here
        logger.info(f"Would upsert {len(vectors)} vectors to Pinecone")

        return [v["id"] for v in vectors]

    async def search(
        self,
        query_embedding: List[float],
        collection: str = "default",
        top_k: int = 5,
        filter: Dict[str, Any] = None,
    ) -> List[SearchResult]:
        """Search Pinecone for similar vectors."""
        await self._ensure_connection()

        # Build filter
        pinecone_filter = {"collection": collection}
        if filter:
            pinecone_filter.update(filter)

        # Would query Pinecone here
        logger.info(f"Would query Pinecone with top_k={top_k}")

        return []

    async def delete(
        self,
        chunk_ids: List[str],
        collection: str = "default",
    ) -> int:
        """Delete vectors from Pinecone."""
        await self._ensure_connection()

        # Would delete from Pinecone here
        logger.info(f"Would delete {len(chunk_ids)} vectors from Pinecone")

        return len(chunk_ids)

    async def get(
        self,
        chunk_id: str,
        collection: str = "default",
    ) -> Optional[Chunk]:
        """Get a vector by ID from Pinecone."""
        await self._ensure_connection()

        # Would fetch from Pinecone here
        return None
