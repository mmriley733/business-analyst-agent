"""
Agent Collaboration Framework
Owner: Dev (Coder Agent)

Framework for agent-to-agent collaboration and task delegation.
"""

from .models import (
    CollaborationRequest,
    CollaborationSession,
    DelegatedTask,
    SharedContext,
    Conflict,
    ConflictResolution,
)
from .delegation import TaskDelegator
from .context import ContextManager
from .conflicts import ConflictResolver
from .protocols import CollaborationProtocol
from .coordinator import CollaborationCoordinator

__all__ = [
    # Models
    "CollaborationRequest",
    "CollaborationSession",
    "DelegatedTask",
    "SharedContext",
    "Conflict",
    "ConflictResolution",
    # Services
    "TaskDelegator",
    "ContextManager",
    "ConflictResolver",
    "CollaborationProtocol",
    "CollaborationCoordinator",
]
