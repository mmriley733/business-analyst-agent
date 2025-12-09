"""
Audit Service
Owner: Nova (SRE)

Core audit logging service.
"""

import json
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, List, Optional
import logging

from .models import AuditEvent, AuditEventType, AuditQuery, AuditSeverity
from .storage import AuditStorage, InMemoryAuditStorage

logger = logging.getLogger(__name__)


class AuditService:
    """
    Audit logging service.

    Features:
    - Tamper-proof event logging
    - Chain integrity verification
    - Search and export
    - Compliance reporting
    """

    def __init__(
        self,
        storage: Optional[AuditStorage] = None,
        retention_days: int = 365,
    ):
        self.storage = storage or InMemoryAuditStorage()
        self.retention_days = retention_days
        self._last_hash: Optional[str] = None
        self._hooks: List[Callable[[AuditEvent], None]] = []

    async def log(
        self,
        event_type: AuditEventType,
        action: str,
        actor_id: Optional[str] = None,
        actor_type: str = "user",
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        severity: AuditSeverity = AuditSeverity.INFO,
        tenant_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        session_id: Optional[str] = None,
        request_id: Optional[str] = None,
        status: str = "success",
        error_message: Optional[str] = None,
    ) -> AuditEvent:
        """
        Log an audit event.

        Args:
            event_type: Type of event
            action: Description of the action
            actor_id: ID of user/service performing action
            actor_type: Type of actor (user, service, system)
            resource_type: Type of resource affected
            resource_id: ID of resource affected
            details: Additional event details
            severity: Event severity
            tenant_id: Tenant context
            ip_address: Client IP address
            user_agent: Client user agent
            session_id: Session ID
            request_id: Request ID
            status: Event status (success, failure)
            error_message: Error message if failed

        Returns:
            Created audit event
        """
        event = AuditEvent.create(
            event_type=event_type,
            action=action,
            actor_id=actor_id,
            actor_type=actor_type,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details,
            severity=severity,
            tenant_id=tenant_id,
            ip_address=ip_address,
            user_agent=user_agent,
            session_id=session_id,
            request_id=request_id,
            status=status,
            error_message=error_message,
            previous_hash=self._last_hash,
        )

        # Compute hash with chain
        event.hash = event.compute_hash()
        self._last_hash = event.hash

        # Store event
        await self.storage.store(event)

        # Call hooks
        for hook in self._hooks:
            try:
                hook(event)
            except Exception as e:
                logger.error(f"Audit hook error: {e}")

        logger.debug(f"Audit event logged: {event.event_type.value}")
        return event

    async def query(self, query: AuditQuery) -> List[AuditEvent]:
        """
        Query audit events.

        Args:
            query: Query parameters

        Returns:
            List of matching events
        """
        return await self.storage.query(query)

    async def get_event(self, event_id: str) -> Optional[AuditEvent]:
        """Get a specific audit event."""
        return await self.storage.get(event_id)

    async def verify_chain(
        self,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> tuple[bool, List[str]]:
        """
        Verify the integrity of the audit chain.

        Returns:
            Tuple of (is_valid, list_of_issues)
        """
        query = AuditQuery(
            start_time=start_time,
            end_time=end_time,
            limit=10000,
        )
        events = await self.storage.query(query)

        if not events:
            return True, []

        issues = []
        previous_hash = None

        for event in sorted(events, key=lambda e: e.timestamp):
            # Verify hash
            computed = event.compute_hash()
            if computed != event.hash:
                issues.append(
                    f"Event {event.id}: hash mismatch "
                    f"(expected {event.hash}, got {computed})"
                )

            # Verify chain
            if previous_hash and event.previous_hash != previous_hash:
                issues.append(
                    f"Event {event.id}: chain broken "
                    f"(expected {previous_hash}, got {event.previous_hash})"
                )

            previous_hash = event.hash

        return len(issues) == 0, issues

    async def export(
        self,
        query: AuditQuery,
        format: str = "json",
    ) -> str:
        """
        Export audit events.

        Args:
            query: Query parameters
            format: Export format (json, csv)

        Returns:
            Exported data string
        """
        events = await self.query(query)

        if format == "json":
            return json.dumps(
                [e.to_dict() for e in events],
                indent=2,
            )
        elif format == "csv":
            import csv
            import io

            output = io.StringIO()
            if events:
                writer = csv.DictWriter(
                    output,
                    fieldnames=events[0].to_dict().keys(),
                )
                writer.writeheader()
                for event in events:
                    row = event.to_dict()
                    row["details"] = json.dumps(row["details"])
                    writer.writerow(row)

            return output.getvalue()
        else:
            raise ValueError(f"Unknown format: {format}")

    async def get_summary(
        self,
        tenant_id: Optional[str] = None,
        days: int = 30,
    ) -> Dict[str, Any]:
        """
        Get audit summary statistics.

        Args:
            tenant_id: Filter by tenant
            days: Number of days to include

        Returns:
            Summary statistics
        """
        query = AuditQuery(
            tenant_id=tenant_id,
            start_time=datetime.utcnow() - timedelta(days=days),
            limit=10000,
        )
        events = await self.query(query)

        # Count by type
        by_type: Dict[str, int] = {}
        by_severity: Dict[str, int] = {}
        by_status: Dict[str, int] = {}
        by_day: Dict[str, int] = {}

        for event in events:
            # By type
            type_key = event.event_type.value
            by_type[type_key] = by_type.get(type_key, 0) + 1

            # By severity
            sev_key = event.severity.value
            by_severity[sev_key] = by_severity.get(sev_key, 0) + 1

            # By status
            by_status[event.status] = by_status.get(event.status, 0) + 1

            # By day
            day_key = event.timestamp.strftime("%Y-%m-%d")
            by_day[day_key] = by_day.get(day_key, 0) + 1

        return {
            "total_events": len(events),
            "by_type": by_type,
            "by_severity": by_severity,
            "by_status": by_status,
            "by_day": by_day,
            "period_days": days,
        }

    async def get_compliance_report(
        self,
        tenant_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """
        Generate a compliance report.

        Returns:
            Compliance report data
        """
        end_time = end_time or datetime.utcnow()
        start_time = start_time or (end_time - timedelta(days=90))

        query = AuditQuery(
            tenant_id=tenant_id,
            start_time=start_time,
            end_time=end_time,
            limit=10000,
        )
        events = await self.query(query)

        # Authentication events
        auth_events = [
            e for e in events
            if e.event_type.value.startswith("auth.")
        ]
        failed_logins = [
            e for e in auth_events
            if e.event_type == AuditEventType.AUTH_FAILED
        ]

        # Access control events
        access_events = [
            e for e in events
            if e.event_type == AuditEventType.PERMISSION_DENIED
        ]

        # Secret access
        secret_events = [
            e for e in events
            if e.event_type.value.startswith("secret.")
        ]

        # User changes
        user_events = [
            e for e in events
            if e.event_type.value.startswith("user.")
        ]

        # Verify chain integrity
        is_valid, issues = await self.verify_chain(start_time, end_time)

        return {
            "period": {
                "start": start_time.isoformat(),
                "end": end_time.isoformat(),
            },
            "total_events": len(events),
            "authentication": {
                "total": len(auth_events),
                "failed_logins": len(failed_logins),
                "unique_users": len(set(e.actor_id for e in auth_events if e.actor_id)),
            },
            "access_control": {
                "permission_denials": len(access_events),
            },
            "secrets": {
                "total_access": len([
                    e for e in secret_events
                    if e.event_type == AuditEventType.SECRET_ACCESSED
                ]),
                "rotations": len([
                    e for e in secret_events
                    if e.event_type == AuditEventType.SECRET_ROTATED
                ]),
            },
            "user_management": {
                "created": len([
                    e for e in user_events
                    if e.event_type == AuditEventType.USER_CREATED
                ]),
                "deleted": len([
                    e for e in user_events
                    if e.event_type == AuditEventType.USER_DELETED
                ]),
                "role_changes": len([
                    e for e in user_events
                    if e.event_type == AuditEventType.USER_ROLE_CHANGED
                ]),
            },
            "chain_integrity": {
                "valid": is_valid,
                "issues": issues[:10],  # First 10 issues
            },
        }

    def on_event(self, callback: Callable[[AuditEvent], None]):
        """Register a callback for audit events."""
        self._hooks.append(callback)

    async def cleanup(self):
        """Clean up old audit events beyond retention period."""
        cutoff = datetime.utcnow() - timedelta(days=self.retention_days)
        await self.storage.delete_before(cutoff)
        logger.info(f"Cleaned up audit events before {cutoff}")
