"""
Swarm Intelligence

Emergent behavior from multiple agents working together.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Set
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import uuid
import json


class ConsensusProtocol(Enum):
    """Protocol for reaching consensus among agents."""
    MAJORITY = "majority"           # >50% agree
    SUPERMAJORITY = "supermajority" # >66% agree
    UNANIMOUS = "unanimous"         # 100% agree
    WEIGHTED = "weighted"           # By agent reputation/capability


class MessageType(Enum):
    """Types of swarm messages."""
    TASK = "task"
    RESULT = "result"
    VOTE = "vote"
    CONSENSUS = "consensus"
    COORDINATION = "coordination"
    BROADCAST = "broadcast"


@dataclass
class SwarmMessage:
    """A message in the swarm network."""
    id: str
    type: MessageType
    sender_id: str
    payload: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.now)
    recipients: List[str] = field(default_factory=list)  # Empty = broadcast
    reply_to: Optional[str] = None  # Parent message ID

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type.value,
            "sender_id": self.sender_id,
            "payload": self.payload,
            "timestamp": self.timestamp.isoformat(),
            "recipients": self.recipients,
            "reply_to": self.reply_to,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SwarmMessage":
        return cls(
            id=data["id"],
            type=MessageType(data["type"]),
            sender_id=data["sender_id"],
            payload=data["payload"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            recipients=data.get("recipients", []),
            reply_to=data.get("reply_to"),
        )


@dataclass
class SwarmConfig:
    """Configuration for a swarm."""
    name: str
    min_agents: int = 3
    max_agents: int = 10
    consensus_protocol: ConsensusProtocol = ConsensusProtocol.MAJORITY
    consensus_timeout: timedelta = field(default_factory=lambda: timedelta(seconds=30))
    heartbeat_interval: timedelta = field(default_factory=lambda: timedelta(seconds=5))
    task_timeout: timedelta = field(default_factory=lambda: timedelta(minutes=5))


@dataclass
class SwarmAgent:
    """An agent participating in a swarm."""
    id: str
    name: str
    capabilities: Set[str]
    reputation: float = 1.0  # Weight for voting
    joined_at: datetime = field(default_factory=datetime.now)
    last_seen: datetime = field(default_factory=datetime.now)
    task_count: int = 0
    success_count: int = 0

    @property
    def success_rate(self) -> float:
        if self.task_count == 0:
            return 1.0
        return self.success_count / self.task_count

    def update_reputation(self, success: bool) -> None:
        """Update reputation based on task outcome."""
        self.task_count += 1
        if success:
            self.success_count += 1
            self.reputation = min(2.0, self.reputation * 1.1)
        else:
            self.reputation = max(0.1, self.reputation * 0.9)


@dataclass
class SwarmTask:
    """A task for swarm execution."""
    id: str
    name: str
    payload: Dict[str, Any]
    created_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None

    # Execution
    assigned_agents: List[str] = field(default_factory=list)
    results: Dict[str, Any] = field(default_factory=dict)  # agent_id -> result
    votes: Dict[str, Any] = field(default_factory=dict)     # agent_id -> vote

    # Consensus
    consensus_reached: bool = False
    final_result: Optional[Any] = None


class SwarmManager:
    """
    Manage swarm behavior and coordination.

    Features:
    - Distributed task execution
    - Consensus building
    - Result aggregation
    - Reputation-based weighting
    """

    def __init__(
        self,
        config: SwarmConfig,
        nats_client=None
    ):
        self.config = config
        self.nats = nats_client

        self._agents: Dict[str, SwarmAgent] = {}
        self._tasks: Dict[str, SwarmTask] = {}
        self._messages: List[SwarmMessage] = []

        self._running = False
        self._lock = asyncio.Lock()

    async def join(self, agent: SwarmAgent) -> bool:
        """Add an agent to the swarm."""
        async with self._lock:
            if len(self._agents) >= self.config.max_agents:
                return False

            self._agents[agent.id] = agent

            # Notify swarm of new member
            await self._broadcast(SwarmMessage(
                id=str(uuid.uuid4()),
                type=MessageType.COORDINATION,
                sender_id="swarm_manager",
                payload={
                    "event": "agent_joined",
                    "agent_id": agent.id,
                    "agent_name": agent.name,
                }
            ))

            return True

    async def leave(self, agent_id: str) -> None:
        """Remove an agent from the swarm."""
        async with self._lock:
            self._agents.pop(agent_id, None)

            await self._broadcast(SwarmMessage(
                id=str(uuid.uuid4()),
                type=MessageType.COORDINATION,
                sender_id="swarm_manager",
                payload={
                    "event": "agent_left",
                    "agent_id": agent_id,
                }
            ))

    async def submit_task(
        self,
        name: str,
        payload: Dict[str, Any],
        required_agents: Optional[int] = None
    ) -> SwarmTask:
        """Submit a task to the swarm."""
        task = SwarmTask(
            id=str(uuid.uuid4()),
            name=name,
            payload=payload
        )

        async with self._lock:
            self._tasks[task.id] = task

            # Select agents for task
            num_agents = required_agents or self.config.min_agents
            available = [a for a in self._agents.values()
                        if (datetime.now() - a.last_seen).total_seconds() < 60]

            # Prefer higher reputation agents
            available.sort(key=lambda a: a.reputation, reverse=True)
            selected = available[:num_agents]

            task.assigned_agents = [a.id for a in selected]

            # Broadcast task to selected agents
            await self._broadcast(SwarmMessage(
                id=str(uuid.uuid4()),
                type=MessageType.TASK,
                sender_id="swarm_manager",
                payload={
                    "task_id": task.id,
                    "name": name,
                    "data": payload,
                },
                recipients=task.assigned_agents
            ))

        return task

    async def submit_result(
        self,
        task_id: str,
        agent_id: str,
        result: Any
    ) -> None:
        """Submit a result from an agent."""
        async with self._lock:
            task = self._tasks.get(task_id)
            if not task or agent_id not in task.assigned_agents:
                return

            task.results[agent_id] = result

            # Check if all results received
            if len(task.results) == len(task.assigned_agents):
                await self._initiate_consensus(task)

    async def vote(
        self,
        task_id: str,
        agent_id: str,
        vote: Any
    ) -> None:
        """Submit a vote from an agent."""
        async with self._lock:
            task = self._tasks.get(task_id)
            if not task or agent_id not in task.assigned_agents:
                return

            task.votes[agent_id] = vote

            # Check if consensus reached
            if len(task.votes) == len(task.assigned_agents):
                await self._resolve_consensus(task)

    async def wait_for_task(
        self,
        task_id: str,
        timeout: Optional[float] = None
    ) -> Optional[Any]:
        """Wait for a task to reach consensus."""
        timeout = timeout or self.config.task_timeout.total_seconds()
        start = datetime.now()

        while (datetime.now() - start).total_seconds() < timeout:
            task = self._tasks.get(task_id)
            if task and task.consensus_reached:
                return task.final_result

            await asyncio.sleep(0.5)

        return None

    async def _broadcast(self, message: SwarmMessage) -> None:
        """Broadcast a message to the swarm."""
        self._messages.append(message)

        if self.nats:
            subject = f"swarm.{self.config.name}"
            if message.recipients:
                for recipient in message.recipients:
                    await self.nats.publish(
                        f"{subject}.{recipient}",
                        json.dumps(message.to_dict()).encode()
                    )
            else:
                await self.nats.publish(
                    subject,
                    json.dumps(message.to_dict()).encode()
                )

    async def _initiate_consensus(self, task: SwarmTask) -> None:
        """Initiate consensus voting for a task."""
        # Aggregate results for voting
        results_summary = self._aggregate_results(task.results)

        await self._broadcast(SwarmMessage(
            id=str(uuid.uuid4()),
            type=MessageType.VOTE,
            sender_id="swarm_manager",
            payload={
                "task_id": task.id,
                "results_summary": results_summary,
                "vote_options": list(results_summary.keys()),
            },
            recipients=task.assigned_agents
        ))

    async def _resolve_consensus(self, task: SwarmTask) -> None:
        """Resolve consensus based on votes."""
        protocol = self.config.consensus_protocol

        if protocol == ConsensusProtocol.MAJORITY:
            task.final_result = self._majority_vote(task)
        elif protocol == ConsensusProtocol.SUPERMAJORITY:
            task.final_result = self._supermajority_vote(task)
        elif protocol == ConsensusProtocol.UNANIMOUS:
            task.final_result = self._unanimous_vote(task)
        elif protocol == ConsensusProtocol.WEIGHTED:
            task.final_result = self._weighted_vote(task)

        task.consensus_reached = True
        task.completed_at = datetime.now()

        # Update agent reputations
        for agent_id, vote in task.votes.items():
            agent = self._agents.get(agent_id)
            if agent:
                agent.update_reputation(vote == task.final_result)

        # Broadcast consensus result
        await self._broadcast(SwarmMessage(
            id=str(uuid.uuid4()),
            type=MessageType.CONSENSUS,
            sender_id="swarm_manager",
            payload={
                "task_id": task.id,
                "final_result": task.final_result,
                "votes": task.votes,
            }
        ))

    def _aggregate_results(self, results: Dict[str, Any]) -> Dict[str, int]:
        """Aggregate results into vote options."""
        summary = {}
        for result in results.values():
            key = str(result)
            summary[key] = summary.get(key, 0) + 1
        return summary

    def _majority_vote(self, task: SwarmTask) -> Any:
        """Resolve using majority voting (>50%)."""
        vote_counts = {}
        total = len(task.votes)

        for vote in task.votes.values():
            key = str(vote)
            vote_counts[key] = vote_counts.get(key, 0) + 1

        for option, count in vote_counts.items():
            if count / total > 0.5:
                return option

        # No majority - return most common
        return max(vote_counts.items(), key=lambda x: x[1])[0]

    def _supermajority_vote(self, task: SwarmTask) -> Any:
        """Resolve using supermajority voting (>66%)."""
        vote_counts = {}
        total = len(task.votes)

        for vote in task.votes.values():
            key = str(vote)
            vote_counts[key] = vote_counts.get(key, 0) + 1

        for option, count in vote_counts.items():
            if count / total > 0.66:
                return option

        return None  # No supermajority

    def _unanimous_vote(self, task: SwarmTask) -> Any:
        """Resolve using unanimous voting (100%)."""
        votes = list(task.votes.values())
        if len(set(str(v) for v in votes)) == 1:
            return votes[0]
        return None  # No unanimity

    def _weighted_vote(self, task: SwarmTask) -> Any:
        """Resolve using reputation-weighted voting."""
        weighted_votes = {}

        for agent_id, vote in task.votes.items():
            agent = self._agents.get(agent_id)
            weight = agent.reputation if agent else 1.0

            key = str(vote)
            weighted_votes[key] = weighted_votes.get(key, 0) + weight

        return max(weighted_votes.items(), key=lambda x: x[1])[0]

    def get_swarm_stats(self) -> Dict[str, Any]:
        """Get swarm statistics."""
        return {
            "name": self.config.name,
            "agents": {
                "count": len(self._agents),
                "min_required": self.config.min_agents,
                "max_allowed": self.config.max_agents,
                "average_reputation": (
                    sum(a.reputation for a in self._agents.values()) / len(self._agents)
                    if self._agents else 0
                ),
            },
            "tasks": {
                "total": len(self._tasks),
                "completed": sum(1 for t in self._tasks.values() if t.consensus_reached),
                "pending": sum(1 for t in self._tasks.values() if not t.consensus_reached),
            },
            "consensus_protocol": self.config.consensus_protocol.value,
        }
