"""
Chaos Engineering Engine
Owner: Quinn (QA Engineer Agent)

Inject failures and test system resilience automatically.
Based on principles of chaos engineering.
"""

import asyncio
import random
import threading
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
import functools


class ActionType(Enum):
    """Types of chaos actions."""
    LATENCY = "latency"
    ERROR = "error"
    CRASH = "crash"
    RESOURCE = "resource"
    NETWORK = "network"
    DATA = "data"


class ExperimentStatus(Enum):
    """Status of a chaos experiment."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    ABORTED = "aborted"
    ROLLED_BACK = "rolled_back"


@dataclass
class SteadyStateHypothesis:
    """
    Defines what "normal" looks like.
    Experiment passes if steady state is maintained.
    """
    name: str
    description: str
    probe: Callable[[], bool]  # Returns True if steady state is maintained
    tolerance: float = 0.0  # Allowable deviation (0-1)

    def check(self) -> bool:
        """Check if steady state is maintained."""
        try:
            return self.probe()
        except Exception:
            return False


@dataclass
class ChaosAction:
    """A single chaos action to perform."""
    action_type: ActionType
    name: str
    description: str
    target: str  # Target service/component
    parameters: Dict[str, Any] = field(default_factory=dict)
    duration_seconds: float = 30.0
    probability: float = 1.0  # Probability of action occurring (0-1)

    def should_execute(self) -> bool:
        """Determine if action should execute based on probability."""
        return random.random() < self.probability


@dataclass
class ExperimentResult:
    """Result of a chaos experiment."""
    experiment_id: str
    experiment_name: str
    status: ExperimentStatus
    started_at: datetime
    ended_at: Optional[datetime] = None
    steady_state_before: bool = True
    steady_state_after: bool = True
    actions_executed: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    metrics: Dict[str, Any] = field(default_factory=dict)
    rollback_performed: bool = False

    @property
    def passed(self) -> bool:
        """Experiment passed if steady state maintained before and after."""
        return (
            self.status == ExperimentStatus.COMPLETED and
            self.steady_state_before and
            self.steady_state_after
        )

    @property
    def duration_seconds(self) -> float:
        """Duration of experiment."""
        if self.ended_at:
            return (self.ended_at - self.started_at).total_seconds()
        return 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "experiment_id": self.experiment_id,
            "experiment_name": self.experiment_name,
            "status": self.status.value,
            "passed": self.passed,
            "started_at": self.started_at.isoformat(),
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "duration_seconds": round(self.duration_seconds, 2),
            "steady_state_before": self.steady_state_before,
            "steady_state_after": self.steady_state_after,
            "actions_executed": self.actions_executed,
            "errors": self.errors,
            "rollback_performed": self.rollback_performed,
        }


@dataclass
class ChaosExperiment:
    """
    Definition of a chaos experiment.

    Following the chaos engineering experiment format:
    1. Define steady state hypothesis
    2. Introduce chaos (actions)
    3. Verify steady state is maintained
    """
    id: str
    name: str
    description: str
    hypothesis: SteadyStateHypothesis
    actions: List[ChaosAction]
    rollback_actions: List[Callable] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    enabled: bool = True
    max_duration_seconds: float = 300.0  # Safety limit

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "hypothesis": self.hypothesis.name,
            "actions": [a.name for a in self.actions],
            "tags": self.tags,
            "enabled": self.enabled,
            "max_duration_seconds": self.max_duration_seconds,
        }


class FailureInjector(ABC):
    """Base class for failure injectors."""

    def __init__(self, name: str):
        self.name = name
        self._active = False
        self._lock = threading.RLock()

    @abstractmethod
    def inject(self, **kwargs) -> bool:
        """Inject the failure. Returns True if successful."""
        pass

    @abstractmethod
    def restore(self) -> bool:
        """Restore normal operation. Returns True if successful."""
        pass

    @property
    def is_active(self) -> bool:
        return self._active


class LatencyInjector(FailureInjector):
    """Injects latency into function calls."""

    def __init__(self):
        super().__init__("latency")
        self._latency_ms: float = 0
        self._target_functions: Dict[str, Callable] = {}
        self._original_functions: Dict[str, Callable] = {}

    def inject(
        self,
        latency_ms: float = 100,
        jitter_ms: float = 0,
        target: Optional[str] = None,
        **kwargs
    ) -> bool:
        """
        Inject latency.

        Args:
            latency_ms: Base latency to add
            jitter_ms: Random jitter to add (0 to jitter_ms)
            target: Target function name (for decorator-based injection)
        """
        with self._lock:
            self._latency_ms = latency_ms
            self._jitter_ms = jitter_ms
            self._active = True
            return True

    def restore(self) -> bool:
        """Remove latency injection."""
        with self._lock:
            self._latency_ms = 0
            self._jitter_ms = 0
            self._active = False
            return True

    def add_latency(self, func: Callable) -> Callable:
        """Decorator to add latency to a function when active."""
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            if self._active:
                delay = self._latency_ms + random.uniform(0, self._jitter_ms)
                time.sleep(delay / 1000)
            return func(*args, **kwargs)
        return wrapper

    def add_latency_async(self, func: Callable) -> Callable:
        """Decorator for async functions."""
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            if self._active:
                delay = self._latency_ms + random.uniform(0, self._jitter_ms)
                await asyncio.sleep(delay / 1000)
            return await func(*args, **kwargs)
        return wrapper


class ErrorInjector(FailureInjector):
    """Injects errors/exceptions into function calls."""

    def __init__(self):
        super().__init__("error")
        self._error_rate: float = 0
        self._exception_class: type = Exception
        self._error_message: str = "Chaos-injected error"

    def inject(
        self,
        error_rate: float = 0.5,
        exception_class: type = Exception,
        error_message: str = "Chaos-injected error",
        **kwargs
    ) -> bool:
        """
        Inject errors.

        Args:
            error_rate: Probability of error (0-1)
            exception_class: Exception type to raise
            error_message: Error message
        """
        with self._lock:
            self._error_rate = min(1.0, max(0.0, error_rate))
            self._exception_class = exception_class
            self._error_message = error_message
            self._active = True
            return True

    def restore(self) -> bool:
        """Stop injecting errors."""
        with self._lock:
            self._error_rate = 0
            self._active = False
            return True

    def maybe_raise(self, func: Callable) -> Callable:
        """Decorator that may raise an error."""
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            if self._active and random.random() < self._error_rate:
                raise self._exception_class(self._error_message)
            return func(*args, **kwargs)
        return wrapper


class ResourceExhauster(FailureInjector):
    """Simulates resource exhaustion (CPU, memory, disk)."""

    def __init__(self):
        super().__init__("resource")
        self._resource_type: str = "memory"
        self._intensity: float = 0.5
        self._allocated: List[Any] = []
        self._exhaust_thread: Optional[threading.Thread] = None

    def inject(
        self,
        resource_type: str = "memory",
        intensity: float = 0.5,
        duration_seconds: float = 30.0,
        **kwargs
    ) -> bool:
        """
        Exhaust resources.

        Args:
            resource_type: "memory", "cpu", or "disk"
            intensity: How much to exhaust (0-1)
            duration_seconds: How long to exhaust
        """
        with self._lock:
            self._resource_type = resource_type
            self._intensity = intensity
            self._active = True

            if resource_type == "memory":
                self._exhaust_memory(intensity)
            elif resource_type == "cpu":
                self._exhaust_cpu(intensity, duration_seconds)

            return True

    def _exhaust_memory(self, intensity: float):
        """Allocate memory to simulate pressure."""
        # Allocate some memory blocks (be careful with this!)
        # In production, would use cgroups or similar
        try:
            size_mb = int(100 * intensity)  # Max 100MB for safety
            self._allocated.append(bytearray(size_mb * 1024 * 1024))
        except MemoryError:
            pass

    def _exhaust_cpu(self, intensity: float, duration: float):
        """Spin CPU to simulate load."""
        def cpu_work():
            end_time = time.time() + duration
            while time.time() < end_time and self._active:
                # Busy work
                _ = sum(i * i for i in range(int(1000 * intensity)))
                time.sleep(0.01)  # Small sleep to not completely lock up

        self._exhaust_thread = threading.Thread(target=cpu_work, daemon=True)
        self._exhaust_thread.start()

    def restore(self) -> bool:
        """Release exhausted resources."""
        with self._lock:
            self._active = False
            self._allocated.clear()
            return True


class NetworkPartitioner(FailureInjector):
    """Simulates network partitions and failures."""

    def __init__(self):
        super().__init__("network")
        self._blocked_hosts: set = set()
        self._drop_rate: float = 0

    def inject(
        self,
        blocked_hosts: List[str] = None,
        drop_rate: float = 0.0,
        **kwargs
    ) -> bool:
        """
        Simulate network issues.

        Args:
            blocked_hosts: Hosts to block
            drop_rate: Probability of dropping requests
        """
        with self._lock:
            if blocked_hosts:
                self._blocked_hosts.update(blocked_hosts)
            self._drop_rate = drop_rate
            self._active = True
            return True

    def restore(self) -> bool:
        """Restore network connectivity."""
        with self._lock:
            self._blocked_hosts.clear()
            self._drop_rate = 0
            self._active = False
            return True

    def should_allow(self, host: str) -> bool:
        """Check if request to host should be allowed."""
        if not self._active:
            return True

        if host in self._blocked_hosts:
            return False

        if random.random() < self._drop_rate:
            return False

        return True


class ChaosEngine:
    """
    Main chaos engineering engine.

    Usage:
        engine = ChaosEngine()

        # Define experiment
        experiment = ChaosExperiment(
            id="exp-001",
            name="Latency Test",
            description="Test system behavior under high latency",
            hypothesis=SteadyStateHypothesis(
                name="Response time acceptable",
                description="P99 latency stays under 500ms",
                probe=lambda: check_latency() < 500,
            ),
            actions=[
                ChaosAction(
                    action_type=ActionType.LATENCY,
                    name="Add 200ms latency",
                    target="api-service",
                    parameters={"latency_ms": 200},
                ),
            ],
        )

        # Run experiment
        result = engine.run_experiment(experiment)
    """

    def __init__(self):
        self._experiments: Dict[str, ChaosExperiment] = {}
        self._results: List[ExperimentResult] = []
        self._injectors: Dict[ActionType, FailureInjector] = {
            ActionType.LATENCY: LatencyInjector(),
            ActionType.ERROR: ErrorInjector(),
            ActionType.RESOURCE: ResourceExhauster(),
            ActionType.NETWORK: NetworkPartitioner(),
        }
        self._running_experiment: Optional[str] = None
        self._abort_flag = False
        self._lock = threading.RLock()

    def register_experiment(self, experiment: ChaosExperiment):
        """Register an experiment for later execution."""
        self._experiments[experiment.id] = experiment

    def get_experiment(self, experiment_id: str) -> Optional[ChaosExperiment]:
        """Get experiment by ID."""
        return self._experiments.get(experiment_id)

    def list_experiments(self) -> List[Dict[str, Any]]:
        """List all registered experiments."""
        return [exp.to_dict() for exp in self._experiments.values()]

    def run_experiment(self, experiment: ChaosExperiment) -> ExperimentResult:
        """
        Run a chaos experiment.

        Returns:
            ExperimentResult with outcome
        """
        if not experiment.enabled:
            return ExperimentResult(
                experiment_id=experiment.id,
                experiment_name=experiment.name,
                status=ExperimentStatus.ABORTED,
                started_at=datetime.now(),
                ended_at=datetime.now(),
                errors=["Experiment is disabled"],
            )

        with self._lock:
            if self._running_experiment:
                return ExperimentResult(
                    experiment_id=experiment.id,
                    experiment_name=experiment.name,
                    status=ExperimentStatus.ABORTED,
                    started_at=datetime.now(),
                    ended_at=datetime.now(),
                    errors=[f"Another experiment is running: {self._running_experiment}"],
                )
            self._running_experiment = experiment.id
            self._abort_flag = False

        result = ExperimentResult(
            experiment_id=experiment.id,
            experiment_name=experiment.name,
            status=ExperimentStatus.RUNNING,
            started_at=datetime.now(),
        )

        try:
            # Step 1: Check steady state before
            result.steady_state_before = experiment.hypothesis.check()
            if not result.steady_state_before:
                result.status = ExperimentStatus.FAILED
                result.errors.append("Steady state not maintained before experiment")
                return self._finalize_result(result, experiment)

            # Step 2: Execute chaos actions
            for action in experiment.actions:
                if self._abort_flag:
                    result.status = ExperimentStatus.ABORTED
                    break

                if action.should_execute():
                    success = self._execute_action(action)
                    if success:
                        result.actions_executed.append(action.name)
                    else:
                        result.errors.append(f"Failed to execute action: {action.name}")

                # Wait for action duration
                time.sleep(action.duration_seconds)

                # Check abort conditions
                if self._abort_flag:
                    break

                # Safety check - verify system hasn't completely failed
                if not self._safety_check():
                    result.errors.append("Safety check failed - aborting")
                    self._abort_flag = True
                    break

            # Step 3: Check steady state after
            result.steady_state_after = experiment.hypothesis.check()

            if result.status == ExperimentStatus.RUNNING:
                result.status = ExperimentStatus.COMPLETED

        except Exception as e:
            result.status = ExperimentStatus.FAILED
            result.errors.append(f"Experiment error: {str(e)}")

        finally:
            result = self._finalize_result(result, experiment)

        return result

    def _execute_action(self, action: ChaosAction) -> bool:
        """Execute a chaos action."""
        injector = self._injectors.get(action.action_type)
        if not injector:
            return False

        try:
            return injector.inject(**action.parameters)
        except Exception:
            return False

    def _safety_check(self) -> bool:
        """Perform safety check to prevent catastrophic failure."""
        # In production, this would check critical metrics
        # For now, always return True
        return True

    def _finalize_result(
        self,
        result: ExperimentResult,
        experiment: ChaosExperiment
    ) -> ExperimentResult:
        """Finalize experiment result and perform cleanup."""
        result.ended_at = datetime.now()

        # Restore all injectors
        for injector in self._injectors.values():
            if injector.is_active:
                injector.restore()

        # Execute rollback actions if needed
        if not result.steady_state_after or result.status != ExperimentStatus.COMPLETED:
            for rollback in experiment.rollback_actions:
                try:
                    rollback()
                    result.rollback_performed = True
                except Exception as e:
                    result.errors.append(f"Rollback error: {str(e)}")

        # Store result
        self._results.append(result)

        # Clear running state
        with self._lock:
            self._running_experiment = None

        return result

    def abort(self):
        """Abort the current experiment."""
        self._abort_flag = True

    def get_results(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent experiment results."""
        return [r.to_dict() for r in self._results[-limit:]]

    def get_injector(self, action_type: ActionType) -> Optional[FailureInjector]:
        """Get an injector for manual use."""
        return self._injectors.get(action_type)

    def generate_report(self) -> str:
        """Generate chaos experiment report."""
        lines = [
            "# Chaos Engineering Report",
            f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "",
            "## Summary",
            "",
            f"- **Total Experiments:** {len(self._results)}",
            f"- **Passed:** {sum(1 for r in self._results if r.passed)}",
            f"- **Failed:** {sum(1 for r in self._results if not r.passed)}",
            "",
        ]

        if self._results:
            lines.extend([
                "## Recent Results",
                "",
                "| Experiment | Status | Passed | Duration |",
                "|------------|--------|--------|----------|",
            ])

            for result in self._results[-10:]:
                passed = "Yes" if result.passed else "No"
                lines.append(
                    f"| {result.experiment_name} | {result.status.value} | {passed} | {result.duration_seconds:.1f}s |"
                )

        lines.extend([
            "",
            "## Registered Experiments",
            "",
        ])

        for exp in self._experiments.values():
            status = "Enabled" if exp.enabled else "Disabled"
            lines.append(f"- **{exp.name}** ({status}): {exp.description}")

        return "\n".join(lines)


# Global chaos engine instance
chaos_engine = ChaosEngine()


# Pre-defined experiments
def create_latency_experiment(
    target: str,
    latency_ms: float = 200,
    duration_seconds: float = 30,
    hypothesis_probe: Callable[[], bool] = lambda: True,
) -> ChaosExperiment:
    """Create a latency injection experiment."""
    return ChaosExperiment(
        id=f"latency-{target}-{int(time.time())}",
        name=f"Latency Test: {target}",
        description=f"Inject {latency_ms}ms latency into {target}",
        hypothesis=SteadyStateHypothesis(
            name="Service remains responsive",
            description="Service continues to respond within acceptable time",
            probe=hypothesis_probe,
        ),
        actions=[
            ChaosAction(
                action_type=ActionType.LATENCY,
                name=f"Add {latency_ms}ms latency",
                description=f"Inject {latency_ms}ms latency",
                target=target,
                parameters={"latency_ms": latency_ms},
                duration_seconds=duration_seconds,
            ),
        ],
    )


def create_error_injection_experiment(
    target: str,
    error_rate: float = 0.3,
    duration_seconds: float = 30,
    hypothesis_probe: Callable[[], bool] = lambda: True,
) -> ChaosExperiment:
    """Create an error injection experiment."""
    return ChaosExperiment(
        id=f"error-{target}-{int(time.time())}",
        name=f"Error Injection: {target}",
        description=f"Inject {error_rate*100}% errors into {target}",
        hypothesis=SteadyStateHypothesis(
            name="System handles errors gracefully",
            description="System continues to function despite errors",
            probe=hypothesis_probe,
        ),
        actions=[
            ChaosAction(
                action_type=ActionType.ERROR,
                name=f"Inject {error_rate*100}% errors",
                description=f"Randomly fail {error_rate*100}% of requests",
                target=target,
                parameters={"error_rate": error_rate},
                duration_seconds=duration_seconds,
            ),
        ],
    )
