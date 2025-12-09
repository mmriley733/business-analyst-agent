"""
Task Scheduler

Advanced scheduling with priorities, deadlines, and dependencies.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import heapq
import uuid


class TaskPriority(Enum):
    """Task priority levels."""
    CRITICAL = 1
    HIGH = 2
    NORMAL = 3
    LOW = 4
    BACKGROUND = 5


class SchedulingPolicy(Enum):
    """Scheduling policies."""
    FIFO = "fifo"                   # First in, first out
    PRIORITY = "priority"           # By priority only
    DEADLINE = "deadline"           # Earliest deadline first
    FAIR = "fair"                   # Fair share among tenants
    SJF = "sjf"                     # Shortest job first


@dataclass
class ScheduledTask:
    """A task in the scheduler."""
    id: str
    name: str
    payload: Dict[str, Any]
    priority: TaskPriority = TaskPriority.NORMAL
    created_at: datetime = field(default_factory=datetime.now)
    deadline: Optional[datetime] = None
    estimated_duration: Optional[timedelta] = None

    # Scheduling
    scheduled_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    # Context
    tenant_id: Optional[str] = None
    user_id: Optional[str] = None

    # Dependencies
    depends_on: List[str] = field(default_factory=list)
    retry_count: int = 0
    max_retries: int = 3

    # Comparison for heapq
    def __lt__(self, other: "ScheduledTask") -> bool:
        # Compare by priority first, then deadline, then created_at
        if self.priority.value != other.priority.value:
            return self.priority.value < other.priority.value

        if self.deadline and other.deadline:
            return self.deadline < other.deadline

        return self.created_at < other.created_at

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "payload": self.payload,
            "priority": self.priority.value,
            "created_at": self.created_at.isoformat(),
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "estimated_duration": self.estimated_duration.total_seconds() if self.estimated_duration else None,
            "scheduled_at": self.scheduled_at.isoformat() if self.scheduled_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "tenant_id": self.tenant_id,
            "user_id": self.user_id,
            "depends_on": self.depends_on,
            "retry_count": self.retry_count,
            "max_retries": self.max_retries,
        }


class TaskScheduler:
    """
    Advanced task scheduler with multiple policies.

    Features:
    - Multiple scheduling policies
    - Priority-based queuing
    - Deadline awareness
    - Fair sharing across tenants
    - Dependency tracking
    """

    def __init__(
        self,
        policy: SchedulingPolicy = SchedulingPolicy.PRIORITY,
        max_concurrent: int = 10
    ):
        self.policy = policy
        self.max_concurrent = max_concurrent

        # Task storage
        self._pending: List[ScheduledTask] = []  # Heap for priority queue
        self._running: Dict[str, ScheduledTask] = {}
        self._completed: Dict[str, ScheduledTask] = {}
        self._failed: Dict[str, ScheduledTask] = {}

        # Fair scheduling state
        self._tenant_credits: Dict[str, float] = {}
        self._tenant_usage: Dict[str, int] = {}

        # Dependency tracking
        self._dependents: Dict[str, List[str]] = {}  # task_id -> tasks waiting on it

        self._lock = asyncio.Lock()
        self._running_flag = False
        self._task_handlers: Dict[str, Callable] = {}

    def register_handler(self, task_name: str, handler: Callable) -> None:
        """Register a handler for a task type."""
        self._task_handlers[task_name] = handler

    async def schedule(
        self,
        name: str,
        payload: Dict[str, Any],
        priority: TaskPriority = TaskPriority.NORMAL,
        deadline: Optional[datetime] = None,
        estimated_duration: Optional[timedelta] = None,
        depends_on: Optional[List[str]] = None,
        tenant_id: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> ScheduledTask:
        """Schedule a new task."""
        task = ScheduledTask(
            id=str(uuid.uuid4()),
            name=name,
            payload=payload,
            priority=priority,
            deadline=deadline,
            estimated_duration=estimated_duration,
            depends_on=depends_on or [],
            tenant_id=tenant_id,
            user_id=user_id
        )

        async with self._lock:
            # Track dependencies
            for dep_id in task.depends_on:
                if dep_id not in self._dependents:
                    self._dependents[dep_id] = []
                self._dependents[dep_id].append(task.id)

            # Only queue if dependencies are met
            if await self._dependencies_met(task):
                task.scheduled_at = datetime.now()
                heapq.heappush(self._pending, task)
            else:
                # Store for later
                self._completed[task.id] = task  # Temporarily store

        return task

    async def cancel(self, task_id: str) -> bool:
        """Cancel a pending task."""
        async with self._lock:
            # Remove from pending
            self._pending = [t for t in self._pending if t.id != task_id]
            heapq.heapify(self._pending)

            # Can't cancel running tasks here - would need to signal
            return task_id not in self._running

    async def get_next(self) -> Optional[ScheduledTask]:
        """Get the next task to execute based on policy."""
        async with self._lock:
            if not self._pending:
                return None

            if len(self._running) >= self.max_concurrent:
                return None

            if self.policy == SchedulingPolicy.FIFO:
                task = self._get_fifo()
            elif self.policy == SchedulingPolicy.PRIORITY:
                task = self._get_priority()
            elif self.policy == SchedulingPolicy.DEADLINE:
                task = self._get_deadline()
            elif self.policy == SchedulingPolicy.FAIR:
                task = self._get_fair()
            elif self.policy == SchedulingPolicy.SJF:
                task = self._get_sjf()
            else:
                task = self._get_priority()

            if task:
                task.started_at = datetime.now()
                self._running[task.id] = task

                # Track tenant usage for fair scheduling
                if task.tenant_id:
                    self._tenant_usage[task.tenant_id] = \
                        self._tenant_usage.get(task.tenant_id, 0) + 1

            return task

    async def complete(self, task_id: str, result: Any = None) -> None:
        """Mark a task as completed."""
        async with self._lock:
            task = self._running.pop(task_id, None)
            if not task:
                return

            task.completed_at = datetime.now()
            self._completed[task_id] = task

            # Update tenant usage
            if task.tenant_id:
                self._tenant_usage[task.tenant_id] = \
                    max(0, self._tenant_usage.get(task.tenant_id, 0) - 1)

            # Unblock dependent tasks
            await self._unblock_dependents(task_id)

    async def fail(
        self,
        task_id: str,
        error: str,
        retry: bool = True
    ) -> Optional[ScheduledTask]:
        """Mark a task as failed, optionally retrying."""
        async with self._lock:
            task = self._running.pop(task_id, None)
            if not task:
                return None

            if retry and task.retry_count < task.max_retries:
                task.retry_count += 1
                task.started_at = None
                task.scheduled_at = datetime.now()
                heapq.heappush(self._pending, task)
                return task
            else:
                task.completed_at = datetime.now()
                self._failed[task_id] = task
                return None

    async def run(self, handler: Optional[Callable] = None) -> None:
        """Run the scheduler loop."""
        self._running_flag = True

        while self._running_flag:
            task = await self.get_next()

            if not task:
                await asyncio.sleep(0.1)
                continue

            # Get handler
            task_handler = handler or self._task_handlers.get(task.name)
            if not task_handler:
                await self.fail(task.id, f"No handler for task: {task.name}", retry=False)
                continue

            # Execute task
            try:
                if asyncio.iscoroutinefunction(task_handler):
                    result = await task_handler(task)
                else:
                    result = task_handler(task)
                await self.complete(task.id, result)
            except Exception as e:
                await self.fail(task.id, str(e))

    async def stop(self) -> None:
        """Stop the scheduler."""
        self._running_flag = False

    def _get_fifo(self) -> Optional[ScheduledTask]:
        """FIFO scheduling - oldest task first."""
        if not self._pending:
            return None
        # Sort by created_at and return first
        self._pending.sort(key=lambda t: t.created_at)
        return self._pending.pop(0)

    def _get_priority(self) -> Optional[ScheduledTask]:
        """Priority scheduling - highest priority first."""
        if not self._pending:
            return None
        return heapq.heappop(self._pending)

    def _get_deadline(self) -> Optional[ScheduledTask]:
        """Earliest deadline first scheduling."""
        if not self._pending:
            return None

        # Tasks with deadlines first
        with_deadline = [t for t in self._pending if t.deadline]
        without_deadline = [t for t in self._pending if not t.deadline]

        if with_deadline:
            with_deadline.sort(key=lambda t: t.deadline)
            task = with_deadline[0]
            self._pending.remove(task)
            return task

        if without_deadline:
            return heapq.heappop(self._pending)

        return None

    def _get_fair(self) -> Optional[ScheduledTask]:
        """Fair share scheduling - balance across tenants."""
        if not self._pending:
            return None

        # Calculate fair share credits
        tenants = set(t.tenant_id for t in self._pending if t.tenant_id)

        # Find tenant with highest remaining credit
        best_tenant = None
        best_credit = -float('inf')

        for tenant in tenants:
            usage = self._tenant_usage.get(tenant, 0)
            credit = self._tenant_credits.get(tenant, 1.0) - usage
            if credit > best_credit:
                best_credit = credit
                best_tenant = tenant

        # Get highest priority task from best tenant
        if best_tenant:
            tenant_tasks = [t for t in self._pending if t.tenant_id == best_tenant]
            if tenant_tasks:
                task = min(tenant_tasks, key=lambda t: t.priority.value)
                self._pending.remove(task)
                return task

        return heapq.heappop(self._pending)

    def _get_sjf(self) -> Optional[ScheduledTask]:
        """Shortest job first scheduling."""
        if not self._pending:
            return None

        # Tasks with estimates first
        with_estimate = [t for t in self._pending if t.estimated_duration]

        if with_estimate:
            task = min(with_estimate, key=lambda t: t.estimated_duration)
            self._pending.remove(task)
            return task

        return heapq.heappop(self._pending)

    async def _dependencies_met(self, task: ScheduledTask) -> bool:
        """Check if all dependencies are completed."""
        for dep_id in task.depends_on:
            if dep_id not in self._completed:
                return False
        return True

    async def _unblock_dependents(self, task_id: str) -> None:
        """Unblock tasks waiting on this task."""
        dependents = self._dependents.pop(task_id, [])

        for dep_id in dependents:
            # Check if task is still waiting
            task = self._completed.pop(dep_id, None)
            if task and await self._dependencies_met(task):
                task.scheduled_at = datetime.now()
                heapq.heappush(self._pending, task)

    def get_stats(self) -> Dict[str, Any]:
        """Get scheduler statistics."""
        return {
            "policy": self.policy.value,
            "max_concurrent": self.max_concurrent,
            "pending": len(self._pending),
            "running": len(self._running),
            "completed": len(self._completed),
            "failed": len(self._failed),
            "by_priority": {
                p.name: sum(1 for t in self._pending if t.priority == p)
                for p in TaskPriority
            },
            "tenant_usage": dict(self._tenant_usage),
        }
