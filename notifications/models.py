"""
Notification Models
Owner: Dev (Coder Agent)

Data models for notifications and alerts.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid


class NotificationChannel(str, Enum):
    """Notification delivery channels."""
    EMAIL = "email"
    SLACK = "slack"
    WEBHOOK = "webhook"
    SMS = "sms"
    PUSH = "push"
    IN_APP = "in_app"


class NotificationPriority(str, Enum):
    """Notification priority levels."""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"
    CRITICAL = "critical"


class NotificationStatus(str, Enum):
    """Notification delivery status."""
    PENDING = "pending"
    QUEUED = "queued"
    SENDING = "sending"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"
    RETRYING = "retrying"
    CANCELLED = "cancelled"


class AlertSeverity(str, Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AlertState(str, Enum):
    """Alert states."""
    PENDING = "pending"
    FIRING = "firing"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"
    SILENCED = "silenced"


@dataclass
class Notification:
    """A notification to be sent."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # Content
    title: str = ""
    message: str = ""
    html_content: Optional[str] = None

    # Delivery
    channel: NotificationChannel = NotificationChannel.IN_APP
    priority: NotificationPriority = NotificationPriority.NORMAL
    status: NotificationStatus = NotificationStatus.PENDING

    # Recipients
    recipient_id: str = ""
    recipient_email: str = ""
    recipient_phone: str = ""
    recipient_metadata: Dict[str, Any] = field(default_factory=dict)

    # Source
    source_type: str = ""  # agent, workflow, system, etc.
    source_id: str = ""

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)

    # Tracking
    created_at: datetime = field(default_factory=datetime.utcnow)
    sent_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    read_at: Optional[datetime] = None

    # Retry
    retry_count: int = 0
    max_retries: int = 3
    next_retry_at: Optional[datetime] = None
    last_error: Optional[str] = None

    # Grouping
    group_key: Optional[str] = None
    thread_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "message": self.message,
            "channel": self.channel.value,
            "priority": self.priority.value,
            "status": self.status.value,
            "recipient_id": self.recipient_id,
            "source_type": self.source_type,
            "created_at": self.created_at.isoformat(),
            "sent_at": self.sent_at.isoformat() if self.sent_at else None,
        }


@dataclass
class NotificationTemplate:
    """Template for generating notifications."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""

    # Content templates
    title_template: str = ""
    message_template: str = ""
    html_template: Optional[str] = None

    # Defaults
    default_channel: NotificationChannel = NotificationChannel.EMAIL
    default_priority: NotificationPriority = NotificationPriority.NORMAL

    # Variables
    required_variables: List[str] = field(default_factory=list)

    # Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def render(self, variables: Dict[str, Any]) -> Notification:
        """Render template with variables."""
        title = self.title_template
        message = self.message_template

        for key, value in variables.items():
            placeholder = f"{{{key}}}"
            title = title.replace(placeholder, str(value))
            message = message.replace(placeholder, str(value))

        return Notification(
            title=title,
            message=message,
            channel=self.default_channel,
            priority=self.default_priority,
        )


@dataclass
class AlertRule:
    """Rule for generating alerts."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""

    # Condition
    metric_name: str = ""
    condition: str = ""  # gt, lt, eq, ne, gte, lte
    threshold: float = 0.0
    duration_seconds: int = 0  # How long condition must be true

    # Alert settings
    severity: AlertSeverity = AlertSeverity.WARNING
    labels: Dict[str, str] = field(default_factory=dict)
    annotations: Dict[str, str] = field(default_factory=dict)

    # Notification
    notification_channels: List[NotificationChannel] = field(default_factory=list)

    # Status
    is_enabled: bool = True
    last_evaluated_at: Optional[datetime] = None
    last_fired_at: Optional[datetime] = None

    # Grouping
    group_by: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "metric_name": self.metric_name,
            "condition": self.condition,
            "threshold": self.threshold,
            "severity": self.severity.value,
            "is_enabled": self.is_enabled,
        }


@dataclass
class Alert:
    """An active alert instance."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    rule_id: str = ""
    rule_name: str = ""

    # State
    state: AlertState = AlertState.PENDING
    severity: AlertSeverity = AlertSeverity.WARNING

    # Values
    current_value: float = 0.0
    threshold_value: float = 0.0

    # Context
    labels: Dict[str, str] = field(default_factory=dict)
    annotations: Dict[str, str] = field(default_factory=dict)

    # Timeline
    started_at: datetime = field(default_factory=datetime.utcnow)
    fired_at: Optional[datetime] = None
    acknowledged_at: Optional[datetime] = None
    acknowledged_by: Optional[str] = None
    resolved_at: Optional[datetime] = None

    # Notifications
    notification_ids: List[str] = field(default_factory=list)
    escalation_level: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "rule_id": self.rule_id,
            "rule_name": self.rule_name,
            "state": self.state.value,
            "severity": self.severity.value,
            "current_value": self.current_value,
            "threshold_value": self.threshold_value,
            "started_at": self.started_at.isoformat(),
            "fired_at": self.fired_at.isoformat() if self.fired_at else None,
        }


@dataclass
class EscalationLevel:
    """A level in an escalation policy."""
    level: int = 1
    delay_minutes: int = 15

    # Targets
    notify_user_ids: List[str] = field(default_factory=list)
    notify_team_ids: List[str] = field(default_factory=list)
    notify_channels: List[NotificationChannel] = field(default_factory=list)

    # Behavior
    repeat_count: int = 1
    repeat_interval_minutes: int = 5


@dataclass
class EscalationPolicy:
    """Policy for alert escalation."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""

    # Levels
    levels: List[EscalationLevel] = field(default_factory=list)

    # Settings
    repeat_after_resolve_minutes: int = 60
    acknowledge_timeout_minutes: int = 30

    # Status
    is_enabled: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "level_count": len(self.levels),
            "is_enabled": self.is_enabled,
        }


@dataclass
class NotificationPreference:
    """User notification preferences."""
    user_id: str = ""

    # Channel preferences
    enabled_channels: List[NotificationChannel] = field(default_factory=list)
    preferred_channel: NotificationChannel = NotificationChannel.EMAIL

    # Quiet hours
    quiet_hours_enabled: bool = False
    quiet_hours_start: str = "22:00"  # HH:MM format
    quiet_hours_end: str = "08:00"
    quiet_hours_timezone: str = "UTC"

    # Filtering
    minimum_priority: NotificationPriority = NotificationPriority.LOW
    muted_sources: List[str] = field(default_factory=list)
    muted_tags: List[str] = field(default_factory=list)

    # Digest
    digest_enabled: bool = False
    digest_frequency: str = "daily"  # hourly, daily, weekly
    digest_time: str = "09:00"

    def should_notify(
        self,
        notification: Notification,
        current_time: datetime = None,
    ) -> bool:
        """Check if user should receive this notification."""
        current_time = current_time or datetime.utcnow()

        # Check channel
        if notification.channel not in self.enabled_channels:
            return False

        # Check priority
        priority_order = {
            NotificationPriority.LOW: 1,
            NotificationPriority.NORMAL: 2,
            NotificationPriority.HIGH: 3,
            NotificationPriority.URGENT: 4,
            NotificationPriority.CRITICAL: 5,
        }

        if priority_order[notification.priority] < priority_order[self.minimum_priority]:
            return False

        # Check muted sources
        if notification.source_type in self.muted_sources:
            return False

        # Check muted tags
        if any(tag in self.muted_tags for tag in notification.tags):
            return False

        # Check quiet hours (simplified - doesn't handle timezone)
        if self.quiet_hours_enabled:
            time_str = current_time.strftime("%H:%M")
            if self.quiet_hours_start <= time_str or time_str < self.quiet_hours_end:
                # Allow critical/urgent during quiet hours
                if notification.priority not in [
                    NotificationPriority.CRITICAL,
                    NotificationPriority.URGENT,
                ]:
                    return False

        return True


@dataclass
class NotificationDigest:
    """A digest of notifications."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""

    # Period
    period_start: datetime = field(default_factory=datetime.utcnow)
    period_end: datetime = field(default_factory=datetime.utcnow)

    # Content
    notification_count: int = 0
    notification_ids: List[str] = field(default_factory=list)
    summary: str = ""

    # Status
    sent_at: Optional[datetime] = None
