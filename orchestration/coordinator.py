"""
Agent Coordinator

Central coordination for multi-agent task execution.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Set
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import uuid


class CoordinationStrategy(Enum):
    """How agents should be coordinated."""
    ROUND_ROBIN = "round_robin"     # Distribute evenly
    CAPABILITY = "capability"        # Match by capability
    LOAD_BALANCED = "load_balanced"  # Based on current load
    AFFINITY = "affinity"           # Prefer certain agents
    BROADCAST = "broadcast"         # All agents receive


class TaskStatus(Enum):
    """Status of a coordinated task."""
    PENDING = "pending"
    ASSIGNED = "assigned"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class TaskAssignment:
    """Assignment of a task to an agent."""
    task_id: str
    agent_id: str
    assigned_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    status: TaskStatus = TaskStatus.ASSIGNED
    result: Optional[Any] = None
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "agent_id": self.agent_id,
            "assigned_at": self.assigned_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "status": self.status.value,
            "result": self.result,
            "error": self.error,
        }


@dataclass
class CoordinatedTask:
    """A task to be coordinated across agents."""
    id: str
    name: str
    payload: Dict[str, Any]
    required_capabilities: List[str] = field(default_factory=list)
    priority: int = 5
    timeout_seconds: int = 300
    max_retries: int = 3
    retry_count: int = 0
    created_at: datetime = field(default_factory=datetime.now)
    deadline: Optional[datetime] = None

    # Execution state
    status: TaskStatus = TaskStatus.PENDING
    assignment: Optional[TaskAssignment] = None

    # Dependencies
    depends_on: List[str] = field(default_factory=list)
    blocks: List[str] = field(default_factory=list)


@dataclass
class AgentInfo:
    """Information about a registered agent."""
    id: str
    name: str
    capabilities: Set[str]
    max_concurrent: int = 5
    current_load: int = 0
    last_heartbeat: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def available_capacity(self) -> int:
        return max(0, self.max_concurrent - self.current_load)

    def is_healthy(self, timeout: timedelta = timedelta(seconds=30)) -> bool:
        return datetime.now() - self.last_heartbeat < timeout


class AgentCoordinator:
    """
    Coordinate tasks across multiple agents.

    Features:
    - Capability-based routing
    - Load balancing
    - Task dependencies
    - Failure handling
    - Real-time monitoring
    """

    def __init__(
        self,
        nats_client=None,
        strategy: CoordinationStrategy = CoordinationStrategy.LOAD_BALANCED
    ):
        self.nats = nats_client
        self.strategy = strategy

        self._agents: Dict[str, AgentInfo] = {}
        self._tasks: Dict[str, CoordinatedTask] = {}
        self._assignments: Dict[str, TaskAssignment] = {}

        self._task_queue: asyncio.Queue = asyncio.Queue()
        self._running = False
        self._lock = asyncio.Lock()

    async def register_agent(
        self,
        agent_id: str,
        name: str,
        capabilities: List[str],
        max_concurrent: int = 5,
        metadata: Optional[Dict[str, Any]] = None
    ) -> AgentInfo:
        """Register an agent with the coordinator."""
        agent = AgentInfo(
            id=agent_id,
            name=name,
            capabilities=set(capabilities),
            max_concurrent=max_concurrent,
            metadata=metadata or {}
        )

        async with self._lock:
            self._agents[agent_id] = agent

        # Subscribe to agent events via NATS
        if self.nats:
            await self.nats.subscribe(
                f"agent.{agent_id}.heartbeat",
                cb=self._handle_heartbeat
            )
            await self.nats.subscribe(
                f"agent.{agent_id}.task_complete",
                cb=self._handle_task_complete
            )

        return agent

    async def unregister_agent(self, agent_id: str) -> None:
        """Unregister an agent."""
        async with self._lock:
            self._agents.pop(agent_id, None)

    async def heartbeat(self, agent_id: str, load: Optional[int] = None) -> None:
        """Update agent heartbeat and optionally load."""
        async with self._lock:
            if agent_id in self._agents:
                self._agents[agent_id].last_heartbeat = datetime.now()
                if load is not None:
                    self._agents[agent_id].current_load = load

    async def submit_task(
        self,
        name: str,
        payload: Dict[str, Any],
        capabilities: Optional[List[str]] = None,
        priority: int = 5,
        timeout_seconds: int = 300,
        depends_on: Optional[List[str]] = None,
        deadline: Optional[datetime] = None
    ) -> CoordinatedTask:
        """Submit a task for execution."""
        task = CoordinatedTask(
            id=str(uuid.uuid4()),
            name=name,
            payload=payload,
            required_capabilities=capabilities or [],
            priority=priority,
            timeout_seconds=timeout_seconds,
            depends_on=depends_on or [],
            deadline=deadline
        )

        async with self._lock:
            self._tasks[task.id] = task

            # Update dependency tracking
            for dep_id in task.depends_on:
                if dep_id in self._tasks:
                    self._tasks[dep_id].blocks.append(task.id)

        # Queue for scheduling if no dependencies
        if not task.depends_on or await self._dependencies_satisfied(task):
            await self._task_queue.put(task)

        return task

    async def cancel_task(self, task_id: str) -> bool:
        """Cancel a pending or running task."""
        async with self._lock:
            task = self._tasks.get(task_id)
            if not task:
                return False

            if task.status in (TaskStatus.PENDING, TaskStatus.ASSIGNED):
                task.status = TaskStatus.CANCELLED
                return True

            if task.status == TaskStatus.RUNNING and task.assignment:
                # Send cancellation to agent
                if self.nats:
                    await self.nats.publish(
                        f"agent.{task.assignment.agent_id}.cancel",
                        task_id.encode()
                    )
                task.status = TaskStatus.CANCELLED
                return True

        return False

    async def get_task_status(self, task_id: str) -> Optional[CoordinatedTask]:
        """Get task status."""
        return self._tasks.get(task_id)

    async def wait_for_task(
        self,
        task_id: str,
        timeout: Optional[float] = None
    ) -> Optional[Any]:
        """Wait for a task to complete."""
        start = datetime.now()

        while True:
            task = self._tasks.get(task_id)
            if not task:
                return None

            if task.status == TaskStatus.COMPLETED:
                return task.assignment.result if task.assignment else None

            if task.status in (TaskStatus.FAILED, TaskStatus.CANCELLED):
                raise Exception(
                    f"Task {task_id} {task.status.value}: "
                    f"{task.assignment.error if task.assignment else 'Unknown error'}"
                )

            if timeout and (datetime.now() - start).total_seconds() > timeout:
                raise asyncio.TimeoutError(f"Task {task_id} timed out")

            await asyncio.sleep(0.1)

    async def run(self) -> None:
        """Run the coordinator scheduling loop."""
        self._running = True

        while self._running:
            try:
                # Get task with timeout to allow shutdown
                try:
                    task = await asyncio.wait_for(
                        self._task_queue.get(),
                        timeout=1.0
                    )
                except asyncio.TimeoutError:
                    continue

                # Find suitable agent
                agent = await self._select_agent(task)
                if agent:
                    await self._assign_task(task, agent)
                else:
                    # Re-queue task
                    await asyncio.sleep(0.5)
                    await self._task_queue.put(task)

            except Exception:
                pass  # Log but continue

        # Cleanup
        await self._cleanup()

    async def stop(self) -> None:
        """Stop the coordinator."""
        self._running = False

    async def _select_agent(self, task: CoordinatedTask) -> Optional[AgentInfo]:
        """Select an agent for a task based on strategy."""
        async with self._lock:
            # Filter by capability and health
            candidates = [
                agent for agent in self._agents.values()
                if agent.is_healthy()
                and agent.available_capacity > 0
                and (not task.required_capabilities or
                     all(cap in agent.capabilities for cap in task.required_capabilities))
            ]

            if not candidates:
                return None

            if self.strategy == CoordinationStrategy.ROUND_ROBIN:
                # Simple round-robin (use first available)
                return candidates[0]

            elif self.strategy == CoordinationStrategy.LOAD_BALANCED:
                # Select agent with most available capacity
                return max(candidates, key=lambda a: a.available_capacity)

            elif self.strategy == CoordinationStrategy.CAPABILITY:
                # Prefer agents with exact capability match
                exact_matches = [
                    a for a in candidates
                    if set(task.required_capabilities).issubset(a.capabilities)
                ]
                return exact_matches[0] if exact_matches else candidates[0]

            elif self.strategy == CoordinationStrategy.AFFINITY:
                # Check for affinity in task payload
                preferred = task.payload.get("preferred_agent")
                for agent in candidates:
                    if agent.id == preferred:
                        return agent
                return candidates[0]

            return candidates[0]

    async def _assign_task(self, task: CoordinatedTask, agent: AgentInfo) -> None:
        """Assign a task to an agent."""
        assignment = TaskAssignment(
            task_id=task.id,
            agent_id=agent.id,
            assigned_at=datetime.now()
        )

        async with self._lock:
            task.assignment = assignment
            task.status = TaskStatus.ASSIGNED
            agent.current_load += 1
            self._assignments[task.id] = assignment

        # Send task to agent via NATS
        if self.nats:
            import json
            await self.nats.publish(
                f"agent.{agent.id}.task",
                json.dumps({
                    "task_id": task.id,
                    "name": task.name,
                    "payload": task.payload,
                    "timeout_seconds": task.timeout_seconds,
                }).encode()
            )

    async def _handle_heartbeat(self, msg) -> None:
        """Handle agent heartbeat message."""
        import json
        try:
            data = json.loads(msg.data.decode())
            agent_id = data.get("agent_id")
            load = data.get("load")
            await self.heartbeat(agent_id, load)
        except Exception:
            pass

    async def _handle_task_complete(self, msg) -> None:
        """Handle task completion message."""
        import json
        try:
            data = json.loads(msg.data.decode())
            task_id = data.get("task_id")
            success = data.get("success", False)
            result = data.get("result")
            error = data.get("error")

            async with self._lock:
                task = self._tasks.get(task_id)
                if not task or not task.assignment:
                    return

                task.assignment.completed_at = datetime.now()
                task.assignment.result = result
                task.assignment.error = error

                if success:
                    task.status = TaskStatus.COMPLETED
                    task.assignment.status = TaskStatus.COMPLETED

                    # Unblock dependent tasks
                    for blocked_id in task.blocks:
                        blocked = self._tasks.get(blocked_id)
                        if blocked and await self._dependencies_satisfied(blocked):
                            await self._task_queue.put(blocked)
                else:
                    if task.retry_count < task.max_retries:
                        task.retry_count += 1
                        task.status = TaskStatus.PENDING
                        task.assignment = None
                        await self._task_queue.put(task)
                    else:
                        task.status = TaskStatus.FAILED
                        task.assignment.status = TaskStatus.FAILED

                # Update agent load
                agent = self._agents.get(task.assignment.agent_id)
                if agent:
                    agent.current_load = max(0, agent.current_load - 1)

        except Exception:
            pass

    async def _dependencies_satisfied(self, task: CoordinatedTask) -> bool:
        """Check if all task dependencies are satisfied."""
        for dep_id in task.depends_on:
            dep = self._tasks.get(dep_id)
            if not dep or dep.status != TaskStatus.COMPLETED:
                return False
        return True

    async def _cleanup(self) -> None:
        """Cleanup coordinator state."""
        pass

    def get_stats(self) -> Dict[str, Any]:
        """Get coordinator statistics."""
        return {
            "agents": {
                "total": len(self._agents),
                "healthy": sum(1 for a in self._agents.values() if a.is_healthy()),
                "total_capacity": sum(a.max_concurrent for a in self._agents.values()),
                "used_capacity": sum(a.current_load for a in self._agents.values()),
            },
            "tasks": {
                "total": len(self._tasks),
                "pending": sum(1 for t in self._tasks.values() if t.status == TaskStatus.PENDING),
                "running": sum(1 for t in self._tasks.values() if t.status == TaskStatus.RUNNING),
                "completed": sum(1 for t in self._tasks.values() if t.status == TaskStatus.COMPLETED),
                "failed": sum(1 for t in self._tasks.values() if t.status == TaskStatus.FAILED),
            },
            "queue_size": self._task_queue.qsize(),
        }


# Global coordinator
coordinator = AgentCoordinator()
