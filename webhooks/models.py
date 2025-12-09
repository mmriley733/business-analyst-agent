"""
Webhook Models
Owner: Dev (Coder Agent)

Data models for webhooks and events.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid


class WebhookEventType(Enum):
    """Types of webhook events."""
    # Workflow events
    WORKFLOW_CREATED = "workflow.created"
    WORKFLOW_UPDATED = "workflow.updated"
    WORKFLOW_DELETED = "workflow.deleted"
    WORKFLOW_STARTED = "workflow.started"
    WORKFLOW_COMPLETED = "workflow.completed"
    WORKFLOW_FAILED = "workflow.failed"

    # Execution events
    EXECUTION_STARTED = "execution.started"
    EXECUTION_STEP_STARTED = "execution.step.started"
    EXECUTION_STEP_COMPLETED = "execution.step.completed"
    EXECUTION_STEP_FAILED = "execution.step.failed"
    EXECUTION_COMPLETED = "execution.completed"
    EXECUTION_FAILED = "execution.failed"
    EXECUTION_CANCELLED = "execution.cancelled"

    # Agent events
    AGENT_ONLINE = "agent.online"
    AGENT_OFFLINE = "agent.offline"
    AGENT_ERROR = "agent.error"

    # Task events
    TASK_CREATED = "task.created"
    TASK_ASSIGNED = "task.assigned"
    TASK_COMPLETED = "task.completed"
    TASK_FAILED = "task.failed"

    # System events
    SYSTEM_ALERT = "system.alert"
    QUOTA_WARNING = "quota.warning"
    QUOTA_EXCEEDED = "quota.exceeded"

    # Wildcard
    ALL = "*"


class WebhookStatus(Enum):
    """Webhook status."""
    ACTIVE = "active"
    PAUSED = "paused"
    DISABLED = "disabled"
    FAILING = "failing"


class DeliveryStatus(Enum):
    """Webhook delivery status."""
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"
    RETRYING = "retrying"


@dataclass
class Webhook:
    """Webhook subscription."""
    id: str
    name: str
    url: str
    secret: str
    events: List[WebhookEventType]
    status: WebhookStatus
    tenant_id: Optional[str] = None
    created_by: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    last_triggered_at: Optional[datetime] = None
    failure_count: int = 0
    headers: Dict[str, str] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self, include_secret: bool = False) -> Dict[str, Any]:
        result = {
            "id": self.id,
            "name": self.name,
            "url": self.url,
            "events": [e.value for e in self.events],
            "status": self.status.value,
            "tenant_id": self.tenant_id,
            "created_by": self.created_by,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "last_triggered_at": self.last_triggered_at.isoformat() if self.last_triggered_at else None,
            "failure_count": self.failure_count,
            "headers": self.headers,
            "metadata": self.metadata,
        }
        if include_secret:
            result["secret"] = self.secret
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Webhook":
        return cls(
            id=data["id"],
            name=data["name"],
            url=data["url"],
            secret=data["secret"],
            events=[WebhookEventType(e) for e in data.get("events", [])],
            status=WebhookStatus(data.get("status", "active")),
            tenant_id=data.get("tenant_id"),
            created_by=data.get("created_by"),
            created_at=datetime.fromisoformat(data["created_at"]) if isinstance(data.get("created_at"), str) else data.get("created_at", datetime.utcnow()),
            updated_at=datetime.fromisoformat(data["updated_at"]) if isinstance(data.get("updated_at"), str) else data.get("updated_at", datetime.utcnow()),
            last_triggered_at=datetime.fromisoformat(data["last_triggered_at"]) if data.get("last_triggered_at") else None,
            failure_count=data.get("failure_count", 0),
            headers=data.get("headers", {}),
            metadata=data.get("metadata", {}),
        )

    def matches_event(self, event_type: WebhookEventType) -> bool:
        """Check if webhook should receive an event."""
        if WebhookEventType.ALL in self.events:
            return True
        return event_type in self.events


@dataclass
class WebhookCreate:
    """Webhook creation request."""
    name: str
    url: str
    events: List[WebhookEventType]
    tenant_id: Optional[str] = None
    headers: Optional[Dict[str, str]] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class WebhookUpdate:
    """Webhook update request."""
    name: Optional[str] = None
    url: Optional[str] = None
    events: Optional[List[WebhookEventType]] = None
    status: Optional[WebhookStatus] = None
    headers: Optional[Dict[str, str]] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class WebhookEvent:
    """An event to be delivered to webhooks."""
    id: str
    event_type: WebhookEventType
    payload: Dict[str, Any]
    tenant_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.event_type.value,
            "payload": self.payload,
            "created_at": self.created_at.isoformat(),
        }

    @classmethod
    def create(
        cls,
        event_type: WebhookEventType,
        payload: Dict[str, Any],
        tenant_id: Optional[str] = None,
    ) -> "WebhookEvent":
        return cls(
            id=str(uuid.uuid4()),
            event_type=event_type,
            payload=payload,
            tenant_id=tenant_id,
        )


@dataclass
class WebhookDelivery:
    """Record of a webhook delivery attempt."""
    id: str
    webhook_id: str
    event_id: str
    status: DeliveryStatus
    attempt: int = 1
    created_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    request_body: Optional[str] = None
    response_status: Optional[int] = None
    response_body: Optional[str] = None
    error: Optional[str] = None
    duration_ms: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "webhook_id": self.webhook_id,
            "event_id": self.event_id,
            "status": self.status.value,
            "attempt": self.attempt,
            "created_at": self.created_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "response_status": self.response_status,
            "error": self.error,
            "duration_ms": self.duration_ms,
        }

    @classmethod
    def create(
        cls,
        webhook_id: str,
        event_id: str,
        attempt: int = 1,
    ) -> "WebhookDelivery":
        return cls(
            id=str(uuid.uuid4()),
            webhook_id=webhook_id,
            event_id=event_id,
            status=DeliveryStatus.PENDING,
            attempt=attempt,
        )
