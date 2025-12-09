"""
Fault Tolerance Patterns

Retry, fallback, timeout, and rate limiting policies
for building resilient systems.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Awaitable, TypeVar, Union, Type
from enum import Enum
from datetime import datetime, timedelta
import asyncio
import random
import time
from functools import wraps


T = TypeVar('T')


class BackoffStrategy(Enum):
    """Retry backoff strategies."""
    CONSTANT = "constant"
    LINEAR = "linear"
    EXPONENTIAL = "exponential"
    EXPONENTIAL_WITH_JITTER = "exponential_with_jitter"
    DECORRELATED_JITTER = "decorrelated_jitter"


@dataclass
class RetryConfig:
    """Retry policy configuration."""
    max_attempts: int = 3
    initial_delay: timedelta = field(default_factory=lambda: timedelta(seconds=1))
    max_delay: timedelta = field(default_factory=lambda: timedelta(seconds=30))
    backoff_strategy: BackoffStrategy = BackoffStrategy.EXPONENTIAL_WITH_JITTER
    backoff_multiplier: float = 2.0
    retryable_exceptions: List[Type[Exception]] = field(default_factory=lambda: [Exception])
    non_retryable_exceptions: List[Type[Exception]] = field(default_factory=list)


@dataclass
class RetryMetrics:
    """Retry policy metrics."""
    total_calls: int = 0
    successful_calls: int = 0
    failed_calls: int = 0
    retries: int = 0
    exhausted_retries: int = 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "total_calls": self.total_calls,
            "successful_calls": self.successful_calls,
            "failed_calls": self.failed_calls,
            "retries": self.retries,
            "exhausted_retries": self.exhausted_retries,
            "retry_rate": self.retries / self.total_calls if self.total_calls > 0 else 0
        }


class RetryExhaustedException(Exception):
    """Raised when all retries are exhausted."""
    def __init__(self, message: str, last_exception: Exception):
        super().__init__(message)
        self.last_exception = last_exception


class RetryPolicy:
    """
    Retry policy for handling transient failures.

    Implements configurable retry logic with multiple
    backoff strategies.
    """

    def __init__(
        self,
        name: str,
        config: Optional[RetryConfig] = None
    ):
        self.name = name
        self.config = config or RetryConfig()
        self.metrics = RetryMetrics()
        self._last_delay = 0.0

    async def execute(
        self,
        func: Callable[..., Awaitable[T]],
        *args,
        **kwargs
    ) -> T:
        """Execute function with retry logic."""
        self.metrics.total_calls += 1
        last_exception: Optional[Exception] = None

        for attempt in range(self.config.max_attempts):
            try:
                result = await func(*args, **kwargs)
                self.metrics.successful_calls += 1
                return result
            except Exception as e:
                last_exception = e

                # Check if exception is retryable
                if not self._is_retryable(e):
                    self.metrics.failed_calls += 1
                    raise

                # Check if we have more attempts
                if attempt < self.config.max_attempts - 1:
                    self.metrics.retries += 1
                    delay = self._calculate_delay(attempt)
                    await asyncio.sleep(delay)
                else:
                    self.metrics.exhausted_retries += 1
                    self.metrics.failed_calls += 1

        raise RetryExhaustedException(
            f"Retry policy '{self.name}' exhausted after {self.config.max_attempts} attempts",
            last_exception
        )

    def _is_retryable(self, exception: Exception) -> bool:
        """Check if exception is retryable."""
        # Check non-retryable first
        for exc_type in self.config.non_retryable_exceptions:
            if isinstance(exception, exc_type):
                return False

        # Check retryable
        for exc_type in self.config.retryable_exceptions:
            if isinstance(exception, exc_type):
                return True

        return False

    def _calculate_delay(self, attempt: int) -> float:
        """Calculate delay before next retry."""
        initial = self.config.initial_delay.total_seconds()
        max_delay = self.config.max_delay.total_seconds()

        if self.config.backoff_strategy == BackoffStrategy.CONSTANT:
            delay = initial

        elif self.config.backoff_strategy == BackoffStrategy.LINEAR:
            delay = initial * (attempt + 1)

        elif self.config.backoff_strategy == BackoffStrategy.EXPONENTIAL:
            delay = initial * (self.config.backoff_multiplier ** attempt)

        elif self.config.backoff_strategy == BackoffStrategy.EXPONENTIAL_WITH_JITTER:
            base_delay = initial * (self.config.backoff_multiplier ** attempt)
            delay = base_delay * (0.5 + random.random())

        elif self.config.backoff_strategy == BackoffStrategy.DECORRELATED_JITTER:
            delay = min(max_delay, random.uniform(initial, self._last_delay * 3 or initial))

        else:
            delay = initial

        delay = min(delay, max_delay)
        self._last_delay = delay
        return delay

    def get_metrics(self) -> Dict[str, Any]:
        """Get retry metrics."""
        return {
            "name": self.name,
            "config": {
                "max_attempts": self.config.max_attempts,
                "backoff_strategy": self.config.backoff_strategy.value
            },
            "metrics": self.metrics.to_dict()
        }


class FallbackPolicy:
    """
    Fallback policy for providing alternative results.

    When the primary action fails, executes a fallback
    action or returns a default value.
    """

    def __init__(
        self,
        name: str,
        fallback_action: Optional[Callable[..., Awaitable[T]]] = None,
        fallback_value: Optional[T] = None,
        handle_exceptions: List[Type[Exception]] = None
    ):
        self.name = name
        self.fallback_action = fallback_action
        self.fallback_value = fallback_value
        self.handle_exceptions = handle_exceptions or [Exception]
        self.metrics = {
            "total_calls": 0,
            "fallback_activations": 0
        }

    async def execute(
        self,
        func: Callable[..., Awaitable[T]],
        *args,
        **kwargs
    ) -> T:
        """Execute with fallback."""
        self.metrics["total_calls"] += 1

        try:
            return await func(*args, **kwargs)
        except Exception as e:
            if self._should_fallback(e):
                self.metrics["fallback_activations"] += 1
                return await self._execute_fallback(*args, **kwargs)
            raise

    def _should_fallback(self, exception: Exception) -> bool:
        """Check if should activate fallback."""
        for exc_type in self.handle_exceptions:
            if isinstance(exception, exc_type):
                return True
        return False

    async def _execute_fallback(self, *args, **kwargs) -> T:
        """Execute fallback action or return value."""
        if self.fallback_action:
            return await self.fallback_action(*args, **kwargs)
        return self.fallback_value


class TimeoutPolicy:
    """
    Timeout policy for limiting execution time.

    Cancels operations that exceed the timeout duration.
    """

    def __init__(
        self,
        name: str,
        timeout: timedelta = timedelta(seconds=30),
        cancel_on_timeout: bool = True
    ):
        self.name = name
        self.timeout = timeout
        self.cancel_on_timeout = cancel_on_timeout
        self.metrics = {
            "total_calls": 0,
            "timeouts": 0
        }

    async def execute(
        self,
        func: Callable[..., Awaitable[T]],
        *args,
        **kwargs
    ) -> T:
        """Execute with timeout."""
        self.metrics["total_calls"] += 1

        try:
            return await asyncio.wait_for(
                func(*args, **kwargs),
                timeout=self.timeout.total_seconds()
            )
        except asyncio.TimeoutError:
            self.metrics["timeouts"] += 1
            raise TimeoutError(
                f"Operation timed out after {self.timeout.total_seconds()}s"
            )


class RateLimiter:
    """
    Rate limiter using token bucket algorithm.

    Controls the rate of operations to prevent
    overwhelming downstream services.
    """

    def __init__(
        self,
        name: str,
        rate: float,  # tokens per second
        burst: int = 1,  # maximum burst size
        timeout: Optional[timedelta] = None
    ):
        self.name = name
        self.rate = rate
        self.burst = burst
        self.timeout = timeout
        self.tokens = float(burst)
        self._last_update = time.monotonic()
        self._lock = asyncio.Lock()
        self.metrics = {
            "total_requests": 0,
            "allowed": 0,
            "rejected": 0
        }

    async def acquire(self, tokens: int = 1) -> bool:
        """Acquire tokens from the bucket."""
        self.metrics["total_requests"] += 1

        async with self._lock:
            now = time.monotonic()
            elapsed = now - self._last_update
            self._last_update = now

            # Add tokens based on elapsed time
            self.tokens = min(
                self.burst,
                self.tokens + elapsed * self.rate
            )

            if self.tokens >= tokens:
                self.tokens -= tokens
                self.metrics["allowed"] += 1
                return True

            if self.timeout:
                # Wait for tokens
                wait_time = (tokens - self.tokens) / self.rate
                if wait_time <= self.timeout.total_seconds():
                    await asyncio.sleep(wait_time)
                    self.tokens = 0
                    self.metrics["allowed"] += 1
                    return True

            self.metrics["rejected"] += 1
            return False

    async def execute(
        self,
        func: Callable[..., Awaitable[T]],
        *args,
        **kwargs
    ) -> T:
        """Execute with rate limiting."""
        if await self.acquire():
            return await func(*args, **kwargs)
        raise Exception(f"Rate limit exceeded for '{self.name}'")

    def get_available_tokens(self) -> float:
        """Get current available tokens."""
        now = time.monotonic()
        elapsed = now - self._last_update
        return min(self.burst, self.tokens + elapsed * self.rate)


class SlidingWindowRateLimiter:
    """
    Sliding window rate limiter.

    More accurate rate limiting than token bucket
    for bursty traffic patterns.
    """

    def __init__(
        self,
        name: str,
        limit: int,
        window: timedelta = timedelta(seconds=60)
    ):
        self.name = name
        self.limit = limit
        self.window = window
        self._requests: List[float] = []
        self._lock = asyncio.Lock()

    async def acquire(self) -> bool:
        """Try to acquire a slot in the window."""
        async with self._lock:
            now = time.monotonic()
            cutoff = now - self.window.total_seconds()

            # Remove old requests
            self._requests = [t for t in self._requests if t > cutoff]

            if len(self._requests) < self.limit:
                self._requests.append(now)
                return True

            return False

    def get_remaining(self) -> int:
        """Get remaining requests in window."""
        now = time.monotonic()
        cutoff = now - self.window.total_seconds()
        current = len([t for t in self._requests if t > cutoff])
        return max(0, self.limit - current)


@dataclass
class ResiliencePolicy:
    """
    Combined resilience policy.

    Combines multiple fault tolerance patterns into
    a single policy for comprehensive protection.
    """
    name: str
    retry: Optional[RetryPolicy] = None
    circuit_breaker: Optional[Any] = None  # CircuitBreaker from circuit_breaker.py
    bulkhead: Optional[Any] = None  # Bulkhead from bulkhead.py
    timeout: Optional[TimeoutPolicy] = None
    rate_limiter: Optional[RateLimiter] = None
    fallback: Optional[FallbackPolicy] = None


class PolicyExecutor:
    """
    Execute functions with combined resilience policies.

    Applies policies in the correct order for maximum
    effectiveness.
    """

    def __init__(self, policy: ResiliencePolicy):
        self.policy = policy

    async def execute(
        self,
        func: Callable[..., Awaitable[T]],
        *args,
        **kwargs
    ) -> T:
        """Execute function with all policies applied."""
        # Build execution chain from inside out
        # Order: Bulkhead -> Rate Limiter -> Circuit Breaker -> Timeout -> Retry -> Fallback

        async def wrapped() -> T:
            return await func(*args, **kwargs)

        execution = wrapped

        # Apply retry (innermost, wraps the actual call)
        if self.policy.retry:
            inner = execution
            async def with_retry() -> T:
                return await self.policy.retry.execute(inner)
            execution = with_retry

        # Apply timeout
        if self.policy.timeout:
            inner = execution
            async def with_timeout() -> T:
                return await self.policy.timeout.execute(inner)
            execution = with_timeout

        # Apply circuit breaker
        if self.policy.circuit_breaker:
            inner = execution
            async def with_circuit_breaker() -> T:
                return await self.policy.circuit_breaker.call(inner)
            execution = with_circuit_breaker

        # Apply rate limiter
        if self.policy.rate_limiter:
            inner = execution
            async def with_rate_limiter() -> T:
                return await self.policy.rate_limiter.execute(inner)
            execution = with_rate_limiter

        # Apply bulkhead (outermost, limits overall concurrency)
        if self.policy.bulkhead:
            inner = execution
            async def with_bulkhead() -> T:
                return await self.policy.bulkhead.execute(inner)
            execution = with_bulkhead

        # Apply fallback (wraps everything)
        if self.policy.fallback:
            inner = execution
            async def with_fallback() -> T:
                return await self.policy.fallback.execute(inner)
            execution = with_fallback

        return await execution()

    def get_metrics(self) -> Dict[str, Any]:
        """Get metrics from all policies."""
        metrics = {"policy_name": self.policy.name}

        if self.policy.retry:
            metrics["retry"] = self.policy.retry.get_metrics()
        if self.policy.timeout:
            metrics["timeout"] = self.policy.timeout.metrics
        if self.policy.rate_limiter:
            metrics["rate_limiter"] = self.policy.rate_limiter.metrics

        return metrics


def with_resilience(
    retry_config: Optional[RetryConfig] = None,
    timeout: Optional[timedelta] = None,
    rate: Optional[float] = None,
    fallback_value: Optional[Any] = None
) -> Callable:
    """Decorator to apply resilience policies."""
    def decorator(func: Callable[..., Awaitable[T]]) -> Callable[..., Awaitable[T]]:
        policy = ResiliencePolicy(name=func.__name__)

        if retry_config:
            policy.retry = RetryPolicy(f"{func.__name__}_retry", retry_config)
        if timeout:
            policy.timeout = TimeoutPolicy(f"{func.__name__}_timeout", timeout)
        if rate:
            policy.rate_limiter = RateLimiter(f"{func.__name__}_rate", rate)
        if fallback_value is not None:
            policy.fallback = FallbackPolicy(
                f"{func.__name__}_fallback",
                fallback_value=fallback_value
            )

        executor = PolicyExecutor(policy)

        @wraps(func)
        async def wrapper(*args, **kwargs) -> T:
            return await executor.execute(func, *args, **kwargs)

        wrapper.__resilience_policy__ = policy
        return wrapper

    return decorator
