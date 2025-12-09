"""
Circuit Breaker Pattern Implementation
Owner: Nova (SRE Agent)

Implements the circuit breaker pattern to prevent cascade failures
when calling external services or unreliable dependencies.

States:
- CLOSED: Normal operation, requests flow through
- OPEN: Failures exceeded threshold, requests are blocked
- HALF_OPEN: Testing if service has recovered
"""

import asyncio
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, TypeVar, Generic
from functools import wraps
import threading


T = TypeVar('T')


class CircuitBreakerState(Enum):
    """States of a circuit breaker."""
    CLOSED = "closed"       # Normal operation
    OPEN = "open"           # Blocking requests
    HALF_OPEN = "half_open" # Testing recovery


class FallbackStrategy(Enum):
    """Fallback strategies when circuit is open."""
    RAISE = "raise"           # Raise CircuitBreakerOpen exception
    CACHE = "cache"           # Return cached value
    DEFAULT = "default"       # Return default value
    QUEUE = "queue"           # Queue for later retry
    DEGRADE = "degrade"       # Return degraded response


@dataclass
class CircuitBreakerConfig:
    """Configuration for a circuit breaker."""
    name: str
    failure_threshold: int = 5          # Failures before opening
    success_threshold: int = 3          # Successes in half-open to close
    timeout_seconds: float = 30.0       # Time before trying half-open
    half_open_max_calls: int = 3        # Max concurrent calls in half-open
    fallback_strategy: FallbackStrategy = FallbackStrategy.RAISE
    default_value: Any = None           # Default value for DEFAULT strategy
    excluded_exceptions: List[type] = field(default_factory=list)  # Don't count these as failures


@dataclass
class CircuitBreakerMetrics:
    """Metrics for a circuit breaker."""
    total_calls: int = 0
    successful_calls: int = 0
    failed_calls: int = 0
    rejected_calls: int = 0  # Calls rejected when open
    state_changes: List[Dict[str, Any]] = field(default_factory=list)
    last_failure_time: Optional[datetime] = None
    last_success_time: Optional[datetime] = None
    current_failure_count: int = 0
    current_success_count: int = 0

    def record_success(self):
        self.total_calls += 1
        self.successful_calls += 1
        self.current_success_count += 1
        self.current_failure_count = 0
        self.last_success_time = datetime.now()

    def record_failure(self):
        self.total_calls += 1
        self.failed_calls += 1
        self.current_failure_count += 1
        self.current_success_count = 0
        self.last_failure_time = datetime.now()

    def record_rejection(self):
        self.total_calls += 1
        self.rejected_calls += 1

    def record_state_change(self, from_state: CircuitBreakerState, to_state: CircuitBreakerState):
        self.state_changes.append({
            "from": from_state.value,
            "to": to_state.value,
            "timestamp": datetime.now().isoformat(),
        })

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_calls": self.total_calls,
            "successful_calls": self.successful_calls,
            "failed_calls": self.failed_calls,
            "rejected_calls": self.rejected_calls,
            "success_rate": f"{(self.successful_calls / self.total_calls * 100):.1f}%" if self.total_calls > 0 else "N/A",
            "current_failure_streak": self.current_failure_count,
            "current_success_streak": self.current_success_count,
            "last_failure": self.last_failure_time.isoformat() if self.last_failure_time else None,
            "last_success": self.last_success_time.isoformat() if self.last_success_time else None,
            "state_changes_count": len(self.state_changes),
        }


class CircuitBreakerOpen(Exception):
    """Exception raised when circuit breaker is open."""
    def __init__(self, name: str, retry_after: float):
        self.name = name
        self.retry_after = retry_after
        super().__init__(f"Circuit breaker '{name}' is open. Retry after {retry_after:.1f}s")


class CircuitBreaker:
    """
    Circuit breaker implementation for fault tolerance.

    Usage:
        cb = CircuitBreaker(CircuitBreakerConfig(name="external-api"))

        @cb.protect
        def call_external_api():
            return requests.get("https://api.example.com")

        # Or use context manager
        with cb:
            result = call_external_api()
    """

    def __init__(self, config: CircuitBreakerConfig):
        self.config = config
        self._state = CircuitBreakerState.CLOSED
        self._metrics = CircuitBreakerMetrics()
        self._lock = threading.RLock()
        self._last_failure_time: Optional[float] = None
        self._half_open_calls = 0
        self._cached_value: Any = None

    @property
    def state(self) -> CircuitBreakerState:
        """Get current state, checking for timeout transition."""
        with self._lock:
            if self._state == CircuitBreakerState.OPEN:
                if self._should_attempt_reset():
                    self._transition_to(CircuitBreakerState.HALF_OPEN)
            return self._state

    @property
    def metrics(self) -> CircuitBreakerMetrics:
        """Get circuit breaker metrics."""
        return self._metrics

    @property
    def is_closed(self) -> bool:
        return self.state == CircuitBreakerState.CLOSED

    @property
    def is_open(self) -> bool:
        return self.state == CircuitBreakerState.OPEN

    @property
    def is_half_open(self) -> bool:
        return self.state == CircuitBreakerState.HALF_OPEN

    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to try half-open."""
        if self._last_failure_time is None:
            return True
        elapsed = time.time() - self._last_failure_time
        return elapsed >= self.config.timeout_seconds

    def _transition_to(self, new_state: CircuitBreakerState):
        """Transition to a new state."""
        old_state = self._state
        self._state = new_state
        self._metrics.record_state_change(old_state, new_state)

        if new_state == CircuitBreakerState.HALF_OPEN:
            self._half_open_calls = 0

    def _handle_success(self):
        """Handle a successful call."""
        with self._lock:
            self._metrics.record_success()

            if self._state == CircuitBreakerState.HALF_OPEN:
                if self._metrics.current_success_count >= self.config.success_threshold:
                    self._transition_to(CircuitBreakerState.CLOSED)

    def _handle_failure(self, exception: Exception):
        """Handle a failed call."""
        # Check if this exception should be excluded
        if any(isinstance(exception, exc_type) for exc_type in self.config.excluded_exceptions):
            return

        with self._lock:
            self._metrics.record_failure()
            self._last_failure_time = time.time()

            if self._state == CircuitBreakerState.CLOSED:
                if self._metrics.current_failure_count >= self.config.failure_threshold:
                    self._transition_to(CircuitBreakerState.OPEN)

            elif self._state == CircuitBreakerState.HALF_OPEN:
                self._transition_to(CircuitBreakerState.OPEN)

    def _can_execute(self) -> bool:
        """Check if a call can be executed."""
        state = self.state  # This checks for timeout transition

        if state == CircuitBreakerState.CLOSED:
            return True

        if state == CircuitBreakerState.OPEN:
            return False

        if state == CircuitBreakerState.HALF_OPEN:
            with self._lock:
                if self._half_open_calls < self.config.half_open_max_calls:
                    self._half_open_calls += 1
                    return True
                return False

        return False

    def _get_fallback(self) -> Any:
        """Get fallback value based on strategy."""
        strategy = self.config.fallback_strategy

        if strategy == FallbackStrategy.RAISE:
            retry_after = self.config.timeout_seconds
            if self._last_failure_time:
                elapsed = time.time() - self._last_failure_time
                retry_after = max(0, self.config.timeout_seconds - elapsed)
            raise CircuitBreakerOpen(self.config.name, retry_after)

        elif strategy == FallbackStrategy.CACHE:
            return self._cached_value

        elif strategy == FallbackStrategy.DEFAULT:
            return self.config.default_value

        elif strategy == FallbackStrategy.DEGRADE:
            return {"degraded": True, "message": f"Service {self.config.name} unavailable"}

        elif strategy == FallbackStrategy.QUEUE:
            # In a real implementation, this would queue the request
            return {"queued": True, "message": "Request queued for retry"}

        return None

    def call(self, func: Callable[..., T], *args, **kwargs) -> T:
        """
        Execute a function through the circuit breaker.

        Args:
            func: The function to execute
            *args: Positional arguments for the function
            **kwargs: Keyword arguments for the function

        Returns:
            The result of the function or fallback value
        """
        if not self._can_execute():
            self._metrics.record_rejection()
            return self._get_fallback()

        try:
            result = func(*args, **kwargs)
            self._handle_success()
            self._cached_value = result  # Cache for fallback
            return result
        except Exception as e:
            self._handle_failure(e)
            if self._state == CircuitBreakerState.OPEN:
                return self._get_fallback()
            raise

    async def call_async(self, func: Callable[..., T], *args, **kwargs) -> T:
        """
        Execute an async function through the circuit breaker.
        """
        if not self._can_execute():
            self._metrics.record_rejection()
            return self._get_fallback()

        try:
            result = await func(*args, **kwargs)
            self._handle_success()
            self._cached_value = result
            return result
        except Exception as e:
            self._handle_failure(e)
            if self._state == CircuitBreakerState.OPEN:
                return self._get_fallback()
            raise

    def protect(self, func: Callable[..., T]) -> Callable[..., T]:
        """
        Decorator to protect a function with the circuit breaker.

        Usage:
            @circuit_breaker.protect
            def call_api():
                return requests.get(url)
        """
        @wraps(func)
        def wrapper(*args, **kwargs):
            return self.call(func, *args, **kwargs)
        return wrapper

    def protect_async(self, func: Callable[..., T]) -> Callable[..., T]:
        """Decorator for async functions."""
        @wraps(func)
        async def wrapper(*args, **kwargs):
            return await self.call_async(func, *args, **kwargs)
        return wrapper

    def __enter__(self):
        """Context manager entry."""
        if not self._can_execute():
            self._metrics.record_rejection()
            raise CircuitBreakerOpen(
                self.config.name,
                self.config.timeout_seconds
            )
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        if exc_type is None:
            self._handle_success()
        elif exc_val is not None:
            self._handle_failure(exc_val)
        return False  # Don't suppress exceptions

    def reset(self):
        """Manually reset the circuit breaker to closed state."""
        with self._lock:
            self._transition_to(CircuitBreakerState.CLOSED)
            self._last_failure_time = None
            self._metrics.current_failure_count = 0
            self._metrics.current_success_count = 0

    def force_open(self):
        """Manually force the circuit breaker open."""
        with self._lock:
            self._transition_to(CircuitBreakerState.OPEN)
            self._last_failure_time = time.time()

    def get_status(self) -> Dict[str, Any]:
        """Get current status of the circuit breaker."""
        return {
            "name": self.config.name,
            "state": self.state.value,
            "metrics": self._metrics.to_dict(),
            "config": {
                "failure_threshold": self.config.failure_threshold,
                "success_threshold": self.config.success_threshold,
                "timeout_seconds": self.config.timeout_seconds,
                "fallback_strategy": self.config.fallback_strategy.value,
            },
        }


class CircuitBreakerRegistry:
    """
    Registry for managing multiple circuit breakers.

    Usage:
        registry = CircuitBreakerRegistry()

        # Get or create a circuit breaker
        cb = registry.get_or_create("external-api", failure_threshold=3)

        # Use it
        with cb:
            result = call_api()
    """

    def __init__(self):
        self._breakers: Dict[str, CircuitBreaker] = {}
        self._lock = threading.RLock()

    def register(self, circuit_breaker: CircuitBreaker) -> CircuitBreaker:
        """Register a circuit breaker."""
        with self._lock:
            self._breakers[circuit_breaker.config.name] = circuit_breaker
            return circuit_breaker

    def get(self, name: str) -> Optional[CircuitBreaker]:
        """Get a circuit breaker by name."""
        return self._breakers.get(name)

    def get_or_create(
        self,
        name: str,
        failure_threshold: int = 5,
        success_threshold: int = 3,
        timeout_seconds: float = 30.0,
        fallback_strategy: FallbackStrategy = FallbackStrategy.RAISE,
        default_value: Any = None,
    ) -> CircuitBreaker:
        """Get existing or create new circuit breaker."""
        with self._lock:
            if name in self._breakers:
                return self._breakers[name]

            config = CircuitBreakerConfig(
                name=name,
                failure_threshold=failure_threshold,
                success_threshold=success_threshold,
                timeout_seconds=timeout_seconds,
                fallback_strategy=fallback_strategy,
                default_value=default_value,
            )
            cb = CircuitBreaker(config)
            self._breakers[name] = cb
            return cb

    def get_all_status(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all circuit breakers."""
        return {name: cb.get_status() for name, cb in self._breakers.items()}

    def get_open_breakers(self) -> List[str]:
        """Get names of all open circuit breakers."""
        return [name for name, cb in self._breakers.items() if cb.is_open]

    def reset_all(self):
        """Reset all circuit breakers."""
        for cb in self._breakers.values():
            cb.reset()

    def get_summary(self) -> Dict[str, Any]:
        """Get summary of all circuit breakers."""
        total = len(self._breakers)
        closed = sum(1 for cb in self._breakers.values() if cb.is_closed)
        open_count = sum(1 for cb in self._breakers.values() if cb.is_open)
        half_open = sum(1 for cb in self._breakers.values() if cb.is_half_open)

        return {
            "total_breakers": total,
            "closed": closed,
            "open": open_count,
            "half_open": half_open,
            "open_breakers": self.get_open_breakers(),
        }


# Global registry instance
circuit_breaker_registry = CircuitBreakerRegistry()


# Convenience decorator
def circuit_breaker(
    name: str,
    failure_threshold: int = 5,
    timeout_seconds: float = 30.0,
    fallback_strategy: FallbackStrategy = FallbackStrategy.RAISE,
):
    """
    Decorator to protect a function with a circuit breaker.

    Usage:
        @circuit_breaker("external-api", failure_threshold=3)
        def call_api():
            return requests.get(url)
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        cb = circuit_breaker_registry.get_or_create(
            name=name,
            failure_threshold=failure_threshold,
            timeout_seconds=timeout_seconds,
            fallback_strategy=fallback_strategy,
        )
        return cb.protect(func)
    return decorator
