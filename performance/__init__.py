"""
Performance Optimization

Query optimization, connection pooling, async batching, and profiling.
"""

from .query_optimizer import (
    QueryOptimizer,
    QueryPlan,
    QueryAnalyzer,
    IndexAdvisor,
)

from .connection_pool import (
    ConnectionPool,
    PoolConfig,
    PooledConnection,
    ConnectionManager,
)

from .batch_processor import (
    BatchProcessor,
    BatchConfig,
    BatchResult,
    AsyncBatcher,
)

from .profiler import (
    Profiler,
    ProfileResult,
    PerformanceMonitor,
    HotspotDetector,
)

__all__ = [
    # Query Optimizer
    "QueryOptimizer",
    "QueryPlan",
    "QueryAnalyzer",
    "IndexAdvisor",
    # Connection Pool
    "ConnectionPool",
    "PoolConfig",
    "PooledConnection",
    "ConnectionManager",
    # Batch Processor
    "BatchProcessor",
    "BatchConfig",
    "BatchResult",
    "AsyncBatcher",
    # Profiler
    "Profiler",
    "ProfileResult",
    "PerformanceMonitor",
    "HotspotDetector",
]
