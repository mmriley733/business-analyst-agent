"""
Agent Memory
Owner: Dev (Coder Agent)

Long-term memory with vector search for agents.
"""

import hashlib
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
import uuid

logger = logging.getLogger(__name__)


class MemoryType(str, Enum):
    """Types of memory."""
    EPISODIC = "episodic"  # Specific events/interactions
    SEMANTIC = "semantic"  # Facts and knowledge
    PROCEDURAL = "procedural"  # How to do things
    WORKING = "working"  # Current context


class MemoryImportance(str, Enum):
    """Memory importance levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class MemoryEntry:
    """A single memory entry."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # Content
    content: str = ""
    summary: str = ""
    memory_type: MemoryType = MemoryType.EPISODIC

    # Context
    agent_id: str = ""
    session_id: str = ""
    conversation_id: str = ""

    # Embedding
    embedding: Optional[List[float]] = None
    embedding_model: str = ""

    # Importance and relevance
    importance: MemoryImportance = MemoryImportance.MEDIUM
    importance_score: float = 0.5
    access_count: int = 0
    last_accessed_at: Optional[datetime] = None

    # Associations
    related_memory_ids: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None

    def record_access(self):
        """Record memory access."""
        self.access_count += 1
        self.last_accessed_at = datetime.utcnow()

    def is_expired(self) -> bool:
        """Check if memory has expired."""
        if self.expires_at:
            return datetime.utcnow() > self.expires_at
        return False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "content": self.content,
            "summary": self.summary,
            "memory_type": self.memory_type.value,
            "importance": self.importance.value,
            "access_count": self.access_count,
            "created_at": self.created_at.isoformat(),
            "tags": self.tags,
        }


@dataclass
class MemorySearchResult:
    """Result from memory search."""
    memory: MemoryEntry
    relevance_score: float = 0.0
    recency_score: float = 0.0
    importance_score: float = 0.0
    combined_score: float = 0.0


class EpisodicMemory:
    """
    Episodic memory - specific events and interactions.

    Stores conversation history and events.
    """

    def __init__(self, agent_id: str):
        self.agent_id = agent_id
        self._memories: Dict[str, MemoryEntry] = {}
        self._session_memories: Dict[str, List[str]] = {}  # session_id -> memory_ids

    def store(
        self,
        content: str,
        session_id: str = "",
        importance: MemoryImportance = MemoryImportance.MEDIUM,
        metadata: Dict[str, Any] = None,
    ) -> MemoryEntry:
        """Store an episodic memory."""
        memory = MemoryEntry(
            content=content,
            memory_type=MemoryType.EPISODIC,
            agent_id=self.agent_id,
            session_id=session_id,
            importance=importance,
            metadata=metadata or {},
        )

        self._memories[memory.id] = memory

        if session_id:
            if session_id not in self._session_memories:
                self._session_memories[session_id] = []
            self._session_memories[session_id].append(memory.id)

        return memory

    def get_session_memories(
        self,
        session_id: str,
        limit: int = 100,
    ) -> List[MemoryEntry]:
        """Get memories for a session."""
        memory_ids = self._session_memories.get(session_id, [])
        memories = [
            self._memories[mid] for mid in memory_ids
            if mid in self._memories
        ]
        return memories[-limit:]

    def get_recent(self, limit: int = 10) -> List[MemoryEntry]:
        """Get most recent memories."""
        memories = sorted(
            self._memories.values(),
            key=lambda m: m.created_at,
            reverse=True
        )
        return memories[:limit]


class SemanticMemory:
    """
    Semantic memory - facts and knowledge.

    Stores learned facts with vector search.
    """

    def __init__(self, agent_id: str):
        self.agent_id = agent_id
        self._memories: Dict[str, MemoryEntry] = {}
        self._embeddings: Dict[str, List[float]] = {}

    def store(
        self,
        content: str,
        summary: str = "",
        tags: List[str] = None,
        embedding: List[float] = None,
    ) -> MemoryEntry:
        """Store a semantic memory."""
        memory = MemoryEntry(
            content=content,
            summary=summary or content[:100],
            memory_type=MemoryType.SEMANTIC,
            agent_id=self.agent_id,
            tags=tags or [],
            embedding=embedding,
        )

        self._memories[memory.id] = memory
        if embedding:
            self._embeddings[memory.id] = embedding

        return memory

    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        tags: List[str] = None,
    ) -> List[MemorySearchResult]:
        """Search memories by similarity."""
        results = []

        for memory_id, embedding in self._embeddings.items():
            memory = self._memories.get(memory_id)
            if not memory:
                continue

            # Filter by tags if specified
            if tags and not any(t in memory.tags for t in tags):
                continue

            # Calculate cosine similarity
            similarity = self._cosine_similarity(query_embedding, embedding)

            results.append(MemorySearchResult(
                memory=memory,
                relevance_score=similarity,
                combined_score=similarity,
            ))

        # Sort by score and return top_k
        results.sort(key=lambda r: r.combined_score, reverse=True)

        for result in results[:top_k]:
            result.memory.record_access()

        return results[:top_k]

    def _cosine_similarity(self, a: List[float], b: List[float]) -> float:
        """Calculate cosine similarity."""
        if len(a) != len(b):
            return 0.0

        import math
        dot_product = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(x * x for x in b))

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return dot_product / (norm_a * norm_b)

    def get_by_tags(self, tags: List[str]) -> List[MemoryEntry]:
        """Get memories by tags."""
        return [
            m for m in self._memories.values()
            if any(t in m.tags for t in tags)
        ]


class LongTermMemory:
    """
    Long-term memory system combining episodic and semantic memory.

    Features:
    - Automatic importance scoring
    - Memory consolidation
    - Decay and forgetting
    - Association building
    """

    def __init__(self, agent_id: str):
        self.agent_id = agent_id
        self.episodic = EpisodicMemory(agent_id)
        self.semantic = SemanticMemory(agent_id)

        self._all_memories: Dict[str, MemoryEntry] = {}
        self._associations: Dict[str, List[Tuple[str, float]]] = {}  # memory_id -> [(related_id, strength)]

        # Configuration
        self.decay_rate = 0.1  # How fast memories fade
        self.consolidation_threshold = 3  # Accesses before consolidation

    def store(
        self,
        content: str,
        memory_type: MemoryType = MemoryType.EPISODIC,
        session_id: str = "",
        importance: MemoryImportance = MemoryImportance.MEDIUM,
        tags: List[str] = None,
        embedding: List[float] = None,
        metadata: Dict[str, Any] = None,
    ) -> MemoryEntry:
        """Store a memory."""
        if memory_type == MemoryType.EPISODIC:
            memory = self.episodic.store(
                content=content,
                session_id=session_id,
                importance=importance,
                metadata=metadata,
            )
        else:
            memory = self.semantic.store(
                content=content,
                tags=tags or [],
                embedding=embedding,
            )

        memory.importance = importance
        memory.importance_score = self._calculate_importance(memory)
        memory.tags = tags or []

        self._all_memories[memory.id] = memory

        # Find and store associations
        self._build_associations(memory)

        logger.debug(f"Stored {memory_type.value} memory: {memory.id}")
        return memory

    def recall(
        self,
        query: str = None,
        query_embedding: List[float] = None,
        memory_type: MemoryType = None,
        top_k: int = 5,
        min_importance: float = 0.0,
    ) -> List[MemorySearchResult]:
        """Recall relevant memories."""
        results = []

        if query_embedding:
            # Vector search for semantic memories
            semantic_results = self.semantic.search(
                query_embedding=query_embedding,
                top_k=top_k * 2,  # Get more for filtering
            )
            results.extend(semantic_results)

        # Add recent episodic memories
        if memory_type in [None, MemoryType.EPISODIC]:
            recent = self.episodic.get_recent(limit=top_k)
            for memory in recent:
                recency = self._calculate_recency_score(memory)
                results.append(MemorySearchResult(
                    memory=memory,
                    recency_score=recency,
                    importance_score=memory.importance_score,
                    combined_score=(recency + memory.importance_score) / 2,
                ))

        # Filter by importance
        results = [r for r in results if r.memory.importance_score >= min_importance]

        # Filter by type if specified
        if memory_type:
            results = [r for r in results if r.memory.memory_type == memory_type]

        # Calculate combined scores
        for result in results:
            result.combined_score = (
                result.relevance_score * 0.5 +
                result.recency_score * 0.3 +
                result.importance_score * 0.2
            )

        # Sort and return
        results.sort(key=lambda r: r.combined_score, reverse=True)
        return results[:top_k]

    def _calculate_importance(self, memory: MemoryEntry) -> float:
        """Calculate importance score."""
        base_scores = {
            MemoryImportance.LOW: 0.25,
            MemoryImportance.MEDIUM: 0.5,
            MemoryImportance.HIGH: 0.75,
            MemoryImportance.CRITICAL: 1.0,
        }
        return base_scores.get(memory.importance, 0.5)

    def _calculate_recency_score(self, memory: MemoryEntry) -> float:
        """Calculate recency score (exponential decay)."""
        age = (datetime.utcnow() - memory.created_at).total_seconds()
        age_hours = age / 3600

        # Exponential decay with half-life of 24 hours
        import math
        return math.exp(-self.decay_rate * age_hours / 24)

    def _build_associations(self, memory: MemoryEntry):
        """Build associations with existing memories."""
        self._associations[memory.id] = []

        # Simple association: same tags
        for other_id, other in self._all_memories.items():
            if other_id == memory.id:
                continue

            shared_tags = set(memory.tags) & set(other.tags)
            if shared_tags:
                strength = len(shared_tags) / max(len(memory.tags), 1)
                self._associations[memory.id].append((other_id, strength))

                # Bidirectional association
                if other_id not in self._associations:
                    self._associations[other_id] = []
                self._associations[other_id].append((memory.id, strength))

    def get_associated(
        self,
        memory_id: str,
        min_strength: float = 0.3,
    ) -> List[MemoryEntry]:
        """Get associated memories."""
        associations = self._associations.get(memory_id, [])

        associated = []
        for related_id, strength in associations:
            if strength >= min_strength and related_id in self._all_memories:
                associated.append(self._all_memories[related_id])

        return associated

    def consolidate(self):
        """Consolidate memories - move frequently accessed to semantic."""
        for memory in list(self._all_memories.values()):
            if (memory.memory_type == MemoryType.EPISODIC and
                memory.access_count >= self.consolidation_threshold):

                # Create semantic memory from episodic
                self.semantic.store(
                    content=memory.content,
                    summary=f"Consolidated from episodic: {memory.summary}",
                    tags=memory.tags,
                )
                logger.info(f"Consolidated memory {memory.id}")

    def forget(self, older_than_days: int = 30, min_importance: float = 0.3):
        """Forget old, low-importance memories."""
        cutoff = datetime.utcnow() - timedelta(days=older_than_days)

        to_forget = []
        for memory_id, memory in self._all_memories.items():
            if (memory.created_at < cutoff and
                memory.importance_score < min_importance and
                memory.access_count < self.consolidation_threshold):
                to_forget.append(memory_id)

        for memory_id in to_forget:
            del self._all_memories[memory_id]
            if memory_id in self._associations:
                del self._associations[memory_id]

        logger.info(f"Forgot {len(to_forget)} memories")
        return len(to_forget)

    def get_stats(self) -> Dict[str, Any]:
        """Get memory statistics."""
        memories = list(self._all_memories.values())

        by_type = {}
        for memory in memories:
            t = memory.memory_type.value
            by_type[t] = by_type.get(t, 0) + 1

        return {
            "total_memories": len(memories),
            "by_type": by_type,
            "total_associations": sum(len(a) for a in self._associations.values()),
            "avg_importance": sum(m.importance_score for m in memories) / len(memories) if memories else 0,
        }


class AgentMemory:
    """
    Complete agent memory system.

    Provides unified interface to all memory types.
    """

    def __init__(self, agent_id: str):
        self.agent_id = agent_id
        self.long_term = LongTermMemory(agent_id)

        # Working memory (current context)
        self._working_memory: List[MemoryEntry] = []
        self._working_memory_limit = 10

    def remember(
        self,
        content: str,
        memory_type: MemoryType = MemoryType.EPISODIC,
        **kwargs,
    ) -> MemoryEntry:
        """Remember something."""
        return self.long_term.store(
            content=content,
            memory_type=memory_type,
            **kwargs,
        )

    def recall(
        self,
        query: str = None,
        query_embedding: List[float] = None,
        **kwargs,
    ) -> List[MemorySearchResult]:
        """Recall relevant memories."""
        return self.long_term.recall(
            query=query,
            query_embedding=query_embedding,
            **kwargs,
        )

    def add_to_working_memory(self, content: str) -> MemoryEntry:
        """Add to working memory (current context)."""
        memory = MemoryEntry(
            content=content,
            memory_type=MemoryType.WORKING,
            agent_id=self.agent_id,
        )

        self._working_memory.append(memory)

        # Limit working memory size
        if len(self._working_memory) > self._working_memory_limit:
            # Move oldest to long-term
            oldest = self._working_memory.pop(0)
            self.long_term.store(
                content=oldest.content,
                memory_type=MemoryType.EPISODIC,
            )

        return memory

    def get_working_memory(self) -> List[MemoryEntry]:
        """Get current working memory."""
        return self._working_memory.copy()

    def clear_working_memory(self):
        """Clear working memory, moving to long-term."""
        for memory in self._working_memory:
            self.long_term.store(
                content=memory.content,
                memory_type=MemoryType.EPISODIC,
            )
        self._working_memory.clear()

    def get_context(
        self,
        query_embedding: List[float] = None,
        include_working: bool = True,
        max_items: int = 10,
    ) -> str:
        """Get formatted memory context for prompt."""
        context_parts = []

        # Working memory
        if include_working and self._working_memory:
            context_parts.append("## Current Context")
            for memory in self._working_memory[-5:]:
                context_parts.append(f"- {memory.content}")

        # Relevant long-term memories
        if query_embedding:
            results = self.long_term.recall(
                query_embedding=query_embedding,
                top_k=max_items,
            )

            if results:
                context_parts.append("\n## Relevant Memories")
                for result in results:
                    context_parts.append(f"- {result.memory.content}")

        return "\n".join(context_parts)

    def get_stats(self) -> Dict[str, Any]:
        """Get memory statistics."""
        return {
            "working_memory_size": len(self._working_memory),
            "long_term": self.long_term.get_stats(),
        }
