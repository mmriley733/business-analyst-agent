#!/usr/bin/env python3
"""
Quick Start Example

Demonstrates basic usage of the AI Agent Suite orchestration system.

Run from the project root:
    PYTHONPATH=. python3 examples/quick-start.py
"""

from agent_registry import AgentRegistry
from task_queue import TaskQueue, Task, TaskPriority
from agent_runner import AgentRunner
from workflow_engine import WorkflowEngine, Workflow, WorkflowStep, load_workflow_from_yaml


def main():
    print("\n" + "=" * 60)
    print("AI Agent Suite - Quick Start Example")
    print("=" * 60)

    # 1. Initialize components
    print("\n## 1. Initialize Components")

    registry = AgentRegistry()
    registry.load_default_agents()
    print(f"   Loaded {len(registry.list_all())} agents")

    queue = TaskQueue()
    print("   Created task queue")

    runner = AgentRunner(registry, queue)
    print("   Created agent runner")

    engine = WorkflowEngine(runner)
    print("   Created workflow engine")

    # 2. Register handlers (simulated agent implementations)
    print("\n## 2. Register Agent Handlers")

    def analyst_handler(task, context=None):
        print(f"   [Max] Analyzing: {task.name}")
        return {"analysis": "complete", "recommendations": 3}

    def coder_handler(task, context=None):
        print(f"   [Dev] Implementing: {task.name}")
        return {"lines_written": 150, "tests_added": 5}

    def security_handler(task, context=None):
        print(f"   [Sage] Scanning: {task.name}")
        return {"vulnerabilities": 0, "warnings": 2}

    runner.register_handler("max-ba", analyst_handler)
    runner.register_handler("dev-coder", coder_handler)
    runner.register_handler("sage-python-security", security_handler)
    print("   Registered 3 handlers")

    # Make agents available
    registry.heartbeat("max-ba")
    registry.heartbeat("dev-coder")
    registry.heartbeat("sage-python-security")

    # 3. Create a workflow
    print("\n## 3. Define Workflow")

    workflow = Workflow(
        name="example-workflow",
        description="Example workflow with dependencies",
        steps=[
            WorkflowStep(
                name="analyze",
                agent="max-ba",
                task="Analyze requirements"
            ),
            WorkflowStep(
                name="implement",
                agent="dev-coder",
                task="Implement feature",
                depends_on=["analyze"]
            ),
            WorkflowStep(
                name="security-check",
                agent="sage-python-security",
                task="Security scan",
                depends_on=["implement"]
            )
        ]
    )

    engine.register_workflow(workflow)
    print(f"   Created workflow: {workflow.name}")
    print(f"   Steps: {' -> '.join(s.name for s in workflow.steps)}")

    # 4. Execute workflow
    print("\n## 4. Execute Workflow")

    exec_id = engine.start("example-workflow", context={"feature": "user-auth"})
    print(f"   Started execution: {exec_id}")

    # Wait for completion
    engine.wait_for_completion(exec_id, timeout=10.0)

    # 5. Get results
    print("\n## 5. Results")

    status = engine.get_execution_status(exec_id)
    print(f"   Status: {status.status.value}")

    results = engine.get_step_results(exec_id)
    for step_name, result in results.items():
        print(f"   {step_name}: {result}")

    progress = engine.get_progress(exec_id)
    print(f"\n   Progress: {progress['completed_steps']}/{progress['total_steps']} steps")

    print("\n" + "=" * 60)
    print("Quick start complete!")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
