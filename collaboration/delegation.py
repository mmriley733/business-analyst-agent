"""
Task Delegation
Owner: Dev (Coder Agent)

Handles agent-to-agent task delegation.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, List, Optional

from .models import DelegatedTask, DelegationStatus

logger = logging.getLogger(__name__)


class TaskDelegator:
    """
    Manages task delegation between agents.

    Features:
    - Delegate tasks with context
    - Track delegation chain
    - Handle acceptance/rejection
    - Monitor progress
    """

    def __init__(self):
        self._delegations: Dict[str, DelegatedTask] = {}
        self._by_delegator: Dict[str, List[str]] = {}  # delegator_id -> task_ids
        self._by_delegatee: Dict[str, List[str]] = {}  # delegatee_id -> task_ids
        self._handlers: Dict[str, Callable] = {}  # delegatee_id -> handler

        # Delegation limits
        self.max_delegation_depth = 3  # Prevent infinite delegation chains
        self.default_timeout_minutes = 60

    def register_handler(self, agent_id: str, handler: Callable):
        """Register a handler for receiving delegated tasks."""
        self._handlers[agent_id] = handler

    async def delegate(
        self,
        delegator_id: str,
        delegatee_id: str,
        title: str,
        description: str,
        priority: str = "medium",
        context: Dict[str, Any] = None,
        constraints: Dict[str, Any] = None,
        required_capabilities: List[str] = None,
        deadline: datetime = None,
        original_task_id: str = None,
    ) -> DelegatedTask:
        """
        Delegate a task to another agent.

        Args:
            delegator_id: ID of the delegating agent
            delegatee_id: ID of the agent receiving the task
            title: Task title
            description: Task description
            priority: Task priority (low, medium, high)
            context: Contextual information for the task
            constraints: Constraints on how the task should be done
            required_capabilities: Capabilities needed to complete the task
            deadline: Optional deadline for completion
            original_task_id: ID of the original task if this is a sub-delegation

        Returns:
            The delegated task object
        """
        # Check delegation depth
        chain = self._get_delegation_chain(original_task_id)
        if len(chain) >= self.max_delegation_depth:
            raise ValueError(
                f"Maximum delegation depth ({self.max_delegation_depth}) reached"
            )

        task = DelegatedTask(
            original_task_id=original_task_id,
            delegator_id=delegator_id,
            delegatee_id=delegatee_id,
            delegation_chain=chain + [delegator_id],
            title=title,
            description=description,
            priority=priority,
            required_capabilities=required_capabilities or [],
            context=context or {},
            constraints=constraints or {},
            deadline=deadline or (datetime.utcnow() + timedelta(minutes=self.default_timeout_minutes)),
        )

        # Store delegation
        self._delegations[task.id] = task

        if delegator_id not in self._by_delegator:
            self._by_delegator[delegator_id] = []
        self._by_delegator[delegator_id].append(task.id)

        if delegatee_id not in self._by_delegatee:
            self._by_delegatee[delegatee_id] = []
        self._by_delegatee[delegatee_id].append(task.id)

        # Notify delegatee
        await self._notify_delegatee(task)

        logger.info(
            f"Task delegated: {task.id} from {delegator_id} to {delegatee_id}"
        )

        return task

    def _get_delegation_chain(self, task_id: str) -> List[str]:
        """Get the delegation chain for a task."""
        if not task_id:
            return []

        task = self._delegations.get(task_id)
        if not task:
            return []

        return list(task.delegation_chain)

    async def _notify_delegatee(self, task: DelegatedTask):
        """Notify the delegatee of a new task."""
        handler = self._handlers.get(task.delegatee_id)
        if handler:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(task)
                else:
                    handler(task)
            except Exception as e:
                logger.error(f"Error notifying delegatee: {e}")

    async def accept(self, task_id: str, delegatee_id: str) -> DelegatedTask:
        """Accept a delegated task."""
        task = self._delegations.get(task_id)
        if not task:
            raise ValueError(f"Task not found: {task_id}")

        if task.delegatee_id != delegatee_id:
            raise ValueError("Only the delegatee can accept this task")

        if task.status != DelegationStatus.PENDING:
            raise ValueError(f"Task is not pending: {task.status}")

        task.accept()
        logger.info(f"Task accepted: {task_id} by {delegatee_id}")
        return task

    async def reject(
        self,
        task_id: str,
        delegatee_id: str,
        reason: str,
    ) -> DelegatedTask:
        """Reject a delegated task."""
        task = self._delegations.get(task_id)
        if not task:
            raise ValueError(f"Task not found: {task_id}")

        if task.delegatee_id != delegatee_id:
            raise ValueError("Only the delegatee can reject this task")

        task.reject(reason)
        logger.info(f"Task rejected: {task_id} by {delegatee_id} - {reason}")
        return task

    async def start_work(self, task_id: str, delegatee_id: str) -> DelegatedTask:
        """Mark a task as in progress."""
        task = self._delegations.get(task_id)
        if not task:
            raise ValueError(f"Task not found: {task_id}")

        if task.delegatee_id != delegatee_id:
            raise ValueError("Only the delegatee can work on this task")

        if task.status != DelegationStatus.ACCEPTED:
            raise ValueError("Task must be accepted before starting work")

        task.start()
        logger.info(f"Task started: {task_id} by {delegatee_id}")
        return task

    async def complete(
        self,
        task_id: str,
        delegatee_id: str,
        result: Any,
    ) -> DelegatedTask:
        """Complete a delegated task with result."""
        task = self._delegations.get(task_id)
        if not task:
            raise ValueError(f"Task not found: {task_id}")

        if task.delegatee_id != delegatee_id:
            raise ValueError("Only the delegatee can complete this task")

        if task.status != DelegationStatus.IN_PROGRESS:
            raise ValueError("Task must be in progress to complete")

        task.complete(result)
        logger.info(f"Task completed: {task_id} by {delegatee_id}")

        # Notify delegator of completion
        await self._notify_completion(task)

        return task

    async def _notify_completion(self, task: DelegatedTask):
        """Notify the delegator of task completion."""
        handler = self._handlers.get(task.delegator_id)
        if handler:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(task)
                else:
                    handler(task)
            except Exception as e:
                logger.error(f"Error notifying delegator: {e}")

    async def return_task(
        self,
        task_id: str,
        delegatee_id: str,
        reason: str,
    ) -> DelegatedTask:
        """Return a task to the delegator (e.g., blocked or out of scope)."""
        task = self._delegations.get(task_id)
        if not task:
            raise ValueError(f"Task not found: {task_id}")

        if task.delegatee_id != delegatee_id:
            raise ValueError("Only the delegatee can return this task")

        task.return_to_delegator(reason)
        logger.info(f"Task returned: {task_id} by {delegatee_id} - {reason}")
        return task

    def get_task(self, task_id: str) -> Optional[DelegatedTask]:
        """Get a delegated task by ID."""
        return self._delegations.get(task_id)

    def get_delegated_by(
        self,
        delegator_id: str,
        status: DelegationStatus = None,
    ) -> List[DelegatedTask]:
        """Get tasks delegated by an agent."""
        task_ids = self._by_delegator.get(delegator_id, [])
        tasks = [self._delegations[tid] for tid in task_ids if tid in self._delegations]

        if status:
            tasks = [t for t in tasks if t.status == status]

        return tasks

    def get_delegated_to(
        self,
        delegatee_id: str,
        status: DelegationStatus = None,
    ) -> List[DelegatedTask]:
        """Get tasks delegated to an agent."""
        task_ids = self._by_delegatee.get(delegatee_id, [])
        tasks = [self._delegations[tid] for tid in task_ids if tid in self._delegations]

        if status:
            tasks = [t for t in tasks if t.status == status]

        return tasks

    def get_pending_delegations(self, agent_id: str) -> List[DelegatedTask]:
        """Get pending delegations for an agent."""
        return self.get_delegated_to(agent_id, DelegationStatus.PENDING)

    def get_active_delegations(self, agent_id: str) -> List[DelegatedTask]:
        """Get active (accepted or in-progress) delegations for an agent."""
        all_tasks = self.get_delegated_to(agent_id)
        return [
            t for t in all_tasks
            if t.status in [DelegationStatus.ACCEPTED, DelegationStatus.IN_PROGRESS]
        ]

    def get_delegation_stats(self, agent_id: str) -> Dict[str, Any]:
        """Get delegation statistics for an agent."""
        delegated_by = self.get_delegated_by(agent_id)
        delegated_to = self.get_delegated_to(agent_id)

        completed_by = [t for t in delegated_by if t.status == DelegationStatus.COMPLETED]
        completed_to = [t for t in delegated_to if t.status == DelegationStatus.COMPLETED]

        return {
            "agent_id": agent_id,
            "tasks_delegated": len(delegated_by),
            "tasks_received": len(delegated_to),
            "delegations_completed": len(completed_by),
            "tasks_completed": len(completed_to),
            "pending_review": len([t for t in delegated_by if t.status == DelegationStatus.COMPLETED]),
            "in_progress": len([t for t in delegated_to if t.status == DelegationStatus.IN_PROGRESS]),
            "rejection_rate": (
                len([t for t in delegated_to if t.status == DelegationStatus.REJECTED])
                / len(delegated_to) if delegated_to else 0
            ),
        }


class DelegationPolicy:
    """
    Policies for task delegation.

    Controls who can delegate to whom and under what conditions.
    """

    def __init__(self):
        self._rules: List[Dict[str, Any]] = []
        self._blocked_pairs: set = set()  # (delegator, delegatee) pairs

    def add_rule(
        self,
        rule_type: str,
        condition: Callable,
        action: str = "allow",
    ):
        """Add a delegation rule."""
        self._rules.append({
            "type": rule_type,
            "condition": condition,
            "action": action,
        })

    def block_delegation(self, delegator_id: str, delegatee_id: str):
        """Block delegation from one agent to another."""
        self._blocked_pairs.add((delegator_id, delegatee_id))

    def can_delegate(
        self,
        delegator_id: str,
        delegatee_id: str,
        task_context: Dict[str, Any] = None,
    ) -> tuple[bool, Optional[str]]:
        """
        Check if delegation is allowed.

        Returns:
            Tuple of (allowed, reason)
        """
        task_context = task_context or {}

        # Check blocked pairs
        if (delegator_id, delegatee_id) in self._blocked_pairs:
            return False, "Delegation between these agents is blocked"

        # Cannot delegate to self
        if delegator_id == delegatee_id:
            return False, "Cannot delegate to self"

        # Apply rules
        for rule in self._rules:
            try:
                if rule["condition"](delegator_id, delegatee_id, task_context):
                    if rule["action"] == "deny":
                        return False, f"Denied by rule: {rule['type']}"
            except Exception as e:
                logger.error(f"Error evaluating rule {rule['type']}: {e}")

        return True, None
