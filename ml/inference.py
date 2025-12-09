"""
Inference Service

Model serving and inference pipelines.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime
from enum import Enum
import asyncio
import uuid
import time


class InferenceStatus(Enum):
    """Status of an inference request."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"


@dataclass
class InferenceRequest:
    """A request for model inference."""
    id: str
    model_id: str
    model_version: str
    inputs: Dict[str, Any]

    # Options
    timeout_seconds: float = 30.0
    priority: int = 5

    # Metadata
    created_at: datetime = field(default_factory=datetime.now)
    tenant_id: Optional[str] = None
    user_id: Optional[str] = None

    # Tracking
    status: InferenceStatus = InferenceStatus.PENDING
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "model_id": self.model_id,
            "model_version": self.model_version,
            "inputs": self.inputs,
            "timeout_seconds": self.timeout_seconds,
            "priority": self.priority,
            "created_at": self.created_at.isoformat(),
            "status": self.status.value,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }


@dataclass
class InferenceResponse:
    """Response from model inference."""
    request_id: str
    model_id: str
    model_version: str

    # Results
    outputs: Dict[str, Any] = field(default_factory=dict)
    predictions: List[Any] = field(default_factory=list)
    probabilities: Optional[List[float]] = None

    # Performance
    latency_ms: float = 0.0
    preprocessing_ms: float = 0.0
    inference_ms: float = 0.0
    postprocessing_ms: float = 0.0

    # Status
    success: bool = True
    error: Optional[str] = None

    # Metadata
    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "request_id": self.request_id,
            "model_id": self.model_id,
            "model_version": self.model_version,
            "outputs": self.outputs,
            "predictions": self.predictions,
            "probabilities": self.probabilities,
            "latency_ms": self.latency_ms,
            "preprocessing_ms": self.preprocessing_ms,
            "inference_ms": self.inference_ms,
            "postprocessing_ms": self.postprocessing_ms,
            "success": self.success,
            "error": self.error,
            "created_at": self.created_at.isoformat(),
        }


@dataclass
class ModelEndpoint:
    """A deployed model endpoint."""
    model_id: str
    model_version: str

    # Model artifacts
    model: Any = None  # Loaded model object
    preprocessor: Optional[Callable] = None
    postprocessor: Optional[Callable] = None

    # Configuration
    batch_size: int = 1
    max_batch_wait_ms: float = 50.0

    # Stats
    requests_total: int = 0
    requests_success: int = 0
    requests_failed: int = 0
    total_latency_ms: float = 0.0

    @property
    def avg_latency_ms(self) -> float:
        if self.requests_total == 0:
            return 0.0
        return self.total_latency_ms / self.requests_total


class InferenceService:
    """
    Model inference service.

    Features:
    - Model loading and caching
    - Request batching
    - Async inference
    - Performance monitoring
    """

    def __init__(self, model_registry=None, max_models: int = 10):
        self.registry = model_registry
        self.max_models = max_models

        self._endpoints: Dict[str, ModelEndpoint] = {}
        self._request_queue: asyncio.Queue = asyncio.Queue()
        self._results: Dict[str, InferenceResponse] = {}
        self._lock = asyncio.Lock()
        self._running = False

    async def load_model(
        self,
        model_id: str,
        version: str,
        preprocessor: Optional[Callable] = None,
        postprocessor: Optional[Callable] = None
    ) -> ModelEndpoint:
        """Load a model for inference."""
        endpoint_key = f"{model_id}:{version}"

        if endpoint_key in self._endpoints:
            return self._endpoints[endpoint_key]

        # Evict old models if at capacity
        if len(self._endpoints) >= self.max_models:
            await self._evict_least_used()

        # Load model artifact
        if self.registry:
            artifact = await self.registry.load_artifact(model_id, version)
            model = self._deserialize_model(artifact)
        else:
            model = None

        endpoint = ModelEndpoint(
            model_id=model_id,
            model_version=version,
            model=model,
            preprocessor=preprocessor,
            postprocessor=postprocessor
        )

        self._endpoints[endpoint_key] = endpoint
        return endpoint

    async def unload_model(self, model_id: str, version: str) -> bool:
        """Unload a model from memory."""
        endpoint_key = f"{model_id}:{version}"

        if endpoint_key in self._endpoints:
            del self._endpoints[endpoint_key]
            return True
        return False

    async def predict(
        self,
        model_id: str,
        version: str,
        inputs: Dict[str, Any],
        timeout_seconds: float = 30.0
    ) -> InferenceResponse:
        """Run inference on a model."""
        request = InferenceRequest(
            id=str(uuid.uuid4()),
            model_id=model_id,
            model_version=version,
            inputs=inputs,
            timeout_seconds=timeout_seconds
        )

        return await self._process_request(request)

    async def predict_batch(
        self,
        model_id: str,
        version: str,
        inputs_list: List[Dict[str, Any]],
        timeout_seconds: float = 60.0
    ) -> List[InferenceResponse]:
        """Run batch inference."""
        tasks = [
            self.predict(model_id, version, inputs, timeout_seconds)
            for inputs in inputs_list
        ]
        return await asyncio.gather(*tasks)

    async def _process_request(self, request: InferenceRequest) -> InferenceResponse:
        """Process an inference request."""
        start_time = time.time()

        endpoint_key = f"{request.model_id}:{request.model_version}"
        endpoint = self._endpoints.get(endpoint_key)

        if not endpoint:
            # Try to load model
            try:
                endpoint = await self.load_model(request.model_id, request.model_version)
            except Exception as e:
                return InferenceResponse(
                    request_id=request.id,
                    model_id=request.model_id,
                    model_version=request.model_version,
                    success=False,
                    error=f"Failed to load model: {e}"
                )

        try:
            request.status = InferenceStatus.PROCESSING
            request.started_at = datetime.now()

            # Preprocessing
            preprocess_start = time.time()
            if endpoint.preprocessor:
                processed_inputs = endpoint.preprocessor(request.inputs)
            else:
                processed_inputs = request.inputs
            preprocess_time = (time.time() - preprocess_start) * 1000

            # Inference
            inference_start = time.time()
            if endpoint.model:
                raw_output = await self._run_inference(endpoint.model, processed_inputs)
            else:
                # Mock inference for testing
                raw_output = {"prediction": 0.5}
            inference_time = (time.time() - inference_start) * 1000

            # Postprocessing
            postprocess_start = time.time()
            if endpoint.postprocessor:
                outputs = endpoint.postprocessor(raw_output)
            else:
                outputs = raw_output
            postprocess_time = (time.time() - postprocess_start) * 1000

            total_time = (time.time() - start_time) * 1000

            # Update stats
            endpoint.requests_total += 1
            endpoint.requests_success += 1
            endpoint.total_latency_ms += total_time

            request.status = InferenceStatus.COMPLETED
            request.completed_at = datetime.now()

            return InferenceResponse(
                request_id=request.id,
                model_id=request.model_id,
                model_version=request.model_version,
                outputs=outputs,
                predictions=outputs.get("predictions", []),
                probabilities=outputs.get("probabilities"),
                latency_ms=total_time,
                preprocessing_ms=preprocess_time,
                inference_ms=inference_time,
                postprocessing_ms=postprocess_time,
                success=True
            )

        except asyncio.TimeoutError:
            endpoint.requests_total += 1
            endpoint.requests_failed += 1
            request.status = InferenceStatus.TIMEOUT

            return InferenceResponse(
                request_id=request.id,
                model_id=request.model_id,
                model_version=request.model_version,
                success=False,
                error="Inference timeout"
            )

        except Exception as e:
            endpoint.requests_total += 1
            endpoint.requests_failed += 1
            request.status = InferenceStatus.FAILED

            return InferenceResponse(
                request_id=request.id,
                model_id=request.model_id,
                model_version=request.model_version,
                success=False,
                error=str(e)
            )

    async def _run_inference(self, model: Any, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Run inference on a model."""
        # In production, this would call the actual model
        # For now, we simulate inference
        await asyncio.sleep(0.01)  # Simulate inference time

        # Check for common model interfaces
        if hasattr(model, 'predict'):
            return {"predictions": model.predict(inputs)}
        elif hasattr(model, '__call__'):
            return {"predictions": model(inputs)}
        else:
            return {"predictions": [0.5]}

    def _deserialize_model(self, artifact: bytes) -> Any:
        """Deserialize a model artifact."""
        # In production, use pickle, joblib, or framework-specific loaders
        import pickle
        try:
            return pickle.loads(artifact)
        except Exception:
            return None

    async def _evict_least_used(self) -> None:
        """Evict the least used model."""
        if not self._endpoints:
            return

        # Find model with fewest requests
        least_used = min(
            self._endpoints.items(),
            key=lambda x: x[1].requests_total
        )

        del self._endpoints[least_used[0]]

    def get_stats(self) -> Dict[str, Any]:
        """Get service statistics."""
        return {
            "loaded_models": len(self._endpoints),
            "max_models": self.max_models,
            "endpoints": {
                key: {
                    "model_id": ep.model_id,
                    "version": ep.model_version,
                    "requests_total": ep.requests_total,
                    "requests_success": ep.requests_success,
                    "requests_failed": ep.requests_failed,
                    "avg_latency_ms": ep.avg_latency_ms,
                }
                for key, ep in self._endpoints.items()
            }
        }


class BatchInference:
    """
    Batch inference processor with dynamic batching.

    Collects requests and processes them in batches
    for improved throughput.
    """

    def __init__(
        self,
        inference_service: InferenceService,
        batch_size: int = 32,
        max_wait_ms: float = 100.0
    ):
        self.service = inference_service
        self.batch_size = batch_size
        self.max_wait_ms = max_wait_ms

        self._batches: Dict[str, List[InferenceRequest]] = {}
        self._batch_events: Dict[str, asyncio.Event] = {}
        self._results: Dict[str, InferenceResponse] = {}
        self._lock = asyncio.Lock()

    async def predict(
        self,
        model_id: str,
        version: str,
        inputs: Dict[str, Any]
    ) -> InferenceResponse:
        """Submit a request for batched inference."""
        request = InferenceRequest(
            id=str(uuid.uuid4()),
            model_id=model_id,
            model_version=version,
            inputs=inputs
        )

        batch_key = f"{model_id}:{version}"

        async with self._lock:
            if batch_key not in self._batches:
                self._batches[batch_key] = []
                self._batch_events[batch_key] = asyncio.Event()
                # Start batch timer
                asyncio.create_task(self._batch_timer(batch_key))

            self._batches[batch_key].append(request)

            # Check if batch is full
            if len(self._batches[batch_key]) >= self.batch_size:
                await self._process_batch(batch_key)

        # Wait for result
        while request.id not in self._results:
            await asyncio.sleep(0.001)

        return self._results.pop(request.id)

    async def _batch_timer(self, batch_key: str) -> None:
        """Timer to trigger batch processing."""
        await asyncio.sleep(self.max_wait_ms / 1000.0)

        async with self._lock:
            if batch_key in self._batches and self._batches[batch_key]:
                await self._process_batch(batch_key)

    async def _process_batch(self, batch_key: str) -> None:
        """Process a batch of requests."""
        if batch_key not in self._batches:
            return

        requests = self._batches.pop(batch_key)
        if batch_key in self._batch_events:
            del self._batch_events[batch_key]

        if not requests:
            return

        # Extract model info from first request
        model_id = requests[0].model_id
        version = requests[0].model_version

        # Combine inputs
        inputs_list = [r.inputs for r in requests]

        # Process batch
        responses = await self.service.predict_batch(model_id, version, inputs_list)

        # Store results
        for request, response in zip(requests, responses):
            self._results[request.id] = response


# Global inference service
inference_service = InferenceService()
