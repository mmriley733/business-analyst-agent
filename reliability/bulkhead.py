"""
Bulkhead Pattern

Isolate components to prevent failures from cascading,
using semaphores and thread pools for resource isolation.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Awaitable, TypeVar
from enum import Enum
from datetime import datetime, timedelta
import asyncio
from concurrent.futures import ThreadPoolExecutor
import threading


T = TypeVar('T')


class BulkheadType(Enum):
    """Bulkhead implementation types."""
    SEMAPHORE = "semaphore"
    THREAD_POOL = "thread_pool"


@dataclass
class BulkheadConfig:
    """Bulkhead configuration."""
    max_concurrent_calls: int = 10
    max_wait_duration: timedelta = field(default_factory=lambda: timedelta(seconds=5))
    # Thread pool specific
    core_pool_size: int = 5
    max_pool_size: int = 10
    keep_alive_time: timedelta = field(default_factory=lambda: timedelta(seconds=60))
    queue_size: int = 100


@dataclass
class BulkheadMetrics:
    """Bulkhead metrics."""
    available_permits: int = 0
    max_permits: int = 0
    active_calls: int = 0
    waiting_calls: int = 0
    successful_calls: int = 0
    rejected_calls: int = 0
    total_calls: int = 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "available_permits": self.available_permits,
            "max_permits": self.max_permits,
            "active_calls": self.active_calls,
            "waiting_calls": self.waiting_calls,
            "successful_calls": self.successful_calls,
            "rejected_calls": self.rejected_calls,
            "total_calls": self.total_calls,
            "utilization": (self.active_calls / self.max_permits * 100) if self.max_permits > 0 else 0
        }


class BulkheadFullError(Exception):
    """Raised when bulkhead is full."""
    pass


class Bulkhead:
    """Base bulkhead interface."""

    def __init__(self, name: str, config: BulkheadConfig):
        self.name = name
        self.config = config
        self.metrics = BulkheadMetrics(
            max_permits=config.max_concurrent_calls
        )

    async def acquire(self) -> bool:
        """Acquire a permit."""
        raise NotImplementedError

    async def release(self) -> None:
        """Release a permit."""
        raise NotImplementedError

    async def execute(
        self,
        func: Callable[..., Awaitable[T]],
        *args,
        **kwargs
    ) -> T:
        """Execute function within bulkhead."""
        raise NotImplementedError

    def get_metrics(self) -> Dict[str, Any]:
        """Get bulkhead metrics."""
        return {
            "name": self.name,
            "type": self.__class__.__name__,
            "metrics": self.metrics.to_dict()
        }


class SemaphoreBulkhead(Bulkhead):
    """
    Semaphore-based bulkhead.

    Uses asyncio semaphore to limit concurrent calls.
    Suitable for I/O-bound operations.
    """

    def __init__(
        self,
        name: str,
        config: Optional[BulkheadConfig] = None
    ):
        config = config or BulkheadConfig()
        super().__init__(name, config)
        self._semaphore = asyncio.Semaphore(config.max_concurrent_calls)
        self._waiting = 0
        self._lock = asyncio.Lock()

    async def acquire(self) -> bool:
        """Acquire a permit with timeout."""
        async with self._lock:
            self._waiting += 1
            self.metrics.waiting_calls = self._waiting

        try:
            acquired = await asyncio.wait_for(
                self._semaphore.acquire(),
                timeout=self.config.max_wait_duration.total_seconds()
            )

            async with self._lock:
                self._waiting -= 1
                self.metrics.waiting_calls = self._waiting
                if acquired:
                    self.metrics.active_calls += 1
                    self.metrics.available_permits = self._get_available()

            return acquired

        except asyncio.TimeoutError:
            async with self._lock:
                self._waiting -= 1
                self.metrics.waiting_calls = self._waiting
                self.metrics.rejected_calls += 1
            raise BulkheadFullError(f"Bulkhead '{self.name}' timeout waiting for permit")

    async def release(self) -> None:
        """Release a permit."""
        self._semaphore.release()
        async with self._lock:
            self.metrics.active_calls -= 1
            self.metrics.available_permits = self._get_available()

    def _get_available(self) -> int:
        """Get available permits."""
        # Semaphore._value is internal but useful for metrics
        return getattr(self._semaphore, '_value', 0)

    async def execute(
        self,
        func: Callable[..., Awaitable[T]],
        *args,
        **kwargs
    ) -> T:
        """Execute function within bulkhead."""
        self.metrics.total_calls += 1

        await self.acquire()
        try:
            result = await func(*args, **kwargs)
            self.metrics.successful_calls += 1
            return result
        finally:
            await self.release()


class ThreadPoolBulkhead(Bulkhead):
    """
    Thread pool-based bulkhead.

    Uses a dedicated thread pool for isolation.
    Suitable for CPU-bound or blocking operations.
    """

    def __init__(
        self,
        name: str,
        config: Optional[BulkheadConfig] = None
    ):
        config = config or BulkheadConfig()
        super().__init__(name, config)
        self._executor = ThreadPoolExecutor(
            max_workers=config.max_pool_size,
            thread_name_prefix=f"bulkhead-{name}"
        )
        self._semaphore = threading.Semaphore(config.max_concurrent_calls)
        self._queue_semaphore = threading.Semaphore(config.queue_size)
        self._active = 0
        self._lock = threading.Lock()

    async def acquire(self) -> bool:
        """Acquire from queue and execution permits."""
        # Try to enter queue
        if not self._queue_semaphore.acquire(blocking=False):
            self.metrics.rejected_calls += 1
            raise BulkheadFullError(f"Bulkhead '{self.name}' queue is full")

        # Try to acquire execution permit
        acquired = self._semaphore.acquire(
            timeout=self.config.max_wait_duration.total_seconds()
        )

        self._queue_semaphore.release()

        if not acquired:
            self.metrics.rejected_calls += 1
            raise BulkheadFullError(f"Bulkhead '{self.name}' timeout waiting for permit")

        with self._lock:
            self._active += 1
            self.metrics.active_calls = self._active

        return True

    async def release(self) -> None:
        """Release permit."""
        self._semaphore.release()
        with self._lock:
            self._active -= 1
            self.metrics.active_calls = self._active

    async def execute(
        self,
        func: Callable[..., T],
        *args,
        **kwargs
    ) -> T:
        """Execute function in thread pool."""
        self.metrics.total_calls += 1

        await self.acquire()
        try:
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                self._executor,
                lambda: func(*args, **kwargs)
            )
            self.metrics.successful_calls += 1
            return result
        finally:
            await self.release()

    def shutdown(self, wait: bool = True) -> None:
        """Shutdown thread pool."""
        self._executor.shutdown(wait=wait)


class BulkheadRegistry:
    """Registry for managing multiple bulkheads."""

    def __init__(self):
        self.bulkheads: Dict[str, Bulkhead] = {}
        self._default_config = BulkheadConfig()

    def create_semaphore_bulkhead(
        self,
        name: str,
        config: Optional[BulkheadConfig] = None
    ) -> SemaphoreBulkhead:
        """Create semaphore bulkhead."""
        bulkhead = SemaphoreBulkhead(name, config or self._default_config)
        self.bulkheads[name] = bulkhead
        return bulkhead

    def create_thread_pool_bulkhead(
        self,
        name: str,
        config: Optional[BulkheadConfig] = None
    ) -> ThreadPoolBulkhead:
        """Create thread pool bulkhead."""
        bulkhead = ThreadPoolBulkhead(name, config or self._default_config)
        self.bulkheads[name] = bulkhead
        return bulkhead

    def get(self, name: str) -> Optional[Bulkhead]:
        """Get bulkhead by name."""
        return self.bulkheads.get(name)

    def get_or_create(
        self,
        name: str,
        bulkhead_type: BulkheadType = BulkheadType.SEMAPHORE,
        config: Optional[BulkheadConfig] = None
    ) -> Bulkhead:
        """Get existing or create new bulkhead."""
        if name not in self.bulkheads:
            if bulkhead_type == BulkheadType.SEMAPHORE:
                self.create_semaphore_bulkhead(name, config)
            else:
                self.create_thread_pool_bulkhead(name, config)
        return self.bulkheads[name]

    def remove(self, name: str) -> None:
        """Remove bulkhead."""
        if name in self.bulkheads:
            bulkhead = self.bulkheads[name]
            if isinstance(bulkhead, ThreadPoolBulkhead):
                bulkhead.shutdown()
            del self.bulkheads[name]

    def get_all_metrics(self) -> Dict[str, Dict[str, Any]]:
        """Get metrics for all bulkheads."""
        return {
            name: bulkhead.get_metrics()
            for name, bulkhead in self.bulkheads.items()
        }

    def get_health_summary(self) -> Dict[str, Any]:
        """Get health summary."""
        total = len(self.bulkheads)
        high_utilization = 0

        for bulkhead in self.bulkheads.values():
            utilization = (
                bulkhead.metrics.active_calls / bulkhead.metrics.max_permits * 100
                if bulkhead.metrics.max_permits > 0 else 0
            )
            if utilization > 80:
                high_utilization += 1

        return {
            "total_bulkheads": total,
            "high_utilization_count": high_utilization,
            "health": "healthy" if high_utilization == 0 else "pressure"
        }

    def shutdown_all(self, wait: bool = True) -> None:
        """Shutdown all thread pool bulkheads."""
        for bulkhead in self.bulkheads.values():
            if isinstance(bulkhead, ThreadPoolBulkhead):
                bulkhead.shutdown(wait)


def bulkhead(
    name: str,
    registry: Optional[BulkheadRegistry] = None,
    bulkhead_type: BulkheadType = BulkheadType.SEMAPHORE,
    config: Optional[BulkheadConfig] = None
) -> Callable:
    """Decorator to wrap function with bulkhead."""
    def decorator(func: Callable[..., Awaitable[T]]) -> Callable[..., Awaitable[T]]:
        bh_registry = registry or BulkheadRegistry()
        bh = bh_registry.get_or_create(name, bulkhead_type, config)

        async def wrapper(*args, **kwargs) -> T:
            return await bh.execute(func, *args, **kwargs)

        wrapper.__bulkhead__ = bh
        return wrapper

    return decorator


class CompartmentalizedBulkhead:
    """
    Compartmentalized bulkhead with multiple partitions.

    Allows different resource limits for different
    categories of work within the same service.
    """

    def __init__(
        self,
        name: str,
        partitions: Dict[str, BulkheadConfig]
    ):
        self.name = name
        self.partitions: Dict[str, SemaphoreBulkhead] = {}

        for partition_name, config in partitions.items():
            self.partitions[partition_name] = SemaphoreBulkhead(
                f"{name}.{partition_name}",
                config
            )

    async def execute(
        self,
        partition: str,
        func: Callable[..., Awaitable[T]],
        *args,
        **kwargs
    ) -> T:
        """Execute in specific partition."""
        if partition not in self.partitions:
            raise ValueError(f"Unknown partition: {partition}")

        return await self.partitions[partition].execute(func, *args, **kwargs)

    def get_partition_metrics(self) -> Dict[str, Dict[str, Any]]:
        """Get metrics for all partitions."""
        return {
            name: bulkhead.get_metrics()
            for name, bulkhead in self.partitions.items()
        }
