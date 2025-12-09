"""
Graceful Degradation Patterns for AI Agent Suite
Owner: Nova (SRE)

Implements patterns for handling failures gracefully and maintaining
partial functionality during degraded conditions.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, Optional, TypeVar
import asyncio
import functools
import logging
import random
import time

logger = logging.getLogger(__name__)

T = TypeVar('T')


class CircuitState(Enum):
    """Circuit breaker states."""
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing recovery


@dataclass
class CircuitBreakerConfig:
    """Configuration for circuit breaker."""
    failure_threshold: int = 5
    success_threshold: int = 3
    timeout_seconds: float = 30.0
    half_open_max_calls: int = 3


class CircuitBreaker:
    """
    Circuit breaker pattern implementation.

    Prevents cascading failures by failing fast when a service is down.
    """

    def __init__(self, name: str, config: CircuitBreakerConfig = None):
        self.name = name
        self.config = config or CircuitBreakerConfig()
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time: Optional[datetime] = None
        self.half_open_calls = 0

    def _should_attempt(self) -> bool:
        """Check if request should be attempted."""
        if self.state == CircuitState.CLOSED:
            return True

        if self.state == CircuitState.OPEN:
            # Check if timeout has passed
            if self.last_failure_time:
                elapsed = (datetime.utcnow() - self.last_failure_time).total_seconds()
                if elapsed >= self.config.timeout_seconds:
                    self.state = CircuitState.HALF_OPEN
                    self.half_open_calls = 0
                    logger.info(f"Circuit {self.name} transitioning to HALF_OPEN")
                    return True
            return False

        if self.state == CircuitState.HALF_OPEN:
            return self.half_open_calls < self.config.half_open_max_calls

        return False

    def record_success(self):
        """Record a successful call."""
        if self.state == CircuitState.HALF_OPEN:
            self.success_count += 1
            if self.success_count >= self.config.success_threshold:
                self.state = CircuitState.CLOSED
                self.failure_count = 0
                self.success_count = 0
                logger.info(f"Circuit {self.name} CLOSED - service recovered")
        else:
            self.failure_count = 0

    def record_failure(self):
        """Record a failed call."""
        self.failure_count += 1
        self.last_failure_time = datetime.utcnow()

        if self.state == CircuitState.HALF_OPEN:
            self.state = CircuitState.OPEN
            logger.warning(f"Circuit {self.name} OPEN - half-open test failed")
        elif self.failure_count >= self.config.failure_threshold:
            self.state = CircuitState.OPEN
            logger.warning(f"Circuit {self.name} OPEN - threshold reached")

    async def call(self, func: Callable[..., T], *args, **kwargs) -> T:
        """Execute function with circuit breaker protection."""
        if not self._should_attempt():
            raise CircuitOpenError(f"Circuit {self.name} is OPEN")

        if self.state == CircuitState.HALF_OPEN:
            self.half_open_calls += 1

        try:
            if asyncio.iscoroutinefunction(func):
                result = await func(*args, **kwargs)
            else:
                result = func(*args, **kwargs)
            self.record_success()
            return result
        except Exception as e:
            self.record_failure()
            raise

    def get_status(self) -> dict:
        """Get circuit breaker status."""
        return {
            "name": self.name,
            "state": self.state.value,
            "failure_count": self.failure_count,
            "success_count": self.success_count,
            "last_failure": self.last_failure_time.isoformat() if self.last_failure_time else None,
        }


class CircuitOpenError(Exception):
    """Raised when circuit breaker is open."""
    pass


def circuit_breaker(name: str, config: CircuitBreakerConfig = None):
    """Decorator to add circuit breaker to a function."""
    breaker = CircuitBreaker(name, config)

    def decorator(func):
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            return await breaker.call(func, *args, **kwargs)

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            if breaker._should_attempt():
                try:
                    result = func(*args, **kwargs)
                    breaker.record_success()
                    return result
                except Exception:
                    breaker.record_failure()
                    raise
            else:
                raise CircuitOpenError(f"Circuit {name} is OPEN")

        if asyncio.iscoroutinefunction(func):
            async_wrapper.circuit_breaker = breaker
            return async_wrapper
        else:
            sync_wrapper.circuit_breaker = breaker
            return sync_wrapper

    return decorator


@dataclass
class RetryConfig:
    """Configuration for retry with exponential backoff."""
    max_retries: int = 3
    base_delay: float = 1.0
    max_delay: float = 60.0
    exponential_base: float = 2.0
    jitter: bool = True


async def retry_with_backoff(
    func: Callable[..., T],
    config: RetryConfig = None,
    *args,
    **kwargs
) -> T:
    """
    Execute function with exponential backoff retry.

    Handles transient failures by retrying with increasing delays.
    """
    config = config or RetryConfig()
    last_exception = None

    for attempt in range(config.max_retries + 1):
        try:
            if asyncio.iscoroutinefunction(func):
                return await func(*args, **kwargs)
            else:
                return func(*args, **kwargs)
        except Exception as e:
            last_exception = e
            if attempt == config.max_retries:
                break

            delay = min(
                config.base_delay * (config.exponential_base ** attempt),
                config.max_delay
            )

            if config.jitter:
                delay = delay * (0.5 + random.random())

            logger.warning(
                f"Attempt {attempt + 1} failed: {e}. Retrying in {delay:.2f}s"
            )
            await asyncio.sleep(delay)

    raise last_exception


def retry(config: RetryConfig = None):
    """Decorator for retry with backoff."""
    def decorator(func):
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            return await retry_with_backoff(func, config, *args, **kwargs)

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            # Sync version with blocking sleep
            cfg = config or RetryConfig()
            last_exception = None

            for attempt in range(cfg.max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt == cfg.max_retries:
                        break

                    delay = min(
                        cfg.base_delay * (cfg.exponential_base ** attempt),
                        cfg.max_delay
                    )
                    if cfg.jitter:
                        delay = delay * (0.5 + random.random())

                    time.sleep(delay)

            raise last_exception

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


class Bulkhead:
    """
    Bulkhead pattern implementation.

    Limits concurrent calls to prevent resource exhaustion.
    """

    def __init__(self, name: str, max_concurrent: int = 10, max_waiting: int = 20):
        self.name = name
        self.max_concurrent = max_concurrent
        self.max_waiting = max_waiting
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self.waiting_count = 0
        self.active_count = 0

    async def call(self, func: Callable[..., T], *args, **kwargs) -> T:
        """Execute function with bulkhead protection."""
        if self.waiting_count >= self.max_waiting:
            raise BulkheadFullError(f"Bulkhead {self.name} queue is full")

        self.waiting_count += 1
        try:
            async with self.semaphore:
                self.waiting_count -= 1
                self.active_count += 1
                try:
                    if asyncio.iscoroutinefunction(func):
                        return await func(*args, **kwargs)
                    else:
                        return func(*args, **kwargs)
                finally:
                    self.active_count -= 1
        except Exception:
            self.waiting_count -= 1
            raise

    def get_status(self) -> dict:
        """Get bulkhead status."""
        return {
            "name": self.name,
            "active": self.active_count,
            "waiting": self.waiting_count,
            "max_concurrent": self.max_concurrent,
            "max_waiting": self.max_waiting,
        }


class BulkheadFullError(Exception):
    """Raised when bulkhead is full."""
    pass


class FallbackHandler:
    """
    Fallback pattern for graceful degradation.

    Provides alternative behavior when primary function fails.
    """

    def __init__(self, primary: Callable, fallback: Callable):
        self.primary = primary
        self.fallback = fallback

    async def execute(self, *args, **kwargs) -> Any:
        """Execute with fallback on failure."""
        try:
            if asyncio.iscoroutinefunction(self.primary):
                return await self.primary(*args, **kwargs)
            else:
                return self.primary(*args, **kwargs)
        except Exception as e:
            logger.warning(f"Primary failed: {e}. Using fallback.")
            if asyncio.iscoroutinefunction(self.fallback):
                return await self.fallback(*args, **kwargs)
            else:
                return self.fallback(*args, **kwargs)


def with_fallback(fallback_func: Callable):
    """Decorator to add fallback behavior."""
    def decorator(func):
        handler = FallbackHandler(func, fallback_func)

        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            return await handler.execute(*args, **kwargs)

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                logger.warning(f"Primary failed: {e}. Using fallback.")
                return fallback_func(*args, **kwargs)

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


class RateLimiter:
    """
    Rate limiter using token bucket algorithm.

    Prevents overwhelming services with too many requests.
    """

    def __init__(self, rate: float, capacity: int = None):
        self.rate = rate  # tokens per second
        self.capacity = capacity or int(rate)
        self.tokens = self.capacity
        self.last_update = time.time()
        self._lock = asyncio.Lock()

    async def acquire(self, tokens: int = 1) -> bool:
        """Try to acquire tokens. Returns True if successful."""
        async with self._lock:
            now = time.time()
            elapsed = now - self.last_update
            self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)
            self.last_update = now

            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            return False

    async def wait_and_acquire(self, tokens: int = 1, timeout: float = None) -> bool:
        """Wait until tokens are available or timeout."""
        start = time.time()
        while True:
            if await self.acquire(tokens):
                return True

            if timeout and (time.time() - start) >= timeout:
                return False

            # Wait for tokens to replenish
            wait_time = (tokens - self.tokens) / self.rate
            await asyncio.sleep(min(wait_time, 0.1))


# Example usage
if __name__ == "__main__":
    async def main():
        # Circuit breaker example
        breaker = CircuitBreaker("external-api", CircuitBreakerConfig(
            failure_threshold=3,
            timeout_seconds=10,
        ))

        async def flaky_api_call():
            if random.random() < 0.3:
                raise Exception("API Error")
            return {"data": "success"}

        # Retry example
        @retry(RetryConfig(max_retries=3, base_delay=0.5))
        async def retry_example():
            if random.random() < 0.5:
                raise Exception("Temporary failure")
            return "Success!"

        # Bulkhead example
        bulkhead = Bulkhead("database", max_concurrent=5, max_waiting=10)

        print("Circuit Breaker Status:", breaker.get_status())
        print("Bulkhead Status:", bulkhead.get_status())

    asyncio.run(main())
