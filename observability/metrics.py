"""
Prometheus Metrics Exporter

Custom metrics for application monitoring with Prometheus-compatible exporters.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime
from enum import Enum
import threading
import time


class MetricType(Enum):
    """Type of metric."""
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    SUMMARY = "summary"


@dataclass
class MetricLabel:
    """Label for a metric."""
    name: str
    value: str


@dataclass
class MetricSample:
    """A single metric sample."""
    name: str
    value: float
    labels: Dict[str, str] = field(default_factory=dict)
    timestamp: Optional[float] = None


class Counter:
    """
    A counter metric that only goes up.

    Use for: request counts, error counts, tasks completed.
    """

    def __init__(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None
    ):
        self.name = name
        self.description = description
        self.label_names = labels or []
        self._values: Dict[tuple, float] = {}
        self._lock = threading.Lock()

    def inc(self, value: float = 1.0, labels: Optional[Dict[str, str]] = None) -> None:
        """Increment the counter."""
        if value < 0:
            raise ValueError("Counter can only be incremented")

        label_key = self._label_key(labels)
        with self._lock:
            self._values[label_key] = self._values.get(label_key, 0) + value

    def _label_key(self, labels: Optional[Dict[str, str]]) -> tuple:
        """Create a hashable key from labels."""
        if not labels:
            return ()
        return tuple(sorted(labels.items()))

    def collect(self) -> List[MetricSample]:
        """Collect all samples."""
        samples = []
        with self._lock:
            for label_key, value in self._values.items():
                samples.append(MetricSample(
                    name=self.name,
                    value=value,
                    labels=dict(label_key)
                ))
        return samples


class Gauge:
    """
    A gauge metric that can go up and down.

    Use for: current values, active connections, queue sizes.
    """

    def __init__(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None
    ):
        self.name = name
        self.description = description
        self.label_names = labels or []
        self._values: Dict[tuple, float] = {}
        self._lock = threading.Lock()

    def set(self, value: float, labels: Optional[Dict[str, str]] = None) -> None:
        """Set the gauge to a value."""
        label_key = self._label_key(labels)
        with self._lock:
            self._values[label_key] = value

    def inc(self, value: float = 1.0, labels: Optional[Dict[str, str]] = None) -> None:
        """Increment the gauge."""
        label_key = self._label_key(labels)
        with self._lock:
            self._values[label_key] = self._values.get(label_key, 0) + value

    def dec(self, value: float = 1.0, labels: Optional[Dict[str, str]] = None) -> None:
        """Decrement the gauge."""
        label_key = self._label_key(labels)
        with self._lock:
            self._values[label_key] = self._values.get(label_key, 0) - value

    def _label_key(self, labels: Optional[Dict[str, str]]) -> tuple:
        """Create a hashable key from labels."""
        if not labels:
            return ()
        return tuple(sorted(labels.items()))

    def collect(self) -> List[MetricSample]:
        """Collect all samples."""
        samples = []
        with self._lock:
            for label_key, value in self._values.items():
                samples.append(MetricSample(
                    name=self.name,
                    value=value,
                    labels=dict(label_key)
                ))
        return samples


class Histogram:
    """
    A histogram metric for measuring distributions.

    Use for: request latencies, response sizes.
    """

    DEFAULT_BUCKETS = (
        0.005, 0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5,
        0.75, 1.0, 2.5, 5.0, 7.5, 10.0, float('inf')
    )

    def __init__(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None,
        buckets: Optional[tuple] = None
    ):
        self.name = name
        self.description = description
        self.label_names = labels or []
        self.buckets = buckets or self.DEFAULT_BUCKETS
        self._counts: Dict[tuple, Dict[float, int]] = {}
        self._sums: Dict[tuple, float] = {}
        self._totals: Dict[tuple, int] = {}
        self._lock = threading.Lock()

    def observe(self, value: float, labels: Optional[Dict[str, str]] = None) -> None:
        """Record an observation."""
        label_key = self._label_key(labels)

        with self._lock:
            if label_key not in self._counts:
                self._counts[label_key] = {b: 0 for b in self.buckets}
                self._sums[label_key] = 0
                self._totals[label_key] = 0

            for bucket in self.buckets:
                if value <= bucket:
                    self._counts[label_key][bucket] += 1

            self._sums[label_key] += value
            self._totals[label_key] += 1

    def _label_key(self, labels: Optional[Dict[str, str]]) -> tuple:
        """Create a hashable key from labels."""
        if not labels:
            return ()
        return tuple(sorted(labels.items()))

    def collect(self) -> List[MetricSample]:
        """Collect all samples."""
        samples = []
        with self._lock:
            for label_key in self._counts:
                labels = dict(label_key)

                # Bucket counts
                for bucket, count in self._counts[label_key].items():
                    bucket_labels = {**labels, "le": str(bucket)}
                    samples.append(MetricSample(
                        name=f"{self.name}_bucket",
                        value=count,
                        labels=bucket_labels
                    ))

                # Sum
                samples.append(MetricSample(
                    name=f"{self.name}_sum",
                    value=self._sums[label_key],
                    labels=labels
                ))

                # Count
                samples.append(MetricSample(
                    name=f"{self.name}_count",
                    value=self._totals[label_key],
                    labels=labels
                ))

        return samples


class Summary:
    """
    A summary metric for calculating quantiles.

    Use for: request latencies with quantile tracking.
    """

    def __init__(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None,
        quantiles: Optional[List[float]] = None,
        max_age_seconds: float = 600,
        window_size: int = 1000
    ):
        self.name = name
        self.description = description
        self.label_names = labels or []
        self.quantiles = quantiles or [0.5, 0.9, 0.95, 0.99]
        self.max_age_seconds = max_age_seconds
        self.window_size = window_size
        self._observations: Dict[tuple, List[tuple]] = {}
        self._lock = threading.Lock()

    def observe(self, value: float, labels: Optional[Dict[str, str]] = None) -> None:
        """Record an observation."""
        label_key = self._label_key(labels)
        now = time.time()

        with self._lock:
            if label_key not in self._observations:
                self._observations[label_key] = []

            self._observations[label_key].append((now, value))

            # Cleanup old observations
            cutoff = now - self.max_age_seconds
            self._observations[label_key] = [
                (t, v) for t, v in self._observations[label_key]
                if t > cutoff
            ][-self.window_size:]

    def _label_key(self, labels: Optional[Dict[str, str]]) -> tuple:
        """Create a hashable key from labels."""
        if not labels:
            return ()
        return tuple(sorted(labels.items()))

    def _calculate_quantile(self, values: List[float], q: float) -> float:
        """Calculate a quantile from sorted values."""
        if not values:
            return 0.0

        sorted_values = sorted(values)
        index = int(len(sorted_values) * q)
        return sorted_values[min(index, len(sorted_values) - 1)]

    def collect(self) -> List[MetricSample]:
        """Collect all samples."""
        samples = []
        now = time.time()
        cutoff = now - self.max_age_seconds

        with self._lock:
            for label_key, observations in self._observations.items():
                labels = dict(label_key)

                # Filter to window
                values = [v for t, v in observations if t > cutoff]

                if not values:
                    continue

                # Quantiles
                for q in self.quantiles:
                    quantile_labels = {**labels, "quantile": str(q)}
                    samples.append(MetricSample(
                        name=self.name,
                        value=self._calculate_quantile(values, q),
                        labels=quantile_labels
                    ))

                # Sum
                samples.append(MetricSample(
                    name=f"{self.name}_sum",
                    value=sum(values),
                    labels=labels
                ))

                # Count
                samples.append(MetricSample(
                    name=f"{self.name}_count",
                    value=len(values),
                    labels=labels
                ))

        return samples


class MetricsRegistry:
    """Registry for all application metrics."""

    def __init__(self):
        self._metrics: Dict[str, Any] = {}
        self._lock = threading.Lock()

    def counter(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None
    ) -> Counter:
        """Create or get a counter metric."""
        with self._lock:
            if name not in self._metrics:
                self._metrics[name] = Counter(name, description, labels)
            return self._metrics[name]

    def gauge(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None
    ) -> Gauge:
        """Create or get a gauge metric."""
        with self._lock:
            if name not in self._metrics:
                self._metrics[name] = Gauge(name, description, labels)
            return self._metrics[name]

    def histogram(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None,
        buckets: Optional[tuple] = None
    ) -> Histogram:
        """Create or get a histogram metric."""
        with self._lock:
            if name not in self._metrics:
                self._metrics[name] = Histogram(name, description, labels, buckets)
            return self._metrics[name]

    def summary(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None,
        quantiles: Optional[List[float]] = None
    ) -> Summary:
        """Create or get a summary metric."""
        with self._lock:
            if name not in self._metrics:
                self._metrics[name] = Summary(name, description, labels, quantiles)
            return self._metrics[name]

    def collect(self) -> List[MetricSample]:
        """Collect all metrics."""
        samples = []
        with self._lock:
            for metric in self._metrics.values():
                samples.extend(metric.collect())
        return samples


class MetricsExporter:
    """Export metrics in Prometheus format."""

    def __init__(self, registry: MetricsRegistry):
        self.registry = registry

    def export(self) -> str:
        """Export all metrics in Prometheus text format."""
        lines = []
        samples = self.registry.collect()

        for sample in samples:
            labels_str = ""
            if sample.labels:
                label_pairs = [f'{k}="{v}"' for k, v in sample.labels.items()]
                labels_str = "{" + ",".join(label_pairs) + "}"

            line = f"{sample.name}{labels_str} {sample.value}"
            if sample.timestamp:
                line += f" {int(sample.timestamp * 1000)}"

            lines.append(line)

        return "\n".join(lines)


# Global registry
metrics_registry = MetricsRegistry()


# Pre-defined application metrics
class ApplicationMetrics:
    """Pre-defined metrics for the BA Agent application."""

    def __init__(self, registry: Optional[MetricsRegistry] = None):
        self.registry = registry or metrics_registry

        # Request metrics
        self.http_requests_total = self.registry.counter(
            "ba_agent_http_requests_total",
            "Total HTTP requests",
            labels=["method", "endpoint", "status"]
        )

        self.http_request_duration = self.registry.histogram(
            "ba_agent_http_request_duration_seconds",
            "HTTP request duration in seconds",
            labels=["method", "endpoint"],
            buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, float('inf'))
        )

        # Agent metrics
        self.agent_tasks_total = self.registry.counter(
            "ba_agent_tasks_total",
            "Total agent tasks",
            labels=["agent_type", "status"]
        )

        self.agent_task_duration = self.registry.histogram(
            "ba_agent_task_duration_seconds",
            "Agent task duration in seconds",
            labels=["agent_type"],
            buckets=(1.0, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0, 600.0, float('inf'))
        )

        self.active_agents = self.registry.gauge(
            "ba_agent_active_agents",
            "Number of active agents",
            labels=["agent_type"]
        )

        # Workflow metrics
        self.workflow_executions_total = self.registry.counter(
            "ba_agent_workflow_executions_total",
            "Total workflow executions",
            labels=["workflow_name", "status"]
        )

        self.workflow_duration = self.registry.histogram(
            "ba_agent_workflow_duration_seconds",
            "Workflow execution duration",
            labels=["workflow_name"],
            buckets=(10.0, 30.0, 60.0, 120.0, 300.0, 600.0, 1800.0, 3600.0, float('inf'))
        )

        self.workflow_steps_completed = self.registry.counter(
            "ba_agent_workflow_steps_completed_total",
            "Total workflow steps completed",
            labels=["workflow_name", "step_name"]
        )

        # Queue metrics
        self.queue_size = self.registry.gauge(
            "ba_agent_queue_size",
            "Current queue size",
            labels=["queue_name"]
        )

        self.queue_processing_time = self.registry.summary(
            "ba_agent_queue_processing_seconds",
            "Queue message processing time",
            labels=["queue_name"]
        )

        # LLM metrics
        self.llm_requests_total = self.registry.counter(
            "ba_agent_llm_requests_total",
            "Total LLM API requests",
            labels=["provider", "model", "status"]
        )

        self.llm_tokens_used = self.registry.counter(
            "ba_agent_llm_tokens_total",
            "Total LLM tokens used",
            labels=["provider", "model", "token_type"]
        )

        self.llm_latency = self.registry.histogram(
            "ba_agent_llm_latency_seconds",
            "LLM API latency",
            labels=["provider", "model"],
            buckets=(0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 30.0, 60.0, float('inf'))
        )

        # Database metrics
        self.db_connections_active = self.registry.gauge(
            "ba_agent_db_connections_active",
            "Active database connections"
        )

        self.db_query_duration = self.registry.histogram(
            "ba_agent_db_query_duration_seconds",
            "Database query duration",
            labels=["query_type"],
            buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, float('inf'))
        )

        # Error metrics
        self.errors_total = self.registry.counter(
            "ba_agent_errors_total",
            "Total errors",
            labels=["error_type", "component"]
        )


# Global application metrics
app_metrics = ApplicationMetrics()
