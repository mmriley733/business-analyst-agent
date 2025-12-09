"""
Circuit Breaker Pattern

Prevent cascading failures by wrapping calls in circuit breakers
that open when failure thresholds are exceeded.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Awaitable, TypeVar, Generic
from enum import Enum
from datetime import datetime, timedelta
import asyncio
import time


T = TypeVar('T')


class CircuitState(Enum):
    """Circuit breaker states."""
    CLOSED = "closed"      # Normal operation, requests pass through
    OPEN = "open"          # Failure threshold exceeded, requests fail fast
    HALF_OPEN = "half_open"  # Testing if service recovered


@dataclass
class CircuitBreakerConfig:
    """Circuit breaker configuration."""
    failure_threshold: int = 5          # Failures before opening
    success_threshold: int = 3          # Successes in half-open before closing
    timeout: timedelta = field(default_factory=lambda: timedelta(seconds=30))  # Time before half-open
    half_open_max_calls: int = 3        # Max concurrent calls in half-open
    failure_rate_threshold: float = 0.5  # Failure rate to trigger open
    slow_call_threshold: timedelta = field(default_factory=lambda: timedelta(seconds=2))
    slow_call_rate_threshold: float = 0.5
    window_size: int = 10               # Sliding window size for metrics


@dataclass
class CircuitBreakerMetrics:
    """Circuit breaker metrics."""
    total_calls: int = 0
    successful_calls: int = 0
    failed_calls: int = 0
    slow_calls: int = 0
    rejected_calls: int = 0
    last_failure_time: Optional[datetime] = None
    last_success_time: Optional[datetime] = None
    state_transitions: List[Dict[str, Any]] = field(default_factory=list)

    def reset(self) -> None:
        """Reset metrics."""
        self.total_calls = 0
        self.successful_calls = 0
        self.failed_calls = 0
        self.slow_calls = 0

    def get_failure_rate(self) -> float:
        """Get current failure rate."""
        if self.total_calls == 0:
            return 0.0
        return self.failed_calls / self.total_calls

    def get_slow_call_rate(self) -> float:
        """Get slow call rate."""
        if self.total_calls == 0:
            return 0.0
        return self.slow_calls / self.total_calls

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "total_calls": self.total_calls,
            "successful_calls": self.successful_calls,
            "failed_calls": self.failed_calls,
            "slow_calls": self.slow_calls,
            "rejected_calls": self.rejected_calls,
            "failure_rate": self.get_failure_rate(),
            "slow_call_rate": self.get_slow_call_rate(),
            "last_failure_time": self.last_failure_time.isoformat() if self.last_failure_time else None,
            "last_success_time": self.last_success_time.isoformat() if self.last_success_time else None
        }


class CircuitBreakerOpenError(Exception):
    """Raised when circuit breaker is open."""
    pass


class CircuitBreaker(Generic[T]):
    """
    Circuit breaker implementation.

    Wraps calls to external services and tracks failures,
    opening the circuit when failure threshold is exceeded.
    """

    def __init__(
        self,
        name: str,
        config: Optional[CircuitBreakerConfig] = None
    ):
        self.name = name
        self.config = config or CircuitBreakerConfig()
        self.state = CircuitState.CLOSED
        self.metrics = CircuitBreakerMetrics()
        self._state_changed_at = datetime.now()
        self._half_open_calls = 0
        self._consecutive_successes = 0
        self._consecutive_failures = 0
        self._lock = asyncio.Lock()
        self._sliding_window: List[Dict[str, Any]] = []
        self._state_change_callbacks: List[Callable[[CircuitState, CircuitState], None]] = []

    async def call(
        self,
        func: Callable[..., Awaitable[T]],
        *args,
        **kwargs
    ) -> T:
        """Execute function through circuit breaker."""
        async with self._lock:
            await self._update_state()

            if self.state == CircuitState.OPEN:
                self.metrics.rejected_calls += 1
                raise CircuitBreakerOpenError(
                    f"Circuit breaker '{self.name}' is open"
                )

            if self.state == CircuitState.HALF_OPEN:
                if self._half_open_calls >= self.config.half_open_max_calls:
                    self.metrics.rejected_calls += 1
                    raise CircuitBreakerOpenError(
                        f"Circuit breaker '{self.name}' half-open limit reached"
                    )
                self._half_open_calls += 1

        start_time = time.monotonic()
        try:
            result = await func(*args, **kwargs)
            duration = time.monotonic() - start_time
            await self._record_success(duration)
            return result
        except Exception as e:
            duration = time.monotonic() - start_time
            await self._record_failure(duration, e)
            raise

    async def _update_state(self) -> None:
        """Update circuit state based on timeout."""
        if self.state == CircuitState.OPEN:
            if datetime.now() - self._state_changed_at >= self.config.timeout:
                await self._transition_to(CircuitState.HALF_OPEN)

    async def _record_success(self, duration: float) -> None:
        """Record successful call."""
        async with self._lock:
            self.metrics.total_calls += 1
            self.metrics.successful_calls += 1
            self.metrics.last_success_time = datetime.now()
            self._consecutive_successes += 1
            self._consecutive_failures = 0

            # Check slow call
            if duration > self.config.slow_call_threshold.total_seconds():
                self.metrics.slow_calls += 1

            self._update_sliding_window(True, duration)

            # State transitions
            if self.state == CircuitState.HALF_OPEN:
                self._half_open_calls -= 1
                if self._consecutive_successes >= self.config.success_threshold:
                    await self._transition_to(CircuitState.CLOSED)

    async def _record_failure(self, duration: float, error: Exception) -> None:
        """Record failed call."""
        async with self._lock:
            self.metrics.total_calls += 1
            self.metrics.failed_calls += 1
            self.metrics.last_failure_time = datetime.now()
            self._consecutive_failures += 1
            self._consecutive_successes = 0

            self._update_sliding_window(False, duration)

            if self.state == CircuitState.HALF_OPEN:
                self._half_open_calls -= 1
                await self._transition_to(CircuitState.OPEN)
            elif self.state == CircuitState.CLOSED:
                if self._should_open():
                    await self._transition_to(CircuitState.OPEN)

    def _update_sliding_window(self, success: bool, duration: float) -> None:
        """Update sliding window."""
        self._sliding_window.append({
            "success": success,
            "duration": duration,
            "timestamp": datetime.now()
        })

        # Keep only window_size entries
        if len(self._sliding_window) > self.config.window_size:
            self._sliding_window = self._sliding_window[-self.config.window_size:]

    def _should_open(self) -> bool:
        """Check if circuit should open."""
        if len(self._sliding_window) < self.config.window_size:
            # Not enough data, check consecutive failures
            return self._consecutive_failures >= self.config.failure_threshold

        failures = sum(1 for w in self._sliding_window if not w["success"])
        failure_rate = failures / len(self._sliding_window)

        slow_calls = sum(
            1 for w in self._sliding_window
            if w["duration"] > self.config.slow_call_threshold.total_seconds()
        )
        slow_rate = slow_calls / len(self._sliding_window)

        return (
            failure_rate >= self.config.failure_rate_threshold or
            slow_rate >= self.config.slow_call_rate_threshold or
            self._consecutive_failures >= self.config.failure_threshold
        )

    async def _transition_to(self, new_state: CircuitState) -> None:
        """Transition to new state."""
        old_state = self.state
        self.state = new_state
        self._state_changed_at = datetime.now()

        # Reset counters on state change
        if new_state == CircuitState.HALF_OPEN:
            self._half_open_calls = 0
            self._consecutive_successes = 0
        elif new_state == CircuitState.CLOSED:
            self.metrics.reset()
            self._sliding_window = []

        # Record transition
        self.metrics.state_transitions.append({
            "from": old_state.value,
            "to": new_state.value,
            "timestamp": datetime.now().isoformat()
        })

        # Notify callbacks
        for callback in self._state_change_callbacks:
            try:
                callback(old_state, new_state)
            except Exception:
                pass

    def on_state_change(
        self,
        callback: Callable[[CircuitState, CircuitState], None]
    ) -> None:
        """Register state change callback."""
        self._state_change_callbacks.append(callback)

    def get_state(self) -> Dict[str, Any]:
        """Get current state."""
        return {
            "name": self.name,
            "state": self.state.value,
            "state_changed_at": self._state_changed_at.isoformat(),
            "metrics": self.metrics.to_dict(),
            "config": {
                "failure_threshold": self.config.failure_threshold,
                "success_threshold": self.config.success_threshold,
                "timeout_seconds": self.config.timeout.total_seconds()
            }
        }

    async def force_open(self) -> None:
        """Force circuit to open."""
        async with self._lock:
            await self._transition_to(CircuitState.OPEN)

    async def force_close(self) -> None:
        """Force circuit to close."""
        async with self._lock:
            await self._transition_to(CircuitState.CLOSED)

    async def reset(self) -> None:
        """Reset circuit breaker."""
        async with self._lock:
            self.state = CircuitState.CLOSED
            self._state_changed_at = datetime.now()
            self.metrics = CircuitBreakerMetrics()
            self._sliding_window = []
            self._consecutive_failures = 0
            self._consecutive_successes = 0
            self._half_open_calls = 0


class CircuitBreakerRegistry:
    """Registry for managing multiple circuit breakers."""

    def __init__(self):
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        self._default_config = CircuitBreakerConfig()

    def get_or_create(
        self,
        name: str,
        config: Optional[CircuitBreakerConfig] = None
    ) -> CircuitBreaker:
        """Get existing or create new circuit breaker."""
        if name not in self.circuit_breakers:
            self.circuit_breakers[name] = CircuitBreaker(
                name,
                config or self._default_config
            )
        return self.circuit_breakers[name]

    def get(self, name: str) -> Optional[CircuitBreaker]:
        """Get circuit breaker by name."""
        return self.circuit_breakers.get(name)

    def remove(self, name: str) -> None:
        """Remove circuit breaker."""
        if name in self.circuit_breakers:
            del self.circuit_breakers[name]

    def set_default_config(self, config: CircuitBreakerConfig) -> None:
        """Set default configuration."""
        self._default_config = config

    def get_all_states(self) -> Dict[str, Dict[str, Any]]:
        """Get state of all circuit breakers."""
        return {
            name: cb.get_state()
            for name, cb in self.circuit_breakers.items()
        }

    def get_open_circuits(self) -> List[str]:
        """Get names of open circuit breakers."""
        return [
            name for name, cb in self.circuit_breakers.items()
            if cb.state == CircuitState.OPEN
        ]

    async def reset_all(self) -> None:
        """Reset all circuit breakers."""
        for cb in self.circuit_breakers.values():
            await cb.reset()

    def get_health_summary(self) -> Dict[str, Any]:
        """Get health summary of all circuit breakers."""
        total = len(self.circuit_breakers)
        by_state = {state.value: 0 for state in CircuitState}

        for cb in self.circuit_breakers.values():
            by_state[cb.state.value] += 1

        return {
            "total": total,
            "by_state": by_state,
            "health": "healthy" if by_state["open"] == 0 else "degraded"
        }


def circuit_breaker(
    name: str,
    registry: Optional[CircuitBreakerRegistry] = None,
    config: Optional[CircuitBreakerConfig] = None
) -> Callable:
    """Decorator to wrap function with circuit breaker."""
    def decorator(func: Callable[..., Awaitable[T]]) -> Callable[..., Awaitable[T]]:
        cb_registry = registry or CircuitBreakerRegistry()
        cb = cb_registry.get_or_create(name, config)

        async def wrapper(*args, **kwargs) -> T:
            return await cb.call(func, *args, **kwargs)

        wrapper.__circuit_breaker__ = cb
        return wrapper

    return decorator
