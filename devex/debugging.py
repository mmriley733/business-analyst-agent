"""
Debugging Tools

Debug sessions, profiling, memory analysis,
trace collection, and log aggregation.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Set
from enum import Enum
from datetime import datetime, timedelta
import uuid
import time
import traceback
import sys
import asyncio
from collections import defaultdict


class LogLevel(Enum):
    """Log levels."""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class ProfilerType(Enum):
    """Types of profilers."""
    CPU = "cpu"
    MEMORY = "memory"
    IO = "io"
    ASYNC = "async"
    WALL_TIME = "wall_time"


@dataclass
class LogEntry:
    """Log entry."""
    id: str
    timestamp: datetime
    level: LogLevel
    message: str
    source: str = ""
    context: Dict[str, Any] = field(default_factory=dict)
    trace_id: Optional[str] = None
    span_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "level": self.level.value,
            "message": self.message,
            "source": self.source,
            "context": self.context,
            "trace_id": self.trace_id,
            "span_id": self.span_id
        }


@dataclass
class Breakpoint:
    """Debug breakpoint."""
    id: str
    file_path: str
    line_number: int
    condition: Optional[str] = None
    hit_count: int = 0
    enabled: bool = True
    temporary: bool = False

    def should_break(self, locals_dict: Dict[str, Any]) -> bool:
        """Check if breakpoint should trigger."""
        if not self.enabled:
            return False

        self.hit_count += 1

        if self.condition:
            try:
                return eval(self.condition, {}, locals_dict)
            except Exception:
                return False

        return True


@dataclass
class StackFrame:
    """Stack frame information."""
    function_name: str
    file_path: str
    line_number: int
    locals: Dict[str, Any] = field(default_factory=dict)
    arguments: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "function": self.function_name,
            "file": self.file_path,
            "line": self.line_number,
            "locals": {k: str(v)[:100] for k, v in self.locals.items()},
            "arguments": {k: str(v)[:100] for k, v in self.arguments.items()}
        }


@dataclass
class DebugSession:
    """Debug session management."""
    id: str = field(default_factory=lambda: f"DEBUG-{uuid.uuid4().hex[:8]}")
    name: str = ""
    breakpoints: List[Breakpoint] = field(default_factory=list)
    watches: Dict[str, str] = field(default_factory=dict)
    stack_frames: List[StackFrame] = field(default_factory=list)
    variables: Dict[str, Any] = field(default_factory=dict)
    paused: bool = False
    current_line: int = 0
    current_file: str = ""
    created_at: datetime = field(default_factory=datetime.now)

    def add_breakpoint(
        self,
        file_path: str,
        line_number: int,
        condition: Optional[str] = None
    ) -> Breakpoint:
        """Add a breakpoint."""
        bp = Breakpoint(
            id=f"BP-{uuid.uuid4().hex[:8]}",
            file_path=file_path,
            line_number=line_number,
            condition=condition
        )
        self.breakpoints.append(bp)
        return bp

    def remove_breakpoint(self, breakpoint_id: str) -> bool:
        """Remove a breakpoint."""
        for i, bp in enumerate(self.breakpoints):
            if bp.id == breakpoint_id:
                self.breakpoints.pop(i)
                return True
        return False

    def add_watch(self, name: str, expression: str) -> None:
        """Add a watch expression."""
        self.watches[name] = expression

    def evaluate_watches(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate all watch expressions."""
        results = {}
        for name, expr in self.watches.items():
            try:
                results[name] = eval(expr, {}, context)
            except Exception as e:
                results[name] = f"Error: {e}"
        return results

    def capture_stack(self, depth: int = 10) -> List[StackFrame]:
        """Capture current stack trace."""
        frames = []
        for frame_info in traceback.extract_stack()[-depth-1:-1]:
            frame = StackFrame(
                function_name=frame_info.name,
                file_path=frame_info.filename,
                line_number=frame_info.lineno
            )
            frames.append(frame)

        self.stack_frames = frames
        return frames

    def step_over(self) -> None:
        """Step over current line."""
        self.current_line += 1

    def step_into(self) -> None:
        """Step into function."""
        pass

    def step_out(self) -> None:
        """Step out of function."""
        pass

    def resume(self) -> None:
        """Resume execution."""
        self.paused = False

    def pause(self) -> None:
        """Pause execution."""
        self.paused = True

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "breakpoint_count": len(self.breakpoints),
            "watch_count": len(self.watches),
            "paused": self.paused,
            "current_file": self.current_file,
            "current_line": self.current_line,
            "created_at": self.created_at.isoformat()
        }


@dataclass
class ProfileSample:
    """Profile sample."""
    timestamp: datetime
    function_name: str
    duration_us: float
    memory_bytes: int = 0
    call_count: int = 1
    children: List["ProfileSample"] = field(default_factory=list)


@dataclass
class ProfileResult:
    """Profiling result."""
    profiler_type: ProfilerType
    start_time: datetime
    end_time: datetime
    samples: List[ProfileSample] = field(default_factory=list)
    total_time_us: float = 0
    peak_memory_bytes: int = 0
    call_graph: Dict[str, List[str]] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "type": self.profiler_type.value,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat(),
            "total_time_us": self.total_time_us,
            "peak_memory_bytes": self.peak_memory_bytes,
            "sample_count": len(self.samples)
        }


class Profiler:
    """Code profiler."""

    def __init__(self, profiler_type: ProfilerType = ProfilerType.CPU):
        self.profiler_type = profiler_type
        self.samples: List[ProfileSample] = []
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None
        self.function_times: Dict[str, List[float]] = defaultdict(list)
        self.call_counts: Dict[str, int] = defaultdict(int)
        self.call_stack: List[str] = []
        self.call_graph: Dict[str, Set[str]] = defaultdict(set)

    def start(self) -> None:
        """Start profiling."""
        self.start_time = datetime.now()
        self.samples = []
        self.function_times.clear()
        self.call_counts.clear()

    def stop(self) -> ProfileResult:
        """Stop profiling and return results."""
        self.end_time = datetime.now()

        total_time = sum(
            sum(times) for times in self.function_times.values()
        )

        return ProfileResult(
            profiler_type=self.profiler_type,
            start_time=self.start_time or datetime.now(),
            end_time=self.end_time,
            samples=self.samples,
            total_time_us=total_time,
            call_graph={k: list(v) for k, v in self.call_graph.items()}
        )

    def profile_function(self, func: Callable) -> Callable:
        """Decorator to profile a function."""
        def wrapper(*args, **kwargs):
            func_name = func.__name__

            if self.call_stack:
                self.call_graph[self.call_stack[-1]].add(func_name)
            self.call_stack.append(func_name)

            start = time.perf_counter()
            try:
                result = func(*args, **kwargs)
            finally:
                elapsed = (time.perf_counter() - start) * 1_000_000
                self.function_times[func_name].append(elapsed)
                self.call_counts[func_name] += 1
                self.call_stack.pop()

                sample = ProfileSample(
                    timestamp=datetime.now(),
                    function_name=func_name,
                    duration_us=elapsed,
                    call_count=self.call_counts[func_name]
                )
                self.samples.append(sample)

            return result

        return wrapper

    def profile_async_function(self, func: Callable) -> Callable:
        """Decorator to profile an async function."""
        async def wrapper(*args, **kwargs):
            func_name = func.__name__

            if self.call_stack:
                self.call_graph[self.call_stack[-1]].add(func_name)
            self.call_stack.append(func_name)

            start = time.perf_counter()
            try:
                result = await func(*args, **kwargs)
            finally:
                elapsed = (time.perf_counter() - start) * 1_000_000
                self.function_times[func_name].append(elapsed)
                self.call_counts[func_name] += 1
                self.call_stack.pop()

                sample = ProfileSample(
                    timestamp=datetime.now(),
                    function_name=func_name,
                    duration_us=elapsed,
                    call_count=self.call_counts[func_name]
                )
                self.samples.append(sample)

            return result

        return wrapper

    def get_hotspots(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get functions with highest total time."""
        hotspots = []
        for func_name, times in self.function_times.items():
            hotspots.append({
                "function": func_name,
                "total_time_us": sum(times),
                "call_count": self.call_counts[func_name],
                "avg_time_us": sum(times) / len(times) if times else 0,
                "max_time_us": max(times) if times else 0,
                "min_time_us": min(times) if times else 0
            })

        return sorted(hotspots, key=lambda x: x["total_time_us"], reverse=True)[:limit]

    def generate_flame_graph_data(self) -> List[Dict[str, Any]]:
        """Generate data for flame graph visualization."""
        stacks: Dict[str, int] = defaultdict(int)

        for sample in self.samples:
            stack_key = sample.function_name
            stacks[stack_key] += int(sample.duration_us)

        return [
            {"stack": stack, "value": value}
            for stack, value in stacks.items()
        ]


class PerformanceProfiler:
    """High-level performance profiler."""

    def __init__(self):
        self.profilers: Dict[str, Profiler] = {}
        self.metrics: Dict[str, List[float]] = defaultdict(list)

    def create_profiler(
        self,
        name: str,
        profiler_type: ProfilerType = ProfilerType.CPU
    ) -> Profiler:
        """Create a named profiler."""
        profiler = Profiler(profiler_type)
        self.profilers[name] = profiler
        return profiler

    def record_metric(self, name: str, value: float) -> None:
        """Record a performance metric."""
        self.metrics[name].append(value)

    def get_metric_stats(self, name: str) -> Dict[str, float]:
        """Get statistics for a metric."""
        values = self.metrics.get(name, [])
        if not values:
            return {}

        return {
            "count": len(values),
            "sum": sum(values),
            "avg": sum(values) / len(values),
            "min": min(values),
            "max": max(values),
            "p50": sorted(values)[len(values) // 2],
            "p95": sorted(values)[int(len(values) * 0.95)],
            "p99": sorted(values)[int(len(values) * 0.99)]
        }

    def time_block(self, name: str):
        """Context manager for timing a block of code."""
        class Timer:
            def __init__(self, profiler, metric_name):
                self.profiler = profiler
                self.metric_name = metric_name
                self.start = None

            def __enter__(self):
                self.start = time.perf_counter()
                return self

            def __exit__(self, *args):
                elapsed = (time.perf_counter() - self.start) * 1000
                self.profiler.record_metric(self.metric_name, elapsed)

        return Timer(self, name)


@dataclass
class MemorySnapshot:
    """Memory snapshot."""
    timestamp: datetime
    total_bytes: int
    allocated_bytes: int
    peak_bytes: int
    objects: Dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "timestamp": self.timestamp.isoformat(),
            "total_bytes": self.total_bytes,
            "allocated_bytes": self.allocated_bytes,
            "peak_bytes": self.peak_bytes,
            "top_objects": dict(sorted(
                self.objects.items(),
                key=lambda x: x[1],
                reverse=True
            )[:10])
        }


class MemoryAnalyzer:
    """Memory usage analyzer."""

    def __init__(self):
        self.snapshots: List[MemorySnapshot] = []
        self.object_counts: Dict[str, int] = defaultdict(int)
        self.allocations: List[Dict[str, Any]] = []

    def take_snapshot(self) -> MemorySnapshot:
        """Take a memory snapshot."""
        import gc
        gc.collect()

        objects = defaultdict(int)
        for obj in gc.get_objects():
            obj_type = type(obj).__name__
            objects[obj_type] += 1

        snapshot = MemorySnapshot(
            timestamp=datetime.now(),
            total_bytes=sys.getsizeof(gc.get_objects()),
            allocated_bytes=0,
            peak_bytes=0,
            objects=dict(objects)
        )

        self.snapshots.append(snapshot)
        return snapshot

    def compare_snapshots(
        self,
        snapshot1: MemorySnapshot,
        snapshot2: MemorySnapshot
    ) -> Dict[str, Any]:
        """Compare two snapshots."""
        diff = {
            "time_delta": (snapshot2.timestamp - snapshot1.timestamp).total_seconds(),
            "total_delta": snapshot2.total_bytes - snapshot1.total_bytes,
            "object_changes": {}
        }

        all_types = set(snapshot1.objects.keys()) | set(snapshot2.objects.keys())
        for obj_type in all_types:
            count1 = snapshot1.objects.get(obj_type, 0)
            count2 = snapshot2.objects.get(obj_type, 0)
            if count1 != count2:
                diff["object_changes"][obj_type] = {
                    "before": count1,
                    "after": count2,
                    "delta": count2 - count1
                }

        return diff

    def find_leaks(self, threshold: int = 100) -> List[Dict[str, Any]]:
        """Find potential memory leaks."""
        if len(self.snapshots) < 2:
            return []

        leaks = []
        first = self.snapshots[0]
        last = self.snapshots[-1]

        for obj_type in last.objects:
            count1 = first.objects.get(obj_type, 0)
            count2 = last.objects.get(obj_type, 0)
            growth = count2 - count1

            if growth > threshold:
                leaks.append({
                    "type": obj_type,
                    "initial_count": count1,
                    "final_count": count2,
                    "growth": growth,
                    "growth_percent": (growth / count1 * 100) if count1 > 0 else float('inf')
                })

        return sorted(leaks, key=lambda x: x["growth"], reverse=True)

    def get_memory_trend(self) -> List[Dict[str, Any]]:
        """Get memory usage trend over time."""
        return [
            {
                "timestamp": s.timestamp.isoformat(),
                "total_bytes": s.total_bytes,
                "object_count": sum(s.objects.values())
            }
            for s in self.snapshots
        ]


@dataclass
class TraceSpan:
    """Trace span for distributed tracing."""
    trace_id: str
    span_id: str
    parent_span_id: Optional[str]
    operation_name: str
    service_name: str
    start_time: datetime
    end_time: Optional[datetime] = None
    status: str = "ok"
    tags: Dict[str, str] = field(default_factory=dict)
    logs: List[Dict[str, Any]] = field(default_factory=list)
    baggage: Dict[str, str] = field(default_factory=dict)

    @property
    def duration_ms(self) -> float:
        """Get span duration in milliseconds."""
        if self.end_time:
            return (self.end_time - self.start_time).total_seconds() * 1000
        return 0

    def finish(self, status: str = "ok") -> None:
        """Finish the span."""
        self.end_time = datetime.now()
        self.status = status

    def log(self, message: str, **kwargs) -> None:
        """Add a log entry to the span."""
        self.logs.append({
            "timestamp": datetime.now().isoformat(),
            "message": message,
            **kwargs
        })

    def set_tag(self, key: str, value: str) -> None:
        """Set a tag."""
        self.tags[key] = value

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "parent_span_id": self.parent_span_id,
            "operation_name": self.operation_name,
            "service_name": self.service_name,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration_ms": self.duration_ms,
            "status": self.status,
            "tags": self.tags,
            "logs": self.logs
        }


class TraceCollector:
    """Collect and manage distributed traces."""

    def __init__(self, service_name: str = "default"):
        self.service_name = service_name
        self.traces: Dict[str, List[TraceSpan]] = defaultdict(list)
        self.active_spans: Dict[str, TraceSpan] = {}

    def start_trace(self, operation_name: str) -> TraceSpan:
        """Start a new trace."""
        trace_id = uuid.uuid4().hex
        span_id = uuid.uuid4().hex[:16]

        span = TraceSpan(
            trace_id=trace_id,
            span_id=span_id,
            parent_span_id=None,
            operation_name=operation_name,
            service_name=self.service_name,
            start_time=datetime.now()
        )

        self.traces[trace_id].append(span)
        self.active_spans[span_id] = span
        return span

    def start_span(
        self,
        operation_name: str,
        parent: Optional[TraceSpan] = None
    ) -> TraceSpan:
        """Start a new span."""
        if parent:
            trace_id = parent.trace_id
            parent_span_id = parent.span_id
        else:
            trace_id = uuid.uuid4().hex
            parent_span_id = None

        span_id = uuid.uuid4().hex[:16]

        span = TraceSpan(
            trace_id=trace_id,
            span_id=span_id,
            parent_span_id=parent_span_id,
            operation_name=operation_name,
            service_name=self.service_name,
            start_time=datetime.now()
        )

        self.traces[trace_id].append(span)
        self.active_spans[span_id] = span
        return span

    def finish_span(self, span: TraceSpan, status: str = "ok") -> None:
        """Finish a span."""
        span.finish(status)
        if span.span_id in self.active_spans:
            del self.active_spans[span.span_id]

    def get_trace(self, trace_id: str) -> List[TraceSpan]:
        """Get all spans for a trace."""
        return self.traces.get(trace_id, [])

    def get_trace_tree(self, trace_id: str) -> Dict[str, Any]:
        """Get trace as a tree structure."""
        spans = self.get_trace(trace_id)
        if not spans:
            return {}

        span_map = {s.span_id: s for s in spans}
        root_spans = [s for s in spans if s.parent_span_id is None]

        def build_tree(span: TraceSpan) -> Dict[str, Any]:
            children = [s for s in spans if s.parent_span_id == span.span_id]
            return {
                **span.to_dict(),
                "children": [build_tree(c) for c in children]
            }

        return {
            "trace_id": trace_id,
            "spans": [build_tree(s) for s in root_spans]
        }

    def trace(self, operation_name: str):
        """Decorator to trace a function."""
        def decorator(func: Callable) -> Callable:
            def wrapper(*args, **kwargs):
                span = self.start_span(operation_name)
                try:
                    result = func(*args, **kwargs)
                    self.finish_span(span, "ok")
                    return result
                except Exception as e:
                    span.log("error", error=str(e))
                    self.finish_span(span, "error")
                    raise

            return wrapper
        return decorator

    def trace_async(self, operation_name: str):
        """Decorator to trace an async function."""
        def decorator(func: Callable) -> Callable:
            async def wrapper(*args, **kwargs):
                span = self.start_span(operation_name)
                try:
                    result = await func(*args, **kwargs)
                    self.finish_span(span, "ok")
                    return result
                except Exception as e:
                    span.log("error", error=str(e))
                    self.finish_span(span, "error")
                    raise

            return wrapper
        return decorator


class LogAggregator:
    """Aggregate and search logs."""

    def __init__(self, max_entries: int = 10000):
        self.max_entries = max_entries
        self.entries: List[LogEntry] = []
        self.sources: Set[str] = set()
        self.log_counts: Dict[LogLevel, int] = defaultdict(int)

    def add(
        self,
        level: LogLevel,
        message: str,
        source: str = "",
        context: Optional[Dict[str, Any]] = None,
        trace_id: Optional[str] = None,
        span_id: Optional[str] = None
    ) -> LogEntry:
        """Add a log entry."""
        entry = LogEntry(
            id=f"LOG-{uuid.uuid4().hex[:8]}",
            timestamp=datetime.now(),
            level=level,
            message=message,
            source=source,
            context=context or {},
            trace_id=trace_id,
            span_id=span_id
        )

        self.entries.append(entry)
        self.sources.add(source)
        self.log_counts[level] += 1

        # Trim if over limit
        if len(self.entries) > self.max_entries:
            self.entries = self.entries[-self.max_entries:]

        return entry

    def debug(self, message: str, **kwargs) -> LogEntry:
        """Log debug message."""
        return self.add(LogLevel.DEBUG, message, **kwargs)

    def info(self, message: str, **kwargs) -> LogEntry:
        """Log info message."""
        return self.add(LogLevel.INFO, message, **kwargs)

    def warning(self, message: str, **kwargs) -> LogEntry:
        """Log warning message."""
        return self.add(LogLevel.WARNING, message, **kwargs)

    def error(self, message: str, **kwargs) -> LogEntry:
        """Log error message."""
        return self.add(LogLevel.ERROR, message, **kwargs)

    def critical(self, message: str, **kwargs) -> LogEntry:
        """Log critical message."""
        return self.add(LogLevel.CRITICAL, message, **kwargs)

    def search(
        self,
        query: Optional[str] = None,
        level: Optional[LogLevel] = None,
        source: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        trace_id: Optional[str] = None,
        limit: int = 100
    ) -> List[LogEntry]:
        """Search log entries."""
        results = self.entries

        if query:
            results = [e for e in results if query.lower() in e.message.lower()]

        if level:
            results = [e for e in results if e.level == level]

        if source:
            results = [e for e in results if e.source == source]

        if start_time:
            results = [e for e in results if e.timestamp >= start_time]

        if end_time:
            results = [e for e in results if e.timestamp <= end_time]

        if trace_id:
            results = [e for e in results if e.trace_id == trace_id]

        return sorted(results, key=lambda x: x.timestamp, reverse=True)[:limit]

    def get_error_summary(self) -> Dict[str, Any]:
        """Get summary of errors."""
        errors = [e for e in self.entries if e.level in (LogLevel.ERROR, LogLevel.CRITICAL)]

        error_patterns: Dict[str, int] = defaultdict(int)
        for e in errors:
            # Simple pattern extraction
            pattern = e.message[:50] if len(e.message) > 50 else e.message
            error_patterns[pattern] += 1

        return {
            "total_errors": len(errors),
            "by_source": dict(defaultdict(int, {
                e.source: sum(1 for x in errors if x.source == e.source)
                for e in errors
            })),
            "top_patterns": dict(sorted(
                error_patterns.items(),
                key=lambda x: x[1],
                reverse=True
            )[:10]),
            "recent_errors": [e.to_dict() for e in errors[-10:]]
        }

    def get_stats(self) -> Dict[str, Any]:
        """Get log statistics."""
        return {
            "total_entries": len(self.entries),
            "by_level": {level.value: count for level, count in self.log_counts.items()},
            "sources": list(self.sources),
            "oldest": self.entries[0].timestamp.isoformat() if self.entries else None,
            "newest": self.entries[-1].timestamp.isoformat() if self.entries else None
        }

    def export(
        self,
        format: str = "json",
        level: Optional[LogLevel] = None
    ) -> str:
        """Export logs."""
        entries = self.entries
        if level:
            entries = [e for e in entries if e.level == level]

        if format == "json":
            import json
            return json.dumps([e.to_dict() for e in entries], indent=2)

        elif format == "text":
            lines = []
            for e in entries:
                lines.append(
                    f"[{e.timestamp.isoformat()}] [{e.level.value.upper()}] "
                    f"[{e.source}] {e.message}"
                )
            return "\n".join(lines)

        return ""
