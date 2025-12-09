"""
DSL Compiler
Owner: Dev (Coder Agent)

Compiles DSL AST to executable workflow definitions.
"""

import re
import uuid
from typing import Any, Dict, List, Optional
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


class CompileError(Exception):
    """DSL compilation error."""

    def __init__(self, message: str, node: Optional[Any] = None):
        self.message = message
        self.node = node
        super().__init__(message)


class DSLCompiler:
    """
    Compiler for workflow DSL.

    Transforms AST nodes into executable workflow definitions.
    """

    def __init__(self):
        self._variables: Dict[str, Any] = {}
        self._step_outputs: Dict[str, Dict[str, Any]] = {}

    def compile(self, workflow_node: WorkflowNode) -> Dict[str, Any]:
        """
        Compile a WorkflowNode to executable definition.

        Args:
            workflow_node: Parsed workflow AST

        Returns:
            Executable workflow definition
        """
        # Initialize variable scope
        self._variables = {}
        self._step_outputs = {}

        # Build workflow definition
        definition = {
            "id": str(uuid.uuid4()),
            "name": workflow_node.name,
            "description": workflow_node.description,
            "version": workflow_node.version,
            "inputs": self._compile_inputs(workflow_node.inputs),
            "outputs": self._compile_outputs(workflow_node.outputs),
            "steps": [],
            "metadata": workflow_node.metadata,
        }

        # Compile steps
        for step in workflow_node.steps:
            compiled = self._compile_step(step)
            if isinstance(compiled, list):
                definition["steps"].extend(compiled)
            else:
                definition["steps"].append(compiled)

        # Resolve dependencies and order
        definition["steps"] = self._resolve_order(definition["steps"])

        return definition

    def _compile_inputs(self, inputs: List[InputNode]) -> Dict[str, Any]:
        """Compile input definitions."""
        result = {}
        for inp in inputs:
            result[inp.name] = {
                "type": inp.type,
                "default": inp.default,
                "required": inp.required,
                "description": inp.description,
            }
        return result

    def _compile_outputs(self, outputs: List[OutputNode]) -> Dict[str, Any]:
        """Compile output definitions."""
        result = {}
        for out in outputs:
            if out.expression:
                result[out.name] = {
                    "expression": out.expression,
                }
            else:
                result[out.name] = {
                    "from_step": out.from_step,
                    "key": out.key,
                }
        return result

    def _compile_step(
        self,
        step: Any,
    ) -> Dict[str, Any] | List[Dict[str, Any]]:
        """Compile a step node."""
        if isinstance(step, AgentNode):
            return self._compile_agent_step(step)
        elif isinstance(step, StepNode):
            return self._compile_generic_step(step)
        elif isinstance(step, ConditionNode):
            return self._compile_condition(step)
        elif isinstance(step, LoopNode):
            return self._compile_loop(step)
        elif isinstance(step, ParallelNode):
            return self._compile_parallel(step)
        else:
            raise CompileError(f"Unknown step type: {type(step)}", step)

    def _compile_generic_step(self, step: StepNode) -> Dict[str, Any]:
        """Compile a generic step."""
        compiled = {
            "id": step.id,
            "name": step.name,
            "type": step.step_type,
            "config": self._resolve_expressions(step.config),
            "inputs": self._resolve_expressions(step.inputs),
            "outputs": step.outputs,
            "dependencies": step.dependencies,
        }

        if step.timeout:
            compiled["timeout"] = step.timeout

        if step.retry:
            compiled["retry"] = step.retry

        if step.condition:
            compiled["condition"] = step.condition

        return compiled

    def _compile_agent_step(self, step: AgentNode) -> Dict[str, Any]:
        """Compile an agent step."""
        return {
            "id": step.id,
            "name": step.name,
            "type": "agent",
            "config": {
                "agent_type": step.agent_type,
                "task": self._resolve_expression(step.task),
                "model": step.model,
                "temperature": step.temperature,
                "system_prompt": self._resolve_expression(step.system_prompt) if step.system_prompt else None,
                "tools": step.tools,
            },
            "inputs": self._resolve_expressions(step.inputs),
            "outputs": step.outputs,
            "dependencies": step.dependencies,
        }

    def _compile_condition(self, node: ConditionNode) -> List[Dict[str, Any]]:
        """Compile a conditional branch."""
        # Create condition step
        condition_step = {
            "id": node.id,
            "name": f"Condition: {node.id}",
            "type": "condition",
            "config": {
                "condition": node.condition,
            },
            "dependencies": [],
        }

        steps = [condition_step]

        # Compile if branch
        for step in node.if_branch:
            compiled = self._compile_step(step)
            if isinstance(compiled, list):
                for s in compiled:
                    s["dependencies"].append(f"{node.id}:true")
                steps.extend(compiled)
            else:
                compiled["dependencies"].append(f"{node.id}:true")
                steps.append(compiled)

        # Compile else branch
        for step in node.else_branch:
            compiled = self._compile_step(step)
            if isinstance(compiled, list):
                for s in compiled:
                    s["dependencies"].append(f"{node.id}:false")
                steps.extend(compiled)
            else:
                compiled["dependencies"].append(f"{node.id}:false")
                steps.append(compiled)

        return steps

    def _compile_loop(self, node: LoopNode) -> List[Dict[str, Any]]:
        """Compile a loop construct."""
        # Create loop control step
        loop_step = {
            "id": node.id,
            "name": f"Loop: {node.id}",
            "type": "loop",
            "config": {
                "iterator": node.iterator,
                "collection": node.collection,
                "max_iterations": node.max_iterations,
            },
            "dependencies": [],
        }

        steps = [loop_step]

        # Compile loop body
        body_steps = []
        for step in node.body:
            compiled = self._compile_step(step)
            if isinstance(compiled, list):
                body_steps.extend(compiled)
            else:
                body_steps.append(compiled)

        # Mark body steps as part of loop
        for step in body_steps:
            step["loop_parent"] = node.id
            if not step["dependencies"]:
                step["dependencies"] = [node.id]

        steps.extend(body_steps)

        return steps

    def _compile_parallel(self, node: ParallelNode) -> List[Dict[str, Any]]:
        """Compile parallel execution."""
        # Create parallel control step
        parallel_step = {
            "id": node.id,
            "name": f"Parallel: {node.id}",
            "type": "parallel",
            "config": {
                "wait_all": node.wait_all,
                "max_concurrent": node.max_concurrent,
            },
            "dependencies": [],
        }

        steps = [parallel_step]

        # Compile branches
        for branch_idx, branch in enumerate(node.branches):
            branch_steps = []
            for step in branch:
                compiled = self._compile_step(step)
                if isinstance(compiled, list):
                    branch_steps.extend(compiled)
                else:
                    branch_steps.append(compiled)

            # Mark branch steps
            for step in branch_steps:
                step["parallel_branch"] = branch_idx
                step["parallel_parent"] = node.id
                if not step["dependencies"]:
                    step["dependencies"] = [node.id]

            steps.extend(branch_steps)

        return steps

    def _resolve_expressions(self, obj: Any) -> Any:
        """Resolve template expressions in an object."""
        if isinstance(obj, str):
            return self._resolve_expression(obj)
        elif isinstance(obj, dict):
            return {k: self._resolve_expressions(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._resolve_expressions(item) for item in obj]
        return obj

    def _resolve_expression(self, text: str) -> str:
        """
        Resolve template expressions in text.

        Supports:
        - {{ inputs.name }} - Input reference
        - {{ steps.step_id.output }} - Step output reference
        - {{ variables.name }} - Variable reference
        """
        if not isinstance(text, str):
            return text

        # Find all {{ ... }} expressions
        pattern = r"\{\{\s*(.+?)\s*\}\}"

        def replace(match):
            expr = match.group(1)

            # Input reference
            if expr.startswith("inputs."):
                return f"${{inputs.{expr[7:]}}}"

            # Step output reference
            if expr.startswith("steps."):
                parts = expr[6:].split(".", 1)
                step_id = parts[0]
                key = parts[1] if len(parts) > 1 else "output"
                return f"${{steps.{step_id}.{key}}}"

            # Variable reference
            if expr.startswith("variables."):
                return f"${{variables.{expr[10:]}}}"

            # Keep as is
            return f"${{{expr}}}"

        return re.sub(pattern, replace, text)

    def _resolve_order(self, steps: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Resolve step execution order based on dependencies.

        Returns steps in topological order.
        """
        # Build dependency graph
        step_map = {s["id"]: s for s in steps}
        in_degree = {s["id"]: 0 for s in steps}

        for step in steps:
            for dep in step.get("dependencies", []):
                # Handle conditional dependencies (step:true, step:false)
                base_dep = dep.split(":")[0]
                if base_dep in step_map:
                    in_degree[step["id"]] += 1

        # Topological sort
        queue = [sid for sid, degree in in_degree.items() if degree == 0]
        ordered = []

        while queue:
            current = queue.pop(0)
            ordered.append(step_map[current])

            # Decrease in-degree for dependent steps
            for step in steps:
                for dep in step.get("dependencies", []):
                    base_dep = dep.split(":")[0]
                    if base_dep == current:
                        in_degree[step["id"]] -= 1
                        if in_degree[step["id"]] == 0:
                            queue.append(step["id"])

        # Check for cycles
        if len(ordered) != len(steps):
            raise CompileError(
                "Circular dependency detected in workflow steps"
            )

        return ordered


def compile_workflow(workflow_node: WorkflowNode) -> Dict[str, Any]:
    """
    Compile a workflow node to executable definition.

    Args:
        workflow_node: Parsed workflow AST

    Returns:
        Executable workflow definition
    """
    compiler = DSLCompiler()
    return compiler.compile(workflow_node)
