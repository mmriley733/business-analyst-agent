"""
Audit Storage
Owner: Nova (SRE)

Storage backends for audit events.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional
import json
import logging
import os
from pathlib import Path

from .models import AuditEvent, AuditQuery

logger = logging.getLogger(__name__)


class AuditStorage(ABC):
    """Abstract base class for audit storage."""

    @abstractmethod
    async def store(self, event: AuditEvent) -> None:
        """Store an audit event."""
        pass

    @abstractmethod
    async def get(self, event_id: str) -> Optional[AuditEvent]:
        """Get an event by ID."""
        pass

    @abstractmethod
    async def query(self, query: AuditQuery) -> List[AuditEvent]:
        """Query audit events."""
        pass

    @abstractmethod
    async def delete_before(self, cutoff: datetime) -> int:
        """Delete events before cutoff date. Returns count deleted."""
        pass


class InMemoryAuditStorage(AuditStorage):
    """In-memory audit storage for development/testing."""

    def __init__(self):
        self._events: Dict[str, AuditEvent] = {}

    async def store(self, event: AuditEvent) -> None:
        self._events[event.id] = event

    async def get(self, event_id: str) -> Optional[AuditEvent]:
        return self._events.get(event_id)

    async def query(self, query: AuditQuery) -> List[AuditEvent]:
        events = list(self._events.values())

        # Apply filters
        if query.event_types:
            events = [e for e in events if e.event_type in query.event_types]

        if query.actor_id:
            events = [e for e in events if e.actor_id == query.actor_id]

        if query.resource_type:
            events = [e for e in events if e.resource_type == query.resource_type]

        if query.resource_id:
            events = [e for e in events if e.resource_id == query.resource_id]

        if query.tenant_id:
            events = [e for e in events if e.tenant_id == query.tenant_id]

        if query.start_time:
            events = [e for e in events if e.timestamp >= query.start_time]

        if query.end_time:
            events = [e for e in events if e.timestamp <= query.end_time]

        if query.severity:
            events = [e for e in events if e.severity in query.severity]

        if query.status:
            events = [e for e in events if e.status == query.status]

        if query.search:
            search_lower = query.search.lower()
            events = [
                e for e in events
                if search_lower in e.action.lower()
                or search_lower in json.dumps(e.details).lower()
            ]

        # Sort by timestamp descending
        events.sort(key=lambda e: e.timestamp, reverse=True)

        # Apply pagination
        start = query.offset
        end = start + query.limit
        return events[start:end]

    async def delete_before(self, cutoff: datetime) -> int:
        to_delete = [
            eid for eid, event in self._events.items()
            if event.timestamp < cutoff
        ]
        for eid in to_delete:
            del self._events[eid]
        return len(to_delete)


class FileAuditStorage(AuditStorage):
    """
    File-based audit storage.

    Stores events in JSON files organized by date.
    """

    def __init__(self, base_path: str = "./audit_logs"):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        self._index: Dict[str, str] = {}  # event_id -> file_path
        self._load_index()

    def _load_index(self):
        """Load index of existing events."""
        for file_path in self.base_path.glob("**/*.json"):
            try:
                with open(file_path, "r") as f:
                    for line in f:
                        if line.strip():
                            data = json.loads(line)
                            self._index[data["id"]] = str(file_path)
            except Exception as e:
                logger.error(f"Error loading audit file {file_path}: {e}")

    def _get_file_path(self, timestamp: datetime) -> Path:
        """Get file path for a given timestamp."""
        date_dir = self.base_path / timestamp.strftime("%Y/%m")
        date_dir.mkdir(parents=True, exist_ok=True)
        return date_dir / f"{timestamp.strftime('%Y-%m-%d')}.json"

    async def store(self, event: AuditEvent) -> None:
        file_path = self._get_file_path(event.timestamp)

        with open(file_path, "a") as f:
            f.write(json.dumps(event.to_dict()) + "\n")

        self._index[event.id] = str(file_path)
        logger.debug(f"Stored audit event {event.id} to {file_path}")

    async def get(self, event_id: str) -> Optional[AuditEvent]:
        file_path = self._index.get(event_id)
        if not file_path:
            return None

        try:
            with open(file_path, "r") as f:
                for line in f:
                    if line.strip():
                        data = json.loads(line)
                        if data["id"] == event_id:
                            return AuditEvent.from_dict(data)
        except Exception as e:
            logger.error(f"Error reading audit event {event_id}: {e}")

        return None

    async def query(self, query: AuditQuery) -> List[AuditEvent]:
        events = []

        # Determine date range
        start_date = query.start_time or datetime.min
        end_date = query.end_time or datetime.utcnow()

        # Find relevant files
        for file_path in self.base_path.glob("**/*.json"):
            try:
                # Parse date from filename
                file_date_str = file_path.stem
                file_date = datetime.strptime(file_date_str, "%Y-%m-%d")

                if file_date.date() < start_date.date():
                    continue
                if file_date.date() > end_date.date():
                    continue

                with open(file_path, "r") as f:
                    for line in f:
                        if line.strip():
                            data = json.loads(line)
                            event = AuditEvent.from_dict(data)
                            if self._matches_query(event, query):
                                events.append(event)

            except Exception as e:
                logger.error(f"Error reading audit file {file_path}: {e}")

        # Sort by timestamp descending
        events.sort(key=lambda e: e.timestamp, reverse=True)

        # Apply pagination
        start = query.offset
        end = start + query.limit
        return events[start:end]

    def _matches_query(self, event: AuditEvent, query: AuditQuery) -> bool:
        """Check if event matches query criteria."""
        if query.event_types and event.event_type not in query.event_types:
            return False

        if query.actor_id and event.actor_id != query.actor_id:
            return False

        if query.resource_type and event.resource_type != query.resource_type:
            return False

        if query.resource_id and event.resource_id != query.resource_id:
            return False

        if query.tenant_id and event.tenant_id != query.tenant_id:
            return False

        if query.start_time and event.timestamp < query.start_time:
            return False

        if query.end_time and event.timestamp > query.end_time:
            return False

        if query.severity and event.severity not in query.severity:
            return False

        if query.status and event.status != query.status:
            return False

        if query.search:
            search_lower = query.search.lower()
            if (search_lower not in event.action.lower() and
                search_lower not in json.dumps(event.details).lower()):
                return False

        return True

    async def delete_before(self, cutoff: datetime) -> int:
        """Delete events before cutoff date."""
        deleted_count = 0

        for file_path in list(self.base_path.glob("**/*.json")):
            try:
                file_date_str = file_path.stem
                file_date = datetime.strptime(file_date_str, "%Y-%m-%d")

                if file_date.date() < cutoff.date():
                    # Delete entire file
                    with open(file_path, "r") as f:
                        deleted_count += sum(1 for line in f if line.strip())

                    file_path.unlink()
                    logger.info(f"Deleted audit file {file_path}")

                    # Remove from index
                    self._index = {
                        k: v for k, v in self._index.items()
                        if v != str(file_path)
                    }

            except Exception as e:
                logger.error(f"Error deleting audit file {file_path}: {e}")

        return deleted_count


class DatabaseAuditStorage(AuditStorage):
    """
    Database audit storage (PostgreSQL/SQLite).

    Uses SQLAlchemy for database operations.
    """

    def __init__(self, connection_string: str):
        self.connection_string = connection_string
        self._engine = None
        self._session_factory = None

    async def initialize(self):
        """Initialize database connection."""
        try:
            from sqlalchemy import create_engine
            from sqlalchemy.orm import sessionmaker

            self._engine = create_engine(self.connection_string)
            self._session_factory = sessionmaker(bind=self._engine)

            # Create tables
            await self._create_tables()
            logger.info("Database audit storage initialized")

        except ImportError:
            logger.warning("SQLAlchemy not installed, using in-memory storage")
            raise

    async def _create_tables(self):
        """Create audit tables if they don't exist."""
        if not self._engine:
            return

        from sqlalchemy import text

        create_sql = """
        CREATE TABLE IF NOT EXISTS audit_events (
            id VARCHAR(36) PRIMARY KEY,
            event_type VARCHAR(50) NOT NULL,
            timestamp TIMESTAMP NOT NULL,
            actor_id VARCHAR(36),
            actor_type VARCHAR(50),
            resource_type VARCHAR(50),
            resource_id VARCHAR(36),
            action TEXT NOT NULL,
            details TEXT,
            severity VARCHAR(20),
            tenant_id VARCHAR(36),
            ip_address VARCHAR(45),
            user_agent TEXT,
            session_id VARCHAR(36),
            request_id VARCHAR(36),
            status VARCHAR(20),
            error_message TEXT,
            previous_hash VARCHAR(64),
            hash VARCHAR(64),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_events(timestamp);
        CREATE INDEX IF NOT EXISTS idx_audit_tenant ON audit_events(tenant_id);
        CREATE INDEX IF NOT EXISTS idx_audit_actor ON audit_events(actor_id);
        CREATE INDEX IF NOT EXISTS idx_audit_type ON audit_events(event_type);
        """

        with self._engine.connect() as conn:
            for statement in create_sql.split(";"):
                if statement.strip():
                    conn.execute(text(statement))
            conn.commit()

    async def store(self, event: AuditEvent) -> None:
        if not self._session_factory:
            await self.initialize()

        from sqlalchemy import text

        insert_sql = """
        INSERT INTO audit_events (
            id, event_type, timestamp, actor_id, actor_type,
            resource_type, resource_id, action, details, severity,
            tenant_id, ip_address, user_agent, session_id, request_id,
            status, error_message, previous_hash, hash
        ) VALUES (
            :id, :event_type, :timestamp, :actor_id, :actor_type,
            :resource_type, :resource_id, :action, :details, :severity,
            :tenant_id, :ip_address, :user_agent, :session_id, :request_id,
            :status, :error_message, :previous_hash, :hash
        )
        """

        with self._session_factory() as session:
            session.execute(text(insert_sql), {
                "id": event.id,
                "event_type": event.event_type.value,
                "timestamp": event.timestamp,
                "actor_id": event.actor_id,
                "actor_type": event.actor_type,
                "resource_type": event.resource_type,
                "resource_id": event.resource_id,
                "action": event.action,
                "details": json.dumps(event.details),
                "severity": event.severity.value,
                "tenant_id": event.tenant_id,
                "ip_address": event.ip_address,
                "user_agent": event.user_agent,
                "session_id": event.session_id,
                "request_id": event.request_id,
                "status": event.status,
                "error_message": event.error_message,
                "previous_hash": event.previous_hash,
                "hash": event.hash,
            })
            session.commit()

    async def get(self, event_id: str) -> Optional[AuditEvent]:
        if not self._session_factory:
            await self.initialize()

        from sqlalchemy import text

        with self._session_factory() as session:
            result = session.execute(
                text("SELECT * FROM audit_events WHERE id = :id"),
                {"id": event_id}
            ).fetchone()

            if result:
                return self._row_to_event(result)

        return None

    def _row_to_event(self, row) -> AuditEvent:
        """Convert database row to AuditEvent."""
        from .models import AuditEventType, AuditSeverity

        return AuditEvent(
            id=row.id,
            event_type=AuditEventType(row.event_type),
            timestamp=row.timestamp,
            actor_id=row.actor_id,
            actor_type=row.actor_type,
            resource_type=row.resource_type,
            resource_id=row.resource_id,
            action=row.action,
            details=json.loads(row.details) if row.details else {},
            severity=AuditSeverity(row.severity),
            tenant_id=row.tenant_id,
            ip_address=row.ip_address,
            user_agent=row.user_agent,
            session_id=row.session_id,
            request_id=row.request_id,
            status=row.status,
            error_message=row.error_message,
            previous_hash=row.previous_hash,
            hash=row.hash,
        )

    async def query(self, query: AuditQuery) -> List[AuditEvent]:
        if not self._session_factory:
            await self.initialize()

        from sqlalchemy import text

        sql_parts = ["SELECT * FROM audit_events WHERE 1=1"]
        params = {}

        if query.event_types:
            placeholders = [f":et{i}" for i in range(len(query.event_types))]
            sql_parts.append(f"AND event_type IN ({','.join(placeholders)})")
            for i, et in enumerate(query.event_types):
                params[f"et{i}"] = et.value

        if query.actor_id:
            sql_parts.append("AND actor_id = :actor_id")
            params["actor_id"] = query.actor_id

        if query.resource_type:
            sql_parts.append("AND resource_type = :resource_type")
            params["resource_type"] = query.resource_type

        if query.resource_id:
            sql_parts.append("AND resource_id = :resource_id")
            params["resource_id"] = query.resource_id

        if query.tenant_id:
            sql_parts.append("AND tenant_id = :tenant_id")
            params["tenant_id"] = query.tenant_id

        if query.start_time:
            sql_parts.append("AND timestamp >= :start_time")
            params["start_time"] = query.start_time

        if query.end_time:
            sql_parts.append("AND timestamp <= :end_time")
            params["end_time"] = query.end_time

        if query.severity:
            placeholders = [f":sev{i}" for i in range(len(query.severity))]
            sql_parts.append(f"AND severity IN ({','.join(placeholders)})")
            for i, sev in enumerate(query.severity):
                params[f"sev{i}"] = sev.value

        if query.status:
            sql_parts.append("AND status = :status")
            params["status"] = query.status

        if query.search:
            sql_parts.append("AND (action LIKE :search OR details LIKE :search)")
            params["search"] = f"%{query.search}%"

        sql_parts.append("ORDER BY timestamp DESC")
        sql_parts.append(f"LIMIT {query.limit} OFFSET {query.offset}")

        sql = " ".join(sql_parts)

        with self._session_factory() as session:
            results = session.execute(text(sql), params).fetchall()
            return [self._row_to_event(row) for row in results]

    async def delete_before(self, cutoff: datetime) -> int:
        if not self._session_factory:
            await self.initialize()

        from sqlalchemy import text

        with self._session_factory() as session:
            result = session.execute(
                text("DELETE FROM audit_events WHERE timestamp < :cutoff"),
                {"cutoff": cutoff}
            )
            session.commit()
            return result.rowcount
