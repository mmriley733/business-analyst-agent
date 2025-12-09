"""
Agent Pools

Manage pools of agents for different workload types.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Set
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import uuid


class PoolState(Enum):
    """State of an agent pool."""
    STARTING = "starting"
    RUNNING = "running"
    SCALING = "scaling"
    DRAINING = "draining"
    STOPPED = "stopped"


class ScalingPolicy(Enum):
    """How the pool should scale."""
    FIXED = "fixed"           # Fixed size
    AUTO = "auto"             # Auto-scale based on load
    SCHEDULED = "scheduled"   # Scale based on time
    MANUAL = "manual"         # Manual scaling only


@dataclass
class PoolConfig:
    """Configuration for an agent pool."""
    name: str
    min_size: int = 1
    max_size: int = 10
    desired_size: int = 3
    scaling_policy: ScalingPolicy = ScalingPolicy.AUTO

    # Auto-scaling thresholds
    scale_up_threshold: float = 0.8    # Utilization to trigger scale up
    scale_down_threshold: float = 0.3  # Utilization to trigger scale down
    scale_up_cooldown: timedelta = field(default_factory=lambda: timedelta(minutes=5))
    scale_down_cooldown: timedelta = field(default_factory=lambda: timedelta(minutes=10))

    # Agent configuration
    agent_type: str = "default"
    agent_capabilities: List[str] = field(default_factory=list)
    agent_timeout: timedelta = field(default_factory=lambda: timedelta(minutes=5))

    # Health check
    health_check_interval: timedelta = field(default_factory=lambda: timedelta(seconds=30))
    unhealthy_threshold: int = 3  # Failed checks before marking unhealthy


@dataclass
class PoolMetrics:
    """Metrics for an agent pool."""
    pool_name: str
    timestamp: datetime = field(default_factory=datetime.now)

    # Size metrics
    current_size: int = 0
    desired_size: int = 0
    healthy_agents: int = 0
    unhealthy_agents: int = 0

    # Load metrics
    active_tasks: int = 0
    queued_tasks: int = 0
    utilization: float = 0.0

    # Performance metrics
    avg_task_duration: float = 0.0
    tasks_completed: int = 0
    tasks_failed: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "pool_name": self.pool_name,
            "timestamp": self.timestamp.isoformat(),
            "current_size": self.current_size,
            "desired_size": self.desired_size,
            "healthy_agents": self.healthy_agents,
            "unhealthy_agents": self.unhealthy_agents,
            "active_tasks": self.active_tasks,
            "queued_tasks": self.queued_tasks,
            "utilization": self.utilization,
            "avg_task_duration": self.avg_task_duration,
            "tasks_completed": self.tasks_completed,
            "tasks_failed": self.tasks_failed,
        }


@dataclass
class PoolAgent:
    """An agent in a pool."""
    id: str
    pool_name: str
    state: str = "idle"  # idle, busy, draining, stopped
    current_task: Optional[str] = None
    started_at: datetime = field(default_factory=datetime.now)
    last_heartbeat: datetime = field(default_factory=datetime.now)
    tasks_completed: int = 0
    failed_health_checks: int = 0

    @property
    def is_healthy(self) -> bool:
        return (datetime.now() - self.last_heartbeat).total_seconds() < 60

    @property
    def is_available(self) -> bool:
        return self.state == "idle" and self.is_healthy


class AgentPool:
    """
    A pool of agents for a specific workload type.

    Features:
    - Auto-scaling based on load
    - Health monitoring
    - Graceful draining
    - Task assignment
    """

    def __init__(self, config: PoolConfig, nats_client=None):
        self.config = config
        self.nats = nats_client
        self.state = PoolState.STOPPED

        self._agents: Dict[str, PoolAgent] = {}
        self._task_queue: asyncio.Queue = asyncio.Queue()
        self._metrics_history: List[PoolMetrics] = []

        self._last_scale_up: Optional[datetime] = None
        self._last_scale_down: Optional[datetime] = None
        self._lock = asyncio.Lock()
        self._running = False

    async def start(self) -> None:
        """Start the pool."""
        self.state = PoolState.STARTING

        # Spawn initial agents
        for _ in range(self.config.desired_size):
            await self._spawn_agent()

        self.state = PoolState.RUNNING
        self._running = True

        # Start management tasks
        asyncio.create_task(self._health_check_loop())
        asyncio.create_task(self._scaling_loop())
        asyncio.create_task(self._metrics_loop())

    async def stop(self, drain: bool = True) -> None:
        """Stop the pool."""
        self._running = False

        if drain:
            self.state = PoolState.DRAINING
            # Wait for all tasks to complete
            for agent in self._agents.values():
                agent.state = "draining"

            # Wait for agents to finish
            while any(a.current_task for a in self._agents.values()):
                await asyncio.sleep(1)

        # Stop all agents
        for agent_id in list(self._agents.keys()):
            await self._terminate_agent(agent_id)

        self.state = PoolState.STOPPED

    async def submit_task(self, task_id: str, payload: Dict[str, Any]) -> bool:
        """Submit a task to the pool."""
        await self._task_queue.put((task_id, payload))
        return True

    async def get_available_agent(self) -> Optional[PoolAgent]:
        """Get an available agent from the pool."""
        async with self._lock:
            for agent in self._agents.values():
                if agent.is_available:
                    return agent
        return None

    async def assign_task(
        self,
        agent_id: str,
        task_id: str,
        payload: Dict[str, Any]
    ) -> bool:
        """Assign a task to a specific agent."""
        async with self._lock:
            agent = self._agents.get(agent_id)
            if not agent or not agent.is_available:
                return False

            agent.state = "busy"
            agent.current_task = task_id

        # Send task to agent via NATS
        if self.nats:
            import json
            await self.nats.publish(
                f"pool.{self.config.name}.agent.{agent_id}.task",
                json.dumps({"task_id": task_id, "payload": payload}).encode()
            )

        return True

    async def complete_task(self, agent_id: str, task_id: str, success: bool) -> None:
        """Mark a task as completed."""
        async with self._lock:
            agent = self._agents.get(agent_id)
            if not agent:
                return

            agent.state = "idle" if agent.state != "draining" else "draining"
            agent.current_task = None
            agent.tasks_completed += 1

    async def scale_to(self, size: int) -> None:
        """Scale the pool to a specific size."""
        size = max(self.config.min_size, min(self.config.max_size, size))

        self.state = PoolState.SCALING
        current = len(self._agents)

        if size > current:
            for _ in range(size - current):
                await self._spawn_agent()
        elif size < current:
            await self._scale_down(current - size)

        self.config.desired_size = size
        self.state = PoolState.RUNNING

    async def _spawn_agent(self) -> PoolAgent:
        """Spawn a new agent in the pool."""
        agent = PoolAgent(
            id=str(uuid.uuid4()),
            pool_name=self.config.name
        )

        async with self._lock:
            self._agents[agent.id] = agent

        # Notify agent to start via NATS
        if self.nats:
            import json
            await self.nats.publish(
                f"pool.{self.config.name}.spawn",
                json.dumps({
                    "agent_id": agent.id,
                    "agent_type": self.config.agent_type,
                    "capabilities": self.config.agent_capabilities,
                }).encode()
            )

        return agent

    async def _terminate_agent(self, agent_id: str) -> None:
        """Terminate an agent."""
        async with self._lock:
            agent = self._agents.pop(agent_id, None)

        if agent and self.nats:
            await self.nats.publish(
                f"pool.{self.config.name}.agent.{agent_id}.terminate",
                b""
            )

    async def _scale_down(self, count: int) -> None:
        """Scale down by terminating agents."""
        # Prefer idle agents
        async with self._lock:
            candidates = sorted(
                self._agents.values(),
                key=lambda a: (a.current_task is not None, a.tasks_completed)
            )

        terminated = 0
        for agent in candidates:
            if terminated >= count:
                break

            if agent.state == "idle":
                await self._terminate_agent(agent.id)
                terminated += 1
            else:
                # Mark for draining
                agent.state = "draining"

    async def _health_check_loop(self) -> None:
        """Periodic health checking."""
        while self._running:
            await asyncio.sleep(self.config.health_check_interval.total_seconds())

            async with self._lock:
                for agent in self._agents.values():
                    if not agent.is_healthy:
                        agent.failed_health_checks += 1
                        if agent.failed_health_checks >= self.config.unhealthy_threshold:
                            # Replace unhealthy agent
                            asyncio.create_task(self._replace_agent(agent.id))
                    else:
                        agent.failed_health_checks = 0

    async def _replace_agent(self, agent_id: str) -> None:
        """Replace an unhealthy agent."""
        await self._terminate_agent(agent_id)
        await self._spawn_agent()

    async def _scaling_loop(self) -> None:
        """Periodic scaling evaluation."""
        while self._running:
            await asyncio.sleep(30)  # Check every 30 seconds

            if self.config.scaling_policy != ScalingPolicy.AUTO:
                continue

            metrics = self._get_current_metrics()

            # Check if should scale up
            if metrics.utilization > self.config.scale_up_threshold:
                if self._can_scale_up():
                    new_size = min(
                        len(self._agents) + 1,
                        self.config.max_size
                    )
                    await self.scale_to(new_size)
                    self._last_scale_up = datetime.now()

            # Check if should scale down
            elif metrics.utilization < self.config.scale_down_threshold:
                if self._can_scale_down():
                    new_size = max(
                        len(self._agents) - 1,
                        self.config.min_size
                    )
                    await self.scale_to(new_size)
                    self._last_scale_down = datetime.now()

    def _can_scale_up(self) -> bool:
        """Check if scale up cooldown has passed."""
        if not self._last_scale_up:
            return True
        return datetime.now() - self._last_scale_up >= self.config.scale_up_cooldown

    def _can_scale_down(self) -> bool:
        """Check if scale down cooldown has passed."""
        if not self._last_scale_down:
            return True
        return datetime.now() - self._last_scale_down >= self.config.scale_down_cooldown

    async def _metrics_loop(self) -> None:
        """Collect metrics periodically."""
        while self._running:
            await asyncio.sleep(60)  # Collect every minute
            metrics = self._get_current_metrics()
            self._metrics_history.append(metrics)

            # Keep last 24 hours of metrics
            cutoff = datetime.now() - timedelta(hours=24)
            self._metrics_history = [
                m for m in self._metrics_history
                if m.timestamp > cutoff
            ]

    def _get_current_metrics(self) -> PoolMetrics:
        """Get current pool metrics."""
        healthy = sum(1 for a in self._agents.values() if a.is_healthy)
        active = sum(1 for a in self._agents.values() if a.current_task)
        total = len(self._agents)

        return PoolMetrics(
            pool_name=self.config.name,
            current_size=total,
            desired_size=self.config.desired_size,
            healthy_agents=healthy,
            unhealthy_agents=total - healthy,
            active_tasks=active,
            queued_tasks=self._task_queue.qsize(),
            utilization=active / total if total > 0 else 0,
            tasks_completed=sum(a.tasks_completed for a in self._agents.values()),
        )

    def get_metrics(self) -> PoolMetrics:
        """Get current metrics."""
        return self._get_current_metrics()

    def get_metrics_history(self) -> List[PoolMetrics]:
        """Get historical metrics."""
        return self._metrics_history.copy()


class PoolManager:
    """Manage multiple agent pools."""

    def __init__(self, nats_client=None):
        self.nats = nats_client
        self._pools: Dict[str, AgentPool] = {}

    async def create_pool(self, config: PoolConfig) -> AgentPool:
        """Create a new pool."""
        pool = AgentPool(config, self.nats)
        self._pools[config.name] = pool
        return pool

    async def get_pool(self, name: str) -> Optional[AgentPool]:
        """Get a pool by name."""
        return self._pools.get(name)

    async def delete_pool(self, name: str, drain: bool = True) -> None:
        """Delete a pool."""
        pool = self._pools.pop(name, None)
        if pool:
            await pool.stop(drain)

    async def start_all(self) -> None:
        """Start all pools."""
        for pool in self._pools.values():
            await pool.start()

    async def stop_all(self, drain: bool = True) -> None:
        """Stop all pools."""
        for pool in self._pools.values():
            await pool.stop(drain)

    def get_all_metrics(self) -> Dict[str, PoolMetrics]:
        """Get metrics for all pools."""
        return {
            name: pool.get_metrics()
            for name, pool in self._pools.items()
        }


# Global pool manager
pool_manager = PoolManager()
