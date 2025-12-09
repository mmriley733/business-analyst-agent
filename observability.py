"""
Monitoring & Observability Module (Phase 7.4)

Provides structured logging, Prometheus metrics, distributed tracing,
and alerting for the AI Agent Suite.
"""

import json
import time
import uuid
import logging
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict, Any, Callable, TextIO
from threading import RLock
from contextlib import contextmanager
import sys


# =============================================================================
# Structured Logger
# =============================================================================

class StructuredLogger:
    """Structured logger with correlation ID support."""

    def __init__(
        self,
        name: str,
        stream: Optional[TextIO] = None,
        level: str = "INFO",
        format: str = "text"
    ):
        """Initialize structured logger.

        Args:
            name: Logger name
            stream: Output stream (default: stderr)
            level: Log level (DEBUG, INFO, WARNING, ERROR)
            format: Output format (text, json)
        """
        self.name = name
        self.stream = stream or sys.stderr
        self.level = level.upper()
        self.format = format
        self._context: Dict[str, Any] = {}
        self._context_stack: List[Dict[str, Any]] = []
        self._lock = RLock()

        self._levels = {
            "DEBUG": 10,
            "INFO": 20,
            "WARNING": 30,
            "ERROR": 40
        }

    def _should_log(self, level: str) -> bool:
        """Check if message should be logged."""
        return self._levels.get(level, 0) >= self._levels.get(self.level, 0)

    def _format_message(self, level: str, message: str, **kwargs) -> str:
        """Format log message."""
        timestamp = datetime.now().isoformat()

        if self.format == "json":
            log_data = {
                "timestamp": timestamp,
                "level": level,
                "logger": self.name,
                "message": message,
                **self._context,
                **kwargs
            }
            return json.dumps(log_data)
        else:
            # Text format
            parts = [f"{timestamp} [{level}] {self.name}: {message}"]

            # Add correlation ID if present
            correlation_id = kwargs.get("correlation_id") or self._context.get("correlation_id")
            if correlation_id:
                parts.append(f"[correlation_id={correlation_id}]")

            # Add extra data
            extra = {**self._context, **kwargs}
            extra.pop("correlation_id", None)
            if extra:
                parts.append(str(extra))

            return " ".join(parts)

    def _log(self, level: str, message: str, **kwargs) -> None:
        """Write log message."""
        if not self._should_log(level):
            return

        with self._lock:
            formatted = self._format_message(level, message, **kwargs)
            self.stream.write(formatted + "\n")
            self.stream.flush()

    def debug(self, message: str, **kwargs) -> None:
        """Log debug message."""
        self._log("DEBUG", message, **kwargs)

    def info(self, message: str, **kwargs) -> None:
        """Log info message."""
        self._log("INFO", message, **kwargs)

    def warning(self, message: str, **kwargs) -> None:
        """Log warning message."""
        self._log("WARNING", message, **kwargs)

    def error(self, message: str, **kwargs) -> None:
        """Log error message."""
        self._log("ERROR", message, **kwargs)

    @contextmanager
    def context(self, **kwargs):
        """Add context to logs within this block."""
        with self._lock:
            self._context_stack.append(self._context.copy())
            self._context.update(kwargs)
        try:
            yield
        finally:
            with self._lock:
                self._context = self._context_stack.pop()


# =============================================================================
# Metrics Registry
# =============================================================================

class Counter:
    """Counter metric."""

    def __init__(self, name: str, description: str, label_names: List[str] = None):
        self.name = name
        self.description = description
        self.label_names = label_names or []
        self._value = 0.0
        self._labeled_values: Dict[tuple, float] = {}
        self._lock = RLock()

    def inc(self, amount: float = 1) -> None:
        """Increment counter."""
        with self._lock:
            self._value += amount

    def value(self) -> float:
        """Get counter value."""
        with self._lock:
            return self._value

    def labels(self, **kwargs) -> 'LabeledCounter':
        """Get labeled counter."""
        key = tuple(sorted(kwargs.items()))
        return LabeledCounter(self, key)


class LabeledCounter:
    """Counter with specific label values."""

    def __init__(self, counter: Counter, label_key: tuple):
        self._counter = counter
        self._label_key = label_key

    def inc(self, amount: float = 1) -> None:
        """Increment labeled counter."""
        with self._counter._lock:
            if self._label_key not in self._counter._labeled_values:
                self._counter._labeled_values[self._label_key] = 0
            self._counter._labeled_values[self._label_key] += amount

    def value(self) -> float:
        """Get labeled counter value."""
        with self._counter._lock:
            return self._counter._labeled_values.get(self._label_key, 0)


class Gauge:
    """Gauge metric."""

    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
        self._value = 0.0
        self._lock = RLock()

    def set(self, value: float) -> None:
        """Set gauge value."""
        with self._lock:
            self._value = value

    def inc(self, amount: float = 1) -> None:
        """Increment gauge."""
        with self._lock:
            self._value += amount

    def dec(self, amount: float = 1) -> None:
        """Decrement gauge."""
        with self._lock:
            self._value -= amount

    def value(self) -> float:
        """Get gauge value."""
        with self._lock:
            return self._value


class Histogram:
    """Histogram metric."""

    def __init__(self, name: str, description: str, buckets: List[float] = None):
        self.name = name
        self.description = description
        self.buckets = buckets or [0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10]
        self._observations: List[float] = []
        self._lock = RLock()

    def observe(self, value: float) -> None:
        """Record observation."""
        with self._lock:
            self._observations.append(value)

    def stats(self) -> Dict[str, float]:
        """Get histogram statistics."""
        with self._lock:
            if not self._observations:
                return {"count": 0, "sum": 0, "avg": 0}

            return {
                "count": len(self._observations),
                "sum": sum(self._observations),
                "avg": sum(self._observations) / len(self._observations)
            }


class MetricsRegistry:
    """Registry for Prometheus-style metrics."""

    def __init__(self):
        self._counters: Dict[str, Counter] = {}
        self._gauges: Dict[str, Gauge] = {}
        self._histograms: Dict[str, Histogram] = {}
        self._lock = RLock()

    def counter(self, name: str, description: str, labels: List[str] = None) -> Counter:
        """Create or get counter."""
        with self._lock:
            if name not in self._counters:
                self._counters[name] = Counter(name, description, label_names=labels)
            return self._counters[name]

    def gauge(self, name: str, description: str) -> Gauge:
        """Create or get gauge."""
        with self._lock:
            if name not in self._gauges:
                self._gauges[name] = Gauge(name, description)
            return self._gauges[name]

    def histogram(self, name: str, description: str, buckets: List[float] = None) -> Histogram:
        """Create or get histogram."""
        with self._lock:
            if name not in self._histograms:
                self._histograms[name] = Histogram(name, description, buckets)
            return self._histograms[name]

    def export_prometheus(self) -> str:
        """Export metrics in Prometheus format."""
        lines = []

        with self._lock:
            # Counters
            for name, counter in self._counters.items():
                lines.append(f"# HELP {name} {counter.description}")
                lines.append(f"# TYPE {name} counter")

                if counter._labeled_values:
                    for label_key, value in counter._labeled_values.items():
                        label_str = ",".join(f'{k}="{v}"' for k, v in label_key)
                        lines.append(f"{name}{{{label_str}}} {value}")
                else:
                    lines.append(f"{name} {counter.value()}")

            # Gauges
            for name, gauge in self._gauges.items():
                lines.append(f"# HELP {name} {gauge.description}")
                lines.append(f"# TYPE {name} gauge")
                lines.append(f"{name} {gauge.value()}")

            # Histograms
            for name, histogram in self._histograms.items():
                lines.append(f"# HELP {name} {histogram.description}")
                lines.append(f"# TYPE {name} histogram")
                stats = histogram.stats()
                lines.append(f"{name}_count {stats['count']}")
                lines.append(f"{name}_sum {stats['sum']}")

        return "\n".join(lines)


# =============================================================================
# Distributed Tracing
# =============================================================================

@dataclass
class Span:
    """A trace span."""
    trace_id: str
    span_id: str
    operation_name: str
    parent_id: Optional[str] = None
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None
    duration: float = 0.0
    tags: Dict[str, Any] = field(default_factory=dict)
    logs: List[Dict[str, Any]] = field(default_factory=list)

    def set_tag(self, key: str, value: Any) -> None:
        """Set span tag."""
        self.tags[key] = value

    def log(self, message: str, level: str = "info") -> None:
        """Add log entry to span."""
        self.logs.append({
            "timestamp": time.time(),
            "level": level,
            "message": message
        })

    def finish(self) -> None:
        """Finish the span."""
        self.end_time = time.time()
        self.duration = self.end_time - self.start_time


class Tracer:
    """Distributed tracer."""

    def __init__(self, service_name: str):
        """Initialize tracer.

        Args:
            service_name: Name of the service being traced
        """
        self.service_name = service_name
        self._spans: List[Span] = []
        self._lock = RLock()

    def start_span(self, operation_name: str, parent: Optional[Span] = None) -> Span:
        """Start a new span.

        Args:
            operation_name: Name of the operation
            parent: Optional parent span

        Returns:
            New span
        """
        with self._lock:
            if parent:
                trace_id = parent.trace_id
                parent_id = parent.span_id
            else:
                trace_id = uuid.uuid4().hex
                parent_id = None

            span = Span(
                trace_id=trace_id,
                span_id=uuid.uuid4().hex[:16],
                operation_name=operation_name,
                parent_id=parent_id
            )

            self._spans.append(span)
            return span

    @contextmanager
    def span(self, operation_name: str, parent: Optional[Span] = None):
        """Context manager for spans."""
        span = self.start_span(operation_name, parent)
        try:
            yield span
        finally:
            span.finish()

    def get_spans(self) -> List[Span]:
        """Get all recorded spans."""
        with self._lock:
            return list(self._spans)


# =============================================================================
# Alerting
# =============================================================================

@dataclass
class AlertRule:
    """Alert rule definition."""
    name: str
    condition: Callable[[Dict[str, Any]], bool]
    severity: str = "warning"
    description: str = ""


@dataclass
class Alert:
    """Triggered alert."""
    rule_name: str
    severity: str
    triggered_at: datetime = field(default_factory=datetime.now)
    metrics: Dict[str, Any] = field(default_factory=dict)


class Alerter:
    """Alert manager."""

    def __init__(self):
        self._rules: Dict[str, AlertRule] = {}
        self._handlers: List[Callable[[Alert], None]] = []
        self._lock = RLock()

    def register_rule(self, rule: AlertRule) -> None:
        """Register alert rule."""
        with self._lock:
            self._rules[rule.name] = rule

    def list_rules(self) -> List[str]:
        """List rule names."""
        with self._lock:
            return list(self._rules.keys())

    def on_alert(self, handler: Callable[[Alert], None]) -> None:
        """Register alert handler."""
        with self._lock:
            self._handlers.append(handler)

    def evaluate(self, metrics: Dict[str, Any]) -> List[Alert]:
        """Evaluate rules against metrics.

        Args:
            metrics: Current metrics values

        Returns:
            List of triggered alerts
        """
        alerts = []

        with self._lock:
            for name, rule in self._rules.items():
                try:
                    if rule.condition(metrics):
                        alert = Alert(
                            rule_name=name,
                            severity=rule.severity,
                            metrics=metrics
                        )
                        alerts.append(alert)

                        # Call handlers
                        for handler in self._handlers:
                            handler(alert)
                except Exception:
                    pass  # Don't let rule evaluation errors crash

        return alerts


class WorkflowMonitor:
    """Monitors workflow execution."""

    def __init__(self, alerter: Optional[Alerter] = None):
        self.alerter = alerter
        self._failures = 0
        self._successes = 0
        self._lock = RLock()

    def record_failure(self, workflow: str, error: str) -> None:
        """Record workflow failure."""
        with self._lock:
            self._failures += 1

    def record_success(self, workflow: str) -> None:
        """Record workflow success."""
        with self._lock:
            self._successes += 1

    def get_metrics(self) -> Dict[str, Any]:
        """Get current metrics."""
        with self._lock:
            return {
                "workflow_failures": self._failures,
                "workflow_successes": self._successes,
                "workflow_total": self._failures + self._successes
            }


# =============================================================================
# Integration Helpers
# =============================================================================

class InstrumentedTaskQueue:
    """Task queue wrapper with metrics."""

    def __init__(self, queue, registry: MetricsRegistry):
        self._queue = queue
        self._registry = registry
        self._enqueued = registry.counter("tasks_enqueued_total", "Total tasks enqueued")
        self._dequeued = registry.counter("tasks_dequeued_total", "Total tasks dequeued")

    def enqueue(self, task) -> None:
        """Enqueue task with metrics."""
        self._queue.enqueue(task)
        self._enqueued.inc()

    def dequeue(self):
        """Dequeue task with metrics."""
        task = self._queue.dequeue()
        if task:
            self._dequeued.inc()
        return task

    def __getattr__(self, name):
        """Proxy other methods to underlying queue."""
        return getattr(self._queue, name)


def instrument_task_queue(queue, registry: MetricsRegistry) -> InstrumentedTaskQueue:
    """Wrap task queue with metrics instrumentation."""
    return InstrumentedTaskQueue(queue, registry)


class InstrumentedWorkflowEngine:
    """Workflow engine wrapper with tracing."""

    def __init__(self, engine, tracer: Tracer):
        self._engine = engine
        self._tracer = tracer

    def register_workflow(self, workflow) -> None:
        """Register workflow."""
        self._engine.register_workflow(workflow)

    def start(self, workflow_name: str, context: Optional[Dict] = None) -> str:
        """Start workflow with tracing."""
        with self._tracer.span(f"workflow:{workflow_name}") as span:
            span.set_tag("workflow.name", workflow_name)
            exec_id = self._engine.start(workflow_name, context)
            span.set_tag("execution.id", exec_id)
            return exec_id

    def __getattr__(self, name):
        """Proxy other methods to underlying engine."""
        return getattr(self._engine, name)


def instrument_workflow_engine(engine, tracer: Tracer) -> InstrumentedWorkflowEngine:
    """Wrap workflow engine with tracing instrumentation."""
    return InstrumentedWorkflowEngine(engine, tracer)


def create_observability_middleware(app, registry: MetricsRegistry, tracer: Tracer):
    """Add observability middleware to FastAPI app."""
    from fastapi import Request
    from starlette.middleware.base import BaseHTTPMiddleware

    requests_counter = registry.counter("http_requests_total", "Total HTTP requests", labels=["method", "path"])
    request_duration = registry.histogram("http_request_duration_seconds", "Request duration")

    class ObservabilityMiddleware(BaseHTTPMiddleware):
        async def dispatch(self, request: Request, call_next):
            start = time.time()

            with tracer.span(f"{request.method} {request.url.path}") as span:
                span.set_tag("http.method", request.method)
                span.set_tag("http.url", str(request.url))

                response = await call_next(request)

                span.set_tag("http.status_code", response.status_code)

            duration = time.time() - start
            requests_counter.labels(method=request.method, path=request.url.path).inc()
            request_duration.observe(duration)

            return response

    app.add_middleware(ObservabilityMiddleware)
    return app


# =============================================================================
# CLI
# =============================================================================

def main():
    """CLI entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Observability Tools")
    subparsers = parser.add_subparsers(dest="command")

    # Demo command
    subparsers.add_parser("demo", help="Run demo")

    args = parser.parse_args()

    if args.command == "demo":
        print("=== Observability Demo ===\n")

        # Structured logging
        logger = StructuredLogger(name="demo", format="json")
        logger.info("Starting demo", correlation_id="demo-123")

        with logger.context(user="demo-user"):
            logger.info("Inside context")

        # Metrics
        registry = MetricsRegistry()
        counter = registry.counter("demo_requests", "Demo requests")
        counter.inc(5)

        gauge = registry.gauge("demo_active", "Demo active")
        gauge.set(3)

        print("\nPrometheus metrics:")
        print(registry.export_prometheus())

        # Tracing
        tracer = Tracer(service_name="demo")
        with tracer.span("demo-operation") as span:
            span.set_tag("demo", True)
            time.sleep(0.1)

        print(f"\nSpans recorded: {len(tracer.get_spans())}")

        # Alerting
        alerter = Alerter()
        alerter.register_rule(AlertRule(
            name="high-count",
            condition=lambda m: m.get("count", 0) > 3,
            severity="warning"
        ))

        alerts = alerter.evaluate({"count": 5})
        print(f"Alerts triggered: {len(alerts)}")

        print("\n=== Demo Complete ===")

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
