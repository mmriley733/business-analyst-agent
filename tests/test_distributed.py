"""
Tests for Distributed Execution (Phase 7.3)

TDD RED Phase: Writing tests before implementation.
These tests define the expected behavior of the distributed execution system.
"""

import pytest
import time
from datetime import datetime
from unittest.mock import Mock, patch


# =============================================================================
# TEST: Redis-backed Task Queue
# =============================================================================

class TestRedisTaskQueue:
    """Tests for Redis-backed task queue."""

    def test_create_redis_queue(self):
        """Should create Redis-backed queue."""
        from distributed import RedisTaskQueue

        # Use mock Redis for testing
        queue = RedisTaskQueue(redis_url="redis://localhost:6379", mock=True)

        assert queue is not None

    def test_enqueue_to_redis(self):
        """Should enqueue task to Redis."""
        from distributed import RedisTaskQueue
        from task_queue import Task

        queue = RedisTaskQueue(redis_url="redis://localhost:6379", mock=True)
        task = Task(task_id="redis-task-1", name="Test task", required_capabilities=[])

        queue.enqueue(task)

        assert queue.size() == 1

    def test_dequeue_from_redis(self):
        """Should dequeue task from Redis."""
        from distributed import RedisTaskQueue
        from task_queue import Task

        queue = RedisTaskQueue(redis_url="redis://localhost:6379", mock=True)
        task = Task(task_id="redis-task-2", name="Test task", required_capabilities=[])
        queue.enqueue(task)

        dequeued = queue.dequeue()

        assert dequeued is not None
        assert dequeued.task_id == "redis-task-2"

    def test_redis_queue_persistence(self):
        """Tasks should persist in Redis across queue instances."""
        from distributed import RedisTaskQueue, MockRedis
        from task_queue import Task

        # Shared mock Redis
        mock_redis = MockRedis()

        queue1 = RedisTaskQueue(redis_url="redis://localhost:6379", mock=True, redis_client=mock_redis)
        task = Task(task_id="persist-task", name="Persisted", required_capabilities=[])
        queue1.enqueue(task)

        # New queue instance with same Redis
        queue2 = RedisTaskQueue(redis_url="redis://localhost:6379", mock=True, redis_client=mock_redis)

        assert queue2.size() >= 1

    def test_redis_queue_priority(self):
        """Should respect task priority in Redis queue."""
        from distributed import RedisTaskQueue
        from task_queue import Task, TaskPriority

        queue = RedisTaskQueue(redis_url="redis://localhost:6379", mock=True)

        low = Task(task_id="low", name="Low", required_capabilities=[], priority=TaskPriority.LOW)
        high = Task(task_id="high", name="High", required_capabilities=[], priority=TaskPriority.HIGH)

        queue.enqueue(low)
        queue.enqueue(high)

        first = queue.dequeue()
        assert first.task_id == "high"


# =============================================================================
# TEST: Worker Node
# =============================================================================

class TestWorkerNode:
    """Tests for distributed worker nodes."""

    def test_create_worker(self):
        """Should create a worker node."""
        from distributed import WorkerNode

        worker = WorkerNode(worker_id="worker-1", capabilities=["coding", "analysis"])

        assert worker is not None
        assert worker.worker_id == "worker-1"
        assert "coding" in worker.capabilities

    def test_worker_registration(self):
        """Should register worker with coordinator."""
        from distributed import WorkerNode, Coordinator

        coordinator = Coordinator()
        worker = WorkerNode(worker_id="worker-2", capabilities=["coding"])

        worker.register(coordinator)

        workers = coordinator.list_workers()
        assert "worker-2" in [w.worker_id for w in workers]

    def test_worker_heartbeat(self):
        """Should send heartbeats to coordinator."""
        from distributed import WorkerNode, Coordinator

        coordinator = Coordinator()
        worker = WorkerNode(worker_id="worker-3", capabilities=["coding"])
        worker.register(coordinator)

        worker.send_heartbeat()

        status = coordinator.get_worker_status("worker-3")
        assert status.is_alive()

    def test_worker_execute_task(self):
        """Should execute assigned task."""
        from distributed import WorkerNode
        from task_queue import Task

        worker = WorkerNode(worker_id="worker-4", capabilities=["coding"])

        # Register a handler
        results = []
        def handler(task, context):
            results.append(task.task_id)
            return {"status": "done"}

        worker.register_handler("coding", handler)

        task = Task(task_id="exec-task", name="Execute", required_capabilities=["coding"])
        result = worker.execute(task)

        assert "exec-task" in results
        assert result["status"] == "done"

    def test_worker_graceful_shutdown(self):
        """Should handle graceful shutdown."""
        from distributed import WorkerNode, Coordinator

        coordinator = Coordinator()
        worker = WorkerNode(worker_id="worker-5", capabilities=["coding"])
        worker.register(coordinator)

        worker.shutdown()

        status = coordinator.get_worker_status("worker-5")
        assert status.is_shutdown()


# =============================================================================
# TEST: Coordinator
# =============================================================================

class TestCoordinator:
    """Tests for the distributed coordinator."""

    def test_create_coordinator(self):
        """Should create coordinator."""
        from distributed import Coordinator

        coordinator = Coordinator()

        assert coordinator is not None

    def test_coordinator_tracks_workers(self):
        """Should track registered workers."""
        from distributed import Coordinator, WorkerNode

        coordinator = Coordinator()
        worker1 = WorkerNode(worker_id="w1", capabilities=["a"])
        worker2 = WorkerNode(worker_id="w2", capabilities=["b"])

        worker1.register(coordinator)
        worker2.register(coordinator)

        workers = coordinator.list_workers()
        assert len(workers) == 2

    def test_coordinator_removes_dead_workers(self):
        """Should remove workers that stop sending heartbeats."""
        from distributed import Coordinator, WorkerNode

        coordinator = Coordinator(heartbeat_timeout=0.1)  # 100ms timeout
        worker = WorkerNode(worker_id="w-dead", capabilities=["a"])
        worker.register(coordinator)

        # Simulate time passing without heartbeat
        time.sleep(0.2)
        coordinator.cleanup_dead_workers()

        workers = coordinator.list_workers()
        assert len(workers) == 0

    def test_coordinator_assigns_task_to_capable_worker(self):
        """Should assign task to worker with matching capabilities."""
        from distributed import Coordinator, WorkerNode
        from task_queue import Task

        coordinator = Coordinator()
        worker = WorkerNode(worker_id="capable", capabilities=["security"])
        worker.register(coordinator)

        task = Task(task_id="sec-task", name="Security scan", required_capabilities=["security"])

        assigned_worker = coordinator.assign_task(task)

        assert assigned_worker is not None
        assert assigned_worker.worker_id == "capable"

    def test_coordinator_no_capable_worker(self):
        """Should return None if no worker has required capabilities."""
        from distributed import Coordinator, WorkerNode
        from task_queue import Task

        coordinator = Coordinator()
        worker = WorkerNode(worker_id="coder", capabilities=["coding"])
        worker.register(coordinator)

        task = Task(task_id="infra-task", name="Deploy", required_capabilities=["infrastructure"])

        assigned_worker = coordinator.assign_task(task)

        assert assigned_worker is None


# =============================================================================
# TEST: Load Balancing
# =============================================================================

class TestLoadBalancing:
    """Tests for load balancing across workers."""

    def test_round_robin_assignment(self):
        """Should distribute tasks using round-robin."""
        from distributed import Coordinator, WorkerNode, LoadBalancer
        from task_queue import Task

        coordinator = Coordinator()
        lb = LoadBalancer(coordinator, strategy="round_robin")

        w1 = WorkerNode(worker_id="rr-1", capabilities=["coding"])
        w2 = WorkerNode(worker_id="rr-2", capabilities=["coding"])
        w1.register(coordinator)
        w2.register(coordinator)

        task1 = Task(task_id="t1", name="Task 1", required_capabilities=["coding"])
        task2 = Task(task_id="t2", name="Task 2", required_capabilities=["coding"])
        task3 = Task(task_id="t3", name="Task 3", required_capabilities=["coding"])

        assigned1 = lb.assign(task1)
        assigned2 = lb.assign(task2)
        assigned3 = lb.assign(task3)

        # Should alternate between workers
        assert assigned1.worker_id != assigned2.worker_id
        assert assigned1.worker_id == assigned3.worker_id

    def test_least_loaded_assignment(self):
        """Should assign to least loaded worker."""
        from distributed import Coordinator, WorkerNode, LoadBalancer
        from task_queue import Task

        coordinator = Coordinator()
        lb = LoadBalancer(coordinator, strategy="least_loaded")

        w1 = WorkerNode(worker_id="ll-1", capabilities=["coding"])
        w2 = WorkerNode(worker_id="ll-2", capabilities=["coding"])
        w1.register(coordinator)
        w2.register(coordinator)

        # Simulate w1 having load
        w1.current_load = 5
        w2.current_load = 1

        task = Task(task_id="t-load", name="Task", required_capabilities=["coding"])
        assigned = lb.assign(task)

        assert assigned.worker_id == "ll-2"

    def test_capability_aware_balancing(self):
        """Should only consider workers with matching capabilities."""
        from distributed import Coordinator, WorkerNode, LoadBalancer
        from task_queue import Task

        coordinator = Coordinator()
        lb = LoadBalancer(coordinator, strategy="round_robin")

        w1 = WorkerNode(worker_id="coder", capabilities=["coding"])
        w2 = WorkerNode(worker_id="security", capabilities=["security"])
        w1.register(coordinator)
        w2.register(coordinator)

        task = Task(task_id="code-task", name="Code", required_capabilities=["coding"])
        assigned = lb.assign(task)

        assert assigned.worker_id == "coder"


# =============================================================================
# TEST: Agent Scaling
# =============================================================================

class TestAgentScaling:
    """Tests for scaling agent instances."""

    def test_scale_up_agents(self):
        """Should scale up agent instances."""
        from distributed import AgentScaler, Coordinator

        coordinator = Coordinator()
        scaler = AgentScaler(coordinator)

        initial_count = len(coordinator.list_workers())

        scaler.scale_up("coding", count=2)

        # Should have more workers
        workers = coordinator.list_workers()
        coding_workers = [w for w in workers if "coding" in w.capabilities]
        assert len(coding_workers) >= 2

    def test_scale_down_agents(self):
        """Should scale down agent instances."""
        from distributed import AgentScaler, Coordinator, WorkerNode

        coordinator = Coordinator()
        scaler = AgentScaler(coordinator)

        # Add some workers
        for i in range(3):
            w = WorkerNode(worker_id=f"scale-{i}", capabilities=["coding"])
            w.register(coordinator)

        scaler.scale_down("coding", count=2)

        workers = coordinator.list_workers()
        coding_workers = [w for w in workers if "coding" in w.capabilities]
        assert len(coding_workers) == 1

    def test_auto_scale_based_on_queue_depth(self):
        """Should auto-scale based on queue depth."""
        from distributed import AgentScaler, Coordinator, RedisTaskQueue
        from task_queue import Task

        coordinator = Coordinator()
        queue = RedisTaskQueue(redis_url="redis://localhost:6379", mock=True)
        scaler = AgentScaler(coordinator, queue=queue)

        # Add many tasks
        for i in range(10):
            queue.enqueue(Task(task_id=f"auto-{i}", name=f"Task {i}", required_capabilities=["coding"]))

        scaler.auto_scale(capability="coding", min_workers=1, max_workers=5, tasks_per_worker=3)

        # Should have scaled up
        workers = coordinator.list_workers()
        coding_workers = [w for w in workers if "coding" in w.capabilities]
        assert len(coding_workers) >= 3  # 10 tasks / 3 per worker = at least 3 workers


# =============================================================================
# TEST: Distributed Workflow Execution
# =============================================================================

class TestDistributedWorkflow:
    """Tests for distributed workflow execution."""

    def test_distributed_workflow_execution(self):
        """Should execute workflow steps on distributed workers."""
        from distributed import DistributedWorkflowEngine, Coordinator, WorkerNode
        from workflow_engine import Workflow, WorkflowStep

        coordinator = Coordinator()
        engine = DistributedWorkflowEngine(coordinator)

        # Add workers
        coder = WorkerNode(worker_id="dist-coder", capabilities=["coding"])
        reviewer = WorkerNode(worker_id="dist-reviewer", capabilities=["review"])
        coder.register(coordinator)
        reviewer.register(coordinator)

        # Register handlers
        coder.register_handler("coding", lambda t, c: {"code": "done"})
        reviewer.register_handler("review", lambda t, c: {"review": "approved"})

        workflow = Workflow(
            name="distributed-flow",
            steps=[
                WorkflowStep(name="code", agent="coder", task="Write code", required_capabilities=["coding"]),
                WorkflowStep(name="review", agent="reviewer", task="Review code", required_capabilities=["review"], depends_on=["code"])
            ]
        )

        engine.register_workflow(workflow)
        exec_id = engine.start("distributed-flow")

        # Wait for completion
        time.sleep(0.5)

        status = engine.get_status(exec_id)
        assert status.is_completed() or status.is_running()

    def test_workflow_step_retry_on_worker_failure(self):
        """Should retry step if worker fails."""
        from distributed import DistributedWorkflowEngine, Coordinator, WorkerNode
        from workflow_engine import Workflow, WorkflowStep

        coordinator = Coordinator()
        engine = DistributedWorkflowEngine(coordinator, max_retries=2)

        # Worker that fails first time
        worker = WorkerNode(worker_id="flaky", capabilities=["flaky"])
        worker.register(coordinator)

        call_count = [0]
        def flaky_handler(task, ctx):
            call_count[0] += 1
            if call_count[0] == 1:
                raise Exception("Temporary failure")
            return {"status": "ok"}

        worker.register_handler("flaky", flaky_handler)

        workflow = Workflow(
            name="retry-flow",
            steps=[WorkflowStep(name="flaky-step", agent="flaky", task="Do it", required_capabilities=["flaky"])]
        )

        engine.register_workflow(workflow)
        exec_id = engine.start("retry-flow")

        time.sleep(0.5)

        # Should have retried
        assert call_count[0] >= 2
