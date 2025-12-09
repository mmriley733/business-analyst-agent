#!/usr/bin/env python3
"""
Workflow Engine - Phase 5.4

Execute multi-agent workflows with dependency resolution, state persistence,
and visualization for the AI Agent Suite orchestration.

Features:
- Workflow definition with steps and dependencies
- Parallel step execution when dependencies allow
- State persistence and resume
- YAML workflow loading
- Progress tracking and visualization

Usage:
    from workflow_engine import WorkflowEngine, Workflow, WorkflowStep
    from agent_runner import AgentRunner

    engine = WorkflowEngine(runner)

    workflow = Workflow(
        name="feature-development",
        steps=[
            WorkflowStep(name="analyze", agent="max-ba", task="Analyze"),
            WorkflowStep(name="implement", agent="dev-coder", task="Code", depends_on=["analyze"]),
        ]
    )

    engine.register_workflow(workflow)
    exec_id = engine.start("feature-development")
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict, Callable, Any
import threading
import uuid
import time

from agent_runner import AgentRunner
from task_queue import Task


# =============================================================================
# ENUMS
# =============================================================================

class WorkflowStatus(Enum):
    """Status of a workflow execution."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


class StepStatus(Enum):
    """Status of a workflow step."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class WorkflowStep:
    """A step in a workflow."""
    name: str
    agent: str
    task: str
    required_capabilities: List[str] = field(default_factory=list)
    depends_on: List[str] = field(default_factory=list)
    timeout: float = 300.0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Workflow:
    """A workflow definition."""
    name: str
    steps: List[WorkflowStep]
    description: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StepExecution:
    """Execution state of a single step."""
    step_name: str
    status: StepStatus = StepStatus.PENDING
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


@dataclass
class WorkflowExecution:
    """Execution state of a workflow."""
    execution_id: str
    workflow_name: str
    status: WorkflowStatus = WorkflowStatus.PENDING
    context: Dict[str, Any] = field(default_factory=dict)
    step_executions: Dict[str, StepExecution] = field(default_factory=dict)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


# =============================================================================
# YAML LOADER
# =============================================================================

def load_workflow_from_yaml(yaml_content: str) -> Workflow:
    """
    Load a workflow definition from YAML string.

    Args:
        yaml_content: YAML string defining the workflow

    Returns:
        Workflow object
    """
    try:
        import yaml
        data = yaml.safe_load(yaml_content)
    except ImportError:
        # Fallback to simple parsing if yaml not available
        import re

        # Simple YAML-like parsing
        data = {"name": "", "description": "", "steps": []}

        # Extract name
        name_match = re.search(r'name:\s*(.+)', yaml_content)
        if name_match:
            data["name"] = name_match.group(1).strip()

        # Extract description
        desc_match = re.search(r'description:\s*(.+)', yaml_content)
        if desc_match:
            data["description"] = desc_match.group(1).strip()

        # Extract steps (simplified parsing)
        step_blocks = re.findall(
            r'-\s*name:\s*(\w+)\s*\n\s*agent:\s*([\w-]+)\s*\n\s*task:\s*(.+?)(?:\n\s*depends_on:|$)',
            yaml_content,
            re.DOTALL
        )

        for name, agent, task in step_blocks:
            step = {"name": name.strip(), "agent": agent.strip(), "task": task.strip()}

            # Check for depends_on
            deps_match = re.search(
                rf'-\s*name:\s*{name}.*?depends_on:\s*\n((?:\s*-\s*\w+\s*\n?)+)',
                yaml_content,
                re.DOTALL
            )
            if deps_match:
                deps = re.findall(r'-\s*(\w+)', deps_match.group(1))
                step["depends_on"] = deps

            data["steps"].append(step)

    # Build workflow
    steps = []
    for step_data in data.get("steps", []):
        step = WorkflowStep(
            name=step_data.get("name", ""),
            agent=step_data.get("agent", ""),
            task=step_data.get("task", ""),
            required_capabilities=step_data.get("required_capabilities", []),
            depends_on=step_data.get("depends_on", []),
            timeout=step_data.get("timeout", 300.0),
        )
        steps.append(step)

    return Workflow(
        name=data.get("name", ""),
        description=data.get("description", ""),
        steps=steps,
    )


# =============================================================================
# WORKFLOW ENGINE
# =============================================================================

class WorkflowEngine:
    """
    Engine for executing multi-agent workflows.

    Manages workflow registration, execution, and state.
    """

    def __init__(self, runner: AgentRunner):
        """
        Initialize the workflow engine.

        Args:
            runner: AgentRunner for executing tasks
        """
        self.runner = runner
        self._lock = threading.RLock()

        # Registered workflows
        self.workflows: Dict[str, Workflow] = {}

        # Active executions
        self._executions: Dict[str, WorkflowExecution] = {}

        # Event callbacks
        self._on_started_callbacks: List[Callable] = []
        self._on_step_completed_callbacks: List[Callable] = []
        self._on_completed_callbacks: List[Callable] = []

    # -------------------------------------------------------------------------
    # Workflow Registration
    # -------------------------------------------------------------------------

    def register_workflow(self, workflow: Workflow) -> None:
        """Register a workflow definition."""
        with self._lock:
            self.workflows[workflow.name] = workflow

    def get_workflow(self, name: str) -> Optional[Workflow]:
        """Get a registered workflow by name."""
        with self._lock:
            return self.workflows.get(name)

    # -------------------------------------------------------------------------
    # Workflow Execution
    # -------------------------------------------------------------------------

    def start(
        self,
        workflow_name: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Start a workflow execution.

        Args:
            workflow_name: Name of registered workflow
            context: Optional context to pass to steps

        Returns:
            Execution ID
        """
        workflow = self.get_workflow(workflow_name)
        if not workflow:
            raise ValueError(f"Workflow not found: {workflow_name}")

        execution_id = str(uuid.uuid4())[:8]

        execution = WorkflowExecution(
            execution_id=execution_id,
            workflow_name=workflow_name,
            status=WorkflowStatus.PENDING,
            context=context or {},
            started_at=datetime.now(),
        )

        # Initialize step executions
        for step in workflow.steps:
            execution.step_executions[step.name] = StepExecution(
                step_name=step.name,
                status=StepStatus.PENDING
            )

        with self._lock:
            self._executions[execution_id] = execution

        # Fire started callback
        for callback in self._on_started_callbacks:
            try:
                callback(execution_id, workflow_name)
            except Exception:
                pass

        # Start processing
        self._process_execution(execution_id)

        return execution_id

    def _process_execution(self, execution_id: str) -> None:
        """Process a workflow execution."""
        with self._lock:
            execution = self._executions.get(execution_id)
            if not execution:
                return

            workflow = self.workflows.get(execution.workflow_name)
            if not workflow:
                return

            execution.status = WorkflowStatus.RUNNING

        # Find and execute ready steps
        self._execute_ready_steps(execution_id)

    def _execute_ready_steps(self, execution_id: str) -> None:
        """Execute steps that have all dependencies satisfied."""
        with self._lock:
            execution = self._executions.get(execution_id)
            if not execution:
                return

            workflow = self.workflows.get(execution.workflow_name)
            if not workflow:
                return

        for step in workflow.steps:
            step_exec = execution.step_executions.get(step.name)
            if not step_exec or step_exec.status != StepStatus.PENDING:
                continue

            # Check dependencies
            deps_satisfied = True
            for dep_name in step.depends_on:
                dep_exec = execution.step_executions.get(dep_name)
                if not dep_exec or dep_exec.status != StepStatus.COMPLETED:
                    deps_satisfied = False
                    break

            if deps_satisfied:
                self._execute_step(execution_id, step)

        # Check if workflow is complete
        self._check_completion(execution_id)

    def _execute_step(self, execution_id: str, step: WorkflowStep) -> None:
        """Execute a single workflow step."""
        # Check if handler exists for this agent
        if step.agent not in self.runner.handlers:
            # No handler - leave step pending, don't fail
            return

        with self._lock:
            execution = self._executions.get(execution_id)
            if not execution:
                return

            step_exec = execution.step_executions.get(step.name)
            if not step_exec:
                return

            step_exec.status = StepStatus.RUNNING
            step_exec.started_at = datetime.now()

        # Create task
        task = Task(
            task_id=f"{execution_id}-{step.name}",
            name=step.task,
            required_capabilities=step.required_capabilities,
        )

        try:
            # Execute via runner
            result = self.runner.execute_task(
                task,
                step.agent,
                context=execution.context
            )

            with self._lock:
                step_exec.status = StepStatus.COMPLETED
                step_exec.result = result
                step_exec.completed_at = datetime.now()

            # Fire step completed callback
            for callback in self._on_step_completed_callbacks:
                try:
                    callback(execution_id, step.name, result)
                except Exception:
                    pass

        except Exception as e:
            with self._lock:
                step_exec.status = StepStatus.FAILED
                step_exec.error = str(e)
                step_exec.completed_at = datetime.now()

        # Continue processing
        self._execute_ready_steps(execution_id)

    def _check_completion(self, execution_id: str) -> None:
        """Check if workflow execution is complete."""
        with self._lock:
            execution = self._executions.get(execution_id)
            if not execution:
                return

            # Already completed - don't fire callbacks again
            if execution.status in [WorkflowStatus.COMPLETED, WorkflowStatus.FAILED, WorkflowStatus.CANCELLED]:
                return

            all_completed = True
            any_failed = False

            for step_exec in execution.step_executions.values():
                if step_exec.status == StepStatus.FAILED:
                    any_failed = True
                if step_exec.status not in [StepStatus.COMPLETED, StepStatus.FAILED, StepStatus.SKIPPED]:
                    all_completed = False

            if all_completed:
                execution.status = WorkflowStatus.FAILED if any_failed else WorkflowStatus.COMPLETED
                execution.completed_at = datetime.now()

                # Fire completed callback (only once due to guard above)
                for callback in self._on_completed_callbacks:
                    try:
                        callback(execution_id, execution.status)
                    except Exception:
                        pass

    def run_pending(self) -> None:
        """Process all pending workflow steps."""
        with self._lock:
            exec_ids = list(self._executions.keys())

        for exec_id in exec_ids:
            self._execute_ready_steps(exec_id)

    def wait_for_completion(
        self,
        execution_id: str,
        timeout: float = 60.0
    ) -> bool:
        """
        Wait for a workflow to complete.

        Args:
            execution_id: Execution to wait for
            timeout: Maximum wait time

        Returns:
            True if completed, False if timeout
        """
        start = time.time()
        while time.time() - start < timeout:
            with self._lock:
                execution = self._executions.get(execution_id)
                if not execution:
                    return False
                if execution.status in [WorkflowStatus.COMPLETED, WorkflowStatus.FAILED]:
                    return True

            # Process pending steps
            self.run_pending()
            time.sleep(0.1)

        return False

    # -------------------------------------------------------------------------
    # Status and Results
    # -------------------------------------------------------------------------

    def get_execution_status(self, execution_id: str) -> Optional[WorkflowExecution]:
        """Get current execution status."""
        with self._lock:
            return self._executions.get(execution_id)

    def get_step_results(self, execution_id: str) -> Dict[str, Any]:
        """Get results from all completed steps."""
        with self._lock:
            execution = self._executions.get(execution_id)
            if not execution:
                return {}

            results = {}
            for name, step_exec in execution.step_executions.items():
                if step_exec.result:
                    results[name] = step_exec.result

            return results

    def list_active_executions(self) -> List[WorkflowExecution]:
        """List all active workflow executions."""
        with self._lock:
            return [
                exec for exec in self._executions.values()
                if exec.status in [WorkflowStatus.PENDING, WorkflowStatus.RUNNING]
            ]

    # -------------------------------------------------------------------------
    # State Persistence
    # -------------------------------------------------------------------------

    def save_state(self, execution_id: str) -> Optional[Dict[str, Any]]:
        """Save execution state for persistence."""
        with self._lock:
            execution = self._executions.get(execution_id)
            if not execution:
                return None

            return {
                "execution_id": execution.execution_id,
                "workflow_name": execution.workflow_name,
                "status": execution.status.value,
                "context": execution.context,
                "steps": {
                    name: {
                        "status": step.status.value,
                        "result": step.result,
                        "error": step.error,
                    }
                    for name, step in execution.step_executions.items()
                },
                "started_at": execution.started_at.isoformat() if execution.started_at else None,
            }

    def resume(self, state: Dict[str, Any]) -> str:
        """
        Resume execution from saved state.

        Args:
            state: Previously saved state

        Returns:
            New execution ID
        """
        workflow_name = state.get("workflow_name")
        workflow = self.get_workflow(workflow_name)
        if not workflow:
            raise ValueError(f"Workflow not found: {workflow_name}")

        execution_id = str(uuid.uuid4())[:8]

        execution = WorkflowExecution(
            execution_id=execution_id,
            workflow_name=workflow_name,
            status=WorkflowStatus.RUNNING,
            context=state.get("context", {}),
            started_at=datetime.now(),
        )

        # Restore step states
        saved_steps = state.get("steps", {})
        for step in workflow.steps:
            saved_step = saved_steps.get(step.name, {})
            status_str = saved_step.get("status", "pending")
            status = StepStatus(status_str) if status_str in [s.value for s in StepStatus] else StepStatus.PENDING

            execution.step_executions[step.name] = StepExecution(
                step_name=step.name,
                status=status,
                result=saved_step.get("result"),
                error=saved_step.get("error"),
            )

        with self._lock:
            self._executions[execution_id] = execution

        # Continue processing
        self._execute_ready_steps(execution_id)

        return execution_id

    # -------------------------------------------------------------------------
    # Visualization
    # -------------------------------------------------------------------------

    def get_workflow_graph(self, workflow_name: str) -> Dict[str, Any]:
        """
        Get workflow as graph structure.

        Args:
            workflow_name: Name of workflow

        Returns:
            Dict with nodes and edges
        """
        workflow = self.get_workflow(workflow_name)
        if not workflow:
            return {"nodes": [], "edges": []}

        nodes = []
        edges = []

        for step in workflow.steps:
            nodes.append({
                "id": step.name,
                "label": step.name,
                "agent": step.agent,
                "task": step.task,
            })

            for dep in step.depends_on:
                edges.append({
                    "from": dep,
                    "to": step.name,
                })

        return {"nodes": nodes, "edges": edges}

    def get_progress(self, execution_id: str) -> Dict[str, Any]:
        """
        Get execution progress summary.

        Args:
            execution_id: Execution to check

        Returns:
            Progress dict with counts
        """
        with self._lock:
            execution = self._executions.get(execution_id)
            if not execution:
                return {}

            total = len(execution.step_executions)
            completed = sum(
                1 for s in execution.step_executions.values()
                if s.status == StepStatus.COMPLETED
            )
            failed = sum(
                1 for s in execution.step_executions.values()
                if s.status == StepStatus.FAILED
            )
            running = sum(
                1 for s in execution.step_executions.values()
                if s.status == StepStatus.RUNNING
            )

            return {
                "total_steps": total,
                "completed_steps": completed,
                "failed_steps": failed,
                "running_steps": running,
                "pending_steps": total - completed - failed - running,
                "percent_complete": (completed / total * 100) if total > 0 else 0,
            }

    # -------------------------------------------------------------------------
    # Event Callbacks
    # -------------------------------------------------------------------------

    def on_workflow_started(self, callback: Callable[[str, str], None]) -> None:
        """Register callback for workflow started event."""
        self._on_started_callbacks.append(callback)

    def on_step_completed(self, callback: Callable[[str, str, Any], None]) -> None:
        """Register callback for step completed event."""
        self._on_step_completed_callbacks.append(callback)

    def on_workflow_completed(self, callback: Callable[[str, WorkflowStatus], None]) -> None:
        """Register callback for workflow completed event."""
        self._on_completed_callbacks.append(callback)

    def __repr__(self) -> str:
        return f"WorkflowEngine(workflows={len(self.workflows)}, active={len(self.list_active_executions())})"


# =============================================================================
# CLI
# =============================================================================

def demo():
    """Demonstrate the workflow engine."""
    from agent_registry import AgentRegistry
    from task_queue import TaskQueue

    print("\n" + "=" * 60)
    print("Workflow Engine Demo")
    print("=" * 60)

    # Setup
    registry = AgentRegistry()
    registry.load_default_agents()

    # Make agents available
    registry.heartbeat("max-ba")
    registry.heartbeat("dev-coder")
    registry.heartbeat("sage-python-security")

    queue = TaskQueue()
    runner = AgentRunner(registry, queue)

    # Register handlers
    def analyze_handler(task, context=None):
        print(f"  [Max] Analyzing: {task.name}")
        time.sleep(0.1)
        return {"analysis": "complete", "score": 85}

    def code_handler(task, context=None):
        print(f"  [Dev] Coding: {task.name}")
        time.sleep(0.1)
        return {"lines": 200, "tests": 15}

    def security_handler(task, context=None):
        print(f"  [Sage] Scanning: {task.name}")
        time.sleep(0.1)
        return {"vulnerabilities": 0}

    runner.register_handler("max-ba", analyze_handler)
    runner.register_handler("dev-coder", code_handler)
    runner.register_handler("sage-python-security", security_handler)

    # Create workflow engine
    engine = WorkflowEngine(runner)

    # Define workflow
    workflow = Workflow(
        name="feature-development",
        description="End-to-end feature development workflow",
        steps=[
            WorkflowStep(name="analyze", agent="max-ba", task="Analyze requirements"),
            WorkflowStep(name="implement", agent="dev-coder", task="Write code", depends_on=["analyze"]),
            WorkflowStep(name="security", agent="sage-python-security", task="Security scan", depends_on=["implement"]),
        ]
    )

    engine.register_workflow(workflow)
    print(f"\n✓ Registered workflow: {workflow.name}")

    # Show graph
    print("\n## Workflow Graph")
    graph = engine.get_workflow_graph("feature-development")
    for node in graph["nodes"]:
        deps = [e["from"] for e in graph["edges"] if e["to"] == node["id"]]
        deps_str = f" (depends on: {deps})" if deps else ""
        print(f"  {node['id']}: {node['agent']}{deps_str}")

    # Execute workflow
    print("\n## Executing Workflow")
    exec_id = engine.start("feature-development", context={"feature": "user-auth"})
    print(f"Started execution: {exec_id}")

    # Wait for completion
    engine.wait_for_completion(exec_id, timeout=10.0)

    # Show results
    print("\n## Results")
    status = engine.get_execution_status(exec_id)
    print(f"Status: {status.status.value}")

    results = engine.get_step_results(exec_id)
    for step_name, result in results.items():
        print(f"  {step_name}: {result}")

    # Show progress
    progress = engine.get_progress(exec_id)
    print(f"\nProgress: {progress['completed_steps']}/{progress['total_steps']} steps complete")

    runner.shutdown()
    print("\n✓ Demo complete")


def main():
    """CLI entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Workflow Engine")
    parser.add_argument("--demo", action="store_true", help="Run demo")

    args = parser.parse_args()

    if args.demo or not any(vars(args).values()):
        demo()


if __name__ == "__main__":
    main()
