"""
Alerting Configuration

Alert rules, notification channels, and integration with PagerDuty/OpsGenie/Slack.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from enum import Enum
import json
import asyncio
import aiohttp


class AlertSeverity(Enum):
    """Alert severity levels."""
    CRITICAL = "critical"    # Immediate attention required
    WARNING = "warning"      # Attention needed soon
    INFO = "info"           # Informational


class AlertState(Enum):
    """Alert state."""
    PENDING = "pending"      # Condition met, waiting for duration
    FIRING = "firing"        # Alert is active
    RESOLVED = "resolved"    # Alert condition no longer met


@dataclass
class AlertLabel:
    """Label for an alert."""
    name: str
    value: str


@dataclass
class AlertRule:
    """
    Alert rule definition.

    Similar to Prometheus alerting rules.
    """
    name: str
    description: str
    severity: AlertSeverity
    condition: str  # Expression to evaluate
    for_duration: timedelta = field(default_factory=lambda: timedelta(minutes=5))
    labels: Dict[str, str] = field(default_factory=dict)
    annotations: Dict[str, str] = field(default_factory=dict)

    # Evaluation state
    state: AlertState = AlertState.RESOLVED
    pending_since: Optional[datetime] = None
    firing_since: Optional[datetime] = None
    resolved_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "description": self.description,
            "severity": self.severity.value,
            "condition": self.condition,
            "for_duration_seconds": self.for_duration.total_seconds(),
            "labels": self.labels,
            "annotations": self.annotations,
            "state": self.state.value,
            "pending_since": self.pending_since.isoformat() if self.pending_since else None,
            "firing_since": self.firing_since.isoformat() if self.firing_since else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
        }


@dataclass
class Alert:
    """An active alert instance."""
    rule: AlertRule
    labels: Dict[str, str]
    annotations: Dict[str, str]
    state: AlertState
    started_at: datetime
    ended_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "rule_name": self.rule.name,
            "severity": self.rule.severity.value,
            "labels": self.labels,
            "annotations": self.annotations,
            "state": self.state.value,
            "started_at": self.started_at.isoformat(),
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
        }


class AlertChannel:
    """Base class for alert notification channels."""

    async def send(self, alert: Alert) -> bool:
        """Send alert notification. Returns True if successful."""
        raise NotImplementedError


class PagerDutyChannel(AlertChannel):
    """PagerDuty integration."""

    def __init__(
        self,
        routing_key: str,
        api_url: str = "https://events.pagerduty.com/v2/enqueue"
    ):
        self.routing_key = routing_key
        self.api_url = api_url

    async def send(self, alert: Alert) -> bool:
        """Send alert to PagerDuty."""
        event_action = "trigger" if alert.state == AlertState.FIRING else "resolve"

        payload = {
            "routing_key": self.routing_key,
            "event_action": event_action,
            "dedup_key": f"{alert.rule.name}-{hash(tuple(sorted(alert.labels.items())))}",
            "payload": {
                "summary": alert.annotations.get("summary", alert.rule.description),
                "severity": self._map_severity(alert.rule.severity),
                "source": "ba-agent",
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "custom_details": {
                    "rule_name": alert.rule.name,
                    "description": alert.rule.description,
                    "labels": alert.labels,
                    "annotations": alert.annotations,
                }
            }
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.api_url,
                    json=payload,
                    headers={"Content-Type": "application/json"}
                ) as response:
                    return response.status == 202
        except Exception:
            return False

    def _map_severity(self, severity: AlertSeverity) -> str:
        """Map alert severity to PagerDuty severity."""
        mapping = {
            AlertSeverity.CRITICAL: "critical",
            AlertSeverity.WARNING: "warning",
            AlertSeverity.INFO: "info",
        }
        return mapping.get(severity, "info")


class OpsGenieChannel(AlertChannel):
    """OpsGenie integration."""

    def __init__(
        self,
        api_key: str,
        api_url: str = "https://api.opsgenie.com/v2/alerts"
    ):
        self.api_key = api_key
        self.api_url = api_url

    async def send(self, alert: Alert) -> bool:
        """Send alert to OpsGenie."""
        if alert.state == AlertState.FIRING:
            return await self._create_alert(alert)
        else:
            return await self._close_alert(alert)

    async def _create_alert(self, alert: Alert) -> bool:
        """Create an OpsGenie alert."""
        payload = {
            "message": alert.annotations.get("summary", alert.rule.description),
            "alias": f"ba-agent-{alert.rule.name}",
            "description": alert.rule.description,
            "priority": self._map_priority(alert.rule.severity),
            "source": "ba-agent",
            "tags": [f"{k}:{v}" for k, v in alert.labels.items()],
            "details": {
                "rule_name": alert.rule.name,
                **alert.annotations,
            }
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.api_url,
                    json=payload,
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"GenieKey {self.api_key}"
                    }
                ) as response:
                    return response.status in (200, 201, 202)
        except Exception:
            return False

    async def _close_alert(self, alert: Alert) -> bool:
        """Close an OpsGenie alert."""
        alias = f"ba-agent-{alert.rule.name}"
        url = f"{self.api_url}/{alias}/close?identifierType=alias"

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    url,
                    json={"note": "Alert resolved"},
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"GenieKey {self.api_key}"
                    }
                ) as response:
                    return response.status in (200, 202)
        except Exception:
            return False

    def _map_priority(self, severity: AlertSeverity) -> str:
        """Map alert severity to OpsGenie priority."""
        mapping = {
            AlertSeverity.CRITICAL: "P1",
            AlertSeverity.WARNING: "P3",
            AlertSeverity.INFO: "P5",
        }
        return mapping.get(severity, "P5")


class SlackChannel(AlertChannel):
    """Slack webhook integration."""

    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url

    async def send(self, alert: Alert) -> bool:
        """Send alert to Slack."""
        color = self._get_color(alert)
        status = "FIRING" if alert.state == AlertState.FIRING else "RESOLVED"

        payload = {
            "attachments": [
                {
                    "color": color,
                    "title": f"[{status}] {alert.rule.name}",
                    "text": alert.annotations.get("summary", alert.rule.description),
                    "fields": [
                        {
                            "title": "Severity",
                            "value": alert.rule.severity.value.upper(),
                            "short": True
                        },
                        {
                            "title": "Status",
                            "value": status,
                            "short": True
                        },
                    ] + [
                        {"title": k, "value": v, "short": True}
                        for k, v in list(alert.labels.items())[:4]
                    ],
                    "footer": "BA Agent Alerting",
                    "ts": int(datetime.now().timestamp())
                }
            ]
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.webhook_url,
                    json=payload,
                    headers={"Content-Type": "application/json"}
                ) as response:
                    return response.status == 200
        except Exception:
            return False

    def _get_color(self, alert: Alert) -> str:
        """Get Slack attachment color."""
        if alert.state == AlertState.RESOLVED:
            return "good"

        colors = {
            AlertSeverity.CRITICAL: "danger",
            AlertSeverity.WARNING: "warning",
            AlertSeverity.INFO: "#439FE0",
        }
        return colors.get(alert.rule.severity, "#439FE0")


class NATSChannel(AlertChannel):
    """NATS messaging channel for internal alert routing."""

    def __init__(self, nats_client, subject: str = "alerts"):
        self.nats_client = nats_client
        self.subject = subject

    async def send(self, alert: Alert) -> bool:
        """Publish alert to NATS."""
        try:
            message = json.dumps(alert.to_dict()).encode()
            await self.nats_client.publish(self.subject, message)
            return True
        except Exception:
            return False


class AlertManager:
    """
    Manage alert rules, evaluation, and notifications.

    Similar to Prometheus AlertManager functionality.
    """

    def __init__(self):
        self.rules: Dict[str, AlertRule] = {}
        self.channels: List[AlertChannel] = []
        self.active_alerts: Dict[str, Alert] = {}
        self._evaluators: Dict[str, Callable[[], bool]] = {}
        self._running = False
        self._eval_interval = 15  # seconds

    def add_rule(
        self,
        rule: AlertRule,
        evaluator: Callable[[], bool]
    ) -> None:
        """Add an alert rule with its evaluation function."""
        self.rules[rule.name] = rule
        self._evaluators[rule.name] = evaluator

    def add_channel(self, channel: AlertChannel) -> None:
        """Add a notification channel."""
        self.channels.append(channel)

    async def evaluate_rules(self) -> List[Alert]:
        """Evaluate all alert rules and return state changes."""
        alerts = []
        now = datetime.now()

        for name, rule in self.rules.items():
            evaluator = self._evaluators.get(name)
            if not evaluator:
                continue

            try:
                condition_met = evaluator()
            except Exception:
                condition_met = False

            alert_key = name

            if condition_met:
                if rule.state == AlertState.RESOLVED:
                    # Start pending
                    rule.state = AlertState.PENDING
                    rule.pending_since = now

                elif rule.state == AlertState.PENDING:
                    # Check if duration exceeded
                    if now - rule.pending_since >= rule.for_duration:
                        rule.state = AlertState.FIRING
                        rule.firing_since = now

                        alert = Alert(
                            rule=rule,
                            labels={**rule.labels},
                            annotations={**rule.annotations},
                            state=AlertState.FIRING,
                            started_at=now
                        )
                        self.active_alerts[alert_key] = alert
                        alerts.append(alert)
            else:
                if rule.state in (AlertState.PENDING, AlertState.FIRING):
                    # Resolve
                    rule.state = AlertState.RESOLVED
                    rule.resolved_at = now
                    rule.pending_since = None

                    if alert_key in self.active_alerts:
                        alert = self.active_alerts[alert_key]
                        alert.state = AlertState.RESOLVED
                        alert.ended_at = now
                        alerts.append(alert)
                        del self.active_alerts[alert_key]

        return alerts

    async def send_notifications(self, alerts: List[Alert]) -> None:
        """Send notifications for state-changed alerts."""
        for alert in alerts:
            for channel in self.channels:
                try:
                    await channel.send(alert)
                except Exception:
                    pass  # Log but don't fail

    async def run_evaluation_loop(self) -> None:
        """Run continuous alert evaluation."""
        self._running = True

        while self._running:
            try:
                alerts = await self.evaluate_rules()
                if alerts:
                    await self.send_notifications(alerts)
            except Exception:
                pass  # Log but continue

            await asyncio.sleep(self._eval_interval)

    def stop(self) -> None:
        """Stop the evaluation loop."""
        self._running = False

    def get_active_alerts(self) -> List[Alert]:
        """Get all currently active alerts."""
        return list(self.active_alerts.values())

    def get_rule_states(self) -> Dict[str, Dict[str, Any]]:
        """Get current state of all rules."""
        return {name: rule.to_dict() for name, rule in self.rules.items()}


# Pre-defined alert rules for BA Agent
def create_default_alert_rules(metrics) -> List[tuple]:
    """Create default alert rules for the BA Agent application."""
    rules = []

    # High error rate
    rules.append((
        AlertRule(
            name="HighErrorRate",
            description="Error rate is above 5%",
            severity=AlertSeverity.CRITICAL,
            condition="error_rate > 0.05",
            for_duration=timedelta(minutes=5),
            annotations={
                "summary": "High error rate detected",
                "runbook": "Check application logs and recent deployments"
            }
        ),
        lambda: False  # Placeholder - implement actual metric check
    ))

    # High latency
    rules.append((
        AlertRule(
            name="HighLatency",
            description="P95 latency is above 5 seconds",
            severity=AlertSeverity.WARNING,
            condition="p95_latency > 5",
            for_duration=timedelta(minutes=10),
            annotations={
                "summary": "High request latency detected",
                "runbook": "Check database connections and external service health"
            }
        ),
        lambda: False
    ))

    # Agent task failures
    rules.append((
        AlertRule(
            name="AgentTaskFailures",
            description="Agent task failure rate above 10%",
            severity=AlertSeverity.WARNING,
            condition="agent_failure_rate > 0.1",
            for_duration=timedelta(minutes=15),
            annotations={
                "summary": "High agent task failure rate",
                "runbook": "Check LLM API status and agent configurations"
            }
        ),
        lambda: False
    ))

    # Queue backlog
    rules.append((
        AlertRule(
            name="QueueBacklog",
            description="Task queue backlog exceeds 1000 items",
            severity=AlertSeverity.WARNING,
            condition="queue_size > 1000",
            for_duration=timedelta(minutes=5),
            annotations={
                "summary": "Large task queue backlog",
                "runbook": "Scale up workers or investigate processing delays"
            }
        ),
        lambda: False
    ))

    # Database connection issues
    rules.append((
        AlertRule(
            name="DatabaseConnectionLow",
            description="Available database connections below 10%",
            severity=AlertSeverity.CRITICAL,
            condition="db_connections_available_percent < 0.1",
            for_duration=timedelta(minutes=2),
            annotations={
                "summary": "Database connection pool nearly exhausted",
                "runbook": "Check for connection leaks and scale database"
            }
        ),
        lambda: False
    ))

    # LLM API errors
    rules.append((
        AlertRule(
            name="LLMAPIErrors",
            description="LLM API error rate above 5%",
            severity=AlertSeverity.CRITICAL,
            condition="llm_error_rate > 0.05",
            for_duration=timedelta(minutes=5),
            annotations={
                "summary": "High LLM API error rate",
                "runbook": "Check API key validity and rate limits"
            }
        ),
        lambda: False
    ))

    # Memory pressure
    rules.append((
        AlertRule(
            name="HighMemoryUsage",
            description="Memory usage above 90%",
            severity=AlertSeverity.WARNING,
            condition="memory_usage_percent > 0.9",
            for_duration=timedelta(minutes=10),
            annotations={
                "summary": "High memory usage",
                "runbook": "Check for memory leaks and consider scaling"
            }
        ),
        lambda: False
    ))

    # Workflow failures
    rules.append((
        AlertRule(
            name="WorkflowFailures",
            description="Workflow failure rate above 20%",
            severity=AlertSeverity.WARNING,
            condition="workflow_failure_rate > 0.2",
            for_duration=timedelta(minutes=15),
            annotations={
                "summary": "High workflow failure rate",
                "runbook": "Review failed workflow logs and step configurations"
            }
        ),
        lambda: False
    ))

    return rules


# Global alert manager
alert_manager = AlertManager()
