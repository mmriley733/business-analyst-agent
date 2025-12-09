"""
Predictive Alerting System
Owner: Nova (SRE Agent)

ML-based alerting that predicts issues before they become incidents.
Fulfills Nova's wishlist item for proactive incident prevention.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple, Callable
import statistics
import math
import uuid


class AlertSeverity(Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AlertState(Enum):
    """Alert states."""
    PENDING = "pending"        # Predicted but not yet occurred
    FIRING = "firing"          # Currently active
    RESOLVED = "resolved"      # Issue resolved
    ACKNOWLEDGED = "acknowledged"  # Acknowledged by operator
    SUPPRESSED = "suppressed"  # Suppressed due to maintenance


class PredictionConfidence(Enum):
    """Confidence levels for predictions."""
    LOW = "low"          # < 50%
    MEDIUM = "medium"    # 50-75%
    HIGH = "high"        # 75-90%
    VERY_HIGH = "very_high"  # > 90%


@dataclass
class MetricDataPoint:
    """A single metric data point."""
    timestamp: datetime
    value: float
    labels: Dict[str, str] = field(default_factory=dict)


@dataclass
class MetricSeries:
    """A time series of metric data."""
    name: str
    data_points: List[MetricDataPoint] = field(default_factory=list)
    labels: Dict[str, str] = field(default_factory=dict)

    # Statistics (computed)
    mean: float = 0.0
    std: float = 0.0
    min_value: float = 0.0
    max_value: float = 0.0

    def add_point(self, value: float, timestamp: datetime = None, labels: Dict[str, str] = None):
        """Add a data point to the series."""
        self.data_points.append(MetricDataPoint(
            timestamp=timestamp or datetime.now(),
            value=value,
            labels=labels or {},
        ))
        self._update_statistics()

    def _update_statistics(self):
        """Update computed statistics."""
        if not self.data_points:
            return
        values = [dp.value for dp in self.data_points]
        self.mean = statistics.mean(values)
        self.std = statistics.stdev(values) if len(values) > 1 else 0
        self.min_value = min(values)
        self.max_value = max(values)

    def get_recent(self, minutes: int = 60) -> List[MetricDataPoint]:
        """Get recent data points."""
        cutoff = datetime.now() - timedelta(minutes=minutes)
        return [dp for dp in self.data_points if dp.timestamp >= cutoff]


@dataclass
class PredictedAnomaly:
    """A predicted anomaly/issue."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # What
    metric_name: str = ""
    description: str = ""
    predicted_value: float = 0.0
    threshold: float = 0.0

    # When
    predicted_time: datetime = field(default_factory=datetime.now)
    time_to_occurrence: timedelta = field(default_factory=lambda: timedelta(minutes=30))

    # Confidence
    confidence: float = 0.0
    confidence_level: PredictionConfidence = PredictionConfidence.MEDIUM

    # Context
    trend: str = "increasing"  # increasing, decreasing, volatile
    contributing_factors: List[str] = field(default_factory=list)
    similar_past_incidents: List[str] = field(default_factory=list)


@dataclass
class Alert:
    """An alert (predicted or active)."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # Core info
    name: str = ""
    description: str = ""
    severity: AlertSeverity = AlertSeverity.WARNING
    state: AlertState = AlertState.PENDING

    # Source
    metric_name: str = ""
    current_value: float = 0.0
    threshold: float = 0.0

    # Prediction
    is_predicted: bool = False
    prediction: Optional[PredictedAnomaly] = None
    confidence: float = 0.0

    # Timing
    created_at: datetime = field(default_factory=datetime.now)
    predicted_fire_time: Optional[datetime] = None
    fired_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None

    # Response
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime] = None
    runbook_url: Optional[str] = None

    # Labels and annotations
    labels: Dict[str, str] = field(default_factory=dict)
    annotations: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "severity": self.severity.value,
            "state": self.state.value,
            "metric_name": self.metric_name,
            "current_value": self.current_value,
            "threshold": self.threshold,
            "is_predicted": self.is_predicted,
            "confidence": self.confidence,
            "created_at": self.created_at.isoformat(),
            "labels": self.labels,
        }


@dataclass
class AlertRule:
    """Rule for generating alerts."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""

    # Metric selection
    metric_name: str = ""
    label_matchers: Dict[str, str] = field(default_factory=dict)

    # Thresholds
    warning_threshold: Optional[float] = None
    error_threshold: Optional[float] = None
    critical_threshold: Optional[float] = None

    # Comparison
    comparison: str = ">"  # >, <, >=, <=, ==, !=

    # Timing
    for_duration: timedelta = field(default_factory=lambda: timedelta(minutes=5))

    # Prediction settings
    enable_prediction: bool = True
    prediction_horizon_minutes: int = 30
    min_prediction_confidence: float = 0.7

    # Response
    runbook_url: Optional[str] = None
    notify_channels: List[str] = field(default_factory=list)

    # State
    enabled: bool = True


class TrendPredictor:
    """Predicts future metric values based on trends."""

    def __init__(self, lookback_minutes: int = 60):
        self.lookback_minutes = lookback_minutes

    def predict(
        self,
        series: MetricSeries,
        horizon_minutes: int = 30,
    ) -> Tuple[List[float], float]:
        """
        Predict future values.

        Returns:
            Tuple of (predicted_values, confidence)
        """
        recent = series.get_recent(self.lookback_minutes)
        if len(recent) < 5:
            return [], 0.0

        values = [dp.value for dp in recent]
        timestamps = [(dp.timestamp - recent[0].timestamp).total_seconds() / 60 for dp in recent]

        # Linear regression for trend
        n = len(values)
        sum_x = sum(timestamps)
        sum_y = sum(values)
        sum_xy = sum(x * y for x, y in zip(timestamps, values))
        sum_xx = sum(x * x for x in timestamps)

        denominator = n * sum_xx - sum_x * sum_x
        if denominator == 0:
            return [values[-1]] * horizon_minutes, 0.5

        slope = (n * sum_xy - sum_x * sum_y) / denominator
        intercept = (sum_y - slope * sum_x) / n

        # Predict future values
        last_time = timestamps[-1]
        predictions = []
        for i in range(1, horizon_minutes + 1):
            future_time = last_time + i
            predicted = intercept + slope * future_time
            predictions.append(predicted)

        # Calculate confidence based on fit quality
        residuals = [values[i] - (intercept + slope * timestamps[i]) for i in range(n)]
        if series.std > 0:
            r_squared = 1 - (sum(r * r for r in residuals) / (n * series.std * series.std))
            confidence = max(0, min(1, r_squared))
        else:
            confidence = 0.5

        return predictions, confidence

    def detect_trend(self, series: MetricSeries) -> Tuple[str, float]:
        """
        Detect trend direction and strength.

        Returns:
            Tuple of (trend_direction, strength)
        """
        recent = series.get_recent(self.lookback_minutes)
        if len(recent) < 5:
            return "stable", 0.0

        values = [dp.value for dp in recent]

        # Calculate trend using linear regression slope
        n = len(values)
        x = list(range(n))
        x_mean = sum(x) / n
        y_mean = sum(values) / n

        numerator = sum((xi - x_mean) * (yi - y_mean) for xi, yi in zip(x, values))
        denominator = sum((xi - x_mean) ** 2 for xi in x)

        if denominator == 0:
            return "stable", 0.0

        slope = numerator / denominator

        # Normalize slope by value range
        value_range = max(values) - min(values) if max(values) != min(values) else 1
        normalized_slope = slope * n / value_range

        if normalized_slope > 0.3:
            return "increasing", min(1.0, normalized_slope)
        elif normalized_slope < -0.3:
            return "decreasing", min(1.0, abs(normalized_slope))
        else:
            return "stable", abs(normalized_slope)


class AnomalyPredictor:
    """Predicts anomalies before they occur."""

    def __init__(self):
        self.trend_predictor = TrendPredictor()
        self._history: Dict[str, List[PredictedAnomaly]] = {}

    def predict_anomaly(
        self,
        series: MetricSeries,
        rule: AlertRule,
        horizon_minutes: int = 30,
    ) -> Optional[PredictedAnomaly]:
        """Predict if an anomaly will occur within the horizon."""
        predictions, confidence = self.trend_predictor.predict(series, horizon_minutes)

        if not predictions or confidence < rule.min_prediction_confidence:
            return None

        # Check if any predicted value will breach threshold
        threshold = rule.critical_threshold or rule.error_threshold or rule.warning_threshold
        if threshold is None:
            return None

        breach_index = None
        for i, pred_value in enumerate(predictions):
            will_breach = self._check_threshold(pred_value, threshold, rule.comparison)
            if will_breach:
                breach_index = i
                break

        if breach_index is None:
            return None

        # Create prediction
        trend, trend_strength = self.trend_predictor.detect_trend(series)

        confidence_level = PredictionConfidence.LOW
        if confidence >= 0.9:
            confidence_level = PredictionConfidence.VERY_HIGH
        elif confidence >= 0.75:
            confidence_level = PredictionConfidence.HIGH
        elif confidence >= 0.5:
            confidence_level = PredictionConfidence.MEDIUM

        prediction = PredictedAnomaly(
            metric_name=series.name,
            description=f"Predicted {rule.name} breach in {breach_index + 1} minutes",
            predicted_value=predictions[breach_index],
            threshold=threshold,
            predicted_time=datetime.now(),
            time_to_occurrence=timedelta(minutes=breach_index + 1),
            confidence=confidence,
            confidence_level=confidence_level,
            trend=trend,
            contributing_factors=self._identify_factors(series, trend),
        )

        # Store in history
        if series.name not in self._history:
            self._history[series.name] = []
        self._history[series.name].append(prediction)

        return prediction

    def _check_threshold(self, value: float, threshold: float, comparison: str) -> bool:
        """Check if value breaches threshold."""
        if comparison == ">":
            return value > threshold
        elif comparison == "<":
            return value < threshold
        elif comparison == ">=":
            return value >= threshold
        elif comparison == "<=":
            return value <= threshold
        elif comparison == "==":
            return value == threshold
        elif comparison == "!=":
            return value != threshold
        return False

    def _identify_factors(self, series: MetricSeries, trend: str) -> List[str]:
        """Identify contributing factors for the prediction."""
        factors = []

        if trend == "increasing":
            factors.append("Consistent upward trend detected")
        elif trend == "decreasing":
            factors.append("Consistent downward trend detected")

        recent = series.get_recent(30)
        if recent:
            recent_values = [dp.value for dp in recent]
            if series.std > 0 and statistics.stdev(recent_values) > series.std * 1.5:
                factors.append("Increased volatility in recent data")

            # Check for acceleration
            if len(recent_values) >= 10:
                first_half = recent_values[:len(recent_values)//2]
                second_half = recent_values[len(recent_values)//2:]
                first_slope = (first_half[-1] - first_half[0]) / len(first_half)
                second_slope = (second_half[-1] - second_half[0]) / len(second_half)

                if abs(second_slope) > abs(first_slope) * 1.5:
                    factors.append("Rate of change is accelerating")

        return factors


class PredictiveAlertingEngine:
    """
    Main predictive alerting engine.

    Features:
    - Trend-based prediction
    - Confidence scoring
    - Alert lifecycle management
    - Runbook integration
    """

    def __init__(self):
        self._metrics: Dict[str, MetricSeries] = {}
        self._rules: Dict[str, AlertRule] = {}
        self._alerts: Dict[str, Alert] = {}
        self._predictor = AnomalyPredictor()

        # Callbacks
        self._on_alert_callbacks: List[Callable[[Alert], None]] = []
        self._on_prediction_callbacks: List[Callable[[PredictedAnomaly], None]] = []

        # Statistics
        self._stats = {
            "predictions_made": 0,
            "predictions_accurate": 0,
            "alerts_fired": 0,
            "alerts_prevented": 0,
        }

    def register_metric(self, name: str, labels: Dict[str, str] = None) -> MetricSeries:
        """Register a metric for monitoring."""
        series = MetricSeries(name=name, labels=labels or {})
        self._metrics[name] = series
        return series

    def record_metric(
        self,
        name: str,
        value: float,
        timestamp: datetime = None,
        labels: Dict[str, str] = None,
    ):
        """Record a metric value."""
        if name not in self._metrics:
            self.register_metric(name, labels)

        self._metrics[name].add_point(value, timestamp, labels)

        # Check rules and predictions
        self._evaluate_rules(name)

    def add_rule(self, rule: AlertRule) -> AlertRule:
        """Add an alert rule."""
        self._rules[rule.id] = rule
        return rule

    def remove_rule(self, rule_id: str) -> bool:
        """Remove an alert rule."""
        if rule_id in self._rules:
            del self._rules[rule_id]
            return True
        return False

    def _evaluate_rules(self, metric_name: str):
        """Evaluate all rules for a metric."""
        series = self._metrics.get(metric_name)
        if not series or not series.data_points:
            return

        current_value = series.data_points[-1].value

        for rule in self._rules.values():
            if rule.metric_name != metric_name or not rule.enabled:
                continue

            # Check current value against thresholds
            alert = self._check_rule(series, rule, current_value)
            if alert:
                self._fire_alert(alert)

            # Check predictions
            if rule.enable_prediction:
                prediction = self._predictor.predict_anomaly(
                    series, rule, rule.prediction_horizon_minutes
                )
                if prediction:
                    self._handle_prediction(prediction, rule)

    def _check_rule(
        self,
        series: MetricSeries,
        rule: AlertRule,
        current_value: float,
    ) -> Optional[Alert]:
        """Check if current value triggers an alert."""
        severity = None
        threshold = None

        if rule.critical_threshold and self._predictor._check_threshold(
            current_value, rule.critical_threshold, rule.comparison
        ):
            severity = AlertSeverity.CRITICAL
            threshold = rule.critical_threshold
        elif rule.error_threshold and self._predictor._check_threshold(
            current_value, rule.error_threshold, rule.comparison
        ):
            severity = AlertSeverity.ERROR
            threshold = rule.error_threshold
        elif rule.warning_threshold and self._predictor._check_threshold(
            current_value, rule.warning_threshold, rule.comparison
        ):
            severity = AlertSeverity.WARNING
            threshold = rule.warning_threshold

        if severity is None:
            return None

        # Check if alert already exists
        existing = self._find_existing_alert(rule.id, series.name)
        if existing and existing.state == AlertState.FIRING:
            return None

        return Alert(
            name=rule.name,
            description=rule.description,
            severity=severity,
            state=AlertState.FIRING,
            metric_name=series.name,
            current_value=current_value,
            threshold=threshold,
            is_predicted=False,
            fired_at=datetime.now(),
            runbook_url=rule.runbook_url,
            labels=series.labels,
        )

    def _handle_prediction(self, prediction: PredictedAnomaly, rule: AlertRule):
        """Handle a prediction by creating a pending alert."""
        self._stats["predictions_made"] += 1

        # Create pending alert
        alert = Alert(
            name=f"[PREDICTED] {rule.name}",
            description=f"Predicted issue: {prediction.description}",
            severity=AlertSeverity.WARNING,
            state=AlertState.PENDING,
            metric_name=prediction.metric_name,
            current_value=self._metrics[prediction.metric_name].data_points[-1].value,
            threshold=prediction.threshold,
            is_predicted=True,
            prediction=prediction,
            confidence=prediction.confidence,
            predicted_fire_time=datetime.now() + prediction.time_to_occurrence,
            runbook_url=rule.runbook_url,
        )

        self._alerts[alert.id] = alert

        # Fire callbacks
        for callback in self._on_prediction_callbacks:
            try:
                callback(prediction)
            except Exception:
                pass

    def _fire_alert(self, alert: Alert):
        """Fire an alert."""
        self._alerts[alert.id] = alert
        self._stats["alerts_fired"] += 1

        # Check if this was predicted
        for existing in self._alerts.values():
            if (existing.is_predicted and
                existing.metric_name == alert.metric_name and
                existing.state == AlertState.PENDING):
                self._stats["predictions_accurate"] += 1
                existing.state = AlertState.RESOLVED
                existing.annotations["outcome"] = "Prediction was accurate - alert fired"

        # Fire callbacks
        for callback in self._on_alert_callbacks:
            try:
                callback(alert)
            except Exception:
                pass

    def _find_existing_alert(self, rule_id: str, metric_name: str) -> Optional[Alert]:
        """Find existing alert for a rule/metric combination."""
        for alert in self._alerts.values():
            if alert.metric_name == metric_name and alert.state == AlertState.FIRING:
                return alert
        return None

    def acknowledge_alert(self, alert_id: str, acknowledged_by: str) -> Optional[Alert]:
        """Acknowledge an alert."""
        alert = self._alerts.get(alert_id)
        if alert:
            alert.state = AlertState.ACKNOWLEDGED
            alert.acknowledged_by = acknowledged_by
            alert.acknowledged_at = datetime.now()
        return alert

    def resolve_alert(self, alert_id: str, resolution: str = "") -> Optional[Alert]:
        """Resolve an alert."""
        alert = self._alerts.get(alert_id)
        if alert:
            alert.state = AlertState.RESOLVED
            alert.resolved_at = datetime.now()
            alert.annotations["resolution"] = resolution
        return alert

    def prevent_predicted_alert(self, alert_id: str, action_taken: str) -> Optional[Alert]:
        """Mark a predicted alert as prevented."""
        alert = self._alerts.get(alert_id)
        if alert and alert.is_predicted and alert.state == AlertState.PENDING:
            alert.state = AlertState.RESOLVED
            alert.resolved_at = datetime.now()
            alert.annotations["prevented"] = True
            alert.annotations["action_taken"] = action_taken
            self._stats["alerts_prevented"] += 1
        return alert

    def get_active_alerts(self) -> List[Alert]:
        """Get all active alerts."""
        return [
            a for a in self._alerts.values()
            if a.state in (AlertState.PENDING, AlertState.FIRING, AlertState.ACKNOWLEDGED)
        ]

    def get_predicted_alerts(self) -> List[Alert]:
        """Get all predicted (pending) alerts."""
        return [
            a for a in self._alerts.values()
            if a.is_predicted and a.state == AlertState.PENDING
        ]

    def get_prediction_accuracy(self) -> float:
        """Get prediction accuracy rate."""
        if self._stats["predictions_made"] == 0:
            return 0.0
        return self._stats["predictions_accurate"] / self._stats["predictions_made"]

    def get_prevention_rate(self) -> float:
        """Get alert prevention rate (predicted alerts that were prevented)."""
        total_predicted = self._stats["predictions_accurate"] + self._stats["alerts_prevented"]
        if total_predicted == 0:
            return 0.0
        return self._stats["alerts_prevented"] / total_predicted

    def on_alert(self, callback: Callable[[Alert], None]):
        """Register callback for new alerts."""
        self._on_alert_callbacks.append(callback)

    def on_prediction(self, callback: Callable[[PredictedAnomaly], None]):
        """Register callback for new predictions."""
        self._on_prediction_callbacks.append(callback)

    def get_statistics(self) -> Dict[str, Any]:
        """Get alerting statistics."""
        return {
            **self._stats,
            "active_alerts": len(self.get_active_alerts()),
            "pending_predictions": len(self.get_predicted_alerts()),
            "prediction_accuracy": f"{self.get_prediction_accuracy() * 100:.1f}%",
            "prevention_rate": f"{self.get_prevention_rate() * 100:.1f}%",
            "total_rules": len(self._rules),
            "total_metrics": len(self._metrics),
        }

    def get_dashboard_data(self) -> Dict[str, Any]:
        """Get data for Nova's dashboard."""
        active = self.get_active_alerts()
        predicted = self.get_predicted_alerts()

        return {
            "summary": {
                "active_alerts": len(active),
                "predicted_issues": len(predicted),
                "prediction_accuracy": self.get_prediction_accuracy(),
            },
            "active_alerts": [a.to_dict() for a in active[:10]],
            "predicted_alerts": [
                {
                    **a.to_dict(),
                    "time_to_occurrence": str(a.prediction.time_to_occurrence) if a.prediction else None,
                    "confidence": a.confidence,
                }
                for a in predicted[:10]
            ],
            "by_severity": {
                severity.value: len([a for a in active if a.severity == severity])
                for severity in AlertSeverity
            },
            "statistics": self.get_statistics(),
        }


# Global instance for Nova
predictive_alerting = PredictiveAlertingEngine()
