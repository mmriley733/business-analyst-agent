"""
Embedding Management

Text and document embeddings for semantic search and similarity.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
from enum import Enum
import hashlib
import numpy as np


class EmbeddingModel(Enum):
    """Available embedding models."""
    # OpenAI models
    OPENAI_ADA_002 = "text-embedding-ada-002"
    OPENAI_3_SMALL = "text-embedding-3-small"
    OPENAI_3_LARGE = "text-embedding-3-large"

    # Sentence transformers
    MINILM_L6 = "all-MiniLM-L6-v2"
    MPNET_BASE = "all-mpnet-base-v2"

    # Cohere
    COHERE_ENGLISH = "embed-english-v3.0"
    COHERE_MULTILINGUAL = "embed-multilingual-v3.0"

    # Custom
    CUSTOM = "custom"


@dataclass
class EmbeddingConfig:
    """Configuration for embedding generation."""
    model: EmbeddingModel = EmbeddingModel.OPENAI_ADA_002
    dimensions: int = 1536
    batch_size: int = 100
    normalize: bool = True

    # Chunking for long texts
    max_tokens: int = 8191
    chunk_overlap: int = 200

    # Caching
    cache_enabled: bool = True
    cache_ttl_seconds: int = 86400


@dataclass
class TextEmbedding:
    """An embedding for text content."""
    id: str
    text: str
    embedding: List[float]
    model: EmbeddingModel
    dimensions: int

    # Metadata
    text_hash: str = ""
    token_count: int = 0
    created_at: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not self.text_hash:
            self.text_hash = hashlib.sha256(self.text.encode()).hexdigest()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "text": self.text,
            "embedding": self.embedding,
            "model": self.model.value,
            "dimensions": self.dimensions,
            "text_hash": self.text_hash,
            "token_count": self.token_count,
            "created_at": self.created_at.isoformat(),
            "metadata": self.metadata,
        }

    @property
    def vector(self) -> np.ndarray:
        """Get embedding as numpy array."""
        return np.array(self.embedding)


@dataclass
class DocumentEmbedding:
    """Embeddings for a document with multiple chunks."""
    id: str
    document_id: str
    title: str = ""

    # Chunks
    chunks: List[TextEmbedding] = field(default_factory=list)

    # Aggregated embedding
    aggregate_embedding: Optional[List[float]] = None
    aggregation_method: str = "mean"  # mean, max, weighted

    # Metadata
    total_tokens: int = 0
    chunk_count: int = 0
    created_at: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "document_id": self.document_id,
            "title": self.title,
            "chunks": [c.to_dict() for c in self.chunks],
            "aggregate_embedding": self.aggregate_embedding,
            "aggregation_method": self.aggregation_method,
            "total_tokens": self.total_tokens,
            "chunk_count": self.chunk_count,
            "created_at": self.created_at.isoformat(),
            "metadata": self.metadata,
        }

    @property
    def vector(self) -> Optional[np.ndarray]:
        """Get aggregate embedding as numpy array."""
        if self.aggregate_embedding:
            return np.array(self.aggregate_embedding)
        return None


class EmbeddingManager:
    """
    Manage embedding generation and storage.

    Features:
    - Multiple embedding models
    - Text chunking
    - Caching
    - Batch processing
    """

    def __init__(
        self,
        config: EmbeddingConfig,
        cache=None,
        api_client=None  # For external embedding APIs
    ):
        self.config = config
        self.cache = cache
        self.api_client = api_client

        self._embeddings: Dict[str, TextEmbedding] = {}
        self._documents: Dict[str, DocumentEmbedding] = {}

    async def embed_text(
        self,
        text: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> TextEmbedding:
        """Generate embedding for text."""
        text_hash = hashlib.sha256(text.encode()).hexdigest()

        # Check cache
        if self.config.cache_enabled and self.cache:
            cached = await self.cache.get(f"embedding:{text_hash}")
            if cached:
                return TextEmbedding(**cached)

        # Generate embedding
        embedding = await self._generate_embedding(text)

        result = TextEmbedding(
            id=text_hash,
            text=text,
            embedding=embedding,
            model=self.config.model,
            dimensions=len(embedding),
            text_hash=text_hash,
            token_count=self._count_tokens(text),
            metadata=metadata or {}
        )

        # Cache result
        if self.config.cache_enabled and self.cache:
            await self.cache.set(
                f"embedding:{text_hash}",
                result.to_dict(),
                ttl=self.config.cache_ttl_seconds
            )

        self._embeddings[result.id] = result
        return result

    async def embed_texts(
        self,
        texts: List[str],
        metadata: Optional[List[Dict[str, Any]]] = None
    ) -> List[TextEmbedding]:
        """Generate embeddings for multiple texts."""
        results = []
        uncached_texts = []
        uncached_indices = []

        # Check cache for each text
        for i, text in enumerate(texts):
            text_hash = hashlib.sha256(text.encode()).hexdigest()

            if self.config.cache_enabled and self.cache:
                cached = await self.cache.get(f"embedding:{text_hash}")
                if cached:
                    results.append(TextEmbedding(**cached))
                    continue

            uncached_texts.append(text)
            uncached_indices.append(i)
            results.append(None)

        # Batch generate uncached embeddings
        if uncached_texts:
            embeddings = await self._generate_embeddings_batch(uncached_texts)

            for idx, (text, embedding) in zip(uncached_indices, zip(uncached_texts, embeddings)):
                text_hash = hashlib.sha256(text.encode()).hexdigest()
                meta = metadata[idx] if metadata else {}

                result = TextEmbedding(
                    id=text_hash,
                    text=text,
                    embedding=embedding,
                    model=self.config.model,
                    dimensions=len(embedding),
                    text_hash=text_hash,
                    token_count=self._count_tokens(text),
                    metadata=meta
                )

                results[idx] = result

                # Cache result
                if self.config.cache_enabled and self.cache:
                    await self.cache.set(
                        f"embedding:{text_hash}",
                        result.to_dict(),
                        ttl=self.config.cache_ttl_seconds
                    )

        return results

    async def embed_document(
        self,
        document_id: str,
        content: str,
        title: str = "",
        metadata: Optional[Dict[str, Any]] = None
    ) -> DocumentEmbedding:
        """Generate embeddings for a document."""
        # Chunk document
        chunks = self._chunk_text(content)

        # Generate embeddings for chunks
        chunk_embeddings = await self.embed_texts(chunks)

        # Calculate aggregate embedding
        aggregate = self._aggregate_embeddings(
            [c.embedding for c in chunk_embeddings],
            method=self.config.normalize
        )

        doc_embedding = DocumentEmbedding(
            id=f"doc:{document_id}",
            document_id=document_id,
            title=title,
            chunks=chunk_embeddings,
            aggregate_embedding=aggregate,
            aggregation_method="mean",
            total_tokens=sum(c.token_count for c in chunk_embeddings),
            chunk_count=len(chunk_embeddings),
            metadata=metadata or {}
        )

        self._documents[doc_embedding.id] = doc_embedding
        return doc_embedding

    async def get_embedding(self, text: str) -> Optional[TextEmbedding]:
        """Get embedding for text if it exists."""
        text_hash = hashlib.sha256(text.encode()).hexdigest()
        return self._embeddings.get(text_hash)

    async def similarity(
        self,
        embedding_a: Union[TextEmbedding, List[float]],
        embedding_b: Union[TextEmbedding, List[float]]
    ) -> float:
        """Calculate cosine similarity between embeddings."""
        vec_a = embedding_a.embedding if isinstance(embedding_a, TextEmbedding) else embedding_a
        vec_b = embedding_b.embedding if isinstance(embedding_b, TextEmbedding) else embedding_b

        return self._cosine_similarity(vec_a, vec_b)

    async def find_similar(
        self,
        query_embedding: Union[TextEmbedding, List[float]],
        candidates: List[TextEmbedding],
        top_k: int = 10,
        threshold: float = 0.0
    ) -> List[tuple]:
        """Find similar embeddings from candidates."""
        query_vec = query_embedding.embedding if isinstance(query_embedding, TextEmbedding) else query_embedding

        similarities = []
        for candidate in candidates:
            score = self._cosine_similarity(query_vec, candidate.embedding)
            if score >= threshold:
                similarities.append((candidate, score))

        # Sort by similarity
        similarities.sort(key=lambda x: x[1], reverse=True)

        return similarities[:top_k]

    async def _generate_embedding(self, text: str) -> List[float]:
        """Generate embedding using configured model."""
        if self.api_client:
            # Use external API
            return await self._call_embedding_api(text)

        # Local embedding (mock for testing)
        return self._mock_embedding(text)

    async def _generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for batch of texts."""
        if self.api_client:
            # Process in batches
            results = []
            for i in range(0, len(texts), self.config.batch_size):
                batch = texts[i:i + self.config.batch_size]
                batch_results = await self._call_embedding_api_batch(batch)
                results.extend(batch_results)
            return results

        # Mock embeddings
        return [self._mock_embedding(text) for text in texts]

    async def _call_embedding_api(self, text: str) -> List[float]:
        """Call external embedding API."""
        # In production, implement actual API calls
        # For OpenAI:
        # response = await self.api_client.embeddings.create(
        #     model=self.config.model.value,
        #     input=text
        # )
        # return response.data[0].embedding
        return self._mock_embedding(text)

    async def _call_embedding_api_batch(self, texts: List[str]) -> List[List[float]]:
        """Call external embedding API for batch."""
        # In production, implement actual batch API calls
        return [self._mock_embedding(text) for text in texts]

    def _mock_embedding(self, text: str) -> List[float]:
        """Generate mock embedding for testing."""
        import hashlib
        # Generate deterministic pseudo-random embedding based on text
        hash_bytes = hashlib.sha256(text.encode()).digest()

        # Create embedding from hash
        embedding = []
        for i in range(self.config.dimensions):
            byte_idx = i % len(hash_bytes)
            embedding.append((hash_bytes[byte_idx] / 255.0) * 2 - 1)

        # Normalize
        if self.config.normalize:
            norm = sum(x**2 for x in embedding) ** 0.5
            embedding = [x / norm for x in embedding]

        return embedding

    def _chunk_text(self, text: str) -> List[str]:
        """Split text into chunks for embedding."""
        # Simple chunking by approximate token count
        words = text.split()
        chunks = []
        current_chunk = []
        current_count = 0

        # Approximate 4 characters per token
        max_words = self.config.max_tokens * 4 // 5  # Average word length ~5
        overlap_words = self.config.chunk_overlap * 4 // 5

        for word in words:
            current_chunk.append(word)
            current_count += 1

            if current_count >= max_words:
                chunks.append(" ".join(current_chunk))
                # Keep overlap
                current_chunk = current_chunk[-overlap_words:] if overlap_words > 0 else []
                current_count = len(current_chunk)

        if current_chunk:
            chunks.append(" ".join(current_chunk))

        return chunks if chunks else [text]

    def _count_tokens(self, text: str) -> int:
        """Estimate token count for text."""
        # Simple approximation: ~4 characters per token
        return len(text) // 4

    def _aggregate_embeddings(
        self,
        embeddings: List[List[float]],
        method: str = "mean"
    ) -> List[float]:
        """Aggregate multiple embeddings."""
        if not embeddings:
            return []

        arr = np.array(embeddings)

        if method == "mean":
            result = np.mean(arr, axis=0)
        elif method == "max":
            result = np.max(arr, axis=0)
        elif method == "min":
            result = np.min(arr, axis=0)
        else:
            result = np.mean(arr, axis=0)

        # Normalize
        norm = np.linalg.norm(result)
        if norm > 0:
            result = result / norm

        return result.tolist()

    def _cosine_similarity(
        self,
        vec_a: List[float],
        vec_b: List[float]
    ) -> float:
        """Calculate cosine similarity."""
        a = np.array(vec_a)
        b = np.array(vec_b)

        dot_product = np.dot(a, b)
        norm_a = np.linalg.norm(a)
        norm_b = np.linalg.norm(b)

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return float(dot_product / (norm_a * norm_b))


# Global embedding manager
embedding_manager = EmbeddingManager(EmbeddingConfig())
