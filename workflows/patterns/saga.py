"""
Saga Workflow Pattern
Owner: Dev (Coder Agent)

Implements the saga pattern for long-running distributed transactions.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
import uuid

logger = logging.getLogger(__name__)


class SagaStatus(str, Enum):
    """Status of a saga execution."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    COMPENSATING = "compensating"
    COMPENSATED = "compensated"
    FAILED = "failed"


class StepStatus(str, Enum):
    """Status of a saga step."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    COMPENSATING = "compensating"
    COMPENSATED = "compensated"
    SKIPPED = "skipped"


@dataclass
class SagaConfig:
    """Configuration for saga execution."""
    max_retries: int = 3
    retry_delay_seconds: float = 1.0
    compensation_timeout_seconds: int = 60
    parallel_compensation: bool = False
    continue_on_compensation_error: bool = True


@dataclass
class SagaStep:
    """A step in a saga."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""

    # Actions
    action: Optional[Callable] = None
    compensation: Optional[Callable] = None

    # Dependencies
    depends_on: List[str] = field(default_factory=list)

    # Timeout
    timeout_seconds: int = 300

    # State
    status: StepStatus = StepStatus.PENDING
    result: Optional[Any] = None
    error: Optional[str] = None

    # Timing
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    compensated_at: Optional[datetime] = None

    @property
    def duration_ms(self) -> Optional[float]:
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds() * 1000
        return None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "status": self.status.value,
            "result": self.result,
            "error": self.error,
            "duration_ms": self.duration_ms,
            "depends_on": self.depends_on,
        }


@dataclass
class CompensationResult:
    """Result of compensation execution."""
    step_id: str
    step_name: str
    success: bool
    error: Optional[str] = None
    duration_ms: Optional[float] = None


@dataclass
class SagaExecution:
    """A saga execution instance."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    saga_name: str = ""
    status: SagaStatus = SagaStatus.PENDING

    # Steps
    steps: List[SagaStep] = field(default_factory=list)
    completed_steps: List[str] = field(default_factory=list)
    failed_step: Optional[str] = None

    # Context
    context: Dict[str, Any] = field(default_factory=dict)

    # Timing
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    # Compensation
    compensation_results: List[CompensationResult] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "saga_name": self.saga_name,
            "status": self.status.value,
            "steps": [s.to_dict() for s in self.steps],
            "completed_steps": self.completed_steps,
            "failed_step": self.failed_step,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "compensation_results": [
                {"step_id": r.step_id, "success": r.success, "error": r.error}
                for r in self.compensation_results
            ],
        }


class SagaPattern:
    """
    Saga pattern for long-running distributed transactions.

    Ensures eventual consistency through compensating transactions.

    Features:
    - Sequential step execution
    - Automatic compensation on failure
    - Context passing between steps
    - Retry logic
    - Parallel compensation option

    Example:
        saga = SagaPattern("order_processing")

        saga.add_step(
            name="reserve_inventory",
            action=reserve_inventory,
            compensation=release_inventory,
        )
        saga.add_step(
            name="charge_payment",
            action=charge_payment,
            compensation=refund_payment,
            depends_on=["reserve_inventory"],
        )
        saga.add_step(
            name="ship_order",
            action=ship_order,
            compensation=cancel_shipment,
            depends_on=["charge_payment"],
        )

        result = await saga.execute(order_data)
    """

    def __init__(
        self,
        name: str,
        config: SagaConfig = None,
    ):
        self.name = name
        self.config = config or SagaConfig()
        self._steps: List[SagaStep] = []
        self._executions: Dict[str, SagaExecution] = {}

    def add_step(
        self,
        name: str,
        action: Callable,
        compensation: Callable = None,
        depends_on: List[str] = None,
        timeout_seconds: int = 300,
        description: str = "",
    ) -> SagaStep:
        """
        Add a step to the saga.

        Args:
            name: Step name (unique identifier)
            action: Action to execute
            compensation: Compensation action for rollback
            depends_on: List of step names this step depends on
            timeout_seconds: Step timeout
            description: Step description

        Returns:
            The created step
        """
        step = SagaStep(
            name=name,
            description=description,
            action=action,
            compensation=compensation,
            depends_on=depends_on or [],
            timeout_seconds=timeout_seconds,
        )

        self._steps.append(step)
        return step

    async def execute(
        self,
        initial_context: Dict[str, Any] = None,
    ) -> SagaExecution:
        """
        Execute the saga.

        Args:
            initial_context: Initial context/data for the saga

        Returns:
            The saga execution result
        """
        execution = SagaExecution(
            saga_name=self.name,
            steps=[self._clone_step(s) for s in self._steps],
            context=initial_context or {},
        )
        execution.started_at = datetime.utcnow()
        execution.status = SagaStatus.RUNNING

        self._executions[execution.id] = execution

        logger.info(f"Starting saga: {self.name} (execution: {execution.id})")

        try:
            # Execute steps in order
            for step in self._get_execution_order(execution.steps):
                await self._wait_for_dependencies(step, execution)

                success = await self._execute_step(step, execution)

                if not success:
                    execution.failed_step = step.id
                    execution.status = SagaStatus.COMPENSATING

                    # Trigger compensation
                    await self._compensate(execution)

                    execution.status = SagaStatus.COMPENSATED
                    execution.completed_at = datetime.utcnow()

                    logger.info(f"Saga compensated: {self.name}")
                    return execution

                execution.completed_steps.append(step.id)

            execution.status = SagaStatus.COMPLETED
            execution.completed_at = datetime.utcnow()

            logger.info(f"Saga completed: {self.name}")

        except Exception as e:
            logger.error(f"Saga error: {e}")
            execution.status = SagaStatus.FAILED
            execution.completed_at = datetime.utcnow()

        return execution

    def _clone_step(self, step: SagaStep) -> SagaStep:
        """Clone a step for execution."""
        return SagaStep(
            name=step.name,
            description=step.description,
            action=step.action,
            compensation=step.compensation,
            depends_on=list(step.depends_on),
            timeout_seconds=step.timeout_seconds,
        )

    def _get_execution_order(self, steps: List[SagaStep]) -> List[SagaStep]:
        """Get steps in topological order based on dependencies."""
        # Build dependency graph
        step_map = {s.name: s for s in steps}
        in_degree = {s.name: len(s.depends_on) for s in steps}

        # Find steps with no dependencies
        queue = [s for s in steps if not s.depends_on]
        ordered = []

        while queue:
            step = queue.pop(0)
            ordered.append(step)

            # Update in-degrees
            for other in steps:
                if step.name in other.depends_on:
                    in_degree[other.name] -= 1
                    if in_degree[other.name] == 0:
                        queue.append(other)

        return ordered

    async def _wait_for_dependencies(
        self,
        step: SagaStep,
        execution: SagaExecution,
    ):
        """Wait for step dependencies to complete."""
        for dep_name in step.depends_on:
            dep_step = next(
                (s for s in execution.steps if s.name == dep_name),
                None
            )
            if dep_step and dep_step.status != StepStatus.COMPLETED:
                raise RuntimeError(f"Dependency not completed: {dep_name}")

    async def _execute_step(
        self,
        step: SagaStep,
        execution: SagaExecution,
    ) -> bool:
        """Execute a single saga step with retry."""
        step.status = StepStatus.RUNNING
        step.started_at = datetime.utcnow()

        for attempt in range(self.config.max_retries):
            try:
                logger.debug(f"Executing step: {step.name} (attempt {attempt + 1})")

                if asyncio.iscoroutinefunction(step.action):
                    result = await asyncio.wait_for(
                        step.action(execution.context),
                        timeout=step.timeout_seconds
                    )
                else:
                    result = step.action(execution.context)

                step.result = result
                step.status = StepStatus.COMPLETED
                step.completed_at = datetime.utcnow()

                # Update context with step result
                if isinstance(result, dict):
                    execution.context.update(result)
                else:
                    execution.context[step.name] = result

                logger.info(f"Step completed: {step.name}")
                return True

            except asyncio.TimeoutError:
                step.error = "Timeout"
                logger.warning(f"Step timeout: {step.name}")

            except Exception as e:
                step.error = str(e)
                logger.warning(f"Step failed: {step.name} - {e}")

            if attempt < self.config.max_retries - 1:
                await asyncio.sleep(self.config.retry_delay_seconds)

        step.status = StepStatus.FAILED
        step.completed_at = datetime.utcnow()
        return False

    async def _compensate(self, execution: SagaExecution):
        """Execute compensation for completed steps in reverse order."""
        logger.info(f"Starting compensation for saga: {execution.id}")

        # Get completed steps in reverse order
        completed_steps = [
            s for s in execution.steps
            if s.id in execution.completed_steps
        ]
        completed_steps.reverse()

        if self.config.parallel_compensation:
            # Compensate all steps in parallel
            tasks = [
                self._compensate_step(step, execution)
                for step in completed_steps
                if step.compensation
            ]
            await asyncio.gather(*tasks, return_exceptions=True)
        else:
            # Compensate sequentially
            for step in completed_steps:
                if step.compensation:
                    await self._compensate_step(step, execution)

    async def _compensate_step(
        self,
        step: SagaStep,
        execution: SagaExecution,
    ) -> CompensationResult:
        """Execute compensation for a single step."""
        step.status = StepStatus.COMPENSATING
        start_time = datetime.utcnow()

        result = CompensationResult(
            step_id=step.id,
            step_name=step.name,
            success=False,
        )

        try:
            logger.debug(f"Compensating step: {step.name}")

            if asyncio.iscoroutinefunction(step.compensation):
                await asyncio.wait_for(
                    step.compensation(execution.context, step.result),
                    timeout=self.config.compensation_timeout_seconds
                )
            else:
                step.compensation(execution.context, step.result)

            step.status = StepStatus.COMPENSATED
            step.compensated_at = datetime.utcnow()
            result.success = True

            logger.info(f"Step compensated: {step.name}")

        except Exception as e:
            result.error = str(e)
            logger.error(f"Compensation failed for {step.name}: {e}")

            if not self.config.continue_on_compensation_error:
                raise

        result.duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
        execution.compensation_results.append(result)

        return result

    def get_execution(self, execution_id: str) -> Optional[SagaExecution]:
        """Get a saga execution by ID."""
        return self._executions.get(execution_id)

    def get_execution_stats(self) -> Dict[str, Any]:
        """Get statistics for all executions."""
        all_executions = list(self._executions.values())

        by_status = {}
        for execution in all_executions:
            status = execution.status.value
            by_status[status] = by_status.get(status, 0) + 1

        completed = [e for e in all_executions if e.status == SagaStatus.COMPLETED]
        compensated = [e for e in all_executions if e.status == SagaStatus.COMPENSATED]

        return {
            "saga_name": self.name,
            "total_executions": len(all_executions),
            "by_status": by_status,
            "success_rate": len(completed) / len(all_executions) if all_executions else 0,
            "compensation_rate": len(compensated) / len(all_executions) if all_executions else 0,
        }


class ChoreographySaga:
    """
    Event-driven choreography-style saga.

    Each step listens for events and triggers the next step.
    """

    def __init__(self, name: str, event_bus: Any = None):
        self.name = name
        self.event_bus = event_bus
        self._step_handlers: Dict[str, Callable] = {}
        self._compensation_handlers: Dict[str, Callable] = {}

    def on_event(
        self,
        event_type: str,
        handler: Callable,
        compensation: Callable = None,
    ):
        """Register a step handler for an event type."""
        self._step_handlers[event_type] = handler
        if compensation:
            self._compensation_handlers[event_type] = compensation

    async def handle_event(self, event: Dict[str, Any]):
        """Handle an incoming event."""
        event_type = event.get("type")
        handler = self._step_handlers.get(event_type)

        if handler:
            try:
                if asyncio.iscoroutinefunction(handler):
                    result = await handler(event)
                else:
                    result = handler(event)

                # Emit success event
                if self.event_bus:
                    await self.event_bus.publish(
                        f"{event_type}.completed",
                        {"saga": self.name, "result": result}
                    )

            except Exception as e:
                # Emit failure event
                if self.event_bus:
                    await self.event_bus.publish(
                        f"{event_type}.failed",
                        {"saga": self.name, "error": str(e)}
                    )

                # Trigger compensation
                await self._trigger_compensation(event)

    async def _trigger_compensation(self, failed_event: Dict[str, Any]):
        """Trigger compensation for failed event."""
        event_type = failed_event.get("type")
        compensation = self._compensation_handlers.get(event_type)

        if compensation:
            try:
                if asyncio.iscoroutinefunction(compensation):
                    await compensation(failed_event)
                else:
                    compensation(failed_event)
            except Exception as e:
                logger.error(f"Compensation failed: {e}")
