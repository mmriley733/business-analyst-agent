"""
SDK Models
Owner: Dev (Coder Agent)

Data models for the Python SDK.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional


class ExecutionStatus(Enum):
    """Execution status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


class AgentType(Enum):
    """Agent types."""
    RESEARCHER = "researcher"
    WRITER = "writer"
    CODER = "coder"
    REVIEWER = "reviewer"
    PLANNER = "planner"
    EXECUTOR = "executor"
    CUSTOM = "custom"


@dataclass
class WorkflowStep:
    """A step in a workflow."""
    id: str
    name: str
    type: str
    config: Dict[str, Any] = field(default_factory=dict)
    inputs: Dict[str, Any] = field(default_factory=dict)
    outputs: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    retry_config: Optional[Dict[str, Any]] = None
    timeout: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "config": self.config,
            "inputs": self.inputs,
            "outputs": self.outputs,
            "dependencies": self.dependencies,
            "retry_config": self.retry_config,
            "timeout": self.timeout,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WorkflowStep":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class Workflow:
    """A workflow definition."""
    id: str
    name: str
    description: Optional[str] = None
    version: str = "1.0"
    steps: List[WorkflowStep] = field(default_factory=list)
    inputs: Dict[str, Any] = field(default_factory=dict)
    outputs: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def add_step(self, step: WorkflowStep) -> "Workflow":
        """Add a step to the workflow."""
        self.steps.append(step)
        return self

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "steps": [s.to_dict() for s in self.steps],
            "inputs": self.inputs,
            "outputs": self.outputs,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Workflow":
        steps = [WorkflowStep.from_dict(s) for s in data.get("steps", [])]
        return cls(
            id=data.get("id", ""),
            name=data.get("name", ""),
            description=data.get("description"),
            version=data.get("version", "1.0"),
            steps=steps,
            inputs=data.get("inputs", {}),
            outputs=data.get("outputs", {}),
            metadata=data.get("metadata", {}),
            created_at=datetime.fromisoformat(data["created_at"])
            if data.get("created_at") else None,
            updated_at=datetime.fromisoformat(data["updated_at"])
            if data.get("updated_at") else None,
        )


@dataclass
class StepResult:
    """Result of a step execution."""
    step_id: str
    status: ExecutionStatus
    output: Any = None
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_ms: Optional[float] = None


@dataclass
class Execution:
    """A workflow execution."""
    id: str
    workflow_id: str
    status: ExecutionStatus
    inputs: Dict[str, Any] = field(default_factory=dict)
    outputs: Dict[str, Any] = field(default_factory=dict)
    step_results: List[StepResult] = field(default_factory=list)
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def is_complete(self) -> bool:
        return self.status in (
            ExecutionStatus.COMPLETED,
            ExecutionStatus.FAILED,
            ExecutionStatus.CANCELLED,
        )

    @property
    def is_successful(self) -> bool:
        return self.status == ExecutionStatus.COMPLETED

    @property
    def duration_seconds(self) -> Optional[float]:
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Execution":
        return cls(
            id=data.get("id", ""),
            workflow_id=data.get("workflow_id", ""),
            status=ExecutionStatus(data.get("status", "pending")),
            inputs=data.get("inputs", {}),
            outputs=data.get("outputs", {}),
            error=data.get("error"),
            started_at=datetime.fromisoformat(data["started_at"])
            if data.get("started_at") else None,
            completed_at=datetime.fromisoformat(data["completed_at"])
            if data.get("completed_at") else None,
            metadata=data.get("metadata", {}),
        )


@dataclass
class AgentConfig:
    """Agent configuration."""
    model: str = "claude-3-sonnet"
    temperature: float = 0.7
    max_tokens: int = 4096
    system_prompt: Optional[str] = None
    tools: List[str] = field(default_factory=list)
    memory_enabled: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "system_prompt": self.system_prompt,
            "tools": self.tools,
            "memory_enabled": self.memory_enabled,
        }


@dataclass
class Agent:
    """An agent instance."""
    id: str
    name: str
    type: AgentType
    config: AgentConfig
    status: str = "idle"
    current_task_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[datetime] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Agent":
        return cls(
            id=data.get("id", ""),
            name=data.get("name", ""),
            type=AgentType(data.get("type", "custom")),
            config=AgentConfig(**data.get("config", {})),
            status=data.get("status", "idle"),
            current_task_id=data.get("current_task_id"),
            metadata=data.get("metadata", {}),
            created_at=datetime.fromisoformat(data["created_at"])
            if data.get("created_at") else None,
        )


@dataclass
class Task:
    """A task for an agent."""
    id: str
    agent_id: str
    type: str
    input: Dict[str, Any]
    status: str = "pending"
    priority: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TaskResult:
    """Result of a task execution."""
    task_id: str
    status: str
    output: Any = None
    error: Optional[str] = None
    token_usage: Optional[Dict[str, int]] = None
    duration_ms: Optional[float] = None


@dataclass
class WebhookEvent:
    """A webhook event."""
    id: str
    event_type: str
    payload: Dict[str, Any]
    timestamp: datetime
    signature: Optional[str] = None


# Builder classes for fluent API

class WorkflowBuilder:
    """Fluent builder for workflows."""

    def __init__(self, name: str):
        self._name = name
        self._description: Optional[str] = None
        self._steps: List[WorkflowStep] = []
        self._inputs: Dict[str, Any] = {}
        self._outputs: Dict[str, Any] = {}
        self._metadata: Dict[str, Any] = {}

    def description(self, desc: str) -> "WorkflowBuilder":
        self._description = desc
        return self

    def step(
        self,
        id: str,
        name: str,
        type: str,
        **config,
    ) -> "WorkflowBuilder":
        step = WorkflowStep(
            id=id,
            name=name,
            type=type,
            config=config,
        )
        self._steps.append(step)
        return self

    def agent_step(
        self,
        id: str,
        agent_type: str,
        task: str,
        **config,
    ) -> "WorkflowBuilder":
        step = WorkflowStep(
            id=id,
            name=f"{agent_type}_step",
            type="agent",
            config={
                "agent_type": agent_type,
                "task": task,
                **config,
            },
        )
        self._steps.append(step)
        return self

    def input(self, name: str, type: str, default: Any = None) -> "WorkflowBuilder":
        self._inputs[name] = {"type": type, "default": default}
        return self

    def output(self, name: str, from_step: str, key: str) -> "WorkflowBuilder":
        self._outputs[name] = {"from_step": from_step, "key": key}
        return self

    def metadata(self, key: str, value: Any) -> "WorkflowBuilder":
        self._metadata[key] = value
        return self

    def build(self) -> Workflow:
        import uuid
        return Workflow(
            id=str(uuid.uuid4()),
            name=self._name,
            description=self._description,
            steps=self._steps,
            inputs=self._inputs,
            outputs=self._outputs,
            metadata=self._metadata,
        )
