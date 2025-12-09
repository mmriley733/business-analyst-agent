"""
Tests for Workflow Engine (Phase 5.4)

TDD RED Phase: Writing tests before implementation.
These tests define the expected behavior of the WorkflowEngine system.
"""

import pytest
from datetime import datetime
from unittest.mock import Mock, MagicMock, patch
import time


# =============================================================================
# TEST: Workflow Definition
# =============================================================================

class TestWorkflowDefinition:
    """Tests for workflow definition."""

    def test_workflow_creation(self):
        """Workflow should store name and steps."""
        from workflow_engine import Workflow, WorkflowStep

        workflow = Workflow(
            name="feature-analysis",
            description="Analyze a new feature",
            steps=[
                WorkflowStep(name="analyze", agent="max-ba", task="Analyze feature"),
                WorkflowStep(name="security", agent="sage-python-security", task="Security scan"),
            ]
        )

        assert workflow.name == "feature-analysis"
        assert len(workflow.steps) == 2

    def test_workflow_step_creation(self):
        """WorkflowStep should store step configuration."""
        from workflow_engine import WorkflowStep

        step = WorkflowStep(
            name="analyze",
            agent="max-ba",
            task="Analyze feature requirements",
            required_capabilities=["analysis"],
            timeout=300,
        )

        assert step.name == "analyze"
        assert step.agent == "max-ba"
        assert "analysis" in step.required_capabilities
        assert step.timeout == 300

    def test_workflow_step_dependencies(self):
        """WorkflowStep should support dependencies."""
        from workflow_engine import WorkflowStep

        step = WorkflowStep(
            name="deploy",
            agent="stratos-cfn",
            task="Deploy infrastructure",
            depends_on=["build", "test"],
        )

        assert "build" in step.depends_on
        assert "test" in step.depends_on

    def test_workflow_with_parallel_steps(self):
        """Workflow should support parallel step execution."""
        from workflow_engine import Workflow, WorkflowStep

        workflow = Workflow(
            name="security-audit",
            steps=[
                WorkflowStep(name="mcp-scan", agent="vera-mcp-security", task="MCP scan"),
                WorkflowStep(name="python-scan", agent="sage-python-security", task="Python scan"),
                WorkflowStep(name="report", agent="betty-pm", task="Compile report", depends_on=["mcp-scan", "python-scan"]),
            ]
        )

        # mcp-scan and python-scan can run in parallel
        # report depends on both
        assert workflow.steps[2].depends_on == ["mcp-scan", "python-scan"]


# =============================================================================
# TEST: Workflow Engine Core
# =============================================================================

class TestWorkflowEngineCore:
    """Tests for core WorkflowEngine functionality."""

    def test_engine_creation(self):
        """WorkflowEngine should initialize with runner."""
        from workflow_engine import WorkflowEngine
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        runner = AgentRunner(AgentRegistry(), TaskQueue())
        engine = WorkflowEngine(runner=runner)

        assert engine.runner is runner

    def test_register_workflow(self):
        """Should register a workflow definition."""
        from workflow_engine import WorkflowEngine, Workflow, WorkflowStep
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        engine = WorkflowEngine(AgentRunner(AgentRegistry(), TaskQueue()))

        workflow = Workflow(
            name="test-workflow",
            steps=[WorkflowStep(name="step1", agent="dev-coder", task="Test")]
        )

        engine.register_workflow(workflow)

        assert "test-workflow" in engine.workflows

    def test_get_workflow(self):
        """Should retrieve registered workflow."""
        from workflow_engine import WorkflowEngine, Workflow, WorkflowStep
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        engine = WorkflowEngine(AgentRunner(AgentRegistry(), TaskQueue()))

        workflow = Workflow(
            name="my-workflow",
            steps=[WorkflowStep(name="s1", agent="dev-coder", task="Task")]
        )
        engine.register_workflow(workflow)

        retrieved = engine.get_workflow("my-workflow")

        assert retrieved is not None
        assert retrieved.name == "my-workflow"


# =============================================================================
# TEST: Workflow Execution
# =============================================================================

class TestWorkflowExecution:
    """Tests for workflow execution."""

    def test_start_workflow(self):
        """Should start a workflow execution."""
        from workflow_engine import WorkflowEngine, Workflow, WorkflowStep, WorkflowStatus
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        registry = AgentRegistry()
        registry.load_default_agents()
        registry.heartbeat("dev-coder")

        runner = AgentRunner(registry, TaskQueue())
        runner.register_handler("dev-coder", lambda t: {"ok": True})

        engine = WorkflowEngine(runner)
        workflow = Workflow(
            name="simple",
            steps=[WorkflowStep(name="step1", agent="dev-coder", task="Do something")]
        )
        engine.register_workflow(workflow)

        execution_id = engine.start("simple")

        assert execution_id is not None
        status = engine.get_execution_status(execution_id)
        assert status is not None

    def test_workflow_execution_completes(self):
        """Workflow should complete when all steps done."""
        from workflow_engine import WorkflowEngine, Workflow, WorkflowStep, WorkflowStatus
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        registry = AgentRegistry()
        registry.load_default_agents()
        registry.heartbeat("dev-coder")

        runner = AgentRunner(registry, TaskQueue())
        runner.register_handler("dev-coder", lambda t: {"result": "done"})

        engine = WorkflowEngine(runner)
        workflow = Workflow(
            name="simple",
            steps=[WorkflowStep(name="step1", agent="dev-coder", task="Task")]
        )
        engine.register_workflow(workflow)

        execution_id = engine.start("simple")
        engine.wait_for_completion(execution_id, timeout=5.0)

        status = engine.get_execution_status(execution_id)
        assert status.status == WorkflowStatus.COMPLETED

    def test_workflow_with_context(self):
        """Should pass context to workflow steps."""
        from workflow_engine import WorkflowEngine, Workflow, WorkflowStep
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        registry = AgentRegistry()
        registry.load_default_agents()
        registry.heartbeat("dev-coder")

        received_context = {}

        def handler(task, context=None):
            received_context.update(context or {})
            return {"ok": True}

        runner = AgentRunner(registry, TaskQueue())
        runner.register_handler("dev-coder", handler)

        engine = WorkflowEngine(runner)
        workflow = Workflow(
            name="ctx-test",
            steps=[WorkflowStep(name="step1", agent="dev-coder", task="Task")]
        )
        engine.register_workflow(workflow)

        engine.start("ctx-test", context={"feature": "auth"})
        engine.run_pending()

        assert received_context.get("feature") == "auth"


# =============================================================================
# TEST: Workflow State
# =============================================================================

class TestWorkflowState:
    """Tests for workflow state management."""

    def test_get_execution_status(self):
        """Should return current execution status."""
        from workflow_engine import WorkflowEngine, Workflow, WorkflowStep, WorkflowStatus
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        registry = AgentRegistry()
        registry.load_default_agents()

        engine = WorkflowEngine(AgentRunner(registry, TaskQueue()))
        workflow = Workflow(
            name="test",
            steps=[WorkflowStep(name="s1", agent="dev-coder", task="Task")]
        )
        engine.register_workflow(workflow)

        exec_id = engine.start("test")
        status = engine.get_execution_status(exec_id)

        assert status.workflow_name == "test"
        assert status.status in [WorkflowStatus.PENDING, WorkflowStatus.RUNNING]

    def test_get_step_results(self):
        """Should return results from completed steps."""
        from workflow_engine import WorkflowEngine, Workflow, WorkflowStep
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        registry = AgentRegistry()
        registry.load_default_agents()
        registry.heartbeat("dev-coder")

        runner = AgentRunner(registry, TaskQueue())
        runner.register_handler("dev-coder", lambda t: {"value": 42})

        engine = WorkflowEngine(runner)
        workflow = Workflow(
            name="test",
            steps=[WorkflowStep(name="compute", agent="dev-coder", task="Compute")]
        )
        engine.register_workflow(workflow)

        exec_id = engine.start("test")
        engine.wait_for_completion(exec_id, timeout=5.0)

        results = engine.get_step_results(exec_id)

        assert "compute" in results
        assert results["compute"]["value"] == 42

    def test_list_active_executions(self):
        """Should list all active workflow executions."""
        from workflow_engine import WorkflowEngine, Workflow, WorkflowStep
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        engine = WorkflowEngine(AgentRunner(AgentRegistry(), TaskQueue()))
        workflow = Workflow(
            name="test",
            steps=[WorkflowStep(name="s1", agent="dev-coder", task="Task")]
        )
        engine.register_workflow(workflow)

        engine.start("test")
        engine.start("test")

        active = engine.list_active_executions()

        assert len(active) >= 2


# =============================================================================
# TEST: Workflow Persistence
# =============================================================================

class TestWorkflowPersistence:
    """Tests for workflow state persistence."""

    def test_save_execution_state(self):
        """Should save execution state."""
        from workflow_engine import WorkflowEngine, Workflow, WorkflowStep
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        engine = WorkflowEngine(AgentRunner(AgentRegistry(), TaskQueue()))
        workflow = Workflow(
            name="test",
            steps=[WorkflowStep(name="s1", agent="dev-coder", task="Task")]
        )
        engine.register_workflow(workflow)

        exec_id = engine.start("test")
        state = engine.save_state(exec_id)

        assert state is not None
        assert "workflow_name" in state
        assert "steps" in state

    def test_resume_execution(self):
        """Should resume execution from saved state."""
        from workflow_engine import WorkflowEngine, Workflow, WorkflowStep
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        registry = AgentRegistry()
        registry.load_default_agents()
        registry.heartbeat("dev-coder")

        runner = AgentRunner(registry, TaskQueue())
        runner.register_handler("dev-coder", lambda t: {"ok": True})

        engine = WorkflowEngine(runner)
        workflow = Workflow(
            name="resumable",
            steps=[
                WorkflowStep(name="s1", agent="dev-coder", task="Task 1"),
                WorkflowStep(name="s2", agent="dev-coder", task="Task 2"),
            ]
        )
        engine.register_workflow(workflow)

        # Start and save state
        exec_id = engine.start("resumable")
        state = engine.save_state(exec_id)

        # Resume
        new_exec_id = engine.resume(state)

        assert new_exec_id is not None


# =============================================================================
# TEST: Workflow Visualization
# =============================================================================

class TestWorkflowVisualization:
    """Tests for workflow visualization."""

    def test_get_workflow_graph(self):
        """Should return workflow as graph structure."""
        from workflow_engine import WorkflowEngine, Workflow, WorkflowStep
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        engine = WorkflowEngine(AgentRunner(AgentRegistry(), TaskQueue()))
        workflow = Workflow(
            name="test",
            steps=[
                WorkflowStep(name="a", agent="dev-coder", task="A"),
                WorkflowStep(name="b", agent="dev-coder", task="B", depends_on=["a"]),
                WorkflowStep(name="c", agent="dev-coder", task="C", depends_on=["a"]),
                WorkflowStep(name="d", agent="dev-coder", task="D", depends_on=["b", "c"]),
            ]
        )
        engine.register_workflow(workflow)

        graph = engine.get_workflow_graph("test")

        assert "nodes" in graph
        assert "edges" in graph
        assert len(graph["nodes"]) == 4

    def test_get_execution_progress(self):
        """Should return execution progress summary."""
        from workflow_engine import WorkflowEngine, Workflow, WorkflowStep
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        registry = AgentRegistry()
        registry.load_default_agents()
        registry.heartbeat("dev-coder")

        runner = AgentRunner(registry, TaskQueue())
        runner.register_handler("dev-coder", lambda t: {"ok": True})

        engine = WorkflowEngine(runner)
        workflow = Workflow(
            name="test",
            steps=[
                WorkflowStep(name="s1", agent="dev-coder", task="Task 1"),
                WorkflowStep(name="s2", agent="dev-coder", task="Task 2"),
            ]
        )
        engine.register_workflow(workflow)

        exec_id = engine.start("test")
        progress = engine.get_progress(exec_id)

        assert "total_steps" in progress
        assert "completed_steps" in progress
        assert progress["total_steps"] == 2


# =============================================================================
# TEST: Workflow from YAML
# =============================================================================

class TestWorkflowYAML:
    """Tests for YAML workflow definitions."""

    def test_load_from_yaml_string(self):
        """Should load workflow from YAML string."""
        from workflow_engine import WorkflowEngine, load_workflow_from_yaml
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        yaml_content = """
name: yaml-workflow
description: Test workflow from YAML
steps:
  - name: analyze
    agent: max-ba
    task: Analyze requirements
  - name: implement
    agent: dev-coder
    task: Write code
    depends_on:
      - analyze
"""

        workflow = load_workflow_from_yaml(yaml_content)

        assert workflow.name == "yaml-workflow"
        assert len(workflow.steps) == 2
        assert workflow.steps[1].depends_on == ["analyze"]


# =============================================================================
# TEST: Workflow Events
# =============================================================================

class TestWorkflowEvents:
    """Tests for workflow event callbacks."""

    def test_on_workflow_started(self):
        """Should call callback when workflow starts."""
        from workflow_engine import WorkflowEngine, Workflow, WorkflowStep
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        engine = WorkflowEngine(AgentRunner(AgentRegistry(), TaskQueue()))
        callback = Mock()
        engine.on_workflow_started(callback)

        workflow = Workflow(
            name="test",
            steps=[WorkflowStep(name="s1", agent="dev-coder", task="Task")]
        )
        engine.register_workflow(workflow)
        engine.start("test")

        callback.assert_called_once()

    def test_on_step_completed(self):
        """Should call callback when step completes."""
        from workflow_engine import WorkflowEngine, Workflow, WorkflowStep
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        registry = AgentRegistry()
        registry.load_default_agents()
        registry.heartbeat("dev-coder")

        runner = AgentRunner(registry, TaskQueue())
        runner.register_handler("dev-coder", lambda t: {"ok": True})

        engine = WorkflowEngine(runner)
        callback = Mock()
        engine.on_step_completed(callback)

        workflow = Workflow(
            name="test",
            steps=[WorkflowStep(name="s1", agent="dev-coder", task="Task")]
        )
        engine.register_workflow(workflow)

        exec_id = engine.start("test")
        engine.wait_for_completion(exec_id, timeout=5.0)

        callback.assert_called()

    def test_on_workflow_completed(self):
        """Should call callback when workflow completes."""
        from workflow_engine import WorkflowEngine, Workflow, WorkflowStep
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        registry = AgentRegistry()
        registry.load_default_agents()
        registry.heartbeat("dev-coder")

        runner = AgentRunner(registry, TaskQueue())
        runner.register_handler("dev-coder", lambda t: {"ok": True})

        engine = WorkflowEngine(runner)
        callback = Mock()
        engine.on_workflow_completed(callback)

        workflow = Workflow(
            name="test",
            steps=[WorkflowStep(name="s1", agent="dev-coder", task="Task")]
        )
        engine.register_workflow(workflow)

        exec_id = engine.start("test")
        engine.wait_for_completion(exec_id, timeout=5.0)

        callback.assert_called_once()
