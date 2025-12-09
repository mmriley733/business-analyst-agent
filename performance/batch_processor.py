"""
Batch Processor

Async batching for improved throughput and efficiency.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Generic, TypeVar, Tuple
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import time
import uuid


T = TypeVar('T')  # Input type
R = TypeVar('R')  # Result type


class BatchStatus(Enum):
    """Status of a batch."""
    COLLECTING = "collecting"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class BatchConfig:
    """Configuration for batch processing."""
    # Batch size limits
    max_batch_size: int = 100
    min_batch_size: int = 1

    # Timing
    max_wait_ms: float = 100.0  # Max time to wait for batch to fill
    timeout_ms: float = 30000.0  # Max time for batch processing

    # Behavior
    fail_fast: bool = False  # Fail entire batch on single error
    preserve_order: bool = True  # Maintain input order in results
    retry_failed: bool = True
    max_retries: int = 3

    # Concurrency
    max_concurrent_batches: int = 10


@dataclass
class BatchItem(Generic[T]):
    """An item in a batch."""
    id: str
    data: T
    created_at: datetime = field(default_factory=datetime.now)
    future: asyncio.Future = field(default_factory=asyncio.Future)


@dataclass
class BatchResult(Generic[R]):
    """Result of batch processing."""
    batch_id: str
    status: BatchStatus
    results: List[Tuple[str, Optional[R], Optional[str]]] = field(default_factory=list)  # (id, result, error)

    # Timing
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    processing_time_ms: float = 0.0

    # Stats
    total_items: int = 0
    successful_items: int = 0
    failed_items: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "batch_id": self.batch_id,
            "status": self.status.value,
            "total_items": self.total_items,
            "successful_items": self.successful_items,
            "failed_items": self.failed_items,
            "processing_time_ms": self.processing_time_ms,
        }


class BatchProcessor(Generic[T, R]):
    """
    Processes items in batches for improved efficiency.

    Collects items and processes them together when batch is full
    or timeout is reached.
    """

    def __init__(
        self,
        processor: Callable[[List[T]], List[R]],
        config: Optional[BatchConfig] = None
    ):
        self.processor = processor
        self.config = config or BatchConfig()

        self._current_batch: List[BatchItem[T]] = []
        self._batch_lock = asyncio.Lock()
        self._batch_event = asyncio.Event()
        self._running = False
        self._batch_task: Optional[asyncio.Task] = None

        # Stats
        self._total_batches = 0
        self._total_items = 0
        self._total_time_ms = 0.0

    async def start(self) -> None:
        """Start the batch processor."""
        self._running = True
        self._batch_task = asyncio.create_task(self._batch_loop())

    async def stop(self) -> None:
        """Stop the batch processor and process remaining items."""
        self._running = False

        # Process any remaining items
        async with self._batch_lock:
            if self._current_batch:
                await self._process_batch()

        if self._batch_task:
            self._batch_task.cancel()
            try:
                await self._batch_task
            except asyncio.CancelledError:
                pass

    async def submit(self, data: T) -> R:
        """Submit an item for batch processing."""
        item = BatchItem(
            id=str(uuid.uuid4()),
            data=data
        )

        async with self._batch_lock:
            self._current_batch.append(item)

            # Check if batch is full
            if len(self._current_batch) >= self.config.max_batch_size:
                self._batch_event.set()

        # Wait for result
        return await item.future

    async def submit_many(self, items: List[T]) -> List[R]:
        """Submit multiple items for batch processing."""
        futures = []

        for data in items:
            item = BatchItem(
                id=str(uuid.uuid4()),
                data=data
            )
            futures.append(item.future)

            async with self._batch_lock:
                self._current_batch.append(item)

                if len(self._current_batch) >= self.config.max_batch_size:
                    self._batch_event.set()

        return await asyncio.gather(*futures)

    async def _batch_loop(self) -> None:
        """Main batch processing loop."""
        while self._running:
            try:
                # Wait for batch to fill or timeout
                try:
                    await asyncio.wait_for(
                        self._batch_event.wait(),
                        timeout=self.config.max_wait_ms / 1000.0
                    )
                except asyncio.TimeoutError:
                    pass

                self._batch_event.clear()

                # Process batch if we have items
                async with self._batch_lock:
                    if len(self._current_batch) >= self.config.min_batch_size:
                        await self._process_batch()

            except asyncio.CancelledError:
                break
            except Exception:
                await asyncio.sleep(0.1)

    async def _process_batch(self) -> None:
        """Process the current batch."""
        if not self._current_batch:
            return

        batch = self._current_batch
        self._current_batch = []

        batch_id = str(uuid.uuid4())
        start_time = time.time()

        try:
            # Extract data
            data_list = [item.data for item in batch]

            # Process batch
            if asyncio.iscoroutinefunction(self.processor):
                results = await asyncio.wait_for(
                    self.processor(data_list),
                    timeout=self.config.timeout_ms / 1000.0
                )
            else:
                results = self.processor(data_list)

            # Distribute results
            for item, result in zip(batch, results):
                if not item.future.done():
                    item.future.set_result(result)

            processing_time = (time.time() - start_time) * 1000
            self._total_batches += 1
            self._total_items += len(batch)
            self._total_time_ms += processing_time

        except asyncio.TimeoutError:
            for item in batch:
                if not item.future.done():
                    item.future.set_exception(TimeoutError("Batch processing timeout"))

        except Exception as e:
            if self.config.fail_fast:
                for item in batch:
                    if not item.future.done():
                        item.future.set_exception(e)
            else:
                # Process items individually for retry
                for item in batch:
                    await self._process_single(item)

    async def _process_single(self, item: BatchItem[T]) -> None:
        """Process a single item (fallback for failed batch)."""
        for attempt in range(self.config.max_retries):
            try:
                if asyncio.iscoroutinefunction(self.processor):
                    results = await self.processor([item.data])
                else:
                    results = self.processor([item.data])

                if not item.future.done():
                    item.future.set_result(results[0])
                return

            except Exception as e:
                if attempt == self.config.max_retries - 1:
                    if not item.future.done():
                        item.future.set_exception(e)

                await asyncio.sleep(0.1 * (attempt + 1))

    def get_stats(self) -> Dict[str, Any]:
        """Get processor statistics."""
        avg_batch_size = self._total_items / self._total_batches if self._total_batches > 0 else 0
        avg_time = self._total_time_ms / self._total_batches if self._total_batches > 0 else 0

        return {
            "total_batches": self._total_batches,
            "total_items": self._total_items,
            "avg_batch_size": avg_batch_size,
            "avg_processing_time_ms": avg_time,
            "pending_items": len(self._current_batch),
        }


class AsyncBatcher(Generic[T, R]):
    """
    Smart async batcher with adaptive batch sizing.

    Automatically adjusts batch size based on processing time
    and throughput to optimize performance.
    """

    def __init__(
        self,
        processor: Callable[[List[T]], List[R]],
        initial_batch_size: int = 50,
        min_batch_size: int = 10,
        max_batch_size: int = 500,
        target_latency_ms: float = 100.0
    ):
        self.processor = processor
        self.min_batch_size = min_batch_size
        self.max_batch_size = max_batch_size
        self.target_latency = target_latency_ms

        self._current_batch_size = initial_batch_size
        self._pending: List[BatchItem[T]] = []
        self._lock = asyncio.Lock()
        self._process_event = asyncio.Event()
        self._running = False

        # Adaptive sizing state
        self._latency_history: List[float] = []
        self._throughput_history: List[float] = []

    async def start(self) -> None:
        """Start the batcher."""
        self._running = True
        asyncio.create_task(self._process_loop())

    async def stop(self) -> None:
        """Stop the batcher."""
        self._running = False
        self._process_event.set()

    async def process(self, item: T) -> R:
        """Process a single item."""
        batch_item = BatchItem(
            id=str(uuid.uuid4()),
            data=item
        )

        async with self._lock:
            self._pending.append(batch_item)

            if len(self._pending) >= self._current_batch_size:
                self._process_event.set()

        return await batch_item.future

    async def process_many(self, items: List[T]) -> List[R]:
        """Process multiple items."""
        batch_items = []

        for item in items:
            batch_item = BatchItem(
                id=str(uuid.uuid4()),
                data=item
            )
            batch_items.append(batch_item)

        async with self._lock:
            self._pending.extend(batch_items)

            if len(self._pending) >= self._current_batch_size:
                self._process_event.set()

        results = await asyncio.gather(*[bi.future for bi in batch_items])
        return list(results)

    async def _process_loop(self) -> None:
        """Main processing loop."""
        while self._running:
            try:
                # Wait for batch or timeout
                try:
                    await asyncio.wait_for(
                        self._process_event.wait(),
                        timeout=0.05  # 50ms max wait
                    )
                except asyncio.TimeoutError:
                    pass

                self._process_event.clear()

                # Get items to process
                async with self._lock:
                    if not self._pending:
                        continue

                    batch_size = min(len(self._pending), self._current_batch_size)
                    batch = self._pending[:batch_size]
                    self._pending = self._pending[batch_size:]

                # Process batch
                await self._process_batch(batch)

            except asyncio.CancelledError:
                break
            except Exception:
                await asyncio.sleep(0.01)

    async def _process_batch(self, batch: List[BatchItem[T]]) -> None:
        """Process a batch and adapt sizing."""
        start_time = time.time()

        try:
            data_list = [item.data for item in batch]

            if asyncio.iscoroutinefunction(self.processor):
                results = await self.processor(data_list)
            else:
                results = self.processor(data_list)

            for item, result in zip(batch, results):
                if not item.future.done():
                    item.future.set_result(result)

            # Track performance
            elapsed_ms = (time.time() - start_time) * 1000
            throughput = len(batch) / (elapsed_ms / 1000)

            self._latency_history.append(elapsed_ms)
            self._throughput_history.append(throughput)

            # Keep history bounded
            self._latency_history = self._latency_history[-50:]
            self._throughput_history = self._throughput_history[-50:]

            # Adapt batch size
            self._adapt_batch_size()

        except Exception as e:
            for item in batch:
                if not item.future.done():
                    item.future.set_exception(e)

    def _adapt_batch_size(self) -> None:
        """Adapt batch size based on performance."""
        if len(self._latency_history) < 5:
            return

        avg_latency = sum(self._latency_history[-10:]) / len(self._latency_history[-10:])

        if avg_latency < self.target_latency * 0.8:
            # Under target, can increase batch size
            self._current_batch_size = min(
                self.max_batch_size,
                int(self._current_batch_size * 1.2)
            )
        elif avg_latency > self.target_latency * 1.2:
            # Over target, decrease batch size
            self._current_batch_size = max(
                self.min_batch_size,
                int(self._current_batch_size * 0.8)
            )

    def get_current_batch_size(self) -> int:
        """Get current adaptive batch size."""
        return self._current_batch_size

    def get_stats(self) -> Dict[str, Any]:
        """Get batcher statistics."""
        avg_latency = sum(self._latency_history) / len(self._latency_history) if self._latency_history else 0
        avg_throughput = sum(self._throughput_history) / len(self._throughput_history) if self._throughput_history else 0

        return {
            "current_batch_size": self._current_batch_size,
            "pending_items": len(self._pending),
            "avg_latency_ms": avg_latency,
            "avg_throughput": avg_throughput,
            "target_latency_ms": self.target_latency,
        }


class PriorityBatcher(Generic[T, R]):
    """
    Priority-based batch processor.

    Processes high-priority items first while still batching
    for efficiency.
    """

    def __init__(
        self,
        processor: Callable[[List[T]], List[R]],
        config: Optional[BatchConfig] = None
    ):
        self.processor = processor
        self.config = config or BatchConfig()

        # Priority queues (0 = highest priority)
        self._queues: Dict[int, List[BatchItem[T]]] = {
            0: [],  # High
            1: [],  # Medium
            2: [],  # Low
        }
        self._lock = asyncio.Lock()
        self._running = False

    async def start(self) -> None:
        """Start the priority batcher."""
        self._running = True
        asyncio.create_task(self._process_loop())

    async def stop(self) -> None:
        """Stop the priority batcher."""
        self._running = False

    async def submit(self, data: T, priority: int = 1) -> R:
        """Submit an item with priority."""
        priority = max(0, min(2, priority))

        item = BatchItem(
            id=str(uuid.uuid4()),
            data=data
        )

        async with self._lock:
            self._queues[priority].append(item)

        return await item.future

    async def _process_loop(self) -> None:
        """Process items by priority."""
        while self._running:
            try:
                batch = await self._collect_batch()

                if batch:
                    await self._process_batch(batch)
                else:
                    await asyncio.sleep(self.config.max_wait_ms / 1000.0)

            except asyncio.CancelledError:
                break
            except Exception:
                await asyncio.sleep(0.01)

    async def _collect_batch(self) -> List[BatchItem[T]]:
        """Collect items for next batch, prioritizing high priority."""
        batch = []

        async with self._lock:
            remaining = self.config.max_batch_size

            # Collect from each priority level
            for priority in sorted(self._queues.keys()):
                queue = self._queues[priority]

                take = min(len(queue), remaining)
                if take > 0:
                    batch.extend(queue[:take])
                    self._queues[priority] = queue[take:]
                    remaining -= take

                if remaining == 0:
                    break

        return batch

    async def _process_batch(self, batch: List[BatchItem[T]]) -> None:
        """Process a batch of items."""
        try:
            data_list = [item.data for item in batch]

            if asyncio.iscoroutinefunction(self.processor):
                results = await self.processor(data_list)
            else:
                results = self.processor(data_list)

            for item, result in zip(batch, results):
                if not item.future.done():
                    item.future.set_result(result)

        except Exception as e:
            for item in batch:
                if not item.future.done():
                    item.future.set_exception(e)

    def get_queue_sizes(self) -> Dict[int, int]:
        """Get sizes of priority queues."""
        return {p: len(q) for p, q in self._queues.items()}
