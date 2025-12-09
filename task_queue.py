#!/usr/bin/env python3
"""
Task Queue & Scheduling - Phase 5.2

Priority-based task queue with capability matching, retry logic,
and dependency resolution for the AI Agent Suite orchestration.

Features:
- Priority-based task ordering (CRITICAL > HIGH > NORMAL > LOW)
- Capability-based task assignment
- Exponential backoff retry with jitter
- Task dependency resolution
- Event callbacks for task lifecycle

Usage:
    from task_queue import TaskQueue, Task, TaskPriority

    # Create queue
    queue = TaskQueue()

    # Add tasks
    queue.enqueue(Task("task-1", "Analyze feature", ["analysis"]))
    queue.enqueue(Task("task-2", "Write code", ["coding"], depends_on=["task-1"]))

    # Get next task for agent
    task = queue.get_next_for(capabilities=["coding", "python"])
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import IntEnum, Enum
from typing import Optional, List, Dict, Callable, Any
import threading
import heapq
import random


# =============================================================================
# ENUMS
# =============================================================================

class TaskPriority(IntEnum):
    """Task priority levels (higher value = higher priority)."""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4


class TaskStatus(Enum):
    """Status of a task in the queue."""
    PENDING = "pending"         # Waiting to be assigned
    ASSIGNED = "assigned"       # Assigned to an agent
    IN_PROGRESS = "in_progress" # Being worked on
    COMPLETED = "completed"     # Successfully completed
    FAILED = "failed"           # Failed execution
    CANCELLED = "cancelled"     # Cancelled by user/system
    BLOCKED = "blocked"         # Waiting for dependencies


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class Task:
    """A task to be executed by an agent."""
    task_id: str
    name: str
    required_capabilities: List[str]
    priority: TaskPriority = TaskPriority.NORMAL
    status: TaskStatus = TaskStatus.PENDING
    payload: Dict[str, Any] = field(default_factory=dict)
    depends_on: List[str] = field(default_factory=list)

    # Assignment
    assigned_to: Optional[str] = None

    # Execution tracking
    attempts: int = 0
    max_retries: int = 3
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

    # Timestamps
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    # For priority queue ordering
    _sequence: int = 0

    def __lt__(self, other: "Task") -> bool:
        """Compare tasks for priority queue (higher priority first, then FIFO)."""
        if self.priority != other.priority:
            return self.priority > other.priority  # Higher priority first
        return self._sequence < other._sequence  # FIFO for same priority


# =============================================================================
# TASK QUEUE
# =============================================================================

class TaskQueue:
    """
    Priority-based task queue with dependency resolution.

    Thread-safe implementation supporting concurrent access.
    """

    def __init__(
        self,
        max_retries: int = 3,
        base_backoff: float = 1.0,
        jitter: float = 0.0
    ):
        """
        Initialize the task queue.

        Args:
            max_retries: Maximum retry attempts for failed tasks
            base_backoff: Base backoff time in seconds
            jitter: Jitter factor (0-1) for backoff randomization
        """
        self._tasks: Dict[str, Task] = {}
        self._heap: List[Task] = []
        self._lock = threading.RLock()
        self._sequence = 0

        self._max_retries = max_retries
        self._base_backoff = base_backoff
        self._jitter = jitter

        # Event callbacks
        self._on_enqueued_callbacks: List[Callable[[Task], None]] = []
        self._on_assigned_callbacks: List[Callable[[str, str], None]] = []
        self._on_completed_callbacks: List[Callable[[str, Dict], None]] = []
        self._on_failed_callbacks: List[Callable[[str, str], None]] = []

    # -------------------------------------------------------------------------
    # Core Queue Operations
    # -------------------------------------------------------------------------

    def enqueue(self, task: Task) -> bool:
        """
        Add a task to the queue.

        Args:
            task: Task to add

        Returns:
            True if added, False if task ID already exists
        """
        with self._lock:
            if task.task_id in self._tasks:
                return False

            # Assign sequence number for FIFO ordering
            task._sequence = self._sequence
            self._sequence += 1

            self._tasks[task.task_id] = task
            heapq.heappush(self._heap, task)

            # Fire callbacks
            for callback in self._on_enqueued_callbacks:
                try:
                    callback(task)
                except Exception:
                    pass

            return True

    def dequeue(self) -> Optional[Task]:
        """
        Remove and return the highest priority ready task.

        The task is removed from the queue entirely.
        Use assign() instead if you want to track the task.

        Returns:
            Next ready task, or None if no tasks available
        """
        with self._lock:
            # Find ready tasks (pending with dependencies met)
            ready_tasks = []

            for task in self._tasks.values():
                if task.status != TaskStatus.PENDING:
                    continue
                if self._check_dependencies(task):
                    ready_tasks.append(task)

            if not ready_tasks:
                return None

            # Sort by priority (highest first), then by sequence (FIFO)
            ready_tasks.sort(key=lambda t: (t.priority, -t._sequence), reverse=True)

            # Get highest priority task and remove from queue
            task = ready_tasks[0]
            del self._tasks[task.task_id]

            # Remove from heap too
            self._heap = [t for t in self._heap if t.task_id != task.task_id]
            heapq.heapify(self._heap)

            return task

    def peek(self) -> Optional[Task]:
        """
        Return the next ready task without removing it.

        Returns:
            Next ready task, or None if none available
        """
        with self._lock:
            for task in sorted(self._heap, reverse=True):
                if task.status == TaskStatus.PENDING and self._check_dependencies(task):
                    return task
            return None

    def get(self, task_id: str) -> Optional[Task]:
        """Get a task by ID."""
        with self._lock:
            return self._tasks.get(task_id)

    def cancel(self, task_id: str) -> bool:
        """Cancel a pending task."""
        with self._lock:
            task = self._tasks.get(task_id)
            if not task:
                return False

            if task.status not in [TaskStatus.PENDING, TaskStatus.ASSIGNED]:
                return False

            task.status = TaskStatus.CANCELLED
            return True

    def size(self) -> int:
        """Return total number of tasks."""
        with self._lock:
            return len(self._tasks)

    # -------------------------------------------------------------------------
    # Task Assignment
    # -------------------------------------------------------------------------

    def assign(self, task_id: str, agent_id: str) -> bool:
        """
        Assign a task to an agent.

        Args:
            task_id: ID of task to assign
            agent_id: ID of agent to assign to

        Returns:
            True if assigned, False if task not found
        """
        with self._lock:
            task = self._tasks.get(task_id)
            if not task:
                return False

            task.assigned_to = agent_id
            task.status = TaskStatus.ASSIGNED
            task.started_at = datetime.now()

            # Fire callbacks
            for callback in self._on_assigned_callbacks:
                try:
                    callback(task_id, agent_id)
                except Exception:
                    pass

            return True

    def find_assignable(self, capabilities: List[str]) -> List[Task]:
        """
        Find tasks that can be assigned to an agent with given capabilities.

        Args:
            capabilities: Agent's capabilities

        Returns:
            List of assignable tasks
        """
        with self._lock:
            cap_set = set(capabilities)
            assignable = []

            for task in self._tasks.values():
                if task.status != TaskStatus.PENDING:
                    continue

                # Check if agent has all required capabilities
                required = set(task.required_capabilities)
                if required.issubset(cap_set):
                    assignable.append(task)

            return assignable

    def get_next_for(self, capabilities: List[str]) -> Optional[Task]:
        """
        Get the highest priority task for an agent's capabilities.

        Args:
            capabilities: Agent's capabilities

        Returns:
            Best matching task, or None
        """
        with self._lock:
            assignable = self.find_assignable(capabilities)
            if not assignable:
                return None

            # Sort by priority (highest first)
            assignable.sort(key=lambda t: (t.priority, -t._sequence), reverse=True)
            return assignable[0]

    def complete(self, task_id: str, result: Optional[Dict] = None) -> bool:
        """
        Mark a task as completed.

        Args:
            task_id: ID of task to complete
            result: Optional result data

        Returns:
            True if completed, False if task not found
        """
        with self._lock:
            task = self._tasks.get(task_id)
            if not task:
                return False

            task.status = TaskStatus.COMPLETED
            task.result = result
            task.completed_at = datetime.now()

            # Fire callbacks
            for callback in self._on_completed_callbacks:
                try:
                    callback(task_id, result or {})
                except Exception:
                    pass

            return True

    def fail(self, task_id: str, error: str = "") -> bool:
        """
        Mark a task as failed.

        Args:
            task_id: ID of task that failed
            error: Error message

        Returns:
            True if marked failed, False if task not found
        """
        with self._lock:
            task = self._tasks.get(task_id)
            if not task:
                return False

            task.status = TaskStatus.FAILED
            task.error = error
            task.completed_at = datetime.now()

            # Fire callbacks
            for callback in self._on_failed_callbacks:
                try:
                    callback(task_id, error)
                except Exception:
                    pass

            return True

    # -------------------------------------------------------------------------
    # Retry Logic
    # -------------------------------------------------------------------------

    def retry(self, task_id: str) -> bool:
        """
        Retry a failed task.

        Args:
            task_id: ID of task to retry

        Returns:
            True if retried, False if max retries exceeded or task not found
        """
        with self._lock:
            task = self._tasks.get(task_id)
            if not task:
                return False

            if task.attempts >= self._max_retries:
                return False

            # Reset for retry
            task.attempts += 1
            task.status = TaskStatus.PENDING
            task.assigned_to = None
            task.error = None
            task.started_at = None
            task.completed_at = None

            # Re-add to heap
            heapq.heappush(self._heap, task)

            return True

    def get_backoff_time(self, task_id: str) -> float:
        """
        Calculate exponential backoff time for a task.

        Args:
            task_id: ID of task

        Returns:
            Backoff time in seconds
        """
        with self._lock:
            task = self._tasks.get(task_id)
            if not task:
                return 0.0

            # Exponential backoff: base * 2^attempts
            backoff = self._base_backoff * (2 ** task.attempts)

            # Add jitter
            if self._jitter > 0:
                jitter_amount = backoff * self._jitter
                backoff += random.uniform(-jitter_amount, jitter_amount)

            return max(0.0, backoff)

    # -------------------------------------------------------------------------
    # Dependency Resolution
    # -------------------------------------------------------------------------

    def _check_dependencies(self, task: Task) -> bool:
        """Check if all dependencies are satisfied."""
        for dep_id in task.depends_on:
            dep_task = self._tasks.get(dep_id)
            if not dep_task or dep_task.status != TaskStatus.COMPLETED:
                return False
        return True

    def dependencies_ready(self, task_id: str) -> bool:
        """
        Check if a task's dependencies are satisfied.

        Args:
            task_id: ID of task to check

        Returns:
            True if all dependencies completed
        """
        with self._lock:
            task = self._tasks.get(task_id)
            if not task:
                return False
            return self._check_dependencies(task)

    def get_blocked_tasks(self) -> List[Task]:
        """
        Get all tasks blocked by unmet dependencies.

        Returns:
            List of blocked tasks
        """
        with self._lock:
            blocked = []
            for task in self._tasks.values():
                if task.status == TaskStatus.PENDING and not self._check_dependencies(task):
                    blocked.append(task)
            return blocked

    # -------------------------------------------------------------------------
    # Statistics
    # -------------------------------------------------------------------------

    def pending_count(self) -> int:
        """Count pending tasks."""
        with self._lock:
            return sum(1 for t in self._tasks.values() if t.status == TaskStatus.PENDING)

    def in_progress_count(self) -> int:
        """Count in-progress tasks."""
        with self._lock:
            return sum(1 for t in self._tasks.values()
                      if t.status in [TaskStatus.ASSIGNED, TaskStatus.IN_PROGRESS])

    def completed_count(self) -> int:
        """Count completed tasks."""
        with self._lock:
            return sum(1 for t in self._tasks.values() if t.status == TaskStatus.COMPLETED)

    def failed_count(self) -> int:
        """Count failed tasks."""
        with self._lock:
            return sum(1 for t in self._tasks.values() if t.status == TaskStatus.FAILED)

    def get_stats(self) -> Dict[str, Any]:
        """
        Get comprehensive queue statistics.

        Returns:
            Dictionary of statistics
        """
        with self._lock:
            by_priority = {}
            for p in TaskPriority:
                by_priority[p.name] = sum(1 for t in self._tasks.values() if t.priority == p)

            by_status = {}
            for s in TaskStatus:
                by_status[s.name] = sum(1 for t in self._tasks.values() if t.status == s)

            return {
                "total": len(self._tasks),
                "pending": self.pending_count(),
                "in_progress": self.in_progress_count(),
                "completed": self.completed_count(),
                "failed": self.failed_count(),
                "by_priority": by_priority,
                "by_status": by_status,
            }

    # -------------------------------------------------------------------------
    # Event Callbacks
    # -------------------------------------------------------------------------

    def on_task_enqueued(self, callback: Callable[[Task], None]) -> None:
        """Register callback for task enqueued event."""
        self._on_enqueued_callbacks.append(callback)

    def on_task_assigned(self, callback: Callable[[str, str], None]) -> None:
        """Register callback for task assigned event."""
        self._on_assigned_callbacks.append(callback)

    def on_task_completed(self, callback: Callable[[str, Dict], None]) -> None:
        """Register callback for task completed event."""
        self._on_completed_callbacks.append(callback)

    def on_task_failed(self, callback: Callable[[str, str], None]) -> None:
        """Register callback for task failed event."""
        self._on_failed_callbacks.append(callback)

    # -------------------------------------------------------------------------
    # Utility
    # -------------------------------------------------------------------------

    def __repr__(self) -> str:
        return f"TaskQueue(total={self.size()}, pending={self.pending_count()})"


# =============================================================================
# CLI
# =============================================================================

def demo():
    """Demonstrate the task queue."""
    print("\n" + "=" * 60)
    print("Task Queue & Scheduling Demo")
    print("=" * 60)

    queue = TaskQueue(max_retries=3, base_backoff=1.0)

    # Add tasks with different priorities
    print("\n## Adding Tasks")
    queue.enqueue(Task("t1", "Low priority task", ["basic"], priority=TaskPriority.LOW))
    queue.enqueue(Task("t2", "Critical security scan", ["security"], priority=TaskPriority.CRITICAL))
    queue.enqueue(Task("t3", "Normal coding task", ["coding", "python"], priority=TaskPriority.NORMAL))
    queue.enqueue(Task("t4", "High priority review", ["review"], priority=TaskPriority.HIGH))
    queue.enqueue(Task("t5", "Deploy (depends on t3)", ["deploy"], depends_on=["t3"]))

    print(f"✓ Added 5 tasks to queue")
    print(f"  Queue size: {queue.size()}")

    # Show priority ordering
    print("\n## Priority Ordering")
    print("Tasks will be processed in this order:")
    for task in sorted(queue._tasks.values(), key=lambda t: (t.priority, -t._sequence), reverse=True):
        deps = f" (depends on: {task.depends_on})" if task.depends_on else ""
        print(f"  {task.priority.name}: {task.name}{deps}")

    # Simulate assignment
    print("\n## Task Assignment")

    # Find tasks for a coder
    coder_tasks = queue.find_assignable(["coding", "python", "testing"])
    print(f"Tasks for coder: {[t.task_id for t in coder_tasks]}")

    # Get next task
    next_task = queue.get_next_for(["security", "scanning"])
    if next_task:
        print(f"Next task for security agent: {next_task.name}")
        queue.assign(next_task.task_id, "vera-security")
        queue.complete(next_task.task_id, {"findings": 0})
        print(f"  ✓ Completed: {next_task.task_id}")

    # Show dependency handling
    print("\n## Dependency Resolution")
    blocked = queue.get_blocked_tasks()
    print(f"Blocked tasks: {[t.task_id for t in blocked]}")

    # Complete t3 to unblock t5
    queue.assign("t3", "dev-coder")
    queue.complete("t3", {"success": True})
    print(f"Completed t3, checking if t5 is unblocked...")
    print(f"  t5 dependencies ready: {queue.dependencies_ready('t5')}")

    # Show statistics
    print("\n## Queue Statistics")
    stats = queue.get_stats()
    print(f"  Total: {stats['total']}")
    print(f"  Pending: {stats['pending']}")
    print(f"  Completed: {stats['completed']}")
    print(f"  By Priority: {stats['by_priority']}")


def main():
    """CLI entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Task Queue & Scheduling")
    parser.add_argument("--demo", action="store_true", help="Run demo")
    parser.add_argument("--stats", action="store_true", help="Show queue stats")

    args = parser.parse_args()

    if args.demo or not any(vars(args).values()):
        demo()


if __name__ == "__main__":
    main()
