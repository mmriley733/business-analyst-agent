"""
DSL Validator
Owner: Dev (Coder Agent)

Validates workflow DSL definitions.
"""

import re
from typing import Any, Dict, List, Optional, Set
import logging

from .nodes import (
    WorkflowNode,
    StepNode,
    AgentNode,
    ConditionNode,
    LoopNode,
    ParallelNode,
    InputNode,
)

logger = logging.getLogger(__name__)


class ValidationError:
    """A validation error."""

    def __init__(
        self,
        message: str,
        path: str = "",
        severity: str = "error",
        line: int = 0,
    ):
        self.message = message
        self.path = path
        self.severity = severity  # "error", "warning", "info"
        self.line = line

    def __str__(self) -> str:
        loc = f" at {self.path}" if self.path else ""
        return f"[{self.severity.upper()}]{loc}: {self.message}"


class ValidationResult:
    """Result of validation."""

    def __init__(self):
        self.errors: List[ValidationError] = []
        self.warnings: List[ValidationError] = []
        self.is_valid: bool = True

    def add_error(self, message: str, path: str = "", line: int = 0):
        self.errors.append(ValidationError(message, path, "error", line))
        self.is_valid = False

    def add_warning(self, message: str, path: str = "", line: int = 0):
        self.warnings.append(ValidationError(message, path, "warning", line))

    def merge(self, other: "ValidationResult"):
        self.errors.extend(other.errors)
        self.warnings.extend(other.warnings)
        if not other.is_valid:
            self.is_valid = False


class DSLValidator:
    """
    Validator for workflow DSL.

    Checks for:
    - Syntax errors
    - Invalid references
    - Circular dependencies
    - Type mismatches
    - Best practices
    """

    # Valid input types
    VALID_TYPES = {"string", "int", "float", "bool", "list", "dict", "any"}

    # Valid agent types
    VALID_AGENT_TYPES = {
        "researcher", "writer", "coder", "reviewer",
        "planner", "executor", "custom"
    }

    # Valid step types
    VALID_STEP_TYPES = {
        "agent", "http", "transform", "condition", "loop",
        "parallel", "wait", "script", "custom"
    }

    def __init__(self):
        self._step_ids: Set[str] = set()
        self._input_names: Set[str] = set()

    def validate(self, workflow: WorkflowNode) -> ValidationResult:
        """
        Validate a workflow.

        Args:
            workflow: Workflow node to validate

        Returns:
            Validation result
        """
        result = ValidationResult()
        self._step_ids = set()
        self._input_names = set()

        # Validate workflow structure
        self._validate_workflow(workflow, result)

        # Validate inputs
        for inp in workflow.inputs:
            self._validate_input(inp, result)
            self._input_names.add(inp.name)

        # Validate steps
        for step in workflow.steps:
            self._validate_step(step, workflow, result)

        # Validate outputs
        self._validate_outputs(workflow, result)

        # Check for circular dependencies
        self._check_circular_deps(workflow, result)

        return result

    def _validate_workflow(self, workflow: WorkflowNode, result: ValidationResult):
        """Validate workflow structure."""
        if not workflow.name:
            result.add_error("Workflow name is required", "workflow.name")

        if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*$", workflow.name):
            result.add_error(
                f"Invalid workflow name: {workflow.name}. "
                "Must start with letter/underscore and contain only alphanumerics/underscores",
                "workflow.name"
            )

        if not workflow.steps:
            result.add_warning("Workflow has no steps", "workflow.steps")

    def _validate_input(self, inp: InputNode, result: ValidationResult):
        """Validate an input definition."""
        path = f"inputs.{inp.name}"

        if not inp.name:
            result.add_error("Input name is required", path)
            return

        if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*$", inp.name):
            result.add_error(f"Invalid input name: {inp.name}", path)

        if inp.type.lower() not in self.VALID_TYPES:
            result.add_warning(
                f"Unknown input type: {inp.type}. "
                f"Valid types: {', '.join(self.VALID_TYPES)}",
                path
            )

        # Validate default value type
        if inp.default is not None:
            self._validate_value_type(inp.default, inp.type, path, result)

    def _validate_value_type(
        self,
        value: Any,
        expected_type: str,
        path: str,
        result: ValidationResult,
    ):
        """Validate that a value matches expected type."""
        type_map = {
            "string": str,
            "int": int,
            "float": (int, float),
            "bool": bool,
            "list": list,
            "dict": dict,
        }

        expected = type_map.get(expected_type.lower())
        if expected and not isinstance(value, expected):
            result.add_warning(
                f"Default value type mismatch: expected {expected_type}, "
                f"got {type(value).__name__}",
                path
            )

    def _validate_step(
        self,
        step: Any,
        workflow: WorkflowNode,
        result: ValidationResult,
    ):
        """Validate a step."""
        if isinstance(step, AgentNode):
            self._validate_agent_step(step, workflow, result)
        elif isinstance(step, StepNode):
            self._validate_generic_step(step, workflow, result)
        elif isinstance(step, ConditionNode):
            self._validate_condition(step, workflow, result)
        elif isinstance(step, LoopNode):
            self._validate_loop(step, workflow, result)
        elif isinstance(step, ParallelNode):
            self._validate_parallel(step, workflow, result)

    def _validate_generic_step(
        self,
        step: StepNode,
        workflow: WorkflowNode,
        result: ValidationResult,
    ):
        """Validate a generic step."""
        path = f"steps.{step.id}"

        # Check step ID
        if not step.id:
            result.add_error("Step ID is required", path)
            return

        if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*$", step.id):
            result.add_error(f"Invalid step ID: {step.id}", path)

        if step.id in self._step_ids:
            result.add_error(f"Duplicate step ID: {step.id}", path)
        self._step_ids.add(step.id)

        # Check step type
        if step.step_type and step.step_type not in self.VALID_STEP_TYPES:
            result.add_warning(
                f"Unknown step type: {step.step_type}",
                f"{path}.type"
            )

        # Validate dependencies
        self._validate_dependencies(step.dependencies, path, result)

        # Validate timeout
        if step.timeout is not None and step.timeout <= 0:
            result.add_error(
                f"Invalid timeout: {step.timeout}. Must be positive",
                f"{path}.timeout"
            )

        # Validate expressions in config
        self._validate_expressions(step.config, workflow, f"{path}.config", result)
        self._validate_expressions(step.inputs, workflow, f"{path}.inputs", result)

    def _validate_agent_step(
        self,
        step: AgentNode,
        workflow: WorkflowNode,
        result: ValidationResult,
    ):
        """Validate an agent step."""
        path = f"steps.{step.id}"

        # Basic step validation
        if not step.id:
            result.add_error("Step ID is required", path)
            return

        if step.id in self._step_ids:
            result.add_error(f"Duplicate step ID: {step.id}", path)
        self._step_ids.add(step.id)

        # Agent-specific validation
        if step.agent_type not in self.VALID_AGENT_TYPES:
            result.add_warning(
                f"Unknown agent type: {step.agent_type}. "
                f"Valid types: {', '.join(self.VALID_AGENT_TYPES)}",
                f"{path}.agent_type"
            )

        if not step.task:
            result.add_error("Agent task is required", f"{path}.task")

        if step.temperature < 0 or step.temperature > 2:
            result.add_warning(
                f"Temperature {step.temperature} is outside typical range [0, 2]",
                f"{path}.temperature"
            )

        # Validate dependencies
        self._validate_dependencies(step.dependencies, path, result)

        # Validate expressions
        self._validate_expression(step.task, workflow, f"{path}.task", result)
        if step.system_prompt:
            self._validate_expression(
                step.system_prompt, workflow, f"{path}.system_prompt", result
            )

    def _validate_condition(
        self,
        node: ConditionNode,
        workflow: WorkflowNode,
        result: ValidationResult,
    ):
        """Validate a condition node."""
        path = f"steps.{node.id}"

        if not node.condition:
            result.add_error("Condition expression is required", f"{path}.condition")

        if not node.if_branch:
            result.add_warning("Empty if branch", f"{path}.if_branch")

        # Validate branches
        for step in node.if_branch:
            self._validate_step(step, workflow, result)

        for step in node.else_branch:
            self._validate_step(step, workflow, result)

    def _validate_loop(
        self,
        node: LoopNode,
        workflow: WorkflowNode,
        result: ValidationResult,
    ):
        """Validate a loop node."""
        path = f"steps.{node.id}"

        if not node.iterator:
            result.add_error("Loop iterator is required", f"{path}.iterator")

        if not node.collection:
            result.add_error("Loop collection is required", f"{path}.collection")

        if not node.body:
            result.add_warning("Empty loop body", f"{path}.body")

        if node.max_iterations is not None and node.max_iterations <= 0:
            result.add_error(
                f"Invalid max_iterations: {node.max_iterations}",
                f"{path}.max_iterations"
            )

        # Validate body
        for step in node.body:
            self._validate_step(step, workflow, result)

    def _validate_parallel(
        self,
        node: ParallelNode,
        workflow: WorkflowNode,
        result: ValidationResult,
    ):
        """Validate a parallel node."""
        path = f"steps.{node.id}"

        if not node.branches:
            result.add_warning("No parallel branches", f"{path}.branches")

        if node.max_concurrent is not None and node.max_concurrent <= 0:
            result.add_error(
                f"Invalid max_concurrent: {node.max_concurrent}",
                f"{path}.max_concurrent"
            )

        # Validate branches
        for i, branch in enumerate(node.branches):
            for step in branch:
                self._validate_step(step, workflow, result)

    def _validate_dependencies(
        self,
        dependencies: List[str],
        path: str,
        result: ValidationResult,
    ):
        """Validate step dependencies."""
        for dep in dependencies:
            # Handle conditional dependencies (step:true, step:false)
            base_dep = dep.split(":")[0]

            # Dependencies will be validated after all steps are processed
            # For now, just check format
            if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*$", base_dep):
                result.add_error(
                    f"Invalid dependency reference: {dep}",
                    f"{path}.dependencies"
                )

    def _validate_expressions(
        self,
        obj: Any,
        workflow: WorkflowNode,
        path: str,
        result: ValidationResult,
    ):
        """Validate expressions in an object."""
        if isinstance(obj, str):
            self._validate_expression(obj, workflow, path, result)
        elif isinstance(obj, dict):
            for key, value in obj.items():
                self._validate_expressions(value, workflow, f"{path}.{key}", result)
        elif isinstance(obj, list):
            for i, item in enumerate(obj):
                self._validate_expressions(item, workflow, f"{path}[{i}]", result)

    def _validate_expression(
        self,
        text: str,
        workflow: WorkflowNode,
        path: str,
        result: ValidationResult,
    ):
        """Validate a template expression."""
        if not isinstance(text, str):
            return

        # Find all {{ ... }} expressions
        pattern = r"\{\{\s*(.+?)\s*\}\}"
        for match in re.finditer(pattern, text):
            expr = match.group(1)

            # Validate input reference
            if expr.startswith("inputs."):
                input_name = expr[7:].split(".")[0]
                if input_name not in self._input_names:
                    result.add_warning(
                        f"Reference to undefined input: {input_name}",
                        path
                    )

            # Validate step reference
            elif expr.startswith("steps."):
                parts = expr[6:].split(".")
                step_id = parts[0]
                # Note: Can't validate step references until all steps are processed

    def _validate_outputs(self, workflow: WorkflowNode, result: ValidationResult):
        """Validate workflow outputs."""
        for out in workflow.outputs:
            path = f"outputs.{out.name}"

            if not out.name:
                result.add_error("Output name is required", path)
                continue

            if out.from_step and out.from_step not in self._step_ids:
                result.add_error(
                    f"Reference to undefined step: {out.from_step}",
                    path
                )

    def _check_circular_deps(self, workflow: WorkflowNode, result: ValidationResult):
        """Check for circular dependencies."""
        # Build dependency graph
        graph: Dict[str, Set[str]] = {}

        for step in workflow.steps:
            if isinstance(step, (StepNode, AgentNode)):
                graph[step.id] = set()
                for dep in step.dependencies:
                    base_dep = dep.split(":")[0]
                    if base_dep in self._step_ids:
                        graph[step.id].add(base_dep)

        # DFS to detect cycles
        visited = set()
        rec_stack = set()

        def has_cycle(node: str) -> bool:
            visited.add(node)
            rec_stack.add(node)

            for neighbor in graph.get(node, []):
                if neighbor not in visited:
                    if has_cycle(neighbor):
                        return True
                elif neighbor in rec_stack:
                    return True

            rec_stack.remove(node)
            return False

        for node in graph:
            if node not in visited:
                if has_cycle(node):
                    result.add_error(
                        f"Circular dependency detected involving step: {node}",
                        f"steps.{node}"
                    )
                    break


def validate_workflow(workflow: WorkflowNode) -> ValidationResult:
    """
    Validate a workflow.

    Args:
        workflow: Workflow node to validate

    Returns:
        Validation result
    """
    validator = DSLValidator()
    return validator.validate(workflow)
