"""
Observability Stack

OpenTelemetry integration, Prometheus metrics, Grafana dashboards,
and alerting configuration.
"""

from .telemetry import (
    TelemetryManager,
    Tracer,
    Meter,
    Logger,
    SpanKind,
    trace,
    meter,
    logger,
)

from .metrics import (
    MetricsExporter,
    Counter,
    Gauge,
    Histogram,
    Summary,
    MetricsRegistry,
)

from .alerting import (
    AlertManager,
    AlertRule,
    AlertSeverity,
    AlertChannel,
)

from .predictive_alerting import (
    PredictiveAlertingEngine,
    Alert,
    AlertRule as PredictiveAlertRule,
    AlertState,
    PredictedAnomaly,
    MetricSeries,
    TrendPredictor,
    predictive_alerting,
)

__all__ = [
    # Telemetry
    "TelemetryManager",
    "Tracer",
    "Meter",
    "Logger",
    "SpanKind",
    "trace",
    "meter",
    "logger",
    # Metrics
    "MetricsExporter",
    "Counter",
    "Gauge",
    "Histogram",
    "Summary",
    "MetricsRegistry",
    # Alerting
    "AlertManager",
    "AlertRule",
    "AlertSeverity",
    "AlertChannel",
    # Predictive Alerting
    "PredictiveAlertingEngine",
    "Alert",
    "PredictiveAlertRule",
    "AlertState",
    "PredictedAnomaly",
    "MetricSeries",
    "TrendPredictor",
    "predictive_alerting",
]
