"""
Alert Management
Owner: Dev (Coder Agent)

Alert creation, evaluation, and management.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, List, Optional

from .models import (
    Alert,
    AlertRule,
    AlertSeverity,
    AlertState,
    Notification,
    NotificationChannel,
    NotificationPriority,
)

logger = logging.getLogger(__name__)


@dataclass
class MetricValue:
    """A metric value for alert evaluation."""
    name: str = ""
    value: float = 0.0
    labels: Dict[str, str] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class AlertEvaluation:
    """Result of evaluating an alert rule."""
    rule_id: str = ""
    is_firing: bool = False
    current_value: float = 0.0
    threshold: float = 0.0
    condition_met_since: Optional[datetime] = None
    labels: Dict[str, str] = field(default_factory=dict)


class AlertEvaluator:
    """
    Evaluates alert rules against metrics.
    """

    def __init__(self):
        self._condition_start: Dict[str, datetime] = {}  # rule_id -> start time

    def evaluate(
        self,
        rule: AlertRule,
        metric: MetricValue,
    ) -> AlertEvaluation:
        """Evaluate a rule against a metric."""
        condition_met = self._check_condition(
            rule.condition,
            metric.value,
            rule.threshold,
        )

        evaluation = AlertEvaluation(
            rule_id=rule.id,
            current_value=metric.value,
            threshold=rule.threshold,
            labels={**rule.labels, **metric.labels},
        )

        if condition_met:
            # Track when condition started being true
            if rule.id not in self._condition_start:
                self._condition_start[rule.id] = datetime.utcnow()

            time_in_condition = datetime.utcnow() - self._condition_start[rule.id]
            evaluation.condition_met_since = self._condition_start[rule.id]

            # Check duration requirement
            if time_in_condition.total_seconds() >= rule.duration_seconds:
                evaluation.is_firing = True
        else:
            # Reset condition tracking
            if rule.id in self._condition_start:
                del self._condition_start[rule.id]

        return evaluation

    def _check_condition(
        self,
        condition: str,
        value: float,
        threshold: float,
    ) -> bool:
        """Check if condition is met."""
        conditions = {
            "gt": value > threshold,
            "gte": value >= threshold,
            "lt": value < threshold,
            "lte": value <= threshold,
            "eq": abs(value - threshold) < 0.0001,
            "ne": abs(value - threshold) >= 0.0001,
        }
        return conditions.get(condition, False)


class MetricAlert:
    """
    Simple metric-based alert.
    """

    def __init__(
        self,
        name: str,
        metric_fn: Callable[[], float],
        threshold: float,
        condition: str = "gt",
        severity: AlertSeverity = AlertSeverity.WARNING,
    ):
        self.name = name
        self.metric_fn = metric_fn
        self.threshold = threshold
        self.condition = condition
        self.severity = severity

        self._is_firing = False
        self._fired_at: Optional[datetime] = None

    def check(self) -> Optional[Alert]:
        """Check alert condition."""
        try:
            value = self.metric_fn()
        except Exception as e:
            logger.error(f"Failed to get metric for {self.name}: {e}")
            return None

        evaluator = AlertEvaluator()
        evaluation = evaluator.evaluate(
            AlertRule(
                name=self.name,
                condition=self.condition,
                threshold=self.threshold,
            ),
            MetricValue(name=self.name, value=value),
        )

        if evaluation.is_firing and not self._is_firing:
            # New alert
            self._is_firing = True
            self._fired_at = datetime.utcnow()

            return Alert(
                rule_name=self.name,
                state=AlertState.FIRING,
                severity=self.severity,
                current_value=value,
                threshold_value=self.threshold,
                fired_at=self._fired_at,
            )
        elif not evaluation.is_firing and self._is_firing:
            # Alert resolved
            self._is_firing = False
            self._fired_at = None

        return None


class ThresholdAlert:
    """
    Threshold-based alert with hysteresis.
    """

    def __init__(
        self,
        name: str,
        upper_threshold: Optional[float] = None,
        lower_threshold: Optional[float] = None,
        hysteresis: float = 0.0,
        severity: AlertSeverity = AlertSeverity.WARNING,
    ):
        self.name = name
        self.upper_threshold = upper_threshold
        self.lower_threshold = lower_threshold
        self.hysteresis = hysteresis
        self.severity = severity

        self._state = "normal"  # normal, upper_breach, lower_breach

    def check(self, value: float) -> Optional[Alert]:
        """Check thresholds with hysteresis."""
        alert = None

        if self.upper_threshold is not None:
            if self._state != "upper_breach" and value > self.upper_threshold:
                self._state = "upper_breach"
                alert = Alert(
                    rule_name=f"{self.name}_upper",
                    state=AlertState.FIRING,
                    severity=self.severity,
                    current_value=value,
                    threshold_value=self.upper_threshold,
                    annotations={"type": "upper_threshold_breach"},
                )
            elif self._state == "upper_breach" and value < (self.upper_threshold - self.hysteresis):
                self._state = "normal"

        if self.lower_threshold is not None:
            if self._state != "lower_breach" and value < self.lower_threshold:
                self._state = "lower_breach"
                alert = Alert(
                    rule_name=f"{self.name}_lower",
                    state=AlertState.FIRING,
                    severity=self.severity,
                    current_value=value,
                    threshold_value=self.lower_threshold,
                    annotations={"type": "lower_threshold_breach"},
                )
            elif self._state == "lower_breach" and value > (self.lower_threshold + self.hysteresis):
                self._state = "normal"

        return alert


class AlertManager:
    """
    Manages alerts lifecycle.

    Features:
    - Alert creation and tracking
    - Deduplication
    - Grouping
    - State management
    """

    def __init__(self):
        self._rules: Dict[str, AlertRule] = {}
        self._active_alerts: Dict[str, Alert] = {}
        self._alert_history: List[Alert] = []
        self._evaluator = AlertEvaluator()
        self._silences: Dict[str, datetime] = {}  # rule_id -> silence_until

    def add_rule(self, rule: AlertRule):
        """Add an alert rule."""
        self._rules[rule.id] = rule
        logger.info(f"Added alert rule: {rule.name}")

    def remove_rule(self, rule_id: str):
        """Remove an alert rule."""
        if rule_id in self._rules:
            del self._rules[rule_id]

    def get_rule(self, rule_id: str) -> Optional[AlertRule]:
        """Get an alert rule."""
        return self._rules.get(rule_id)

    def list_rules(self, enabled_only: bool = True) -> List[AlertRule]:
        """List alert rules."""
        rules = list(self._rules.values())
        if enabled_only:
            rules = [r for r in rules if r.is_enabled]
        return rules

    def silence_rule(
        self,
        rule_id: str,
        duration_minutes: int = 60,
    ):
        """Silence a rule temporarily."""
        self._silences[rule_id] = datetime.utcnow() + timedelta(minutes=duration_minutes)
        logger.info(f"Silenced rule {rule_id} for {duration_minutes} minutes")

    def is_silenced(self, rule_id: str) -> bool:
        """Check if rule is silenced."""
        if rule_id not in self._silences:
            return False
        if datetime.utcnow() > self._silences[rule_id]:
            del self._silences[rule_id]
            return False
        return True

    def evaluate_rule(
        self,
        rule_id: str,
        metric: MetricValue,
    ) -> Optional[Alert]:
        """Evaluate a single rule."""
        rule = self._rules.get(rule_id)
        if not rule or not rule.is_enabled:
            return None

        if self.is_silenced(rule_id):
            return None

        evaluation = self._evaluator.evaluate(rule, metric)
        rule.last_evaluated_at = datetime.utcnow()

        # Get or create alert
        alert_key = self._get_alert_key(rule, evaluation.labels)

        if evaluation.is_firing:
            if alert_key not in self._active_alerts:
                # New alert
                alert = Alert(
                    rule_id=rule.id,
                    rule_name=rule.name,
                    state=AlertState.FIRING,
                    severity=rule.severity,
                    current_value=evaluation.current_value,
                    threshold_value=evaluation.threshold,
                    labels=evaluation.labels,
                    annotations=rule.annotations,
                    fired_at=datetime.utcnow(),
                )
                self._active_alerts[alert_key] = alert
                rule.last_fired_at = datetime.utcnow()

                logger.warning(
                    f"Alert firing: {rule.name} "
                    f"(value={evaluation.current_value}, threshold={evaluation.threshold})"
                )
                return alert
            else:
                # Update existing alert
                alert = self._active_alerts[alert_key]
                alert.current_value = evaluation.current_value
                return None
        else:
            if alert_key in self._active_alerts:
                # Alert resolved
                alert = self._active_alerts[alert_key]
                alert.state = AlertState.RESOLVED
                alert.resolved_at = datetime.utcnow()
                self._alert_history.append(alert)
                del self._active_alerts[alert_key]

                logger.info(f"Alert resolved: {rule.name}")
                return alert

        return None

    def evaluate_all(
        self,
        metrics: Dict[str, MetricValue],
    ) -> List[Alert]:
        """Evaluate all rules against provided metrics."""
        new_alerts = []

        for rule in self._rules.values():
            if not rule.is_enabled:
                continue

            metric = metrics.get(rule.metric_name)
            if not metric:
                continue

            alert = self.evaluate_rule(rule.id, metric)
            if alert:
                new_alerts.append(alert)

        return new_alerts

    def _get_alert_key(
        self,
        rule: AlertRule,
        labels: Dict[str, str],
    ) -> str:
        """Generate unique key for alert deduplication."""
        if rule.group_by:
            group_labels = {k: labels.get(k, "") for k in rule.group_by}
            label_str = "_".join(f"{k}={v}" for k, v in sorted(group_labels.items()))
            return f"{rule.id}_{label_str}"
        return rule.id

    def acknowledge_alert(
        self,
        alert_id: str,
        user_id: str,
    ) -> bool:
        """Acknowledge an alert."""
        for alert in self._active_alerts.values():
            if alert.id == alert_id:
                alert.state = AlertState.ACKNOWLEDGED
                alert.acknowledged_at = datetime.utcnow()
                alert.acknowledged_by = user_id
                logger.info(f"Alert {alert_id} acknowledged by {user_id}")
                return True
        return False

    def resolve_alert(
        self,
        alert_id: str,
    ) -> bool:
        """Manually resolve an alert."""
        alert_key = None
        for key, alert in self._active_alerts.items():
            if alert.id == alert_id:
                alert_key = key
                break

        if alert_key:
            alert = self._active_alerts[alert_key]
            alert.state = AlertState.RESOLVED
            alert.resolved_at = datetime.utcnow()
            self._alert_history.append(alert)
            del self._active_alerts[alert_key]
            logger.info(f"Alert {alert_id} manually resolved")
            return True
        return False

    def get_active_alerts(
        self,
        severity: AlertSeverity = None,
    ) -> List[Alert]:
        """Get active alerts."""
        alerts = list(self._active_alerts.values())

        if severity:
            alerts = [a for a in alerts if a.severity == severity]

        return sorted(alerts, key=lambda a: a.started_at, reverse=True)

    def get_alert_history(
        self,
        limit: int = 100,
        rule_id: str = None,
    ) -> List[Alert]:
        """Get alert history."""
        history = self._alert_history

        if rule_id:
            history = [a for a in history if a.rule_id == rule_id]

        return history[-limit:]

    def get_stats(self) -> Dict[str, Any]:
        """Get alert statistics."""
        active = self._active_alerts.values()

        by_severity = {}
        for alert in active:
            sev = alert.severity.value
            by_severity[sev] = by_severity.get(sev, 0) + 1

        return {
            "total_rules": len(self._rules),
            "enabled_rules": len([r for r in self._rules.values() if r.is_enabled]),
            "active_alerts": len(self._active_alerts),
            "silenced_rules": len(self._silences),
            "by_severity": by_severity,
            "total_history": len(self._alert_history),
        }

    def create_notification(
        self,
        alert: Alert,
        channel: NotificationChannel = NotificationChannel.EMAIL,
    ) -> Notification:
        """Create notification from alert."""
        severity_to_priority = {
            AlertSeverity.INFO: NotificationPriority.LOW,
            AlertSeverity.WARNING: NotificationPriority.NORMAL,
            AlertSeverity.ERROR: NotificationPriority.HIGH,
            AlertSeverity.CRITICAL: NotificationPriority.CRITICAL,
        }

        title = f"[{alert.severity.value.upper()}] {alert.rule_name}"
        message = (
            f"Alert: {alert.rule_name}\n"
            f"State: {alert.state.value}\n"
            f"Current Value: {alert.current_value}\n"
            f"Threshold: {alert.threshold_value}\n"
        )

        if alert.annotations:
            message += f"\nDetails:\n"
            for key, value in alert.annotations.items():
                message += f"  {key}: {value}\n"

        return Notification(
            title=title,
            message=message,
            channel=channel,
            priority=severity_to_priority.get(alert.severity, NotificationPriority.NORMAL),
            source_type="alert",
            source_id=alert.id,
            metadata={
                "alert_id": alert.id,
                "rule_id": alert.rule_id,
                "severity": alert.severity.value,
            },
        )
