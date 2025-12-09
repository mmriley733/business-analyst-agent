"""
Collaboration Data Models
Owner: Dev (Coder Agent)

Data models for agent collaboration.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid


class CollaborationStatus(str, Enum):
    """Status of a collaboration session."""
    PENDING = "pending"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class DelegationStatus(str, Enum):
    """Status of a delegated task."""
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    RETURNED = "returned"


class ConflictType(str, Enum):
    """Types of conflicts between agents."""
    RESOURCE = "resource"  # Competing for same resource
    PRIORITY = "priority"  # Different task priorities
    APPROACH = "approach"  # Different solutions proposed
    DATA = "data"  # Inconsistent data/state
    RESPONSIBILITY = "responsibility"  # Unclear ownership


class ResolutionStrategy(str, Enum):
    """Conflict resolution strategies."""
    VOTING = "voting"  # Democratic vote
    PRIORITY = "priority"  # Higher priority wins
    FIRST_COME = "first_come"  # First to claim wins
    MANAGER = "manager"  # Escalate to manager
    MERGE = "merge"  # Combine approaches
    DEFER = "defer"  # Postpone decision


@dataclass
class CollaborationRequest:
    """Request to start a collaboration."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    requester_id: str = ""
    target_agents: List[str] = field(default_factory=list)

    # Collaboration details
    purpose: str = ""
    description: str = ""
    task_id: Optional[str] = None

    # Requirements
    required_capabilities: List[str] = field(default_factory=list)
    expected_duration_minutes: int = 60

    # Status
    status: str = "pending"  # pending, accepted, rejected
    created_at: datetime = field(default_factory=datetime.utcnow)
    responses: Dict[str, str] = field(default_factory=dict)  # agent_id -> response

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "requester_id": self.requester_id,
            "target_agents": self.target_agents,
            "purpose": self.purpose,
            "description": self.description,
            "task_id": self.task_id,
            "required_capabilities": self.required_capabilities,
            "expected_duration_minutes": self.expected_duration_minutes,
            "status": self.status,
            "created_at": self.created_at.isoformat(),
            "responses": self.responses,
        }


@dataclass
class CollaborationSession:
    """Active collaboration session between agents."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    participants: List[str] = field(default_factory=list)
    leader_id: Optional[str] = None

    # Session details
    purpose: str = ""
    task_id: Optional[str] = None
    status: CollaborationStatus = CollaborationStatus.PENDING

    # Shared context
    shared_context_id: Optional[str] = None

    # Timeline
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None

    # Results
    outcomes: List[Dict[str, Any]] = field(default_factory=list)
    artifacts: List[str] = field(default_factory=list)

    # Metrics
    messages_exchanged: int = 0
    delegations_made: int = 0
    conflicts_resolved: int = 0

    def start(self):
        """Start the collaboration session."""
        self.status = CollaborationStatus.ACTIVE
        self.started_at = datetime.utcnow()

    def complete(self, outcomes: List[Dict[str, Any]] = None):
        """Complete the collaboration session."""
        self.status = CollaborationStatus.COMPLETED
        self.ended_at = datetime.utcnow()
        if outcomes:
            self.outcomes = outcomes

    def fail(self, reason: str):
        """Mark collaboration as failed."""
        self.status = CollaborationStatus.FAILED
        self.ended_at = datetime.utcnow()
        self.outcomes.append({"type": "failure", "reason": reason})

    @property
    def duration_seconds(self) -> Optional[float]:
        if self.started_at and self.ended_at:
            return (self.ended_at - self.started_at).total_seconds()
        return None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "participants": self.participants,
            "leader_id": self.leader_id,
            "purpose": self.purpose,
            "task_id": self.task_id,
            "status": self.status.value,
            "shared_context_id": self.shared_context_id,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "outcomes": self.outcomes,
            "artifacts": self.artifacts,
            "messages_exchanged": self.messages_exchanged,
            "delegations_made": self.delegations_made,
            "conflicts_resolved": self.conflicts_resolved,
            "duration_seconds": self.duration_seconds,
        }


@dataclass
class DelegatedTask:
    """A task delegated from one agent to another."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    original_task_id: Optional[str] = None

    # Delegation chain
    delegator_id: str = ""
    delegatee_id: str = ""
    delegation_chain: List[str] = field(default_factory=list)  # Full chain if re-delegated

    # Task details
    title: str = ""
    description: str = ""
    priority: str = "medium"
    required_capabilities: List[str] = field(default_factory=list)

    # Context
    context: Dict[str, Any] = field(default_factory=dict)
    constraints: Dict[str, Any] = field(default_factory=dict)

    # Status
    status: DelegationStatus = DelegationStatus.PENDING

    # Timeline
    delegated_at: datetime = field(default_factory=datetime.utcnow)
    accepted_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    deadline: Optional[datetime] = None

    # Result
    result: Optional[Any] = None
    feedback: Optional[str] = None

    def accept(self):
        """Accept the delegated task."""
        self.status = DelegationStatus.ACCEPTED
        self.accepted_at = datetime.utcnow()

    def start(self):
        """Start working on the task."""
        self.status = DelegationStatus.IN_PROGRESS

    def complete(self, result: Any):
        """Complete the delegated task."""
        self.status = DelegationStatus.COMPLETED
        self.completed_at = datetime.utcnow()
        self.result = result

    def reject(self, reason: str):
        """Reject the delegated task."""
        self.status = DelegationStatus.REJECTED
        self.feedback = reason

    def return_to_delegator(self, reason: str):
        """Return task to delegator (e.g., blocked or out of scope)."""
        self.status = DelegationStatus.RETURNED
        self.feedback = reason

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "original_task_id": self.original_task_id,
            "delegator_id": self.delegator_id,
            "delegatee_id": self.delegatee_id,
            "delegation_chain": self.delegation_chain,
            "title": self.title,
            "description": self.description,
            "priority": self.priority,
            "required_capabilities": self.required_capabilities,
            "context": self.context,
            "constraints": self.constraints,
            "status": self.status.value,
            "delegated_at": self.delegated_at.isoformat(),
            "accepted_at": self.accepted_at.isoformat() if self.accepted_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "result": self.result,
            "feedback": self.feedback,
        }


@dataclass
class SharedContext:
    """Shared context between collaborating agents."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str = ""
    owner_id: str = ""

    # Shared data
    data: Dict[str, Any] = field(default_factory=dict)
    artifacts: Dict[str, Any] = field(default_factory=dict)

    # Access control
    read_access: List[str] = field(default_factory=list)  # agent_ids
    write_access: List[str] = field(default_factory=list)  # agent_ids

    # Versioning
    version: int = 1
    history: List[Dict[str, Any]] = field(default_factory=list)

    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def update(self, key: str, value: Any, updated_by: str):
        """Update a value in the shared context."""
        if updated_by not in self.write_access:
            raise PermissionError(f"Agent {updated_by} does not have write access")

        # Store history
        old_value = self.data.get(key)
        self.history.append({
            "key": key,
            "old_value": old_value,
            "new_value": value,
            "updated_by": updated_by,
            "timestamp": datetime.utcnow().isoformat(),
            "version": self.version,
        })

        self.data[key] = value
        self.version += 1
        self.updated_at = datetime.utcnow()

    def get(self, key: str, requester_id: str) -> Any:
        """Get a value from the shared context."""
        if requester_id not in self.read_access:
            raise PermissionError(f"Agent {requester_id} does not have read access")
        return self.data.get(key)

    def grant_access(self, agent_id: str, access_type: str = "read"):
        """Grant access to an agent."""
        if access_type == "read" and agent_id not in self.read_access:
            self.read_access.append(agent_id)
        elif access_type == "write":
            if agent_id not in self.read_access:
                self.read_access.append(agent_id)
            if agent_id not in self.write_access:
                self.write_access.append(agent_id)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "session_id": self.session_id,
            "owner_id": self.owner_id,
            "data": self.data,
            "artifacts": self.artifacts,
            "read_access": self.read_access,
            "write_access": self.write_access,
            "version": self.version,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }


@dataclass
class Conflict:
    """A conflict between agents that needs resolution."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    session_id: Optional[str] = None

    # Conflict details
    conflict_type: ConflictType = ConflictType.APPROACH
    description: str = ""

    # Parties involved
    parties: List[str] = field(default_factory=list)  # agent_ids
    positions: Dict[str, Any] = field(default_factory=dict)  # agent_id -> position

    # Resources affected
    affected_resources: List[str] = field(default_factory=list)
    affected_task_id: Optional[str] = None

    # Status
    resolved: bool = False
    resolution: Optional["ConflictResolution"] = None

    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    resolved_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "session_id": self.session_id,
            "conflict_type": self.conflict_type.value,
            "description": self.description,
            "parties": self.parties,
            "positions": self.positions,
            "affected_resources": self.affected_resources,
            "affected_task_id": self.affected_task_id,
            "resolved": self.resolved,
            "resolution": self.resolution.to_dict() if self.resolution else None,
            "created_at": self.created_at.isoformat(),
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
        }


@dataclass
class ConflictResolution:
    """Resolution of a conflict."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    conflict_id: str = ""

    # Resolution details
    strategy: ResolutionStrategy = ResolutionStrategy.VOTING
    decision: str = ""
    rationale: str = ""

    # Decision details
    winner: Optional[str] = None  # For competitive resolutions
    votes: Dict[str, str] = field(default_factory=dict)  # For voting
    merged_solution: Optional[Dict[str, Any]] = None  # For merge strategy

    # Resolved by
    resolved_by: str = ""  # agent_id or "system"

    # Timestamps
    resolved_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "conflict_id": self.conflict_id,
            "strategy": self.strategy.value,
            "decision": self.decision,
            "rationale": self.rationale,
            "winner": self.winner,
            "votes": self.votes,
            "merged_solution": self.merged_solution,
            "resolved_by": self.resolved_by,
            "resolved_at": self.resolved_at.isoformat(),
        }
