#!/usr/bin/env python3
"""
Unified Agent Runner - Phase 5.3

Manages agent lifecycles, concurrent execution, and task processing
for the AI Agent Suite orchestration.

Features:
- Agent handler registration
- Concurrent task execution with limits
- Graceful shutdown with timeout
- Execution context and state management
- Integration with AgentRegistry and TaskQueue

Usage:
    from agent_runner import AgentRunner
    from agent_registry import AgentRegistry
    from task_queue import TaskQueue

    registry = AgentRegistry()
    registry.load_default_agents()

    queue = TaskQueue()
    runner = AgentRunner(registry, queue, max_concurrent=4)

    # Register handlers
    runner.register_handler("dev-coder", my_handler)

    # Process tasks
    runner.process_next()
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict, Callable, Any, Union
import threading
import concurrent.futures
import time
import inspect

from agent_registry import AgentRegistry, AgentStatus
from task_queue import TaskQueue, Task, TaskStatus


# =============================================================================
# ENUMS
# =============================================================================

class AgentExecutionStatus(Enum):
    """Execution status of an agent."""
    IDLE = "idle"
    RUNNING = "running"
    STOPPING = "stopping"
    ERROR = "error"


# =============================================================================
# EXCEPTIONS
# =============================================================================

class ExecutionError(Exception):
    """Error during task execution."""
    pass


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class ExecutionContext:
    """Context for a task execution."""
    task_id: str
    agent_id: str
    started_at: datetime = field(default_factory=datetime.now)
    state: str = "created"
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentStatusInfo:
    """Status information for an agent."""
    agent_id: str
    state: AgentExecutionStatus
    current_task: Optional[str] = None
    tasks_completed: int = 0
    tasks_failed: int = 0
    last_activity: Optional[datetime] = None


@dataclass
class ExecutionResult:
    """Result of a task execution."""
    task_id: str
    agent_id: str
    success: bool
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration: float = 0.0


# =============================================================================
# AGENT RUNNER
# =============================================================================

class AgentRunner:
    """
    Unified runner for managing agent lifecycles and task execution.

    Thread-safe implementation supporting concurrent task execution.
    """

    def __init__(
        self,
        registry: AgentRegistry,
        queue: TaskQueue,
        max_concurrent: int = 4,
        task_timeout: float = 300.0
    ):
        """
        Initialize the agent runner.

        Args:
            registry: Agent registry for agent lookup
            queue: Task queue for task management
            max_concurrent: Maximum concurrent executions
            task_timeout: Default task timeout in seconds
        """
        self.registry = registry
        self.queue = queue
        self.max_concurrent = max_concurrent
        self.task_timeout = task_timeout

        self._running = False
        self._active_count = 0
        self._lock = threading.RLock()

        # Handler functions for each agent
        self.handlers: Dict[str, Callable] = {}

        # Agent status tracking
        self._agent_status: Dict[str, AgentStatusInfo] = {}

        # Execution history
        self._history: List[ExecutionResult] = []

        # Event callbacks
        self._on_started_callbacks: List[Callable] = []
        self._on_completed_callbacks: List[Callable] = []
        self._on_failed_callbacks: List[Callable] = []

        # Thread pool for concurrent execution
        self._executor = concurrent.futures.ThreadPoolExecutor(
            max_workers=max_concurrent
        )

    @property
    def is_running(self) -> bool:
        """Check if runner is running."""
        return self._running

    # -------------------------------------------------------------------------
    # Handler Registration
    # -------------------------------------------------------------------------

    def register_handler(
        self,
        agent_id: str,
        handler: Callable[[Task], Dict[str, Any]]
    ) -> None:
        """
        Register a handler function for an agent.

        Args:
            agent_id: ID of the agent
            handler: Function to handle tasks (sync or async)
        """
        with self._lock:
            self.handlers[agent_id] = handler

            # Initialize status if not exists
            if agent_id not in self._agent_status:
                self._agent_status[agent_id] = AgentStatusInfo(
                    agent_id=agent_id,
                    state=AgentExecutionStatus.IDLE
                )

    # -------------------------------------------------------------------------
    # Agent Status
    # -------------------------------------------------------------------------

    def get_active_agents(self) -> List[str]:
        """Get list of agents currently executing tasks."""
        with self._lock:
            return [
                agent_id for agent_id, status in self._agent_status.items()
                if status.state == AgentExecutionStatus.RUNNING
            ]

    def get_agent_status(self, agent_id: str) -> Optional[AgentStatusInfo]:
        """Get status of a specific agent."""
        with self._lock:
            # Create default status if agent exists in registry
            if agent_id not in self._agent_status:
                agent = self.registry.get(agent_id)
                if agent:
                    self._agent_status[agent_id] = AgentStatusInfo(
                        agent_id=agent_id,
                        state=AgentExecutionStatus.IDLE
                    )

            return self._agent_status.get(agent_id)

    # -------------------------------------------------------------------------
    # Task Execution
    # -------------------------------------------------------------------------

    def execute_task(
        self,
        task: Task,
        agent_id: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Execute a task with the specified agent's handler.

        Args:
            task: Task to execute
            agent_id: ID of agent to use
            context: Optional execution context

        Returns:
            Result from handler

        Raises:
            ExecutionError: If execution fails
        """
        handler = self.handlers.get(agent_id)
        if not handler:
            raise ExecutionError(f"No handler registered for agent: {agent_id}")

        # Create execution context
        exec_context = self.create_context(task, agent_id)
        exec_context.state = "running"

        # Update agent status
        with self._lock:
            if agent_id in self._agent_status:
                self._agent_status[agent_id].state = AgentExecutionStatus.RUNNING
                self._agent_status[agent_id].current_task = task.task_id
            self._active_count += 1

        # Fire started callback
        for callback in self._on_started_callbacks:
            try:
                callback(task.task_id, agent_id)
            except Exception:
                pass

        start_time = datetime.now()
        result = None
        error = None

        try:
            # Check if handler accepts context
            sig = inspect.signature(handler)
            if 'context' in sig.parameters:
                # Execute with timeout
                future = self._executor.submit(handler, task, context=context or {})
            else:
                future = self._executor.submit(handler, task)

            try:
                result = future.result(timeout=self.task_timeout)
            except concurrent.futures.TimeoutError:
                future.cancel()
                raise ExecutionError(f"Task {task.task_id} timeout after {self.task_timeout}s")

            # Fire completed callback
            for callback in self._on_completed_callbacks:
                try:
                    callback(task.task_id, agent_id, result)
                except Exception:
                    pass

            # Update agent status
            with self._lock:
                if agent_id in self._agent_status:
                    self._agent_status[agent_id].tasks_completed += 1
                    self._agent_status[agent_id].last_activity = datetime.now()

            return result

        except ExecutionError:
            raise

        except Exception as e:
            error = str(e)

            # Fire failed callback
            for callback in self._on_failed_callbacks:
                try:
                    callback(task.task_id, agent_id, error)
                except Exception:
                    pass

            # Update agent status
            with self._lock:
                if agent_id in self._agent_status:
                    self._agent_status[agent_id].tasks_failed += 1
                    self._agent_status[agent_id].last_activity = datetime.now()

            raise ExecutionError(f"Task {task.task_id} failed: {error}")

        finally:
            # Record history
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()

            exec_result = ExecutionResult(
                task_id=task.task_id,
                agent_id=agent_id,
                success=error is None,
                result=result,
                error=error,
                started_at=start_time,
                completed_at=end_time,
                duration=duration
            )

            with self._lock:
                self._history.append(exec_result)
                self._active_count -= 1

                if agent_id in self._agent_status:
                    self._agent_status[agent_id].state = AgentExecutionStatus.IDLE
                    self._agent_status[agent_id].current_task = None

            exec_context.state = "completed" if error is None else "failed"

    def create_context(self, task: Task, agent_id: str) -> ExecutionContext:
        """Create execution context for a task."""
        return ExecutionContext(
            task_id=task.task_id,
            agent_id=agent_id,
            started_at=datetime.now(),
            state="created"
        )

    # -------------------------------------------------------------------------
    # Concurrent Execution
    # -------------------------------------------------------------------------

    def available_slots(self) -> int:
        """Get number of available execution slots."""
        with self._lock:
            return max(0, self.max_concurrent - self._active_count)

    # -------------------------------------------------------------------------
    # Queue Processing
    # -------------------------------------------------------------------------

    def process_next(self) -> Optional[Dict[str, Any]]:
        """
        Process the next task from the queue.

        Returns:
            Result dict with task_id and result, or None if no task processed
        """
        # Find next assignable task
        task = self.queue.peek()
        if not task:
            return None

        # Find capable available agent
        capable_agents = self.registry.find_by_capabilities(task.required_capabilities)
        available_agent = None

        for agent in capable_agents:
            if self.registry.check_health(agent.agent_id) == AgentStatus.AVAILABLE:
                if agent.agent_id in self.handlers:
                    available_agent = agent
                    break

        if not available_agent:
            return None

        # Dequeue and execute
        task = self.queue.dequeue()
        if not task:
            return None

        try:
            result = self.execute_task(task, available_agent.agent_id)
            return {
                "task_id": task.task_id,
                "agent_id": available_agent.agent_id,
                "result": result
            }
        except ExecutionError:
            return None

    # -------------------------------------------------------------------------
    # Lifecycle
    # -------------------------------------------------------------------------

    def start(self) -> None:
        """Start the runner."""
        with self._lock:
            self._running = True

    def stop(self, timeout: float = 30.0) -> bool:
        """
        Stop the runner gracefully.

        Args:
            timeout: Maximum time to wait for active tasks

        Returns:
            True if stopped cleanly, False if timeout
        """
        with self._lock:
            self._running = False

        # Wait for active tasks
        return self.wait_for_completion(timeout)

    def wait_for_completion(self, timeout: float = 30.0) -> bool:
        """
        Wait for all active tasks to complete.

        Args:
            timeout: Maximum time to wait

        Returns:
            True if all tasks completed, False if timeout
        """
        start = time.time()
        while time.time() - start < timeout:
            with self._lock:
                if self._active_count == 0:
                    return True
            time.sleep(0.1)
        return self._active_count == 0

    # -------------------------------------------------------------------------
    # State Management
    # -------------------------------------------------------------------------

    def get_state(self) -> Dict[str, Any]:
        """Get summary of runner state."""
        with self._lock:
            return {
                "is_running": self._running,
                "max_concurrent": self.max_concurrent,
                "active_count": self._active_count,
                "available_slots": self.available_slots(),
                "registered_handlers": list(self.handlers.keys()),
                "history_size": len(self._history),
            }

    def get_execution_history(self, limit: int = 100) -> List[ExecutionResult]:
        """Get execution history."""
        with self._lock:
            return list(self._history[-limit:])

    def clear_history(self) -> None:
        """Clear execution history."""
        with self._lock:
            self._history.clear()

    # -------------------------------------------------------------------------
    # Event Callbacks
    # -------------------------------------------------------------------------

    def on_task_started(self, callback: Callable[[str, str], None]) -> None:
        """Register callback for task started event."""
        self._on_started_callbacks.append(callback)

    def on_task_completed(self, callback: Callable[[str, str, Any], None]) -> None:
        """Register callback for task completed event."""
        self._on_completed_callbacks.append(callback)

    def on_task_failed(self, callback: Callable[[str, str, str], None]) -> None:
        """Register callback for task failed event."""
        self._on_failed_callbacks.append(callback)

    # -------------------------------------------------------------------------
    # Cleanup
    # -------------------------------------------------------------------------

    def shutdown(self) -> None:
        """Shutdown the runner and cleanup resources."""
        self.stop()
        self._executor.shutdown(wait=True)

    def __repr__(self) -> str:
        return f"AgentRunner(max={self.max_concurrent}, active={self._active_count})"


# =============================================================================
# CLI
# =============================================================================

def demo():
    """Demonstrate the agent runner."""
    print("\n" + "=" * 60)
    print("Unified Agent Runner Demo")
    print("=" * 60)

    # Setup
    registry = AgentRegistry()
    registry.load_default_agents()
    queue = TaskQueue()

    runner = AgentRunner(registry, queue, max_concurrent=4)

    print(f"\n✓ Created runner with {runner.max_concurrent} concurrent slots")

    # Register handlers
    def coding_handler(task, context=None):
        print(f"  [Dev] Processing: {task.name}")
        time.sleep(0.1)  # Simulate work
        return {"lines_written": 100, "tests_passed": True}

    def security_handler(task, context=None):
        print(f"  [Sage] Scanning: {task.name}")
        time.sleep(0.1)
        return {"vulnerabilities": 0, "clean": True}

    runner.register_handler("dev-coder", coding_handler)
    runner.register_handler("sage-python-security", security_handler)

    print(f"✓ Registered {len(runner.handlers)} handlers")

    # Add tasks to queue
    queue.enqueue(Task("t1", "Write feature code", ["coding", "python"]))
    queue.enqueue(Task("t2", "Security scan", ["python_security"]))
    queue.enqueue(Task("t3", "Another coding task", ["coding"]))

    print(f"✓ Added {queue.size()} tasks to queue")

    # Make agents available
    registry.heartbeat("dev-coder")
    registry.heartbeat("sage-python-security")

    print("\n## Processing Tasks")

    # Process tasks
    while True:
        result = runner.process_next()
        if not result:
            break
        print(f"  ✓ {result['task_id']} completed by {result['agent_id']}")

    # Show state
    print("\n## Runner State")
    state = runner.get_state()
    print(f"  Active: {state['active_count']}")
    print(f"  History: {state['history_size']} executions")

    # Show history
    print("\n## Execution History")
    for exec_result in runner.get_execution_history():
        status = "✓" if exec_result.success else "✗"
        print(f"  {status} {exec_result.task_id} ({exec_result.duration:.2f}s)")

    runner.shutdown()
    print("\n✓ Runner shutdown complete")


def main():
    """CLI entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Unified Agent Runner")
    parser.add_argument("--demo", action="store_true", help="Run demo")

    args = parser.parse_args()

    if args.demo or not any(vars(args).values()):
        demo()


if __name__ == "__main__":
    main()
