"""
Map-Reduce Workflow Pattern
Owner: Dev (Coder Agent)

Implements the map-reduce pattern for parallel data processing.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, Generic, List, Optional, TypeVar
import uuid

logger = logging.getLogger(__name__)

T = TypeVar('T')  # Input type
U = TypeVar('U')  # Mapped output type
V = TypeVar('V')  # Reduced output type


@dataclass
class MapReduceConfig:
    """Configuration for map-reduce execution."""
    max_parallel: int = 10
    timeout_seconds: int = 300
    retry_count: int = 3
    retry_delay_seconds: float = 1.0
    shuffle_partitions: int = 1
    preserve_order: bool = False


@dataclass
class MapResult:
    """Result from a map operation."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    input_key: str = ""
    input_value: Any = None
    output_key: str = ""
    output_value: Any = None
    partition: int = 0
    success: bool = True
    error: Optional[str] = None
    duration_ms: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "input_key": self.input_key,
            "output_key": self.output_key,
            "output_value": self.output_value,
            "partition": self.partition,
            "success": self.success,
            "error": self.error,
            "duration_ms": self.duration_ms,
        }


class MapReducePattern(Generic[T, U, V]):
    """
    Map-Reduce pattern for parallel data processing.

    Features:
    - Parallel map operations
    - Optional shuffle/partition phase
    - Parallel reduce operations
    - Error handling and retries
    - Progress tracking

    Example:
        pattern = MapReducePattern()

        # Word count example
        result = await pattern.execute(
            input_data=documents,
            mapper=lambda doc: [(word, 1) for word in doc.split()],
            reducer=lambda key, values: (key, sum(values)),
        )
    """

    def __init__(self, config: MapReduceConfig = None):
        self.config = config or MapReduceConfig()
        self._map_results: List[MapResult] = []
        self._execution_stats: Dict[str, Any] = {}

    async def execute(
        self,
        input_data: List[T],
        mapper: Callable[[T], List[tuple]],
        reducer: Callable[[str, List[Any]], V],
        combiner: Callable[[str, List[Any]], Any] = None,
        partitioner: Callable[[str], int] = None,
    ) -> Dict[str, V]:
        """
        Execute map-reduce pipeline.

        Args:
            input_data: List of input items
            mapper: Function to map each item to key-value pairs
            reducer: Function to reduce values by key
            combiner: Optional local combiner (mini-reducer)
            partitioner: Optional custom partitioner

        Returns:
            Dictionary of reduced results by key
        """
        start_time = datetime.utcnow()
        self._map_results = []

        logger.info(f"Starting map-reduce with {len(input_data)} inputs")

        # Map phase
        map_outputs = await self._map_phase(input_data, mapper)

        # Optional combine phase (local reduction)
        if combiner:
            map_outputs = self._combine_phase(map_outputs, combiner)

        # Shuffle phase (group by key)
        shuffled = self._shuffle_phase(map_outputs, partitioner)

        # Reduce phase
        results = await self._reduce_phase(shuffled, reducer)

        # Record stats
        end_time = datetime.utcnow()
        self._execution_stats = {
            "input_count": len(input_data),
            "map_outputs": sum(len(r.output_value) if isinstance(r.output_value, list) else 1 for r in self._map_results),
            "unique_keys": len(shuffled),
            "output_count": len(results),
            "duration_ms": (end_time - start_time).total_seconds() * 1000,
            "success_rate": sum(1 for r in self._map_results if r.success) / len(self._map_results) if self._map_results else 0,
        }

        logger.info(f"Map-reduce complete: {len(results)} results")
        return results

    async def _map_phase(
        self,
        input_data: List[T],
        mapper: Callable[[T], List[tuple]],
    ) -> List[tuple]:
        """Execute the map phase."""
        logger.debug(f"Map phase: processing {len(input_data)} items")

        # Create tasks
        semaphore = asyncio.Semaphore(self.config.max_parallel)

        async def map_with_semaphore(idx: int, item: T) -> MapResult:
            async with semaphore:
                return await self._execute_mapper(idx, item, mapper)

        # Execute in parallel
        tasks = [
            map_with_semaphore(i, item)
            for i, item in enumerate(input_data)
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Collect outputs
        all_outputs = []
        for result in results:
            if isinstance(result, MapResult):
                self._map_results.append(result)
                if result.success and result.output_value:
                    all_outputs.extend(result.output_value)
            elif isinstance(result, Exception):
                logger.error(f"Map error: {result}")

        return all_outputs

    async def _execute_mapper(
        self,
        idx: int,
        item: T,
        mapper: Callable[[T], List[tuple]],
    ) -> MapResult:
        """Execute a single map operation with retry."""
        start = datetime.utcnow()
        result = MapResult(input_key=str(idx), input_value=item)

        for attempt in range(self.config.retry_count):
            try:
                if asyncio.iscoroutinefunction(mapper):
                    output = await asyncio.wait_for(
                        mapper(item),
                        timeout=self.config.timeout_seconds
                    )
                else:
                    output = mapper(item)

                result.output_value = output
                result.success = True
                break

            except asyncio.TimeoutError:
                result.error = "Timeout"
                result.success = False
            except Exception as e:
                result.error = str(e)
                result.success = False

                if attempt < self.config.retry_count - 1:
                    await asyncio.sleep(self.config.retry_delay_seconds)

        result.duration_ms = (datetime.utcnow() - start).total_seconds() * 1000
        return result

    def _combine_phase(
        self,
        map_outputs: List[tuple],
        combiner: Callable[[str, List[Any]], Any],
    ) -> List[tuple]:
        """Execute optional local combine phase."""
        logger.debug("Combine phase")

        # Group by key locally
        grouped: Dict[str, List[Any]] = {}
        for key, value in map_outputs:
            if key not in grouped:
                grouped[key] = []
            grouped[key].append(value)

        # Apply combiner
        combined = []
        for key, values in grouped.items():
            combined_value = combiner(key, values)
            combined.append((key, combined_value))

        return combined

    def _shuffle_phase(
        self,
        map_outputs: List[tuple],
        partitioner: Callable[[str], int] = None,
    ) -> Dict[str, List[Any]]:
        """Shuffle and group outputs by key."""
        logger.debug("Shuffle phase")

        if partitioner is None:
            # Default partitioner: hash-based
            partitioner = lambda key: hash(key) % self.config.shuffle_partitions

        # Group by key
        grouped: Dict[str, List[Any]] = {}
        for key, value in map_outputs:
            str_key = str(key)
            if str_key not in grouped:
                grouped[str_key] = []
            grouped[str_key].append(value)

        return grouped

    async def _reduce_phase(
        self,
        shuffled: Dict[str, List[Any]],
        reducer: Callable[[str, List[Any]], V],
    ) -> Dict[str, V]:
        """Execute the reduce phase."""
        logger.debug(f"Reduce phase: {len(shuffled)} keys")

        semaphore = asyncio.Semaphore(self.config.max_parallel)

        async def reduce_with_semaphore(key: str, values: List[Any]) -> tuple:
            async with semaphore:
                return await self._execute_reducer(key, values, reducer)

        # Execute in parallel
        tasks = [
            reduce_with_semaphore(key, values)
            for key, values in shuffled.items()
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Collect results
        output: Dict[str, V] = {}
        for result in results:
            if isinstance(result, tuple) and len(result) == 2:
                key, value = result
                output[key] = value
            elif isinstance(result, Exception):
                logger.error(f"Reduce error: {result}")

        return output

    async def _execute_reducer(
        self,
        key: str,
        values: List[Any],
        reducer: Callable[[str, List[Any]], V],
    ) -> tuple:
        """Execute a single reduce operation."""
        try:
            if asyncio.iscoroutinefunction(reducer):
                result = await asyncio.wait_for(
                    reducer(key, values),
                    timeout=self.config.timeout_seconds
                )
            else:
                result = reducer(key, values)

            return (key, result)

        except Exception as e:
            logger.error(f"Reduce error for key {key}: {e}")
            return (key, None)

    def get_stats(self) -> Dict[str, Any]:
        """Get execution statistics."""
        return self._execution_stats

    def get_map_results(self) -> List[MapResult]:
        """Get detailed map results."""
        return self._map_results


class StreamingMapReduce(MapReducePattern):
    """
    Streaming variant of map-reduce for continuous data.

    Processes data in micro-batches.
    """

    def __init__(
        self,
        config: MapReduceConfig = None,
        batch_size: int = 100,
        batch_interval_seconds: float = 1.0,
    ):
        super().__init__(config)
        self.batch_size = batch_size
        self.batch_interval = batch_interval_seconds
        self._running = False
        self._accumulated_state: Dict[str, Any] = {}

    async def start_stream(
        self,
        source: asyncio.Queue,
        mapper: Callable,
        reducer: Callable,
        output_handler: Callable,
    ):
        """Start streaming map-reduce processing."""
        self._running = True
        batch = []

        while self._running:
            try:
                # Collect batch
                try:
                    item = await asyncio.wait_for(
                        source.get(),
                        timeout=self.batch_interval
                    )
                    batch.append(item)
                except asyncio.TimeoutError:
                    pass

                # Process when batch is full or timeout
                if len(batch) >= self.batch_size or (batch and not source.qsize()):
                    results = await self.execute(batch, mapper, reducer)

                    # Update accumulated state
                    for key, value in results.items():
                        if key in self._accumulated_state:
                            # Merge with existing state
                            self._accumulated_state[key] = reducer(
                                key,
                                [self._accumulated_state[key], value]
                            )
                        else:
                            self._accumulated_state[key] = value

                    # Output results
                    if asyncio.iscoroutinefunction(output_handler):
                        await output_handler(results)
                    else:
                        output_handler(results)

                    batch = []

            except Exception as e:
                logger.error(f"Stream processing error: {e}")

    def stop_stream(self):
        """Stop streaming processing."""
        self._running = False

    def get_accumulated_state(self) -> Dict[str, Any]:
        """Get accumulated state across all micro-batches."""
        return self._accumulated_state
