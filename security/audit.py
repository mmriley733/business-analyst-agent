"""
Audit Logging

Comprehensive audit trail for security and compliance.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime
from enum import Enum
import json
import uuid


class AuditEventType(Enum):
    """Types of auditable events."""
    # Authentication
    AUTH_LOGIN = "auth.login"
    AUTH_LOGOUT = "auth.logout"
    AUTH_LOGIN_FAILED = "auth.login_failed"
    AUTH_PASSWORD_CHANGE = "auth.password_change"
    AUTH_MFA_ENABLED = "auth.mfa_enabled"
    AUTH_MFA_DISABLED = "auth.mfa_disabled"
    AUTH_TOKEN_REFRESH = "auth.token_refresh"
    AUTH_TOKEN_REVOKE = "auth.token_revoke"

    # User management
    USER_CREATE = "user.create"
    USER_UPDATE = "user.update"
    USER_DELETE = "user.delete"
    USER_ROLE_ASSIGN = "user.role_assign"
    USER_ROLE_REVOKE = "user.role_revoke"
    USER_INVITE = "user.invite"

    # Project operations
    PROJECT_CREATE = "project.create"
    PROJECT_UPDATE = "project.update"
    PROJECT_DELETE = "project.delete"
    PROJECT_ACCESS = "project.access"

    # Workflow operations
    WORKFLOW_CREATE = "workflow.create"
    WORKFLOW_UPDATE = "workflow.update"
    WORKFLOW_DELETE = "workflow.delete"
    WORKFLOW_EXECUTE = "workflow.execute"
    WORKFLOW_COMPLETE = "workflow.complete"
    WORKFLOW_FAIL = "workflow.fail"

    # Agent operations
    AGENT_CREATE = "agent.create"
    AGENT_UPDATE = "agent.update"
    AGENT_DELETE = "agent.delete"
    AGENT_EXECUTE = "agent.execute"

    # Data operations
    DATA_EXPORT = "data.export"
    DATA_IMPORT = "data.import"
    DATA_DELETE = "data.delete"

    # Integration operations
    INTEGRATION_CREATE = "integration.create"
    INTEGRATION_UPDATE = "integration.update"
    INTEGRATION_DELETE = "integration.delete"
    INTEGRATION_CONNECT = "integration.connect"
    INTEGRATION_DISCONNECT = "integration.disconnect"

    # Tenant operations
    TENANT_UPDATE = "tenant.update"
    TENANT_BILLING = "tenant.billing"

    # Admin operations
    ADMIN_SETTINGS = "admin.settings"
    ADMIN_ROLE_CREATE = "admin.role_create"
    ADMIN_ROLE_UPDATE = "admin.role_update"
    ADMIN_ROLE_DELETE = "admin.role_delete"

    # API operations
    API_KEY_CREATE = "api.key_create"
    API_KEY_REVOKE = "api.key_revoke"
    API_REQUEST = "api.request"

    # Security events
    SECURITY_PERMISSION_DENIED = "security.permission_denied"
    SECURITY_SUSPICIOUS_ACTIVITY = "security.suspicious_activity"
    SECURITY_RATE_LIMIT = "security.rate_limit"


class AuditOutcome(Enum):
    """Outcome of an audited action."""
    SUCCESS = "success"
    FAILURE = "failure"
    DENIED = "denied"


@dataclass
class AuditEvent:
    """An audit log event."""
    id: str
    timestamp: datetime
    event_type: AuditEventType
    outcome: AuditOutcome

    # Actor information
    actor_id: Optional[str] = None
    actor_type: str = "user"  # user, system, api_key
    actor_ip: Optional[str] = None
    actor_user_agent: Optional[str] = None

    # Target information
    target_type: Optional[str] = None  # project, workflow, user, etc.
    target_id: Optional[str] = None

    # Context
    tenant_id: Optional[str] = None
    resource_path: Optional[str] = None
    request_id: Optional[str] = None

    # Details
    description: str = ""
    old_value: Optional[Dict[str, Any]] = None
    new_value: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "event_type": self.event_type.value,
            "outcome": self.outcome.value,
            "actor_id": self.actor_id,
            "actor_type": self.actor_type,
            "actor_ip": self.actor_ip,
            "actor_user_agent": self.actor_user_agent,
            "target_type": self.target_type,
            "target_id": self.target_id,
            "tenant_id": self.tenant_id,
            "resource_path": self.resource_path,
            "request_id": self.request_id,
            "description": self.description,
            "old_value": self.old_value,
            "new_value": self.new_value,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AuditEvent":
        """Create from dictionary."""
        return cls(
            id=data["id"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            event_type=AuditEventType(data["event_type"]),
            outcome=AuditOutcome(data["outcome"]),
            actor_id=data.get("actor_id"),
            actor_type=data.get("actor_type", "user"),
            actor_ip=data.get("actor_ip"),
            actor_user_agent=data.get("actor_user_agent"),
            target_type=data.get("target_type"),
            target_id=data.get("target_id"),
            tenant_id=data.get("tenant_id"),
            resource_path=data.get("resource_path"),
            request_id=data.get("request_id"),
            description=data.get("description", ""),
            old_value=data.get("old_value"),
            new_value=data.get("new_value"),
            metadata=data.get("metadata", {}),
        )


class AuditLogger:
    """Log audit events to various backends."""

    def __init__(
        self,
        db_pool=None,
        nats_client=None,
        elasticsearch_client=None
    ):
        self.db_pool = db_pool
        self.nats = nats_client
        self.es = elasticsearch_client

    async def log(
        self,
        event_type: AuditEventType,
        outcome: AuditOutcome = AuditOutcome.SUCCESS,
        actor_id: Optional[str] = None,
        target_type: Optional[str] = None,
        target_id: Optional[str] = None,
        description: str = "",
        old_value: Optional[Dict[str, Any]] = None,
        new_value: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        **context
    ) -> AuditEvent:
        """Log an audit event."""
        event = AuditEvent(
            id=str(uuid.uuid4()),
            timestamp=datetime.now(),
            event_type=event_type,
            outcome=outcome,
            actor_id=actor_id,
            target_type=target_type,
            target_id=target_id,
            description=description,
            old_value=old_value,
            new_value=new_value,
            metadata=metadata or {},
            **context
        )

        # Store in database
        await self._store_db(event)

        # Publish to NATS for real-time streaming
        await self._publish_nats(event)

        # Index in Elasticsearch for searching
        await self._index_es(event)

        return event

    async def query(
        self,
        tenant_id: Optional[str] = None,
        event_types: Optional[List[AuditEventType]] = None,
        actor_id: Optional[str] = None,
        target_type: Optional[str] = None,
        target_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        outcome: Optional[AuditOutcome] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[AuditEvent]:
        """Query audit events."""
        if self.db_pool:
            return await self._query_db(
                tenant_id, event_types, actor_id, target_type, target_id,
                start_time, end_time, outcome, limit, offset
            )
        return []

    async def get_event(self, event_id: str) -> Optional[AuditEvent]:
        """Get a specific audit event."""
        if self.db_pool:
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow(
                    'SELECT * FROM audit_events WHERE id = $1',
                    event_id
                )
                if row:
                    return AuditEvent.from_dict(dict(row))
        return None

    async def get_user_activity(
        self,
        user_id: str,
        days: int = 30,
        limit: int = 100
    ) -> List[AuditEvent]:
        """Get recent activity for a user."""
        from datetime import timedelta
        start_time = datetime.now() - timedelta(days=days)
        return await self.query(
            actor_id=user_id,
            start_time=start_time,
            limit=limit
        )

    async def get_resource_history(
        self,
        resource_type: str,
        resource_id: str,
        limit: int = 100
    ) -> List[AuditEvent]:
        """Get history of changes for a resource."""
        return await self.query(
            target_type=resource_type,
            target_id=resource_id,
            limit=limit
        )

    async def _store_db(self, event: AuditEvent) -> None:
        """Store event in database."""
        if not self.db_pool:
            return

        async with self.db_pool.acquire() as conn:
            await conn.execute('''
                INSERT INTO audit_events (
                    id, timestamp, event_type, outcome,
                    actor_id, actor_type, actor_ip, actor_user_agent,
                    target_type, target_id, tenant_id,
                    resource_path, request_id, description,
                    old_value, new_value, metadata
                ) VALUES (
                    $1, $2, $3, $4, $5, $6, $7, $8, $9, $10,
                    $11, $12, $13, $14, $15, $16, $17
                )
            ''',
                event.id, event.timestamp, event.event_type.value, event.outcome.value,
                event.actor_id, event.actor_type, event.actor_ip, event.actor_user_agent,
                event.target_type, event.target_id, event.tenant_id,
                event.resource_path, event.request_id, event.description,
                json.dumps(event.old_value) if event.old_value else None,
                json.dumps(event.new_value) if event.new_value else None,
                json.dumps(event.metadata)
            )

    async def _publish_nats(self, event: AuditEvent) -> None:
        """Publish event to NATS."""
        if not self.nats:
            return

        try:
            subject = f"audit.{event.event_type.value.replace('.', '_')}"
            await self.nats.publish(subject, json.dumps(event.to_dict()).encode())
        except Exception:
            pass  # Don't fail on NATS errors

    async def _index_es(self, event: AuditEvent) -> None:
        """Index event in Elasticsearch."""
        if not self.es:
            return

        try:
            await self.es.index(
                index="audit-events",
                id=event.id,
                document=event.to_dict()
            )
        except Exception:
            pass  # Don't fail on ES errors

    async def _query_db(
        self,
        tenant_id, event_types, actor_id, target_type, target_id,
        start_time, end_time, outcome, limit, offset
    ) -> List[AuditEvent]:
        """Query events from database."""
        query = "SELECT * FROM audit_events WHERE 1=1"
        params = []
        param_count = 0

        if tenant_id:
            param_count += 1
            query += f" AND tenant_id = ${param_count}"
            params.append(tenant_id)

        if event_types:
            param_count += 1
            query += f" AND event_type = ANY(${param_count})"
            params.append([et.value for et in event_types])

        if actor_id:
            param_count += 1
            query += f" AND actor_id = ${param_count}"
            params.append(actor_id)

        if target_type:
            param_count += 1
            query += f" AND target_type = ${param_count}"
            params.append(target_type)

        if target_id:
            param_count += 1
            query += f" AND target_id = ${param_count}"
            params.append(target_id)

        if start_time:
            param_count += 1
            query += f" AND timestamp >= ${param_count}"
            params.append(start_time)

        if end_time:
            param_count += 1
            query += f" AND timestamp <= ${param_count}"
            params.append(end_time)

        if outcome:
            param_count += 1
            query += f" AND outcome = ${param_count}"
            params.append(outcome.value)

        query += f" ORDER BY timestamp DESC LIMIT ${param_count + 1} OFFSET ${param_count + 2}"
        params.extend([limit, offset])

        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch(query, *params)
            return [AuditEvent.from_dict(dict(row)) for row in rows]


# Global audit logger
audit_logger = AuditLogger()


# Convenience function for logging
async def audit_log(
    event_type: AuditEventType,
    outcome: AuditOutcome = AuditOutcome.SUCCESS,
    **kwargs
) -> AuditEvent:
    """Log an audit event using the global logger."""
    return await audit_logger.log(event_type, outcome, **kwargs)


# Decorator for automatic audit logging
def audit(event_type: AuditEventType, target_param: Optional[str] = None):
    """Decorator to automatically audit function calls."""
    def decorator(func):
        async def async_wrapper(*args, **kwargs):
            target_id = kwargs.get(target_param) if target_param else None

            try:
                result = await func(*args, **kwargs)
                await audit_log(
                    event_type,
                    AuditOutcome.SUCCESS,
                    target_id=str(target_id) if target_id else None,
                    description=f"{func.__name__} completed successfully"
                )
                return result
            except PermissionError:
                await audit_log(
                    event_type,
                    AuditOutcome.DENIED,
                    target_id=str(target_id) if target_id else None,
                    description=f"{func.__name__} permission denied"
                )
                raise
            except Exception as e:
                await audit_log(
                    event_type,
                    AuditOutcome.FAILURE,
                    target_id=str(target_id) if target_id else None,
                    description=f"{func.__name__} failed: {str(e)}"
                )
                raise

        def sync_wrapper(*args, **kwargs):
            import asyncio
            target_id = kwargs.get(target_param) if target_param else None

            try:
                result = func(*args, **kwargs)
                asyncio.get_event_loop().run_until_complete(audit_log(
                    event_type,
                    AuditOutcome.SUCCESS,
                    target_id=str(target_id) if target_id else None,
                    description=f"{func.__name__} completed successfully"
                ))
                return result
            except Exception as e:
                asyncio.get_event_loop().run_until_complete(audit_log(
                    event_type,
                    AuditOutcome.FAILURE,
                    target_id=str(target_id) if target_id else None,
                    description=f"{func.__name__} failed: {str(e)}"
                ))
                raise

        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator
