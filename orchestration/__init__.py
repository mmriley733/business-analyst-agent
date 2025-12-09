"""
Agent Orchestration v2

Advanced agent coordination, swarm intelligence, and distributed task execution.
"""

from .coordinator import (
    AgentCoordinator,
    CoordinationStrategy,
    TaskAssignment,
    coordinator,
)

from .swarm import (
    SwarmManager,
    SwarmConfig,
    SwarmAgent,
    SwarmMessage,
    ConsensusProtocol,
)

from .scheduler import (
    TaskScheduler,
    SchedulingPolicy,
    TaskPriority,
    ScheduledTask,
)

from .pools import (
    AgentPool,
    PoolConfig,
    PoolMetrics,
    pool_manager,
)

__all__ = [
    # Coordinator
    "AgentCoordinator",
    "CoordinationStrategy",
    "TaskAssignment",
    "coordinator",
    # Swarm
    "SwarmManager",
    "SwarmConfig",
    "SwarmAgent",
    "SwarmMessage",
    "ConsensusProtocol",
    # Scheduler
    "TaskScheduler",
    "SchedulingPolicy",
    "TaskPriority",
    "ScheduledTask",
    # Pools
    "AgentPool",
    "PoolConfig",
    "PoolMetrics",
    "pool_manager",
]
