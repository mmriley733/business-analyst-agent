"""
Predictive Prefetching

Analyze access patterns and prefetch data before it's requested.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Set, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
from enum import Enum
import asyncio
import heapq
import math


class PrefetchStrategy(Enum):
    """Prefetch strategies."""
    NONE = "none"
    SEQUENTIAL = "sequential"      # Prefetch next in sequence
    ASSOCIATION = "association"    # Prefetch associated keys
    TEMPORAL = "temporal"          # Prefetch based on time patterns
    PREDICTIVE = "predictive"      # ML-based prediction


@dataclass
class AccessRecord:
    """Record of a cache access."""
    key: str
    timestamp: datetime
    hit: bool
    latency_ms: float = 0.0
    context: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AccessPattern:
    """Detected access pattern."""
    pattern_type: str
    keys: List[str]
    confidence: float
    frequency: int
    last_seen: datetime


@dataclass
class PrefetchCandidate:
    """A candidate for prefetching."""
    key: str
    priority: float
    reason: str
    source_key: str
    predicted_access_time: Optional[datetime] = None


class AccessPatternAnalyzer:
    """
    Analyzes cache access patterns to identify prefetch opportunities.

    Tracks sequential access, key associations, and temporal patterns.
    """

    def __init__(
        self,
        window_size: int = 1000,
        min_pattern_frequency: int = 3,
        pattern_decay_hours: float = 24.0
    ):
        self.window_size = window_size
        self.min_frequency = min_pattern_frequency
        self.decay_hours = pattern_decay_hours

        # Access history (circular buffer)
        self._history: List[AccessRecord] = []
        self._history_index = 0

        # Pattern tracking
        self._sequences: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
        self._associations: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
        self._temporal_patterns: Dict[str, List[datetime]] = defaultdict(list)

        # Co-access tracking (keys accessed together)
        self._session_keys: Set[str] = set()
        self._session_start: datetime = datetime.now()
        self._session_timeout = timedelta(minutes=5)

    def record_access(self, record: AccessRecord) -> None:
        """Record a cache access."""
        # Add to history
        if len(self._history) < self.window_size:
            self._history.append(record)
        else:
            self._history[self._history_index] = record
        self._history_index = (self._history_index + 1) % self.window_size

        # Update sequence patterns
        if len(self._history) >= 2:
            prev_idx = (self._history_index - 2) % len(self._history)
            prev_key = self._history[prev_idx].key
            self._sequences[prev_key][record.key] += 1

        # Update temporal patterns
        self._temporal_patterns[record.key].append(record.timestamp)
        # Keep only recent timestamps
        cutoff = datetime.now() - timedelta(hours=self.decay_hours)
        self._temporal_patterns[record.key] = [
            t for t in self._temporal_patterns[record.key]
            if t > cutoff
        ]

        # Update session-based associations
        self._update_session(record)

    def _update_session(self, record: AccessRecord) -> None:
        """Update session-based key associations."""
        now = datetime.now()

        # Check if session expired
        if now - self._session_start > self._session_timeout:
            self._session_keys.clear()
            self._session_start = now

        # Add associations between keys in same session
        for existing_key in self._session_keys:
            if existing_key != record.key:
                self._associations[existing_key][record.key] += 1
                self._associations[record.key][existing_key] += 1

        self._session_keys.add(record.key)

    def get_sequential_predictions(self, key: str, top_k: int = 5) -> List[Tuple[str, float]]:
        """Get keys likely to be accessed after the given key."""
        if key not in self._sequences:
            return []

        successors = self._sequences[key]
        total = sum(successors.values())

        if total == 0:
            return []

        predictions = [
            (k, count / total)
            for k, count in successors.items()
            if count >= self.min_frequency
        ]

        return sorted(predictions, key=lambda x: x[1], reverse=True)[:top_k]

    def get_associated_keys(self, key: str, top_k: int = 5) -> List[Tuple[str, float]]:
        """Get keys commonly accessed with the given key."""
        if key not in self._associations:
            return []

        associations = self._associations[key]
        total = sum(associations.values())

        if total == 0:
            return []

        results = [
            (k, count / total)
            for k, count in associations.items()
            if count >= self.min_frequency
        ]

        return sorted(results, key=lambda x: x[1], reverse=True)[:top_k]

    def get_temporal_prediction(self, key: str) -> Optional[datetime]:
        """Predict when a key might be accessed next."""
        timestamps = self._temporal_patterns.get(key, [])

        if len(timestamps) < 2:
            return None

        # Calculate average interval
        intervals = []
        for i in range(1, len(timestamps)):
            interval = (timestamps[i] - timestamps[i-1]).total_seconds()
            intervals.append(interval)

        if not intervals:
            return None

        avg_interval = sum(intervals) / len(intervals)
        last_access = timestamps[-1]

        return last_access + timedelta(seconds=avg_interval)

    def get_patterns(self) -> List[AccessPattern]:
        """Get all detected patterns."""
        patterns = []

        # Sequential patterns
        for source_key, successors in self._sequences.items():
            for target_key, count in successors.items():
                if count >= self.min_frequency:
                    patterns.append(AccessPattern(
                        pattern_type="sequential",
                        keys=[source_key, target_key],
                        confidence=count / sum(successors.values()),
                        frequency=count,
                        last_seen=datetime.now()
                    ))

        # Association patterns
        processed = set()
        for key1, associations in self._associations.items():
            for key2, count in associations.items():
                pair = tuple(sorted([key1, key2]))
                if pair not in processed and count >= self.min_frequency:
                    processed.add(pair)
                    patterns.append(AccessPattern(
                        pattern_type="association",
                        keys=list(pair),
                        confidence=count / sum(associations.values()),
                        frequency=count,
                        last_seen=datetime.now()
                    ))

        return patterns

    def get_stats(self) -> Dict[str, Any]:
        """Get analyzer statistics."""
        return {
            "history_size": len(self._history),
            "unique_sequences": len(self._sequences),
            "unique_associations": len(self._associations),
            "temporal_patterns": len(self._temporal_patterns),
            "current_session_keys": len(self._session_keys),
        }


class PredictivePrefetcher:
    """
    Prefetches cache entries based on predicted access patterns.

    Uses pattern analysis to anticipate future cache requests
    and proactively load data.
    """

    def __init__(
        self,
        cache,
        analyzer: AccessPatternAnalyzer,
        data_loader: Callable[[str], Any],
        max_prefetch_queue: int = 100,
        min_confidence: float = 0.3
    ):
        self.cache = cache
        self.analyzer = analyzer
        self.data_loader = data_loader
        self.max_queue = max_prefetch_queue
        self.min_confidence = min_confidence

        self._prefetch_queue: asyncio.Queue = asyncio.Queue()
        self._pending: Set[str] = set()
        self._running = False

        # Stats
        self._prefetches_triggered = 0
        self._prefetches_used = 0  # Prefetched data that was later accessed
        self._prefetches_wasted = 0  # Prefetched but evicted before use

    async def start(self) -> None:
        """Start the prefetcher."""
        self._running = True
        asyncio.create_task(self._prefetch_worker())

    async def stop(self) -> None:
        """Stop the prefetcher."""
        self._running = False

    async def on_access(self, key: str, hit: bool, latency_ms: float = 0.0) -> None:
        """Handle a cache access event."""
        # Record access
        record = AccessRecord(
            key=key,
            timestamp=datetime.now(),
            hit=hit,
            latency_ms=latency_ms
        )
        self.analyzer.record_access(record)

        # Track prefetch usage
        if key in self._pending:
            self._pending.remove(key)
            if hit:
                self._prefetches_used += 1

        # Trigger prefetch for predicted keys
        await self._trigger_prefetch(key)

    async def _trigger_prefetch(self, source_key: str) -> None:
        """Trigger prefetch for keys related to source_key."""
        candidates = []

        # Get sequential predictions
        sequential = self.analyzer.get_sequential_predictions(source_key)
        for key, confidence in sequential:
            if confidence >= self.min_confidence and key not in self._pending:
                candidates.append(PrefetchCandidate(
                    key=key,
                    priority=confidence,
                    reason="sequential",
                    source_key=source_key
                ))

        # Get associated keys
        associated = self.analyzer.get_associated_keys(source_key)
        for key, confidence in associated:
            if confidence >= self.min_confidence and key not in self._pending:
                # Lower priority than sequential
                candidates.append(PrefetchCandidate(
                    key=key,
                    priority=confidence * 0.8,
                    reason="association",
                    source_key=source_key
                ))

        # Sort by priority and queue
        candidates.sort(key=lambda x: x.priority, reverse=True)

        for candidate in candidates[:5]:  # Limit prefetch per access
            if self._prefetch_queue.qsize() < self.max_queue:
                await self._prefetch_queue.put(candidate)
                self._pending.add(candidate.key)

    async def _prefetch_worker(self) -> None:
        """Background worker for prefetching."""
        while self._running:
            try:
                candidate = await asyncio.wait_for(
                    self._prefetch_queue.get(),
                    timeout=1.0
                )

                # Check if already cached
                if await self.cache.exists(candidate.key):
                    self._pending.discard(candidate.key)
                    continue

                # Load data
                try:
                    if asyncio.iscoroutinefunction(self.data_loader):
                        data = await self.data_loader(candidate.key)
                    else:
                        data = self.data_loader(candidate.key)

                    # Store in cache with prefetch tag
                    await self.cache.set(
                        candidate.key,
                        data,
                        tags=["prefetched"]
                    )

                    self._prefetches_triggered += 1

                except Exception:
                    self._pending.discard(candidate.key)

            except asyncio.TimeoutError:
                continue
            except Exception:
                pass

    def get_stats(self) -> Dict[str, Any]:
        """Get prefetcher statistics."""
        total = self._prefetches_used + self._prefetches_wasted
        hit_rate = self._prefetches_used / total if total > 0 else 0.0

        return {
            "prefetches_triggered": self._prefetches_triggered,
            "prefetches_used": self._prefetches_used,
            "prefetches_wasted": self._prefetches_wasted,
            "prefetch_hit_rate": hit_rate,
            "pending_count": len(self._pending),
            "queue_size": self._prefetch_queue.qsize(),
        }


class PrefetchScheduler:
    """
    Schedules prefetch operations based on temporal patterns.

    Prefetches data before predicted access times.
    """

    def __init__(
        self,
        cache,
        analyzer: AccessPatternAnalyzer,
        data_loader: Callable[[str], Any],
        lead_time_seconds: int = 30
    ):
        self.cache = cache
        self.analyzer = analyzer
        self.data_loader = data_loader
        self.lead_time = timedelta(seconds=lead_time_seconds)

        self._scheduled: Dict[str, datetime] = {}  # key -> scheduled time
        self._running = False
        self._task: Optional[asyncio.Task] = None

    async def start(self) -> None:
        """Start the scheduler."""
        self._running = True
        self._task = asyncio.create_task(self._scheduler_loop())

    async def stop(self) -> None:
        """Stop the scheduler."""
        self._running = False
        if self._task:
            self._task.cancel()

    async def _scheduler_loop(self) -> None:
        """Main scheduler loop."""
        while self._running:
            try:
                await self._check_and_schedule()
                await asyncio.sleep(10)  # Check every 10 seconds
            except asyncio.CancelledError:
                break
            except Exception:
                await asyncio.sleep(10)

    async def _check_and_schedule(self) -> None:
        """Check temporal patterns and schedule prefetches."""
        now = datetime.now()

        # Get all keys with temporal patterns
        for key in list(self.analyzer._temporal_patterns.keys()):
            # Skip if already scheduled
            if key in self._scheduled:
                continue

            # Get predicted access time
            predicted = self.analyzer.get_temporal_prediction(key)
            if not predicted:
                continue

            # Schedule prefetch if within lead time window
            prefetch_time = predicted - self.lead_time
            if now < prefetch_time < now + timedelta(minutes=5):
                self._scheduled[key] = prefetch_time
                await self._schedule_prefetch(key, prefetch_time)

    async def _schedule_prefetch(self, key: str, prefetch_time: datetime) -> None:
        """Schedule a prefetch for a specific time."""
        delay = (prefetch_time - datetime.now()).total_seconds()

        if delay > 0:
            await asyncio.sleep(delay)

        # Remove from scheduled
        self._scheduled.pop(key, None)

        # Check if already cached
        if await self.cache.exists(key):
            return

        # Load and cache
        try:
            if asyncio.iscoroutinefunction(self.data_loader):
                data = await self.data_loader(key)
            else:
                data = self.data_loader(key)

            await self.cache.set(
                key,
                data,
                tags=["scheduled_prefetch"]
            )
        except Exception:
            pass

    def get_scheduled_prefetches(self) -> Dict[str, datetime]:
        """Get currently scheduled prefetches."""
        return dict(self._scheduled)


class SmartCache:
    """
    Cache wrapper with integrated prefetching.

    Combines caching with pattern analysis and predictive prefetching.
    """

    def __init__(
        self,
        cache,
        data_loader: Callable[[str], Any],
        enable_prefetch: bool = True
    ):
        self.cache = cache
        self.data_loader = data_loader
        self.enable_prefetch = enable_prefetch

        self.analyzer = AccessPatternAnalyzer()
        self.prefetcher = PredictivePrefetcher(
            cache=cache,
            analyzer=self.analyzer,
            data_loader=data_loader
        )
        self.scheduler = PrefetchScheduler(
            cache=cache,
            analyzer=self.analyzer,
            data_loader=data_loader
        )

    async def start(self) -> None:
        """Start smart caching."""
        if self.enable_prefetch:
            await self.prefetcher.start()
            await self.scheduler.start()

    async def stop(self) -> None:
        """Stop smart caching."""
        await self.prefetcher.stop()
        await self.scheduler.stop()

    async def get(self, key: str) -> Optional[Any]:
        """Get value with prefetch triggering."""
        start_time = datetime.now()
        value = await self.cache.get(key)
        latency = (datetime.now() - start_time).total_seconds() * 1000

        hit = value is not None

        if self.enable_prefetch:
            await self.prefetcher.on_access(key, hit, latency)

        return value

    async def get_or_load(self, key: str, ttl: Optional[int] = None) -> Any:
        """Get from cache or load and cache."""
        value = await self.get(key)

        if value is not None:
            return value

        # Load data
        if asyncio.iscoroutinefunction(self.data_loader):
            value = await self.data_loader(key)
        else:
            value = self.data_loader(key)

        await self.cache.set(key, value, ttl=ttl)
        return value

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in cache."""
        return await self.cache.set(key, value, ttl=ttl)

    def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive cache statistics."""
        return {
            "cache": self.cache.get_stats() if hasattr(self.cache, 'get_stats') else {},
            "analyzer": self.analyzer.get_stats(),
            "prefetcher": self.prefetcher.get_stats(),
            "patterns": len(self.analyzer.get_patterns()),
        }
