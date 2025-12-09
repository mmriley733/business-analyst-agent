"""
Real-Time Collaboration
Owner: Dev (Coder Agent)

WebSocket-based collaboration for multi-user agent interactions.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set
import uuid
import json

logger = logging.getLogger(__name__)


class SessionState(str, Enum):
    """Collaboration session state."""
    ACTIVE = "active"
    PAUSED = "paused"
    CLOSED = "closed"


class PresenceStatus(str, Enum):
    """User presence status."""
    ONLINE = "online"
    AWAY = "away"
    BUSY = "busy"
    OFFLINE = "offline"


class MessageType(str, Enum):
    """WebSocket message types."""
    JOIN = "join"
    LEAVE = "leave"
    MESSAGE = "message"
    PRESENCE = "presence"
    CURSOR = "cursor"
    SELECTION = "selection"
    OPERATION = "operation"
    SYNC = "sync"
    ACK = "ack"
    ERROR = "error"


class ConflictType(str, Enum):
    """Types of conflicts."""
    CONCURRENT_EDIT = "concurrent_edit"
    DELETE_UPDATE = "delete_update"
    REORDER = "reorder"
    MERGE = "merge"


@dataclass
class Participant:
    """A session participant."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    display_name: str = ""
    avatar_url: str = ""
    role: str = "viewer"  # viewer, editor, admin
    status: PresenceStatus = PresenceStatus.ONLINE

    # Presence info
    cursor_position: Optional[Dict[str, Any]] = None
    selection: Optional[Dict[str, Any]] = None
    current_view: str = ""
    last_activity: datetime = field(default_factory=datetime.utcnow)

    # Connection
    connection_id: str = ""
    connected_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "display_name": self.display_name,
            "role": self.role,
            "status": self.status.value,
            "cursor_position": self.cursor_position,
            "last_activity": self.last_activity.isoformat(),
        }


@dataclass
class Operation:
    """An operational transformation operation."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    type: str = ""  # insert, delete, update, move
    path: List[str] = field(default_factory=list)
    value: Any = None
    previous_value: Any = None
    timestamp: datetime = field(default_factory=datetime.utcnow)
    user_id: str = ""
    version: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type,
            "path": self.path,
            "value": self.value,
            "version": self.version,
            "user_id": self.user_id,
        }


@dataclass
class Conflict:
    """A conflict between operations."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    type: ConflictType = ConflictType.CONCURRENT_EDIT
    operations: List[Operation] = field(default_factory=list)
    resolved: bool = False
    resolution: Optional[Operation] = None
    resolved_by: str = ""
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class RealTimeSession:
    """A real-time collaboration session."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    resource_type: str = ""  # workflow, agent, task, etc.
    resource_id: str = ""

    # State
    state: SessionState = SessionState.ACTIVE
    version: int = 0

    # Participants
    participants: Dict[str, Participant] = field(default_factory=dict)
    max_participants: int = 50

    # Operations
    operations: List[Operation] = field(default_factory=list)
    pending_operations: List[Operation] = field(default_factory=list)

    # Conflicts
    conflicts: List[Conflict] = field(default_factory=list)

    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    # Creator
    created_by: str = ""

    def add_participant(self, participant: Participant) -> bool:
        """Add a participant to the session."""
        if len(self.participants) >= self.max_participants:
            return False
        self.participants[participant.id] = participant
        return True

    def remove_participant(self, participant_id: str) -> Optional[Participant]:
        """Remove a participant from the session."""
        return self.participants.pop(participant_id, None)

    def get_participant(self, participant_id: str) -> Optional[Participant]:
        """Get a participant by ID."""
        return self.participants.get(participant_id)

    def apply_operation(self, operation: Operation) -> bool:
        """Apply an operation to the session."""
        operation.version = self.version + 1
        self.operations.append(operation)
        self.version = operation.version
        self.updated_at = datetime.utcnow()
        return True

    def get_operations_since(self, version: int) -> List[Operation]:
        """Get operations since a version."""
        return [op for op in self.operations if op.version > version]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "resource_type": self.resource_type,
            "resource_id": self.resource_id,
            "state": self.state.value,
            "version": self.version,
            "participant_count": len(self.participants),
            "created_at": self.created_at.isoformat(),
        }


class WebSocketConnection:
    """Represents a WebSocket connection."""

    def __init__(self, connection_id: str, websocket: Any):
        self.id = connection_id
        self.websocket = websocket
        self.user_id: str = ""
        self.session_id: str = ""
        self.participant_id: str = ""
        self.connected_at = datetime.utcnow()
        self.last_ping = datetime.utcnow()

    async def send(self, message: Dict[str, Any]) -> bool:
        """Send a message."""
        try:
            # Would send via actual WebSocket
            logger.debug(f"Would send to {self.id}: {message.get('type')}")
            return True
        except Exception as e:
            logger.error(f"Send error: {e}")
            return False

    async def close(self, code: int = 1000, reason: str = "") -> None:
        """Close the connection."""
        logger.debug(f"Would close {self.id}: {reason}")


class WebSocketManager:
    """
    Manages WebSocket connections.

    Features:
    - Connection lifecycle
    - Message routing
    - Heartbeat/ping-pong
    - Connection pooling
    """

    def __init__(self):
        self._connections: Dict[str, WebSocketConnection] = {}
        self._user_connections: Dict[str, Set[str]] = {}  # user_id -> connection_ids
        self._session_connections: Dict[str, Set[str]] = {}  # session_id -> connection_ids
        self._message_handlers: Dict[MessageType, List[Callable]] = {}
        self._heartbeat_interval = 30  # seconds

    async def connect(
        self,
        websocket: Any,
        user_id: str,
        session_id: str = None,
    ) -> WebSocketConnection:
        """Handle new connection."""
        connection_id = str(uuid.uuid4())
        connection = WebSocketConnection(connection_id, websocket)
        connection.user_id = user_id
        connection.session_id = session_id or ""

        self._connections[connection_id] = connection

        # Track by user
        if user_id not in self._user_connections:
            self._user_connections[user_id] = set()
        self._user_connections[user_id].add(connection_id)

        # Track by session
        if session_id:
            if session_id not in self._session_connections:
                self._session_connections[session_id] = set()
            self._session_connections[session_id].add(connection_id)

        logger.info(f"WebSocket connected: {connection_id} (user: {user_id})")
        return connection

    async def disconnect(self, connection_id: str) -> None:
        """Handle disconnection."""
        connection = self._connections.pop(connection_id, None)
        if not connection:
            return

        # Remove from user tracking
        if connection.user_id in self._user_connections:
            self._user_connections[connection.user_id].discard(connection_id)
            if not self._user_connections[connection.user_id]:
                del self._user_connections[connection.user_id]

        # Remove from session tracking
        if connection.session_id in self._session_connections:
            self._session_connections[connection.session_id].discard(connection_id)
            if not self._session_connections[connection.session_id]:
                del self._session_connections[connection.session_id]

        logger.info(f"WebSocket disconnected: {connection_id}")

    async def send_to_connection(
        self,
        connection_id: str,
        message: Dict[str, Any],
    ) -> bool:
        """Send message to specific connection."""
        connection = self._connections.get(connection_id)
        if connection:
            return await connection.send(message)
        return False

    async def send_to_user(
        self,
        user_id: str,
        message: Dict[str, Any],
    ) -> int:
        """Send message to all user's connections."""
        connection_ids = self._user_connections.get(user_id, set())
        sent = 0
        for conn_id in connection_ids:
            if await self.send_to_connection(conn_id, message):
                sent += 1
        return sent

    async def send_to_session(
        self,
        session_id: str,
        message: Dict[str, Any],
        exclude_connection: str = None,
    ) -> int:
        """Send message to all session connections."""
        connection_ids = self._session_connections.get(session_id, set())
        sent = 0
        for conn_id in connection_ids:
            if conn_id != exclude_connection:
                if await self.send_to_connection(conn_id, message):
                    sent += 1
        return sent

    async def broadcast(
        self,
        message: Dict[str, Any],
        exclude_connection: str = None,
    ) -> int:
        """Broadcast to all connections."""
        sent = 0
        for conn_id in list(self._connections.keys()):
            if conn_id != exclude_connection:
                if await self.send_to_connection(conn_id, message):
                    sent += 1
        return sent

    def on_message(self, message_type: MessageType, handler: Callable) -> None:
        """Register message handler."""
        if message_type not in self._message_handlers:
            self._message_handlers[message_type] = []
        self._message_handlers[message_type].append(handler)

    async def handle_message(
        self,
        connection_id: str,
        raw_message: str,
    ) -> Dict[str, Any]:
        """Handle incoming message."""
        try:
            message = json.loads(raw_message)
            msg_type = MessageType(message.get("type", "message"))

            handlers = self._message_handlers.get(msg_type, [])
            for handler in handlers:
                await handler(connection_id, message)

            return {"status": "ok"}

        except Exception as e:
            logger.error(f"Message handling error: {e}")
            return {"status": "error", "error": str(e)}

    def get_connection(self, connection_id: str) -> Optional[WebSocketConnection]:
        """Get connection by ID."""
        return self._connections.get(connection_id)

    def get_user_connections(self, user_id: str) -> List[WebSocketConnection]:
        """Get all connections for a user."""
        conn_ids = self._user_connections.get(user_id, set())
        return [self._connections[cid] for cid in conn_ids if cid in self._connections]

    def get_session_connections(self, session_id: str) -> List[WebSocketConnection]:
        """Get all connections in a session."""
        conn_ids = self._session_connections.get(session_id, set())
        return [self._connections[cid] for cid in conn_ids if cid in self._connections]

    def get_stats(self) -> Dict[str, Any]:
        """Get connection statistics."""
        return {
            "total_connections": len(self._connections),
            "unique_users": len(self._user_connections),
            "active_sessions": len(self._session_connections),
        }


class PresenceTracker:
    """
    Tracks user presence across sessions.

    Features:
    - Online/offline status
    - Last seen tracking
    - Cursor positions
    - Activity monitoring
    """

    def __init__(self, ws_manager: WebSocketManager):
        self.ws_manager = ws_manager
        self._presence: Dict[str, Dict[str, Participant]] = {}  # session_id -> user_id -> Participant
        self._global_status: Dict[str, PresenceStatus] = {}  # user_id -> status
        self._idle_timeout = 300  # seconds

    async def join_session(
        self,
        session_id: str,
        user_id: str,
        display_name: str,
        role: str = "viewer",
    ) -> Participant:
        """User joins a session."""
        participant = Participant(
            user_id=user_id,
            display_name=display_name,
            role=role,
            status=PresenceStatus.ONLINE,
        )

        if session_id not in self._presence:
            self._presence[session_id] = {}
        self._presence[session_id][user_id] = participant

        self._global_status[user_id] = PresenceStatus.ONLINE

        # Notify others
        await self.ws_manager.send_to_session(
            session_id,
            {
                "type": MessageType.PRESENCE.value,
                "action": "join",
                "participant": participant.to_dict(),
            },
        )

        return participant

    async def leave_session(
        self,
        session_id: str,
        user_id: str,
    ) -> None:
        """User leaves a session."""
        if session_id in self._presence:
            participant = self._presence[session_id].pop(user_id, None)

            if participant:
                await self.ws_manager.send_to_session(
                    session_id,
                    {
                        "type": MessageType.PRESENCE.value,
                        "action": "leave",
                        "user_id": user_id,
                    },
                )

            if not self._presence[session_id]:
                del self._presence[session_id]

    async def update_cursor(
        self,
        session_id: str,
        user_id: str,
        position: Dict[str, Any],
    ) -> None:
        """Update user's cursor position."""
        if session_id in self._presence and user_id in self._presence[session_id]:
            participant = self._presence[session_id][user_id]
            participant.cursor_position = position
            participant.last_activity = datetime.utcnow()

            await self.ws_manager.send_to_session(
                session_id,
                {
                    "type": MessageType.CURSOR.value,
                    "user_id": user_id,
                    "position": position,
                },
            )

    async def update_selection(
        self,
        session_id: str,
        user_id: str,
        selection: Dict[str, Any],
    ) -> None:
        """Update user's selection."""
        if session_id in self._presence and user_id in self._presence[session_id]:
            participant = self._presence[session_id][user_id]
            participant.selection = selection
            participant.last_activity = datetime.utcnow()

            await self.ws_manager.send_to_session(
                session_id,
                {
                    "type": MessageType.SELECTION.value,
                    "user_id": user_id,
                    "selection": selection,
                },
            )

    async def update_status(
        self,
        user_id: str,
        status: PresenceStatus,
    ) -> None:
        """Update user's global status."""
        self._global_status[user_id] = status

        # Update in all sessions
        for session_id, participants in self._presence.items():
            if user_id in participants:
                participants[user_id].status = status
                await self.ws_manager.send_to_session(
                    session_id,
                    {
                        "type": MessageType.PRESENCE.value,
                        "action": "status",
                        "user_id": user_id,
                        "status": status.value,
                    },
                )

    def get_session_participants(
        self,
        session_id: str,
    ) -> List[Participant]:
        """Get all participants in a session."""
        return list(self._presence.get(session_id, {}).values())

    def get_user_status(self, user_id: str) -> PresenceStatus:
        """Get user's global status."""
        return self._global_status.get(user_id, PresenceStatus.OFFLINE)

    def is_user_online(self, user_id: str) -> bool:
        """Check if user is online."""
        return self._global_status.get(user_id) == PresenceStatus.ONLINE

    async def check_idle_users(self) -> None:
        """Check and update idle users."""
        now = datetime.utcnow()
        for session_id, participants in self._presence.items():
            for user_id, participant in participants.items():
                idle_seconds = (now - participant.last_activity).total_seconds()
                if idle_seconds > self._idle_timeout and participant.status == PresenceStatus.ONLINE:
                    await self.update_status(user_id, PresenceStatus.AWAY)


class ConflictResolver:
    """
    Resolves conflicts in collaborative editing.

    Features:
    - Operational transformation
    - Last-write-wins
    - Manual resolution
    - Conflict history
    """

    def __init__(self):
        self._resolution_strategies: Dict[ConflictType, Callable] = {
            ConflictType.CONCURRENT_EDIT: self._resolve_concurrent_edit,
            ConflictType.DELETE_UPDATE: self._resolve_delete_update,
            ConflictType.REORDER: self._resolve_reorder,
            ConflictType.MERGE: self._resolve_merge,
        }
        self._conflict_history: List[Conflict] = []

    def detect_conflict(
        self,
        op1: Operation,
        op2: Operation,
    ) -> Optional[Conflict]:
        """Detect if two operations conflict."""
        # Same path
        if op1.path == op2.path:
            return Conflict(
                type=ConflictType.CONCURRENT_EDIT,
                operations=[op1, op2],
            )

        # Delete vs update
        if op1.type == "delete" and op2.type == "update":
            if self._is_path_prefix(op1.path, op2.path):
                return Conflict(
                    type=ConflictType.DELETE_UPDATE,
                    operations=[op1, op2],
                )

        return None

    def _is_path_prefix(self, path1: List[str], path2: List[str]) -> bool:
        """Check if path1 is a prefix of path2."""
        if len(path1) > len(path2):
            return False
        return path1 == path2[:len(path1)]

    async def resolve(
        self,
        conflict: Conflict,
        strategy: str = "auto",
    ) -> Operation:
        """Resolve a conflict."""
        if strategy == "auto":
            resolver = self._resolution_strategies.get(conflict.type)
            if resolver:
                resolution = await resolver(conflict)
            else:
                resolution = await self._resolve_last_write_wins(conflict)
        elif strategy == "last_write_wins":
            resolution = await self._resolve_last_write_wins(conflict)
        else:
            # Default to last write wins
            resolution = await self._resolve_last_write_wins(conflict)

        conflict.resolved = True
        conflict.resolution = resolution
        self._conflict_history.append(conflict)

        return resolution

    async def _resolve_concurrent_edit(self, conflict: Conflict) -> Operation:
        """Resolve concurrent edit conflict."""
        # Use operational transformation
        ops = sorted(conflict.operations, key=lambda o: o.timestamp)
        transformed = self._transform_operations(ops)
        return transformed[-1]

    async def _resolve_delete_update(self, conflict: Conflict) -> Operation:
        """Resolve delete vs update conflict."""
        # Prefer update over delete (preserve data)
        for op in conflict.operations:
            if op.type == "update":
                return op
        return conflict.operations[0]

    async def _resolve_reorder(self, conflict: Conflict) -> Operation:
        """Resolve reorder conflict."""
        # Use last write wins
        return await self._resolve_last_write_wins(conflict)

    async def _resolve_merge(self, conflict: Conflict) -> Operation:
        """Resolve merge conflict."""
        # Create merged operation
        merged = Operation(
            type="update",
            path=conflict.operations[0].path,
            value=self._merge_values([op.value for op in conflict.operations]),
        )
        return merged

    async def _resolve_last_write_wins(self, conflict: Conflict) -> Operation:
        """Last write wins resolution."""
        return max(conflict.operations, key=lambda o: o.timestamp)

    def _transform_operations(self, operations: List[Operation]) -> List[Operation]:
        """Apply operational transformation."""
        # Simplified OT - would need full implementation
        transformed = []
        for op in operations:
            t_op = Operation(
                type=op.type,
                path=op.path,
                value=op.value,
                version=op.version,
                user_id=op.user_id,
            )
            transformed.append(t_op)
        return transformed

    def _merge_values(self, values: List[Any]) -> Any:
        """Merge multiple values."""
        if all(isinstance(v, str) for v in values):
            # Concatenate strings
            return " ".join(filter(None, values))
        elif all(isinstance(v, dict) for v in values):
            # Merge dicts
            merged = {}
            for v in values:
                merged.update(v)
            return merged
        else:
            # Return last value
            return values[-1] if values else None

    def get_conflict_history(
        self,
        limit: int = 100,
    ) -> List[Conflict]:
        """Get conflict resolution history."""
        return self._conflict_history[-limit:]


class CollaborationHub:
    """
    Central hub for real-time collaboration.

    Features:
    - Session management
    - Real-time updates
    - Presence tracking
    - Conflict resolution
    """

    def __init__(self):
        self.ws_manager = WebSocketManager()
        self.presence = PresenceTracker(self.ws_manager)
        self.conflict_resolver = ConflictResolver()
        self._sessions: Dict[str, RealTimeSession] = {}

    async def create_session(
        self,
        name: str,
        resource_type: str,
        resource_id: str,
        created_by: str,
    ) -> RealTimeSession:
        """Create a collaboration session."""
        session = RealTimeSession(
            name=name,
            resource_type=resource_type,
            resource_id=resource_id,
            created_by=created_by,
        )
        self._sessions[session.id] = session
        logger.info(f"Created collaboration session: {session.id}")
        return session

    def get_session(self, session_id: str) -> Optional[RealTimeSession]:
        """Get a session by ID."""
        return self._sessions.get(session_id)

    async def join_session(
        self,
        session_id: str,
        user_id: str,
        display_name: str,
        websocket: Any,
        role: str = "editor",
    ) -> Optional[Participant]:
        """User joins a session."""
        session = self._sessions.get(session_id)
        if not session:
            return None

        # Connect WebSocket
        connection = await self.ws_manager.connect(websocket, user_id, session_id)

        # Add presence
        participant = await self.presence.join_session(
            session_id, user_id, display_name, role
        )
        participant.connection_id = connection.id

        # Add to session
        session.add_participant(participant)

        # Send current state
        await self.ws_manager.send_to_connection(
            connection.id,
            {
                "type": MessageType.SYNC.value,
                "session": session.to_dict(),
                "participants": [p.to_dict() for p in session.participants.values()],
                "version": session.version,
            },
        )

        return participant

    async def leave_session(
        self,
        session_id: str,
        user_id: str,
    ) -> None:
        """User leaves a session."""
        session = self._sessions.get(session_id)
        if not session:
            return

        # Find participant
        participant = None
        for p in session.participants.values():
            if p.user_id == user_id:
                participant = p
                break

        if participant:
            # Disconnect WebSocket
            await self.ws_manager.disconnect(participant.connection_id)

            # Remove presence
            await self.presence.leave_session(session_id, user_id)

            # Remove from session
            session.remove_participant(participant.id)

    async def apply_operation(
        self,
        session_id: str,
        operation: Operation,
    ) -> Dict[str, Any]:
        """Apply an operation to a session."""
        session = self._sessions.get(session_id)
        if not session:
            return {"error": "Session not found"}

        # Check for conflicts
        for pending in session.pending_operations:
            conflict = self.conflict_resolver.detect_conflict(pending, operation)
            if conflict:
                resolution = await self.conflict_resolver.resolve(conflict)
                operation = resolution

        # Apply operation
        session.apply_operation(operation)

        # Broadcast to participants
        await self.ws_manager.send_to_session(
            session_id,
            {
                "type": MessageType.OPERATION.value,
                "operation": operation.to_dict(),
            },
        )

        return {"status": "applied", "version": session.version}

    async def close_session(self, session_id: str) -> bool:
        """Close a session."""
        session = self._sessions.get(session_id)
        if not session:
            return False

        session.state = SessionState.CLOSED

        # Notify all participants
        await self.ws_manager.send_to_session(
            session_id,
            {
                "type": MessageType.MESSAGE.value,
                "action": "session_closed",
            },
        )

        # Disconnect all
        for participant in list(session.participants.values()):
            await self.leave_session(session_id, participant.user_id)

        del self._sessions[session_id]
        return True

    def list_sessions(
        self,
        resource_type: str = None,
        state: SessionState = None,
    ) -> List[RealTimeSession]:
        """List sessions."""
        sessions = list(self._sessions.values())

        if resource_type:
            sessions = [s for s in sessions if s.resource_type == resource_type]
        if state:
            sessions = [s for s in sessions if s.state == state]

        return sessions

    def get_stats(self) -> Dict[str, Any]:
        """Get collaboration statistics."""
        sessions = list(self._sessions.values())
        ws_stats = self.ws_manager.get_stats()

        return {
            "active_sessions": len([s for s in sessions if s.state == SessionState.ACTIVE]),
            "total_participants": sum(len(s.participants) for s in sessions),
            **ws_stats,
        }
