"""
Tests for Task Queue & Scheduling (Phase 5.2)

TDD RED Phase: Writing tests before implementation.
These tests define the expected behavior of the TaskQueue system.
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch
import time


# =============================================================================
# TEST: Task Data Class
# =============================================================================

class TestTask:
    """Tests for the Task data class."""

    def test_task_creation(self):
        """Task should store task metadata."""
        from task_queue import Task, TaskPriority, TaskStatus

        task = Task(
            task_id="task-001",
            name="Analyze feature",
            required_capabilities=["analysis", "frameworks"],
            priority=TaskPriority.HIGH,
        )

        assert task.task_id == "task-001"
        assert task.name == "Analyze feature"
        assert "analysis" in task.required_capabilities
        assert task.priority == TaskPriority.HIGH
        assert task.status == TaskStatus.PENDING

    def test_task_default_priority(self):
        """Task should default to NORMAL priority."""
        from task_queue import Task, TaskPriority

        task = Task(
            task_id="task-001",
            name="Test task",
            required_capabilities=[],
        )

        assert task.priority == TaskPriority.NORMAL

    def test_task_with_payload(self):
        """Task should support arbitrary payload data."""
        from task_queue import Task

        task = Task(
            task_id="task-001",
            name="Test task",
            required_capabilities=[],
            payload={"file": "src/main.py", "action": "review"},
        )

        assert task.payload["file"] == "src/main.py"
        assert task.payload["action"] == "review"

    def test_task_dependencies(self):
        """Task should support dependencies on other tasks."""
        from task_queue import Task

        task = Task(
            task_id="task-002",
            name="Deploy",
            required_capabilities=["deploy"],
            depends_on=["task-001"],
        )

        assert "task-001" in task.depends_on

    def test_task_timestamps(self):
        """Task should track creation and completion times."""
        from task_queue import Task

        before = datetime.now()
        task = Task(
            task_id="task-001",
            name="Test",
            required_capabilities=[],
        )
        after = datetime.now()

        assert task.created_at is not None
        assert before <= task.created_at <= after
        assert task.started_at is None
        assert task.completed_at is None


# =============================================================================
# TEST: TaskQueue Core
# =============================================================================

class TestTaskQueueCore:
    """Tests for core TaskQueue functionality."""

    def test_queue_creation(self):
        """TaskQueue should initialize empty."""
        from task_queue import TaskQueue

        queue = TaskQueue()
        assert queue.size() == 0
        assert queue.pending_count() == 0

    def test_enqueue_task(self):
        """Should add task to queue."""
        from task_queue import TaskQueue, Task

        queue = TaskQueue()
        task = Task("task-001", "Test", [])

        result = queue.enqueue(task)

        assert result is True
        assert queue.size() == 1

    def test_enqueue_duplicate_task(self):
        """Should not add duplicate task IDs."""
        from task_queue import TaskQueue, Task

        queue = TaskQueue()
        task1 = Task("task-001", "Test 1", [])
        task2 = Task("task-001", "Test 2", [])

        queue.enqueue(task1)
        result = queue.enqueue(task2)

        assert result is False
        assert queue.size() == 1

    def test_dequeue_task(self):
        """Should remove and return highest priority task."""
        from task_queue import TaskQueue, Task, TaskPriority

        queue = TaskQueue()
        queue.enqueue(Task("low", "Low", [], priority=TaskPriority.LOW))
        queue.enqueue(Task("high", "High", [], priority=TaskPriority.HIGH))
        queue.enqueue(Task("normal", "Normal", [], priority=TaskPriority.NORMAL))

        task = queue.dequeue()

        assert task is not None
        assert task.task_id == "high"
        assert queue.size() == 2

    def test_dequeue_empty_queue(self):
        """Should return None when queue is empty."""
        from task_queue import TaskQueue

        queue = TaskQueue()
        task = queue.dequeue()

        assert task is None

    def test_peek_task(self):
        """Should return next task without removing it."""
        from task_queue import TaskQueue, Task

        queue = TaskQueue()
        queue.enqueue(Task("task-001", "Test", []))

        task = queue.peek()

        assert task is not None
        assert task.task_id == "task-001"
        assert queue.size() == 1  # Still in queue

    def test_get_task_by_id(self):
        """Should retrieve task by ID."""
        from task_queue import TaskQueue, Task

        queue = TaskQueue()
        queue.enqueue(Task("task-001", "Test", []))

        task = queue.get("task-001")

        assert task is not None
        assert task.name == "Test"

    def test_cancel_task(self):
        """Should cancel a pending task."""
        from task_queue import TaskQueue, Task, TaskStatus

        queue = TaskQueue()
        queue.enqueue(Task("task-001", "Test", []))

        result = queue.cancel("task-001")

        assert result is True
        task = queue.get("task-001")
        assert task.status == TaskStatus.CANCELLED


# =============================================================================
# TEST: Priority Ordering
# =============================================================================

class TestPriorityOrdering:
    """Tests for priority-based task ordering."""

    def test_priority_order(self):
        """Tasks should be dequeued in priority order."""
        from task_queue import TaskQueue, Task, TaskPriority

        queue = TaskQueue()
        queue.enqueue(Task("p1", "Low", [], priority=TaskPriority.LOW))
        queue.enqueue(Task("p2", "Critical", [], priority=TaskPriority.CRITICAL))
        queue.enqueue(Task("p3", "Normal", [], priority=TaskPriority.NORMAL))
        queue.enqueue(Task("p4", "High", [], priority=TaskPriority.HIGH))

        order = []
        while queue.pending_count() > 0:
            task = queue.dequeue()
            order.append(task.task_id)

        assert order == ["p2", "p4", "p3", "p1"]

    def test_fifo_within_same_priority(self):
        """Tasks with same priority should be FIFO."""
        from task_queue import TaskQueue, Task, TaskPriority

        queue = TaskQueue()
        queue.enqueue(Task("first", "First", [], priority=TaskPriority.NORMAL))
        queue.enqueue(Task("second", "Second", [], priority=TaskPriority.NORMAL))
        queue.enqueue(Task("third", "Third", [], priority=TaskPriority.NORMAL))

        t1 = queue.dequeue()
        t2 = queue.dequeue()
        t3 = queue.dequeue()

        assert t1.task_id == "first"
        assert t2.task_id == "second"
        assert t3.task_id == "third"


# =============================================================================
# TEST: Task Assignment
# =============================================================================

class TestTaskAssignment:
    """Tests for capability-based task assignment."""

    def test_assign_task_to_agent(self):
        """Should assign task to a specific agent."""
        from task_queue import TaskQueue, Task, TaskStatus

        queue = TaskQueue()
        queue.enqueue(Task("task-001", "Test", ["coding"]))

        result = queue.assign("task-001", "dev-coder")

        assert result is True
        task = queue.get("task-001")
        assert task.assigned_to == "dev-coder"
        assert task.status == TaskStatus.ASSIGNED

    def test_assign_nonexistent_task(self):
        """Should return False for nonexistent task."""
        from task_queue import TaskQueue

        queue = TaskQueue()
        result = queue.assign("nonexistent", "agent")

        assert result is False

    def test_find_assignable_tasks(self):
        """Should find tasks matching agent capabilities."""
        from task_queue import TaskQueue, Task

        queue = TaskQueue()
        queue.enqueue(Task("t1", "Coding task", ["coding", "python"]))
        queue.enqueue(Task("t2", "Security task", ["security", "scanning"]))
        queue.enqueue(Task("t3", "Another coding", ["coding"]))

        # Find tasks that need "coding"
        tasks = queue.find_assignable(capabilities=["coding", "python", "testing"])

        assert len(tasks) == 2
        ids = [t.task_id for t in tasks]
        assert "t1" in ids
        assert "t3" in ids
        assert "t2" not in ids

    def test_get_next_for_agent(self):
        """Should get highest priority task for agent's capabilities."""
        from task_queue import TaskQueue, Task, TaskPriority

        queue = TaskQueue()
        queue.enqueue(Task("t1", "Low coding", ["coding"], priority=TaskPriority.LOW))
        queue.enqueue(Task("t2", "High security", ["security"], priority=TaskPriority.HIGH))
        queue.enqueue(Task("t3", "High coding", ["coding"], priority=TaskPriority.HIGH))

        task = queue.get_next_for(capabilities=["coding", "python"])

        assert task is not None
        assert task.task_id == "t3"

    def test_complete_task(self):
        """Should mark task as completed."""
        from task_queue import TaskQueue, Task, TaskStatus

        queue = TaskQueue()
        queue.enqueue(Task("task-001", "Test", []))
        queue.assign("task-001", "agent")

        result = queue.complete("task-001", result={"success": True})

        assert result is True
        task = queue.get("task-001")
        assert task.status == TaskStatus.COMPLETED
        assert task.result == {"success": True}
        assert task.completed_at is not None

    def test_fail_task(self):
        """Should mark task as failed."""
        from task_queue import TaskQueue, Task, TaskStatus

        queue = TaskQueue()
        queue.enqueue(Task("task-001", "Test", []))
        queue.assign("task-001", "agent")

        result = queue.fail("task-001", error="Something went wrong")

        assert result is True
        task = queue.get("task-001")
        assert task.status == TaskStatus.FAILED
        assert task.error == "Something went wrong"


# =============================================================================
# TEST: Retry Logic
# =============================================================================

class TestRetryLogic:
    """Tests for task retry with exponential backoff."""

    def test_retry_failed_task(self):
        """Should retry failed task with incremented attempt count."""
        from task_queue import TaskQueue, Task, TaskStatus

        queue = TaskQueue(max_retries=3)
        queue.enqueue(Task("task-001", "Test", []))
        queue.assign("task-001", "agent")
        queue.fail("task-001", error="Temporary failure")

        result = queue.retry("task-001")

        assert result is True
        task = queue.get("task-001")
        assert task.status == TaskStatus.PENDING
        assert task.attempts == 1
        assert task.assigned_to is None

    def test_max_retries_exceeded(self):
        """Should not retry when max retries exceeded."""
        from task_queue import TaskQueue, Task, TaskStatus

        queue = TaskQueue(max_retries=2)
        task = Task("task-001", "Test", [])
        task.attempts = 2  # Already at max
        queue.enqueue(task)

        result = queue.retry("task-001")

        assert result is False

    def test_retry_backoff_time(self):
        """Should calculate exponential backoff time."""
        from task_queue import TaskQueue, Task

        queue = TaskQueue(base_backoff=1.0)
        task = Task("task-001", "Test", [])
        queue.enqueue(task)

        # First retry: 1 * 2^0 = 1 second
        backoff1 = queue.get_backoff_time("task-001")
        assert backoff1 == 1.0

        task.attempts = 1
        # Second retry: 1 * 2^1 = 2 seconds
        backoff2 = queue.get_backoff_time("task-001")
        assert backoff2 == 2.0

        task.attempts = 3
        # Fourth retry: 1 * 2^3 = 8 seconds
        backoff3 = queue.get_backoff_time("task-001")
        assert backoff3 == 8.0

    def test_retry_with_jitter(self):
        """Backoff should include jitter to prevent thundering herd."""
        from task_queue import TaskQueue, Task

        queue = TaskQueue(base_backoff=1.0, jitter=0.1)
        task = Task("task-001", "Test", [])
        queue.enqueue(task)

        # With jitter, backoff should vary slightly
        backoffs = [queue.get_backoff_time("task-001") for _ in range(10)]
        unique_backoffs = set(backoffs)

        # Should have some variation due to jitter
        assert len(unique_backoffs) > 1


# =============================================================================
# TEST: Dependency Resolution
# =============================================================================

class TestDependencyResolution:
    """Tests for task dependency handling."""

    def test_task_with_unmet_dependencies(self):
        """Task with unmet dependencies should not be dequeued."""
        from task_queue import TaskQueue, Task

        queue = TaskQueue()
        queue.enqueue(Task("task-001", "First", []))
        queue.enqueue(Task("task-002", "Second", [], depends_on=["task-001"]))

        # task-002 depends on task-001, so only task-001 should be available
        task = queue.dequeue()

        assert task.task_id == "task-001"

        # Now task-002 should still not be available (task-001 not completed)
        task2 = queue.peek()
        assert task2 is None  # No tasks available

    def test_task_with_met_dependencies(self):
        """Task with met dependencies should be dequeued."""
        from task_queue import TaskQueue, Task

        queue = TaskQueue()
        queue.enqueue(Task("task-001", "First", []))
        queue.enqueue(Task("task-002", "Second", [], depends_on=["task-001"]))

        # Complete task-001
        queue.assign("task-001", "agent")
        queue.complete("task-001")

        # Now task-002 should be available
        task = queue.dequeue()

        assert task is not None
        assert task.task_id == "task-002"

    def test_check_dependencies_ready(self):
        """Should check if task dependencies are satisfied."""
        from task_queue import TaskQueue, Task

        queue = TaskQueue()
        queue.enqueue(Task("task-001", "First", []))
        queue.enqueue(Task("task-002", "Second", [], depends_on=["task-001"]))

        assert queue.dependencies_ready("task-001") is True
        assert queue.dependencies_ready("task-002") is False

        queue.assign("task-001", "agent")
        queue.complete("task-001")

        assert queue.dependencies_ready("task-002") is True

    def test_get_blocked_tasks(self):
        """Should return tasks blocked by dependencies."""
        from task_queue import TaskQueue, Task

        queue = TaskQueue()
        queue.enqueue(Task("task-001", "First", []))
        queue.enqueue(Task("task-002", "Blocked", [], depends_on=["task-001"]))
        queue.enqueue(Task("task-003", "Also blocked", [], depends_on=["task-001", "task-002"]))

        blocked = queue.get_blocked_tasks()

        assert len(blocked) == 2
        ids = [t.task_id for t in blocked]
        assert "task-002" in ids
        assert "task-003" in ids


# =============================================================================
# TEST: Queue Statistics
# =============================================================================

class TestQueueStatistics:
    """Tests for queue statistics and monitoring."""

    def test_pending_count(self):
        """Should count pending tasks."""
        from task_queue import TaskQueue, Task

        queue = TaskQueue()
        queue.enqueue(Task("t1", "Task 1", []))
        queue.enqueue(Task("t2", "Task 2", []))
        queue.enqueue(Task("t3", "Task 3", []))

        assert queue.pending_count() == 3

        queue.assign("t1", "agent")
        assert queue.pending_count() == 2

    def test_in_progress_count(self):
        """Should count in-progress tasks."""
        from task_queue import TaskQueue, Task

        queue = TaskQueue()
        queue.enqueue(Task("t1", "Task 1", []))
        queue.enqueue(Task("t2", "Task 2", []))

        queue.assign("t1", "agent")

        assert queue.in_progress_count() == 1

    def test_completed_count(self):
        """Should count completed tasks."""
        from task_queue import TaskQueue, Task

        queue = TaskQueue()
        queue.enqueue(Task("t1", "Task 1", []))
        queue.enqueue(Task("t2", "Task 2", []))

        queue.assign("t1", "agent")
        queue.complete("t1")

        assert queue.completed_count() == 1

    def test_get_stats(self):
        """Should return comprehensive statistics."""
        from task_queue import TaskQueue, Task, TaskPriority

        queue = TaskQueue()
        queue.enqueue(Task("t1", "Task 1", [], priority=TaskPriority.HIGH))
        queue.enqueue(Task("t2", "Task 2", [], priority=TaskPriority.NORMAL))
        queue.enqueue(Task("t3", "Task 3", [], priority=TaskPriority.LOW))

        queue.assign("t1", "agent")
        queue.complete("t1")

        stats = queue.get_stats()

        assert stats["total"] == 3
        assert stats["pending"] == 2
        assert stats["in_progress"] == 0
        assert stats["completed"] == 1
        assert stats["failed"] == 0
        assert "by_priority" in stats


# =============================================================================
# TEST: Queue Events
# =============================================================================

class TestQueueEvents:
    """Tests for queue event callbacks."""

    def test_on_task_enqueued(self):
        """Should call callback when task is enqueued."""
        from task_queue import TaskQueue, Task

        queue = TaskQueue()
        callback = Mock()
        queue.on_task_enqueued(callback)

        task = Task("task-001", "Test", [])
        queue.enqueue(task)

        callback.assert_called_once_with(task)

    def test_on_task_assigned(self):
        """Should call callback when task is assigned."""
        from task_queue import TaskQueue, Task

        queue = TaskQueue()
        callback = Mock()
        queue.on_task_assigned(callback)

        queue.enqueue(Task("task-001", "Test", []))
        queue.assign("task-001", "agent-1")

        callback.assert_called_once()
        call_args = callback.call_args[0]
        assert call_args[0] == "task-001"
        assert call_args[1] == "agent-1"

    def test_on_task_completed(self):
        """Should call callback when task is completed."""
        from task_queue import TaskQueue, Task

        queue = TaskQueue()
        callback = Mock()
        queue.on_task_completed(callback)

        queue.enqueue(Task("task-001", "Test", []))
        queue.assign("task-001", "agent")
        queue.complete("task-001", result={"ok": True})

        callback.assert_called_once()
        call_args = callback.call_args[0]
        assert call_args[0] == "task-001"
        assert call_args[1] == {"ok": True}
