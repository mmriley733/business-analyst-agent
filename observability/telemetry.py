"""
OpenTelemetry Integration

Unified tracing, metrics, and logging with OpenTelemetry.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Union
from enum import Enum
from datetime import datetime
from contextlib import contextmanager
import uuid
import time
import functools
import asyncio


class SpanKind(Enum):
    """OpenTelemetry span kinds."""
    INTERNAL = "internal"
    SERVER = "server"
    CLIENT = "client"
    PRODUCER = "producer"
    CONSUMER = "consumer"


class SpanStatus(Enum):
    """Span status codes."""
    UNSET = "unset"
    OK = "ok"
    ERROR = "error"


@dataclass
class SpanContext:
    """Span context for distributed tracing."""
    trace_id: str
    span_id: str
    trace_flags: int = 1
    trace_state: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "trace_flags": self.trace_flags,
            "trace_state": self.trace_state,
        }


@dataclass
class Span:
    """OpenTelemetry-compatible span."""
    name: str
    context: SpanContext
    parent_context: Optional[SpanContext] = None
    kind: SpanKind = SpanKind.INTERNAL
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    status: SpanStatus = SpanStatus.UNSET
    status_message: str = ""
    attributes: Dict[str, Any] = field(default_factory=dict)
    events: List[Dict[str, Any]] = field(default_factory=list)
    links: List[SpanContext] = field(default_factory=list)

    def set_attribute(self, key: str, value: Any) -> None:
        """Set a span attribute."""
        self.attributes[key] = value

    def set_attributes(self, attributes: Dict[str, Any]) -> None:
        """Set multiple attributes."""
        self.attributes.update(attributes)

    def add_event(self, name: str, attributes: Optional[Dict[str, Any]] = None) -> None:
        """Add an event to the span."""
        self.events.append({
            "name": name,
            "timestamp": datetime.now().isoformat(),
            "attributes": attributes or {}
        })

    def set_status(self, status: SpanStatus, message: str = "") -> None:
        """Set span status."""
        self.status = status
        self.status_message = message

    def record_exception(self, exception: Exception) -> None:
        """Record an exception."""
        self.add_event("exception", {
            "exception.type": type(exception).__name__,
            "exception.message": str(exception),
        })
        self.set_status(SpanStatus.ERROR, str(exception))

    def end(self) -> None:
        """End the span."""
        self.end_time = datetime.now()

    @property
    def duration_ms(self) -> float:
        """Get span duration in milliseconds."""
        if self.end_time:
            return (self.end_time - self.start_time).total_seconds() * 1000
        return 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to OTLP-compatible dictionary."""
        return {
            "name": self.name,
            "context": self.context.to_dict(),
            "parent_span_id": self.parent_context.span_id if self.parent_context else None,
            "kind": self.kind.value,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration_ms": self.duration_ms,
            "status": {
                "code": self.status.value,
                "message": self.status_message
            },
            "attributes": self.attributes,
            "events": self.events,
        }


class Tracer:
    """OpenTelemetry-compatible tracer."""

    def __init__(self, name: str, version: str = "1.0.0"):
        self.name = name
        self.version = version
        self.spans: List[Span] = []
        self._current_span: Optional[Span] = None
        self._exporters: List[Callable[[Span], None]] = []

    def add_exporter(self, exporter: Callable[[Span], None]) -> None:
        """Add a span exporter."""
        self._exporters.append(exporter)

    def _generate_trace_id(self) -> str:
        """Generate a trace ID."""
        return uuid.uuid4().hex

    def _generate_span_id(self) -> str:
        """Generate a span ID."""
        return uuid.uuid4().hex[:16]

    def start_span(
        self,
        name: str,
        kind: SpanKind = SpanKind.INTERNAL,
        attributes: Optional[Dict[str, Any]] = None,
        parent: Optional[Span] = None
    ) -> Span:
        """Start a new span."""
        parent = parent or self._current_span

        if parent:
            context = SpanContext(
                trace_id=parent.context.trace_id,
                span_id=self._generate_span_id()
            )
            parent_context = parent.context
        else:
            context = SpanContext(
                trace_id=self._generate_trace_id(),
                span_id=self._generate_span_id()
            )
            parent_context = None

        span = Span(
            name=name,
            context=context,
            parent_context=parent_context,
            kind=kind,
            attributes=attributes or {}
        )

        self.spans.append(span)
        self._current_span = span
        return span

    def end_span(self, span: Span) -> None:
        """End a span and export it."""
        span.end()
        if span.status == SpanStatus.UNSET:
            span.set_status(SpanStatus.OK)

        for exporter in self._exporters:
            try:
                exporter(span)
            except Exception:
                pass

        if self._current_span == span:
            self._current_span = None

    @contextmanager
    def start_as_current_span(
        self,
        name: str,
        kind: SpanKind = SpanKind.INTERNAL,
        attributes: Optional[Dict[str, Any]] = None
    ):
        """Context manager for spans."""
        span = self.start_span(name, kind, attributes)
        try:
            yield span
        except Exception as e:
            span.record_exception(e)
            raise
        finally:
            self.end_span(span)

    def get_current_span(self) -> Optional[Span]:
        """Get the current active span."""
        return self._current_span


class Meter:
    """OpenTelemetry-compatible meter for metrics."""

    def __init__(self, name: str, version: str = "1.0.0"):
        self.name = name
        self.version = version
        self.instruments: Dict[str, Any] = {}

    def create_counter(
        self,
        name: str,
        description: str = "",
        unit: str = ""
    ) -> "Counter":
        """Create a counter instrument."""
        counter = Counter(name, description, unit)
        self.instruments[name] = counter
        return counter

    def create_up_down_counter(
        self,
        name: str,
        description: str = "",
        unit: str = ""
    ) -> "UpDownCounter":
        """Create an up/down counter."""
        counter = UpDownCounter(name, description, unit)
        self.instruments[name] = counter
        return counter

    def create_histogram(
        self,
        name: str,
        description: str = "",
        unit: str = "",
        boundaries: Optional[List[float]] = None
    ) -> "Histogram":
        """Create a histogram instrument."""
        histogram = Histogram(name, description, unit, boundaries)
        self.instruments[name] = histogram
        return histogram

    def create_gauge(
        self,
        name: str,
        description: str = "",
        unit: str = ""
    ) -> "Gauge":
        """Create a gauge instrument."""
        gauge = Gauge(name, description, unit)
        self.instruments[name] = gauge
        return gauge


@dataclass
class Counter:
    """Counter metric instrument."""
    name: str
    description: str = ""
    unit: str = ""
    _value: float = 0.0
    _labels: Dict[str, Dict[str, float]] = field(default_factory=dict)

    def add(self, value: float, labels: Optional[Dict[str, str]] = None) -> None:
        """Add to the counter."""
        if value < 0:
            raise ValueError("Counter value must be non-negative")

        if labels:
            key = str(sorted(labels.items()))
            if key not in self._labels:
                self._labels[key] = {"value": 0.0, "labels": labels}
            self._labels[key]["value"] += value
        else:
            self._value += value

    def get(self, labels: Optional[Dict[str, str]] = None) -> float:
        """Get counter value."""
        if labels:
            key = str(sorted(labels.items()))
            return self._labels.get(key, {}).get("value", 0.0)
        return self._value


@dataclass
class UpDownCounter:
    """Up/down counter instrument."""
    name: str
    description: str = ""
    unit: str = ""
    _value: float = 0.0

    def add(self, value: float, labels: Optional[Dict[str, str]] = None) -> None:
        """Add (or subtract) from the counter."""
        self._value += value

    def get(self) -> float:
        """Get counter value."""
        return self._value


@dataclass
class Histogram:
    """Histogram metric instrument."""
    name: str
    description: str = ""
    unit: str = ""
    boundaries: List[float] = field(default_factory=lambda: [
        0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10
    ])
    _values: List[float] = field(default_factory=list)
    _sum: float = 0.0
    _count: int = 0
    _buckets: Dict[float, int] = field(default_factory=dict)

    def __post_init__(self):
        for boundary in self.boundaries:
            self._buckets[boundary] = 0
        self._buckets[float('inf')] = 0

    def record(self, value: float, labels: Optional[Dict[str, str]] = None) -> None:
        """Record a value."""
        self._values.append(value)
        self._sum += value
        self._count += 1

        for boundary in sorted(self._buckets.keys()):
            if value <= boundary:
                self._buckets[boundary] += 1

    def get_statistics(self) -> Dict[str, Any]:
        """Get histogram statistics."""
        if not self._values:
            return {"count": 0, "sum": 0, "min": 0, "max": 0, "avg": 0}

        return {
            "count": self._count,
            "sum": self._sum,
            "min": min(self._values),
            "max": max(self._values),
            "avg": self._sum / self._count if self._count > 0 else 0,
            "buckets": dict(self._buckets)
        }


@dataclass
class Gauge:
    """Gauge metric instrument."""
    name: str
    description: str = ""
    unit: str = ""
    _value: float = 0.0
    _callback: Optional[Callable[[], float]] = None

    def set(self, value: float, labels: Optional[Dict[str, str]] = None) -> None:
        """Set gauge value."""
        self._value = value

    def get(self) -> float:
        """Get gauge value."""
        if self._callback:
            return self._callback()
        return self._value

    def set_callback(self, callback: Callable[[], float]) -> None:
        """Set callback for async gauge."""
        self._callback = callback


class Logger:
    """Structured logger with OpenTelemetry integration."""

    def __init__(self, name: str):
        self.name = name
        self._handlers: List[Callable[[Dict], None]] = []

    def add_handler(self, handler: Callable[[Dict], None]) -> None:
        """Add a log handler."""
        self._handlers.append(handler)

    def _log(
        self,
        level: str,
        message: str,
        attributes: Optional[Dict[str, Any]] = None,
        span: Optional[Span] = None
    ) -> None:
        """Internal log method."""
        record = {
            "timestamp": datetime.now().isoformat(),
            "level": level,
            "logger": self.name,
            "message": message,
            "attributes": attributes or {}
        }

        if span:
            record["trace_id"] = span.context.trace_id
            record["span_id"] = span.context.span_id

        for handler in self._handlers:
            try:
                handler(record)
            except Exception:
                pass

    def debug(self, message: str, **kwargs) -> None:
        self._log("DEBUG", message, kwargs)

    def info(self, message: str, **kwargs) -> None:
        self._log("INFO", message, kwargs)

    def warning(self, message: str, **kwargs) -> None:
        self._log("WARNING", message, kwargs)

    def error(self, message: str, **kwargs) -> None:
        self._log("ERROR", message, kwargs)

    def critical(self, message: str, **kwargs) -> None:
        self._log("CRITICAL", message, kwargs)


class TelemetryManager:
    """
    Central manager for all telemetry.

    Provides unified configuration for tracing, metrics, and logging.
    """

    def __init__(
        self,
        service_name: str,
        service_version: str = "1.0.0",
        environment: str = "development"
    ):
        self.service_name = service_name
        self.service_version = service_version
        self.environment = environment

        self.tracer = Tracer(service_name, service_version)
        self.meter = Meter(service_name, service_version)
        self.logger = Logger(service_name)

        # Resource attributes
        self.resource_attributes = {
            "service.name": service_name,
            "service.version": service_version,
            "deployment.environment": environment,
        }

    def configure_otlp_exporter(
        self,
        endpoint: str,
        headers: Optional[Dict[str, str]] = None
    ) -> None:
        """Configure OTLP exporter (placeholder for actual implementation)."""
        # In production, this would configure actual OTLP exporters
        pass

    def configure_jaeger_exporter(self, endpoint: str) -> None:
        """Configure Jaeger exporter."""
        pass

    def configure_prometheus_exporter(self, port: int = 9090) -> None:
        """Configure Prometheus exporter."""
        pass

    def get_tracer(self, name: Optional[str] = None) -> Tracer:
        """Get a tracer instance."""
        if name:
            return Tracer(name, self.service_version)
        return self.tracer

    def get_meter(self, name: Optional[str] = None) -> Meter:
        """Get a meter instance."""
        if name:
            return Meter(name, self.service_version)
        return self.meter

    def get_logger(self, name: Optional[str] = None) -> Logger:
        """Get a logger instance."""
        if name:
            return Logger(name)
        return self.logger


# Decorators for instrumentation

def trace(
    name: Optional[str] = None,
    kind: SpanKind = SpanKind.INTERNAL,
    attributes: Optional[Dict[str, Any]] = None
):
    """Decorator to trace a function."""
    def decorator(func: Callable):
        span_name = name or func.__name__

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            tracer = _get_global_tracer()
            with tracer.start_as_current_span(span_name, kind, attributes) as span:
                try:
                    result = func(*args, **kwargs)
                    return result
                except Exception as e:
                    span.record_exception(e)
                    raise

        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            tracer = _get_global_tracer()
            with tracer.start_as_current_span(span_name, kind, attributes) as span:
                try:
                    result = await func(*args, **kwargs)
                    return result
                except Exception as e:
                    span.record_exception(e)
                    raise

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


def meter(
    metric_name: str,
    metric_type: str = "counter",
    labels: Optional[Dict[str, str]] = None
):
    """Decorator to record metrics for a function."""
    def decorator(func: Callable):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start = time.time()
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start
                # Record metrics
                return result
            except Exception as e:
                raise

        return wrapper
    return decorator


def logger(level: str = "info"):
    """Decorator to log function calls."""
    def decorator(func: Callable):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            log = _get_global_logger()
            log.info(f"Calling {func.__name__}", args=str(args)[:100])
            try:
                result = func(*args, **kwargs)
                log.info(f"Completed {func.__name__}")
                return result
            except Exception as e:
                log.error(f"Error in {func.__name__}: {e}")
                raise

        return wrapper
    return decorator


# Global instances
_global_telemetry: Optional[TelemetryManager] = None


def init_telemetry(
    service_name: str,
    service_version: str = "1.0.0",
    environment: str = "development"
) -> TelemetryManager:
    """Initialize global telemetry."""
    global _global_telemetry
    _global_telemetry = TelemetryManager(service_name, service_version, environment)
    return _global_telemetry


def _get_global_tracer() -> Tracer:
    """Get global tracer."""
    if _global_telemetry:
        return _global_telemetry.tracer
    return Tracer("default")


def _get_global_logger() -> Logger:
    """Get global logger."""
    if _global_telemetry:
        return _global_telemetry.logger
    return Logger("default")
