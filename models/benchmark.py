"""
Model Benchmarking
Owner: Dev (Coder Agent)

Performance benchmarking for AI models.
"""

import asyncio
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional
import uuid
import statistics

from .registry import ModelRegistry, ModelInfo, ModelCapability

logger = logging.getLogger(__name__)


@dataclass
class BenchmarkResult:
    """Result of a single benchmark run."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    model_id: str = ""
    benchmark_name: str = ""

    # Timing
    latency_ms: float = 0.0
    time_to_first_token_ms: float = 0.0
    tokens_per_second: float = 0.0

    # Token usage
    input_tokens: int = 0
    output_tokens: int = 0

    # Quality
    quality_score: float = 0.0  # 0-100
    accuracy: float = 0.0  # For tasks with ground truth

    # Status
    success: bool = True
    error: Optional[str] = None

    # Metadata
    timestamp: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "model_id": self.model_id,
            "benchmark_name": self.benchmark_name,
            "latency_ms": self.latency_ms,
            "time_to_first_token_ms": self.time_to_first_token_ms,
            "tokens_per_second": self.tokens_per_second,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "quality_score": self.quality_score,
            "accuracy": self.accuracy,
            "success": self.success,
            "error": self.error,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class BenchmarkTask:
    """A single benchmark task."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    category: str = ""  # e.g., "reasoning", "coding", "summarization"

    # Input
    prompt: str = ""
    system_prompt: str = ""

    # Expected output (for accuracy measurement)
    expected_output: Optional[str] = None
    expected_patterns: List[str] = field(default_factory=list)

    # Evaluation
    evaluator: Optional[Callable] = None  # Custom evaluation function

    # Metadata
    difficulty: str = "medium"  # easy, medium, hard
    tags: List[str] = field(default_factory=list)


class BenchmarkSuite:
    """Collection of benchmark tasks."""

    def __init__(self, name: str, description: str = ""):
        self.name = name
        self.description = description
        self.tasks: List[BenchmarkTask] = []

    def add_task(self, task: BenchmarkTask):
        """Add a task to the suite."""
        self.tasks.append(task)

    @classmethod
    def create_standard_suite(cls) -> "BenchmarkSuite":
        """Create a standard benchmark suite."""
        suite = cls("standard", "Standard benchmark suite")

        # Reasoning tasks
        suite.add_task(BenchmarkTask(
            name="simple_math",
            category="reasoning",
            prompt="What is 15 * 23 + 47? Show your work.",
            expected_patterns=["392"],
            difficulty="easy",
        ))

        suite.add_task(BenchmarkTask(
            name="logical_deduction",
            category="reasoning",
            prompt="If all roses are flowers and some flowers fade quickly, can we conclude that some roses fade quickly? Explain.",
            difficulty="medium",
        ))

        # Coding tasks
        suite.add_task(BenchmarkTask(
            name="simple_function",
            category="coding",
            prompt="Write a Python function that checks if a number is prime.",
            expected_patterns=["def", "prime", "return"],
            difficulty="easy",
        ))

        suite.add_task(BenchmarkTask(
            name="algorithm",
            category="coding",
            prompt="Implement a binary search algorithm in Python. Include docstring and type hints.",
            expected_patterns=["def", "binary", "mid", "return"],
            difficulty="medium",
        ))

        # Summarization tasks
        suite.add_task(BenchmarkTask(
            name="text_summary",
            category="summarization",
            prompt="Summarize the following in 2-3 sentences: Machine learning is a subset of artificial intelligence that enables systems to learn and improve from experience without being explicitly programmed. It focuses on developing algorithms that can access data and use it to learn for themselves. The process begins with observations or data, such as examples, direct experience, or instruction, to look for patterns in data and make better decisions in the future.",
            difficulty="easy",
        ))

        # Analysis tasks
        suite.add_task(BenchmarkTask(
            name="data_analysis",
            category="analysis",
            prompt="Given the following sales data: Q1: $100k, Q2: $150k, Q3: $120k, Q4: $180k. Identify trends and provide insights.",
            difficulty="medium",
        ))

        return suite


class ModelBenchmark:
    """
    Benchmarks AI model performance.

    Features:
    - Run standardized benchmarks
    - Measure latency and throughput
    - Evaluate quality and accuracy
    - Compare models
    """

    def __init__(self, registry: ModelRegistry = None):
        self.registry = registry or ModelRegistry()
        self._results: Dict[str, List[BenchmarkResult]] = {}  # model_id -> results
        self._model_clients: Dict[str, Any] = {}  # model_id -> client

    def register_client(self, model_id: str, client: Any):
        """Register an LLM client for benchmarking."""
        self._model_clients[model_id] = client

    async def run_benchmark(
        self,
        model_id: str,
        suite: BenchmarkSuite,
        runs_per_task: int = 3,
    ) -> Dict[str, Any]:
        """
        Run a benchmark suite against a model.

        Args:
            model_id: Model to benchmark
            suite: Benchmark suite to run
            runs_per_task: Number of runs per task

        Returns:
            Benchmark results summary
        """
        model = self.registry.get(model_id)
        if not model:
            raise ValueError(f"Model not found: {model_id}")

        client = self._model_clients.get(model_id)
        if not client:
            raise ValueError(f"No client registered for model: {model_id}")

        logger.info(f"Running benchmark suite '{suite.name}' on {model_id}")

        all_results = []

        for task in suite.tasks:
            task_results = []

            for run in range(runs_per_task):
                result = await self._run_single_task(
                    model_id, model, client, task
                )
                task_results.append(result)
                all_results.append(result)

            logger.debug(
                f"Task '{task.name}': avg latency {statistics.mean([r.latency_ms for r in task_results]):.0f}ms"
            )

        # Store results
        if model_id not in self._results:
            self._results[model_id] = []
        self._results[model_id].extend(all_results)

        # Aggregate results
        return self._aggregate_results(model_id, suite.name, all_results)

    async def _run_single_task(
        self,
        model_id: str,
        model: ModelInfo,
        client: Any,
        task: BenchmarkTask,
    ) -> BenchmarkResult:
        """Run a single benchmark task."""
        result = BenchmarkResult(
            model_id=model_id,
            benchmark_name=task.name,
        )

        try:
            start_time = time.perf_counter()

            # Call the model
            if asyncio.iscoroutinefunction(client.complete):
                response = await client.complete(
                    prompt=task.prompt,
                    system=task.system_prompt,
                    model=model_id,
                )
            else:
                response = client.complete(
                    prompt=task.prompt,
                    system=task.system_prompt,
                    model=model_id,
                )

            end_time = time.perf_counter()

            # Record metrics
            result.latency_ms = (end_time - start_time) * 1000
            result.input_tokens = response.get("usage", {}).get("input_tokens", 0)
            result.output_tokens = response.get("usage", {}).get("output_tokens", 0)

            if result.output_tokens > 0 and result.latency_ms > 0:
                result.tokens_per_second = (
                    result.output_tokens / (result.latency_ms / 1000)
                )

            # Evaluate quality
            output = response.get("content", "")
            result.quality_score = self._evaluate_quality(task, output)

            # Check accuracy if patterns expected
            if task.expected_patterns:
                matches = sum(
                    1 for pattern in task.expected_patterns
                    if pattern.lower() in output.lower()
                )
                result.accuracy = matches / len(task.expected_patterns) * 100

            result.success = True

        except Exception as e:
            result.success = False
            result.error = str(e)
            logger.error(f"Benchmark error: {e}")

        return result

    def _evaluate_quality(self, task: BenchmarkTask, output: str) -> float:
        """Evaluate output quality."""
        if task.evaluator:
            return task.evaluator(output)

        # Basic quality heuristics
        score = 50.0  # Base score

        # Length check
        if len(output) > 50:
            score += 10
        if len(output) > 200:
            score += 10

        # Structure check
        if any(c in output for c in ["\n", "- ", "1. ", "* "]):
            score += 10

        # Code check for coding tasks
        if task.category == "coding":
            if "def " in output or "function " in output:
                score += 10
            if "return" in output:
                score += 10

        return min(100, score)

    def _aggregate_results(
        self,
        model_id: str,
        suite_name: str,
        results: List[BenchmarkResult],
    ) -> Dict[str, Any]:
        """Aggregate benchmark results."""
        successful = [r for r in results if r.success]

        if not successful:
            return {
                "model_id": model_id,
                "suite": suite_name,
                "success": False,
                "error": "All tasks failed",
            }

        latencies = [r.latency_ms for r in successful]
        throughputs = [r.tokens_per_second for r in successful if r.tokens_per_second > 0]
        quality_scores = [r.quality_score for r in successful]
        accuracies = [r.accuracy for r in successful if r.accuracy > 0]

        return {
            "model_id": model_id,
            "suite": suite_name,
            "success": True,
            "total_tasks": len(results),
            "successful_tasks": len(successful),
            "failed_tasks": len(results) - len(successful),
            "latency": {
                "mean_ms": statistics.mean(latencies),
                "median_ms": statistics.median(latencies),
                "p95_ms": self._percentile(latencies, 95),
                "min_ms": min(latencies),
                "max_ms": max(latencies),
            },
            "throughput": {
                "mean_tokens_per_sec": statistics.mean(throughputs) if throughputs else 0,
            },
            "quality": {
                "mean_score": statistics.mean(quality_scores),
                "min_score": min(quality_scores),
                "max_score": max(quality_scores),
            },
            "accuracy": {
                "mean": statistics.mean(accuracies) if accuracies else None,
            },
            "timestamp": datetime.utcnow().isoformat(),
        }

    def _percentile(self, data: List[float], percentile: int) -> float:
        """Calculate percentile."""
        if not data:
            return 0
        sorted_data = sorted(data)
        index = int(len(sorted_data) * percentile / 100)
        return sorted_data[min(index, len(sorted_data) - 1)]

    async def compare_models(
        self,
        model_ids: List[str],
        suite: BenchmarkSuite,
    ) -> Dict[str, Any]:
        """Compare multiple models on the same benchmark."""
        results = {}

        for model_id in model_ids:
            try:
                results[model_id] = await self.run_benchmark(model_id, suite)
            except Exception as e:
                results[model_id] = {"error": str(e)}

        # Rank models
        rankings = self._rank_models(results)

        return {
            "models_compared": model_ids,
            "suite": suite.name,
            "results": results,
            "rankings": rankings,
        }

    def _rank_models(
        self,
        results: Dict[str, Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Rank models based on benchmark results."""
        scorable = {
            k: v for k, v in results.items()
            if v.get("success") and "quality" in v
        }

        if not scorable:
            return {}

        # Calculate composite scores
        scores = {}
        for model_id, result in scorable.items():
            quality = result["quality"]["mean_score"]
            latency = result["latency"]["mean_ms"]

            # Higher quality is better, lower latency is better
            # Normalize latency: 100ms = 100, 1000ms = 10, 10000ms = 1
            latency_score = 100 / (latency / 100) if latency > 0 else 0

            # Composite score (weight quality higher)
            scores[model_id] = quality * 0.7 + latency_score * 0.3

        # Sort by score
        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)

        return {
            "by_overall": [m[0] for m in ranked],
            "by_quality": sorted(
                scorable.keys(),
                key=lambda m: scorable[m]["quality"]["mean_score"],
                reverse=True
            ),
            "by_latency": sorted(
                scorable.keys(),
                key=lambda m: scorable[m]["latency"]["mean_ms"]
            ),
            "scores": scores,
        }

    def get_model_results(
        self,
        model_id: str,
        limit: int = 100,
    ) -> List[BenchmarkResult]:
        """Get benchmark results for a model."""
        results = self._results.get(model_id, [])
        return results[-limit:]
