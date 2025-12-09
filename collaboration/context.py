"""
Context Management
Owner: Dev (Coder Agent)

Manages shared context and memory between collaborating agents.
"""

import asyncio
import logging
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional
import copy
import json

from .models import SharedContext

logger = logging.getLogger(__name__)


class ContextManager:
    """
    Manages shared context between collaborating agents.

    Features:
    - Create and manage shared contexts
    - Access control for read/write
    - Version control and history
    - Conflict detection
    """

    def __init__(self):
        self._contexts: Dict[str, SharedContext] = {}
        self._by_session: Dict[str, List[str]] = {}  # session_id -> context_ids
        self._subscribers: Dict[str, List[Callable]] = {}  # context_id -> callbacks

    def create_context(
        self,
        session_id: str,
        owner_id: str,
        initial_data: Dict[str, Any] = None,
        participants: List[str] = None,
    ) -> SharedContext:
        """
        Create a new shared context for a collaboration session.

        Args:
            session_id: ID of the collaboration session
            owner_id: ID of the agent creating the context
            initial_data: Initial data to populate
            participants: List of agent IDs to grant access

        Returns:
            The created shared context
        """
        context = SharedContext(
            session_id=session_id,
            owner_id=owner_id,
            data=initial_data or {},
            read_access=[owner_id],
            write_access=[owner_id],
        )

        # Grant access to participants
        if participants:
            for participant in participants:
                context.grant_access(participant, "write")

        self._contexts[context.id] = context

        if session_id not in self._by_session:
            self._by_session[session_id] = []
        self._by_session[session_id].append(context.id)

        logger.info(f"Created shared context {context.id} for session {session_id}")
        return context

    def get_context(
        self,
        context_id: str,
        requester_id: str,
    ) -> Optional[SharedContext]:
        """Get a shared context if the requester has access."""
        context = self._contexts.get(context_id)
        if not context:
            return None

        if requester_id not in context.read_access:
            raise PermissionError(f"Agent {requester_id} does not have read access")

        return context

    def get_session_contexts(self, session_id: str) -> List[SharedContext]:
        """Get all contexts for a session."""
        context_ids = self._by_session.get(session_id, [])
        return [self._contexts[cid] for cid in context_ids if cid in self._contexts]

    async def update(
        self,
        context_id: str,
        key: str,
        value: Any,
        updater_id: str,
    ) -> SharedContext:
        """
        Update a value in the shared context.

        Args:
            context_id: ID of the context
            key: Key to update
            value: New value
            updater_id: ID of the agent making the update

        Returns:
            The updated context
        """
        context = self._contexts.get(context_id)
        if not context:
            raise ValueError(f"Context not found: {context_id}")

        # Check for conflicts
        conflict = await self._check_conflict(context, key, value, updater_id)
        if conflict:
            logger.warning(f"Conflict detected for key {key} in context {context_id}")
            # Could implement conflict resolution here

        context.update(key, value, updater_id)

        # Notify subscribers
        await self._notify_subscribers(context_id, key, value, updater_id)

        logger.debug(f"Context {context_id} updated: {key} by {updater_id}")
        return context

    async def _check_conflict(
        self,
        context: SharedContext,
        key: str,
        new_value: Any,
        updater_id: str,
    ) -> bool:
        """Check for potential conflicts on update."""
        # Check if another agent recently updated the same key
        recent_updates = [
            h for h in context.history[-10:]
            if h["key"] == key and h["updated_by"] != updater_id
        ]

        if recent_updates:
            # Recent update by another agent
            last_update = recent_updates[-1]
            # Check if update was within last 5 seconds (potential race condition)
            update_time = datetime.fromisoformat(last_update["timestamp"])
            if (datetime.utcnow() - update_time).total_seconds() < 5:
                return True

        return False

    async def _notify_subscribers(
        self,
        context_id: str,
        key: str,
        value: Any,
        updater_id: str,
    ):
        """Notify subscribers of context update."""
        callbacks = self._subscribers.get(context_id, [])
        for callback in callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(context_id, key, value, updater_id)
                else:
                    callback(context_id, key, value, updater_id)
            except Exception as e:
                logger.error(f"Error notifying subscriber: {e}")

    def subscribe(self, context_id: str, callback: Callable):
        """Subscribe to context updates."""
        if context_id not in self._subscribers:
            self._subscribers[context_id] = []
        self._subscribers[context_id].append(callback)

    def unsubscribe(self, context_id: str, callback: Callable):
        """Unsubscribe from context updates."""
        if context_id in self._subscribers:
            if callback in self._subscribers[context_id]:
                self._subscribers[context_id].remove(callback)

    def get_value(
        self,
        context_id: str,
        key: str,
        requester_id: str,
    ) -> Any:
        """Get a value from the shared context."""
        context = self._contexts.get(context_id)
        if not context:
            raise ValueError(f"Context not found: {context_id}")

        return context.get(key, requester_id)

    def add_artifact(
        self,
        context_id: str,
        artifact_name: str,
        artifact_data: Any,
        creator_id: str,
    ) -> SharedContext:
        """Add an artifact to the shared context."""
        context = self._contexts.get(context_id)
        if not context:
            raise ValueError(f"Context not found: {context_id}")

        if creator_id not in context.write_access:
            raise PermissionError(f"Agent {creator_id} does not have write access")

        context.artifacts[artifact_name] = {
            "data": artifact_data,
            "created_by": creator_id,
            "created_at": datetime.utcnow().isoformat(),
        }
        context.updated_at = datetime.utcnow()

        logger.info(f"Artifact {artifact_name} added to context {context_id}")
        return context

    def grant_access(
        self,
        context_id: str,
        agent_id: str,
        access_type: str,
        grantor_id: str,
    ):
        """Grant access to an agent (must be done by owner or admin)."""
        context = self._contexts.get(context_id)
        if not context:
            raise ValueError(f"Context not found: {context_id}")

        if grantor_id != context.owner_id:
            raise PermissionError("Only the owner can grant access")

        context.grant_access(agent_id, access_type)
        logger.info(f"Granted {access_type} access to {agent_id} for context {context_id}")

    def get_history(
        self,
        context_id: str,
        requester_id: str,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Get update history for a context."""
        context = self._contexts.get(context_id)
        if not context:
            raise ValueError(f"Context not found: {context_id}")

        if requester_id not in context.read_access:
            raise PermissionError(f"Agent {requester_id} does not have read access")

        return context.history[-limit:]

    def snapshot(self, context_id: str, requester_id: str) -> Dict[str, Any]:
        """Get a snapshot of the current context state."""
        context = self._contexts.get(context_id)
        if not context:
            raise ValueError(f"Context not found: {context_id}")

        if requester_id not in context.read_access:
            raise PermissionError(f"Agent {requester_id} does not have read access")

        return {
            "context_id": context.id,
            "version": context.version,
            "data": copy.deepcopy(context.data),
            "artifacts": list(context.artifacts.keys()),
            "snapshot_at": datetime.utcnow().isoformat(),
        }

    def merge_contexts(
        self,
        source_id: str,
        target_id: str,
        requester_id: str,
    ) -> SharedContext:
        """Merge one context into another."""
        source = self._contexts.get(source_id)
        target = self._contexts.get(target_id)

        if not source or not target:
            raise ValueError("Source or target context not found")

        if requester_id not in source.read_access:
            raise PermissionError("No read access to source context")

        if requester_id not in target.write_access:
            raise PermissionError("No write access to target context")

        # Merge data
        for key, value in source.data.items():
            if key not in target.data:
                target.update(key, value, requester_id)
            # If key exists, keep target's value (could implement merge strategy)

        # Merge artifacts
        for name, artifact in source.artifacts.items():
            if name not in target.artifacts:
                target.artifacts[name] = artifact

        logger.info(f"Merged context {source_id} into {target_id}")
        return target


class MemoryStore:
    """
    Long-term memory store for agent collaboration.

    Persists important context and learnings.
    """

    def __init__(self):
        self._memories: Dict[str, List[Dict[str, Any]]] = {}  # agent_id -> memories
        self._shared_memories: Dict[str, Dict[str, Any]] = {}  # topic -> memory

    def store_memory(
        self,
        agent_id: str,
        memory_type: str,
        content: Any,
        metadata: Dict[str, Any] = None,
    ) -> str:
        """Store a memory for an agent."""
        memory_id = f"mem-{len(self._memories.get(agent_id, [])) + 1}"

        memory = {
            "id": memory_id,
            "type": memory_type,
            "content": content,
            "metadata": metadata or {},
            "created_at": datetime.utcnow().isoformat(),
        }

        if agent_id not in self._memories:
            self._memories[agent_id] = []
        self._memories[agent_id].append(memory)

        return memory_id

    def recall(
        self,
        agent_id: str,
        memory_type: str = None,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Recall memories for an agent."""
        memories = self._memories.get(agent_id, [])

        if memory_type:
            memories = [m for m in memories if m["type"] == memory_type]

        return memories[-limit:]

    def store_shared_memory(
        self,
        topic: str,
        content: Any,
        contributors: List[str],
    ):
        """Store a shared memory accessible to multiple agents."""
        self._shared_memories[topic] = {
            "content": content,
            "contributors": contributors,
            "created_at": datetime.utcnow().isoformat(),
        }

    def recall_shared(self, topic: str) -> Optional[Dict[str, Any]]:
        """Recall a shared memory by topic."""
        return self._shared_memories.get(topic)

    def search_memories(
        self,
        agent_id: str,
        query: str,
        limit: int = 5,
    ) -> List[Dict[str, Any]]:
        """Search memories by content (simple text matching)."""
        memories = self._memories.get(agent_id, [])
        query_lower = query.lower()

        matches = []
        for memory in memories:
            content_str = json.dumps(memory["content"]).lower()
            if query_lower in content_str:
                matches.append(memory)

        return matches[:limit]
