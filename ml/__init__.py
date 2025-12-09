"""
AI/ML Pipeline Integration

Model serving, inference pipelines, embedding management, and vector search.
"""

from .registry import (
    ModelRegistry,
    ModelVersion,
    ModelMetadata,
    ModelStatus,
)

from .inference import (
    InferenceService,
    InferenceRequest,
    InferenceResponse,
    BatchInference,
)

from .embeddings import (
    EmbeddingManager,
    EmbeddingModel,
    TextEmbedding,
    DocumentEmbedding,
)

from .vector_store import (
    VectorStore,
    VectorIndex,
    SimilaritySearch,
    VectorDocument,
)

__all__ = [
    # Registry
    "ModelRegistry",
    "ModelVersion",
    "ModelMetadata",
    "ModelStatus",
    # Inference
    "InferenceService",
    "InferenceRequest",
    "InferenceResponse",
    "BatchInference",
    # Embeddings
    "EmbeddingManager",
    "EmbeddingModel",
    "TextEmbedding",
    "DocumentEmbedding",
    # Vector Store
    "VectorStore",
    "VectorIndex",
    "SimilaritySearch",
    "VectorDocument",
]
