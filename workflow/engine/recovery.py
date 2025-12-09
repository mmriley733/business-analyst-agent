"""
Error Recovery

Retry policies, circuit breakers, and checkpointing for workflow resilience.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import random


class RecoveryAction(Enum):
    """Actions to take on failure."""
    RETRY = "retry"          # Retry the failed step
    SKIP = "skip"            # Skip and continue
    ROLLBACK = "rollback"    # Rollback to checkpoint
    COMPENSATE = "compensate"  # Run compensation logic
    FAIL = "fail"            # Fail the workflow
    HUMAN = "human"          # Require human intervention


class BackoffStrategy(Enum):
    """Backoff strategies for retries."""
    CONSTANT = "constant"
    LINEAR = "linear"
    EXPONENTIAL = "exponential"
    JITTER = "jitter"


@dataclass
class RetryPolicy:
    """Policy for retrying failed operations."""
    max_attempts: int = 3
    initial_delay: float = 1.0       # seconds
    max_delay: float = 60.0          # seconds
    backoff_strategy: BackoffStrategy = BackoffStrategy.EXPONENTIAL
    backoff_multiplier: float = 2.0
    jitter_factor: float = 0.1       # Random jitter percentage
    retryable_errors: List[str] = field(default_factory=list)  # Error types to retry

    def get_delay(self, attempt: int) -> float:
        """Calculate delay for a given attempt."""
        if self.backoff_strategy == BackoffStrategy.CONSTANT:
            delay = self.initial_delay

        elif self.backoff_strategy == BackoffStrategy.LINEAR:
            delay = self.initial_delay * attempt

        elif self.backoff_strategy == BackoffStrategy.EXPONENTIAL:
            delay = self.initial_delay * (self.backoff_multiplier ** (attempt - 1))

        elif self.backoff_strategy == BackoffStrategy.JITTER:
            base_delay = self.initial_delay * (self.backoff_multiplier ** (attempt - 1))
            jitter = base_delay * self.jitter_factor * random.random()
            delay = base_delay + jitter

        else:
            delay = self.initial_delay

        return min(delay, self.max_delay)

    def should_retry(self, error: Exception, attempt: int) -> bool:
        """Determine if an error should be retried."""
        if attempt >= self.max_attempts:
            return False

        if self.retryable_errors:
            error_type = type(error).__name__
            return error_type in self.retryable_errors

        return True


@dataclass
class CircuitBreakerConfig:
    """Configuration for circuit breaker."""
    failure_threshold: int = 5       # Failures before opening
    success_threshold: int = 3       # Successes to close
    timeout: timedelta = field(default_factory=lambda: timedelta(minutes=1))
    half_open_max_calls: int = 3     # Max calls in half-open state


class CircuitState(Enum):
    """State of a circuit breaker."""
    CLOSED = "closed"        # Normal operation
    OPEN = "open"           # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing if recovered


class CircuitBreaker:
    """
    Circuit breaker for handling cascading failures.

    Prevents repeated calls to failing services.
    """

    def __init__(self, name: str, config: CircuitBreakerConfig):
        self.name = name
        self.config = config

        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._success_count = 0
        self._last_failure_time: Optional[datetime] = None
        self._half_open_calls = 0

    @property
    def state(self) -> CircuitState:
        """Get current state, checking for timeout."""
        if self._state == CircuitState.OPEN:
            if self._last_failure_time:
                elapsed = datetime.now() - self._last_failure_time
                if elapsed >= self.config.timeout:
                    self._state = CircuitState.HALF_OPEN
                    self._half_open_calls = 0
        return self._state

    def can_execute(self) -> bool:
        """Check if execution is allowed."""
        state = self.state

        if state == CircuitState.CLOSED:
            return True

        if state == CircuitState.HALF_OPEN:
            return self._half_open_calls < self.config.half_open_max_calls

        return False  # OPEN

    def record_success(self) -> None:
        """Record a successful call."""
        if self._state == CircuitState.HALF_OPEN:
            self._success_count += 1
            if self._success_count >= self.config.success_threshold:
                self._state = CircuitState.CLOSED
                self._failure_count = 0
                self._success_count = 0
        else:
            self._failure_count = 0

    def record_failure(self) -> None:
        """Record a failed call."""
        self._failure_count += 1
        self._last_failure_time = datetime.now()

        if self._state == CircuitState.HALF_OPEN:
            self._state = CircuitState.OPEN
            self._success_count = 0
        elif self._failure_count >= self.config.failure_threshold:
            self._state = CircuitState.OPEN

    async def execute(self, func: Callable, *args, **kwargs) -> Any:
        """Execute a function through the circuit breaker."""
        if not self.can_execute():
            raise CircuitOpenError(f"Circuit {self.name} is open")

        if self._state == CircuitState.HALF_OPEN:
            self._half_open_calls += 1

        try:
            result = await func(*args, **kwargs) if asyncio.iscoroutinefunction(func) else func(*args, **kwargs)
            self.record_success()
            return result
        except Exception as e:
            self.record_failure()
            raise


class CircuitOpenError(Exception):
    """Raised when circuit breaker is open."""
    pass


@dataclass
class Checkpoint:
    """A checkpoint in workflow execution."""
    id: str
    step_id: str
    timestamp: datetime
    state: Dict[str, Any]
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "step_id": self.step_id,
            "timestamp": self.timestamp.isoformat(),
            "state": self.state,
            "metadata": self.metadata,
        }


@dataclass
class RecoveryStrategy:
    """Strategy for recovering from failures."""
    action: RecoveryAction
    retry_policy: Optional[RetryPolicy] = None
    compensation_step: Optional[str] = None  # Step to run for compensation
    rollback_to: Optional[str] = None        # Checkpoint ID to rollback to
    error_patterns: List[str] = field(default_factory=list)  # Patterns that trigger this strategy

    def matches_error(self, error: Exception) -> bool:
        """Check if this strategy matches an error."""
        if not self.error_patterns:
            return True  # Default strategy

        error_str = str(error)
        error_type = type(error).__name__

        for pattern in self.error_patterns:
            if pattern in error_str or pattern == error_type:
                return True

        return False


class RecoveryManager:
    """
    Manage error recovery for workflows.

    Features:
    - Multiple recovery strategies
    - Checkpointing
    - Circuit breakers
    - Compensation logic
    """

    def __init__(self, db_pool=None):
        self.db = db_pool

        self._strategies: Dict[str, List[RecoveryStrategy]] = {}  # step_id -> strategies
        self._default_strategies: List[RecoveryStrategy] = []
        self._circuit_breakers: Dict[str, CircuitBreaker] = {}
        self._checkpoints: Dict[str, List[Checkpoint]] = {}  # execution_id -> checkpoints

    def add_strategy(
        self,
        step_id: Optional[str],
        strategy: RecoveryStrategy
    ) -> None:
        """Add a recovery strategy for a step."""
        if step_id:
            if step_id not in self._strategies:
                self._strategies[step_id] = []
            self._strategies[step_id].append(strategy)
        else:
            self._default_strategies.append(strategy)

    def get_circuit_breaker(
        self,
        name: str,
        config: Optional[CircuitBreakerConfig] = None
    ) -> CircuitBreaker:
        """Get or create a circuit breaker."""
        if name not in self._circuit_breakers:
            self._circuit_breakers[name] = CircuitBreaker(
                name,
                config or CircuitBreakerConfig()
            )
        return self._circuit_breakers[name]

    async def create_checkpoint(
        self,
        execution_id: str,
        step_id: str,
        state: Dict[str, Any],
        metadata: Optional[Dict[str, Any]] = None
    ) -> Checkpoint:
        """Create a checkpoint."""
        import uuid
        checkpoint = Checkpoint(
            id=str(uuid.uuid4()),
            step_id=step_id,
            timestamp=datetime.now(),
            state=state.copy(),
            metadata=metadata or {}
        )

        if execution_id not in self._checkpoints:
            self._checkpoints[execution_id] = []
        self._checkpoints[execution_id].append(checkpoint)

        # Persist to database
        if self.db:
            import json
            async with self.db.acquire() as conn:
                await conn.execute('''
                    INSERT INTO workflow_checkpoints (id, execution_id, step_id, timestamp, state, metadata)
                    VALUES ($1, $2, $3, $4, $5, $6)
                ''', checkpoint.id, execution_id, step_id, checkpoint.timestamp,
                    json.dumps(state), json.dumps(metadata or {}))

        return checkpoint

    async def get_checkpoint(
        self,
        execution_id: str,
        checkpoint_id: Optional[str] = None
    ) -> Optional[Checkpoint]:
        """Get a checkpoint (latest if ID not specified)."""
        checkpoints = self._checkpoints.get(execution_id, [])

        if checkpoint_id:
            for cp in checkpoints:
                if cp.id == checkpoint_id:
                    return cp
        elif checkpoints:
            return checkpoints[-1]

        return None

    async def rollback_to_checkpoint(
        self,
        execution_id: str,
        checkpoint_id: str
    ) -> Optional[Dict[str, Any]]:
        """Rollback to a checkpoint."""
        checkpoint = await self.get_checkpoint(execution_id, checkpoint_id)
        if checkpoint:
            # Remove checkpoints after this one
            checkpoints = self._checkpoints.get(execution_id, [])
            idx = next(
                (i for i, cp in enumerate(checkpoints) if cp.id == checkpoint_id),
                -1
            )
            if idx >= 0:
                self._checkpoints[execution_id] = checkpoints[:idx + 1]

            return checkpoint.state

        return None

    async def handle_error(
        self,
        step_id: str,
        error: Exception,
        context: Dict[str, Any],
        attempt: int = 1
    ) -> tuple[RecoveryAction, Optional[Dict[str, Any]]]:
        """Handle an error and determine recovery action."""
        # Find matching strategy
        strategies = self._strategies.get(step_id, []) + self._default_strategies

        for strategy in strategies:
            if strategy.matches_error(error):
                return await self._apply_strategy(strategy, error, context, attempt)

        # Default: fail
        return RecoveryAction.FAIL, None

    async def _apply_strategy(
        self,
        strategy: RecoveryStrategy,
        error: Exception,
        context: Dict[str, Any],
        attempt: int
    ) -> tuple[RecoveryAction, Optional[Dict[str, Any]]]:
        """Apply a recovery strategy."""
        if strategy.action == RecoveryAction.RETRY:
            if strategy.retry_policy and strategy.retry_policy.should_retry(error, attempt):
                delay = strategy.retry_policy.get_delay(attempt)
                await asyncio.sleep(delay)
                return RecoveryAction.RETRY, {"delay": delay, "attempt": attempt + 1}

        elif strategy.action == RecoveryAction.SKIP:
            return RecoveryAction.SKIP, None

        elif strategy.action == RecoveryAction.ROLLBACK:
            if strategy.rollback_to:
                state = await self.rollback_to_checkpoint(
                    context.get("execution_id", ""),
                    strategy.rollback_to
                )
                return RecoveryAction.ROLLBACK, {"state": state}

        elif strategy.action == RecoveryAction.COMPENSATE:
            if strategy.compensation_step:
                return RecoveryAction.COMPENSATE, {"compensation_step": strategy.compensation_step}

        elif strategy.action == RecoveryAction.HUMAN:
            return RecoveryAction.HUMAN, {"error": str(error), "step_id": context.get("current_step")}

        return RecoveryAction.FAIL, None

    def get_circuit_status(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all circuit breakers."""
        return {
            name: {
                "state": cb.state.value,
                "failure_count": cb._failure_count,
                "success_count": cb._success_count,
            }
            for name, cb in self._circuit_breakers.items()
        }
