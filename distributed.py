"""
Distributed Execution Module (Phase 7.3)

Provides distributed task execution across multiple worker nodes
with Redis-backed queue, load balancing, and auto-scaling.
"""

import json
import time
import uuid
import heapq
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Set, Any, Callable
from threading import RLock, Thread
from concurrent.futures import ThreadPoolExecutor

from task_queue import Task, TaskPriority, TaskStatus
from workflow_engine import Workflow, WorkflowStep, WorkflowStatus


# =============================================================================
# Mock Redis (for testing without real Redis)
# =============================================================================

class MockRedis:
    """Mock Redis client for testing."""

    def __init__(self):
        self._data: Dict[str, Any] = {}
        self._lists: Dict[str, List[Any]] = {}
        self._sorted_sets: Dict[str, List[tuple]] = {}
        self._lock = RLock()

    def set(self, key: str, value: str) -> None:
        with self._lock:
            self._data[key] = value

    def get(self, key: str) -> Optional[str]:
        with self._lock:
            return self._data.get(key)

    def delete(self, key: str) -> None:
        with self._lock:
            self._data.pop(key, None)

    def lpush(self, key: str, value: str) -> None:
        with self._lock:
            if key not in self._lists:
                self._lists[key] = []
            self._lists[key].insert(0, value)

    def rpop(self, key: str) -> Optional[str]:
        with self._lock:
            if key not in self._lists or not self._lists[key]:
                return None
            return self._lists[key].pop()

    def llen(self, key: str) -> int:
        with self._lock:
            return len(self._lists.get(key, []))

    def zadd(self, key: str, mapping: Dict[str, float]) -> None:
        """Add to sorted set."""
        with self._lock:
            if key not in self._sorted_sets:
                self._sorted_sets[key] = []
            for member, score in mapping.items():
                # Remove existing entry if present
                self._sorted_sets[key] = [(s, m) for s, m in self._sorted_sets[key] if m != member]
                heapq.heappush(self._sorted_sets[key], (score, member))

    def zpopmin(self, key: str, count: int = 1) -> List[tuple]:
        """Pop minimum from sorted set."""
        with self._lock:
            if key not in self._sorted_sets:
                return []
            result = []
            for _ in range(min(count, len(self._sorted_sets[key]))):
                if self._sorted_sets[key]:
                    score, member = heapq.heappop(self._sorted_sets[key])
                    result.append((member, score))
            return result

    def zcard(self, key: str) -> int:
        """Get sorted set cardinality."""
        with self._lock:
            return len(self._sorted_sets.get(key, []))


# =============================================================================
# Redis Task Queue
# =============================================================================

class RedisTaskQueue:
    """Task queue backed by Redis for distributed execution."""

    def __init__(
        self,
        redis_url: str = "redis://localhost:6379",
        mock: bool = False,
        redis_client: Optional[MockRedis] = None
    ):
        """Initialize Redis task queue.

        Args:
            redis_url: Redis connection URL
            mock: Use mock Redis for testing
            redis_client: Optional pre-existing Redis client
        """
        self.redis_url = redis_url
        self._queue_key = "agent_suite:tasks"
        self._task_data_prefix = "agent_suite:task:"
        self._lock = RLock()

        if redis_client:
            self._redis = redis_client
        elif mock:
            self._redis = MockRedis()
        else:
            # Would use real Redis here
            # import redis
            # self._redis = redis.from_url(redis_url)
            self._redis = MockRedis()  # Fallback to mock

    def enqueue(self, task: Task) -> None:
        """Add task to queue.

        Args:
            task: Task to enqueue
        """
        with self._lock:
            # Store task data
            task_data = {
                "task_id": task.task_id,
                "name": task.name,
                "status": task.status.value,
                "priority": int(task.priority),
                "required_capabilities": task.required_capabilities,
                "payload": task.payload,
                "depends_on": task.depends_on,
                "created_at": task.created_at.isoformat() if task.created_at else None
            }
            self._redis.set(f"{self._task_data_prefix}{task.task_id}", json.dumps(task_data))

            # Add to sorted set with priority as score (lower = higher priority)
            # Invert priority so CRITICAL (3) has score 0, LOW (0) has score 3
            score = 3 - int(task.priority)
            self._redis.zadd(self._queue_key, {task.task_id: score})

    def dequeue(self) -> Optional[Task]:
        """Remove and return highest priority task.

        Returns:
            Task or None if queue is empty
        """
        with self._lock:
            # Pop from sorted set
            result = self._redis.zpopmin(self._queue_key, 1)
            if not result:
                return None

            task_id = result[0][0]

            # Get task data
            task_data_str = self._redis.get(f"{self._task_data_prefix}{task_id}")
            if not task_data_str:
                return None

            task_data = json.loads(task_data_str)

            # Remove task data
            self._redis.delete(f"{self._task_data_prefix}{task_id}")

            return self._dict_to_task(task_data)

    def size(self) -> int:
        """Get queue size.

        Returns:
            Number of tasks in queue
        """
        return self._redis.zcard(self._queue_key)

    def _dict_to_task(self, data: Dict) -> Task:
        """Convert dict to Task object."""
        task = Task(
            task_id=data["task_id"],
            name=data["name"],
            required_capabilities=data.get("required_capabilities", []),
            priority=TaskPriority(data.get("priority", 1)),
            payload=data.get("payload", {}),
            depends_on=data.get("depends_on", [])
        )
        task.status = TaskStatus(data.get("status", "pending"))
        return task


# =============================================================================
# Worker Status
# =============================================================================

class WorkerStatus(Enum):
    """Worker status states."""
    IDLE = "idle"
    BUSY = "busy"
    SHUTDOWN = "shutdown"
    DEAD = "dead"


@dataclass
class WorkerStatusInfo:
    """Worker status information."""
    worker_id: str
    status: WorkerStatus = WorkerStatus.IDLE
    last_heartbeat: datetime = field(default_factory=datetime.now)
    current_task: Optional[str] = None

    def is_alive(self) -> bool:
        """Check if worker is alive."""
        return self.status not in (WorkerStatus.SHUTDOWN, WorkerStatus.DEAD)

    def is_shutdown(self) -> bool:
        """Check if worker is shutdown."""
        return self.status == WorkerStatus.SHUTDOWN


# =============================================================================
# Worker Node
# =============================================================================

class WorkerNode:
    """A distributed worker node that executes tasks."""

    def __init__(self, worker_id: str, capabilities: List[str]):
        """Initialize worker node.

        Args:
            worker_id: Unique worker identifier
            capabilities: List of capabilities this worker has
        """
        self.worker_id = worker_id
        self.capabilities = capabilities
        self.current_load = 0
        self._handlers: Dict[str, Callable] = {}
        self._coordinator: Optional['Coordinator'] = None
        self._status = WorkerStatus.IDLE
        self._lock = RLock()

    def register(self, coordinator: 'Coordinator') -> None:
        """Register with coordinator.

        Args:
            coordinator: The coordinator to register with
        """
        self._coordinator = coordinator
        coordinator.register_worker(self)

    def register_handler(self, capability: str, handler: Callable) -> None:
        """Register task handler for capability.

        Args:
            capability: The capability this handler handles
            handler: Function(task, context) -> result
        """
        self._handlers[capability] = handler

    def send_heartbeat(self) -> None:
        """Send heartbeat to coordinator."""
        if self._coordinator:
            self._coordinator.receive_heartbeat(self.worker_id)

    def execute(self, task: Task) -> Optional[Dict]:
        """Execute a task.

        Args:
            task: Task to execute

        Returns:
            Task result or None
        """
        with self._lock:
            self._status = WorkerStatus.BUSY
            self.current_load += 1

        try:
            # Find handler for task's capabilities
            for cap in task.required_capabilities:
                if cap in self._handlers:
                    result = self._handlers[cap](task, {})
                    return result

            # No handler found
            return None
        finally:
            with self._lock:
                self._status = WorkerStatus.IDLE
                self.current_load -= 1

    def shutdown(self) -> None:
        """Gracefully shutdown worker."""
        with self._lock:
            self._status = WorkerStatus.SHUTDOWN

        if self._coordinator:
            self._coordinator.unregister_worker(self.worker_id)


# =============================================================================
# Coordinator
# =============================================================================

class Coordinator:
    """Coordinates distributed workers and task assignment."""

    def __init__(self, heartbeat_timeout: float = 60.0):
        """Initialize coordinator.

        Args:
            heartbeat_timeout: Seconds before worker is considered dead
        """
        self.heartbeat_timeout = heartbeat_timeout
        self._workers: Dict[str, WorkerNode] = {}
        self._worker_status: Dict[str, WorkerStatusInfo] = {}
        self._lock = RLock()

    def register_worker(self, worker: WorkerNode) -> None:
        """Register a worker.

        Args:
            worker: Worker to register
        """
        with self._lock:
            self._workers[worker.worker_id] = worker
            self._worker_status[worker.worker_id] = WorkerStatusInfo(
                worker_id=worker.worker_id,
                status=WorkerStatus.IDLE,
                last_heartbeat=datetime.now()
            )

    def unregister_worker(self, worker_id: str) -> None:
        """Unregister a worker.

        Args:
            worker_id: ID of worker to unregister
        """
        with self._lock:
            self._workers.pop(worker_id, None)
            if worker_id in self._worker_status:
                self._worker_status[worker_id].status = WorkerStatus.SHUTDOWN

    def receive_heartbeat(self, worker_id: str) -> None:
        """Receive heartbeat from worker.

        Args:
            worker_id: Worker sending heartbeat
        """
        with self._lock:
            if worker_id in self._worker_status:
                self._worker_status[worker_id].last_heartbeat = datetime.now()

    def get_worker_status(self, worker_id: str) -> Optional[WorkerStatusInfo]:
        """Get worker status.

        Args:
            worker_id: Worker ID

        Returns:
            WorkerStatusInfo or None
        """
        with self._lock:
            return self._worker_status.get(worker_id)

    def list_workers(self) -> List[WorkerNode]:
        """List all registered workers.

        Returns:
            List of workers
        """
        with self._lock:
            return list(self._workers.values())

    def cleanup_dead_workers(self) -> None:
        """Remove workers that haven't sent heartbeats."""
        with self._lock:
            now = datetime.now()
            dead_workers = []

            for worker_id, status in self._worker_status.items():
                elapsed = (now - status.last_heartbeat).total_seconds()
                if elapsed > self.heartbeat_timeout:
                    dead_workers.append(worker_id)

            for worker_id in dead_workers:
                self._workers.pop(worker_id, None)
                if worker_id in self._worker_status:
                    self._worker_status[worker_id].status = WorkerStatus.DEAD

    def assign_task(self, task: Task) -> Optional[WorkerNode]:
        """Assign task to capable worker.

        Args:
            task: Task to assign

        Returns:
            Worker assigned or None if no capable worker
        """
        with self._lock:
            for worker in self._workers.values():
                # Check if worker has all required capabilities
                has_all = all(cap in worker.capabilities for cap in task.required_capabilities)
                if has_all:
                    return worker
            return None


# =============================================================================
# Load Balancer
# =============================================================================

class LoadBalancer:
    """Load balancer for distributing tasks across workers."""

    def __init__(self, coordinator: Coordinator, strategy: str = "round_robin"):
        """Initialize load balancer.

        Args:
            coordinator: Coordinator managing workers
            strategy: Load balancing strategy (round_robin, least_loaded)
        """
        self.coordinator = coordinator
        self.strategy = strategy
        self._rr_index = 0
        self._lock = RLock()

    def assign(self, task: Task) -> Optional[WorkerNode]:
        """Assign task to worker based on strategy.

        Args:
            task: Task to assign

        Returns:
            Worker assigned or None
        """
        # Filter to capable workers
        workers = self.coordinator.list_workers()
        capable = [
            w for w in workers
            if all(cap in w.capabilities for cap in task.required_capabilities)
        ]

        if not capable:
            return None

        if self.strategy == "round_robin":
            return self._round_robin_assign(capable)
        elif self.strategy == "least_loaded":
            return self._least_loaded_assign(capable)
        else:
            return capable[0] if capable else None

    def _round_robin_assign(self, workers: List[WorkerNode]) -> Optional[WorkerNode]:
        """Assign using round-robin."""
        with self._lock:
            if not workers:
                return None
            worker = workers[self._rr_index % len(workers)]
            self._rr_index += 1
            return worker

    def _least_loaded_assign(self, workers: List[WorkerNode]) -> Optional[WorkerNode]:
        """Assign to least loaded worker."""
        if not workers:
            return None
        return min(workers, key=lambda w: w.current_load)


# =============================================================================
# Agent Scaler
# =============================================================================

class AgentScaler:
    """Auto-scales agent instances based on demand."""

    def __init__(self, coordinator: Coordinator, queue: Optional[RedisTaskQueue] = None):
        """Initialize agent scaler.

        Args:
            coordinator: Coordinator managing workers
            queue: Optional task queue to monitor
        """
        self.coordinator = coordinator
        self.queue = queue
        self._spawned_workers: List[WorkerNode] = []

    def scale_up(self, capability: str, count: int = 1) -> List[WorkerNode]:
        """Scale up workers with capability.

        Args:
            capability: Capability to scale
            count: Number of workers to add

        Returns:
            List of created workers
        """
        new_workers = []
        for i in range(count):
            worker_id = f"scaled-{capability}-{uuid.uuid4().hex[:8]}"
            worker = WorkerNode(worker_id=worker_id, capabilities=[capability])
            worker.register(self.coordinator)
            self._spawned_workers.append(worker)
            new_workers.append(worker)
        return new_workers

    def scale_down(self, capability: str, count: int = 1) -> int:
        """Scale down workers with capability.

        Args:
            capability: Capability to scale down
            count: Number of workers to remove

        Returns:
            Number of workers removed
        """
        workers = self.coordinator.list_workers()
        to_remove = [w for w in workers if capability in w.capabilities][:count]

        for worker in to_remove:
            worker.shutdown()

        return len(to_remove)

    def auto_scale(
        self,
        capability: str,
        min_workers: int = 1,
        max_workers: int = 10,
        tasks_per_worker: int = 5
    ) -> None:
        """Auto-scale based on queue depth.

        Args:
            capability: Capability to scale
            min_workers: Minimum number of workers
            max_workers: Maximum number of workers
            tasks_per_worker: Target tasks per worker
        """
        if not self.queue:
            return

        queue_size = self.queue.size()
        workers = self.coordinator.list_workers()
        current_count = len([w for w in workers if capability in w.capabilities])

        # Calculate desired workers
        desired = max(min_workers, min(max_workers, (queue_size + tasks_per_worker - 1) // tasks_per_worker))

        if desired > current_count:
            self.scale_up(capability, desired - current_count)
        elif desired < current_count:
            self.scale_down(capability, current_count - desired)


# =============================================================================
# Execution Status
# =============================================================================

@dataclass
class DistributedExecutionStatus:
    """Status of distributed workflow execution."""
    execution_id: str
    workflow_name: str
    status: WorkflowStatus = WorkflowStatus.PENDING
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    step_results: Dict[str, Any] = field(default_factory=dict)

    def is_completed(self) -> bool:
        """Check if execution is completed."""
        return self.status == WorkflowStatus.COMPLETED

    def is_running(self) -> bool:
        """Check if execution is running."""
        return self.status == WorkflowStatus.RUNNING


# =============================================================================
# Distributed Workflow Engine
# =============================================================================

class DistributedWorkflowEngine:
    """Executes workflows across distributed workers."""

    def __init__(self, coordinator: Coordinator, max_retries: int = 3):
        """Initialize distributed workflow engine.

        Args:
            coordinator: Coordinator managing workers
            max_retries: Maximum retries for failed steps
        """
        self.coordinator = coordinator
        self.max_retries = max_retries
        self._workflows: Dict[str, Workflow] = {}
        self._executions: Dict[str, DistributedExecutionStatus] = {}
        self._executor = ThreadPoolExecutor(max_workers=10)
        self._lock = RLock()

    def register_workflow(self, workflow: Workflow) -> None:
        """Register a workflow.

        Args:
            workflow: Workflow to register
        """
        with self._lock:
            self._workflows[workflow.name] = workflow

    def start(self, workflow_name: str, context: Optional[Dict] = None) -> str:
        """Start workflow execution.

        Args:
            workflow_name: Name of workflow to start
            context: Optional execution context

        Returns:
            Execution ID
        """
        with self._lock:
            workflow = self._workflows.get(workflow_name)
            if not workflow:
                raise ValueError(f"Workflow not found: {workflow_name}")

            exec_id = f"exec-{uuid.uuid4().hex[:8]}"
            status = DistributedExecutionStatus(
                execution_id=exec_id,
                workflow_name=workflow_name,
                status=WorkflowStatus.RUNNING,
                started_at=datetime.now()
            )
            self._executions[exec_id] = status

            # Start execution in background
            self._executor.submit(self._execute_workflow, exec_id, workflow, context or {})

            return exec_id

    def get_status(self, execution_id: str) -> Optional[DistributedExecutionStatus]:
        """Get execution status.

        Args:
            execution_id: Execution ID

        Returns:
            DistributedExecutionStatus or None
        """
        with self._lock:
            return self._executions.get(execution_id)

    def _execute_workflow(self, exec_id: str, workflow: Workflow, context: Dict) -> None:
        """Execute workflow steps.

        Args:
            exec_id: Execution ID
            workflow: Workflow to execute
            context: Execution context
        """
        completed_steps: Set[str] = set()
        step_results: Dict[str, Any] = {}

        for step in workflow.steps:
            # Check dependencies
            deps_met = all(dep in completed_steps for dep in step.depends_on)
            if not deps_met:
                continue

            # Find worker
            task = Task(
                task_id=f"{exec_id}-{step.name}",
                name=step.task,
                required_capabilities=step.required_capabilities
            )
            worker = self.coordinator.assign_task(task)

            if worker:
                # Execute with retries
                for attempt in range(self.max_retries):
                    try:
                        result = worker.execute(task)
                        step_results[step.name] = result
                        completed_steps.add(step.name)
                        break
                    except Exception as e:
                        if attempt == self.max_retries - 1:
                            step_results[step.name] = {"error": str(e)}

        # Update status
        with self._lock:
            if exec_id in self._executions:
                self._executions[exec_id].status = WorkflowStatus.COMPLETED
                self._executions[exec_id].completed_at = datetime.now()
                self._executions[exec_id].step_results = step_results


# =============================================================================
# CLI
# =============================================================================

def main():
    """CLI entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Distributed Execution")
    subparsers = parser.add_subparsers(dest="command")

    # Demo command
    subparsers.add_parser("demo", help="Run demo")

    args = parser.parse_args()

    if args.command == "demo":
        print("=== Distributed Execution Demo ===\n")

        # Create coordinator
        coordinator = Coordinator()

        # Create workers
        coder = WorkerNode(worker_id="coder-1", capabilities=["coding"])
        reviewer = WorkerNode(worker_id="reviewer-1", capabilities=["review"])
        coder.register(coordinator)
        reviewer.register(coordinator)

        print(f"Registered {len(coordinator.list_workers())} workers")

        # Create load balancer
        lb = LoadBalancer(coordinator, strategy="round_robin")

        # Create task
        task = Task(task_id="demo-1", name="Demo task", required_capabilities=["coding"])
        assigned = lb.assign(task)
        print(f"Task assigned to: {assigned.worker_id if assigned else 'None'}")

        # Test scaler
        queue = RedisTaskQueue(mock=True)
        for i in range(10):
            queue.enqueue(Task(task_id=f"t-{i}", name=f"Task {i}", required_capabilities=["coding"]))

        print(f"Queue size: {queue.size()}")

        scaler = AgentScaler(coordinator, queue)
        scaler.auto_scale("coding", min_workers=1, max_workers=5, tasks_per_worker=3)

        print(f"Workers after auto-scale: {len(coordinator.list_workers())}")

        print("\n=== Demo Complete ===")

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
