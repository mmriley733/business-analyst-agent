"""
Knowledge Base Models
Owner: Dev (Coder Agent)

Data models for knowledge base and RAG.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid


class DocumentType(str, Enum):
    """Types of documents."""
    TEXT = "text"
    MARKDOWN = "markdown"
    CODE = "code"
    HTML = "html"
    PDF = "pdf"
    JSON = "json"


class SourceType(str, Enum):
    """Types of knowledge sources."""
    FILE = "file"
    URL = "url"
    DATABASE = "database"
    API = "api"
    AGENT = "agent"
    USER = "user"


@dataclass
class Document:
    """A document in the knowledge base."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    content: str = ""
    doc_type: DocumentType = DocumentType.TEXT

    # Source information
    source_type: SourceType = SourceType.FILE
    source_uri: str = ""
    source_metadata: Dict[str, Any] = field(default_factory=dict)

    # Organization
    collection: str = "default"
    tags: List[str] = field(default_factory=list)

    # Ownership
    owner_id: Optional[str] = None
    shared_with: List[str] = field(default_factory=list)

    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    indexed_at: Optional[datetime] = None

    # Processing status
    is_indexed: bool = False
    chunk_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "content": self.content[:500] + "..." if len(self.content) > 500 else self.content,
            "doc_type": self.doc_type.value,
            "source_type": self.source_type.value,
            "source_uri": self.source_uri,
            "collection": self.collection,
            "tags": self.tags,
            "owner_id": self.owner_id,
            "is_indexed": self.is_indexed,
            "chunk_count": self.chunk_count,
            "created_at": self.created_at.isoformat(),
        }


@dataclass
class Chunk:
    """A chunk of a document for embedding."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    document_id: str = ""
    content: str = ""
    chunk_index: int = 0

    # Position in original document
    start_offset: int = 0
    end_offset: int = 0

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)

    # Embedding
    embedding: Optional[List[float]] = None
    embedding_model: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "document_id": self.document_id,
            "content": self.content,
            "chunk_index": self.chunk_index,
            "has_embedding": self.embedding is not None,
            "embedding_model": self.embedding_model,
        }


@dataclass
class Embedding:
    """An embedding vector."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    vector: List[float] = field(default_factory=list)
    model: str = ""
    dimensions: int = 0

    # Source
    source_id: str = ""  # chunk_id or document_id
    source_type: str = "chunk"

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class SearchResult:
    """Result from a vector search."""
    chunk_id: str = ""
    document_id: str = ""
    content: str = ""
    score: float = 0.0  # Similarity score

    # Document metadata
    document_title: str = ""
    document_source: str = ""

    # Chunk metadata
    chunk_index: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "content": self.content,
            "score": self.score,
            "document_title": self.document_title,
            "document_source": self.document_source,
        }


@dataclass
class KnowledgeSource:
    """A source for knowledge ingestion."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    source_type: SourceType = SourceType.FILE

    # Connection info
    uri: str = ""
    credentials: Dict[str, str] = field(default_factory=dict)
    config: Dict[str, Any] = field(default_factory=dict)

    # Sync settings
    sync_enabled: bool = True
    sync_interval_minutes: int = 60
    last_sync: Optional[datetime] = None

    # Status
    is_active: bool = True
    document_count: int = 0
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "source_type": self.source_type.value,
            "uri": self.uri,
            "sync_enabled": self.sync_enabled,
            "last_sync": self.last_sync.isoformat() if self.last_sync else None,
            "is_active": self.is_active,
            "document_count": self.document_count,
            "error": self.error,
        }
