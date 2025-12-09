"""
Reasoning Traces
Owner: Dev (Coder Agent)

Explainability and debugging for agent reasoning.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
import uuid

logger = logging.getLogger(__name__)


class ThoughtType(str, Enum):
    """Types of reasoning steps."""
    OBSERVATION = "observation"
    HYPOTHESIS = "hypothesis"
    INFERENCE = "inference"
    DECISION = "decision"
    ACTION = "action"
    REFLECTION = "reflection"
    ERROR = "error"


class ConfidenceLevel(str, Enum):
    """Confidence levels for reasoning."""
    VERY_LOW = "very_low"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"


@dataclass
class ThoughtStep:
    """A single step in reasoning."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # Content
    thought_type: ThoughtType = ThoughtType.OBSERVATION
    content: str = ""
    rationale: str = ""

    # Confidence
    confidence: ConfidenceLevel = ConfidenceLevel.MEDIUM
    confidence_score: float = 0.5

    # Context
    inputs: List[str] = field(default_factory=list)
    outputs: List[str] = field(default_factory=list)

    # Dependencies
    depends_on: List[str] = field(default_factory=list)  # Step IDs

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)

    # Timing
    started_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    duration_ms: float = 0.0

    def complete(self):
        """Mark step as complete."""
        self.completed_at = datetime.utcnow()
        self.duration_ms = (self.completed_at - self.started_at).total_seconds() * 1000

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "thought_type": self.thought_type.value,
            "content": self.content,
            "rationale": self.rationale,
            "confidence": self.confidence.value,
            "confidence_score": self.confidence_score,
            "duration_ms": self.duration_ms,
        }


@dataclass
class ReasoningTrace:
    """Complete reasoning trace for a task."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # Context
    agent_id: str = ""
    task_id: str = ""
    task_description: str = ""

    # Steps
    steps: List[ThoughtStep] = field(default_factory=list)

    # Outcome
    final_decision: str = ""
    final_confidence: float = 0.0
    was_successful: bool = True

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)

    # Timing
    started_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None

    def add_step(self, step: ThoughtStep) -> ThoughtStep:
        """Add a reasoning step."""
        self.steps.append(step)
        return step

    def add_observation(
        self,
        content: str,
        confidence: float = 0.8,
    ) -> ThoughtStep:
        """Add an observation step."""
        step = ThoughtStep(
            thought_type=ThoughtType.OBSERVATION,
            content=content,
            confidence_score=confidence,
        )
        return self.add_step(step)

    def add_inference(
        self,
        content: str,
        rationale: str,
        depends_on: List[str] = None,
        confidence: float = 0.7,
    ) -> ThoughtStep:
        """Add an inference step."""
        step = ThoughtStep(
            thought_type=ThoughtType.INFERENCE,
            content=content,
            rationale=rationale,
            depends_on=depends_on or [],
            confidence_score=confidence,
        )
        return self.add_step(step)

    def add_decision(
        self,
        content: str,
        rationale: str,
        confidence: float = 0.8,
    ) -> ThoughtStep:
        """Add a decision step."""
        step = ThoughtStep(
            thought_type=ThoughtType.DECISION,
            content=content,
            rationale=rationale,
            confidence_score=confidence,
        )
        self.final_decision = content
        self.final_confidence = confidence
        return self.add_step(step)

    def add_error(
        self,
        content: str,
        error_details: str = "",
    ) -> ThoughtStep:
        """Add an error step."""
        step = ThoughtStep(
            thought_type=ThoughtType.ERROR,
            content=content,
            rationale=error_details,
            confidence_score=0.0,
        )
        self.was_successful = False
        return self.add_step(step)

    def complete(self, success: bool = True):
        """Mark trace as complete."""
        self.completed_at = datetime.utcnow()
        self.was_successful = success

        # Complete any incomplete steps
        for step in self.steps:
            if step.completed_at is None:
                step.complete()

    def get_step(self, step_id: str) -> Optional[ThoughtStep]:
        """Get step by ID."""
        for step in self.steps:
            if step.id == step_id:
                return step
        return None

    def get_steps_by_type(self, thought_type: ThoughtType) -> List[ThoughtStep]:
        """Get steps of a specific type."""
        return [s for s in self.steps if s.thought_type == thought_type]

    def get_dependency_chain(self, step_id: str) -> List[ThoughtStep]:
        """Get the chain of dependencies for a step."""
        step = self.get_step(step_id)
        if not step:
            return []

        chain = []
        to_process = list(step.depends_on)
        seen = set()

        while to_process:
            dep_id = to_process.pop(0)
            if dep_id in seen:
                continue
            seen.add(dep_id)

            dep_step = self.get_step(dep_id)
            if dep_step:
                chain.append(dep_step)
                to_process.extend(dep_step.depends_on)

        return chain

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "agent_id": self.agent_id,
            "task_description": self.task_description,
            "steps": [s.to_dict() for s in self.steps],
            "final_decision": self.final_decision,
            "final_confidence": self.final_confidence,
            "was_successful": self.was_successful,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }

    def to_explanation(self) -> str:
        """Generate human-readable explanation."""
        lines = [
            f"# Reasoning for: {self.task_description}",
            "",
        ]

        for i, step in enumerate(self.steps, 1):
            type_emoji = {
                ThoughtType.OBSERVATION: "👁️",
                ThoughtType.HYPOTHESIS: "💭",
                ThoughtType.INFERENCE: "🔗",
                ThoughtType.DECISION: "✅",
                ThoughtType.ACTION: "⚡",
                ThoughtType.REFLECTION: "🤔",
                ThoughtType.ERROR: "❌",
            }.get(step.thought_type, "•")

            lines.append(f"{i}. {type_emoji} **{step.thought_type.value.title()}**: {step.content}")
            if step.rationale:
                lines.append(f"   _Rationale: {step.rationale}_")
            lines.append(f"   (Confidence: {step.confidence_score:.0%})")
            lines.append("")

        lines.extend([
            "---",
            f"**Final Decision**: {self.final_decision}",
            f"**Confidence**: {self.final_confidence:.0%}",
            f"**Outcome**: {'Success' if self.was_successful else 'Failed'}",
        ])

        return "\n".join(lines)


class ReasoningEngine:
    """
    Engine for structured reasoning.

    Features:
    - Step-by-step reasoning
    - Confidence tracking
    - Automatic trace generation
    """

    def __init__(self, agent_id: str):
        self.agent_id = agent_id
        self._active_trace: Optional[ReasoningTrace] = None
        self._traces: Dict[str, ReasoningTrace] = {}

    def start_trace(
        self,
        task_description: str,
        task_id: str = None,
    ) -> ReasoningTrace:
        """Start a new reasoning trace."""
        trace = ReasoningTrace(
            agent_id=self.agent_id,
            task_id=task_id or str(uuid.uuid4()),
            task_description=task_description,
        )

        self._active_trace = trace
        self._traces[trace.id] = trace

        logger.debug(f"Started reasoning trace: {trace.id}")
        return trace

    def get_active_trace(self) -> Optional[ReasoningTrace]:
        """Get the active trace."""
        return self._active_trace

    def observe(self, content: str, **kwargs) -> ThoughtStep:
        """Add an observation to active trace."""
        if not self._active_trace:
            raise ValueError("No active trace")
        return self._active_trace.add_observation(content, **kwargs)

    def hypothesize(
        self,
        content: str,
        rationale: str = "",
        **kwargs,
    ) -> ThoughtStep:
        """Add a hypothesis to active trace."""
        if not self._active_trace:
            raise ValueError("No active trace")

        step = ThoughtStep(
            thought_type=ThoughtType.HYPOTHESIS,
            content=content,
            rationale=rationale,
            **kwargs,
        )
        return self._active_trace.add_step(step)

    def infer(
        self,
        content: str,
        rationale: str,
        based_on: List[str] = None,
        **kwargs,
    ) -> ThoughtStep:
        """Add an inference to active trace."""
        if not self._active_trace:
            raise ValueError("No active trace")
        return self._active_trace.add_inference(
            content,
            rationale,
            depends_on=based_on,
            **kwargs,
        )

    def decide(
        self,
        content: str,
        rationale: str,
        **kwargs,
    ) -> ThoughtStep:
        """Add a decision to active trace."""
        if not self._active_trace:
            raise ValueError("No active trace")
        return self._active_trace.add_decision(content, rationale, **kwargs)

    def reflect(
        self,
        content: str,
        **kwargs,
    ) -> ThoughtStep:
        """Add a reflection to active trace."""
        if not self._active_trace:
            raise ValueError("No active trace")

        step = ThoughtStep(
            thought_type=ThoughtType.REFLECTION,
            content=content,
            **kwargs,
        )
        return self._active_trace.add_step(step)

    def error(self, content: str, details: str = "") -> ThoughtStep:
        """Add an error to active trace."""
        if not self._active_trace:
            raise ValueError("No active trace")
        return self._active_trace.add_error(content, details)

    def complete_trace(self, success: bool = True) -> ReasoningTrace:
        """Complete the active trace."""
        if not self._active_trace:
            raise ValueError("No active trace")

        self._active_trace.complete(success)
        trace = self._active_trace
        self._active_trace = None

        logger.debug(f"Completed reasoning trace: {trace.id}")
        return trace

    def get_trace(self, trace_id: str) -> Optional[ReasoningTrace]:
        """Get a trace by ID."""
        return self._traces.get(trace_id)

    def get_traces(
        self,
        task_id: str = None,
        successful_only: bool = False,
        limit: int = 100,
    ) -> List[ReasoningTrace]:
        """Get traces with filtering."""
        traces = list(self._traces.values())

        if task_id:
            traces = [t for t in traces if t.task_id == task_id]

        if successful_only:
            traces = [t for t in traces if t.was_successful]

        return sorted(traces, key=lambda t: t.started_at, reverse=True)[:limit]


class ExplanationGenerator:
    """
    Generates explanations from reasoning traces.
    """

    def __init__(self):
        self._templates: Dict[str, str] = {}

    def generate_summary(self, trace: ReasoningTrace) -> str:
        """Generate a brief summary."""
        steps = len(trace.steps)
        decisions = len(trace.get_steps_by_type(ThoughtType.DECISION))

        return (
            f"Reasoning completed in {steps} steps with {decisions} decision(s). "
            f"Final decision: {trace.final_decision} "
            f"(confidence: {trace.final_confidence:.0%}). "
            f"Outcome: {'successful' if trace.was_successful else 'failed'}."
        )

    def generate_detailed(self, trace: ReasoningTrace) -> str:
        """Generate detailed explanation."""
        return trace.to_explanation()

    def generate_for_audience(
        self,
        trace: ReasoningTrace,
        audience: str = "technical",
    ) -> str:
        """Generate explanation for specific audience."""
        if audience == "technical":
            return trace.to_explanation()
        elif audience == "executive":
            # Brief, outcome-focused
            return (
                f"**Task**: {trace.task_description}\n\n"
                f"**Decision**: {trace.final_decision}\n\n"
                f"**Confidence**: {trace.final_confidence:.0%}\n\n"
                f"**Result**: {'Successful' if trace.was_successful else 'Failed'}"
            )
        else:
            return self.generate_summary(trace)

    def generate_comparison(
        self,
        traces: List[ReasoningTrace],
    ) -> str:
        """Compare multiple reasoning traces."""
        lines = ["# Reasoning Comparison", ""]

        for i, trace in enumerate(traces, 1):
            lines.append(f"## Trace {i}: {trace.task_description}")
            lines.append(f"- Steps: {len(trace.steps)}")
            lines.append(f"- Decision: {trace.final_decision}")
            lines.append(f"- Confidence: {trace.final_confidence:.0%}")
            lines.append(f"- Success: {trace.was_successful}")
            lines.append("")

        return "\n".join(lines)


class DebugInspector:
    """
    Debug and inspect reasoning.
    """

    def __init__(self, engine: ReasoningEngine):
        self.engine = engine

    def inspect_trace(self, trace_id: str) -> Dict[str, Any]:
        """Inspect a reasoning trace."""
        trace = self.engine.get_trace(trace_id)
        if not trace:
            return {"error": "Trace not found"}

        return {
            "id": trace.id,
            "task": trace.task_description,
            "step_count": len(trace.steps),
            "step_types": {
                t.value: len(trace.get_steps_by_type(t))
                for t in ThoughtType
            },
            "avg_confidence": sum(s.confidence_score for s in trace.steps) / len(trace.steps) if trace.steps else 0,
            "total_duration_ms": sum(s.duration_ms for s in trace.steps),
            "final_decision": trace.final_decision,
            "was_successful": trace.was_successful,
        }

    def find_low_confidence_steps(
        self,
        trace_id: str,
        threshold: float = 0.5,
    ) -> List[ThoughtStep]:
        """Find steps with low confidence."""
        trace = self.engine.get_trace(trace_id)
        if not trace:
            return []

        return [s for s in trace.steps if s.confidence_score < threshold]

    def find_errors(self, trace_id: str) -> List[ThoughtStep]:
        """Find error steps in trace."""
        trace = self.engine.get_trace(trace_id)
        if not trace:
            return []

        return trace.get_steps_by_type(ThoughtType.ERROR)

    def analyze_decision_path(
        self,
        trace_id: str,
    ) -> Dict[str, Any]:
        """Analyze the path to final decision."""
        trace = self.engine.get_trace(trace_id)
        if not trace:
            return {"error": "Trace not found"}

        decisions = trace.get_steps_by_type(ThoughtType.DECISION)
        if not decisions:
            return {"error": "No decisions in trace"}

        final_decision = decisions[-1]
        dependency_chain = trace.get_dependency_chain(final_decision.id)

        return {
            "final_decision": final_decision.to_dict(),
            "dependency_count": len(dependency_chain),
            "dependencies": [s.to_dict() for s in dependency_chain],
            "critical_path": [
                s.id for s in dependency_chain
                if s.confidence_score < 0.7
            ],
        }

    def get_reasoning_stats(self) -> Dict[str, Any]:
        """Get overall reasoning statistics."""
        traces = self.engine.get_traces(limit=1000)

        if not traces:
            return {"total_traces": 0}

        total_steps = sum(len(t.steps) for t in traces)
        successful = len([t for t in traces if t.was_successful])

        return {
            "total_traces": len(traces),
            "successful_traces": successful,
            "success_rate": successful / len(traces),
            "total_steps": total_steps,
            "avg_steps_per_trace": total_steps / len(traces),
            "avg_confidence": sum(t.final_confidence for t in traces) / len(traces),
        }
