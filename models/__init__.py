"""
AI Model Management
Owner: Dev (Coder Agent)

Intelligent model selection, benchmarking, and cost optimization.
"""

from .registry import ModelRegistry, ModelInfo, ModelCapability
from .benchmark import ModelBenchmark, BenchmarkResult, BenchmarkSuite
from .router import ModelRouter, RoutingStrategy, RoutingDecision
from .cost import CostOptimizer, CostEstimate, UsageMetrics
from .fallback import FallbackManager, FallbackChain, FallbackResult

__all__ = [
    # Registry
    "ModelRegistry",
    "ModelInfo",
    "ModelCapability",
    # Benchmark
    "ModelBenchmark",
    "BenchmarkResult",
    "BenchmarkSuite",
    # Router
    "ModelRouter",
    "RoutingStrategy",
    "RoutingDecision",
    # Cost
    "CostOptimizer",
    "CostEstimate",
    "UsageMetrics",
    # Fallback
    "FallbackManager",
    "FallbackChain",
    "FallbackResult",
]
