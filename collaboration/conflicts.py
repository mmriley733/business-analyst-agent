"""
Conflict Resolution
Owner: Dev (Coder Agent)

Handles conflict detection and resolution between agents.
"""

import asyncio
import logging
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from .models import (
    Conflict,
    ConflictType,
    ConflictResolution,
    ResolutionStrategy,
)

logger = logging.getLogger(__name__)


class ConflictResolver:
    """
    Detects and resolves conflicts between agents.

    Features:
    - Detect resource conflicts
    - Detect approach conflicts
    - Multiple resolution strategies
    - Escalation to managers
    """

    def __init__(self):
        self._conflicts: Dict[str, Conflict] = {}
        self._resolutions: Dict[str, ConflictResolution] = {}
        self._handlers: Dict[ConflictType, List[Callable]] = {}
        self._escalation_handlers: Dict[str, Callable] = {}  # role -> handler

        # Default strategies by conflict type
        self._default_strategies: Dict[ConflictType, ResolutionStrategy] = {
            ConflictType.RESOURCE: ResolutionStrategy.PRIORITY,
            ConflictType.PRIORITY: ResolutionStrategy.MANAGER,
            ConflictType.APPROACH: ResolutionStrategy.VOTING,
            ConflictType.DATA: ResolutionStrategy.FIRST_COME,
            ConflictType.RESPONSIBILITY: ResolutionStrategy.MANAGER,
        }

    def register_handler(
        self,
        conflict_type: ConflictType,
        handler: Callable,
    ):
        """Register a handler for a conflict type."""
        if conflict_type not in self._handlers:
            self._handlers[conflict_type] = []
        self._handlers[conflict_type].append(handler)

    def register_escalation_handler(
        self,
        role: str,
        handler: Callable,
    ):
        """Register an escalation handler for a role."""
        self._escalation_handlers[role] = handler

    async def detect_conflict(
        self,
        conflict_type: ConflictType,
        description: str,
        parties: List[str],
        positions: Dict[str, Any],
        session_id: str = None,
        affected_resources: List[str] = None,
        affected_task_id: str = None,
    ) -> Conflict:
        """
        Detect and record a conflict.

        Args:
            conflict_type: Type of conflict
            description: Description of the conflict
            parties: Agent IDs involved
            positions: Each party's position
            session_id: Optional collaboration session ID
            affected_resources: Resources affected by conflict
            affected_task_id: Task affected by conflict

        Returns:
            The recorded conflict
        """
        conflict = Conflict(
            session_id=session_id,
            conflict_type=conflict_type,
            description=description,
            parties=parties,
            positions=positions,
            affected_resources=affected_resources or [],
            affected_task_id=affected_task_id,
        )

        self._conflicts[conflict.id] = conflict

        logger.warning(
            f"Conflict detected: {conflict_type.value} between {parties} - {description}"
        )

        # Notify handlers
        for handler in self._handlers.get(conflict_type, []):
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(conflict)
                else:
                    handler(conflict)
            except Exception as e:
                logger.error(f"Error in conflict handler: {e}")

        return conflict

    async def resolve(
        self,
        conflict_id: str,
        strategy: ResolutionStrategy = None,
        resolver_id: str = "system",
        votes: Dict[str, str] = None,
        decision: str = None,
        merged_solution: Dict[str, Any] = None,
    ) -> ConflictResolution:
        """
        Resolve a conflict.

        Args:
            conflict_id: ID of the conflict to resolve
            strategy: Resolution strategy to use
            resolver_id: ID of the agent/system resolving
            votes: Votes if using voting strategy
            decision: The decision made
            merged_solution: Merged solution if using merge strategy

        Returns:
            The resolution
        """
        conflict = self._conflicts.get(conflict_id)
        if not conflict:
            raise ValueError(f"Conflict not found: {conflict_id}")

        if conflict.resolved:
            raise ValueError("Conflict already resolved")

        # Use default strategy if not specified
        if strategy is None:
            strategy = self._default_strategies.get(
                conflict.conflict_type,
                ResolutionStrategy.VOTING
            )

        # Apply resolution strategy
        resolution = await self._apply_strategy(
            conflict=conflict,
            strategy=strategy,
            resolver_id=resolver_id,
            votes=votes,
            decision=decision,
            merged_solution=merged_solution,
        )

        # Update conflict
        conflict.resolved = True
        conflict.resolved_at = datetime.utcnow()
        conflict.resolution = resolution

        self._resolutions[resolution.id] = resolution

        logger.info(
            f"Conflict {conflict_id} resolved using {strategy.value}: {resolution.decision}"
        )

        return resolution

    async def _apply_strategy(
        self,
        conflict: Conflict,
        strategy: ResolutionStrategy,
        resolver_id: str,
        votes: Dict[str, str] = None,
        decision: str = None,
        merged_solution: Dict[str, Any] = None,
    ) -> ConflictResolution:
        """Apply a resolution strategy."""
        resolution = ConflictResolution(
            conflict_id=conflict.id,
            strategy=strategy,
            resolved_by=resolver_id,
        )

        if strategy == ResolutionStrategy.VOTING:
            resolution = await self._resolve_by_voting(
                conflict, resolution, votes or {}
            )

        elif strategy == ResolutionStrategy.PRIORITY:
            resolution = await self._resolve_by_priority(
                conflict, resolution
            )

        elif strategy == ResolutionStrategy.FIRST_COME:
            resolution = await self._resolve_by_first_come(
                conflict, resolution
            )

        elif strategy == ResolutionStrategy.MANAGER:
            resolution = await self._resolve_by_escalation(
                conflict, resolution, decision
            )

        elif strategy == ResolutionStrategy.MERGE:
            resolution = await self._resolve_by_merge(
                conflict, resolution, merged_solution
            )

        elif strategy == ResolutionStrategy.DEFER:
            resolution.decision = "Decision deferred for later resolution"
            resolution.rationale = "Conflict requires more information"

        # Override with explicit decision if provided
        if decision and strategy != ResolutionStrategy.MANAGER:
            resolution.decision = decision

        return resolution

    async def _resolve_by_voting(
        self,
        conflict: Conflict,
        resolution: ConflictResolution,
        votes: Dict[str, str],
    ) -> ConflictResolution:
        """Resolve by democratic voting."""
        resolution.votes = votes

        # Count votes
        vote_counts: Dict[str, int] = {}
        for agent_id, vote in votes.items():
            vote_counts[vote] = vote_counts.get(vote, 0) + 1

        if not vote_counts:
            resolution.decision = "No votes cast - defaulting to first position"
            resolution.winner = conflict.parties[0] if conflict.parties else None
        else:
            # Find winner
            winner_position = max(vote_counts.keys(), key=lambda k: vote_counts[k])
            resolution.winner = winner_position
            resolution.decision = f"Position '{winner_position}' won with {vote_counts[winner_position]} votes"
            resolution.rationale = f"Democratic resolution based on {len(votes)} votes"

        return resolution

    async def _resolve_by_priority(
        self,
        conflict: Conflict,
        resolution: ConflictResolution,
    ) -> ConflictResolution:
        """Resolve by priority (higher priority wins)."""
        # Get priority from positions
        priorities = {}
        for party, position in conflict.positions.items():
            if isinstance(position, dict):
                priorities[party] = position.get("priority", 0)
            else:
                priorities[party] = 0

        if priorities:
            winner = max(priorities.keys(), key=lambda k: priorities[k])
            resolution.winner = winner
            resolution.decision = f"Agent {winner} wins by priority ({priorities[winner]})"
            resolution.rationale = "Higher priority takes precedence"
        else:
            resolution.decision = "No priority information - first party wins"
            resolution.winner = conflict.parties[0] if conflict.parties else None

        return resolution

    async def _resolve_by_first_come(
        self,
        conflict: Conflict,
        resolution: ConflictResolution,
    ) -> ConflictResolution:
        """Resolve by first-come-first-served."""
        # First party in the list is the winner
        if conflict.parties:
            resolution.winner = conflict.parties[0]
            resolution.decision = f"Agent {conflict.parties[0]} wins by first-come-first-served"
            resolution.rationale = "First to claim the resource/position wins"
        else:
            resolution.decision = "No parties to resolve"

        return resolution

    async def _resolve_by_escalation(
        self,
        conflict: Conflict,
        resolution: ConflictResolution,
        decision: str = None,
    ) -> ConflictResolution:
        """Resolve by escalating to manager."""
        # Find manager handler
        handler = self._escalation_handlers.get("manager")

        if handler:
            try:
                if asyncio.iscoroutinefunction(handler):
                    manager_decision = await handler(conflict)
                else:
                    manager_decision = handler(conflict)

                resolution.decision = manager_decision.get("decision", decision or "Manager decision pending")
                resolution.winner = manager_decision.get("winner")
                resolution.rationale = "Escalated to manager for decision"
            except Exception as e:
                logger.error(f"Error in escalation: {e}")
                resolution.decision = decision or "Manager decision pending"
        else:
            resolution.decision = decision or "Escalated - awaiting manager decision"
            resolution.rationale = "No manager handler registered"

        return resolution

    async def _resolve_by_merge(
        self,
        conflict: Conflict,
        resolution: ConflictResolution,
        merged_solution: Dict[str, Any] = None,
    ) -> ConflictResolution:
        """Resolve by merging approaches."""
        if merged_solution:
            resolution.merged_solution = merged_solution
            resolution.decision = "Merged solution adopted"
            resolution.rationale = "Combined best elements from all positions"
        else:
            # Auto-merge: combine all positions
            merged = {}
            for party, position in conflict.positions.items():
                if isinstance(position, dict):
                    merged.update(position)

            resolution.merged_solution = merged
            resolution.decision = "Auto-merged positions"
            resolution.rationale = "Combined all positions into unified solution"

        return resolution

    def get_conflict(self, conflict_id: str) -> Optional[Conflict]:
        """Get a conflict by ID."""
        return self._conflicts.get(conflict_id)

    def get_unresolved_conflicts(
        self,
        session_id: str = None,
    ) -> List[Conflict]:
        """Get all unresolved conflicts."""
        conflicts = [c for c in self._conflicts.values() if not c.resolved]

        if session_id:
            conflicts = [c for c in conflicts if c.session_id == session_id]

        return conflicts

    def get_resolution(
        self,
        resolution_id: str,
    ) -> Optional[ConflictResolution]:
        """Get a resolution by ID."""
        return self._resolutions.get(resolution_id)

    def get_conflict_stats(self) -> Dict[str, Any]:
        """Get conflict statistics."""
        all_conflicts = list(self._conflicts.values())
        resolved = [c for c in all_conflicts if c.resolved]

        by_type = {}
        for c in all_conflicts:
            by_type[c.conflict_type.value] = by_type.get(c.conflict_type.value, 0) + 1

        by_strategy = {}
        for r in self._resolutions.values():
            by_strategy[r.strategy.value] = by_strategy.get(r.strategy.value, 0) + 1

        return {
            "total_conflicts": len(all_conflicts),
            "resolved": len(resolved),
            "unresolved": len(all_conflicts) - len(resolved),
            "by_type": by_type,
            "by_strategy": by_strategy,
            "resolution_rate": len(resolved) / len(all_conflicts) if all_conflicts else 0,
        }


class ResourceLockManager:
    """
    Manages resource locks to prevent conflicts.

    Proactive conflict prevention through locking.
    """

    def __init__(self):
        self._locks: Dict[str, Dict[str, Any]] = {}  # resource -> lock info
        self._waiting: Dict[str, List[str]] = {}  # resource -> waiting agents

    async def acquire_lock(
        self,
        resource_id: str,
        agent_id: str,
        timeout_seconds: int = 300,
    ) -> bool:
        """
        Acquire a lock on a resource.

        Returns True if lock acquired, False if resource is locked.
        """
        if resource_id in self._locks:
            # Resource is locked
            current_lock = self._locks[resource_id]

            # Check if lock expired
            lock_time = datetime.fromisoformat(current_lock["acquired_at"])
            if (datetime.utcnow() - lock_time).total_seconds() > current_lock["timeout"]:
                # Lock expired, can acquire
                pass
            else:
                # Add to waiting list
                if resource_id not in self._waiting:
                    self._waiting[resource_id] = []
                if agent_id not in self._waiting[resource_id]:
                    self._waiting[resource_id].append(agent_id)
                return False

        # Acquire lock
        self._locks[resource_id] = {
            "agent_id": agent_id,
            "acquired_at": datetime.utcnow().isoformat(),
            "timeout": timeout_seconds,
        }

        logger.debug(f"Lock acquired: {resource_id} by {agent_id}")
        return True

    def release_lock(self, resource_id: str, agent_id: str) -> bool:
        """Release a lock on a resource."""
        if resource_id not in self._locks:
            return False

        if self._locks[resource_id]["agent_id"] != agent_id:
            return False

        del self._locks[resource_id]

        # Notify waiting agents
        if resource_id in self._waiting and self._waiting[resource_id]:
            next_agent = self._waiting[resource_id].pop(0)
            logger.debug(f"Resource {resource_id} available for {next_agent}")

        logger.debug(f"Lock released: {resource_id} by {agent_id}")
        return True

    def is_locked(self, resource_id: str) -> bool:
        """Check if a resource is locked."""
        if resource_id not in self._locks:
            return False

        # Check if lock expired
        lock = self._locks[resource_id]
        lock_time = datetime.fromisoformat(lock["acquired_at"])
        if (datetime.utcnow() - lock_time).total_seconds() > lock["timeout"]:
            del self._locks[resource_id]
            return False

        return True

    def get_lock_holder(self, resource_id: str) -> Optional[str]:
        """Get the agent holding a lock."""
        if self.is_locked(resource_id):
            return self._locks[resource_id]["agent_id"]
        return None
