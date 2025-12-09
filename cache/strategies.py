"""
Cache Strategies

Eviction and replacement strategies for cache management.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Generic, TypeVar
from datetime import datetime, timedelta
from collections import OrderedDict
import heapq
import threading
import time

K = TypeVar('K')
V = TypeVar('V')


@dataclass
class CacheEntry(Generic[V]):
    """An entry in the cache."""
    key: str
    value: V
    created_at: datetime = field(default_factory=datetime.now)
    accessed_at: datetime = field(default_factory=datetime.now)
    expires_at: Optional[datetime] = None

    # Stats
    access_count: int = 0
    size_bytes: int = 0

    # Metadata
    tags: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)

    def is_expired(self) -> bool:
        if self.expires_at is None:
            return False
        return datetime.now() > self.expires_at

    def touch(self) -> None:
        self.accessed_at = datetime.now()
        self.access_count += 1


class CacheStrategy(ABC):
    """Base class for cache eviction strategies."""

    def __init__(self, max_size: int = 1000, max_memory_mb: float = 100.0):
        self.max_size = max_size
        self.max_memory_bytes = int(max_memory_mb * 1024 * 1024)
        self._lock = threading.RLock()

    @abstractmethod
    def get(self, key: str) -> Optional[CacheEntry]:
        """Get an entry from the cache."""
        pass

    @abstractmethod
    def put(self, entry: CacheEntry) -> None:
        """Put an entry into the cache."""
        pass

    @abstractmethod
    def remove(self, key: str) -> bool:
        """Remove an entry from the cache."""
        pass

    @abstractmethod
    def evict(self) -> Optional[str]:
        """Evict an entry based on strategy. Returns evicted key."""
        pass

    @abstractmethod
    def clear(self) -> None:
        """Clear all entries."""
        pass

    @abstractmethod
    def size(self) -> int:
        """Get number of entries."""
        pass

    @abstractmethod
    def memory_usage(self) -> int:
        """Get memory usage in bytes."""
        pass

    def needs_eviction(self) -> bool:
        """Check if eviction is needed."""
        return self.size() >= self.max_size or self.memory_usage() >= self.max_memory_bytes


class LRUStrategy(CacheStrategy):
    """
    Least Recently Used eviction strategy.

    Evicts entries that haven't been accessed for the longest time.
    """

    def __init__(self, max_size: int = 1000, max_memory_mb: float = 100.0):
        super().__init__(max_size, max_memory_mb)
        self._cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self._memory_used = 0

    def get(self, key: str) -> Optional[CacheEntry]:
        with self._lock:
            if key not in self._cache:
                return None

            # Move to end (most recently used)
            self._cache.move_to_end(key)
            entry = self._cache[key]
            entry.touch()
            return entry

    def put(self, entry: CacheEntry) -> None:
        with self._lock:
            # Remove existing entry if present
            if entry.key in self._cache:
                old_entry = self._cache[entry.key]
                self._memory_used -= old_entry.size_bytes
                del self._cache[entry.key]

            # Evict if necessary
            while self.needs_eviction():
                self.evict()

            # Add new entry
            self._cache[entry.key] = entry
            self._memory_used += entry.size_bytes

    def remove(self, key: str) -> bool:
        with self._lock:
            if key in self._cache:
                entry = self._cache[key]
                self._memory_used -= entry.size_bytes
                del self._cache[key]
                return True
            return False

    def evict(self) -> Optional[str]:
        with self._lock:
            if not self._cache:
                return None

            # Remove oldest (first) item
            key, entry = self._cache.popitem(last=False)
            self._memory_used -= entry.size_bytes
            return key

    def clear(self) -> None:
        with self._lock:
            self._cache.clear()
            self._memory_used = 0

    def size(self) -> int:
        return len(self._cache)

    def memory_usage(self) -> int:
        return self._memory_used


class LFUStrategy(CacheStrategy):
    """
    Least Frequently Used eviction strategy.

    Evicts entries with the lowest access count.
    """

    def __init__(self, max_size: int = 1000, max_memory_mb: float = 100.0):
        super().__init__(max_size, max_memory_mb)
        self._cache: Dict[str, CacheEntry] = {}
        self._freq_map: Dict[str, int] = {}  # key -> frequency
        self._memory_used = 0

    def get(self, key: str) -> Optional[CacheEntry]:
        with self._lock:
            if key not in self._cache:
                return None

            entry = self._cache[key]
            entry.touch()
            self._freq_map[key] = entry.access_count
            return entry

    def put(self, entry: CacheEntry) -> None:
        with self._lock:
            # Remove existing entry if present
            if entry.key in self._cache:
                old_entry = self._cache[entry.key]
                self._memory_used -= old_entry.size_bytes
                del self._cache[entry.key]

            # Evict if necessary
            while self.needs_eviction():
                self.evict()

            # Add new entry
            self._cache[entry.key] = entry
            self._freq_map[entry.key] = entry.access_count
            self._memory_used += entry.size_bytes

    def remove(self, key: str) -> bool:
        with self._lock:
            if key in self._cache:
                entry = self._cache[key]
                self._memory_used -= entry.size_bytes
                del self._cache[key]
                del self._freq_map[key]
                return True
            return False

    def evict(self) -> Optional[str]:
        with self._lock:
            if not self._cache:
                return None

            # Find key with minimum frequency
            min_key = min(self._freq_map, key=self._freq_map.get)
            entry = self._cache[min_key]

            self._memory_used -= entry.size_bytes
            del self._cache[min_key]
            del self._freq_map[min_key]

            return min_key

    def clear(self) -> None:
        with self._lock:
            self._cache.clear()
            self._freq_map.clear()
            self._memory_used = 0

    def size(self) -> int:
        return len(self._cache)

    def memory_usage(self) -> int:
        return self._memory_used


class TTLStrategy(CacheStrategy):
    """
    Time-To-Live based eviction strategy.

    Entries expire after a configurable time period.
    """

    def __init__(
        self,
        max_size: int = 1000,
        max_memory_mb: float = 100.0,
        default_ttl_seconds: int = 300
    ):
        super().__init__(max_size, max_memory_mb)
        self.default_ttl = timedelta(seconds=default_ttl_seconds)
        self._cache: Dict[str, CacheEntry] = {}
        self._expiry_heap: List[tuple] = []  # (expiry_time, key)
        self._memory_used = 0

    def get(self, key: str) -> Optional[CacheEntry]:
        with self._lock:
            self._cleanup_expired()

            if key not in self._cache:
                return None

            entry = self._cache[key]
            if entry.is_expired():
                self.remove(key)
                return None

            entry.touch()
            return entry

    def put(self, entry: CacheEntry) -> None:
        with self._lock:
            self._cleanup_expired()

            # Set expiry if not set
            if entry.expires_at is None:
                entry.expires_at = datetime.now() + self.default_ttl

            # Remove existing entry if present
            if entry.key in self._cache:
                old_entry = self._cache[entry.key]
                self._memory_used -= old_entry.size_bytes

            # Evict if necessary
            while self.needs_eviction():
                self.evict()

            # Add new entry
            self._cache[entry.key] = entry
            self._memory_used += entry.size_bytes

            # Add to expiry heap
            heapq.heappush(self._expiry_heap, (entry.expires_at, entry.key))

    def remove(self, key: str) -> bool:
        with self._lock:
            if key in self._cache:
                entry = self._cache[key]
                self._memory_used -= entry.size_bytes
                del self._cache[key]
                return True
            return False

    def evict(self) -> Optional[str]:
        with self._lock:
            # First try to evict expired entries
            self._cleanup_expired()

            if not self._cache:
                return None

            # If still need eviction, remove entry expiring soonest
            while self._expiry_heap:
                _, key = heapq.heappop(self._expiry_heap)
                if key in self._cache:
                    entry = self._cache[key]
                    self._memory_used -= entry.size_bytes
                    del self._cache[key]
                    return key

            return None

    def _cleanup_expired(self) -> None:
        """Remove all expired entries."""
        now = datetime.now()

        while self._expiry_heap:
            expiry, key = self._expiry_heap[0]

            if expiry > now:
                break

            heapq.heappop(self._expiry_heap)

            if key in self._cache:
                entry = self._cache[key]
                self._memory_used -= entry.size_bytes
                del self._cache[key]

    def clear(self) -> None:
        with self._lock:
            self._cache.clear()
            self._expiry_heap.clear()
            self._memory_used = 0

    def size(self) -> int:
        return len(self._cache)

    def memory_usage(self) -> int:
        return self._memory_used


class AdaptiveStrategy(CacheStrategy):
    """
    Adaptive eviction strategy that combines LRU and LFU.

    Dynamically adjusts between recency and frequency based on
    access patterns to optimize hit rate.
    """

    def __init__(
        self,
        max_size: int = 1000,
        max_memory_mb: float = 100.0,
        recency_weight: float = 0.5
    ):
        super().__init__(max_size, max_memory_mb)
        self.recency_weight = recency_weight
        self._cache: Dict[str, CacheEntry] = {}
        self._memory_used = 0

        # Stats for adaptation
        self._recent_hits = 0
        self._frequent_hits = 0
        self._window_size = 1000
        self._access_count = 0

    def get(self, key: str) -> Optional[CacheEntry]:
        with self._lock:
            if key not in self._cache:
                return None

            entry = self._cache[key]
            entry.touch()
            self._access_count += 1

            # Track which type of access led to hit
            self._update_adaptation_stats(entry)

            return entry

    def put(self, entry: CacheEntry) -> None:
        with self._lock:
            # Remove existing entry if present
            if entry.key in self._cache:
                old_entry = self._cache[entry.key]
                self._memory_used -= old_entry.size_bytes

            # Evict if necessary
            while self.needs_eviction():
                self.evict()

            # Add new entry
            self._cache[entry.key] = entry
            self._memory_used += entry.size_bytes

    def remove(self, key: str) -> bool:
        with self._lock:
            if key in self._cache:
                entry = self._cache[key]
                self._memory_used -= entry.size_bytes
                del self._cache[key]
                return True
            return False

    def evict(self) -> Optional[str]:
        with self._lock:
            if not self._cache:
                return None

            # Calculate combined score for each entry
            now = datetime.now()
            scores = {}

            for key, entry in self._cache.items():
                # Recency score (higher = more recent)
                age_seconds = (now - entry.accessed_at).total_seconds()
                recency_score = 1.0 / (1.0 + age_seconds)

                # Frequency score (higher = more frequent)
                freq_score = entry.access_count / max(1, self._access_count)

                # Combined score with adaptive weights
                weight = self._get_adaptive_weight()
                scores[key] = weight * recency_score + (1 - weight) * freq_score

            # Evict entry with lowest score
            evict_key = min(scores, key=scores.get)
            entry = self._cache[evict_key]
            self._memory_used -= entry.size_bytes
            del self._cache[evict_key]

            return evict_key

    def _update_adaptation_stats(self, entry: CacheEntry) -> None:
        """Update stats for adaptive weight calculation."""
        now = datetime.now()
        age_seconds = (now - entry.accessed_at).total_seconds()

        # Consider recent if accessed in last 60 seconds
        if age_seconds < 60:
            self._recent_hits += 1

        # Consider frequent if above median access count
        median_count = self._get_median_access_count()
        if entry.access_count > median_count:
            self._frequent_hits += 1

        # Reset window periodically
        if self._access_count >= self._window_size:
            self._recent_hits //= 2
            self._frequent_hits //= 2
            self._access_count = 0

    def _get_adaptive_weight(self) -> float:
        """Get adaptive weight favoring recency or frequency."""
        total_hits = self._recent_hits + self._frequent_hits
        if total_hits == 0:
            return self.recency_weight

        # Favor whichever pattern leads to more hits
        recent_ratio = self._recent_hits / total_hits
        return 0.3 + 0.4 * recent_ratio  # Range: 0.3 to 0.7

    def _get_median_access_count(self) -> int:
        """Get median access count of cached entries."""
        if not self._cache:
            return 0

        counts = sorted(e.access_count for e in self._cache.values())
        mid = len(counts) // 2
        return counts[mid]

    def clear(self) -> None:
        with self._lock:
            self._cache.clear()
            self._memory_used = 0
            self._recent_hits = 0
            self._frequent_hits = 0
            self._access_count = 0

    def size(self) -> int:
        return len(self._cache)

    def memory_usage(self) -> int:
        return self._memory_used

    def get_stats(self) -> Dict[str, Any]:
        """Get adaptation statistics."""
        return {
            "recency_hits": self._recent_hits,
            "frequency_hits": self._frequent_hits,
            "adaptive_weight": self._get_adaptive_weight(),
            "cache_size": self.size(),
            "memory_usage_bytes": self.memory_usage(),
        }
