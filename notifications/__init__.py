"""
Notification & Alerting System
Owner: Dev (Coder Agent)

Multi-channel notification system with alerting and escalation.
"""

from .models import (
    Notification,
    NotificationChannel,
    NotificationPriority,
    NotificationStatus,
    Alert,
    AlertRule,
    AlertSeverity,
    EscalationPolicy,
    EscalationLevel,
)
from .channels import (
    NotificationSender,
    EmailSender,
    SlackSender,
    WebhookSender,
    SMSSender,
)
from .alerts import (
    AlertManager,
    AlertEvaluator,
    MetricAlert,
    ThresholdAlert,
)
from .escalation import (
    EscalationManager,
    OnCallSchedule,
    EscalationChain,
)
from .dispatcher import (
    NotificationDispatcher,
    NotificationQueue,
    NotificationRouter,
)

__all__ = [
    # Models
    "Notification",
    "NotificationChannel",
    "NotificationPriority",
    "NotificationStatus",
    "Alert",
    "AlertRule",
    "AlertSeverity",
    "EscalationPolicy",
    "EscalationLevel",
    # Channels
    "NotificationSender",
    "EmailSender",
    "SlackSender",
    "WebhookSender",
    "SMSSender",
    # Alerts
    "AlertManager",
    "AlertEvaluator",
    "MetricAlert",
    "ThresholdAlert",
    # Escalation
    "EscalationManager",
    "OnCallSchedule",
    "EscalationChain",
    # Dispatcher
    "NotificationDispatcher",
    "NotificationQueue",
    "NotificationRouter",
]
