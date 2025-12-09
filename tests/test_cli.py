"""
Tests for CLI Tool (Phase 6.2)

TDD RED Phase: Writing tests before implementation.
These tests define the expected behavior of the CLI tool.
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from click.testing import CliRunner


# =============================================================================
# TEST: CLI Setup
# =============================================================================

class TestCLISetup:
    """Tests for CLI initialization."""

    def test_cli_exists(self):
        """CLI should be importable."""
        from cli import cli

        assert cli is not None

    def test_cli_has_help(self):
        """CLI should show help text."""
        from cli import cli

        runner = CliRunner()
        result = runner.invoke(cli, ["--help"])

        assert result.exit_code == 0
        assert "AI Agent Suite" in result.output or "agent" in result.output.lower()

    def test_cli_has_version(self):
        """CLI should show version."""
        from cli import cli

        runner = CliRunner()
        result = runner.invoke(cli, ["--version"])

        assert result.exit_code == 0
        assert "1.0" in result.output or "version" in result.output.lower()


# =============================================================================
# TEST: Agent Commands
# =============================================================================

class TestAgentCommands:
    """Tests for agent management commands."""

    def test_agents_list(self):
        """agents list should show all agents."""
        from cli import cli

        runner = CliRunner()
        result = runner.invoke(cli, ["agents", "list"])

        assert result.exit_code == 0
        assert "dev-coder" in result.output or "betty" in result.output.lower()

    def test_agents_show(self):
        """agents show should display agent details."""
        from cli import cli

        runner = CliRunner()
        result = runner.invoke(cli, ["agents", "show", "dev-coder"])

        assert result.exit_code == 0
        assert "dev-coder" in result.output or "coder" in result.output.lower()

    def test_agents_show_not_found(self):
        """agents show should handle unknown agent."""
        from cli import cli

        runner = CliRunner()
        result = runner.invoke(cli, ["agents", "show", "nonexistent"])

        assert result.exit_code != 0 or "not found" in result.output.lower()

    def test_agents_capabilities(self):
        """agents capabilities should list capabilities."""
        from cli import cli

        runner = CliRunner()
        result = runner.invoke(cli, ["agents", "capabilities"])

        assert result.exit_code == 0


# =============================================================================
# TEST: Task Commands
# =============================================================================

class TestTaskCommands:
    """Tests for task management commands."""

    def test_tasks_list(self):
        """tasks list should show all tasks."""
        from cli import cli

        runner = CliRunner()
        result = runner.invoke(cli, ["tasks", "list"])

        assert result.exit_code == 0

    def test_tasks_create(self):
        """tasks create should add a new task."""
        from cli import cli

        runner = CliRunner()
        result = runner.invoke(cli, ["tasks", "create", "Test task"])

        assert result.exit_code == 0
        assert "task" in result.output.lower()

    def test_tasks_create_with_priority(self):
        """tasks create should accept priority flag."""
        from cli import cli

        runner = CliRunner()
        result = runner.invoke(cli, ["tasks", "create", "Urgent task", "--priority", "high"])

        assert result.exit_code == 0

    def test_tasks_show(self):
        """tasks show should display task details."""
        from cli import cli

        runner = CliRunner()
        # Create a task first
        create_result = runner.invoke(cli, ["tasks", "create", "Show test task"])

        # Extract task ID from output (should contain task-*)
        import re
        match = re.search(r'task-\S+', create_result.output)
        if match:
            task_id = match.group(0)
            result = runner.invoke(cli, ["tasks", "show", task_id])
            assert result.exit_code == 0

    def test_tasks_stats(self):
        """tasks stats should show queue statistics."""
        from cli import cli

        runner = CliRunner()
        result = runner.invoke(cli, ["tasks", "stats"])

        assert result.exit_code == 0
        assert "pending" in result.output.lower() or "queue" in result.output.lower()

    def test_tasks_cancel(self):
        """tasks cancel should cancel a task."""
        from cli import cli

        runner = CliRunner()
        # Create a task first
        create_result = runner.invoke(cli, ["tasks", "create", "Cancel test task"])

        import re
        match = re.search(r'task-\S+', create_result.output)
        if match:
            task_id = match.group(0)
            result = runner.invoke(cli, ["tasks", "cancel", task_id])
            assert result.exit_code == 0


# =============================================================================
# TEST: Workflow Commands
# =============================================================================

class TestWorkflowCommands:
    """Tests for workflow management commands."""

    def test_workflows_list(self):
        """workflows list should show all workflows."""
        from cli import cli

        runner = CliRunner()
        result = runner.invoke(cli, ["workflows", "list"])

        assert result.exit_code == 0

    def test_workflows_create(self):
        """workflows create should create from YAML."""
        from cli import cli

        yaml_content = """
name: test-cli-workflow
description: Test workflow
steps:
  - name: step1
    agent: dev-coder
    task: Do something
"""
        runner = CliRunner()
        with runner.isolated_filesystem():
            with open("workflow.yaml", "w") as f:
                f.write(yaml_content)

            result = runner.invoke(cli, ["workflows", "create", "workflow.yaml"])
            assert result.exit_code == 0

    def test_workflows_show(self):
        """workflows show should display workflow details."""
        from cli import cli

        yaml_content = """
name: show-test-workflow
steps:
  - name: s1
    agent: dev-coder
    task: Task
"""
        runner = CliRunner()
        with runner.isolated_filesystem():
            with open("workflow.yaml", "w") as f:
                f.write(yaml_content)

            runner.invoke(cli, ["workflows", "create", "workflow.yaml"])
            result = runner.invoke(cli, ["workflows", "show", "show-test-workflow"])

            assert result.exit_code == 0

    def test_workflows_run(self):
        """workflows run should start execution."""
        from cli import cli

        yaml_content = """
name: run-test-workflow
steps:
  - name: s1
    agent: dev-coder
    task: Task
"""
        runner = CliRunner()
        with runner.isolated_filesystem():
            with open("workflow.yaml", "w") as f:
                f.write(yaml_content)

            runner.invoke(cli, ["workflows", "create", "workflow.yaml"])
            result = runner.invoke(cli, ["workflows", "run", "run-test-workflow"])

            assert result.exit_code == 0
            assert "execution" in result.output.lower() or "started" in result.output.lower()

    def test_workflows_graph(self):
        """workflows graph should show workflow structure."""
        from cli import cli

        yaml_content = """
name: graph-test-workflow
steps:
  - name: a
    agent: dev-coder
    task: A
  - name: b
    agent: dev-coder
    task: B
    depends_on:
      - a
"""
        runner = CliRunner()
        with runner.isolated_filesystem():
            with open("workflow.yaml", "w") as f:
                f.write(yaml_content)

            runner.invoke(cli, ["workflows", "create", "workflow.yaml"])
            result = runner.invoke(cli, ["workflows", "graph", "graph-test-workflow"])

            assert result.exit_code == 0


# =============================================================================
# TEST: Execution Commands
# =============================================================================

class TestExecutionCommands:
    """Tests for execution management commands."""

    def test_executions_list(self):
        """executions list should show all executions."""
        from cli import cli

        runner = CliRunner()
        result = runner.invoke(cli, ["executions", "list"])

        assert result.exit_code == 0

    def test_executions_show(self):
        """executions show should display execution details."""
        from cli import cli

        yaml_content = """
name: exec-show-workflow
steps:
  - name: s1
    agent: dev-coder
    task: Task
"""
        runner = CliRunner()
        with runner.isolated_filesystem():
            with open("workflow.yaml", "w") as f:
                f.write(yaml_content)

            runner.invoke(cli, ["workflows", "create", "workflow.yaml"])
            run_result = runner.invoke(cli, ["workflows", "run", "exec-show-workflow"])

            # Extract execution ID
            import re
            match = re.search(r'[a-f0-9]{8}', run_result.output)
            if match:
                exec_id = match.group(0)
                result = runner.invoke(cli, ["executions", "show", exec_id])
                assert result.exit_code == 0

    def test_executions_progress(self):
        """executions progress should show progress."""
        from cli import cli

        yaml_content = """
name: exec-progress-workflow
steps:
  - name: s1
    agent: dev-coder
    task: Task
"""
        runner = CliRunner()
        with runner.isolated_filesystem():
            with open("workflow.yaml", "w") as f:
                f.write(yaml_content)

            runner.invoke(cli, ["workflows", "create", "workflow.yaml"])
            run_result = runner.invoke(cli, ["workflows", "run", "exec-progress-workflow"])

            import re
            match = re.search(r'[a-f0-9]{8}', run_result.output)
            if match:
                exec_id = match.group(0)
                result = runner.invoke(cli, ["executions", "progress", exec_id])
                assert result.exit_code == 0


# =============================================================================
# TEST: Status Command
# =============================================================================

class TestStatusCommand:
    """Tests for status command."""

    def test_status(self):
        """status should show system overview."""
        from cli import cli

        runner = CliRunner()
        result = runner.invoke(cli, ["status"])

        assert result.exit_code == 0
        assert "agent" in result.output.lower() or "status" in result.output.lower()


# =============================================================================
# TEST: Config Commands
# =============================================================================

class TestConfigCommands:
    """Tests for configuration commands."""

    def test_config_show(self):
        """config show should display configuration."""
        from cli import cli

        runner = CliRunner()
        result = runner.invoke(cli, ["config", "show"])

        assert result.exit_code == 0

    def test_config_set(self):
        """config set should update configuration."""
        from cli import cli

        runner = CliRunner()
        result = runner.invoke(cli, ["config", "set", "api_url", "http://localhost:8000"])

        assert result.exit_code == 0
