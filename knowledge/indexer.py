"""
Document Indexer
Owner: Dev (Coder Agent)

Document processing and indexing for knowledge base.
"""

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from .models import Document, Chunk, DocumentType
from .vectordb import VectorStore
from .embeddings import EmbeddingProvider

logger = logging.getLogger(__name__)


class ChunkingStrategy(str, Enum):
    """Chunking strategies for documents."""
    FIXED_SIZE = "fixed_size"
    SENTENCE = "sentence"
    PARAGRAPH = "paragraph"
    SEMANTIC = "semantic"
    RECURSIVE = "recursive"
    CODE = "code"


@dataclass
class IndexingConfig:
    """Configuration for document indexing."""
    # Chunking settings
    chunking_strategy: ChunkingStrategy = ChunkingStrategy.RECURSIVE
    chunk_size: int = 500  # tokens/chars depending on strategy
    chunk_overlap: int = 50

    # Processing settings
    strip_whitespace: bool = True
    lowercase: bool = False
    remove_urls: bool = False
    remove_emails: bool = False

    # Metadata extraction
    extract_keywords: bool = True
    extract_entities: bool = False

    # Batch settings
    batch_size: int = 100
    max_concurrent: int = 5

    # Storage
    collection: str = "default"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "chunking_strategy": self.chunking_strategy.value,
            "chunk_size": self.chunk_size,
            "chunk_overlap": self.chunk_overlap,
            "collection": self.collection,
        }


@dataclass
class IndexingResult:
    """Result of indexing operation."""
    document_id: str = ""
    success: bool = False
    chunks_created: int = 0
    chunks_indexed: int = 0
    error: Optional[str] = None
    duration_ms: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "document_id": self.document_id,
            "success": self.success,
            "chunks_created": self.chunks_created,
            "chunks_indexed": self.chunks_indexed,
            "error": self.error,
            "duration_ms": self.duration_ms,
        }


class TextChunker:
    """
    Text chunking utilities.

    Splits documents into chunks for embedding.
    """

    def __init__(self, config: IndexingConfig = None):
        self.config = config or IndexingConfig()

    def chunk(
        self,
        text: str,
        doc_type: DocumentType = DocumentType.TEXT,
    ) -> List[str]:
        """Chunk text based on strategy and document type."""
        if not text:
            return []

        strategy = self.config.chunking_strategy

        # Override strategy for code
        if doc_type == DocumentType.CODE:
            strategy = ChunkingStrategy.CODE

        if strategy == ChunkingStrategy.FIXED_SIZE:
            return self._fixed_size_chunks(text)
        elif strategy == ChunkingStrategy.SENTENCE:
            return self._sentence_chunks(text)
        elif strategy == ChunkingStrategy.PARAGRAPH:
            return self._paragraph_chunks(text)
        elif strategy == ChunkingStrategy.RECURSIVE:
            return self._recursive_chunks(text)
        elif strategy == ChunkingStrategy.CODE:
            return self._code_chunks(text)
        else:
            return self._fixed_size_chunks(text)

    def _fixed_size_chunks(self, text: str) -> List[str]:
        """Split into fixed-size chunks with overlap."""
        chunks = []
        size = self.config.chunk_size
        overlap = self.config.chunk_overlap

        start = 0
        while start < len(text):
            end = start + size
            chunk = text[start:end]

            if chunk.strip():
                chunks.append(chunk.strip())

            start = end - overlap

        return chunks

    def _sentence_chunks(self, text: str) -> List[str]:
        """Split into sentence-based chunks."""
        # Simple sentence splitting
        sentences = re.split(r'(?<=[.!?])\s+', text)

        chunks = []
        current_chunk = []
        current_size = 0

        for sentence in sentences:
            sentence_size = len(sentence)

            if current_size + sentence_size > self.config.chunk_size and current_chunk:
                chunks.append(" ".join(current_chunk))

                # Overlap: keep last sentence
                if self.config.chunk_overlap > 0 and current_chunk:
                    current_chunk = [current_chunk[-1]]
                    current_size = len(current_chunk[-1])
                else:
                    current_chunk = []
                    current_size = 0

            current_chunk.append(sentence)
            current_size += sentence_size

        if current_chunk:
            chunks.append(" ".join(current_chunk))

        return chunks

    def _paragraph_chunks(self, text: str) -> List[str]:
        """Split into paragraph-based chunks."""
        paragraphs = text.split("\n\n")

        chunks = []
        current_chunk = []
        current_size = 0

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            para_size = len(para)

            if current_size + para_size > self.config.chunk_size and current_chunk:
                chunks.append("\n\n".join(current_chunk))
                current_chunk = []
                current_size = 0

            current_chunk.append(para)
            current_size += para_size

        if current_chunk:
            chunks.append("\n\n".join(current_chunk))

        return chunks

    def _recursive_chunks(self, text: str) -> List[str]:
        """
        Recursively split using multiple separators.

        Tries to maintain semantic coherence.
        """
        separators = ["\n\n", "\n", ". ", " ", ""]

        return self._split_recursive(text, separators)

    def _split_recursive(
        self,
        text: str,
        separators: List[str],
    ) -> List[str]:
        """Recursive splitting helper."""
        if not separators:
            return [text] if text else []

        separator = separators[0]
        remaining_separators = separators[1:]

        if not separator:
            # Character-level split
            return self._fixed_size_chunks(text)

        parts = text.split(separator)

        chunks = []
        current_chunk = []
        current_size = 0

        for part in parts:
            part_size = len(part)

            if current_size + part_size > self.config.chunk_size:
                if current_chunk:
                    chunk_text = separator.join(current_chunk)

                    # If still too big, recurse with smaller separator
                    if len(chunk_text) > self.config.chunk_size and remaining_separators:
                        chunks.extend(self._split_recursive(
                            chunk_text, remaining_separators
                        ))
                    else:
                        chunks.append(chunk_text)

                current_chunk = []
                current_size = 0

                # Handle large single parts
                if part_size > self.config.chunk_size and remaining_separators:
                    chunks.extend(self._split_recursive(
                        part, remaining_separators
                    ))
                    continue

            current_chunk.append(part)
            current_size += part_size + len(separator)

        if current_chunk:
            chunks.append(separator.join(current_chunk))

        return [c for c in chunks if c.strip()]

    def _code_chunks(self, text: str) -> List[str]:
        """
        Split code into logical chunks.

        Tries to keep functions/classes together.
        """
        chunks = []

        # Try to split by class/function definitions
        patterns = [
            r'\n(?=class\s+\w+)',  # Python classes
            r'\n(?=def\s+\w+)',    # Python functions
            r'\n(?=function\s+\w+)',  # JS functions
            r'\n(?=async\s+function)',  # JS async functions
            r'\n(?=const\s+\w+\s*=\s*(?:async\s*)?\()',  # JS arrow functions
            r'\n(?=export\s+)',   # JS exports
        ]

        combined_pattern = '|'.join(patterns)
        parts = re.split(combined_pattern, text)

        current_chunk = []
        current_size = 0

        for part in parts:
            part = part.strip()
            if not part:
                continue

            part_size = len(part)

            if current_size + part_size > self.config.chunk_size and current_chunk:
                chunks.append("\n\n".join(current_chunk))
                current_chunk = []
                current_size = 0

            current_chunk.append(part)
            current_size += part_size

        if current_chunk:
            chunks.append("\n\n".join(current_chunk))

        # Fall back to fixed size for very large chunks
        final_chunks = []
        for chunk in chunks:
            if len(chunk) > self.config.chunk_size * 2:
                final_chunks.extend(self._fixed_size_chunks(chunk))
            else:
                final_chunks.append(chunk)

        return final_chunks


class DocumentIndexer:
    """
    Document indexing pipeline.

    Processes documents, creates chunks, generates embeddings,
    and stores in vector database.
    """

    def __init__(
        self,
        vector_store: VectorStore,
        embedding_provider: EmbeddingProvider,
        config: IndexingConfig = None,
    ):
        self.vector_store = vector_store
        self.embedding_provider = embedding_provider
        self.config = config or IndexingConfig()
        self.chunker = TextChunker(self.config)

        self._indexed_docs: Dict[str, Document] = {}
        self._stats = {
            "documents_indexed": 0,
            "chunks_created": 0,
            "total_tokens": 0,
            "failures": 0,
        }

    async def index_document(
        self,
        document: Document,
        config: IndexingConfig = None,
    ) -> IndexingResult:
        """Index a single document."""
        config = config or self.config
        start_time = datetime.utcnow()

        result = IndexingResult(document_id=document.id)

        try:
            # Preprocess content
            content = self._preprocess(document.content, config)

            if not content:
                result.error = "Empty content after preprocessing"
                return result

            # Chunk document
            chunk_texts = self.chunker.chunk(content, document.doc_type)
            result.chunks_created = len(chunk_texts)

            if not chunk_texts:
                result.error = "No chunks created"
                return result

            # Create chunk objects
            chunks = []
            for i, text in enumerate(chunk_texts):
                chunk = Chunk(
                    document_id=document.id,
                    content=text,
                    chunk_index=i,
                    metadata={
                        "doc_type": document.doc_type.value,
                        "source_type": document.source_type.value,
                        "collection": document.collection,
                        **document.source_metadata,
                    },
                )
                chunks.append(chunk)

            # Generate embeddings
            texts = [c.content for c in chunks]
            embeddings = await self.embedding_provider.embed_batch(texts)

            for chunk, embedding_result in zip(chunks, embeddings):
                chunk.embedding = embedding_result.embedding
                chunk.embedding_model = embedding_result.model

            # Store in vector database
            chunk_ids = await self.vector_store.add(
                chunks=chunks,
                collection=config.collection,
            )
            result.chunks_indexed = len(chunk_ids)

            # Update document status
            document.is_indexed = True
            document.chunk_count = len(chunks)
            document.indexed_at = datetime.utcnow()
            self._indexed_docs[document.id] = document

            # Update stats
            self._stats["documents_indexed"] += 1
            self._stats["chunks_created"] += len(chunks)
            self._stats["total_tokens"] += sum(e.tokens_used for e in embeddings)

            result.success = True

        except Exception as e:
            result.error = str(e)
            self._stats["failures"] += 1
            logger.error(f"Failed to index document {document.id}: {e}")

        result.duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
        return result

    async def index_batch(
        self,
        documents: List[Document],
        config: IndexingConfig = None,
    ) -> List[IndexingResult]:
        """Index multiple documents."""
        config = config or self.config
        results = []

        for doc in documents:
            result = await self.index_document(doc, config)
            results.append(result)

        return results

    async def reindex_document(
        self,
        document_id: str,
        document: Document = None,
    ) -> IndexingResult:
        """Reindex an existing document."""
        # Delete existing chunks
        await self.delete_document(document_id)

        # Reindex
        if document:
            return await self.index_document(document)
        elif document_id in self._indexed_docs:
            return await self.index_document(self._indexed_docs[document_id])
        else:
            return IndexingResult(
                document_id=document_id,
                error="Document not found",
            )

    async def delete_document(
        self,
        document_id: str,
        collection: str = None,
    ) -> int:
        """Delete all chunks for a document."""
        collection = collection or self.config.collection

        # Get chunk IDs for document
        # Note: This would need a metadata query in production
        # For now, we track locally
        if document_id in self._indexed_docs:
            doc = self._indexed_docs[document_id]
            chunk_ids = [
                f"{document_id}_chunk_{i}"
                for i in range(doc.chunk_count)
            ]
            deleted = await self.vector_store.delete(chunk_ids, collection)
            del self._indexed_docs[document_id]
            return deleted

        return 0

    def _preprocess(self, text: str, config: IndexingConfig) -> str:
        """Preprocess text before chunking."""
        if not text:
            return ""

        if config.strip_whitespace:
            text = " ".join(text.split())

        if config.lowercase:
            text = text.lower()

        if config.remove_urls:
            text = re.sub(r'https?://\S+', '', text)

        if config.remove_emails:
            text = re.sub(r'\S+@\S+\.\S+', '', text)

        return text.strip()

    def get_document(self, document_id: str) -> Optional[Document]:
        """Get indexed document by ID."""
        return self._indexed_docs.get(document_id)

    def list_documents(
        self,
        collection: str = None,
    ) -> List[Document]:
        """List indexed documents."""
        docs = list(self._indexed_docs.values())

        if collection:
            docs = [d for d in docs if d.collection == collection]

        return docs

    def get_stats(self) -> Dict[str, Any]:
        """Get indexer statistics."""
        return {
            **self._stats,
            "documents_tracked": len(self._indexed_docs),
        }


class IncrementalIndexer:
    """
    Incremental indexing for large document sets.

    Tracks changes and only reindexes modified content.
    """

    def __init__(
        self,
        indexer: DocumentIndexer,
    ):
        self.indexer = indexer
        self._checksums: Dict[str, str] = {}
        self._last_indexed: Dict[str, datetime] = {}

    def _compute_checksum(self, content: str) -> str:
        """Compute content checksum."""
        import hashlib
        return hashlib.md5(content.encode()).hexdigest()

    async def index_if_changed(
        self,
        document: Document,
    ) -> Optional[IndexingResult]:
        """Index document only if content changed."""
        checksum = self._compute_checksum(document.content)

        if document.id in self._checksums:
            if self._checksums[document.id] == checksum:
                logger.debug(f"Document {document.id} unchanged, skipping")
                return None

        result = await self.indexer.index_document(document)

        if result.success:
            self._checksums[document.id] = checksum
            self._last_indexed[document.id] = datetime.utcnow()

        return result

    async def sync_collection(
        self,
        documents: List[Document],
        delete_missing: bool = True,
    ) -> Dict[str, Any]:
        """
        Sync a collection of documents.

        Indexes new/changed docs and optionally deletes removed ones.
        """
        results = {
            "indexed": [],
            "unchanged": [],
            "deleted": [],
            "failed": [],
        }

        current_ids = set()

        for doc in documents:
            current_ids.add(doc.id)
            result = await self.index_if_changed(doc)

            if result is None:
                results["unchanged"].append(doc.id)
            elif result.success:
                results["indexed"].append(doc.id)
            else:
                results["failed"].append({
                    "id": doc.id,
                    "error": result.error,
                })

        if delete_missing:
            tracked_ids = set(self._checksums.keys())
            for doc_id in tracked_ids - current_ids:
                await self.indexer.delete_document(doc_id)
                del self._checksums[doc_id]
                if doc_id in self._last_indexed:
                    del self._last_indexed[doc_id]
                results["deleted"].append(doc_id)

        return results

    def get_sync_status(self) -> Dict[str, Any]:
        """Get sync status."""
        return {
            "tracked_documents": len(self._checksums),
            "last_indexed": {
                doc_id: dt.isoformat()
                for doc_id, dt in self._last_indexed.items()
            },
        }
