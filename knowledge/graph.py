"""
Knowledge Graph

Entity-relationship graph for knowledge representation and reasoning.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Set, Tuple
from datetime import datetime
from enum import Enum
from collections import defaultdict
import uuid
import math


class NodeType(Enum):
    """Types of nodes in the knowledge graph."""
    ENTITY = "entity"
    CONCEPT = "concept"
    DOCUMENT = "document"
    PERSON = "person"
    ORGANIZATION = "organization"
    LOCATION = "location"
    EVENT = "event"
    TOPIC = "topic"
    METRIC = "metric"
    PROCESS = "process"
    CUSTOM = "custom"


class RelationType(Enum):
    """Types of relationships between nodes."""
    # Structural
    IS_A = "is_a"
    PART_OF = "part_of"
    HAS_PART = "has_part"
    INSTANCE_OF = "instance_of"

    # Semantic
    RELATED_TO = "related_to"
    SIMILAR_TO = "similar_to"
    OPPOSITE_OF = "opposite_of"

    # Causal
    CAUSES = "causes"
    CAUSED_BY = "caused_by"
    INFLUENCES = "influences"

    # Temporal
    BEFORE = "before"
    AFTER = "after"
    DURING = "during"

    # Association
    MENTIONS = "mentions"
    REFERENCES = "references"
    CONTAINS = "contains"
    BELONGS_TO = "belongs_to"

    # Domain-specific
    WORKS_FOR = "works_for"
    LOCATED_IN = "located_in"
    OWNS = "owns"

    CUSTOM = "custom"


@dataclass
class Node:
    """A node in the knowledge graph."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    node_type: NodeType = NodeType.ENTITY

    # Properties
    properties: Dict[str, Any] = field(default_factory=dict)

    # Embedding for semantic similarity
    embedding: Optional[List[float]] = None

    # Metadata
    source_id: Optional[str] = None  # Source document/chunk
    confidence: float = 1.0
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    # Aliases and labels
    aliases: List[str] = field(default_factory=list)
    labels: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "node_type": self.node_type.value,
            "properties": self.properties,
            "confidence": self.confidence,
            "aliases": self.aliases,
            "labels": self.labels,
        }


@dataclass
class Edge:
    """An edge (relationship) in the knowledge graph."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    source_id: str = ""
    target_id: str = ""
    relation_type: RelationType = RelationType.RELATED_TO

    # Properties
    properties: Dict[str, Any] = field(default_factory=dict)
    weight: float = 1.0

    # Metadata
    confidence: float = 1.0
    bidirectional: bool = False
    created_at: datetime = field(default_factory=datetime.now)

    # Evidence
    evidence_ids: List[str] = field(default_factory=list)  # Source documents

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "source_id": self.source_id,
            "target_id": self.target_id,
            "relation_type": self.relation_type.value,
            "weight": self.weight,
            "confidence": self.confidence,
            "bidirectional": self.bidirectional,
        }


@dataclass
class GraphQuery:
    """A query against the knowledge graph."""
    # Starting nodes
    start_nodes: List[str] = field(default_factory=list)
    start_node_type: Optional[NodeType] = None

    # Traversal
    relation_types: List[RelationType] = field(default_factory=list)
    max_depth: int = 3

    # Filtering
    node_filters: Dict[str, Any] = field(default_factory=dict)
    edge_filters: Dict[str, Any] = field(default_factory=dict)

    # Results
    limit: int = 100
    include_paths: bool = False


@dataclass
class GraphPath:
    """A path through the knowledge graph."""
    nodes: List[Node] = field(default_factory=list)
    edges: List[Edge] = field(default_factory=list)
    total_weight: float = 0.0
    confidence: float = 0.0


@dataclass
class GraphQueryResult:
    """Result of a graph query."""
    nodes: List[Node] = field(default_factory=list)
    edges: List[Edge] = field(default_factory=list)
    paths: List[GraphPath] = field(default_factory=list)

    # Statistics
    total_nodes: int = 0
    total_edges: int = 0
    query_time_ms: float = 0.0


class KnowledgeGraph:
    """
    Knowledge graph for entity-relationship management.

    Features:
    - Node and edge management
    - Graph traversal
    - Path finding
    - Subgraph extraction
    - Graph analytics
    """

    def __init__(self):
        self._nodes: Dict[str, Node] = {}
        self._edges: Dict[str, Edge] = {}

        # Indexes for fast lookup
        self._outgoing: Dict[str, Set[str]] = defaultdict(set)  # node_id -> edge_ids
        self._incoming: Dict[str, Set[str]] = defaultdict(set)  # node_id -> edge_ids
        self._by_type: Dict[NodeType, Set[str]] = defaultdict(set)  # type -> node_ids
        self._by_name: Dict[str, Set[str]] = defaultdict(set)  # name -> node_ids
        self._by_relation: Dict[RelationType, Set[str]] = defaultdict(set)

    # Node operations

    def add_node(self, node: Node) -> Node:
        """Add a node to the graph."""
        self._nodes[node.id] = node
        self._by_type[node.node_type].add(node.id)
        self._by_name[node.name.lower()].add(node.id)

        for alias in node.aliases:
            self._by_name[alias.lower()].add(node.id)

        return node

    def get_node(self, node_id: str) -> Optional[Node]:
        """Get a node by ID."""
        return self._nodes.get(node_id)

    def find_nodes(
        self,
        name: Optional[str] = None,
        node_type: Optional[NodeType] = None,
        labels: Optional[List[str]] = None,
        properties: Optional[Dict[str, Any]] = None
    ) -> List[Node]:
        """Find nodes matching criteria."""
        candidates = set(self._nodes.keys())

        # Filter by name
        if name:
            name_matches = self._by_name.get(name.lower(), set())
            candidates = candidates.intersection(name_matches)

        # Filter by type
        if node_type:
            type_matches = self._by_type.get(node_type, set())
            candidates = candidates.intersection(type_matches)

        result = []
        for node_id in candidates:
            node = self._nodes[node_id]

            # Filter by labels
            if labels:
                if not all(l in node.labels for l in labels):
                    continue

            # Filter by properties
            if properties:
                if not all(node.properties.get(k) == v for k, v in properties.items()):
                    continue

            result.append(node)

        return result

    def update_node(self, node_id: str, updates: Dict[str, Any]) -> Optional[Node]:
        """Update a node's properties."""
        node = self._nodes.get(node_id)
        if not node:
            return None

        for key, value in updates.items():
            if hasattr(node, key):
                setattr(node, key, value)
            else:
                node.properties[key] = value

        node.updated_at = datetime.now()
        return node

    def remove_node(self, node_id: str) -> bool:
        """Remove a node and its edges."""
        if node_id not in self._nodes:
            return False

        # Remove connected edges
        edge_ids = list(self._outgoing[node_id]) + list(self._incoming[node_id])
        for edge_id in edge_ids:
            self.remove_edge(edge_id)

        # Remove from indexes
        node = self._nodes[node_id]
        self._by_type[node.node_type].discard(node_id)
        self._by_name[node.name.lower()].discard(node_id)

        del self._nodes[node_id]
        return True

    # Edge operations

    def add_edge(self, edge: Edge) -> Edge:
        """Add an edge to the graph."""
        self._edges[edge.id] = edge
        self._outgoing[edge.source_id].add(edge.id)
        self._incoming[edge.target_id].add(edge.id)
        self._by_relation[edge.relation_type].add(edge.id)

        # Handle bidirectional edges
        if edge.bidirectional:
            reverse_id = f"{edge.id}_rev"
            reverse_edge = Edge(
                id=reverse_id,
                source_id=edge.target_id,
                target_id=edge.source_id,
                relation_type=edge.relation_type,
                properties=edge.properties,
                weight=edge.weight,
                confidence=edge.confidence,
                bidirectional=False,
            )
            self._edges[reverse_id] = reverse_edge
            self._outgoing[edge.target_id].add(reverse_id)
            self._incoming[edge.source_id].add(reverse_id)
            self._by_relation[edge.relation_type].add(reverse_id)

        return edge

    def get_edge(self, edge_id: str) -> Optional[Edge]:
        """Get an edge by ID."""
        return self._edges.get(edge_id)

    def find_edges(
        self,
        source_id: Optional[str] = None,
        target_id: Optional[str] = None,
        relation_type: Optional[RelationType] = None
    ) -> List[Edge]:
        """Find edges matching criteria."""
        candidates = set(self._edges.keys())

        if source_id:
            candidates = candidates.intersection(self._outgoing.get(source_id, set()))

        if target_id:
            candidates = candidates.intersection(self._incoming.get(target_id, set()))

        if relation_type:
            candidates = candidates.intersection(self._by_relation.get(relation_type, set()))

        return [self._edges[eid] for eid in candidates]

    def remove_edge(self, edge_id: str) -> bool:
        """Remove an edge."""
        if edge_id not in self._edges:
            return False

        edge = self._edges[edge_id]
        self._outgoing[edge.source_id].discard(edge_id)
        self._incoming[edge.target_id].discard(edge_id)
        self._by_relation[edge.relation_type].discard(edge_id)

        del self._edges[edge_id]
        return True

    # Graph traversal

    def get_neighbors(
        self,
        node_id: str,
        direction: str = "both",  # "outgoing", "incoming", "both"
        relation_types: Optional[List[RelationType]] = None
    ) -> List[Tuple[Node, Edge]]:
        """Get neighboring nodes and connecting edges."""
        neighbors = []

        if direction in ("outgoing", "both"):
            for edge_id in self._outgoing.get(node_id, set()):
                edge = self._edges[edge_id]
                if relation_types and edge.relation_type not in relation_types:
                    continue
                neighbor = self._nodes.get(edge.target_id)
                if neighbor:
                    neighbors.append((neighbor, edge))

        if direction in ("incoming", "both"):
            for edge_id in self._incoming.get(node_id, set()):
                edge = self._edges[edge_id]
                if relation_types and edge.relation_type not in relation_types:
                    continue
                neighbor = self._nodes.get(edge.source_id)
                if neighbor:
                    neighbors.append((neighbor, edge))

        return neighbors

    def traverse(
        self,
        start_id: str,
        max_depth: int = 3,
        relation_types: Optional[List[RelationType]] = None,
        node_types: Optional[List[NodeType]] = None
    ) -> GraphQueryResult:
        """Traverse graph from starting node."""
        visited_nodes: Set[str] = set()
        visited_edges: Set[str] = set()
        result_nodes: List[Node] = []
        result_edges: List[Edge] = []

        queue = [(start_id, 0)]
        visited_nodes.add(start_id)

        while queue:
            current_id, depth = queue.pop(0)

            node = self._nodes.get(current_id)
            if node:
                result_nodes.append(node)

            if depth >= max_depth:
                continue

            for neighbor, edge in self.get_neighbors(
                current_id, "outgoing", relation_types
            ):
                # Filter by node type
                if node_types and neighbor.node_type not in node_types:
                    continue

                if edge.id not in visited_edges:
                    result_edges.append(edge)
                    visited_edges.add(edge.id)

                if neighbor.id not in visited_nodes:
                    visited_nodes.add(neighbor.id)
                    queue.append((neighbor.id, depth + 1))

        return GraphQueryResult(
            nodes=result_nodes,
            edges=result_edges,
            total_nodes=len(result_nodes),
            total_edges=len(result_edges),
        )

    def find_path(
        self,
        start_id: str,
        end_id: str,
        max_depth: int = 10,
        relation_types: Optional[List[RelationType]] = None
    ) -> Optional[GraphPath]:
        """Find shortest path between two nodes."""
        if start_id not in self._nodes or end_id not in self._nodes:
            return None

        # BFS for shortest path
        queue = [(start_id, [start_id], [], 0.0)]
        visited = {start_id}

        while queue:
            current_id, path_nodes, path_edges, total_weight = queue.pop(0)

            if current_id == end_id:
                nodes = [self._nodes[nid] for nid in path_nodes]
                edges = path_edges
                confidence = min((e.confidence for e in edges), default=1.0)

                return GraphPath(
                    nodes=nodes,
                    edges=edges,
                    total_weight=total_weight,
                    confidence=confidence,
                )

            if len(path_nodes) > max_depth:
                continue

            for neighbor, edge in self.get_neighbors(
                current_id, "outgoing", relation_types
            ):
                if neighbor.id not in visited:
                    visited.add(neighbor.id)
                    queue.append((
                        neighbor.id,
                        path_nodes + [neighbor.id],
                        path_edges + [edge],
                        total_weight + edge.weight,
                    ))

        return None

    def find_all_paths(
        self,
        start_id: str,
        end_id: str,
        max_depth: int = 5,
        max_paths: int = 10
    ) -> List[GraphPath]:
        """Find all paths between two nodes (up to limit)."""
        paths = []

        def dfs(current_id: str, path_nodes: List[str], path_edges: List[Edge], visited: Set[str]):
            if len(paths) >= max_paths:
                return

            if current_id == end_id:
                nodes = [self._nodes[nid] for nid in path_nodes]
                weight = sum(e.weight for e in path_edges)
                confidence = min((e.confidence for e in path_edges), default=1.0)

                paths.append(GraphPath(
                    nodes=nodes,
                    edges=list(path_edges),
                    total_weight=weight,
                    confidence=confidence,
                ))
                return

            if len(path_nodes) > max_depth:
                return

            for neighbor, edge in self.get_neighbors(current_id, "outgoing"):
                if neighbor.id not in visited:
                    visited.add(neighbor.id)
                    dfs(
                        neighbor.id,
                        path_nodes + [neighbor.id],
                        path_edges + [edge],
                        visited,
                    )
                    visited.remove(neighbor.id)

        if start_id in self._nodes:
            dfs(start_id, [start_id], [], {start_id})

        return paths

    # Subgraph extraction

    def extract_subgraph(
        self,
        center_id: str,
        radius: int = 2
    ) -> 'KnowledgeGraph':
        """Extract a subgraph around a center node."""
        result = self.traverse(center_id, max_depth=radius)

        subgraph = KnowledgeGraph()

        for node in result.nodes:
            subgraph.add_node(node)

        for edge in result.edges:
            if edge.source_id in subgraph._nodes and edge.target_id in subgraph._nodes:
                subgraph.add_edge(edge)

        return subgraph

    def get_connected_components(self) -> List[Set[str]]:
        """Find connected components in the graph."""
        visited: Set[str] = set()
        components: List[Set[str]] = []

        for node_id in self._nodes:
            if node_id in visited:
                continue

            # BFS to find component
            component: Set[str] = set()
            queue = [node_id]

            while queue:
                current = queue.pop(0)
                if current in visited:
                    continue

                visited.add(current)
                component.add(current)

                for neighbor, _ in self.get_neighbors(current, "both"):
                    if neighbor.id not in visited:
                        queue.append(neighbor.id)

            if component:
                components.append(component)

        return components

    # Graph analytics

    def get_node_degree(self, node_id: str) -> Dict[str, int]:
        """Get in-degree and out-degree of a node."""
        return {
            "in_degree": len(self._incoming.get(node_id, set())),
            "out_degree": len(self._outgoing.get(node_id, set())),
            "total_degree": (
                len(self._incoming.get(node_id, set())) +
                len(self._outgoing.get(node_id, set()))
            ),
        }

    def get_central_nodes(
        self,
        limit: int = 10,
        method: str = "degree"  # "degree", "betweenness", "pagerank"
    ) -> List[Tuple[Node, float]]:
        """Get most central nodes."""
        if method == "degree":
            scores = [
                (self._nodes[nid], self.get_node_degree(nid)["total_degree"])
                for nid in self._nodes
            ]
        elif method == "pagerank":
            scores = self._calculate_pagerank()
        else:
            scores = [(self._nodes[nid], 0) for nid in self._nodes]

        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:limit]

    def _calculate_pagerank(
        self,
        damping: float = 0.85,
        iterations: int = 100
    ) -> List[Tuple[Node, float]]:
        """Calculate PageRank for all nodes."""
        n = len(self._nodes)
        if n == 0:
            return []

        # Initialize scores
        scores = {nid: 1.0 / n for nid in self._nodes}

        for _ in range(iterations):
            new_scores = {}

            for node_id in self._nodes:
                rank = (1 - damping) / n

                # Sum contributions from incoming edges
                for edge_id in self._incoming.get(node_id, set()):
                    edge = self._edges[edge_id]
                    source_out_degree = len(self._outgoing.get(edge.source_id, set()))
                    if source_out_degree > 0:
                        rank += damping * scores[edge.source_id] / source_out_degree

                new_scores[node_id] = rank

            scores = new_scores

        return [(self._nodes[nid], score) for nid, score in scores.items()]

    def get_similar_nodes(
        self,
        node_id: str,
        limit: int = 10
    ) -> List[Tuple[Node, float]]:
        """Find similar nodes based on embeddings."""
        node = self._nodes.get(node_id)
        if not node or not node.embedding:
            return []

        similarities = []
        for other_id, other_node in self._nodes.items():
            if other_id == node_id or not other_node.embedding:
                continue

            similarity = self._cosine_similarity(node.embedding, other_node.embedding)
            similarities.append((other_node, similarity))

        similarities.sort(key=lambda x: x[1], reverse=True)
        return similarities[:limit]

    def _cosine_similarity(self, a: List[float], b: List[float]) -> float:
        """Calculate cosine similarity."""
        if len(a) != len(b):
            return 0.0

        dot_product = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(x * x for x in b))

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return dot_product / (norm_a * norm_b)

    # Query interface

    def query(self, query: GraphQuery) -> GraphQueryResult:
        """Execute a graph query."""
        import time
        start_time = time.time()

        result_nodes: List[Node] = []
        result_edges: List[Edge] = []
        result_paths: List[GraphPath] = []

        # Get starting nodes
        start_ids = query.start_nodes
        if not start_ids and query.start_node_type:
            start_ids = list(self._by_type.get(query.start_node_type, set()))

        # Traverse from each starting node
        visited_nodes: Set[str] = set()
        visited_edges: Set[str] = set()

        for start_id in start_ids[:query.limit]:
            result = self.traverse(
                start_id,
                max_depth=query.max_depth,
                relation_types=query.relation_types if query.relation_types else None,
            )

            for node in result.nodes:
                if node.id not in visited_nodes:
                    # Apply node filters
                    if query.node_filters:
                        if not all(
                            node.properties.get(k) == v
                            for k, v in query.node_filters.items()
                        ):
                            continue

                    visited_nodes.add(node.id)
                    result_nodes.append(node)

            for edge in result.edges:
                if edge.id not in visited_edges:
                    # Apply edge filters
                    if query.edge_filters:
                        if not all(
                            edge.properties.get(k) == v
                            for k, v in query.edge_filters.items()
                        ):
                            continue

                    visited_edges.add(edge.id)
                    result_edges.append(edge)

        # Build paths if requested
        if query.include_paths and len(start_ids) >= 2:
            for i in range(len(start_ids) - 1):
                path = self.find_path(start_ids[i], start_ids[i + 1])
                if path:
                    result_paths.append(path)

        query_time = (time.time() - start_time) * 1000

        return GraphQueryResult(
            nodes=result_nodes[:query.limit],
            edges=result_edges,
            paths=result_paths,
            total_nodes=len(result_nodes),
            total_edges=len(result_edges),
            query_time_ms=query_time,
        )

    # Statistics

    def get_statistics(self) -> Dict[str, Any]:
        """Get graph statistics."""
        node_counts = defaultdict(int)
        for nid in self._nodes:
            node = self._nodes[nid]
            node_counts[node.node_type.value] += 1

        edge_counts = defaultdict(int)
        for eid in self._edges:
            edge = self._edges[eid]
            edge_counts[edge.relation_type.value] += 1

        components = self.get_connected_components()

        return {
            "total_nodes": len(self._nodes),
            "total_edges": len(self._edges),
            "node_types": dict(node_counts),
            "relation_types": dict(edge_counts),
            "connected_components": len(components),
            "largest_component_size": max(len(c) for c in components) if components else 0,
        }

    def to_dict(self) -> Dict[str, Any]:
        """Export graph to dictionary."""
        return {
            "nodes": [n.to_dict() for n in self._nodes.values()],
            "edges": [e.to_dict() for e in self._edges.values()],
            "statistics": self.get_statistics(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'KnowledgeGraph':
        """Import graph from dictionary."""
        graph = cls()

        for node_data in data.get("nodes", []):
            node = Node(
                id=node_data["id"],
                name=node_data["name"],
                node_type=NodeType(node_data["node_type"]),
                properties=node_data.get("properties", {}),
                confidence=node_data.get("confidence", 1.0),
                aliases=node_data.get("aliases", []),
                labels=node_data.get("labels", []),
            )
            graph.add_node(node)

        for edge_data in data.get("edges", []):
            edge = Edge(
                id=edge_data["id"],
                source_id=edge_data["source_id"],
                target_id=edge_data["target_id"],
                relation_type=RelationType(edge_data["relation_type"]),
                weight=edge_data.get("weight", 1.0),
                confidence=edge_data.get("confidence", 1.0),
                bidirectional=edge_data.get("bidirectional", False),
            )
            graph.add_edge(edge)

        return graph


# Global knowledge graph
knowledge_graph = KnowledgeGraph()
