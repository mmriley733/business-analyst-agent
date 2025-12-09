"""
Local Runner
Owner: Dev (Coder Agent)

Local workflow execution for development.
"""

import asyncio
import json
import re
from datetime import datetime
from typing import Any, Dict, List, Optional
import logging
import uuid

from .mocks import MockLLM, MockAgent

logger = logging.getLogger(__name__)


class StepResult:
    """Result of a step execution."""

    def __init__(
        self,
        step_id: str,
        status: str = "pending",
        output: Any = None,
        error: Optional[str] = None,
    ):
        self.step_id = step_id
        self.status = status
        self.output = output
        self.error = error
        self.started_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None

    @property
    def duration_ms(self) -> Optional[float]:
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds() * 1000
        return None


class ExecutionContext:
    """Context for workflow execution."""

    def __init__(
        self,
        workflow: Dict[str, Any],
        inputs: Dict[str, Any],
    ):
        self.workflow = workflow
        self.inputs = inputs
        self.variables: Dict[str, Any] = {}
        self.step_results: Dict[str, StepResult] = {}
        self.current_step: Optional[str] = None

    def get_value(self, expression: str) -> Any:
        """Resolve an expression to a value."""
        # Handle ${inputs.name} syntax
        if expression.startswith("${inputs."):
            key = expression[9:-1]
            return self.inputs.get(key)

        # Handle ${steps.step_id.output} syntax
        if expression.startswith("${steps."):
            parts = expression[8:-1].split(".", 1)
            step_id = parts[0]
            key = parts[1] if len(parts) > 1 else "output"
            result = self.step_results.get(step_id)
            if result and result.output:
                if isinstance(result.output, dict):
                    return result.output.get(key, result.output)
                return result.output

        # Handle ${variables.name} syntax
        if expression.startswith("${variables."):
            key = expression[12:-1]
            return self.variables.get(key)

        return expression

    def resolve_template(self, text: str) -> str:
        """Resolve all expressions in a template string."""
        if not isinstance(text, str):
            return text

        # Find all ${...} expressions
        pattern = r"\$\{([^}]+)\}"

        def replace(match):
            expr = match.group(0)
            value = self.get_value(expr)
            return str(value) if value is not None else ""

        return re.sub(pattern, replace, text)


class LocalRunner:
    """
    Local workflow runner for development.

    Features:
    - In-memory execution
    - Mock LLM responses
    - Step-by-step debugging
    - Execution tracing
    """

    def __init__(
        self,
        mock_llm: bool = True,
        trace: bool = True,
        step_delay: float = 0.1,
    ):
        self.mock_llm = mock_llm
        self.trace = trace
        self.step_delay = step_delay

        self._mock_llm = MockLLM() if mock_llm else None
        self._mock_agents: Dict[str, MockAgent] = {}

    async def run(
        self,
        workflow: Dict[str, Any],
        inputs: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Run a workflow locally.

        Args:
            workflow: Workflow definition
            inputs: Input parameters

        Returns:
            Workflow outputs
        """
        inputs = inputs or {}
        context = ExecutionContext(workflow, inputs)

        self._trace(f"Starting workflow: {workflow.get('name', 'Unnamed')}")
        self._trace(f"Inputs: {json.dumps(inputs, default=str)}")

        # Get steps in execution order
        steps = self._get_execution_order(workflow)

        # Execute each step
        for step in steps:
            step_id = step.get("id", str(uuid.uuid4()))
            context.current_step = step_id

            result = StepResult(step_id=step_id)
            result.started_at = datetime.utcnow()

            self._trace(f"Executing step: {step_id}")

            try:
                # Check dependencies
                await self._wait_for_dependencies(step, context)

                # Check condition
                if not self._check_condition(step, context):
                    self._trace(f"Step {step_id} skipped (condition not met)")
                    result.status = "skipped"
                    result.completed_at = datetime.utcnow()
                    context.step_results[step_id] = result
                    continue

                # Execute step
                output = await self._execute_step(step, context)

                result.status = "completed"
                result.output = output
                result.completed_at = datetime.utcnow()

                self._trace(f"Step {step_id} completed: {json.dumps(output, default=str)[:200]}")

            except Exception as e:
                result.status = "failed"
                result.error = str(e)
                result.completed_at = datetime.utcnow()

                self._trace(f"Step {step_id} failed: {e}")
                logger.error(f"Step {step_id} failed: {e}")

                # Stop execution on failure
                raise

            finally:
                context.step_results[step_id] = result

            # Add delay for development visibility
            if self.step_delay > 0:
                await asyncio.sleep(self.step_delay)

        # Build outputs
        outputs = self._build_outputs(workflow, context)
        self._trace(f"Workflow completed. Outputs: {json.dumps(outputs, default=str)}")

        return outputs

    def _get_execution_order(self, workflow: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Get steps in topological order."""
        steps = workflow.get("steps", [])

        if isinstance(steps, dict):
            # Convert dict to list
            steps = [{"id": k, **v} for k, v in steps.items()]

        # Build dependency graph
        graph: Dict[str, List[str]] = {}
        in_degree: Dict[str, int] = {}

        for step in steps:
            step_id = step.get("id", str(uuid.uuid4()))
            dependencies = step.get("dependencies", [])
            graph[step_id] = []
            in_degree[step_id] = len(dependencies)

        # Add edges
        for step in steps:
            step_id = step.get("id")
            for dep in step.get("dependencies", []):
                base_dep = dep.split(":")[0]
                if base_dep in graph:
                    graph[base_dep].append(step_id)

        # Topological sort
        queue = [sid for sid, degree in in_degree.items() if degree == 0]
        ordered_ids = []

        while queue:
            current = queue.pop(0)
            ordered_ids.append(current)

            for neighbor in graph.get(current, []):
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        # Return steps in order
        step_map = {s.get("id"): s for s in steps}
        return [step_map[sid] for sid in ordered_ids if sid in step_map]

    async def _wait_for_dependencies(
        self,
        step: Dict[str, Any],
        context: ExecutionContext,
    ):
        """Wait for step dependencies to complete."""
        dependencies = step.get("dependencies", [])

        for dep in dependencies:
            base_dep = dep.split(":")[0]

            if base_dep not in context.step_results:
                raise RuntimeError(f"Dependency not found: {base_dep}")

            result = context.step_results[base_dep]

            if result.status == "failed":
                raise RuntimeError(f"Dependency failed: {base_dep}")

            # Handle conditional dependencies
            if ":" in dep:
                condition = dep.split(":")[1]
                if condition == "true" and not result.output:
                    raise RuntimeError(f"Conditional dependency not met: {dep}")
                if condition == "false" and result.output:
                    raise RuntimeError(f"Conditional dependency not met: {dep}")

    def _check_condition(
        self,
        step: Dict[str, Any],
        context: ExecutionContext,
    ) -> bool:
        """Check if step condition is met."""
        condition = step.get("condition")

        if not condition:
            return True

        # Resolve condition expression
        resolved = context.resolve_template(condition)

        # Evaluate condition (simplified)
        try:
            return bool(eval(resolved, {"__builtins__": {}}, {}))
        except Exception:
            return True

    async def _execute_step(
        self,
        step: Dict[str, Any],
        context: ExecutionContext,
    ) -> Any:
        """Execute a single step."""
        step_type = step.get("type", "custom")

        if step_type == "agent":
            return await self._execute_agent_step(step, context)
        elif step_type == "http":
            return await self._execute_http_step(step, context)
        elif step_type == "transform":
            return await self._execute_transform_step(step, context)
        elif step_type == "condition":
            return await self._execute_condition_step(step, context)
        elif step_type == "script":
            return await self._execute_script_step(step, context)
        else:
            return await self._execute_custom_step(step, context)

    async def _execute_agent_step(
        self,
        step: Dict[str, Any],
        context: ExecutionContext,
    ) -> Any:
        """Execute an agent step."""
        config = step.get("config", {})
        agent_type = config.get("agent_type", "custom")
        task = config.get("task", "")

        # Resolve task template
        task = context.resolve_template(task)

        self._trace(f"Agent task: {task}")

        if self.mock_llm:
            # Use mock agent
            if agent_type not in self._mock_agents:
                self._mock_agents[agent_type] = MockAgent(agent_type)

            agent = self._mock_agents[agent_type]
            return await agent.execute(task)
        else:
            # Would call real LLM here
            return {"result": f"Agent {agent_type} completed task"}

    async def _execute_http_step(
        self,
        step: Dict[str, Any],
        context: ExecutionContext,
    ) -> Any:
        """Execute an HTTP step."""
        config = step.get("config", {})
        url = context.resolve_template(config.get("url", ""))
        method = config.get("method", "GET")

        self._trace(f"HTTP {method} {url}")

        # Mock HTTP response for development
        return {
            "status_code": 200,
            "body": {"mocked": True, "url": url},
        }

    async def _execute_transform_step(
        self,
        step: Dict[str, Any],
        context: ExecutionContext,
    ) -> Any:
        """Execute a data transformation step."""
        config = step.get("config", {})
        input_data = step.get("inputs", {})

        # Resolve input references
        resolved_inputs = {}
        for key, value in input_data.items():
            if isinstance(value, str):
                resolved_inputs[key] = context.get_value(value)
            else:
                resolved_inputs[key] = value

        # Apply transformation (simplified)
        transform_type = config.get("transform", "passthrough")

        if transform_type == "passthrough":
            return resolved_inputs
        elif transform_type == "extract":
            path = config.get("path", "")
            data = resolved_inputs
            for part in path.split("."):
                if isinstance(data, dict):
                    data = data.get(part, {})
            return data

        return resolved_inputs

    async def _execute_condition_step(
        self,
        step: Dict[str, Any],
        context: ExecutionContext,
    ) -> bool:
        """Execute a condition evaluation step."""
        config = step.get("config", {})
        condition = config.get("condition", "true")

        resolved = context.resolve_template(condition)

        try:
            return bool(eval(resolved, {"__builtins__": {}}, {}))
        except Exception:
            return False

    async def _execute_script_step(
        self,
        step: Dict[str, Any],
        context: ExecutionContext,
    ) -> Any:
        """Execute a script step."""
        config = step.get("config", {})
        script = config.get("script", "")

        # Resolve template in script
        script = context.resolve_template(script)

        self._trace(f"Script: {script[:100]}...")

        # Execute script (simplified, sandboxed)
        local_vars = {
            "inputs": context.inputs,
            "steps": {
                sid: r.output
                for sid, r in context.step_results.items()
            },
        }

        try:
            exec(script, {"__builtins__": {}}, local_vars)
            return local_vars.get("result", {})
        except Exception as e:
            logger.error(f"Script execution failed: {e}")
            return {"error": str(e)}

    async def _execute_custom_step(
        self,
        step: Dict[str, Any],
        context: ExecutionContext,
    ) -> Any:
        """Execute a custom step type."""
        self._trace(f"Custom step type: {step.get('type')}")
        return {"custom": True, "type": step.get("type")}

    def _build_outputs(
        self,
        workflow: Dict[str, Any],
        context: ExecutionContext,
    ) -> Dict[str, Any]:
        """Build workflow outputs from step results."""
        outputs = {}
        output_defs = workflow.get("outputs", {})

        for name, spec in output_defs.items():
            if isinstance(spec, dict):
                if "expression" in spec:
                    outputs[name] = context.resolve_template(spec["expression"])
                elif "from_step" in spec:
                    step_id = spec["from_step"]
                    key = spec.get("key", "output")
                    result = context.step_results.get(step_id)
                    if result and result.output:
                        if isinstance(result.output, dict):
                            outputs[name] = result.output.get(key, result.output)
                        else:
                            outputs[name] = result.output
            elif isinstance(spec, str):
                outputs[name] = context.resolve_template(spec)

        return outputs

    def _trace(self, message: str):
        """Log trace message."""
        if self.trace:
            logger.info(f"[TRACE] {message}")
