"""
Rate Limiters
Owner: Nova (SRE)

Rate limiting algorithm implementations.
"""

from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
import asyncio
import logging
import time

from .models import RateLimitResult, RateLimitStrategy

logger = logging.getLogger(__name__)


class RateLimiter(ABC):
    """Abstract base class for rate limiters."""

    @abstractmethod
    async def check(
        self,
        key: str,
        cost: int = 1,
    ) -> RateLimitResult:
        """
        Check if request is allowed.

        Args:
            key: Unique identifier (user_id, IP, etc.)
            cost: Cost of this request (default 1)

        Returns:
            Rate limit result
        """
        pass

    @abstractmethod
    async def reset(self, key: str) -> None:
        """Reset rate limit for a key."""
        pass


class TokenBucketLimiter(RateLimiter):
    """
    Token bucket rate limiter.

    Tokens are added at a fixed rate up to a maximum (burst).
    Each request consumes tokens.
    """

    def __init__(
        self,
        rate: float,  # Tokens per second
        burst: int,   # Maximum tokens
    ):
        self.rate = rate
        self.burst = burst
        self._buckets: Dict[str, Tuple[float, float]] = {}  # key -> (tokens, last_update)
        self._lock = asyncio.Lock()

    async def check(
        self,
        key: str,
        cost: int = 1,
    ) -> RateLimitResult:
        async with self._lock:
            now = time.time()

            # Get or create bucket
            if key in self._buckets:
                tokens, last_update = self._buckets[key]
                # Add tokens based on time elapsed
                elapsed = now - last_update
                tokens = min(self.burst, tokens + elapsed * self.rate)
            else:
                tokens = self.burst
                last_update = now

            # Check if request can be fulfilled
            if tokens >= cost:
                tokens -= cost
                self._buckets[key] = (tokens, now)

                return RateLimitResult(
                    allowed=True,
                    remaining=int(tokens),
                    limit=self.burst,
                    reset_at=datetime.utcnow() + timedelta(seconds=(self.burst - tokens) / self.rate),
                )
            else:
                # Calculate wait time
                wait_time = (cost - tokens) / self.rate

                return RateLimitResult(
                    allowed=False,
                    remaining=0,
                    limit=self.burst,
                    reset_at=datetime.utcnow() + timedelta(seconds=wait_time),
                    retry_after=wait_time,
                )

    async def reset(self, key: str) -> None:
        async with self._lock:
            if key in self._buckets:
                del self._buckets[key]


class SlidingWindowLimiter(RateLimiter):
    """
    Sliding window rate limiter.

    Counts requests in a sliding time window.
    Smoother than fixed window, prevents burst at window boundaries.
    """

    def __init__(
        self,
        limit: int,
        window_seconds: int = 60,
    ):
        self.limit = limit
        self.window_seconds = window_seconds
        self._windows: Dict[str, list] = {}  # key -> list of timestamps
        self._lock = asyncio.Lock()

    async def check(
        self,
        key: str,
        cost: int = 1,
    ) -> RateLimitResult:
        async with self._lock:
            now = time.time()
            window_start = now - self.window_seconds

            # Get or create window
            if key not in self._windows:
                self._windows[key] = []

            # Remove old timestamps
            self._windows[key] = [
                ts for ts in self._windows[key]
                if ts > window_start
            ]

            # Count current requests
            current_count = len(self._windows[key])

            if current_count + cost <= self.limit:
                # Add timestamps for this request
                for _ in range(cost):
                    self._windows[key].append(now)

                return RateLimitResult(
                    allowed=True,
                    remaining=self.limit - current_count - cost,
                    limit=self.limit,
                    reset_at=datetime.utcnow() + timedelta(seconds=self.window_seconds),
                )
            else:
                # Calculate when oldest request expires
                if self._windows[key]:
                    oldest = min(self._windows[key])
                    retry_after = oldest + self.window_seconds - now
                else:
                    retry_after = self.window_seconds

                return RateLimitResult(
                    allowed=False,
                    remaining=0,
                    limit=self.limit,
                    reset_at=datetime.utcnow() + timedelta(seconds=retry_after),
                    retry_after=max(0, retry_after),
                )

    async def reset(self, key: str) -> None:
        async with self._lock:
            if key in self._windows:
                del self._windows[key]


class FixedWindowLimiter(RateLimiter):
    """
    Fixed window rate limiter.

    Counts requests in fixed time windows.
    Simple but can have burst issues at window boundaries.
    """

    def __init__(
        self,
        limit: int,
        window_seconds: int = 60,
    ):
        self.limit = limit
        self.window_seconds = window_seconds
        self._counters: Dict[str, Tuple[int, float]] = {}  # key -> (count, window_start)
        self._lock = asyncio.Lock()

    def _get_window_start(self, timestamp: float) -> float:
        """Get the start of the current window."""
        return (timestamp // self.window_seconds) * self.window_seconds

    async def check(
        self,
        key: str,
        cost: int = 1,
    ) -> RateLimitResult:
        async with self._lock:
            now = time.time()
            window_start = self._get_window_start(now)

            # Get or reset counter
            if key in self._counters:
                count, stored_window = self._counters[key]
                if stored_window < window_start:
                    # New window
                    count = 0
            else:
                count = 0

            if count + cost <= self.limit:
                count += cost
                self._counters[key] = (count, window_start)

                reset_at = datetime.utcfromtimestamp(
                    window_start + self.window_seconds
                )

                return RateLimitResult(
                    allowed=True,
                    remaining=self.limit - count,
                    limit=self.limit,
                    reset_at=reset_at,
                )
            else:
                reset_at = datetime.utcfromtimestamp(
                    window_start + self.window_seconds
                )
                retry_after = window_start + self.window_seconds - now

                return RateLimitResult(
                    allowed=False,
                    remaining=0,
                    limit=self.limit,
                    reset_at=reset_at,
                    retry_after=retry_after,
                )

    async def reset(self, key: str) -> None:
        async with self._lock:
            if key in self._counters:
                del self._counters[key]


class LeakyBucketLimiter(RateLimiter):
    """
    Leaky bucket rate limiter.

    Requests are processed at a fixed rate.
    Excess requests queue up or are rejected.
    """

    def __init__(
        self,
        rate: float,  # Requests per second
        capacity: int,  # Maximum queue size
    ):
        self.rate = rate
        self.capacity = capacity
        self._buckets: Dict[str, Tuple[int, float]] = {}  # key -> (queue_size, last_leak)
        self._lock = asyncio.Lock()

    async def check(
        self,
        key: str,
        cost: int = 1,
    ) -> RateLimitResult:
        async with self._lock:
            now = time.time()

            # Get or create bucket
            if key in self._buckets:
                queue_size, last_leak = self._buckets[key]

                # Calculate how many requests have leaked
                elapsed = now - last_leak
                leaked = int(elapsed * self.rate)
                queue_size = max(0, queue_size - leaked)
                last_leak = now
            else:
                queue_size = 0
                last_leak = now

            if queue_size + cost <= self.capacity:
                queue_size += cost
                self._buckets[key] = (queue_size, last_leak)

                # Time until queue is empty
                drain_time = queue_size / self.rate

                return RateLimitResult(
                    allowed=True,
                    remaining=self.capacity - queue_size,
                    limit=self.capacity,
                    reset_at=datetime.utcnow() + timedelta(seconds=drain_time),
                )
            else:
                # Queue is full
                wait_time = (queue_size + cost - self.capacity) / self.rate

                return RateLimitResult(
                    allowed=False,
                    remaining=0,
                    limit=self.capacity,
                    reset_at=datetime.utcnow() + timedelta(seconds=wait_time),
                    retry_after=wait_time,
                )

    async def reset(self, key: str) -> None:
        async with self._lock:
            if key in self._buckets:
                del self._buckets[key]


class CompositeRateLimiter(RateLimiter):
    """
    Composite rate limiter that combines multiple limiters.

    All limiters must allow for request to proceed.
    """

    def __init__(self, limiters: list[RateLimiter]):
        self.limiters = limiters

    async def check(
        self,
        key: str,
        cost: int = 1,
    ) -> RateLimitResult:
        results = []
        for limiter in self.limiters:
            result = await limiter.check(key, cost)
            results.append(result)

            if not result.allowed:
                return result

        # All allowed - return the most restrictive remaining
        if results:
            min_remaining = min(r.remaining for r in results)
            earliest_reset = max(r.reset_at for r in results)

            return RateLimitResult(
                allowed=True,
                remaining=min_remaining,
                limit=min(r.limit for r in results),
                reset_at=earliest_reset,
            )

        return RateLimitResult(
            allowed=True,
            remaining=float("inf"),
            limit=float("inf"),
            reset_at=datetime.utcnow() + timedelta(hours=1),
        )

    async def reset(self, key: str) -> None:
        for limiter in self.limiters:
            await limiter.reset(key)


def create_limiter(
    strategy: RateLimitStrategy,
    rate: float,
    burst: int,
    window_seconds: int = 60,
) -> RateLimiter:
    """Factory function to create rate limiters."""
    if strategy == RateLimitStrategy.TOKEN_BUCKET:
        return TokenBucketLimiter(rate, burst)
    elif strategy == RateLimitStrategy.SLIDING_WINDOW:
        return SlidingWindowLimiter(burst, window_seconds)
    elif strategy == RateLimitStrategy.FIXED_WINDOW:
        return FixedWindowLimiter(burst, window_seconds)
    elif strategy == RateLimitStrategy.LEAKY_BUCKET:
        return LeakyBucketLimiter(rate, burst)
    else:
        return TokenBucketLimiter(rate, burst)
