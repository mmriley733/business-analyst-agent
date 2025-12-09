"""
DSL Parser
Owner: Dev (Coder Agent)

Parser for workflow DSL syntax.
"""

import re
from typing import Any, Dict, List, Optional, Tuple
import logging

from .nodes import (
    WorkflowNode,
    StepNode,
    AgentNode,
    ConditionNode,
    LoopNode,
    ParallelNode,
    InputNode,
    OutputNode,
)

logger = logging.getLogger(__name__)


class ParseError(Exception):
    """DSL parsing error."""

    def __init__(self, message: str, line: int = 0, column: int = 0):
        self.message = message
        self.line = line
        self.column = column
        super().__init__(f"Line {line}: {message}")


class DSLParser:
    """
    Parser for the workflow DSL.

    Supports both YAML-like and custom syntax.

    Example DSL:
    ```
    workflow DataPipeline:
        description: "Process and analyze data"
        version: "1.0"

        inputs:
            data_source: string
            batch_size: int = 100

        steps:
            fetch_data:
                type: http
                url: "{{ inputs.data_source }}"
                method: GET

            process -> fetch_data:
                type: agent
                agent: researcher
                task: "Analyze the data: {{ steps.fetch_data.output }}"

            report -> process:
                type: agent
                agent: writer
                task: "Write a summary report"

        outputs:
            report: steps.report.output
    ```
    """

    def __init__(self):
        self._line = 0
        self._column = 0
        self._lines: List[str] = []
        self._current_indent = 0

    def parse(self, dsl_text: str) -> WorkflowNode:
        """
        Parse DSL text into a WorkflowNode.

        Args:
            dsl_text: DSL text

        Returns:
            Parsed workflow node
        """
        self._lines = dsl_text.strip().split("\n")
        self._line = 0

        # Try YAML-like parsing first
        if self._looks_like_yaml(dsl_text):
            return self._parse_yaml_style()

        # Fall back to custom syntax
        return self._parse_custom_style()

    def _looks_like_yaml(self, text: str) -> bool:
        """Check if text looks like YAML."""
        # Check for common YAML indicators
        return (
            text.strip().startswith("workflow:") or
            text.strip().startswith("name:") or
            "steps:" in text
        )

    def _parse_yaml_style(self) -> WorkflowNode:
        """Parse YAML-style DSL."""
        try:
            import yaml
            data = yaml.safe_load("\n".join(self._lines))
            return self._dict_to_workflow(data)
        except ImportError:
            # Fall back to simple parsing
            return self._parse_simple_yaml()

    def _parse_simple_yaml(self) -> WorkflowNode:
        """Simple YAML-like parser without pyyaml."""
        data = {}
        current_section = None
        current_item = None
        current_indent = 0

        for line_num, line in enumerate(self._lines):
            self._line = line_num + 1

            # Skip empty lines and comments
            if not line.strip() or line.strip().startswith("#"):
                continue

            # Calculate indent
            indent = len(line) - len(line.lstrip())

            # Parse key-value pairs
            if ":" in line:
                key, value = line.split(":", 1)
                key = key.strip()
                value = value.strip()

                if indent == 0:
                    # Top-level key
                    current_section = key
                    if value:
                        data[key] = self._parse_value(value)
                    else:
                        data[key] = {}
                    current_indent = indent

                elif indent > current_indent:
                    # Nested key
                    if current_section:
                        if not isinstance(data.get(current_section), dict):
                            data[current_section] = {}

                        if value:
                            data[current_section][key] = self._parse_value(value)
                        else:
                            data[current_section][key] = {}
                            current_item = key

        return self._dict_to_workflow(data)

    def _parse_value(self, value: str) -> Any:
        """Parse a value string into appropriate type."""
        value = value.strip()

        # Remove quotes
        if (value.startswith('"') and value.endswith('"')) or \
           (value.startswith("'") and value.endswith("'")):
            return value[1:-1]

        # Boolean
        if value.lower() == "true":
            return True
        if value.lower() == "false":
            return False

        # None
        if value.lower() in ("null", "none", "~"):
            return None

        # Number
        try:
            if "." in value:
                return float(value)
            return int(value)
        except ValueError:
            pass

        # List (simple)
        if value.startswith("[") and value.endswith("]"):
            items = value[1:-1].split(",")
            return [self._parse_value(item) for item in items]

        return value

    def _dict_to_workflow(self, data: Dict[str, Any]) -> WorkflowNode:
        """Convert dictionary to WorkflowNode."""
        workflow = WorkflowNode()

        # Get workflow data (might be nested under "workflow" key)
        if "workflow" in data:
            wf_data = data["workflow"]
            workflow.name = data.get("name", wf_data.get("name", "Unnamed"))
        else:
            wf_data = data
            workflow.name = data.get("name", "Unnamed")

        workflow.description = wf_data.get("description")
        workflow.version = wf_data.get("version", "1.0")

        # Parse inputs
        inputs = wf_data.get("inputs", {})
        if isinstance(inputs, dict):
            for name, spec in inputs.items():
                if isinstance(spec, dict):
                    workflow.inputs.append(InputNode(
                        name=name,
                        type=spec.get("type", "string"),
                        default=spec.get("default"),
                        required=spec.get("required", True),
                        description=spec.get("description"),
                    ))
                else:
                    # Simple type annotation
                    workflow.inputs.append(InputNode(
                        name=name,
                        type=str(spec) if spec else "string",
                    ))

        # Parse steps
        steps = wf_data.get("steps", {})
        if isinstance(steps, dict):
            for step_id, step_spec in steps.items():
                step = self._parse_step(step_id, step_spec)
                workflow.steps.append(step)
        elif isinstance(steps, list):
            for i, step_spec in enumerate(steps):
                step_id = step_spec.get("id", f"step_{i}")
                step = self._parse_step(step_id, step_spec)
                workflow.steps.append(step)

        # Parse outputs
        outputs = wf_data.get("outputs", {})
        if isinstance(outputs, dict):
            for name, spec in outputs.items():
                if isinstance(spec, dict):
                    workflow.outputs.append(OutputNode(
                        name=name,
                        from_step=spec.get("from_step"),
                        key=spec.get("key"),
                        expression=spec.get("expression"),
                    ))
                else:
                    # Expression style
                    workflow.outputs.append(OutputNode(
                        name=name,
                        expression=str(spec),
                    ))

        return workflow

    def _parse_step(self, step_id: str, spec: Dict[str, Any]) -> StepNode:
        """Parse a step specification."""
        # Check for dependency notation (step_id -> dep1, dep2)
        dependencies = []
        if "->" in step_id:
            parts = step_id.split("->")
            step_id = parts[0].strip()
            deps = parts[1].strip()
            dependencies = [d.strip() for d in deps.split(",")]

        # Determine if this is an agent step
        if spec.get("type") == "agent" or "agent" in spec:
            return AgentNode(
                id=step_id,
                name=spec.get("name", step_id),
                agent_type=spec.get("agent", spec.get("agent_type", "custom")),
                task=spec.get("task", ""),
                model=spec.get("model", "claude-3-sonnet"),
                temperature=spec.get("temperature", 0.7),
                system_prompt=spec.get("system_prompt"),
                tools=spec.get("tools", []),
                inputs=spec.get("inputs", {}),
                outputs=spec.get("outputs", []),
                dependencies=dependencies or spec.get("dependencies", []),
            )

        # Generic step
        return StepNode(
            id=step_id,
            name=spec.get("name", step_id),
            step_type=spec.get("type", "custom"),
            config={k: v for k, v in spec.items()
                    if k not in ("name", "type", "inputs", "outputs", "dependencies", "timeout", "retry", "condition")},
            inputs=spec.get("inputs", {}),
            outputs=spec.get("outputs", []),
            dependencies=dependencies or spec.get("dependencies", []),
            timeout=spec.get("timeout"),
            retry=spec.get("retry"),
            condition=spec.get("condition"),
        )

    def _parse_custom_style(self) -> WorkflowNode:
        """Parse custom DSL style."""
        workflow = WorkflowNode()

        while self._line < len(self._lines):
            line = self._current_line()

            if not line.strip() or line.strip().startswith("#"):
                self._advance()
                continue

            # Parse workflow declaration
            match = re.match(r"workflow\s+(\w+):", line)
            if match:
                workflow.name = match.group(1)
                self._advance()
                self._parse_workflow_body(workflow)
                break

            self._advance()

        return workflow

    def _parse_workflow_body(self, workflow: WorkflowNode):
        """Parse workflow body in custom style."""
        base_indent = self._get_indent(self._current_line())

        while self._line < len(self._lines):
            line = self._current_line()
            indent = self._get_indent(line)

            if indent < base_indent and line.strip():
                break

            stripped = line.strip()

            if stripped.startswith("description:"):
                workflow.description = stripped.split(":", 1)[1].strip().strip('"\'')
            elif stripped.startswith("version:"):
                workflow.version = stripped.split(":", 1)[1].strip().strip('"\'')
            elif stripped == "inputs:":
                self._advance()
                self._parse_inputs(workflow)
                continue
            elif stripped == "steps:":
                self._advance()
                self._parse_steps(workflow)
                continue
            elif stripped == "outputs:":
                self._advance()
                self._parse_outputs(workflow)
                continue

            self._advance()

    def _parse_inputs(self, workflow: WorkflowNode):
        """Parse inputs section."""
        base_indent = self._get_indent(self._current_line())

        while self._line < len(self._lines):
            line = self._current_line()
            indent = self._get_indent(line)

            if indent < base_indent and line.strip():
                break

            if line.strip():
                # Parse input definition
                match = re.match(r"(\w+):\s*(\w+)(?:\s*=\s*(.+))?", line.strip())
                if match:
                    workflow.inputs.append(InputNode(
                        name=match.group(1),
                        type=match.group(2),
                        default=self._parse_value(match.group(3)) if match.group(3) else None,
                    ))

            self._advance()

    def _parse_steps(self, workflow: WorkflowNode):
        """Parse steps section."""
        base_indent = self._get_indent(self._current_line())

        while self._line < len(self._lines):
            line = self._current_line()
            indent = self._get_indent(line)

            if indent < base_indent and line.strip():
                break

            if line.strip() and not line.strip().startswith("#"):
                step = self._parse_step_definition()
                if step:
                    workflow.steps.append(step)
                continue

            self._advance()

    def _parse_step_definition(self) -> Optional[StepNode]:
        """Parse a single step definition."""
        line = self._current_line().strip()

        # Match step with optional dependencies: "step_name -> dep1, dep2:"
        match = re.match(r"(\w+)(?:\s*->\s*(.+))?:", line)
        if not match:
            self._advance()
            return None

        step_id = match.group(1)
        dependencies = []
        if match.group(2):
            dependencies = [d.strip() for d in match.group(2).split(",")]

        self._advance()

        # Parse step body
        spec = {}
        base_indent = self._get_indent(self._current_line())

        while self._line < len(self._lines):
            line = self._current_line()
            indent = self._get_indent(line)

            if indent < base_indent and line.strip():
                break

            if ":" in line:
                key, value = line.strip().split(":", 1)
                spec[key.strip()] = self._parse_value(value)

            self._advance()

        spec["dependencies"] = dependencies
        return self._parse_step(step_id, spec)

    def _parse_outputs(self, workflow: WorkflowNode):
        """Parse outputs section."""
        base_indent = self._get_indent(self._current_line())

        while self._line < len(self._lines):
            line = self._current_line()
            indent = self._get_indent(line)

            if indent < base_indent and line.strip():
                break

            if ":" in line.strip():
                name, expr = line.strip().split(":", 1)
                workflow.outputs.append(OutputNode(
                    name=name.strip(),
                    expression=expr.strip(),
                ))

            self._advance()

    def _current_line(self) -> str:
        """Get current line."""
        if self._line < len(self._lines):
            return self._lines[self._line]
        return ""

    def _advance(self):
        """Advance to next line."""
        self._line += 1

    def _get_indent(self, line: str) -> int:
        """Get indentation level."""
        return len(line) - len(line.lstrip())


def parse_workflow(dsl_text: str) -> WorkflowNode:
    """
    Parse DSL text into a workflow.

    Args:
        dsl_text: DSL text

    Returns:
        Parsed workflow node
    """
    parser = DSLParser()
    return parser.parse(dsl_text)
