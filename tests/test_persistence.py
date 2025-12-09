"""
Tests for Database Persistence (Phase 7.1)

TDD RED Phase: Writing tests before implementation.
These tests define the expected behavior of the persistence layer.
"""

import pytest
import tempfile
import os
from datetime import datetime


# =============================================================================
# TEST: Database Connection
# =============================================================================

class TestDatabaseConnection:
    """Tests for database connection management."""

    def test_create_sqlite_connection(self):
        """Should create SQLite database connection."""
        from persistence import Database

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            db = Database(f"sqlite:///{db_path}")

            assert db is not None
            assert db.is_connected()

            db.close()

    def test_create_in_memory_database(self):
        """Should support in-memory SQLite."""
        from persistence import Database

        db = Database("sqlite:///:memory:")

        assert db.is_connected()

        db.close()

    def test_initialize_schema(self):
        """Should create database schema."""
        from persistence import Database

        db = Database("sqlite:///:memory:")
        db.initialize_schema()

        # Check tables exist
        tables = db.get_tables()
        assert "tasks" in tables
        assert "workflows" in tables
        assert "executions" in tables
        assert "agents" in tables

        db.close()


# =============================================================================
# TEST: Task Persistence
# =============================================================================

class TestTaskPersistence:
    """Tests for task queue persistence."""

    def test_save_task(self):
        """Should save task to database."""
        from persistence import Database, TaskRepository
        from task_queue import Task, TaskPriority

        db = Database("sqlite:///:memory:")
        db.initialize_schema()
        repo = TaskRepository(db)

        task = Task(
            task_id="task-001",
            name="Test task",
            required_capabilities=["coding"],
            priority=TaskPriority.HIGH
        )

        repo.save(task)

        # Verify saved
        loaded = repo.get("task-001")
        assert loaded is not None
        assert loaded.name == "Test task"
        assert loaded.priority == TaskPriority.HIGH

        db.close()

    def test_update_task_status(self):
        """Should update task status."""
        from persistence import Database, TaskRepository
        from task_queue import Task, TaskStatus

        db = Database("sqlite:///:memory:")
        db.initialize_schema()
        repo = TaskRepository(db)

        task = Task(task_id="task-002", name="Update test", required_capabilities=[])
        repo.save(task)

        task.status = TaskStatus.COMPLETED
        repo.save(task)

        loaded = repo.get("task-002")
        assert loaded.status == TaskStatus.COMPLETED

        db.close()

    def test_list_tasks_by_status(self):
        """Should list tasks filtered by status."""
        from persistence import Database, TaskRepository
        from task_queue import Task, TaskStatus

        db = Database("sqlite:///:memory:")
        db.initialize_schema()
        repo = TaskRepository(db)

        t1 = Task(task_id="t1", name="Task 1", required_capabilities=[])
        t1.status = TaskStatus.PENDING
        t2 = Task(task_id="t2", name="Task 2", required_capabilities=[])
        t2.status = TaskStatus.COMPLETED
        t3 = Task(task_id="t3", name="Task 3", required_capabilities=[])
        t3.status = TaskStatus.PENDING
        repo.save(t1)
        repo.save(t2)
        repo.save(t3)

        pending = repo.list_by_status(TaskStatus.PENDING)
        assert len(pending) == 2

        db.close()

    def test_delete_task(self):
        """Should delete task from database."""
        from persistence import Database, TaskRepository
        from task_queue import Task

        db = Database("sqlite:///:memory:")
        db.initialize_schema()
        repo = TaskRepository(db)

        repo.save(Task(task_id="t-del", name="To delete", required_capabilities=[]))
        repo.delete("t-del")

        loaded = repo.get("t-del")
        assert loaded is None

        db.close()


# =============================================================================
# TEST: Workflow Persistence
# =============================================================================

class TestWorkflowPersistence:
    """Tests for workflow definition persistence."""

    def test_save_workflow(self):
        """Should save workflow definition."""
        from persistence import Database, WorkflowRepository
        from workflow_engine import Workflow, WorkflowStep

        db = Database("sqlite:///:memory:")
        db.initialize_schema()
        repo = WorkflowRepository(db)

        workflow = Workflow(
            name="test-workflow",
            description="Test workflow",
            steps=[
                WorkflowStep(name="step1", agent="dev-coder", task="Do something")
            ]
        )

        repo.save(workflow)

        loaded = repo.get("test-workflow")
        assert loaded is not None
        assert loaded.description == "Test workflow"
        assert len(loaded.steps) == 1

        db.close()

    def test_list_workflows(self):
        """Should list all workflows."""
        from persistence import Database, WorkflowRepository
        from workflow_engine import Workflow, WorkflowStep

        db = Database("sqlite:///:memory:")
        db.initialize_schema()
        repo = WorkflowRepository(db)

        repo.save(Workflow(name="wf1", steps=[WorkflowStep(name="s1", agent="a", task="t")]))
        repo.save(Workflow(name="wf2", steps=[WorkflowStep(name="s1", agent="a", task="t")]))

        workflows = repo.list_all()
        assert len(workflows) == 2

        db.close()

    def test_delete_workflow(self):
        """Should delete workflow."""
        from persistence import Database, WorkflowRepository
        from workflow_engine import Workflow, WorkflowStep

        db = Database("sqlite:///:memory:")
        db.initialize_schema()
        repo = WorkflowRepository(db)

        repo.save(Workflow(name="wf-del", steps=[WorkflowStep(name="s", agent="a", task="t")]))
        repo.delete("wf-del")

        loaded = repo.get("wf-del")
        assert loaded is None

        db.close()


# =============================================================================
# TEST: Execution Persistence
# =============================================================================

class TestExecutionPersistence:
    """Tests for workflow execution persistence."""

    def test_save_execution(self):
        """Should save execution state."""
        from persistence import Database, ExecutionRepository
        from workflow_engine import WorkflowExecution, WorkflowStatus

        db = Database("sqlite:///:memory:")
        db.initialize_schema()
        repo = ExecutionRepository(db)

        execution = WorkflowExecution(
            execution_id="exec-001",
            workflow_name="test-workflow",
            status=WorkflowStatus.RUNNING,
            started_at=datetime.now()
        )

        repo.save(execution)

        loaded = repo.get("exec-001")
        assert loaded is not None
        assert loaded.workflow_name == "test-workflow"
        assert loaded.status == WorkflowStatus.RUNNING

        db.close()

    def test_update_execution_status(self):
        """Should update execution status."""
        from persistence import Database, ExecutionRepository
        from workflow_engine import WorkflowExecution, WorkflowStatus

        db = Database("sqlite:///:memory:")
        db.initialize_schema()
        repo = ExecutionRepository(db)

        execution = WorkflowExecution(
            execution_id="exec-002",
            workflow_name="test",
            status=WorkflowStatus.RUNNING
        )
        repo.save(execution)

        execution.status = WorkflowStatus.COMPLETED
        execution.completed_at = datetime.now()
        repo.save(execution)

        loaded = repo.get("exec-002")
        assert loaded.status == WorkflowStatus.COMPLETED

        db.close()

    def test_save_step_results(self):
        """Should save step execution results."""
        from persistence import Database, ExecutionRepository
        from workflow_engine import WorkflowExecution, StepExecution, WorkflowStatus, StepStatus

        db = Database("sqlite:///:memory:")
        db.initialize_schema()
        repo = ExecutionRepository(db)

        execution = WorkflowExecution(
            execution_id="exec-003",
            workflow_name="test",
            status=WorkflowStatus.COMPLETED
        )
        execution.step_executions["step1"] = StepExecution(
            step_name="step1",
            status=StepStatus.COMPLETED,
            result={"value": 42}
        )

        repo.save(execution)

        loaded = repo.get("exec-003")
        assert "step1" in loaded.step_executions
        assert loaded.step_executions["step1"].result == {"value": 42}

        db.close()

    def test_list_executions_by_workflow(self):
        """Should list executions for a workflow."""
        from persistence import Database, ExecutionRepository
        from workflow_engine import WorkflowExecution, WorkflowStatus

        db = Database("sqlite:///:memory:")
        db.initialize_schema()
        repo = ExecutionRepository(db)

        repo.save(WorkflowExecution(execution_id="e1", workflow_name="wf1", status=WorkflowStatus.COMPLETED))
        repo.save(WorkflowExecution(execution_id="e2", workflow_name="wf1", status=WorkflowStatus.COMPLETED))
        repo.save(WorkflowExecution(execution_id="e3", workflow_name="wf2", status=WorkflowStatus.COMPLETED))

        wf1_execs = repo.list_by_workflow("wf1")
        assert len(wf1_execs) == 2

        db.close()


# =============================================================================
# TEST: Agent Metrics Persistence
# =============================================================================

class TestAgentMetricsPersistence:
    """Tests for agent metrics persistence."""

    def test_save_agent_metrics(self):
        """Should save agent execution metrics."""
        from persistence import Database, AgentMetricsRepository

        db = Database("sqlite:///:memory:")
        db.initialize_schema()
        repo = AgentMetricsRepository(db)

        repo.record_execution(
            agent_id="dev-coder",
            task_id="task-001",
            success=True,
            duration=1.5
        )

        metrics = repo.get_metrics("dev-coder")
        assert metrics["total_executions"] == 1
        assert metrics["successful"] == 1

        db.close()

    def test_agent_success_rate(self):
        """Should calculate agent success rate."""
        from persistence import Database, AgentMetricsRepository

        db = Database("sqlite:///:memory:")
        db.initialize_schema()
        repo = AgentMetricsRepository(db)

        repo.record_execution("agent-1", "t1", success=True, duration=1.0)
        repo.record_execution("agent-1", "t2", success=True, duration=1.0)
        repo.record_execution("agent-1", "t3", success=False, duration=1.0)

        metrics = repo.get_metrics("agent-1")
        assert metrics["success_rate"] == pytest.approx(66.67, rel=0.1)

        db.close()

    def test_agent_average_duration(self):
        """Should calculate average execution duration."""
        from persistence import Database, AgentMetricsRepository

        db = Database("sqlite:///:memory:")
        db.initialize_schema()
        repo = AgentMetricsRepository(db)

        repo.record_execution("agent-1", "t1", success=True, duration=1.0)
        repo.record_execution("agent-1", "t2", success=True, duration=2.0)
        repo.record_execution("agent-1", "t3", success=True, duration=3.0)

        metrics = repo.get_metrics("agent-1")
        assert metrics["avg_duration"] == pytest.approx(2.0)

        db.close()


# =============================================================================
# TEST: Persistent Task Queue
# =============================================================================

class TestPersistentTaskQueue:
    """Tests for task queue with persistence."""

    def test_persistent_queue_saves_tasks(self):
        """Tasks should be saved to database."""
        from persistence import Database, PersistentTaskQueue
        from task_queue import Task

        db = Database("sqlite:///:memory:")
        db.initialize_schema()

        queue = PersistentTaskQueue(db)
        queue.enqueue(Task(task_id="pt-1", name="Persistent task", required_capabilities=[]))

        # Create new queue instance with same DB
        queue2 = PersistentTaskQueue(db)
        task = queue2.get("pt-1")

        assert task is not None
        assert task.name == "Persistent task"

        db.close()

    def test_persistent_queue_loads_on_init(self):
        """Queue should load existing tasks on init."""
        from persistence import Database, PersistentTaskQueue, TaskRepository
        from task_queue import Task, TaskStatus

        db = Database("sqlite:///:memory:")
        db.initialize_schema()

        # Save task directly to repo
        repo = TaskRepository(db)
        task = Task(task_id="preload", name="Preloaded", required_capabilities=[])
        task.status = TaskStatus.PENDING
        repo.save(task)

        # Queue should find it
        queue = PersistentTaskQueue(db)
        assert queue.size() >= 1

        db.close()


# =============================================================================
# TEST: Persistent Workflow Engine
# =============================================================================

class TestPersistentWorkflowEngine:
    """Tests for workflow engine with persistence."""

    def test_engine_persists_executions(self):
        """Executions should be saved to database."""
        from persistence import Database, PersistentWorkflowEngine
        from workflow_engine import Workflow, WorkflowStep
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        db = Database("sqlite:///:memory:")
        db.initialize_schema()

        registry = AgentRegistry()
        registry.load_default_agents()
        runner = AgentRunner(registry, TaskQueue())

        engine = PersistentWorkflowEngine(runner, db)

        workflow = Workflow(
            name="persist-test",
            steps=[WorkflowStep(name="s1", agent="dev-coder", task="Test")]
        )
        engine.register_workflow(workflow)

        exec_id = engine.start("persist-test")

        # Verify persisted
        from persistence import ExecutionRepository
        repo = ExecutionRepository(db)
        loaded = repo.get(exec_id)

        assert loaded is not None

        db.close()

    def test_engine_loads_workflows_on_init(self):
        """Engine should load workflows from database on init."""
        from persistence import Database, PersistentWorkflowEngine, WorkflowRepository
        from workflow_engine import Workflow, WorkflowStep
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        db = Database("sqlite:///:memory:")
        db.initialize_schema()

        # Save workflow directly
        repo = WorkflowRepository(db)
        repo.save(Workflow(
            name="preloaded-wf",
            steps=[WorkflowStep(name="s1", agent="dev-coder", task="Test")]
        ))

        # Engine should find it
        registry = AgentRegistry()
        runner = AgentRunner(registry, TaskQueue())
        engine = PersistentWorkflowEngine(runner, db)

        assert "preloaded-wf" in engine.workflows

        db.close()
