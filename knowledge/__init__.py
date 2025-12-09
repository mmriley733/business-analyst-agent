"""
Knowledge Base Integration
Owner: Dev (Coder Agent)

Vector database integration, RAG pipeline, knowledge graphs, and document understanding.
"""

from .models import Document, Chunk, Embedding, SearchResult, KnowledgeSource
from .vectordb import VectorStore, InMemoryVectorStore
from .embeddings import EmbeddingProvider, MockEmbeddingProvider
from .rag import RAGPipeline, RAGConfig, RAGResponse
from .indexer import DocumentIndexer, IndexingConfig
from .sharing import KnowledgeSharing, SharedKnowledgeBase

# Phase 15.8: Knowledge Management
from .graph import (
    KnowledgeGraph,
    Node,
    Edge,
    NodeType,
    RelationType,
    GraphQuery,
    GraphQueryResult,
)

from .semantic_search import (
    SemanticSearch,
    SearchResult as SemanticSearchResult,
    SearchIndex,
    Document as SearchDocument,
    DocumentChunk,
    SearchQuery,
    SearchMode,
)

from .document import (
    DocumentProcessor,
    DocumentAnalyzer,
    ExtractedContent,
    DocumentMetadata,
    ContentType,
    DocumentFormat,
)

__all__ = [
    # Models
    "Document",
    "Chunk",
    "Embedding",
    "SearchResult",
    "KnowledgeSource",
    # Vector Store
    "VectorStore",
    "InMemoryVectorStore",
    # Embeddings
    "EmbeddingProvider",
    "MockEmbeddingProvider",
    # RAG
    "RAGPipeline",
    "RAGConfig",
    "RAGResponse",
    # Indexing
    "DocumentIndexer",
    "IndexingConfig",
    # Sharing
    "KnowledgeSharing",
    "SharedKnowledgeBase",
    # Knowledge Graph
    "KnowledgeGraph",
    "Node",
    "Edge",
    "NodeType",
    "RelationType",
    "GraphQuery",
    "GraphQueryResult",
    # Semantic Search
    "SemanticSearch",
    "SemanticSearchResult",
    "SearchIndex",
    "SearchDocument",
    "DocumentChunk",
    "SearchQuery",
    "SearchMode",
    # Document Processing
    "DocumentProcessor",
    "DocumentAnalyzer",
    "ExtractedContent",
    "DocumentMetadata",
    "ContentType",
    "DocumentFormat",
]
