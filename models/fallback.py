"""
Fallback Management
Owner: Dev (Coder Agent)

Handles model fallback and failover.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from .registry import ModelRegistry, ModelInfo

logger = logging.getLogger(__name__)


class FallbackReason(str, Enum):
    """Reasons for fallback."""
    TIMEOUT = "timeout"
    RATE_LIMIT = "rate_limit"
    ERROR = "error"
    UNAVAILABLE = "unavailable"
    OVERLOADED = "overloaded"
    QUALITY = "quality"


@dataclass
class FallbackResult:
    """Result of a fallback operation."""
    success: bool = False
    model_used: str = ""
    models_tried: List[str] = field(default_factory=list)
    fallback_reasons: Dict[str, str] = field(default_factory=dict)
    result: Any = None
    error: Optional[str] = None
    total_attempts: int = 0
    total_latency_ms: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "model_used": self.model_used,
            "models_tried": self.models_tried,
            "fallback_reasons": self.fallback_reasons,
            "total_attempts": self.total_attempts,
            "total_latency_ms": self.total_latency_ms,
            "error": self.error,
        }


@dataclass
class FallbackChain:
    """A chain of models for fallback."""
    id: str = ""
    name: str = ""
    models: List[str] = field(default_factory=list)  # Ordered by priority
    retry_delays: Dict[str, float] = field(default_factory=dict)  # model_id -> delay
    max_retries_per_model: int = 2
    timeout_seconds: float = 30.0
    enabled: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "models": self.models,
            "max_retries_per_model": self.max_retries_per_model,
            "timeout_seconds": self.timeout_seconds,
            "enabled": self.enabled,
        }


class CircuitBreaker:
    """
    Circuit breaker for model health.

    Prevents calls to failing models.
    """

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout_seconds: int = 60,
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = timedelta(seconds=recovery_timeout_seconds)

        self._failures: Dict[str, int] = {}
        self._last_failure: Dict[str, datetime] = {}
        self._open_circuits: set = set()

    def record_success(self, model_id: str):
        """Record a successful call."""
        self._failures[model_id] = 0
        if model_id in self._open_circuits:
            self._open_circuits.remove(model_id)
            logger.info(f"Circuit closed for {model_id}")

    def record_failure(self, model_id: str):
        """Record a failed call."""
        self._failures[model_id] = self._failures.get(model_id, 0) + 1
        self._last_failure[model_id] = datetime.utcnow()

        if self._failures[model_id] >= self.failure_threshold:
            self._open_circuits.add(model_id)
            logger.warning(f"Circuit opened for {model_id}")

    def is_open(self, model_id: str) -> bool:
        """Check if circuit is open (calls should not be made)."""
        if model_id not in self._open_circuits:
            return False

        # Check if recovery timeout has passed
        last_failure = self._last_failure.get(model_id)
        if last_failure and (datetime.utcnow() - last_failure) > self.recovery_timeout:
            # Half-open: allow a test call
            return False

        return True

    def get_status(self) -> Dict[str, Any]:
        """Get circuit breaker status."""
        return {
            "open_circuits": list(self._open_circuits),
            "failure_counts": self._failures,
        }


class FallbackManager:
    """
    Manages model fallback and failover.

    Features:
    - Fallback chains with priority
    - Circuit breaker pattern
    - Retry with backoff
    - Health tracking
    """

    def __init__(self, registry: ModelRegistry = None):
        self.registry = registry or ModelRegistry()
        self._chains: Dict[str, FallbackChain] = {}
        self._circuit_breaker = CircuitBreaker()
        self._model_clients: Dict[str, Any] = {}
        self._fallback_history: List[FallbackResult] = []

        # Create default chain
        self._create_default_chain()

    def _create_default_chain(self):
        """Create default fallback chain."""
        models = self.registry.list(available_only=True)
        model_ids = [m.id for m in sorted(models, key=lambda m: m.quality_score, reverse=True)]

        self.create_chain(
            name="default",
            models=model_ids[:5],  # Top 5 models
        )

    def register_client(self, model_id: str, client: Any):
        """Register a model client."""
        self._model_clients[model_id] = client

    def create_chain(
        self,
        name: str,
        models: List[str],
        max_retries: int = 2,
        timeout: float = 30.0,
    ) -> FallbackChain:
        """Create a fallback chain."""
        chain = FallbackChain(
            id=name,
            name=name,
            models=models,
            max_retries_per_model=max_retries,
            timeout_seconds=timeout,
        )
        self._chains[name] = chain
        return chain

    def get_chain(self, name: str) -> Optional[FallbackChain]:
        """Get a fallback chain by name."""
        return self._chains.get(name)

    async def execute_with_fallback(
        self,
        chain_name: str,
        request_fn: Callable,
        **request_kwargs,
    ) -> FallbackResult:
        """
        Execute a request with fallback.

        Args:
            chain_name: Name of the fallback chain
            request_fn: Async function that takes model_id and **kwargs
            **request_kwargs: Arguments to pass to request function

        Returns:
            FallbackResult with outcome
        """
        chain = self._chains.get(chain_name)
        if not chain or not chain.enabled:
            chain = self._chains.get("default")

        if not chain:
            return FallbackResult(error="No fallback chain available")

        result = FallbackResult()
        start_time = datetime.utcnow()

        for model_id in chain.models:
            # Skip if circuit is open
            if self._circuit_breaker.is_open(model_id):
                result.fallback_reasons[model_id] = "circuit_open"
                continue

            result.models_tried.append(model_id)

            # Try with retries
            for attempt in range(chain.max_retries_per_model):
                result.total_attempts += 1

                try:
                    attempt_start = datetime.utcnow()

                    # Execute request
                    response = await asyncio.wait_for(
                        request_fn(model_id=model_id, **request_kwargs),
                        timeout=chain.timeout_seconds
                    )

                    attempt_end = datetime.utcnow()
                    latency = (attempt_end - attempt_start).total_seconds() * 1000

                    # Success
                    result.success = True
                    result.model_used = model_id
                    result.result = response
                    result.total_latency_ms = (datetime.utcnow() - start_time).total_seconds() * 1000

                    self._circuit_breaker.record_success(model_id)

                    logger.info(f"Request succeeded with {model_id} (attempt {attempt + 1})")
                    self._fallback_history.append(result)

                    return result

                except asyncio.TimeoutError:
                    result.fallback_reasons[model_id] = FallbackReason.TIMEOUT.value
                    self._circuit_breaker.record_failure(model_id)
                    logger.warning(f"Timeout for {model_id} (attempt {attempt + 1})")

                except Exception as e:
                    error_str = str(e)

                    if "rate_limit" in error_str.lower():
                        result.fallback_reasons[model_id] = FallbackReason.RATE_LIMIT.value
                    elif "unavailable" in error_str.lower():
                        result.fallback_reasons[model_id] = FallbackReason.UNAVAILABLE.value
                    else:
                        result.fallback_reasons[model_id] = FallbackReason.ERROR.value

                    self._circuit_breaker.record_failure(model_id)
                    logger.warning(f"Error for {model_id} (attempt {attempt + 1}): {e}")

                # Retry delay
                if attempt < chain.max_retries_per_model - 1:
                    delay = chain.retry_delays.get(model_id, 1.0) * (attempt + 1)
                    await asyncio.sleep(delay)

        # All models failed
        result.success = False
        result.error = f"All {len(chain.models)} models failed"
        result.total_latency_ms = (datetime.utcnow() - start_time).total_seconds() * 1000

        self._fallback_history.append(result)
        logger.error(f"Fallback exhausted: {result.fallback_reasons}")

        return result

    async def execute_parallel_fallback(
        self,
        chain_name: str,
        request_fn: Callable,
        **request_kwargs,
    ) -> FallbackResult:
        """
        Execute request on multiple models in parallel, use first success.

        More expensive but faster fallback.
        """
        chain = self._chains.get(chain_name)
        if not chain:
            return FallbackResult(error="Chain not found")

        result = FallbackResult()
        start_time = datetime.utcnow()

        # Filter out models with open circuits
        available_models = [
            m for m in chain.models
            if not self._circuit_breaker.is_open(m)
        ]

        if not available_models:
            return FallbackResult(error="No available models")

        # Create tasks for all models
        async def try_model(model_id: str):
            try:
                response = await asyncio.wait_for(
                    request_fn(model_id=model_id, **request_kwargs),
                    timeout=chain.timeout_seconds
                )
                return model_id, response, None
            except Exception as e:
                return model_id, None, str(e)

        tasks = [try_model(m) for m in available_models]
        result.models_tried = available_models

        # Wait for first success or all failures
        pending = set(asyncio.create_task(t) for t in tasks)

        while pending:
            done, pending = await asyncio.wait(
                pending,
                return_when=asyncio.FIRST_COMPLETED
            )

            for task in done:
                model_id, response, error = task.result()

                if response is not None:
                    # Success - cancel remaining tasks
                    for p in pending:
                        p.cancel()

                    result.success = True
                    result.model_used = model_id
                    result.result = response
                    result.total_latency_ms = (datetime.utcnow() - start_time).total_seconds() * 1000

                    self._circuit_breaker.record_success(model_id)
                    return result
                else:
                    result.fallback_reasons[model_id] = error or "Unknown error"
                    self._circuit_breaker.record_failure(model_id)

        # All failed
        result.success = False
        result.error = "All parallel requests failed"
        result.total_latency_ms = (datetime.utcnow() - start_time).total_seconds() * 1000

        return result

    def get_fallback_stats(self) -> Dict[str, Any]:
        """Get fallback statistics."""
        if not self._fallback_history:
            return {"total_requests": 0}

        total = len(self._fallback_history)
        successful = sum(1 for r in self._fallback_history if r.success)
        used_fallback = sum(1 for r in self._fallback_history if len(r.models_tried) > 1)

        by_reason = {}
        for result in self._fallback_history:
            for model, reason in result.fallback_reasons.items():
                by_reason[reason] = by_reason.get(reason, 0) + 1

        return {
            "total_requests": total,
            "successful": successful,
            "success_rate": successful / total,
            "used_fallback": used_fallback,
            "fallback_rate": used_fallback / total,
            "by_reason": by_reason,
            "circuit_breaker": self._circuit_breaker.get_status(),
        }

    def reset_circuit(self, model_id: str):
        """Reset circuit breaker for a model."""
        self._circuit_breaker.record_success(model_id)
        logger.info(f"Circuit reset for {model_id}")
