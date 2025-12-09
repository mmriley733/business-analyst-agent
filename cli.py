#!/usr/bin/env python3
"""
CLI Tool - Phase 6.2

Unified command-line interface for the AI Agent Suite.

Features:
- Agent management commands
- Task queue commands
- Workflow management commands
- Execution monitoring commands
- System status and configuration

Usage:
    agents-cli agents list
    agents-cli tasks create "My task"
    agents-cli workflows run my-workflow
    agents-cli status
"""

import click
import json
from datetime import datetime
from typing import Optional

from agent_registry import AgentRegistry
from task_queue import TaskQueue, Task, TaskPriority
from agent_runner import AgentRunner
from workflow_engine import WorkflowEngine, Workflow, WorkflowStep, load_workflow_from_yaml


# =============================================================================
# APPLICATION STATE
# =============================================================================

class CLIState:
    """Shared CLI application state."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self.registry = AgentRegistry()
        self.registry.load_default_agents()

        self.queue = TaskQueue()
        self.runner = AgentRunner(self.registry, self.queue)
        self.engine = WorkflowEngine(self.runner)

        self.config = {
            "api_url": "http://localhost:8000",
            "timeout": 30,
            "output_format": "text"
        }

        self._initialized = True

    @classmethod
    def reset(cls):
        """Reset state for testing."""
        cls._instance = None


def get_state() -> CLIState:
    """Get CLI state singleton."""
    return CLIState()


# =============================================================================
# CLI SETUP
# =============================================================================

@click.group()
@click.version_option(version="1.0.0", prog_name="AI Agent Suite CLI")
@click.pass_context
def cli(ctx):
    """AI Agent Suite - Command Line Interface

    Manage agents, tasks, workflows, and executions from the command line.
    """
    ctx.ensure_object(dict)
    ctx.obj["state"] = get_state()


# =============================================================================
# AGENTS COMMANDS
# =============================================================================

@cli.group()
def agents():
    """Manage agents."""
    pass


@agents.command("list")
@click.pass_context
def agents_list(ctx):
    """List all available agents."""
    state = ctx.obj["state"]
    agents = state.registry.list_all()

    click.echo("\n  AGENTS")
    click.echo("  " + "=" * 50)

    for agent in agents:
        status = state.registry.check_health(agent.agent_id)
        status_icon = "●" if status.value == "available" else "○"
        click.echo(f"  {status_icon} {agent.agent_id:<20} {agent.name} ({agent.role})")

    click.echo(f"\n  Total: {len(agents)} agents\n")


@agents.command("show")
@click.argument("agent_id")
@click.pass_context
def agents_show(ctx, agent_id):
    """Show agent details."""
    state = ctx.obj["state"]
    agent = state.registry.get(agent_id)

    if not agent:
        click.echo(f"Error: Agent '{agent_id}' not found", err=True)
        ctx.exit(1)

    status = state.registry.check_health(agent_id)

    click.echo(f"\n  Agent: {agent.agent_id}")
    click.echo("  " + "-" * 40)
    click.echo(f"  Name: {agent.name}")
    click.echo(f"  Role: {agent.role}")
    click.echo(f"  Status: {status.value}")
    click.echo(f"  Capabilities: {', '.join(agent.capabilities)}")
    click.echo()


@agents.command("capabilities")
@click.pass_context
def agents_capabilities(ctx):
    """List all available capabilities."""
    state = ctx.obj["state"]
    capabilities = state.registry.get_all_capabilities()

    click.echo("\n  CAPABILITIES")
    click.echo("  " + "=" * 40)

    for cap in sorted(capabilities):
        agents_with_cap = state.registry.find_by_capabilities([cap])
        agent_names = [a.agent_id for a in agents_with_cap]
        click.echo(f"  {cap:<20} ({', '.join(agent_names)})")

    click.echo()


# =============================================================================
# TASKS COMMANDS
# =============================================================================

@cli.group()
def tasks():
    """Manage tasks."""
    pass


@tasks.command("list")
@click.pass_context
def tasks_list(ctx):
    """List all tasks."""
    state = ctx.obj["state"]

    click.echo("\n  TASKS")
    click.echo("  " + "=" * 60)

    tasks_found = []
    for task_id in list(state.queue._tasks.keys()):
        task = state.queue.get(task_id)
        if task:
            tasks_found.append(task)
            click.echo(f"  [{task.status.value:<10}] {task.task_id} - {task.name}")

    if not tasks_found:
        click.echo("  No tasks in queue")

    click.echo()


@tasks.command("create")
@click.argument("name")
@click.option("--priority", "-p", type=click.Choice(["low", "normal", "high", "critical"]), default="normal")
@click.option("--capability", "-c", multiple=True, help="Required capability")
@click.pass_context
def tasks_create(ctx, name, priority, capability):
    """Create a new task."""
    state = ctx.obj["state"]

    priority_map = {
        "low": TaskPriority.LOW,
        "normal": TaskPriority.NORMAL,
        "high": TaskPriority.HIGH,
        "critical": TaskPriority.CRITICAL
    }

    task = Task(
        task_id=f"task-{datetime.now().strftime('%Y%m%d%H%M%S%f')}",
        name=name,
        required_capabilities=list(capability),
        priority=priority_map[priority]
    )

    state.queue.enqueue(task)

    click.echo(f"\n  Created task: {task.task_id}")
    click.echo(f"  Name: {name}")
    click.echo(f"  Priority: {priority}")
    click.echo()


@tasks.command("show")
@click.argument("task_id")
@click.pass_context
def tasks_show(ctx, task_id):
    """Show task details."""
    state = ctx.obj["state"]
    task = state.queue.get(task_id)

    if not task:
        click.echo(f"Error: Task '{task_id}' not found", err=True)
        ctx.exit(1)

    click.echo(f"\n  Task: {task.task_id}")
    click.echo("  " + "-" * 40)
    click.echo(f"  Name: {task.name}")
    click.echo(f"  Status: {task.status.value}")
    click.echo(f"  Priority: {task.priority.value}")
    click.echo(f"  Capabilities: {', '.join(task.required_capabilities) or 'none'}")
    click.echo()


@tasks.command("stats")
@click.pass_context
def tasks_stats(ctx):
    """Show queue statistics."""
    state = ctx.obj["state"]
    stats = state.queue.get_stats()

    click.echo("\n  QUEUE STATISTICS")
    click.echo("  " + "=" * 30)
    click.echo(f"  Pending:     {stats.get('pending', 0)}")
    click.echo(f"  In Progress: {stats.get('in_progress', 0)}")
    click.echo(f"  Completed:   {stats.get('completed', 0)}")
    click.echo(f"  Failed:      {stats.get('failed', 0)}")
    click.echo(f"  Total:       {stats.get('total', 0)}")
    click.echo()


@tasks.command("cancel")
@click.argument("task_id")
@click.pass_context
def tasks_cancel(ctx, task_id):
    """Cancel a task."""
    state = ctx.obj["state"]
    task = state.queue.get(task_id)

    if not task:
        click.echo(f"Error: Task '{task_id}' not found", err=True)
        ctx.exit(1)

    state.queue.cancel(task_id)
    click.echo(f"\n  Cancelled task: {task_id}\n")


# =============================================================================
# WORKFLOWS COMMANDS
# =============================================================================

@cli.group()
def workflows():
    """Manage workflows."""
    pass


@workflows.command("list")
@click.pass_context
def workflows_list(ctx):
    """List all workflows."""
    state = ctx.obj["state"]

    click.echo("\n  WORKFLOWS")
    click.echo("  " + "=" * 50)

    if not state.engine.workflows:
        click.echo("  No workflows registered")
    else:
        for name, workflow in state.engine.workflows.items():
            click.echo(f"  {name:<25} ({len(workflow.steps)} steps)")

    click.echo()


@workflows.command("create")
@click.argument("yaml_file", type=click.Path(exists=True))
@click.pass_context
def workflows_create(ctx, yaml_file):
    """Create workflow from YAML file."""
    state = ctx.obj["state"]

    with open(yaml_file, "r") as f:
        yaml_content = f.read()

    workflow = load_workflow_from_yaml(yaml_content)
    state.engine.register_workflow(workflow)

    click.echo(f"\n  Created workflow: {workflow.name}")
    click.echo(f"  Steps: {len(workflow.steps)}")
    click.echo()


@workflows.command("show")
@click.argument("name")
@click.pass_context
def workflows_show(ctx, name):
    """Show workflow details."""
    state = ctx.obj["state"]
    workflow = state.engine.get_workflow(name)

    if not workflow:
        click.echo(f"Error: Workflow '{name}' not found", err=True)
        ctx.exit(1)

    click.echo(f"\n  Workflow: {workflow.name}")
    click.echo("  " + "-" * 40)
    click.echo(f"  Description: {workflow.description or 'none'}")
    click.echo(f"  Steps:")

    for step in workflow.steps:
        deps = f" (depends: {', '.join(step.depends_on)})" if step.depends_on else ""
        click.echo(f"    - {step.name}: {step.agent}{deps}")

    click.echo()


@workflows.command("run")
@click.argument("name")
@click.option("--context", "-c", help="JSON context string")
@click.pass_context
def workflows_run(ctx, name, context):
    """Run a workflow."""
    state = ctx.obj["state"]
    workflow = state.engine.get_workflow(name)

    if not workflow:
        click.echo(f"Error: Workflow '{name}' not found", err=True)
        ctx.exit(1)

    ctx_dict = {}
    if context:
        try:
            ctx_dict = json.loads(context)
        except json.JSONDecodeError:
            click.echo("Error: Invalid JSON context", err=True)
            ctx.exit(1)

    exec_id = state.engine.start(name, context=ctx_dict)

    click.echo(f"\n  Started execution: {exec_id}")
    click.echo(f"  Workflow: {name}")
    click.echo()


@workflows.command("graph")
@click.argument("name")
@click.pass_context
def workflows_graph(ctx, name):
    """Show workflow graph."""
    state = ctx.obj["state"]
    workflow = state.engine.get_workflow(name)

    if not workflow:
        click.echo(f"Error: Workflow '{name}' not found", err=True)
        ctx.exit(1)

    graph = state.engine.get_workflow_graph(name)

    click.echo(f"\n  Workflow Graph: {name}")
    click.echo("  " + "=" * 40)

    for node in graph["nodes"]:
        deps = [e["from"] for e in graph["edges"] if e["to"] == node["id"]]
        if deps:
            click.echo(f"  {' + '.join(deps)} -> {node['id']}")
        else:
            click.echo(f"  (start) -> {node['id']}")

    click.echo()


# =============================================================================
# EXECUTIONS COMMANDS
# =============================================================================

@cli.group()
def executions():
    """Manage workflow executions."""
    pass


@executions.command("list")
@click.pass_context
def executions_list(ctx):
    """List all executions."""
    state = ctx.obj["state"]
    active = state.engine.list_active_executions()

    click.echo("\n  EXECUTIONS")
    click.echo("  " + "=" * 60)

    if not active and not state.engine._executions:
        click.echo("  No executions")
    else:
        for exec in state.engine._executions.values():
            status_icon = "●" if exec.status.value == "running" else "○"
            click.echo(f"  {status_icon} {exec.execution_id} - {exec.workflow_name} [{exec.status.value}]")

    click.echo()


@executions.command("show")
@click.argument("exec_id")
@click.pass_context
def executions_show(ctx, exec_id):
    """Show execution details."""
    state = ctx.obj["state"]
    execution = state.engine.get_execution_status(exec_id)

    if not execution:
        click.echo(f"Error: Execution '{exec_id}' not found", err=True)
        ctx.exit(1)

    click.echo(f"\n  Execution: {execution.execution_id}")
    click.echo("  " + "-" * 40)
    click.echo(f"  Workflow: {execution.workflow_name}")
    click.echo(f"  Status: {execution.status.value}")
    click.echo(f"  Steps:")

    for name, step in execution.step_executions.items():
        click.echo(f"    - {name}: {step.status.value}")

    click.echo()


@executions.command("progress")
@click.argument("exec_id")
@click.pass_context
def executions_progress(ctx, exec_id):
    """Show execution progress."""
    state = ctx.obj["state"]
    execution = state.engine.get_execution_status(exec_id)

    if not execution:
        click.echo(f"Error: Execution '{exec_id}' not found", err=True)
        ctx.exit(1)

    progress = state.engine.get_progress(exec_id)

    click.echo(f"\n  Progress: {execution.execution_id}")
    click.echo("  " + "-" * 40)
    click.echo(f"  Total Steps:     {progress.get('total_steps', 0)}")
    click.echo(f"  Completed:       {progress.get('completed_steps', 0)}")
    click.echo(f"  Running:         {progress.get('running_steps', 0)}")
    click.echo(f"  Pending:         {progress.get('pending_steps', 0)}")
    click.echo(f"  Progress:        {progress.get('percent_complete', 0):.1f}%")
    click.echo()


# =============================================================================
# STATUS COMMAND
# =============================================================================

@cli.command()
@click.pass_context
def status(ctx):
    """Show system status."""
    state = ctx.obj["state"]

    agents = state.registry.list_all()
    available = sum(1 for a in agents if state.registry.check_health(a.agent_id).value == "available")
    stats = state.queue.get_stats()

    click.echo("\n  SYSTEM STATUS")
    click.echo("  " + "=" * 40)
    click.echo(f"  Agents:     {available}/{len(agents)} available")
    click.echo(f"  Tasks:      {stats.get('total', 0)} ({stats.get('pending', 0)} pending)")
    click.echo(f"  Workflows:  {len(state.engine.workflows)}")
    click.echo(f"  Executions: {len(state.engine._executions)}")
    click.echo()


# =============================================================================
# CONFIG COMMANDS
# =============================================================================

@cli.group()
def config():
    """Manage configuration."""
    pass


@config.command("show")
@click.pass_context
def config_show(ctx):
    """Show current configuration."""
    state = ctx.obj["state"]

    click.echo("\n  CONFIGURATION")
    click.echo("  " + "=" * 40)

    for key, value in state.config.items():
        click.echo(f"  {key}: {value}")

    click.echo()


@config.command("set")
@click.argument("key")
@click.argument("value")
@click.pass_context
def config_set(ctx, key, value):
    """Set configuration value."""
    state = ctx.obj["state"]

    state.config[key] = value
    click.echo(f"\n  Set {key} = {value}\n")


# =============================================================================
# MAIN
# =============================================================================

def main():
    """CLI entry point."""
    cli(obj={})


if __name__ == "__main__":
    main()
