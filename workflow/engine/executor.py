"""
Workflow Executor

Core execution engine for workflows with enhanced capabilities.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Union
from datetime import datetime
from enum import Enum
import asyncio
import uuid


class ExecutionState(Enum):
    """State of workflow execution."""
    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    WAITING = "waiting"     # Waiting for external input
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class StepType(Enum):
    """Type of workflow step."""
    TASK = "task"           # Single task
    CONDITION = "condition" # Conditional branch
    PARALLEL = "parallel"   # Parallel execution
    LOOP = "loop"          # Loop/iteration
    SUBFLOW = "subflow"    # Nested workflow
    WAIT = "wait"          # Wait for event
    HUMAN = "human"        # Human task


@dataclass
class ExecutionContext:
    """Context for workflow execution."""
    workflow_id: str
    execution_id: str
    variables: Dict[str, Any] = field(default_factory=dict)
    secrets: Dict[str, str] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    # Execution state
    current_step: Optional[str] = None
    step_results: Dict[str, Any] = field(default_factory=dict)
    errors: List[Dict[str, Any]] = field(default_factory=list)

    # Timing
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    # Tenant/user context
    tenant_id: Optional[str] = None
    user_id: Optional[str] = None

    def get(self, key: str, default: Any = None) -> Any:
        """Get a variable from context."""
        return self.variables.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """Set a variable in context."""
        self.variables[key] = value

    def get_result(self, step_id: str) -> Optional[Any]:
        """Get result of a previous step."""
        return self.step_results.get(step_id)


@dataclass
class ExecutionResult:
    """Result of a workflow or step execution."""
    success: bool
    output: Any = None
    error: Optional[str] = None
    duration_ms: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class WorkflowStep:
    """A step in a workflow."""
    id: str
    name: str
    type: StepType
    config: Dict[str, Any] = field(default_factory=dict)

    # Navigation
    next_step: Optional[str] = None
    on_error: Optional[str] = None  # Step to jump to on error

    # Conditions
    condition: Optional[str] = None  # Expression to evaluate
    branches: Dict[str, str] = field(default_factory=dict)  # condition -> next_step

    # Retry configuration
    retry_count: int = 0
    retry_delay_seconds: float = 1.0

    # Timeout
    timeout_seconds: Optional[int] = None


@dataclass
class Workflow:
    """A workflow definition."""
    id: str
    name: str
    description: str = ""
    version: str = "1.0.0"

    # Steps
    steps: Dict[str, WorkflowStep] = field(default_factory=dict)
    entry_point: str = ""

    # Configuration
    timeout_seconds: int = 3600
    max_retries: int = 3

    # Input/output schema
    input_schema: Dict[str, Any] = field(default_factory=dict)
    output_schema: Dict[str, Any] = field(default_factory=dict)


class WorkflowExecutor:
    """
    Execute workflows with enhanced features.

    Features:
    - Conditional branching
    - Parallel execution
    - Error recovery
    - State persistence
    - Event-driven waiting
    """

    def __init__(
        self,
        nats_client=None,
        db_pool=None
    ):
        self.nats = nats_client
        self.db = db_pool

        self._step_handlers: Dict[str, Callable] = {}
        self._running_executions: Dict[str, ExecutionContext] = {}
        self._expression_evaluator = ExpressionEvaluator()

    def register_handler(self, step_type: str, handler: Callable) -> None:
        """Register a handler for a step type."""
        self._step_handlers[step_type] = handler

    async def execute(
        self,
        workflow: Workflow,
        inputs: Dict[str, Any],
        context: Optional[ExecutionContext] = None
    ) -> ExecutionResult:
        """Execute a workflow."""
        # Create execution context
        if not context:
            context = ExecutionContext(
                workflow_id=workflow.id,
                execution_id=str(uuid.uuid4()),
                variables=inputs.copy()
            )

        context.started_at = datetime.now()
        self._running_executions[context.execution_id] = context

        try:
            # Start from entry point
            current_step_id = workflow.entry_point

            while current_step_id:
                step = workflow.steps.get(current_step_id)
                if not step:
                    raise ValueError(f"Step not found: {current_step_id}")

                context.current_step = current_step_id

                # Execute step
                result = await self._execute_step(step, context)

                # Store result
                context.step_results[step.id] = result.output

                if not result.success:
                    # Handle error
                    if step.on_error:
                        current_step_id = step.on_error
                    else:
                        raise Exception(result.error)
                else:
                    # Determine next step
                    current_step_id = await self._get_next_step(step, context)

            context.completed_at = datetime.now()

            return ExecutionResult(
                success=True,
                output=context.variables.get("output", context.step_results),
                duration_ms=(context.completed_at - context.started_at).total_seconds() * 1000
            )

        except Exception as e:
            context.errors.append({
                "step": context.current_step,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })

            return ExecutionResult(
                success=False,
                error=str(e),
                duration_ms=(datetime.now() - context.started_at).total_seconds() * 1000 if context.started_at else 0
            )

        finally:
            self._running_executions.pop(context.execution_id, None)

    async def _execute_step(
        self,
        step: WorkflowStep,
        context: ExecutionContext
    ) -> ExecutionResult:
        """Execute a single step."""
        start = datetime.now()

        # Check condition
        if step.condition:
            should_run = self._expression_evaluator.evaluate(step.condition, context.variables)
            if not should_run:
                return ExecutionResult(success=True, output=None)

        # Get handler
        handler = self._step_handlers.get(step.type.value)
        if not handler:
            return ExecutionResult(success=False, error=f"No handler for step type: {step.type}")

        # Execute with retry
        last_error = None
        for attempt in range(step.retry_count + 1):
            try:
                # Apply timeout
                if step.timeout_seconds:
                    result = await asyncio.wait_for(
                        handler(step, context),
                        timeout=step.timeout_seconds
                    )
                else:
                    result = await handler(step, context)

                duration = (datetime.now() - start).total_seconds() * 1000

                if isinstance(result, ExecutionResult):
                    result.duration_ms = duration
                    return result

                return ExecutionResult(success=True, output=result, duration_ms=duration)

            except asyncio.TimeoutError:
                last_error = f"Step timed out after {step.timeout_seconds}s"
            except Exception as e:
                last_error = str(e)

            if attempt < step.retry_count:
                await asyncio.sleep(step.retry_delay_seconds * (attempt + 1))

        return ExecutionResult(success=False, error=last_error)

    async def _get_next_step(
        self,
        step: WorkflowStep,
        context: ExecutionContext
    ) -> Optional[str]:
        """Determine the next step to execute."""
        # Check branch conditions
        if step.branches:
            for condition, next_id in step.branches.items():
                if self._expression_evaluator.evaluate(condition, context.variables):
                    return next_id

        # Default next step
        return step.next_step

    async def pause(self, execution_id: str) -> bool:
        """Pause a running execution."""
        context = self._running_executions.get(execution_id)
        if context:
            # Save state to database
            await self._save_state(context)
            return True
        return False

    async def resume(self, execution_id: str) -> Optional[ExecutionResult]:
        """Resume a paused execution."""
        context = await self._load_state(execution_id)
        if not context:
            return None

        # Continue from current step
        # Implementation would continue from saved state
        return None

    async def cancel(self, execution_id: str) -> bool:
        """Cancel a running execution."""
        context = self._running_executions.get(execution_id)
        if context:
            self._running_executions.pop(execution_id)
            return True
        return False

    async def _save_state(self, context: ExecutionContext) -> None:
        """Save execution state to database."""
        if self.db:
            import json
            async with self.db.acquire() as conn:
                await conn.execute('''
                    INSERT INTO workflow_executions (id, workflow_id, state, context)
                    VALUES ($1, $2, $3, $4)
                    ON CONFLICT (id) DO UPDATE SET state = $3, context = $4
                ''', context.execution_id, context.workflow_id, "paused",
                    json.dumps({
                        "variables": context.variables,
                        "current_step": context.current_step,
                        "step_results": context.step_results,
                    }))

    async def _load_state(self, execution_id: str) -> Optional[ExecutionContext]:
        """Load execution state from database."""
        if not self.db:
            return None

        import json
        async with self.db.acquire() as conn:
            row = await conn.fetchrow(
                'SELECT * FROM workflow_executions WHERE id = $1',
                execution_id
            )
            if row:
                data = json.loads(row["context"])
                return ExecutionContext(
                    workflow_id=row["workflow_id"],
                    execution_id=execution_id,
                    variables=data["variables"],
                    current_step=data["current_step"],
                    step_results=data["step_results"]
                )
        return None


class ExpressionEvaluator:
    """Evaluate expressions in workflow conditions."""

    def evaluate(self, expression: str, variables: Dict[str, Any]) -> Any:
        """
        Evaluate an expression.

        Supports:
        - Variable references: ${var}
        - Comparisons: ==, !=, <, >, <=, >=
        - Logical: and, or, not
        - Contains: in
        """
        # Simple expression parser
        expr = expression.strip()

        # Replace variable references
        import re
        def replace_var(match):
            var_name = match.group(1)
            value = variables.get(var_name)
            if isinstance(value, str):
                return f'"{value}"'
            return str(value)

        expr = re.sub(r'\$\{(\w+)\}', replace_var, expr)

        # Evaluate
        try:
            # Use a restricted eval for safety
            return self._safe_eval(expr, variables)
        except Exception:
            return False

    def _safe_eval(self, expr: str, variables: Dict[str, Any]) -> Any:
        """Safely evaluate an expression."""
        # Only allow certain operations
        allowed_names = {
            "True": True,
            "False": False,
            "None": None,
            "len": len,
            "str": str,
            "int": int,
            "float": float,
            "bool": bool,
        }
        allowed_names.update(variables)

        # Restricted evaluation
        return eval(expr, {"__builtins__": {}}, allowed_names)
