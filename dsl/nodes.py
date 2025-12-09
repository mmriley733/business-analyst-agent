"""
DSL Nodes
Owner: Dev (Coder Agent)

AST nodes for the workflow DSL.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Union


class NodeType(Enum):
    """Types of DSL nodes."""
    WORKFLOW = "workflow"
    STEP = "step"
    AGENT = "agent"
    CONDITION = "condition"
    LOOP = "loop"
    PARALLEL = "parallel"
    INPUT = "input"
    OUTPUT = "output"
    VARIABLE = "variable"
    EXPRESSION = "expression"


@dataclass
class BaseNode:
    """Base class for all DSL nodes."""
    node_type: NodeType
    line: int = 0
    column: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class InputNode(BaseNode):
    """Input parameter definition."""
    name: str = ""
    type: str = "string"
    default: Any = None
    required: bool = True
    description: Optional[str] = None

    def __post_init__(self):
        self.node_type = NodeType.INPUT


@dataclass
class OutputNode(BaseNode):
    """Output definition."""
    name: str = ""
    from_step: Optional[str] = None
    key: Optional[str] = None
    expression: Optional[str] = None

    def __post_init__(self):
        self.node_type = NodeType.OUTPUT


@dataclass
class VariableNode(BaseNode):
    """Variable reference or assignment."""
    name: str = ""
    value: Any = None
    expression: Optional[str] = None

    def __post_init__(self):
        self.node_type = NodeType.VARIABLE


@dataclass
class ExpressionNode(BaseNode):
    """Expression node for computed values."""
    expression: str = ""
    variables: List[str] = field(default_factory=list)

    def __post_init__(self):
        self.node_type = NodeType.EXPRESSION


@dataclass
class StepNode(BaseNode):
    """A workflow step."""
    id: str = ""
    name: str = ""
    step_type: str = ""
    config: Dict[str, Any] = field(default_factory=dict)
    inputs: Dict[str, Any] = field(default_factory=dict)
    outputs: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    timeout: Optional[int] = None
    retry: Optional[Dict[str, Any]] = None
    condition: Optional[str] = None

    def __post_init__(self):
        self.node_type = NodeType.STEP


@dataclass
class AgentNode(BaseNode):
    """An agent step."""
    id: str = ""
    name: str = ""
    agent_type: str = ""
    task: str = ""
    model: str = "claude-3-sonnet"
    temperature: float = 0.7
    system_prompt: Optional[str] = None
    tools: List[str] = field(default_factory=list)
    inputs: Dict[str, Any] = field(default_factory=dict)
    outputs: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)

    def __post_init__(self):
        self.node_type = NodeType.AGENT

    def to_step_node(self) -> StepNode:
        """Convert to a generic step node."""
        return StepNode(
            id=self.id,
            name=self.name,
            step_type="agent",
            config={
                "agent_type": self.agent_type,
                "task": self.task,
                "model": self.model,
                "temperature": self.temperature,
                "system_prompt": self.system_prompt,
                "tools": self.tools,
            },
            inputs=self.inputs,
            outputs=self.outputs,
            dependencies=self.dependencies,
        )


@dataclass
class ConditionNode(BaseNode):
    """Conditional branching."""
    id: str = ""
    condition: str = ""
    if_branch: List[Union["StepNode", "AgentNode", "ConditionNode", "LoopNode"]] = field(default_factory=list)
    else_branch: List[Union["StepNode", "AgentNode", "ConditionNode", "LoopNode"]] = field(default_factory=list)

    def __post_init__(self):
        self.node_type = NodeType.CONDITION


@dataclass
class LoopNode(BaseNode):
    """Loop construct."""
    id: str = ""
    iterator: str = ""
    collection: str = ""
    max_iterations: Optional[int] = None
    body: List[Union["StepNode", "AgentNode", "ConditionNode"]] = field(default_factory=list)

    def __post_init__(self):
        self.node_type = NodeType.LOOP


@dataclass
class ParallelNode(BaseNode):
    """Parallel execution."""
    id: str = ""
    branches: List[List[Union["StepNode", "AgentNode"]]] = field(default_factory=list)
    wait_all: bool = True
    max_concurrent: Optional[int] = None

    def __post_init__(self):
        self.node_type = NodeType.PARALLEL


@dataclass
class WorkflowNode(BaseNode):
    """Root workflow node."""
    name: str = ""
    description: Optional[str] = None
    version: str = "1.0"
    inputs: List[InputNode] = field(default_factory=list)
    outputs: List[OutputNode] = field(default_factory=list)
    steps: List[Union[StepNode, AgentNode, ConditionNode, LoopNode, ParallelNode]] = field(default_factory=list)
    variables: Dict[str, Any] = field(default_factory=dict)
    triggers: List[Dict[str, Any]] = field(default_factory=list)

    def __post_init__(self):
        self.node_type = NodeType.WORKFLOW

    def get_step(self, step_id: str) -> Optional[Union[StepNode, AgentNode]]:
        """Get a step by ID."""
        for step in self.steps:
            if isinstance(step, (StepNode, AgentNode)) and step.id == step_id:
                return step
        return None

    def get_dependencies(self, step_id: str) -> List[str]:
        """Get dependencies for a step."""
        step = self.get_step(step_id)
        if step:
            return step.dependencies
        return []

    def topological_sort(self) -> List[str]:
        """Return step IDs in topological order."""
        # Build dependency graph
        graph: Dict[str, List[str]] = {}
        in_degree: Dict[str, int] = {}

        for step in self.steps:
            if isinstance(step, (StepNode, AgentNode)):
                step_id = step.id
                graph[step_id] = []
                in_degree[step_id] = len(step.dependencies)

                for dep in step.dependencies:
                    if dep in graph:
                        graph[dep].append(step_id)

        # Find steps with no dependencies
        queue = [sid for sid, degree in in_degree.items() if degree == 0]
        result = []

        while queue:
            current = queue.pop(0)
            result.append(current)

            for neighbor in graph.get(current, []):
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        return result
