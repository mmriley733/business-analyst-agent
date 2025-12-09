"""
Collaboration Protocols
Owner: Dev (Coder Agent)

Defines communication protocols for agent collaboration.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
import uuid

logger = logging.getLogger(__name__)


class MessageType(str, Enum):
    """Types of collaboration messages."""
    REQUEST = "request"
    RESPONSE = "response"
    BROADCAST = "broadcast"
    HANDOFF = "handoff"
    ACK = "ack"
    NACK = "nack"
    HEARTBEAT = "heartbeat"
    STATUS = "status"


class MessagePriority(str, Enum):
    """Message priority levels."""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


@dataclass
class CollaborationMessage:
    """A message in the collaboration protocol."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    message_type: MessageType = MessageType.REQUEST
    priority: MessagePriority = MessagePriority.NORMAL

    # Routing
    sender_id: str = ""
    recipient_id: str = ""  # Empty for broadcast
    session_id: Optional[str] = None

    # Content
    action: str = ""
    payload: Dict[str, Any] = field(default_factory=dict)

    # Correlation
    correlation_id: Optional[str] = None  # For request/response pairing
    reply_to: Optional[str] = None

    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None

    # Status
    delivered: bool = False
    acknowledged: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "message_type": self.message_type.value,
            "priority": self.priority.value,
            "sender_id": self.sender_id,
            "recipient_id": self.recipient_id,
            "session_id": self.session_id,
            "action": self.action,
            "payload": self.payload,
            "correlation_id": self.correlation_id,
            "reply_to": self.reply_to,
            "created_at": self.created_at.isoformat(),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "delivered": self.delivered,
            "acknowledged": self.acknowledged,
        }


class CollaborationProtocol:
    """
    Defines and manages collaboration protocols.

    Features:
    - Request/Response patterns
    - Broadcast messaging
    - Handoff protocols
    - Acknowledgment tracking
    """

    def __init__(self):
        self._handlers: Dict[str, Dict[str, Callable]] = {}  # agent_id -> action -> handler
        self._message_queue: Dict[str, List[CollaborationMessage]] = {}  # agent_id -> messages
        self._pending_responses: Dict[str, asyncio.Future] = {}  # correlation_id -> future
        self._message_history: List[CollaborationMessage] = []

    def register_handler(
        self,
        agent_id: str,
        action: str,
        handler: Callable,
    ):
        """Register a handler for an action."""
        if agent_id not in self._handlers:
            self._handlers[agent_id] = {}
        self._handlers[agent_id][action] = handler

    async def send(
        self,
        sender_id: str,
        recipient_id: str,
        action: str,
        payload: Dict[str, Any] = None,
        priority: MessagePriority = MessagePriority.NORMAL,
        session_id: str = None,
        expect_response: bool = False,
        timeout_seconds: int = 30,
    ) -> Optional[CollaborationMessage]:
        """
        Send a message to another agent.

        Args:
            sender_id: Sending agent ID
            recipient_id: Receiving agent ID
            action: Action to perform
            payload: Message payload
            priority: Message priority
            session_id: Optional session ID
            expect_response: Whether to wait for response
            timeout_seconds: Response timeout

        Returns:
            Response message if expect_response=True
        """
        message = CollaborationMessage(
            message_type=MessageType.REQUEST,
            priority=priority,
            sender_id=sender_id,
            recipient_id=recipient_id,
            session_id=session_id,
            action=action,
            payload=payload or {},
            correlation_id=str(uuid.uuid4()) if expect_response else None,
        )

        # Queue message
        await self._queue_message(message)

        # Track history
        self._message_history.append(message)

        logger.debug(f"Message sent: {action} from {sender_id} to {recipient_id}")

        if expect_response:
            return await self._wait_for_response(message.correlation_id, timeout_seconds)

        return message

    async def _queue_message(self, message: CollaborationMessage):
        """Queue a message for delivery."""
        recipient = message.recipient_id

        if recipient not in self._message_queue:
            self._message_queue[recipient] = []

        self._message_queue[recipient].append(message)

        # Try immediate delivery
        await self._deliver_message(message)

    async def _deliver_message(self, message: CollaborationMessage):
        """Attempt to deliver a message."""
        recipient = message.recipient_id
        handlers = self._handlers.get(recipient, {})
        handler = handlers.get(message.action)

        if handler:
            try:
                if asyncio.iscoroutinefunction(handler):
                    response = await handler(message)
                else:
                    response = handler(message)

                message.delivered = True

                # Send response if expected
                if message.correlation_id and response:
                    await self._send_response(message, response)

            except Exception as e:
                logger.error(f"Error delivering message: {e}")
                # Send NACK
                if message.correlation_id:
                    await self._send_nack(message, str(e))

    async def _send_response(
        self,
        original_message: CollaborationMessage,
        response_payload: Any,
    ):
        """Send a response to a request."""
        response = CollaborationMessage(
            message_type=MessageType.RESPONSE,
            sender_id=original_message.recipient_id,
            recipient_id=original_message.sender_id,
            action=f"{original_message.action}.response",
            payload={"result": response_payload},
            correlation_id=original_message.correlation_id,
            session_id=original_message.session_id,
        )

        # Resolve pending future
        if original_message.correlation_id in self._pending_responses:
            self._pending_responses[original_message.correlation_id].set_result(response)

    async def _send_nack(
        self,
        original_message: CollaborationMessage,
        error: str,
    ):
        """Send a negative acknowledgment."""
        nack = CollaborationMessage(
            message_type=MessageType.NACK,
            sender_id=original_message.recipient_id,
            recipient_id=original_message.sender_id,
            action=f"{original_message.action}.nack",
            payload={"error": error},
            correlation_id=original_message.correlation_id,
        )

        if original_message.correlation_id in self._pending_responses:
            self._pending_responses[original_message.correlation_id].set_exception(
                Exception(error)
            )

    async def _wait_for_response(
        self,
        correlation_id: str,
        timeout_seconds: int,
    ) -> Optional[CollaborationMessage]:
        """Wait for a response to a request."""
        future = asyncio.get_event_loop().create_future()
        self._pending_responses[correlation_id] = future

        try:
            response = await asyncio.wait_for(future, timeout=timeout_seconds)
            return response
        except asyncio.TimeoutError:
            logger.warning(f"Response timeout for {correlation_id}")
            return None
        finally:
            del self._pending_responses[correlation_id]

    async def broadcast(
        self,
        sender_id: str,
        action: str,
        payload: Dict[str, Any] = None,
        session_id: str = None,
        exclude: List[str] = None,
    ):
        """Broadcast a message to all agents."""
        exclude = exclude or []
        recipients = [
            agent_id for agent_id in self._handlers.keys()
            if agent_id != sender_id and agent_id not in exclude
        ]

        for recipient in recipients:
            await self.send(
                sender_id=sender_id,
                recipient_id=recipient,
                action=action,
                payload=payload,
                session_id=session_id,
            )

        logger.debug(f"Broadcast sent: {action} from {sender_id} to {len(recipients)} agents")

    async def handoff(
        self,
        from_agent_id: str,
        to_agent_id: str,
        context: Dict[str, Any],
        reason: str = "",
    ) -> bool:
        """
        Hand off work from one agent to another.

        Args:
            from_agent_id: Agent handing off
            to_agent_id: Agent receiving handoff
            context: Context to pass
            reason: Reason for handoff

        Returns:
            True if handoff accepted
        """
        message = CollaborationMessage(
            message_type=MessageType.HANDOFF,
            priority=MessagePriority.HIGH,
            sender_id=from_agent_id,
            recipient_id=to_agent_id,
            action="handoff",
            payload={
                "context": context,
                "reason": reason,
            },
            correlation_id=str(uuid.uuid4()),
        )

        response = await self._wait_for_response(message.correlation_id, timeout_seconds=30)

        if response and response.message_type == MessageType.ACK:
            logger.info(f"Handoff completed: {from_agent_id} -> {to_agent_id}")
            return True

        logger.warning(f"Handoff failed: {from_agent_id} -> {to_agent_id}")
        return False

    async def acknowledge(
        self,
        original_message: CollaborationMessage,
        agent_id: str,
    ):
        """Send an acknowledgment for a message."""
        ack = CollaborationMessage(
            message_type=MessageType.ACK,
            sender_id=agent_id,
            recipient_id=original_message.sender_id,
            action=f"{original_message.action}.ack",
            correlation_id=original_message.correlation_id,
        )

        original_message.acknowledged = True

        if original_message.correlation_id in self._pending_responses:
            self._pending_responses[original_message.correlation_id].set_result(ack)

    def get_pending_messages(self, agent_id: str) -> List[CollaborationMessage]:
        """Get pending messages for an agent."""
        return [
            m for m in self._message_queue.get(agent_id, [])
            if not m.delivered
        ]

    def get_message_stats(self) -> Dict[str, Any]:
        """Get messaging statistics."""
        total = len(self._message_history)
        delivered = len([m for m in self._message_history if m.delivered])
        acknowledged = len([m for m in self._message_history if m.acknowledged])

        by_type = {}
        for m in self._message_history:
            by_type[m.message_type.value] = by_type.get(m.message_type.value, 0) + 1

        by_action = {}
        for m in self._message_history:
            by_action[m.action] = by_action.get(m.action, 0) + 1

        return {
            "total_messages": total,
            "delivered": delivered,
            "acknowledged": acknowledged,
            "delivery_rate": delivered / total if total > 0 else 0,
            "by_type": by_type,
            "by_action": dict(sorted(by_action.items(), key=lambda x: -x[1])[:10]),
        }


class HandoffProtocol:
    """
    Specialized protocol for work handoffs between agents.
    """

    def __init__(self, protocol: CollaborationProtocol):
        self.protocol = protocol
        self._active_handoffs: Dict[str, Dict[str, Any]] = {}

    async def initiate_handoff(
        self,
        from_agent: str,
        to_agent: str,
        task_id: str,
        context: Dict[str, Any],
        reason: str,
    ) -> str:
        """Initiate a work handoff."""
        handoff_id = str(uuid.uuid4())

        self._active_handoffs[handoff_id] = {
            "from_agent": from_agent,
            "to_agent": to_agent,
            "task_id": task_id,
            "context": context,
            "reason": reason,
            "status": "pending",
            "initiated_at": datetime.utcnow().isoformat(),
        }

        success = await self.protocol.handoff(
            from_agent_id=from_agent,
            to_agent_id=to_agent,
            context={"handoff_id": handoff_id, "task_id": task_id, **context},
            reason=reason,
        )

        if success:
            self._active_handoffs[handoff_id]["status"] = "accepted"
        else:
            self._active_handoffs[handoff_id]["status"] = "rejected"

        return handoff_id

    def get_handoff_status(self, handoff_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a handoff."""
        return self._active_handoffs.get(handoff_id)

    def complete_handoff(self, handoff_id: str):
        """Mark a handoff as complete."""
        if handoff_id in self._active_handoffs:
            self._active_handoffs[handoff_id]["status"] = "completed"
            self._active_handoffs[handoff_id]["completed_at"] = datetime.utcnow().isoformat()
