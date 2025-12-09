"""
Development Console
Owner: Dev (Coder Agent)

Interactive console for development and debugging.
"""

import asyncio
import json
import sys
from typing import Any, Dict, List, Optional
import logging

from .runner import LocalRunner
from .mocks import MockLLM, MockStorage

logger = logging.getLogger(__name__)


class DevConsole:
    """
    Interactive development console.

    Features:
    - Run workflows interactively
    - Inspect step results
    - Test LLM prompts
    - Debug expressions
    """

    def __init__(self):
        self._runner = LocalRunner(mock_llm=True, trace=True)
        self._llm = MockLLM()
        self._storage = MockStorage()
        self._history: List[Dict[str, Any]] = []
        self._variables: Dict[str, Any] = {}

    async def start(self):
        """Start interactive console."""
        print("Agent Suite Development Console")
        print("Type 'help' for available commands")
        print("")

        while True:
            try:
                command = input("> ").strip()

                if not command:
                    continue

                if command.lower() in ("exit", "quit", "q"):
                    print("Goodbye!")
                    break

                await self._execute_command(command)

            except KeyboardInterrupt:
                print("\nUse 'exit' to quit")
            except EOFError:
                break
            except Exception as e:
                print(f"Error: {e}")

    async def _execute_command(self, command: str):
        """Execute a console command."""
        parts = command.split(maxsplit=1)
        cmd = parts[0].lower()
        args = parts[1] if len(parts) > 1 else ""

        commands = {
            "help": self._cmd_help,
            "run": self._cmd_run,
            "load": self._cmd_load,
            "prompt": self._cmd_prompt,
            "set": self._cmd_set,
            "get": self._cmd_get,
            "vars": self._cmd_vars,
            "history": self._cmd_history,
            "clear": self._cmd_clear,
            "inspect": self._cmd_inspect,
        }

        handler = commands.get(cmd)
        if handler:
            await handler(args)
        else:
            print(f"Unknown command: {cmd}")
            print("Type 'help' for available commands")

    async def _cmd_help(self, args: str):
        """Show help."""
        help_text = """
Available Commands:
  run <file>        Run a workflow from file
  load <file>       Load a workflow definition
  prompt <text>     Test a prompt with mock LLM
  set <key> <value> Set a variable
  get <key>         Get a variable value
  vars              List all variables
  history           Show command history
  inspect <step>    Inspect last execution step
  clear             Clear console
  exit              Exit console

Examples:
  > load workflow.yaml
  > run workflow.yaml --input name=test
  > prompt "Analyze this data: {data}"
  > set api_key sk-test123
        """
        print(help_text)

    async def _cmd_run(self, args: str):
        """Run a workflow."""
        parts = args.split()
        if not parts:
            print("Usage: run <file> [--input key=value ...]")
            return

        file_path = parts[0]
        inputs = {}

        # Parse inputs
        i = 1
        while i < len(parts):
            if parts[i] == "--input" and i + 1 < len(parts):
                kv = parts[i + 1]
                if "=" in kv:
                    key, value = kv.split("=", 1)
                    inputs[key] = value
                i += 2
            else:
                i += 1

        # Load workflow
        try:
            workflow = self._load_file(file_path)
        except Exception as e:
            print(f"Error loading workflow: {e}")
            return

        # Run workflow
        print(f"Running workflow: {workflow.get('name', file_path)}")
        print(f"Inputs: {inputs}")
        print("")

        try:
            result = await self._runner.run(workflow, inputs)
            print("")
            print("=== Workflow Complete ===")
            print(f"Outputs: {json.dumps(result, indent=2, default=str)}")

            self._history.append({
                "command": f"run {args}",
                "result": result,
            })

        except Exception as e:
            print(f"Workflow failed: {e}")

    async def _cmd_load(self, args: str):
        """Load a workflow file."""
        if not args:
            print("Usage: load <file>")
            return

        try:
            workflow = self._load_file(args)
            self._variables["workflow"] = workflow

            print(f"Loaded workflow: {workflow.get('name', args)}")
            print(f"Steps: {len(workflow.get('steps', []))}")
            print(f"Inputs: {list(workflow.get('inputs', {}).keys())}")
            print(f"Outputs: {list(workflow.get('outputs', {}).keys())}")

        except Exception as e:
            print(f"Error: {e}")

    async def _cmd_prompt(self, args: str):
        """Test a prompt with mock LLM."""
        if not args:
            print("Usage: prompt <text>")
            return

        # Substitute variables
        prompt = args
        for key, value in self._variables.items():
            prompt = prompt.replace(f"{{{key}}}", str(value))

        print(f"Prompt: {prompt}")
        print("")

        response = await self._llm.complete(prompt)

        print("=== Response ===")
        print(response["content"])
        print("")
        print(f"Tokens: {response['usage']}")

    async def _cmd_set(self, args: str):
        """Set a variable."""
        parts = args.split(maxsplit=1)
        if len(parts) < 2:
            print("Usage: set <key> <value>")
            return

        key, value = parts

        # Try to parse as JSON
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            pass

        self._variables[key] = value
        print(f"Set {key} = {value}")

    async def _cmd_get(self, args: str):
        """Get a variable."""
        if not args:
            print("Usage: get <key>")
            return

        value = self._variables.get(args)
        if value is None:
            print(f"Variable not found: {args}")
        else:
            print(f"{args} = {json.dumps(value, indent=2, default=str)}")

    async def _cmd_vars(self, args: str):
        """List all variables."""
        if not self._variables:
            print("No variables set")
            return

        for key, value in self._variables.items():
            value_str = json.dumps(value, default=str)
            if len(value_str) > 50:
                value_str = value_str[:50] + "..."
            print(f"  {key} = {value_str}")

    async def _cmd_history(self, args: str):
        """Show command history."""
        if not self._history:
            print("No history")
            return

        for i, entry in enumerate(self._history[-10:], 1):
            print(f"{i}. {entry['command']}")

    async def _cmd_inspect(self, args: str):
        """Inspect a step from last execution."""
        print("Inspect not yet implemented")

    async def _cmd_clear(self, args: str):
        """Clear console."""
        print("\033[2J\033[H")

    def _load_file(self, file_path: str) -> Dict[str, Any]:
        """Load a workflow file."""
        from pathlib import Path

        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        with open(path) as f:
            if path.suffix in (".yaml", ".yml"):
                try:
                    import yaml
                    return yaml.safe_load(f)
                except ImportError:
                    raise ImportError("PyYAML required for YAML files")
            else:
                return json.load(f)


def main():
    """CLI entry point for dev console."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(message)s",
    )

    console = DevConsole()
    asyncio.run(console.start())


if __name__ == "__main__":
    main()
