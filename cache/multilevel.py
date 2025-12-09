"""
Multi-Level Cache

Hierarchical caching with memory, Redis, and disk layers.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import hashlib
import json
import pickle
import os

from .strategies import CacheEntry, LRUStrategy, CacheStrategy


class CacheLevel(Enum):
    """Cache level hierarchy."""
    L1_MEMORY = "l1_memory"      # Fastest, smallest
    L2_REDIS = "l2_redis"         # Fast, shared
    L3_DISK = "l3_disk"           # Slow, largest


@dataclass
class CacheConfig:
    """Configuration for a cache level."""
    level: CacheLevel
    max_size: int = 1000
    max_memory_mb: float = 100.0
    default_ttl_seconds: int = 300
    enabled: bool = True

    # Level-specific settings
    redis_url: Optional[str] = None
    disk_path: Optional[str] = None
    compression_enabled: bool = False


@dataclass
class CacheStats:
    """Statistics for cache performance."""
    hits: int = 0
    misses: int = 0
    writes: int = 0
    evictions: int = 0
    errors: int = 0

    @property
    def hit_rate(self) -> float:
        total = self.hits + self.misses
        return self.hits / total if total > 0 else 0.0


class CacheLevelInterface(ABC):
    """Interface for cache level implementations."""

    def __init__(self, config: CacheConfig):
        self.config = config
        self.stats = CacheStats()
        self._enabled = config.enabled

    @abstractmethod
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        pass

    @abstractmethod
    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
        tags: Optional[List[str]] = None
    ) -> bool:
        """Set value in cache."""
        pass

    @abstractmethod
    async def delete(self, key: str) -> bool:
        """Delete value from cache."""
        pass

    @abstractmethod
    async def exists(self, key: str) -> bool:
        """Check if key exists."""
        pass

    @abstractmethod
    async def clear(self) -> None:
        """Clear all entries."""
        pass

    @abstractmethod
    async def get_by_tag(self, tag: str) -> List[str]:
        """Get keys by tag."""
        pass

    def is_enabled(self) -> bool:
        return self._enabled


class MemoryCache(CacheLevelInterface):
    """
    L1 Memory Cache.

    Fast in-memory cache using configurable eviction strategy.
    """

    def __init__(self, config: CacheConfig, strategy: Optional[CacheStrategy] = None):
        super().__init__(config)
        self.strategy = strategy or LRUStrategy(
            max_size=config.max_size,
            max_memory_mb=config.max_memory_mb
        )
        self._tag_index: Dict[str, set] = {}  # tag -> set of keys
        self._lock = asyncio.Lock()

    async def get(self, key: str) -> Optional[Any]:
        async with self._lock:
            entry = self.strategy.get(key)

            if entry is None:
                self.stats.misses += 1
                return None

            if entry.is_expired():
                self.strategy.remove(key)
                self.stats.misses += 1
                return None

            self.stats.hits += 1
            return entry.value

    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
        tags: Optional[List[str]] = None
    ) -> bool:
        async with self._lock:
            ttl_seconds = ttl or self.config.default_ttl_seconds
            expires_at = datetime.now() + timedelta(seconds=ttl_seconds)

            # Estimate size
            try:
                size_bytes = len(pickle.dumps(value))
            except Exception:
                size_bytes = 1024  # Default estimate

            entry = CacheEntry(
                key=key,
                value=value,
                expires_at=expires_at,
                size_bytes=size_bytes,
                tags=tags or []
            )

            self.strategy.put(entry)

            # Update tag index
            for tag in (tags or []):
                if tag not in self._tag_index:
                    self._tag_index[tag] = set()
                self._tag_index[tag].add(key)

            self.stats.writes += 1
            return True

    async def delete(self, key: str) -> bool:
        async with self._lock:
            # Remove from tag index
            entry = self.strategy.get(key)
            if entry:
                for tag in entry.tags:
                    if tag in self._tag_index:
                        self._tag_index[tag].discard(key)

            return self.strategy.remove(key)

    async def exists(self, key: str) -> bool:
        async with self._lock:
            entry = self.strategy.get(key)
            return entry is not None and not entry.is_expired()

    async def clear(self) -> None:
        async with self._lock:
            self.strategy.clear()
            self._tag_index.clear()

    async def get_by_tag(self, tag: str) -> List[str]:
        async with self._lock:
            return list(self._tag_index.get(tag, set()))


class RedisCache(CacheLevelInterface):
    """
    L2 Redis Cache.

    Distributed cache using Redis for shared caching across instances.
    """

    def __init__(self, config: CacheConfig, redis_client=None):
        super().__init__(config)
        self.redis = redis_client
        self._prefix = "cache:"
        self._tag_prefix = "cache:tag:"

    async def get(self, key: str) -> Optional[Any]:
        if not self.redis:
            self.stats.errors += 1
            return None

        try:
            data = await self.redis.get(f"{self._prefix}{key}")

            if data is None:
                self.stats.misses += 1
                return None

            self.stats.hits += 1
            return self._deserialize(data)

        except Exception:
            self.stats.errors += 1
            return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
        tags: Optional[List[str]] = None
    ) -> bool:
        if not self.redis:
            self.stats.errors += 1
            return False

        try:
            ttl_seconds = ttl or self.config.default_ttl_seconds
            data = self._serialize(value)

            await self.redis.setex(
                f"{self._prefix}{key}",
                ttl_seconds,
                data
            )

            # Update tag index
            for tag in (tags or []):
                await self.redis.sadd(f"{self._tag_prefix}{tag}", key)
                await self.redis.expire(f"{self._tag_prefix}{tag}", ttl_seconds)

            self.stats.writes += 1
            return True

        except Exception:
            self.stats.errors += 1
            return False

    async def delete(self, key: str) -> bool:
        if not self.redis:
            return False

        try:
            result = await self.redis.delete(f"{self._prefix}{key}")
            return result > 0
        except Exception:
            self.stats.errors += 1
            return False

    async def exists(self, key: str) -> bool:
        if not self.redis:
            return False

        try:
            return await self.redis.exists(f"{self._prefix}{key}") > 0
        except Exception:
            return False

    async def clear(self) -> None:
        if not self.redis:
            return

        try:
            # Use scan to find and delete keys with prefix
            cursor = 0
            while True:
                cursor, keys = await self.redis.scan(
                    cursor,
                    match=f"{self._prefix}*",
                    count=100
                )
                if keys:
                    await self.redis.delete(*keys)
                if cursor == 0:
                    break
        except Exception:
            self.stats.errors += 1

    async def get_by_tag(self, tag: str) -> List[str]:
        if not self.redis:
            return []

        try:
            members = await self.redis.smembers(f"{self._tag_prefix}{tag}")
            return [m.decode() if isinstance(m, bytes) else m for m in members]
        except Exception:
            return []

    def _serialize(self, value: Any) -> bytes:
        """Serialize value for Redis storage."""
        if self.config.compression_enabled:
            import zlib
            data = pickle.dumps(value)
            return zlib.compress(data)
        return pickle.dumps(value)

    def _deserialize(self, data: bytes) -> Any:
        """Deserialize value from Redis storage."""
        if self.config.compression_enabled:
            import zlib
            data = zlib.decompress(data)
        return pickle.loads(data)


class DiskCache(CacheLevelInterface):
    """
    L3 Disk Cache.

    Persistent cache using filesystem for large or long-lived data.
    """

    def __init__(self, config: CacheConfig):
        super().__init__(config)
        self._base_path = config.disk_path or "/tmp/cache"
        self._metadata: Dict[str, Dict] = {}  # key -> {expires_at, tags}
        self._tag_index: Dict[str, set] = {}
        self._lock = asyncio.Lock()

        # Ensure directory exists
        os.makedirs(self._base_path, exist_ok=True)

    def _get_file_path(self, key: str) -> str:
        """Get file path for cache key."""
        key_hash = hashlib.sha256(key.encode()).hexdigest()
        # Use first 2 chars as subdirectory
        subdir = key_hash[:2]
        dir_path = os.path.join(self._base_path, subdir)
        os.makedirs(dir_path, exist_ok=True)
        return os.path.join(dir_path, key_hash)

    async def get(self, key: str) -> Optional[Any]:
        async with self._lock:
            # Check metadata for expiry
            meta = self._metadata.get(key)
            if meta:
                expires_at = meta.get("expires_at")
                if expires_at and datetime.now() > expires_at:
                    await self.delete(key)
                    self.stats.misses += 1
                    return None

            file_path = self._get_file_path(key)

            if not os.path.exists(file_path):
                self.stats.misses += 1
                return None

            try:
                with open(file_path, "rb") as f:
                    data = f.read()

                if self.config.compression_enabled:
                    import zlib
                    data = zlib.decompress(data)

                self.stats.hits += 1
                return pickle.loads(data)

            except Exception:
                self.stats.errors += 1
                return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
        tags: Optional[List[str]] = None
    ) -> bool:
        async with self._lock:
            file_path = self._get_file_path(key)

            try:
                data = pickle.dumps(value)

                if self.config.compression_enabled:
                    import zlib
                    data = zlib.compress(data)

                with open(file_path, "wb") as f:
                    f.write(data)

                # Store metadata
                ttl_seconds = ttl or self.config.default_ttl_seconds
                expires_at = datetime.now() + timedelta(seconds=ttl_seconds)

                self._metadata[key] = {
                    "expires_at": expires_at,
                    "tags": tags or [],
                    "file_path": file_path,
                }

                # Update tag index
                for tag in (tags or []):
                    if tag not in self._tag_index:
                        self._tag_index[tag] = set()
                    self._tag_index[tag].add(key)

                self.stats.writes += 1
                return True

            except Exception:
                self.stats.errors += 1
                return False

    async def delete(self, key: str) -> bool:
        async with self._lock:
            file_path = self._get_file_path(key)

            try:
                if os.path.exists(file_path):
                    os.remove(file_path)

                # Clean up metadata
                meta = self._metadata.pop(key, None)
                if meta:
                    for tag in meta.get("tags", []):
                        if tag in self._tag_index:
                            self._tag_index[tag].discard(key)

                return True

            except Exception:
                self.stats.errors += 1
                return False

    async def exists(self, key: str) -> bool:
        file_path = self._get_file_path(key)
        return os.path.exists(file_path)

    async def clear(self) -> None:
        async with self._lock:
            import shutil
            try:
                shutil.rmtree(self._base_path)
                os.makedirs(self._base_path, exist_ok=True)
                self._metadata.clear()
                self._tag_index.clear()
            except Exception:
                self.stats.errors += 1

    async def get_by_tag(self, tag: str) -> List[str]:
        async with self._lock:
            return list(self._tag_index.get(tag, set()))


class MultiLevelCache:
    """
    Multi-level cache with hierarchical lookup.

    Data flows through levels:
    - Read: L1 -> L2 -> L3 -> source (with promotion on hit)
    - Write: L1 + L2 + L3 (parallel or write-through)
    """

    def __init__(
        self,
        levels: Optional[List[CacheLevelInterface]] = None,
        write_through: bool = True,
        promote_on_hit: bool = True
    ):
        self.levels = levels or []
        self.write_through = write_through
        self.promote_on_hit = promote_on_hit

        # Global stats
        self._hits_by_level: Dict[str, int] = {}
        self._total_requests = 0

    def add_level(self, level: CacheLevelInterface) -> None:
        """Add a cache level."""
        self.levels.append(level)

    async def get(self, key: str) -> Optional[Any]:
        """Get value, checking each level in order."""
        self._total_requests += 1

        for i, level in enumerate(self.levels):
            if not level.is_enabled():
                continue

            value = await level.get(key)

            if value is not None:
                # Track hit level
                level_name = level.config.level.value
                self._hits_by_level[level_name] = self._hits_by_level.get(level_name, 0) + 1

                # Promote to higher levels
                if self.promote_on_hit and i > 0:
                    await self._promote(key, value, i)

                return value

        return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
        tags: Optional[List[str]] = None,
        levels: Optional[List[CacheLevel]] = None
    ) -> bool:
        """Set value in cache levels."""
        success = True

        for level in self.levels:
            if not level.is_enabled():
                continue

            # Check if we should write to this level
            if levels and level.config.level not in levels:
                continue

            result = await level.set(key, value, ttl, tags)
            success = success and result

            # Stop if not write-through
            if not self.write_through:
                break

        return success

    async def delete(self, key: str) -> bool:
        """Delete from all levels."""
        results = await asyncio.gather(*[
            level.delete(key)
            for level in self.levels
            if level.is_enabled()
        ])
        return any(results)

    async def invalidate_by_tag(self, tag: str) -> int:
        """Invalidate all entries with a tag."""
        count = 0

        for level in self.levels:
            if not level.is_enabled():
                continue

            keys = await level.get_by_tag(tag)
            for key in keys:
                if await level.delete(key):
                    count += 1

        return count

    async def _promote(self, key: str, value: Any, found_at: int) -> None:
        """Promote value to higher cache levels."""
        for i in range(found_at):
            level = self.levels[i]
            if level.is_enabled():
                await level.set(key, value)

    async def get_or_set(
        self,
        key: str,
        factory: Callable[[], Any],
        ttl: Optional[int] = None,
        tags: Optional[List[str]] = None
    ) -> Any:
        """Get from cache or compute and store."""
        value = await self.get(key)

        if value is not None:
            return value

        # Compute value
        if asyncio.iscoroutinefunction(factory):
            value = await factory()
        else:
            value = factory()

        await self.set(key, value, ttl, tags)
        return value

    async def clear(self) -> None:
        """Clear all cache levels."""
        await asyncio.gather(*[
            level.clear()
            for level in self.levels
            if level.is_enabled()
        ])

    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        level_stats = {}

        for level in self.levels:
            level_name = level.config.level.value
            level_stats[level_name] = {
                "enabled": level.is_enabled(),
                "hits": level.stats.hits,
                "misses": level.stats.misses,
                "writes": level.stats.writes,
                "errors": level.stats.errors,
                "hit_rate": level.stats.hit_rate,
            }

        return {
            "total_requests": self._total_requests,
            "hits_by_level": self._hits_by_level,
            "levels": level_stats,
        }


# Factory function
def create_multi_level_cache(
    memory_size: int = 1000,
    memory_mb: float = 100.0,
    redis_client=None,
    disk_path: Optional[str] = None,
    default_ttl: int = 300
) -> MultiLevelCache:
    """Create a configured multi-level cache."""
    levels = []

    # L1: Memory
    memory_config = CacheConfig(
        level=CacheLevel.L1_MEMORY,
        max_size=memory_size,
        max_memory_mb=memory_mb,
        default_ttl_seconds=default_ttl
    )
    levels.append(MemoryCache(memory_config))

    # L2: Redis (if available)
    if redis_client:
        redis_config = CacheConfig(
            level=CacheLevel.L2_REDIS,
            default_ttl_seconds=default_ttl * 2,  # Longer TTL for L2
            redis_url="redis://localhost:6379"
        )
        levels.append(RedisCache(redis_config, redis_client))

    # L3: Disk (if path specified)
    if disk_path:
        disk_config = CacheConfig(
            level=CacheLevel.L3_DISK,
            default_ttl_seconds=default_ttl * 10,  # Much longer TTL for L3
            disk_path=disk_path,
            compression_enabled=True
        )
        levels.append(DiskCache(disk_config))

    return MultiLevelCache(levels)
