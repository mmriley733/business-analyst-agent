"""
Intelligent Caching System

Multi-tier caching with invalidation strategies and predictive pre-fetching.
"""

from .strategies import (
    CacheStrategy,
    LRUStrategy,
    LFUStrategy,
    TTLStrategy,
    AdaptiveStrategy,
)

from .multilevel import (
    CacheLevel,
    MemoryCache,
    RedisCache,
    DiskCache,
    MultiLevelCache,
)

from .invalidation import (
    InvalidationStrategy,
    TimeBasedInvalidation,
    EventBasedInvalidation,
    DependencyInvalidation,
    InvalidationManager,
)

from .prefetch import (
    PrefetchStrategy,
    AccessPatternAnalyzer,
    PredictivePrefetcher,
    PrefetchScheduler,
)

__all__ = [
    # Strategies
    "CacheStrategy",
    "LRUStrategy",
    "LFUStrategy",
    "TTLStrategy",
    "AdaptiveStrategy",
    # Multi-level
    "CacheLevel",
    "MemoryCache",
    "RedisCache",
    "DiskCache",
    "MultiLevelCache",
    # Invalidation
    "InvalidationStrategy",
    "TimeBasedInvalidation",
    "EventBasedInvalidation",
    "DependencyInvalidation",
    "InvalidationManager",
    # Prefetch
    "PrefetchStrategy",
    "AccessPatternAnalyzer",
    "PredictivePrefetcher",
    "PrefetchScheduler",
]
