"""
Vector Store

Vector database for similarity search and retrieval.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
from enum import Enum
import uuid
import numpy as np
import heapq


class IndexType(Enum):
    """Type of vector index."""
    FLAT = "flat"           # Exact search
    HNSW = "hnsw"          # Hierarchical Navigable Small World
    IVF = "ivf"            # Inverted File Index
    LSH = "lsh"            # Locality Sensitive Hashing


class DistanceMetric(Enum):
    """Distance metrics for similarity."""
    COSINE = "cosine"
    EUCLIDEAN = "euclidean"
    DOT_PRODUCT = "dot_product"
    MANHATTAN = "manhattan"


@dataclass
class VectorDocument:
    """A document with vector embedding."""
    id: str
    vector: List[float]
    text: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "vector": self.vector,
            "text": self.text,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
        }


@dataclass
class SearchResult:
    """Result from vector search."""
    document: VectorDocument
    score: float
    distance: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "document": self.document.to_dict(),
            "score": self.score,
            "distance": self.distance,
        }


@dataclass
class VectorIndexConfig:
    """Configuration for vector index."""
    dimensions: int
    index_type: IndexType = IndexType.FLAT
    metric: DistanceMetric = DistanceMetric.COSINE

    # HNSW parameters
    hnsw_m: int = 16           # Max connections per layer
    hnsw_ef_construction: int = 200
    hnsw_ef_search: int = 50

    # IVF parameters
    ivf_nlist: int = 100       # Number of clusters
    ivf_nprobe: int = 10       # Clusters to search


class VectorIndex:
    """
    Vector index for similarity search.

    Supports multiple index types with configurable parameters.
    """

    def __init__(self, config: VectorIndexConfig):
        self.config = config
        self._vectors: Dict[str, np.ndarray] = {}
        self._documents: Dict[str, VectorDocument] = {}

        # For HNSW index
        self._hnsw_graph: Dict[str, Dict[int, List[str]]] = {}  # id -> {layer: [neighbors]}
        self._hnsw_entry_point: Optional[str] = None
        self._hnsw_max_layer: int = 0

    def add(self, document: VectorDocument) -> None:
        """Add a document to the index."""
        vector = np.array(document.vector)

        # Normalize for cosine similarity
        if self.config.metric == DistanceMetric.COSINE:
            norm = np.linalg.norm(vector)
            if norm > 0:
                vector = vector / norm

        self._vectors[document.id] = vector
        self._documents[document.id] = document

        # Update index structure
        if self.config.index_type == IndexType.HNSW:
            self._hnsw_insert(document.id, vector)

    def add_batch(self, documents: List[VectorDocument]) -> None:
        """Add multiple documents to the index."""
        for doc in documents:
            self.add(doc)

    def remove(self, doc_id: str) -> bool:
        """Remove a document from the index."""
        if doc_id in self._vectors:
            del self._vectors[doc_id]
            del self._documents[doc_id]

            if self.config.index_type == IndexType.HNSW and doc_id in self._hnsw_graph:
                del self._hnsw_graph[doc_id]

            return True
        return False

    def search(
        self,
        query_vector: List[float],
        top_k: int = 10,
        filter_fn: Optional[callable] = None
    ) -> List[SearchResult]:
        """Search for similar vectors."""
        query = np.array(query_vector)

        # Normalize for cosine similarity
        if self.config.metric == DistanceMetric.COSINE:
            norm = np.linalg.norm(query)
            if norm > 0:
                query = query / norm

        if self.config.index_type == IndexType.FLAT:
            return self._flat_search(query, top_k, filter_fn)
        elif self.config.index_type == IndexType.HNSW:
            return self._hnsw_search(query, top_k, filter_fn)
        else:
            return self._flat_search(query, top_k, filter_fn)

    def _flat_search(
        self,
        query: np.ndarray,
        top_k: int,
        filter_fn: Optional[callable]
    ) -> List[SearchResult]:
        """Exact brute-force search."""
        results = []

        for doc_id, vector in self._vectors.items():
            doc = self._documents[doc_id]

            # Apply filter
            if filter_fn and not filter_fn(doc):
                continue

            distance = self._compute_distance(query, vector)
            score = self._distance_to_score(distance)

            results.append(SearchResult(
                document=doc,
                score=score,
                distance=distance
            ))

        # Sort by score (descending)
        results.sort(key=lambda x: x.score, reverse=True)

        return results[:top_k]

    def _hnsw_search(
        self,
        query: np.ndarray,
        top_k: int,
        filter_fn: Optional[callable]
    ) -> List[SearchResult]:
        """HNSW approximate nearest neighbor search."""
        if not self._hnsw_entry_point:
            return []

        # Start from entry point
        current = self._hnsw_entry_point

        # Search from top layer down
        for layer in range(self._hnsw_max_layer, -1, -1):
            current = self._hnsw_search_layer(query, current, layer, 1)[0]

        # Get candidates from bottom layer
        ef = max(self.config.hnsw_ef_search, top_k)
        candidates = self._hnsw_search_layer(query, current, 0, ef)

        # Build results
        results = []
        for doc_id in candidates:
            doc = self._documents[doc_id]

            if filter_fn and not filter_fn(doc):
                continue

            distance = self._compute_distance(query, self._vectors[doc_id])
            score = self._distance_to_score(distance)

            results.append(SearchResult(
                document=doc,
                score=score,
                distance=distance
            ))

        results.sort(key=lambda x: x.score, reverse=True)
        return results[:top_k]

    def _hnsw_insert(self, doc_id: str, vector: np.ndarray) -> None:
        """Insert into HNSW index."""
        import random
        import math

        # Determine layer for new node
        ml = 1.0 / math.log(self.config.hnsw_m)
        new_layer = int(-math.log(random.random()) * ml)

        self._hnsw_graph[doc_id] = {l: [] for l in range(new_layer + 1)}

        if not self._hnsw_entry_point:
            self._hnsw_entry_point = doc_id
            self._hnsw_max_layer = new_layer
            return

        # Find entry point
        current = self._hnsw_entry_point

        # Search from top layer
        for layer in range(self._hnsw_max_layer, new_layer, -1):
            current = self._hnsw_search_layer(vector, current, layer, 1)[0]

        # Insert at each layer
        for layer in range(min(new_layer, self._hnsw_max_layer), -1, -1):
            neighbors = self._hnsw_search_layer(
                vector, current, layer,
                self.config.hnsw_ef_construction
            )

            # Select M neighbors
            selected = neighbors[:self.config.hnsw_m]
            self._hnsw_graph[doc_id][layer] = selected

            # Add back-links
            for neighbor in selected:
                if layer in self._hnsw_graph.get(neighbor, {}):
                    self._hnsw_graph[neighbor][layer].append(doc_id)
                    # Prune if too many
                    if len(self._hnsw_graph[neighbor][layer]) > self.config.hnsw_m * 2:
                        self._hnsw_graph[neighbor][layer] = self._hnsw_graph[neighbor][layer][:self.config.hnsw_m]

            if neighbors:
                current = neighbors[0]

        # Update entry point
        if new_layer > self._hnsw_max_layer:
            self._hnsw_entry_point = doc_id
            self._hnsw_max_layer = new_layer

    def _hnsw_search_layer(
        self,
        query: np.ndarray,
        entry_point: str,
        layer: int,
        ef: int
    ) -> List[str]:
        """Search a single HNSW layer."""
        visited = {entry_point}
        candidates = []

        entry_dist = self._compute_distance(query, self._vectors[entry_point])
        heapq.heappush(candidates, (entry_dist, entry_point))

        results = [(-entry_dist, entry_point)]

        while candidates:
            dist, current = heapq.heappop(candidates)

            # Check if we can improve
            if results and dist > -results[0][0]:
                break

            # Explore neighbors
            neighbors = self._hnsw_graph.get(current, {}).get(layer, [])
            for neighbor in neighbors:
                if neighbor in visited:
                    continue

                visited.add(neighbor)
                neighbor_dist = self._compute_distance(query, self._vectors[neighbor])

                if len(results) < ef or neighbor_dist < -results[0][0]:
                    heapq.heappush(candidates, (neighbor_dist, neighbor))
                    heapq.heappush(results, (-neighbor_dist, neighbor))

                    if len(results) > ef:
                        heapq.heappop(results)

        # Return sorted results
        return [doc_id for _, doc_id in sorted(results, reverse=True)]

    def _compute_distance(self, a: np.ndarray, b: np.ndarray) -> float:
        """Compute distance between vectors."""
        if self.config.metric == DistanceMetric.COSINE:
            # For normalized vectors, cosine distance = 1 - dot product
            return 1.0 - float(np.dot(a, b))
        elif self.config.metric == DistanceMetric.EUCLIDEAN:
            return float(np.linalg.norm(a - b))
        elif self.config.metric == DistanceMetric.DOT_PRODUCT:
            return -float(np.dot(a, b))  # Negative for min-heap
        elif self.config.metric == DistanceMetric.MANHATTAN:
            return float(np.sum(np.abs(a - b)))
        else:
            return float(np.linalg.norm(a - b))

    def _distance_to_score(self, distance: float) -> float:
        """Convert distance to similarity score."""
        if self.config.metric == DistanceMetric.COSINE:
            return 1.0 - distance
        elif self.config.metric == DistanceMetric.DOT_PRODUCT:
            return -distance
        else:
            # Inverse distance for other metrics
            return 1.0 / (1.0 + distance)

    def size(self) -> int:
        """Get number of documents in index."""
        return len(self._vectors)

    def get(self, doc_id: str) -> Optional[VectorDocument]:
        """Get document by ID."""
        return self._documents.get(doc_id)


class SimilaritySearch:
    """High-level similarity search interface."""

    def __init__(
        self,
        dimensions: int,
        metric: DistanceMetric = DistanceMetric.COSINE,
        index_type: IndexType = IndexType.HNSW
    ):
        self.config = VectorIndexConfig(
            dimensions=dimensions,
            metric=metric,
            index_type=index_type
        )
        self.index = VectorIndex(self.config)

    async def add(
        self,
        text: str,
        vector: List[float],
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Add a document."""
        doc = VectorDocument(
            id=str(uuid.uuid4()),
            vector=vector,
            text=text,
            metadata=metadata or {}
        )
        self.index.add(doc)
        return doc.id

    async def search(
        self,
        query_vector: List[float],
        top_k: int = 10,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[SearchResult]:
        """Search for similar documents."""
        filter_fn = None
        if filter_metadata:
            filter_fn = lambda doc: all(
                doc.metadata.get(k) == v
                for k, v in filter_metadata.items()
            )

        return self.index.search(query_vector, top_k, filter_fn)

    async def delete(self, doc_id: str) -> bool:
        """Delete a document."""
        return self.index.remove(doc_id)


class VectorStore:
    """
    Multi-collection vector store.

    Features:
    - Multiple collections
    - Metadata filtering
    - Persistence
    """

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path
        self._collections: Dict[str, SimilaritySearch] = {}

    async def create_collection(
        self,
        name: str,
        dimensions: int,
        metric: DistanceMetric = DistanceMetric.COSINE,
        index_type: IndexType = IndexType.HNSW
    ) -> SimilaritySearch:
        """Create a new collection."""
        if name in self._collections:
            raise ValueError(f"Collection already exists: {name}")

        collection = SimilaritySearch(dimensions, metric, index_type)
        self._collections[name] = collection
        return collection

    async def get_collection(self, name: str) -> Optional[SimilaritySearch]:
        """Get a collection by name."""
        return self._collections.get(name)

    async def delete_collection(self, name: str) -> bool:
        """Delete a collection."""
        if name in self._collections:
            del self._collections[name]
            return True
        return False

    async def list_collections(self) -> List[str]:
        """List all collections."""
        return list(self._collections.keys())

    async def add(
        self,
        collection: str,
        text: str,
        vector: List[float],
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Add document to collection."""
        coll = self._collections.get(collection)
        if not coll:
            raise ValueError(f"Collection not found: {collection}")

        return await coll.add(text, vector, metadata)

    async def search(
        self,
        collection: str,
        query_vector: List[float],
        top_k: int = 10,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[SearchResult]:
        """Search in collection."""
        coll = self._collections.get(collection)
        if not coll:
            raise ValueError(f"Collection not found: {collection}")

        return await coll.search(query_vector, top_k, filter_metadata)


# Global vector store
vector_store = VectorStore()
