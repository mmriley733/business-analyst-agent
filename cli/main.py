"""
CLI Main Entry Point
Owner: Dev (Coder Agent)

Main CLI application using Click.
"""

import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Optional
import logging

# Use click for CLI if available, fallback to argparse
try:
    import click
    HAS_CLICK = True
except ImportError:
    HAS_CLICK = False
    import argparse

from .config import CLIConfig, load_config, save_config


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
)
logger = logging.getLogger(__name__)


if HAS_CLICK:
    @click.group()
    @click.option("--config", "-c", type=click.Path(), help="Config file path")
    @click.option("--profile", "-p", default="default", help="Config profile")
    @click.option("--api-url", envvar="AGENT_API_URL", help="API URL")
    @click.option("--api-key", envvar="AGENT_API_KEY", help="API key")
    @click.option("--verbose", "-v", is_flag=True, help="Verbose output")
    @click.option("--json-output", "-j", is_flag=True, help="JSON output")
    @click.pass_context
    def cli(ctx, config, profile, api_url, api_key, verbose, json_output):
        """Agent Suite CLI - Manage workflows and agents."""
        ctx.ensure_object(dict)

        # Load configuration
        cfg = load_config(config, profile)

        # Override with command-line options
        if api_url:
            cfg.api_url = api_url
        if api_key:
            cfg.api_key = api_key

        ctx.obj["config"] = cfg
        ctx.obj["verbose"] = verbose
        ctx.obj["json_output"] = json_output

        if verbose:
            logging.getLogger().setLevel(logging.DEBUG)

    # Workflow commands
    @cli.group()
    def workflow():
        """Workflow management commands."""
        pass

    @workflow.command("list")
    @click.option("--status", help="Filter by status")
    @click.option("--limit", default=20, help="Max results")
    @click.pass_context
    def workflow_list(ctx, status, limit):
        """List workflows."""
        config = ctx.obj["config"]

        async def _list():
            from .client import APIClient
            async with APIClient(config) as client:
                workflows = await client.list_workflows(status=status, limit=limit)
                return workflows

        result = asyncio.run(_list())
        _output(ctx, result, "workflows")

    @workflow.command("get")
    @click.argument("workflow_id")
    @click.pass_context
    def workflow_get(ctx, workflow_id):
        """Get workflow details."""
        config = ctx.obj["config"]

        async def _get():
            from .client import APIClient
            async with APIClient(config) as client:
                return await client.get_workflow(workflow_id)

        result = asyncio.run(_get())
        _output(ctx, result, "workflow")

    @workflow.command("create")
    @click.option("--file", "-f", type=click.Path(exists=True), help="Workflow definition file")
    @click.option("--name", help="Workflow name")
    @click.option("--description", help="Workflow description")
    @click.pass_context
    def workflow_create(ctx, file, name, description):
        """Create a new workflow."""
        config = ctx.obj["config"]

        if file:
            with open(file) as f:
                definition = json.load(f)
        else:
            if not name:
                raise click.UsageError("Either --file or --name is required")
            definition = {"name": name, "description": description}

        async def _create():
            from .client import APIClient
            async with APIClient(config) as client:
                return await client.create_workflow(definition)

        result = asyncio.run(_create())
        click.echo(f"Created workflow: {result.get('id')}")

    @workflow.command("run")
    @click.argument("workflow_id")
    @click.option("--input", "-i", multiple=True, help="Input key=value")
    @click.option("--wait", "-w", is_flag=True, help="Wait for completion")
    @click.option("--timeout", default=300, help="Wait timeout in seconds")
    @click.pass_context
    def workflow_run(ctx, workflow_id, input, wait, timeout):
        """Run a workflow."""
        config = ctx.obj["config"]

        # Parse inputs
        inputs = {}
        for item in input:
            if "=" in item:
                key, value = item.split("=", 1)
                inputs[key] = value

        async def _run():
            from .client import APIClient
            async with APIClient(config) as client:
                execution = await client.run_workflow(workflow_id, inputs)

                if wait:
                    execution = await client.wait_for_execution(
                        execution["id"],
                        timeout=timeout,
                    )

                return execution

        result = asyncio.run(_run())
        _output(ctx, result, "execution")

    @workflow.command("delete")
    @click.argument("workflow_id")
    @click.option("--force", "-f", is_flag=True, help="Skip confirmation")
    @click.pass_context
    def workflow_delete(ctx, workflow_id, force):
        """Delete a workflow."""
        config = ctx.obj["config"]

        if not force:
            click.confirm(f"Delete workflow {workflow_id}?", abort=True)

        async def _delete():
            from .client import APIClient
            async with APIClient(config) as client:
                return await client.delete_workflow(workflow_id)

        asyncio.run(_delete())
        click.echo(f"Deleted workflow: {workflow_id}")

    # Agent commands
    @cli.group()
    def agent():
        """Agent management commands."""
        pass

    @agent.command("list")
    @click.option("--type", "agent_type", help="Filter by agent type")
    @click.option("--status", help="Filter by status")
    @click.pass_context
    def agent_list(ctx, agent_type, status):
        """List agents."""
        config = ctx.obj["config"]

        async def _list():
            from .client import APIClient
            async with APIClient(config) as client:
                return await client.list_agents(agent_type=agent_type, status=status)

        result = asyncio.run(_list())
        _output(ctx, result, "agents")

    @agent.command("status")
    @click.argument("agent_id")
    @click.pass_context
    def agent_status(ctx, agent_id):
        """Get agent status."""
        config = ctx.obj["config"]

        async def _status():
            from .client import APIClient
            async with APIClient(config) as client:
                return await client.get_agent_status(agent_id)

        result = asyncio.run(_status())
        _output(ctx, result, "agent")

    # Execution commands
    @cli.group()
    def execution():
        """Execution management commands."""
        pass

    @execution.command("list")
    @click.option("--workflow-id", help="Filter by workflow")
    @click.option("--status", help="Filter by status")
    @click.option("--limit", default=20, help="Max results")
    @click.pass_context
    def execution_list(ctx, workflow_id, status, limit):
        """List executions."""
        config = ctx.obj["config"]

        async def _list():
            from .client import APIClient
            async with APIClient(config) as client:
                return await client.list_executions(
                    workflow_id=workflow_id,
                    status=status,
                    limit=limit,
                )

        result = asyncio.run(_list())
        _output(ctx, result, "executions")

    @execution.command("get")
    @click.argument("execution_id")
    @click.pass_context
    def execution_get(ctx, execution_id):
        """Get execution details."""
        config = ctx.obj["config"]

        async def _get():
            from .client import APIClient
            async with APIClient(config) as client:
                return await client.get_execution(execution_id)

        result = asyncio.run(_get())
        _output(ctx, result, "execution")

    @execution.command("cancel")
    @click.argument("execution_id")
    @click.pass_context
    def execution_cancel(ctx, execution_id):
        """Cancel an execution."""
        config = ctx.obj["config"]

        async def _cancel():
            from .client import APIClient
            async with APIClient(config) as client:
                return await client.cancel_execution(execution_id)

        asyncio.run(_cancel())
        click.echo(f"Cancelled execution: {execution_id}")

    @execution.command("logs")
    @click.argument("execution_id")
    @click.option("--follow", "-f", is_flag=True, help="Follow logs")
    @click.option("--tail", default=100, help="Number of lines")
    @click.pass_context
    def execution_logs(ctx, execution_id, follow, tail):
        """View execution logs."""
        config = ctx.obj["config"]

        async def _logs():
            from .client import APIClient
            async with APIClient(config) as client:
                if follow:
                    async for log in client.stream_logs(execution_id):
                        click.echo(log)
                else:
                    logs = await client.get_logs(execution_id, tail=tail)
                    for log in logs:
                        click.echo(log)

        asyncio.run(_logs())

    # Config commands
    @cli.group()
    def config():
        """Configuration commands."""
        pass

    @config.command("init")
    @click.option("--api-url", prompt=True, help="API URL")
    @click.option("--api-key", prompt=True, hide_input=True, help="API key")
    @click.pass_context
    def config_init(ctx, api_url, api_key):
        """Initialize configuration."""
        cfg = CLIConfig(api_url=api_url, api_key=api_key)
        save_config(cfg)
        click.echo("Configuration saved!")

    @config.command("show")
    @click.pass_context
    def config_show(ctx):
        """Show current configuration."""
        cfg = ctx.obj["config"]
        click.echo(f"API URL: {cfg.api_url}")
        click.echo(f"API Key: {'*' * 8 if cfg.api_key else 'Not set'}")
        click.echo(f"Profile: {cfg.profile}")

    @config.command("set")
    @click.argument("key")
    @click.argument("value")
    @click.pass_context
    def config_set(ctx, key, value):
        """Set a configuration value."""
        cfg = ctx.obj["config"]
        if hasattr(cfg, key):
            setattr(cfg, key, value)
            save_config(cfg)
            click.echo(f"Set {key} = {value}")
        else:
            raise click.UsageError(f"Unknown config key: {key}")

    # Dev commands
    @cli.group()
    def dev():
        """Development commands."""
        pass

    @dev.command("serve")
    @click.option("--port", default=8000, help="Port number")
    @click.option("--reload", is_flag=True, help="Auto-reload on changes")
    @click.pass_context
    def dev_serve(ctx, port, reload):
        """Start local development server."""
        click.echo(f"Starting dev server on port {port}...")
        # This would start a local development server
        click.echo("Dev server not yet implemented")

    @dev.command("validate")
    @click.argument("file", type=click.Path(exists=True))
    @click.pass_context
    def dev_validate(ctx, file):
        """Validate a workflow definition."""
        with open(file) as f:
            definition = json.load(f)

        # Basic validation
        errors = []
        if "name" not in definition:
            errors.append("Missing 'name' field")
        if "steps" not in definition:
            errors.append("Missing 'steps' field")

        if errors:
            for error in errors:
                click.echo(f"Error: {error}", err=True)
            sys.exit(1)
        else:
            click.echo("Validation passed!")

    def _output(ctx, data, key=None):
        """Output data in appropriate format."""
        if ctx.obj.get("json_output"):
            click.echo(json.dumps(data, indent=2, default=str))
        else:
            if isinstance(data, list):
                for item in data:
                    _print_item(item)
            elif isinstance(data, dict):
                _print_item(data)
            else:
                click.echo(data)

    def _print_item(item):
        """Pretty print an item."""
        if isinstance(item, dict):
            for key, value in item.items():
                if isinstance(value, (dict, list)):
                    value = json.dumps(value, default=str)
                click.echo(f"  {key}: {value}")
            click.echo("")
        else:
            click.echo(f"  {item}")

else:
    # Fallback to argparse
    def cli():
        parser = argparse.ArgumentParser(
            description="Agent Suite CLI - Manage workflows and agents"
        )
        parser.add_argument("--config", "-c", help="Config file path")
        parser.add_argument("--api-url", help="API URL")
        parser.add_argument("--api-key", help="API key")
        parser.add_argument("--verbose", "-v", action="store_true")

        subparsers = parser.add_subparsers(dest="command")

        # Workflow commands
        workflow_parser = subparsers.add_parser("workflow", help="Workflow commands")
        workflow_sub = workflow_parser.add_subparsers(dest="subcommand")

        list_parser = workflow_sub.add_parser("list", help="List workflows")
        list_parser.add_argument("--status", help="Filter by status")

        get_parser = workflow_sub.add_parser("get", help="Get workflow")
        get_parser.add_argument("workflow_id", help="Workflow ID")

        args = parser.parse_args()
        print(f"Command: {args.command}")


def main():
    """Main entry point."""
    if HAS_CLICK:
        cli()
    else:
        cli()


if __name__ == "__main__":
    main()
