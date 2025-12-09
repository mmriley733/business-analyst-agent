"""
Collaboration Coordinator
Owner: Dev (Coder Agent)

Central coordinator for agent collaboration.
"""

import asyncio
import logging
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from .models import (
    CollaborationRequest,
    CollaborationSession,
    CollaborationStatus,
    DelegatedTask,
    SharedContext,
    Conflict,
)
from .delegation import TaskDelegator
from .context import ContextManager, MemoryStore
from .conflicts import ConflictResolver, ResourceLockManager
from .protocols import CollaborationProtocol, HandoffProtocol

logger = logging.getLogger(__name__)


class CollaborationCoordinator:
    """
    Central coordinator for agent collaboration.

    Manages all aspects of agent-to-agent collaboration:
    - Session management
    - Task delegation
    - Context sharing
    - Conflict resolution
    - Communication protocols
    """

    def __init__(self):
        # Core services
        self.delegator = TaskDelegator()
        self.context_manager = ContextManager()
        self.memory_store = MemoryStore()
        self.conflict_resolver = ConflictResolver()
        self.lock_manager = ResourceLockManager()
        self.protocol = CollaborationProtocol()
        self.handoff_protocol = HandoffProtocol(self.protocol)

        # State
        self._requests: Dict[str, CollaborationRequest] = {}
        self._sessions: Dict[str, CollaborationSession] = {}
        self._agent_sessions: Dict[str, List[str]] = {}  # agent_id -> session_ids

        # Event handlers
        self._event_handlers: Dict[str, List[Callable]] = {}

    def register_agent(
        self,
        agent_id: str,
        capabilities: List[str] = None,
        message_handler: Callable = None,
        delegation_handler: Callable = None,
    ):
        """
        Register an agent for collaboration.

        Args:
            agent_id: Agent identifier
            capabilities: Agent capabilities
            message_handler: Handler for incoming messages
            delegation_handler: Handler for delegated tasks
        """
        if message_handler:
            # Register for common actions
            for action in ["ping", "status", "collaborate", "handoff"]:
                self.protocol.register_handler(agent_id, action, message_handler)

        if delegation_handler:
            self.delegator.register_handler(agent_id, delegation_handler)

        logger.info(f"Agent registered for collaboration: {agent_id}")

    async def request_collaboration(
        self,
        requester_id: str,
        target_agents: List[str],
        purpose: str,
        description: str = "",
        task_id: str = None,
        required_capabilities: List[str] = None,
        expected_duration_minutes: int = 60,
    ) -> CollaborationRequest:
        """
        Request collaboration with other agents.

        Args:
            requester_id: ID of requesting agent
            target_agents: IDs of agents to collaborate with
            purpose: Purpose of collaboration
            description: Detailed description
            task_id: Related task ID
            required_capabilities: Required capabilities
            expected_duration_minutes: Expected duration

        Returns:
            The collaboration request
        """
        request = CollaborationRequest(
            requester_id=requester_id,
            target_agents=target_agents,
            purpose=purpose,
            description=description,
            task_id=task_id,
            required_capabilities=required_capabilities or [],
            expected_duration_minutes=expected_duration_minutes,
        )

        self._requests[request.id] = request

        # Send collaboration requests to target agents
        for agent_id in target_agents:
            await self.protocol.send(
                sender_id=requester_id,
                recipient_id=agent_id,
                action="collaborate.request",
                payload=request.to_dict(),
            )

        logger.info(
            f"Collaboration requested by {requester_id} with {target_agents}"
        )

        await self._emit_event("collaboration_requested", request)

        return request

    async def respond_to_request(
        self,
        request_id: str,
        agent_id: str,
        accept: bool,
        reason: str = None,
    ) -> CollaborationRequest:
        """Respond to a collaboration request."""
        request = self._requests.get(request_id)
        if not request:
            raise ValueError(f"Request not found: {request_id}")

        response = "accepted" if accept else "rejected"
        request.responses[agent_id] = response

        # Check if all agents have responded
        all_responded = len(request.responses) == len(request.target_agents)
        all_accepted = all(r == "accepted" for r in request.responses.values())

        if all_responded:
            if all_accepted:
                request.status = "accepted"
                # Start collaboration session
                await self.start_session(request)
            else:
                request.status = "rejected"

        # Notify requester
        await self.protocol.send(
            sender_id=agent_id,
            recipient_id=request.requester_id,
            action="collaborate.response",
            payload={
                "request_id": request_id,
                "accepted": accept,
                "reason": reason,
                "all_accepted": all_accepted if all_responded else None,
            },
        )

        return request

    async def start_session(
        self,
        request: CollaborationRequest = None,
        participants: List[str] = None,
        purpose: str = None,
        leader_id: str = None,
    ) -> CollaborationSession:
        """
        Start a collaboration session.

        Can be started from a request or directly with participants.
        """
        if request:
            participants = [request.requester_id] + request.target_agents
            purpose = request.purpose
            leader_id = request.requester_id
        elif not participants:
            raise ValueError("Must provide request or participants")

        session = CollaborationSession(
            participants=participants,
            leader_id=leader_id or participants[0],
            purpose=purpose or "",
            task_id=request.task_id if request else None,
        )
        session.start()

        # Create shared context
        context = self.context_manager.create_context(
            session_id=session.id,
            owner_id=session.leader_id,
            participants=participants,
        )
        session.shared_context_id = context.id

        self._sessions[session.id] = session

        # Track sessions per agent
        for participant in participants:
            if participant not in self._agent_sessions:
                self._agent_sessions[participant] = []
            self._agent_sessions[participant].append(session.id)

        # Notify participants
        await self.protocol.broadcast(
            sender_id=session.leader_id,
            action="session.started",
            payload=session.to_dict(),
            session_id=session.id,
        )

        logger.info(f"Collaboration session started: {session.id}")
        await self._emit_event("session_started", session)

        return session

    async def delegate_in_session(
        self,
        session_id: str,
        delegator_id: str,
        delegatee_id: str,
        title: str,
        description: str,
        priority: str = "medium",
        context: Dict[str, Any] = None,
    ) -> DelegatedTask:
        """Delegate a task within a collaboration session."""
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session not found: {session_id}")

        if delegator_id not in session.participants:
            raise ValueError("Delegator is not a session participant")

        if delegatee_id not in session.participants:
            raise ValueError("Delegatee is not a session participant")

        # Get shared context
        shared_context = {}
        if session.shared_context_id:
            ctx = self.context_manager.get_context(
                session.shared_context_id,
                delegator_id
            )
            if ctx:
                shared_context = ctx.data

        # Merge contexts
        full_context = {**shared_context, **(context or {})}

        task = await self.delegator.delegate(
            delegator_id=delegator_id,
            delegatee_id=delegatee_id,
            title=title,
            description=description,
            priority=priority,
            context=full_context,
        )

        session.delegations_made += 1

        logger.info(f"Task delegated in session {session_id}: {task.id}")
        return task

    async def share_in_session(
        self,
        session_id: str,
        agent_id: str,
        key: str,
        value: Any,
    ):
        """Share data in a session's shared context."""
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session not found: {session_id}")

        if agent_id not in session.participants:
            raise ValueError("Agent is not a session participant")

        if session.shared_context_id:
            await self.context_manager.update(
                context_id=session.shared_context_id,
                key=key,
                value=value,
                updater_id=agent_id,
            )

    async def report_conflict(
        self,
        session_id: str,
        reporter_id: str,
        conflict_type: str,
        description: str,
        parties: List[str],
        positions: Dict[str, Any],
    ) -> Conflict:
        """Report a conflict within a session."""
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session not found: {session_id}")

        from .models import ConflictType

        conflict = await self.conflict_resolver.detect_conflict(
            conflict_type=ConflictType(conflict_type),
            description=description,
            parties=parties,
            positions=positions,
            session_id=session_id,
        )

        session.conflicts_resolved += 1  # Will update when resolved

        await self._emit_event("conflict_detected", conflict)

        return conflict

    async def end_session(
        self,
        session_id: str,
        outcomes: List[Dict[str, Any]] = None,
        artifacts: List[str] = None,
    ) -> CollaborationSession:
        """End a collaboration session."""
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session not found: {session_id}")

        session.complete(outcomes)
        if artifacts:
            session.artifacts = artifacts

        # Notify participants
        await self.protocol.broadcast(
            sender_id=session.leader_id,
            action="session.ended",
            payload=session.to_dict(),
            session_id=session_id,
        )

        # Store session memory
        self.memory_store.store_shared_memory(
            topic=f"session:{session_id}",
            content={
                "purpose": session.purpose,
                "outcomes": session.outcomes,
                "participants": session.participants,
            },
            contributors=session.participants,
        )

        logger.info(f"Collaboration session ended: {session_id}")
        await self._emit_event("session_ended", session)

        return session

    def get_session(self, session_id: str) -> Optional[CollaborationSession]:
        """Get a collaboration session."""
        return self._sessions.get(session_id)

    def get_active_sessions(
        self,
        agent_id: str = None,
    ) -> List[CollaborationSession]:
        """Get active collaboration sessions."""
        sessions = [
            s for s in self._sessions.values()
            if s.status == CollaborationStatus.ACTIVE
        ]

        if agent_id:
            sessions = [s for s in sessions if agent_id in s.participants]

        return sessions

    async def send_message(
        self,
        session_id: str,
        sender_id: str,
        action: str,
        payload: Dict[str, Any] = None,
        recipient_id: str = None,
    ):
        """Send a message within a session."""
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session not found: {session_id}")

        if sender_id not in session.participants:
            raise ValueError("Sender is not a session participant")

        if recipient_id:
            await self.protocol.send(
                sender_id=sender_id,
                recipient_id=recipient_id,
                action=action,
                payload=payload,
                session_id=session_id,
            )
        else:
            await self.protocol.broadcast(
                sender_id=sender_id,
                action=action,
                payload=payload,
                session_id=session_id,
                exclude=[sender_id],
            )

        session.messages_exchanged += 1

    async def handoff_work(
        self,
        from_agent: str,
        to_agent: str,
        task_id: str,
        context: Dict[str, Any],
        reason: str,
    ) -> str:
        """Hand off work from one agent to another."""
        return await self.handoff_protocol.initiate_handoff(
            from_agent=from_agent,
            to_agent=to_agent,
            task_id=task_id,
            context=context,
            reason=reason,
        )

    def on_event(self, event_type: str, handler: Callable):
        """Register an event handler."""
        if event_type not in self._event_handlers:
            self._event_handlers[event_type] = []
        self._event_handlers[event_type].append(handler)

    async def _emit_event(self, event_type: str, data: Any):
        """Emit an event to handlers."""
        for handler in self._event_handlers.get(event_type, []):
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(data)
                else:
                    handler(data)
            except Exception as e:
                logger.error(f"Error in event handler: {e}")

    def get_collaboration_stats(self) -> Dict[str, Any]:
        """Get collaboration statistics."""
        all_sessions = list(self._sessions.values())
        active = [s for s in all_sessions if s.status == CollaborationStatus.ACTIVE]
        completed = [s for s in all_sessions if s.status == CollaborationStatus.COMPLETED]

        total_messages = sum(s.messages_exchanged for s in all_sessions)
        total_delegations = sum(s.delegations_made for s in all_sessions)

        delegation_stats = self.delegator.get_delegation_stats("") if hasattr(self.delegator, 'get_delegation_stats') else {}
        conflict_stats = self.conflict_resolver.get_conflict_stats()
        message_stats = self.protocol.get_message_stats()

        return {
            "sessions": {
                "total": len(all_sessions),
                "active": len(active),
                "completed": len(completed),
            },
            "messages": {
                "total": total_messages,
                **message_stats,
            },
            "delegations": {
                "total": total_delegations,
            },
            "conflicts": conflict_stats,
            "active_locks": len(self.lock_manager._locks),
        }

    def get_agent_collaboration_stats(self, agent_id: str) -> Dict[str, Any]:
        """Get collaboration statistics for an agent."""
        session_ids = self._agent_sessions.get(agent_id, [])
        sessions = [self._sessions[sid] for sid in session_ids if sid in self._sessions]

        led_sessions = [s for s in sessions if s.leader_id == agent_id]
        participated_sessions = [s for s in sessions if agent_id in s.participants]

        delegation_stats = {}
        for attr in ['_by_delegator', '_by_delegatee']:
            if hasattr(self.delegator, attr):
                delegator_dict = getattr(self.delegator, attr)
                if agent_id in delegator_dict:
                    if 'delegator' in attr:
                        delegation_stats['delegated_to_others'] = len(delegator_dict[agent_id])
                    else:
                        delegation_stats['received_from_others'] = len(delegator_dict[agent_id])

        return {
            "agent_id": agent_id,
            "sessions": {
                "total": len(sessions),
                "led": len(led_sessions),
                "participated": len(participated_sessions),
            },
            "delegations": delegation_stats,
            "messages_sent": sum(1 for m in self.protocol._message_history if m.sender_id == agent_id),
            "messages_received": sum(1 for m in self.protocol._message_history if m.recipient_id == agent_id),
        }
