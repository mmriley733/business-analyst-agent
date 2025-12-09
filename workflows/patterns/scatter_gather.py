"""
Scatter-Gather Workflow Pattern
Owner: Dev (Coder Agent)

Implements the scatter-gather pattern for parallel task distribution.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, TypeVar
import uuid

logger = logging.getLogger(__name__)

T = TypeVar('T')
R = TypeVar('R')


@dataclass
class ScatterGatherConfig:
    """Configuration for scatter-gather execution."""
    timeout_seconds: int = 300
    min_responses: int = 1  # Minimum responses needed
    wait_for_all: bool = True  # Wait for all or return after min
    fail_fast: bool = False  # Fail on first error
    aggregate_strategy: str = "all"  # all, first, majority


@dataclass
class ScatterResult:
    """Result from a scattered task."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    target_id: str = ""
    request_payload: Any = None
    response_payload: Any = None
    success: bool = True
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    @property
    def duration_ms(self) -> Optional[float]:
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds() * 1000
        return None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "target_id": self.target_id,
            "success": self.success,
            "error": self.error,
            "duration_ms": self.duration_ms,
            "response_payload": self.response_payload,
        }


class ScatterGatherPattern:
    """
    Scatter-Gather pattern for parallel task distribution.

    Sends a task to multiple workers in parallel (scatter),
    then collects and aggregates their responses (gather).

    Features:
    - Parallel distribution to multiple targets
    - Configurable response collection
    - Multiple aggregation strategies
    - Timeout and error handling

    Example:
        pattern = ScatterGatherPattern()

        # Query multiple services
        result = await pattern.execute(
            targets=["service1", "service2", "service3"],
            request_builder=lambda target: {"query": "data", "target": target},
            handler=query_service,
            aggregator=lambda results: merge_results(results),
        )
    """

    def __init__(self, config: ScatterGatherConfig = None):
        self.config = config or ScatterGatherConfig()
        self._results: List[ScatterResult] = []

    async def execute(
        self,
        targets: List[str],
        request_builder: Callable[[str], Any],
        handler: Callable[[str, Any], R],
        aggregator: Callable[[List[R]], Any] = None,
        filter_fn: Callable[[ScatterResult], bool] = None,
    ) -> Dict[str, Any]:
        """
        Execute scatter-gather pattern.

        Args:
            targets: List of target identifiers
            request_builder: Function to build request for each target
            handler: Function to handle each request (target, request) -> response
            aggregator: Function to aggregate responses
            filter_fn: Optional filter for valid responses

        Returns:
            Aggregated results
        """
        start_time = datetime.utcnow()
        self._results = []

        logger.info(f"Scatter-gather: distributing to {len(targets)} targets")

        # Scatter phase
        scatter_results = await self._scatter(targets, request_builder, handler)

        # Filter results if needed
        if filter_fn:
            scatter_results = [r for r in scatter_results if filter_fn(r)]

        # Gather phase
        gathered = self._gather(scatter_results, aggregator)

        duration = (datetime.utcnow() - start_time).total_seconds() * 1000

        return {
            "success": True,
            "targets_count": len(targets),
            "responses_count": len([r for r in scatter_results if r.success]),
            "failed_count": len([r for r in scatter_results if not r.success]),
            "duration_ms": duration,
            "aggregated_result": gathered,
            "individual_results": [r.to_dict() for r in scatter_results],
        }

    async def _scatter(
        self,
        targets: List[str],
        request_builder: Callable[[str], Any],
        handler: Callable[[str, Any], R],
    ) -> List[ScatterResult]:
        """Scatter requests to all targets."""

        async def process_target(target: str) -> ScatterResult:
            result = ScatterResult(target_id=target)
            result.started_at = datetime.utcnow()

            try:
                # Build request
                request = request_builder(target)
                result.request_payload = request

                # Execute handler
                if asyncio.iscoroutinefunction(handler):
                    response = await asyncio.wait_for(
                        handler(target, request),
                        timeout=self.config.timeout_seconds
                    )
                else:
                    response = handler(target, request)

                result.response_payload = response
                result.success = True

            except asyncio.TimeoutError:
                result.success = False
                result.error = "Timeout"
                logger.warning(f"Scatter timeout for target: {target}")

            except Exception as e:
                result.success = False
                result.error = str(e)
                logger.error(f"Scatter error for target {target}: {e}")

                if self.config.fail_fast:
                    raise

            finally:
                result.completed_at = datetime.utcnow()

            return result

        # Execute all in parallel
        if self.config.wait_for_all:
            tasks = [process_target(target) for target in targets]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            # Convert exceptions to results
            processed_results = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    error_result = ScatterResult(
                        target_id=targets[i],
                        success=False,
                        error=str(result),
                    )
                    processed_results.append(error_result)
                else:
                    processed_results.append(result)

            self._results = processed_results
            return processed_results

        else:
            # Return as soon as min_responses received
            return await self._scatter_with_early_return(
                targets, request_builder, handler
            )

    async def _scatter_with_early_return(
        self,
        targets: List[str],
        request_builder: Callable[[str], Any],
        handler: Callable[[str, Any], R],
    ) -> List[ScatterResult]:
        """Scatter with early return after minimum responses."""
        results = []
        pending_tasks = set()

        for target in targets:
            task = asyncio.create_task(
                self._process_single_target(target, request_builder, handler)
            )
            pending_tasks.add(task)

        while pending_tasks and len(results) < self.config.min_responses:
            done, pending_tasks = await asyncio.wait(
                pending_tasks,
                return_when=asyncio.FIRST_COMPLETED,
            )

            for task in done:
                try:
                    result = task.result()
                    if result.success:
                        results.append(result)
                except Exception as e:
                    logger.error(f"Task error: {e}")

        # Cancel remaining tasks
        for task in pending_tasks:
            task.cancel()

        self._results = results
        return results

    async def _process_single_target(
        self,
        target: str,
        request_builder: Callable[[str], Any],
        handler: Callable[[str, Any], R],
    ) -> ScatterResult:
        """Process a single target."""
        result = ScatterResult(target_id=target)
        result.started_at = datetime.utcnow()

        try:
            request = request_builder(target)
            result.request_payload = request

            if asyncio.iscoroutinefunction(handler):
                response = await handler(target, request)
            else:
                response = handler(target, request)

            result.response_payload = response
            result.success = True

        except Exception as e:
            result.success = False
            result.error = str(e)

        finally:
            result.completed_at = datetime.utcnow()

        return result

    def _gather(
        self,
        results: List[ScatterResult],
        aggregator: Callable[[List[R]], Any] = None,
    ) -> Any:
        """Gather and aggregate results."""
        successful_results = [r for r in results if r.success]
        responses = [r.response_payload for r in successful_results]

        if not responses:
            return None

        if aggregator:
            return aggregator(responses)

        # Default aggregation strategies
        if self.config.aggregate_strategy == "first":
            return responses[0] if responses else None

        elif self.config.aggregate_strategy == "majority":
            # Return most common response (for voting scenarios)
            from collections import Counter
            # Serialize for comparison
            serialized = [str(r) for r in responses]
            most_common = Counter(serialized).most_common(1)
            if most_common:
                idx = serialized.index(most_common[0][0])
                return responses[idx]
            return None

        else:  # "all"
            return responses

    def get_results(self) -> List[ScatterResult]:
        """Get detailed results from last execution."""
        return self._results

    def get_success_rate(self) -> float:
        """Get success rate from last execution."""
        if not self._results:
            return 0.0
        return sum(1 for r in self._results if r.success) / len(self._results)


class FanOutFanIn(ScatterGatherPattern):
    """
    Fan-out/Fan-in variant with explicit fan-out and fan-in phases.

    Better suited for message-based architectures.
    """

    def __init__(
        self,
        config: ScatterGatherConfig = None,
        message_bus: Any = None,
    ):
        super().__init__(config)
        self.message_bus = message_bus
        self._response_queue: asyncio.Queue = asyncio.Queue()

    async def fan_out(
        self,
        message: Any,
        targets: List[str],
        correlation_id: str = None,
    ) -> str:
        """Fan out a message to multiple targets."""
        correlation_id = correlation_id or str(uuid.uuid4())

        for target in targets:
            await self._send_message(
                target=target,
                message=message,
                correlation_id=correlation_id,
            )

        logger.info(f"Fanned out to {len(targets)} targets with correlation {correlation_id}")
        return correlation_id

    async def _send_message(
        self,
        target: str,
        message: Any,
        correlation_id: str,
    ):
        """Send a message to a target."""
        if self.message_bus:
            await self.message_bus.publish(
                topic=f"fanout.{target}",
                message={
                    "correlation_id": correlation_id,
                    "payload": message,
                }
            )
        else:
            # Simulate message sending
            logger.debug(f"Would send to {target}: {message}")

    async def fan_in(
        self,
        correlation_id: str,
        expected_count: int,
        aggregator: Callable[[List[Any]], Any] = None,
    ) -> Any:
        """Fan in responses for a correlation ID."""
        responses = []
        timeout = self.config.timeout_seconds

        try:
            while len(responses) < expected_count:
                response = await asyncio.wait_for(
                    self._response_queue.get(),
                    timeout=timeout
                )

                if response.get("correlation_id") == correlation_id:
                    responses.append(response.get("payload"))

        except asyncio.TimeoutError:
            logger.warning(
                f"Fan-in timeout: received {len(responses)}/{expected_count} responses"
            )

        if aggregator:
            return aggregator(responses)

        return responses

    async def receive_response(self, response: Dict[str, Any]):
        """Receive a response (to be called by message bus handler)."""
        await self._response_queue.put(response)
