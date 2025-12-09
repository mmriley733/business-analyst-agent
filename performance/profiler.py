"""
Performance Profiler

Code profiling, hotspot detection, and performance monitoring.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Set
from datetime import datetime, timedelta
from contextlib import contextmanager, asynccontextmanager
from functools import wraps
from enum import Enum
import asyncio
import time
import traceback
import statistics


class ProfileLevel(Enum):
    """Level of profiling detail."""
    MINIMAL = "minimal"    # Only timing
    STANDARD = "standard"  # Timing + basic stats
    DETAILED = "detailed"  # Full call tree
    TRACE = "trace"        # Everything


@dataclass
class CallStats:
    """Statistics for a profiled function."""
    name: str
    call_count: int = 0
    total_time_ms: float = 0.0
    self_time_ms: float = 0.0  # Time excluding child calls
    min_time_ms: float = float('inf')
    max_time_ms: float = 0.0
    times: List[float] = field(default_factory=list)

    # Memory (if available)
    peak_memory_bytes: int = 0

    # Call tree
    callers: Dict[str, int] = field(default_factory=dict)
    callees: Dict[str, int] = field(default_factory=dict)

    @property
    def avg_time_ms(self) -> float:
        return self.total_time_ms / self.call_count if self.call_count > 0 else 0.0

    @property
    def std_dev_ms(self) -> float:
        if len(self.times) < 2:
            return 0.0
        return statistics.stdev(self.times)

    @property
    def p95_time_ms(self) -> float:
        if not self.times:
            return 0.0
        sorted_times = sorted(self.times)
        idx = int(len(sorted_times) * 0.95)
        return sorted_times[min(idx, len(sorted_times) - 1)]

    @property
    def p99_time_ms(self) -> float:
        if not self.times:
            return 0.0
        sorted_times = sorted(self.times)
        idx = int(len(sorted_times) * 0.99)
        return sorted_times[min(idx, len(sorted_times) - 1)]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "call_count": self.call_count,
            "total_time_ms": self.total_time_ms,
            "self_time_ms": self.self_time_ms,
            "avg_time_ms": self.avg_time_ms,
            "min_time_ms": self.min_time_ms if self.min_time_ms != float('inf') else 0,
            "max_time_ms": self.max_time_ms,
            "std_dev_ms": self.std_dev_ms,
            "p95_time_ms": self.p95_time_ms,
            "p99_time_ms": self.p99_time_ms,
        }


@dataclass
class ProfileResult:
    """Result of a profiling session."""
    session_id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_ms: float = 0.0

    # Function stats
    functions: Dict[str, CallStats] = field(default_factory=dict)

    # Hotspots (functions taking most time)
    hotspots: List[str] = field(default_factory=list)

    # Call tree
    call_tree: Optional[Dict] = None

    # Metadata
    level: ProfileLevel = ProfileLevel.STANDARD
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration_ms": self.duration_ms,
            "functions": {k: v.to_dict() for k, v in self.functions.items()},
            "hotspots": self.hotspots,
            "level": self.level.value,
        }


class Profiler:
    """
    Performance profiler for code analysis.

    Features:
    - Function timing
    - Call tree analysis
    - Hotspot detection
    - Async support
    """

    def __init__(
        self,
        level: ProfileLevel = ProfileLevel.STANDARD,
        max_samples: int = 1000
    ):
        self.level = level
        self.max_samples = max_samples

        self._stats: Dict[str, CallStats] = {}
        self._call_stack: List[str] = []
        self._lock = asyncio.Lock()
        self._enabled = True

        # Current session
        self._session_id: Optional[str] = None
        self._session_start: Optional[datetime] = None

    def start_session(self, session_id: Optional[str] = None) -> str:
        """Start a new profiling session."""
        import uuid
        self._session_id = session_id or str(uuid.uuid4())
        self._session_start = datetime.now()
        self._stats.clear()
        self._call_stack.clear()
        return self._session_id

    def end_session(self) -> ProfileResult:
        """End the current profiling session."""
        end_time = datetime.now()
        duration = (end_time - self._session_start).total_seconds() * 1000 if self._session_start else 0

        # Find hotspots
        hotspots = self._find_hotspots()

        result = ProfileResult(
            session_id=self._session_id or "",
            start_time=self._session_start or datetime.now(),
            end_time=end_time,
            duration_ms=duration,
            functions=dict(self._stats),
            hotspots=hotspots,
            level=self.level
        )

        self._session_id = None
        self._session_start = None

        return result

    @contextmanager
    def profile(self, name: str):
        """Context manager for profiling a code block."""
        if not self._enabled:
            yield
            return

        start_time = time.perf_counter()
        caller = self._call_stack[-1] if self._call_stack else None
        self._call_stack.append(name)

        try:
            yield
        finally:
            elapsed_ms = (time.perf_counter() - start_time) * 1000
            self._call_stack.pop()

            self._record_call(name, elapsed_ms, caller)

    @asynccontextmanager
    async def aprofile(self, name: str):
        """Async context manager for profiling."""
        if not self._enabled:
            yield
            return

        start_time = time.perf_counter()
        caller = self._call_stack[-1] if self._call_stack else None
        self._call_stack.append(name)

        try:
            yield
        finally:
            elapsed_ms = (time.perf_counter() - start_time) * 1000
            self._call_stack.pop()

            async with self._lock:
                self._record_call(name, elapsed_ms, caller)

    def profile_func(self, func: Callable) -> Callable:
        """Decorator for profiling a function."""
        name = f"{func.__module__}.{func.__qualname__}"

        if asyncio.iscoroutinefunction(func):
            @wraps(func)
            async def async_wrapper(*args, **kwargs):
                async with self.aprofile(name):
                    return await func(*args, **kwargs)
            return async_wrapper
        else:
            @wraps(func)
            def sync_wrapper(*args, **kwargs):
                with self.profile(name):
                    return func(*args, **kwargs)
            return sync_wrapper

    def _record_call(self, name: str, elapsed_ms: float, caller: Optional[str]) -> None:
        """Record a function call."""
        if name not in self._stats:
            self._stats[name] = CallStats(name=name)

        stats = self._stats[name]
        stats.call_count += 1
        stats.total_time_ms += elapsed_ms
        stats.min_time_ms = min(stats.min_time_ms, elapsed_ms)
        stats.max_time_ms = max(stats.max_time_ms, elapsed_ms)

        # Keep samples for percentile calculations
        if len(stats.times) < self.max_samples:
            stats.times.append(elapsed_ms)

        # Track call relationships
        if caller and self.level in (ProfileLevel.DETAILED, ProfileLevel.TRACE):
            stats.callers[caller] = stats.callers.get(caller, 0) + 1

            if caller in self._stats:
                self._stats[caller].callees[name] = (
                    self._stats[caller].callees.get(name, 0) + 1
                )

    def _find_hotspots(self, top_n: int = 10) -> List[str]:
        """Find functions taking the most time."""
        sorted_funcs = sorted(
            self._stats.items(),
            key=lambda x: x[1].total_time_ms,
            reverse=True
        )
        return [name for name, _ in sorted_funcs[:top_n]]

    def get_stats(self, name: str) -> Optional[CallStats]:
        """Get stats for a specific function."""
        return self._stats.get(name)

    def get_all_stats(self) -> Dict[str, CallStats]:
        """Get all function stats."""
        return dict(self._stats)

    def enable(self) -> None:
        """Enable profiling."""
        self._enabled = True

    def disable(self) -> None:
        """Disable profiling."""
        self._enabled = False


class HotspotDetector:
    """
    Detects performance hotspots in running code.

    Continuously monitors function timing and identifies
    potential performance issues.
    """

    def __init__(
        self,
        threshold_ms: float = 100.0,
        sample_rate: float = 0.1,  # 10% sampling
        alert_callback: Optional[Callable[[str, CallStats], None]] = None
    ):
        self.threshold_ms = threshold_ms
        self.sample_rate = sample_rate
        self.alert_callback = alert_callback

        self._stats: Dict[str, CallStats] = {}
        self._lock = asyncio.Lock()
        self._alerts: List[Dict[str, Any]] = []
        self._running = False

    async def start(self) -> None:
        """Start hotspot detection."""
        self._running = True
        asyncio.create_task(self._monitor_loop())

    async def stop(self) -> None:
        """Stop hotspot detection."""
        self._running = False

    async def record(self, name: str, elapsed_ms: float) -> None:
        """Record a timing measurement."""
        import random

        # Sample rate check
        if random.random() > self.sample_rate:
            return

        async with self._lock:
            if name not in self._stats:
                self._stats[name] = CallStats(name=name)

            stats = self._stats[name]
            stats.call_count += 1
            stats.total_time_ms += elapsed_ms
            stats.min_time_ms = min(stats.min_time_ms, elapsed_ms)
            stats.max_time_ms = max(stats.max_time_ms, elapsed_ms)

            if len(stats.times) < 1000:
                stats.times.append(elapsed_ms)

            # Check for hotspot
            if elapsed_ms > self.threshold_ms:
                await self._handle_hotspot(name, stats, elapsed_ms)

    async def _handle_hotspot(
        self,
        name: str,
        stats: CallStats,
        elapsed_ms: float
    ) -> None:
        """Handle detected hotspot."""
        alert = {
            "name": name,
            "elapsed_ms": elapsed_ms,
            "avg_ms": stats.avg_time_ms,
            "threshold_ms": self.threshold_ms,
            "timestamp": datetime.now().isoformat(),
        }

        self._alerts.append(alert)

        # Keep alerts bounded
        if len(self._alerts) > 1000:
            self._alerts = self._alerts[-500:]

        if self.alert_callback:
            try:
                if asyncio.iscoroutinefunction(self.alert_callback):
                    await self.alert_callback(name, stats)
                else:
                    self.alert_callback(name, stats)
            except Exception:
                pass

    async def _monitor_loop(self) -> None:
        """Periodic monitoring loop."""
        while self._running:
            try:
                await asyncio.sleep(60)  # Every minute
                await self._analyze_trends()
            except asyncio.CancelledError:
                break
            except Exception:
                pass

    async def _analyze_trends(self) -> None:
        """Analyze performance trends."""
        async with self._lock:
            for name, stats in self._stats.items():
                # Check if average is trending up
                if len(stats.times) >= 100:
                    recent = stats.times[-50:]
                    older = stats.times[-100:-50]

                    recent_avg = sum(recent) / len(recent)
                    older_avg = sum(older) / len(older)

                    if recent_avg > older_avg * 1.5:
                        # Performance degradation detected
                        alert = {
                            "name": name,
                            "type": "degradation",
                            "recent_avg_ms": recent_avg,
                            "older_avg_ms": older_avg,
                            "increase_pct": ((recent_avg - older_avg) / older_avg) * 100,
                            "timestamp": datetime.now().isoformat(),
                        }
                        self._alerts.append(alert)

    def get_hotspots(self, top_n: int = 10) -> List[Dict[str, Any]]:
        """Get top hotspots by total time."""
        sorted_stats = sorted(
            self._stats.items(),
            key=lambda x: x[1].total_time_ms,
            reverse=True
        )

        return [
            {
                "name": name,
                **stats.to_dict()
            }
            for name, stats in sorted_stats[:top_n]
        ]

    def get_alerts(self, since: Optional[datetime] = None) -> List[Dict[str, Any]]:
        """Get recent alerts."""
        if since is None:
            return self._alerts[-100:]

        return [
            a for a in self._alerts
            if datetime.fromisoformat(a["timestamp"]) > since
        ]


class PerformanceMonitor:
    """
    Comprehensive performance monitoring.

    Combines profiling, hotspot detection, and resource monitoring.
    """

    def __init__(
        self,
        profiler: Optional[Profiler] = None,
        hotspot_detector: Optional[HotspotDetector] = None
    ):
        self.profiler = profiler or Profiler()
        self.hotspot_detector = hotspot_detector or HotspotDetector()

        self._metrics: Dict[str, List[float]] = {}
        self._running = False

    async def start(self) -> None:
        """Start performance monitoring."""
        self._running = True
        self.profiler.start_session()
        await self.hotspot_detector.start()
        asyncio.create_task(self._collect_metrics())

    async def stop(self) -> ProfileResult:
        """Stop monitoring and return results."""
        self._running = False
        await self.hotspot_detector.stop()
        return self.profiler.end_session()

    @asynccontextmanager
    async def measure(self, name: str):
        """Measure a code block."""
        start_time = time.perf_counter()

        try:
            async with self.profiler.aprofile(name):
                yield
        finally:
            elapsed_ms = (time.perf_counter() - start_time) * 1000
            await self.hotspot_detector.record(name, elapsed_ms)

    def record_metric(self, name: str, value: float) -> None:
        """Record a custom metric."""
        if name not in self._metrics:
            self._metrics[name] = []

        self._metrics[name].append(value)

        # Keep bounded
        if len(self._metrics[name]) > 10000:
            self._metrics[name] = self._metrics[name][-5000:]

    async def _collect_metrics(self) -> None:
        """Collect system metrics periodically."""
        while self._running:
            try:
                # Collect CPU/memory if available
                try:
                    import psutil
                    cpu_percent = psutil.cpu_percent()
                    memory = psutil.virtual_memory()

                    self.record_metric("system.cpu_percent", cpu_percent)
                    self.record_metric("system.memory_percent", memory.percent)
                except ImportError:
                    pass

                await asyncio.sleep(10)

            except asyncio.CancelledError:
                break
            except Exception:
                await asyncio.sleep(10)

    def get_summary(self) -> Dict[str, Any]:
        """Get monitoring summary."""
        return {
            "profiler_stats": {
                k: v.to_dict() for k, v in self.profiler.get_all_stats().items()
            },
            "hotspots": self.hotspot_detector.get_hotspots(),
            "alerts": self.hotspot_detector.get_alerts()[-10:],
            "metrics": {
                name: {
                    "count": len(values),
                    "avg": sum(values) / len(values) if values else 0,
                    "min": min(values) if values else 0,
                    "max": max(values) if values else 0,
                }
                for name, values in self._metrics.items()
            },
        }


# Global profiler instance
profiler = Profiler()


# Decorator for easy profiling
def profile(func: Callable) -> Callable:
    """Decorator to profile a function."""
    return profiler.profile_func(func)
