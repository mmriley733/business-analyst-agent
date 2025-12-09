"""
Tests for Unified Agent Runner (Phase 5.3)

TDD RED Phase: Writing tests before implementation.
These tests define the expected behavior of the AgentRunner system.
"""

import pytest
from datetime import datetime
from unittest.mock import Mock, MagicMock, patch, AsyncMock
import asyncio
import time


# =============================================================================
# TEST: AgentRunner Core
# =============================================================================

class TestAgentRunnerCore:
    """Tests for core AgentRunner functionality."""

    def test_runner_creation(self):
        """AgentRunner should initialize with registry and queue."""
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        registry = AgentRegistry()
        queue = TaskQueue()

        runner = AgentRunner(registry=registry, queue=queue)

        assert runner.registry is registry
        assert runner.queue is queue
        assert runner.is_running is False

    def test_runner_default_concurrency(self):
        """AgentRunner should have default concurrency limit."""
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        runner = AgentRunner(
            registry=AgentRegistry(),
            queue=TaskQueue()
        )

        assert runner.max_concurrent > 0

    def test_runner_custom_concurrency(self):
        """AgentRunner should accept custom concurrency limit."""
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        runner = AgentRunner(
            registry=AgentRegistry(),
            queue=TaskQueue(),
            max_concurrent=5
        )

        assert runner.max_concurrent == 5


# =============================================================================
# TEST: Agent Lifecycle
# =============================================================================

class TestAgentLifecycle:
    """Tests for agent lifecycle management."""

    def test_register_agent_handler(self):
        """Should register a handler function for an agent."""
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        runner = AgentRunner(AgentRegistry(), TaskQueue())

        def my_handler(task):
            return {"result": "done"}

        runner.register_handler("dev-coder", my_handler)

        assert "dev-coder" in runner.handlers

    def test_register_async_handler(self):
        """Should register an async handler function."""
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        runner = AgentRunner(AgentRegistry(), TaskQueue())

        async def async_handler(task):
            return {"result": "done"}

        runner.register_handler("dev-coder", async_handler)

        assert "dev-coder" in runner.handlers

    def test_get_active_agents(self):
        """Should return list of agents currently executing tasks."""
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        runner = AgentRunner(AgentRegistry(), TaskQueue())

        # Initially no active agents
        assert len(runner.get_active_agents()) == 0

    def test_get_agent_status(self):
        """Should return status of a specific agent."""
        from agent_runner import AgentRunner, AgentExecutionStatus
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        registry = AgentRegistry()
        registry.load_default_agents()

        runner = AgentRunner(registry, TaskQueue())

        status = runner.get_agent_status("dev-coder")

        assert status is not None
        assert status.agent_id == "dev-coder"
        assert status.state == AgentExecutionStatus.IDLE


# =============================================================================
# TEST: Task Execution
# =============================================================================

class TestTaskExecution:
    """Tests for task execution."""

    def test_execute_task_sync(self):
        """Should execute a task with sync handler."""
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue, Task

        registry = AgentRegistry()
        registry.load_default_agents()
        queue = TaskQueue()

        runner = AgentRunner(registry, queue)

        # Register handler
        def handler(task):
            return {"processed": task.task_id}

        runner.register_handler("dev-coder", handler)

        # Create task
        task = Task("task-1", "Test task", ["coding"])

        # Execute
        result = runner.execute_task(task, "dev-coder")

        assert result is not None
        assert result["processed"] == "task-1"

    def test_execute_task_with_context(self):
        """Should pass execution context to handler."""
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue, Task

        registry = AgentRegistry()
        registry.load_default_agents()
        queue = TaskQueue()

        runner = AgentRunner(registry, queue)

        received_context = {}

        def handler(task, context=None):
            received_context.update(context or {})
            return {"ok": True}

        runner.register_handler("dev-coder", handler)

        task = Task("task-1", "Test", [])
        runner.execute_task(task, "dev-coder", context={"env": "test"})

        assert received_context.get("env") == "test"

    def test_execute_task_failure_handling(self):
        """Should handle task execution failures."""
        from agent_runner import AgentRunner, ExecutionError
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue, Task

        registry = AgentRegistry()
        registry.load_default_agents()
        queue = TaskQueue()

        runner = AgentRunner(registry, queue)

        def failing_handler(task):
            raise ValueError("Something went wrong")

        runner.register_handler("dev-coder", failing_handler)

        task = Task("task-1", "Test", [])

        with pytest.raises(ExecutionError) as exc_info:
            runner.execute_task(task, "dev-coder")

        assert "Something went wrong" in str(exc_info.value)

    def test_execute_task_timeout(self):
        """Should timeout long-running tasks."""
        from agent_runner import AgentRunner, ExecutionError
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue, Task

        registry = AgentRegistry()
        registry.load_default_agents()
        queue = TaskQueue()

        runner = AgentRunner(registry, queue, task_timeout=0.1)

        def slow_handler(task):
            time.sleep(1)
            return {"ok": True}

        runner.register_handler("dev-coder", slow_handler)

        task = Task("task-1", "Slow task", [])

        with pytest.raises(ExecutionError) as exc_info:
            runner.execute_task(task, "dev-coder")

        assert "timeout" in str(exc_info.value).lower()


# =============================================================================
# TEST: Concurrent Execution
# =============================================================================

class TestConcurrentExecution:
    """Tests for concurrent agent execution."""

    def test_concurrent_limit_respected(self):
        """Should not exceed max concurrent executions."""
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        runner = AgentRunner(
            AgentRegistry(),
            TaskQueue(),
            max_concurrent=2
        )

        assert runner.available_slots() == 2

    def test_slot_tracking(self):
        """Should track available execution slots."""
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        runner = AgentRunner(
            AgentRegistry(),
            TaskQueue(),
            max_concurrent=3
        )

        initial = runner.available_slots()
        assert initial == 3

        # Simulate taking slots
        runner._active_count = 2
        assert runner.available_slots() == 1


# =============================================================================
# TEST: Graceful Shutdown
# =============================================================================

class TestGracefulShutdown:
    """Tests for graceful shutdown."""

    def test_stop_sets_flag(self):
        """Stop should set running flag to False."""
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        runner = AgentRunner(AgentRegistry(), TaskQueue())
        runner._running = True

        runner.stop()

        assert runner.is_running is False

    def test_stop_with_timeout(self):
        """Stop should accept timeout for graceful shutdown."""
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        runner = AgentRunner(AgentRegistry(), TaskQueue())
        runner._running = True

        # Should complete quickly when no tasks running
        result = runner.stop(timeout=1.0)

        assert result is True
        assert runner.is_running is False

    def test_wait_for_completion(self):
        """Should wait for active tasks to complete."""
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        runner = AgentRunner(AgentRegistry(), TaskQueue())

        # No active tasks, should return immediately
        completed = runner.wait_for_completion(timeout=1.0)

        assert completed is True


# =============================================================================
# TEST: Execution Context
# =============================================================================

class TestExecutionContext:
    """Tests for execution context management."""

    def test_create_context(self):
        """Should create execution context for task."""
        from agent_runner import AgentRunner, ExecutionContext
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue, Task

        runner = AgentRunner(AgentRegistry(), TaskQueue())

        task = Task("task-1", "Test", ["coding"])
        context = runner.create_context(task, "dev-coder")

        assert isinstance(context, ExecutionContext)
        assert context.task_id == "task-1"
        assert context.agent_id == "dev-coder"

    def test_context_has_start_time(self):
        """Context should have start timestamp."""
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue, Task

        runner = AgentRunner(AgentRegistry(), TaskQueue())

        before = datetime.now()
        task = Task("task-1", "Test", [])
        context = runner.create_context(task, "dev-coder")
        after = datetime.now()

        assert context.started_at is not None
        assert before <= context.started_at <= after

    def test_context_tracks_state(self):
        """Context should track execution state."""
        from agent_runner import AgentRunner, ExecutionContext
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue, Task

        runner = AgentRunner(AgentRegistry(), TaskQueue())

        task = Task("task-1", "Test", [])
        context = runner.create_context(task, "dev-coder")

        assert context.state == "created"

        context.state = "running"
        assert context.state == "running"


# =============================================================================
# TEST: State Management
# =============================================================================

class TestStateManagement:
    """Tests for runner state management."""

    def test_get_state_summary(self):
        """Should return summary of runner state."""
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        registry = AgentRegistry()
        registry.load_default_agents()
        queue = TaskQueue()

        runner = AgentRunner(registry, queue, max_concurrent=4)

        state = runner.get_state()

        assert "is_running" in state
        assert "max_concurrent" in state
        assert "active_count" in state
        assert "available_slots" in state
        assert state["max_concurrent"] == 4

    def test_get_execution_history(self):
        """Should return history of executed tasks."""
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        runner = AgentRunner(AgentRegistry(), TaskQueue())

        history = runner.get_execution_history()

        assert isinstance(history, list)

    def test_clear_history(self):
        """Should clear execution history."""
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        runner = AgentRunner(AgentRegistry(), TaskQueue())

        runner.clear_history()

        assert len(runner.get_execution_history()) == 0


# =============================================================================
# TEST: Event Callbacks
# =============================================================================

class TestRunnerEvents:
    """Tests for runner event callbacks."""

    def test_on_task_started(self):
        """Should call callback when task starts."""
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue, Task

        registry = AgentRegistry()
        registry.load_default_agents()
        queue = TaskQueue()

        runner = AgentRunner(registry, queue)
        callback = Mock()
        runner.on_task_started(callback)

        def handler(task):
            return {"ok": True}

        runner.register_handler("dev-coder", handler)

        task = Task("task-1", "Test", [])
        runner.execute_task(task, "dev-coder")

        callback.assert_called_once()

    def test_on_task_completed(self):
        """Should call callback when task completes."""
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue, Task

        registry = AgentRegistry()
        registry.load_default_agents()
        queue = TaskQueue()

        runner = AgentRunner(registry, queue)
        callback = Mock()
        runner.on_task_completed(callback)

        def handler(task):
            return {"ok": True}

        runner.register_handler("dev-coder", handler)

        task = Task("task-1", "Test", [])
        runner.execute_task(task, "dev-coder")

        callback.assert_called_once()

    def test_on_task_failed(self):
        """Should call callback when task fails."""
        from agent_runner import AgentRunner, ExecutionError
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue, Task

        registry = AgentRegistry()
        registry.load_default_agents()
        queue = TaskQueue()

        runner = AgentRunner(registry, queue)
        callback = Mock()
        runner.on_task_failed(callback)

        def failing_handler(task):
            raise ValueError("Oops")

        runner.register_handler("dev-coder", failing_handler)

        task = Task("task-1", "Test", [])

        with pytest.raises(ExecutionError):
            runner.execute_task(task, "dev-coder")

        callback.assert_called_once()


# =============================================================================
# TEST: Integration with Registry and Queue
# =============================================================================

class TestIntegration:
    """Tests for integration with AgentRegistry and TaskQueue."""

    def test_auto_assign_from_queue(self):
        """Should auto-assign tasks from queue to available agents."""
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue, Task

        registry = AgentRegistry()
        registry.load_default_agents()
        registry.heartbeat("dev-coder")  # Make agent available

        queue = TaskQueue()
        queue.enqueue(Task("task-1", "Coding task", ["coding"]))

        runner = AgentRunner(registry, queue)

        def handler(task):
            return {"done": True}

        runner.register_handler("dev-coder", handler)

        # Process one task from queue
        result = runner.process_next()

        assert result is not None
        assert result["task_id"] == "task-1"

    def test_process_next_no_tasks(self):
        """Should return None when queue is empty."""
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        runner = AgentRunner(AgentRegistry(), TaskQueue())

        result = runner.process_next()

        assert result is None

    def test_process_next_no_capable_agent(self):
        """Should return None when no capable agent available."""
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue, Task

        registry = AgentRegistry()
        registry.load_default_agents()
        # No heartbeats, so no agents available

        queue = TaskQueue()
        queue.enqueue(Task("task-1", "Special task", ["special_capability"]))

        runner = AgentRunner(registry, queue)

        result = runner.process_next()

        assert result is None
