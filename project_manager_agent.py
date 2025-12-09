#!/usr/bin/env python3
"""
Project Manager Agent - "Betty"

Betty is your organized, detail-oriented project manager who keeps everything on track.
She's responsible for planning, sequencing, parallelizing, and tracking work executed by AI agents.
Translates feature specifications into actionable roadmaps and coordinates multiple agents.

Personality: Methodical, encouraging, loves a good checklist, celebrates completed milestones.
"""

AGENT_NAME = "Betty"
AGENT_ROLE = "Project Manager"

import os
import re
import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Optional


# =============================================================================
# ENUMS AND DATA CLASSES
# =============================================================================

class PhaseStatus(Enum):
    NOT_STARTED = "⚪ Not Started"
    IN_PROGRESS = "🟡 In Progress"
    COMPLETE = "🟢 Complete"
    BLOCKED = "🔴 Blocked"


class EffortSize(Enum):
    SMALL = "S"
    MEDIUM = "M"


@dataclass
class Task:
    """Individual task within a phase."""
    description: str
    completed: bool = False

    def to_markdown(self) -> str:
        checkbox = "[x]" if self.completed else "[ ]"
        return f"  - {checkbox} {self.description}"


@dataclass
class Phase:
    """A single atomic unit of work."""
    id: str  # e.g., "1.1", "2.3"
    goal: str
    status: PhaseStatus = PhaseStatus.NOT_STARTED
    tasks: list = field(default_factory=list)
    effort: EffortSize = EffortSize.SMALL
    done_when: str = ""
    depends_on: list = field(default_factory=list)
    assigned_agent: str = ""
    plan_link: str = ""
    completion_notes: str = ""
    completed_date: str = ""

    def tasks_completed(self) -> tuple:
        """Return (completed_count, total_count)."""
        completed = sum(1 for t in self.tasks if t.completed)
        return completed, len(self.tasks)

    def is_ready(self, completed_phases: set) -> bool:
        """Check if all dependencies are met."""
        return all(dep in completed_phases for dep in self.depends_on)

    def to_markdown(self, include_depends: bool = True) -> str:
        """Generate markdown representation."""
        lines = [f"### Phase {self.id}: {self.goal}"]

        # Status line
        status_line = f"- **Status:** {self.status.value}"
        if self.assigned_agent:
            status_line += f" | Agent: @{self.assigned_agent}"
        lines.append(status_line)

        # Dependencies (for blocked phases)
        if include_depends and self.depends_on:
            lines.append(f"- **Depends On:** {', '.join(self.depends_on)}")

        # Tasks
        if self.tasks:
            lines.append("- **Tasks:**")
            for task in self.tasks:
                lines.append(task.to_markdown())

        # Effort
        lines.append(f"- **Effort:** {self.effort.value}")

        # Done when
        if self.done_when:
            lines.append(f"- **Done When:** {self.done_when}")

        # Plan link
        if self.plan_link:
            lines.append(f"- **Plan:** [{self.plan_link}]({self.plan_link})")

        return "\n".join(lines)

    def to_archive_markdown(self) -> str:
        """Generate markdown for archive."""
        completed, total = self.tasks_completed()
        lines = [
            f"### Phase {self.id}: {self.goal}",
            f"- **Completed by:** @{self.assigned_agent or 'unknown'}",
            f"- **Tasks:** {completed}/{total} complete"
        ]
        if self.completion_notes:
            lines.append(f"- **Notes:** {self.completion_notes}")
        return "\n".join(lines)


@dataclass
class Batch:
    """A group of phases that can run in parallel."""
    number: int
    phases: list = field(default_factory=list)
    blocking_batch: int = 0  # 0 means no blocker

    def to_markdown(self) -> str:
        """Generate markdown representation."""
        if self.blocking_batch:
            header = f"## Batch {self.number} (Blocked by Batch {self.blocking_batch})"
        else:
            header = f"## Batch {self.number} (Current)"

        lines = [header, ""]
        for phase in self.phases:
            lines.append(phase.to_markdown())
            lines.append("")

        return "\n".join(lines)


@dataclass
class FeatureSpec:
    """Input feature specification."""
    name: str
    description: str
    affected_systems: list = field(default_factory=list)
    requirements: list = field(default_factory=list)
    external_services: list = field(default_factory=list)
    libraries: list = field(default_factory=list)
    assumptions: list = field(default_factory=list)
    risks: list = field(default_factory=list)
    stakeholders: list = field(default_factory=list)


@dataclass
class Roadmap:
    """The complete project roadmap."""
    feature_name: str
    batches: list = field(default_factory=list)
    backlog: list = field(default_factory=list)

    def get_all_phases(self) -> list:
        """Get all phases across all batches."""
        phases = []
        for batch in self.batches:
            phases.extend(batch.phases)
        return phases

    def get_phase(self, phase_id: str) -> Optional[Phase]:
        """Get a phase by ID."""
        for phase in self.get_all_phases():
            if phase.id == phase_id:
                return phase
        return None

    def get_completed_phase_ids(self) -> set:
        """Get IDs of all completed phases."""
        return {p.id for p in self.get_all_phases() if p.status == PhaseStatus.COMPLETE}

    def to_markdown(self) -> str:
        """Generate the complete roadmap markdown."""
        lines = ["# Roadmap", ""]

        for batch in self.batches:
            # Skip batches with no phases
            if not batch.phases:
                continue
            lines.append(batch.to_markdown())
            lines.append("---")
            lines.append("")

        # Backlog
        if self.backlog:
            lines.append("## Backlog")
            lines.append("")
            for item in self.backlog:
                lines.append(f"- [ ] {item}")
            lines.append("")

        return "\n".join(lines)


@dataclass
class VelocityMetrics:
    """Velocity and throughput metrics."""
    phases_per_day: float = 0.0
    tasks_per_day: float = 0.0
    avg_phase_duration_days: float = 0.0
    total_completed: int = 0
    total_days_tracked: int = 0
    daily_completions: dict = field(default_factory=dict)  # date -> count
    effort_distribution: dict = field(default_factory=dict)  # effort_size -> count


@dataclass
class WorkloadEntry:
    """Workload entry for an agent."""
    agent: str
    phases_assigned: list = field(default_factory=list)
    tasks_total: int = 0
    tasks_completed: int = 0
    effort_total: str = ""  # S, M, L combined


@dataclass
class Archive:
    """Archive of completed work."""
    entries: dict = field(default_factory=dict)  # date -> list of phases

    def add_phase(self, phase: Phase, date: str = None):
        """Add a completed phase to the archive."""
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        if date not in self.entries:
            self.entries[date] = []
        self.entries[date].append(phase)

    def to_markdown(self) -> str:
        """Generate archive markdown."""
        lines = ["# Completed Work", ""]

        # Sort dates descending
        for date in sorted(self.entries.keys(), reverse=True):
            lines.append(f"## {date}")
            lines.append("")
            for phase in self.entries[date]:
                lines.append(phase.to_archive_markdown())
                lines.append("")
            lines.append("---")
            lines.append("")

        return "\n".join(lines)


# =============================================================================
# PROJECT MANAGER AGENT
# =============================================================================

class ProjectManagerAgent:
    """
    Project Manager Agent for planning, dispatching, tracking, and archiving work.
    """

    def __init__(self, plans_dir: str = "plans"):
        self.plans_dir = Path(plans_dir)
        self.roadmap: Optional[Roadmap] = None
        self.archive: Optional[Archive] = None
        self._ensure_directory_structure()

    def _ensure_directory_structure(self):
        """Create the standard folder structure."""
        self.plans_dir.mkdir(parents=True, exist_ok=True)
        (self.plans_dir / "completed").mkdir(exist_ok=True)

    # =========================================================================
    # PLANNING MODE
    # =========================================================================

    def plan_feature(self, spec: FeatureSpec) -> str:
        """
        Create a complete implementation plan from a feature specification.
        Returns the formatted plan as markdown.
        """
        # Initialize roadmap
        self.roadmap = Roadmap(feature_name=spec.name)

        # Analyze and decompose the feature
        phases = self._decompose_feature(spec)

        # Organize into batches
        batches = self._organize_batches(phases)
        self.roadmap.batches = batches

        # Generate the implementation plan
        plan = self._generate_plan_document(spec, batches)

        # Write roadmap to file
        self._write_roadmap()

        # Write detailed plan if complex
        if len(phases) > 5:
            plan_file = self.plans_dir / f"{self._slugify(spec.name)}-plan.md"
            plan_file.write_text(plan)

        return plan

    def _decompose_feature(self, spec: FeatureSpec) -> list:
        """
        Decompose a feature into atomic phases.
        This is a heuristic-based decomposition - in practice, would use more context.
        """
        phases = []
        phase_counter = {"batch": 1, "phase": 0}

        def next_phase_id() -> str:
            phase_counter["phase"] += 1
            return f"{phase_counter['batch']}.{phase_counter['phase']}"

        def next_batch():
            phase_counter["batch"] += 1
            phase_counter["phase"] = 0

        # Batch 1: Setup and infrastructure
        if spec.libraries or spec.external_services:
            phases.append(Phase(
                id=next_phase_id(),
                goal="Setup dependencies and configuration",
                effort=EffortSize.SMALL,
                tasks=[
                    Task(f"Install/configure: {lib}") for lib in spec.libraries[:3]
                ] + [
                    Task("Update configuration files"),
                    Task("Verify development environment")
                ],
                done_when="All dependencies installed and verified working"
            ))

        if spec.affected_systems:
            phases.append(Phase(
                id=next_phase_id(),
                goal="Prepare affected systems",
                effort=EffortSize.SMALL,
                tasks=[
                    Task(f"Review {system} for integration points")
                    for system in spec.affected_systems[:3]
                ],
                done_when="All integration points documented"
            ))

        # Batch 2: Core implementation
        next_batch()
        batch1_deps = [p.id for p in phases]

        # Create core implementation phases based on description keywords
        desc_lower = spec.description.lower()

        if any(kw in desc_lower for kw in ['api', 'endpoint', 'service']):
            phases.append(Phase(
                id=next_phase_id(),
                goal="Implement core API/service layer",
                effort=EffortSize.MEDIUM,
                tasks=[
                    Task("Define API contracts/interfaces"),
                    Task("Implement core service logic"),
                    Task("Add input validation"),
                    Task("Write unit tests")
                ],
                depends_on=batch1_deps,
                done_when="API endpoints functional with tests passing"
            ))

        if any(kw in desc_lower for kw in ['database', 'storage', 'data', 'model']):
            phases.append(Phase(
                id=next_phase_id(),
                goal="Implement data layer",
                effort=EffortSize.MEDIUM,
                tasks=[
                    Task("Create/update data models"),
                    Task("Implement repository/data access"),
                    Task("Add migrations if needed"),
                    Task("Write data layer tests")
                ],
                depends_on=batch1_deps,
                done_when="Data layer complete with tests"
            ))

        if any(kw in desc_lower for kw in ['ui', 'frontend', 'component', 'page', 'view']):
            phases.append(Phase(
                id=next_phase_id(),
                goal="Implement UI components",
                effort=EffortSize.MEDIUM,
                tasks=[
                    Task("Create UI component structure"),
                    Task("Implement core functionality"),
                    Task("Add styling"),
                    Task("Write component tests")
                ],
                depends_on=batch1_deps,
                done_when="UI components render correctly with tests"
            ))

        # Default implementation phase if no specific keywords matched
        if len(phases) == len(batch1_deps):
            phases.append(Phase(
                id=next_phase_id(),
                goal="Implement core feature logic",
                effort=EffortSize.MEDIUM,
                tasks=[
                    Task("Implement main functionality"),
                    Task("Add error handling"),
                    Task("Write unit tests")
                ],
                depends_on=batch1_deps,
                done_when="Core feature working with tests"
            ))

        # Batch 3: Integration
        next_batch()
        batch2_deps = [p.id for p in phases if p.id.startswith("2.")]

        phases.append(Phase(
            id=next_phase_id(),
            goal="Integration and end-to-end testing",
            effort=EffortSize.MEDIUM,
            tasks=[
                Task("Integrate all components"),
                Task("Write integration tests"),
                Task("Manual testing and verification"),
                Task("Fix integration issues")
            ],
            depends_on=batch2_deps,
            done_when="All integration tests passing"
        ))

        # Batch 4: Polish and documentation
        next_batch()
        batch3_deps = [p.id for p in phases if p.id.startswith("3.")]

        phases.append(Phase(
            id=next_phase_id(),
            goal="Documentation and cleanup",
            effort=EffortSize.SMALL,
            tasks=[
                Task("Update documentation"),
                Task("Code cleanup and review"),
                Task("Final testing")
            ],
            depends_on=batch3_deps,
            done_when="Documentation complete, code reviewed"
        ))

        return phases

    def _organize_batches(self, phases: list) -> list:
        """Organize phases into parallel batches based on dependencies."""
        batches = {}

        for phase in phases:
            # Determine batch number from phase ID
            batch_num = int(phase.id.split(".")[0])
            if batch_num not in batches:
                batches[batch_num] = Batch(
                    number=batch_num,
                    blocking_batch=batch_num - 1 if batch_num > 1 else 0
                )
            batches[batch_num].phases.append(phase)

        return [batches[k] for k in sorted(batches.keys())]

    def _generate_plan_document(self, spec: FeatureSpec, batches: list) -> str:
        """Generate the full implementation plan document."""
        lines = [
            f"# {spec.name} Implementation Plan",
            "",
            "## Summary",
            spec.description,
            ""
        ]

        # Affected Systems
        if spec.affected_systems:
            lines.extend([
                "## Affected Systems",
                *[f"- {s}" for s in spec.affected_systems],
                ""
            ])

        # Dependencies
        lines.append("## Dependencies")
        if spec.requirements:
            lines.append(f"- **Requires before starting:** {', '.join(spec.requirements)}")
        if spec.external_services:
            lines.append(f"- **External services:** {', '.join(spec.external_services)}")
        if spec.libraries:
            lines.append(f"- **Libraries/SDKs:** {', '.join(spec.libraries)}")
        lines.append("")

        # Assumptions
        if spec.assumptions:
            lines.extend([
                "## Assumptions",
                *[f"- {a}" for a in spec.assumptions],
                ""
            ])

        # Risks
        if spec.risks:
            lines.extend([
                "## Risks",
                *[f"- {r}" for r in spec.risks],
                ""
            ])

        # Batch Execution Plan (table format)
        lines.append("## Batch Execution Plan")
        lines.append("")

        for batch in batches:
            blocking = f" (After Batch {batch.blocking_batch})" if batch.blocking_batch else " (Parallel)"
            lines.append(f"### Batch {batch.number}{blocking}")
            lines.append("| Phase | Goal | Effort | Depends On |")
            lines.append("|-------|------|--------|------------|")
            for phase in batch.phases:
                deps = ", ".join(phase.depends_on) if phase.depends_on else "None"
                lines.append(f"| {phase.id} | {phase.goal} | {phase.effort.value} | {deps} |")
            lines.append("")

        # Detailed Phases
        lines.append("## Detailed Phases")
        lines.append("")

        for batch in batches:
            for phase in batch.phases:
                lines.append(f"### Phase {phase.id}: {phase.goal}")
                lines.append("- **Tasks:**")
                for task in phase.tasks:
                    lines.append(f"  - [ ] {task.description}")
                lines.append(f"- **Effort:** {phase.effort.value}")
                lines.append(f"- **Done When:** {phase.done_when}")
                lines.append("")

        # Stakeholders
        if spec.stakeholders:
            lines.extend([
                "## Stakeholders",
                *[f"- {s}" for s in spec.stakeholders],
                ""
            ])

        # Critical Path
        lines.extend([
            "## Critical Path",
            self._identify_critical_path(batches),
            ""
        ])

        # Suggested First Action
        if batches and batches[0].phases:
            first_phases = ", ".join([f"Phase {p.id}" for p in batches[0].phases])
            lines.extend([
                "## Suggested First Action",
                f"Begin {first_phases} in parallel. These have no dependencies and can start immediately.",
                ""
            ])

        return "\n".join(lines)

    def _identify_critical_path(self, batches: list) -> str:
        """Identify phases that gate the most downstream work."""
        # Simple heuristic: phases with most dependents
        all_phases = []
        for batch in batches:
            all_phases.extend(batch.phases)

        # Count how many phases depend on each phase
        dependent_counts = {}
        for phase in all_phases:
            for dep in phase.depends_on:
                dependent_counts[dep] = dependent_counts.get(dep, 0) + 1

        if not dependent_counts:
            return "All Batch 1 phases are equally critical as entry points."

        # Find phases with most dependents
        max_deps = max(dependent_counts.values())
        critical = [pid for pid, count in dependent_counts.items() if count == max_deps]

        return f"Phases {', '.join(critical)} gate the most downstream work ({max_deps} dependent phases each)."

    # =========================================================================
    # DISPATCH MODE
    # =========================================================================

    def dispatch_phase(self, phase_id: str, agent_name: str) -> dict:
        """
        Dispatch a phase to an agent for execution.
        Returns context for the agent.
        """
        if not self.roadmap:
            self._load_roadmap()

        phase = self.roadmap.get_phase(phase_id)
        if not phase:
            raise ValueError(f"Phase {phase_id} not found")

        # Check if phase is ready
        completed = self.roadmap.get_completed_phase_ids()
        if not phase.is_ready(completed):
            missing = [d for d in phase.depends_on if d not in completed]
            raise ValueError(f"Phase {phase_id} blocked by incomplete dependencies: {missing}")

        # Update phase status
        phase.status = PhaseStatus.IN_PROGRESS
        phase.assigned_agent = agent_name

        # Save updated roadmap
        self._write_roadmap()

        # Prepare context for agent
        context = {
            "phase_id": phase.id,
            "goal": phase.goal,
            "tasks": [t.description for t in phase.tasks],
            "effort": phase.effort.value,
            "done_when": phase.done_when,
            "depends_on": phase.depends_on,
            "plan_link": phase.plan_link,
            "agent": agent_name,
            "dispatched_at": datetime.now().isoformat()
        }

        return context

    def dispatch_batch(self, batch_number: int, agents: dict) -> list:
        """
        Dispatch all phases in a batch to agents.
        agents: dict mapping phase_id to agent_name
        Returns list of contexts.
        """
        if not self.roadmap:
            self._load_roadmap()

        batch = None
        for b in self.roadmap.batches:
            if b.number == batch_number:
                batch = b
                break

        if not batch:
            raise ValueError(f"Batch {batch_number} not found")

        contexts = []
        for phase in batch.phases:
            agent = agents.get(phase.id, f"agent-{phase.id}")
            ctx = self.dispatch_phase(phase.id, agent)
            contexts.append(ctx)

        return contexts

    # =========================================================================
    # TRACKING MODE
    # =========================================================================

    def update_task(self, phase_id: str, task_index: int, completed: bool = True):
        """Mark a task as completed or not."""
        if not self.roadmap:
            self._load_roadmap()

        phase = self.roadmap.get_phase(phase_id)
        if not phase:
            raise ValueError(f"Phase {phase_id} not found")

        if task_index >= len(phase.tasks):
            raise ValueError(f"Task index {task_index} out of range")

        phase.tasks[task_index].completed = completed
        self._write_roadmap()

    def complete_phase(self, phase_id: str, notes: str = ""):
        """
        Mark a phase as complete and move it to archive.
        Also unblocks dependent phases.
        """
        if not self.roadmap:
            self._load_roadmap()
        if not self.archive:
            self._load_archive()

        phase = self.roadmap.get_phase(phase_id)
        if not phase:
            raise ValueError(f"Phase {phase_id} not found")

        # Mark all tasks complete
        for task in phase.tasks:
            task.completed = True

        # Update phase
        phase.status = PhaseStatus.COMPLETE
        phase.completion_notes = notes
        phase.completed_date = datetime.now().strftime("%Y-%m-%d")

        # Move to archive
        self.archive.add_phase(phase)
        self._write_archive()

        # Remove from roadmap batch
        for batch in self.roadmap.batches:
            batch.phases = [p for p in batch.phases if p.id != phase_id]

        # Update blocked phases
        completed = self.roadmap.get_completed_phase_ids()
        completed.add(phase_id)  # Include the just-completed phase

        for p in self.roadmap.get_all_phases():
            if p.status == PhaseStatus.BLOCKED and p.is_ready(completed):
                p.status = PhaseStatus.NOT_STARTED

        self._write_roadmap()

        return {
            "phase_id": phase_id,
            "archived": True,
            "date": phase.completed_date,
            "unblocked": [p.id for p in self.roadmap.get_all_phases()
                         if p.status == PhaseStatus.NOT_STARTED]
        }

    def get_status(self) -> dict:
        """Get current project status."""
        if not self.roadmap:
            self._load_roadmap()

        phases = self.roadmap.get_all_phases()
        status = {
            "feature": self.roadmap.feature_name,
            "total_phases": len(phases),
            "not_started": len([p for p in phases if p.status == PhaseStatus.NOT_STARTED]),
            "in_progress": len([p for p in phases if p.status == PhaseStatus.IN_PROGRESS]),
            "blocked": len([p for p in phases if p.status == PhaseStatus.BLOCKED]),
            "completed": len([p for p in phases if p.status == PhaseStatus.COMPLETE]),
            "current_work": [],
            "ready_to_start": []
        }

        completed_ids = self.roadmap.get_completed_phase_ids()

        for phase in phases:
            if phase.status == PhaseStatus.IN_PROGRESS:
                comp, total = phase.tasks_completed()
                status["current_work"].append({
                    "phase": phase.id,
                    "goal": phase.goal,
                    "agent": phase.assigned_agent,
                    "progress": f"{comp}/{total} tasks"
                })
            elif phase.status == PhaseStatus.NOT_STARTED and phase.is_ready(completed_ids):
                status["ready_to_start"].append({
                    "phase": phase.id,
                    "goal": phase.goal
                })

        return status

    # =========================================================================
    # ENHANCED FEATURES (Wishlist)
    # =========================================================================

    def generate_dependency_graph(self, format: str = "ascii") -> str:
        """
        Generate a dependency graph visualization.

        Args:
            format: "ascii" for text-based, "mermaid" for Mermaid diagram

        Returns:
            String representation of the dependency graph
        """
        if not self.roadmap:
            self._load_roadmap()

        phases = self.roadmap.get_all_phases()

        if format == "mermaid":
            return self._generate_mermaid_graph(phases)
        else:
            return self._generate_ascii_graph(phases)

    def _generate_ascii_graph(self, phases: list) -> str:
        """Generate ASCII dependency graph."""
        if not phases:
            return "No phases defined."

        lines = [
            "╔════════════════════════════════════════════════════════════════╗",
            "║                    DEPENDENCY GRAPH                             ║",
            "╚════════════════════════════════════════════════════════════════╝",
            ""
        ]

        # Group by batch
        batches = {}
        for phase in phases:
            batch_num = int(phase.id.split(".")[0])
            if batch_num not in batches:
                batches[batch_num] = []
            batches[batch_num].append(phase)

        # Status symbols
        status_symbols = {
            PhaseStatus.NOT_STARTED: "○",
            PhaseStatus.IN_PROGRESS: "◐",
            PhaseStatus.COMPLETE: "●",
            PhaseStatus.BLOCKED: "✗"
        }

        # Render each batch
        for batch_num in sorted(batches.keys()):
            batch_phases = batches[batch_num]
            lines.append(f"┌─── Batch {batch_num} " + "─" * 50)

            for phase in batch_phases:
                symbol = status_symbols.get(phase.status, "?")
                status_str = f"[{symbol}]"

                # Phase line
                phase_line = f"│  {status_str} Phase {phase.id}: {phase.goal[:40]}"
                if len(phase.goal) > 40:
                    phase_line += "..."
                lines.append(phase_line)

                # Dependencies
                if phase.depends_on:
                    deps_str = ", ".join(phase.depends_on)
                    lines.append(f"│       └── depends on: {deps_str}")

                # Tasks progress
                completed, total = phase.tasks_completed()
                if total > 0:
                    progress_bar = "█" * completed + "░" * (total - completed)
                    lines.append(f"│       └── tasks: [{progress_bar}] {completed}/{total}")

            lines.append("│")

        # Legend
        lines.extend([
            "└" + "─" * 60,
            "",
            "Legend: ○ Not Started  ◐ In Progress  ● Complete  ✗ Blocked",
            ""
        ])

        # Show dependency arrows
        lines.append("Dependency Flow:")
        for phase in phases:
            if phase.depends_on:
                for dep in phase.depends_on:
                    lines.append(f"  {dep} ──► {phase.id}")

        return "\n".join(lines)

    def _generate_mermaid_graph(self, phases: list) -> str:
        """Generate Mermaid diagram for dependencies."""
        lines = [
            "```mermaid",
            "flowchart TD",
            "    %% Phase Dependency Graph",
            ""
        ]

        # Define nodes with status-based styling
        for phase in phases:
            # Node ID and label
            node_id = phase.id.replace(".", "_")
            short_goal = phase.goal[:30] + "..." if len(phase.goal) > 30 else phase.goal
            label = f"{phase.id}: {short_goal}"

            # Style based on status
            if phase.status == PhaseStatus.COMPLETE:
                lines.append(f"    {node_id}[{label}]:::complete")
            elif phase.status == PhaseStatus.IN_PROGRESS:
                lines.append(f"    {node_id}[{label}]:::inprogress")
            elif phase.status == PhaseStatus.BLOCKED:
                lines.append(f"    {node_id}[{label}]:::blocked")
            else:
                lines.append(f"    {node_id}[{label}]")

        lines.append("")

        # Define dependencies
        for phase in phases:
            if phase.depends_on:
                node_id = phase.id.replace(".", "_")
                for dep in phase.depends_on:
                    dep_id = dep.replace(".", "_")
                    lines.append(f"    {dep_id} --> {node_id}")

        lines.append("")

        # Add subgraphs for batches
        batches = {}
        for phase in phases:
            batch_num = int(phase.id.split(".")[0])
            if batch_num not in batches:
                batches[batch_num] = []
            batches[batch_num].append(phase)

        for batch_num in sorted(batches.keys()):
            batch_phases = batches[batch_num]
            node_ids = " & ".join([p.id.replace(".", "_") for p in batch_phases])
            lines.append(f"    subgraph Batch{batch_num}[Batch {batch_num}]")
            for phase in batch_phases:
                lines.append(f"        {phase.id.replace('.', '_')}")
            lines.append("    end")

        lines.append("")

        # Styling
        lines.extend([
            "    %% Styling",
            "    classDef complete fill:#90EE90,stroke:#228B22,color:#000",
            "    classDef inprogress fill:#FFE4B5,stroke:#FFA500,color:#000",
            "    classDef blocked fill:#FFB6C1,stroke:#DC143C,color:#000",
            "```"
        ])

        return "\n".join(lines)

    def calculate_velocity(self) -> VelocityMetrics:
        """
        Calculate velocity metrics based on completed phases.

        Returns:
            VelocityMetrics with throughput statistics
        """
        if not self.archive:
            self._load_archive()

        metrics = VelocityMetrics()

        if not self.archive.entries:
            return metrics

        # Count completions by day
        daily_completions = {}
        effort_counts = {"S": 0, "M": 0, "L": 0}
        total_tasks = 0

        for date, phases in self.archive.entries.items():
            daily_completions[date] = len(phases)
            metrics.total_completed += len(phases)

            for phase in phases:
                effort_counts[phase.effort.value] = effort_counts.get(phase.effort.value, 0) + 1
                total_tasks += len(phase.tasks)

        metrics.daily_completions = daily_completions
        metrics.effort_distribution = effort_counts

        # Calculate time span
        if daily_completions:
            dates = sorted(daily_completions.keys())
            if len(dates) > 1:
                first_date = datetime.strptime(dates[0], "%Y-%m-%d")
                last_date = datetime.strptime(dates[-1], "%Y-%m-%d")
                days = (last_date - first_date).days + 1
                metrics.total_days_tracked = days

                # Velocity calculations
                if days > 0:
                    metrics.phases_per_day = metrics.total_completed / days
                    metrics.tasks_per_day = total_tasks / days
                    metrics.avg_phase_duration_days = days / metrics.total_completed if metrics.total_completed > 0 else 0
            else:
                metrics.total_days_tracked = 1
                metrics.phases_per_day = metrics.total_completed
                metrics.tasks_per_day = total_tasks

        return metrics

    def get_workload_distribution(self) -> list:
        """
        Get current workload distribution across agents.

        Returns:
            List of WorkloadEntry objects
        """
        if not self.roadmap:
            self._load_roadmap()

        # Group phases by agent
        agent_workload = {}

        for phase in self.roadmap.get_all_phases():
            if phase.assigned_agent:
                agent = phase.assigned_agent
                if agent not in agent_workload:
                    agent_workload[agent] = WorkloadEntry(agent=agent)

                entry = agent_workload[agent]
                entry.phases_assigned.append(phase.id)

                completed, total = phase.tasks_completed()
                entry.tasks_total += total
                entry.tasks_completed += completed

        # Calculate effort totals
        for agent, entry in agent_workload.items():
            effort_points = {"S": 1, "M": 2, "L": 3}
            total_effort = 0
            for phase_id in entry.phases_assigned:
                phase = self.roadmap.get_phase(phase_id)
                if phase:
                    total_effort += effort_points.get(phase.effort.value, 1)

            if total_effort <= 2:
                entry.effort_total = "Light"
            elif total_effort <= 4:
                entry.effort_total = "Moderate"
            else:
                entry.effort_total = "Heavy"

        return list(agent_workload.values())

    def estimate_timeline(self, velocity: VelocityMetrics = None) -> dict:
        """
        Estimate completion timeline based on velocity and remaining work.

        Args:
            velocity: Optional pre-calculated velocity metrics

        Returns:
            Dictionary with timeline estimates
        """
        if not self.roadmap:
            self._load_roadmap()

        if velocity is None:
            velocity = self.calculate_velocity()

        # Count remaining work
        remaining_phases = []
        remaining_effort = {"S": 0, "M": 0}

        for phase in self.roadmap.get_all_phases():
            if phase.status != PhaseStatus.COMPLETE:
                remaining_phases.append(phase.id)
                remaining_effort[phase.effort.value] = remaining_effort.get(phase.effort.value, 0) + 1

        total_remaining = len(remaining_phases)

        # Effort weights (M = 2x S)
        weighted_remaining = remaining_effort.get("S", 0) + (remaining_effort.get("M", 0) * 2)

        # Calculate estimates
        estimates = {
            "remaining_phases": total_remaining,
            "remaining_effort": remaining_effort,
            "weighted_effort_units": weighted_remaining,
            "velocity_phases_per_day": velocity.phases_per_day,
            "estimated_days_remaining": 0,
            "estimated_completion_date": None,
            "confidence": "Low",
            "assumptions": []
        }

        if velocity.phases_per_day > 0:
            # Adjust for effort weighting
            adjusted_velocity = velocity.phases_per_day
            if velocity.effort_distribution:
                # Calculate weighted average from historical data
                historical_weighted = (
                    velocity.effort_distribution.get("S", 0) +
                    velocity.effort_distribution.get("M", 0) * 2
                )
                if velocity.total_completed > 0:
                    adjusted_velocity = historical_weighted / velocity.total_days_tracked if velocity.total_days_tracked > 0 else 0

            if adjusted_velocity > 0:
                days_remaining = weighted_remaining / adjusted_velocity
                estimates["estimated_days_remaining"] = round(days_remaining, 1)

                completion_date = datetime.now() + timedelta(days=days_remaining)
                estimates["estimated_completion_date"] = completion_date.strftime("%Y-%m-%d")

                # Confidence based on data points
                if velocity.total_completed >= 10:
                    estimates["confidence"] = "High"
                elif velocity.total_completed >= 5:
                    estimates["confidence"] = "Medium"
                else:
                    estimates["confidence"] = "Low"

        estimates["assumptions"] = [
            "Velocity remains consistent with historical average",
            "No new blocking issues arise",
            f"Current velocity: {velocity.phases_per_day:.2f} phases/day" if velocity.phases_per_day > 0 else "Insufficient data for velocity",
            f"Based on {velocity.total_completed} completed phases" if velocity.total_completed > 0 else "No completed phases yet"
        ]

        return estimates

    def generate_burndown_data(self) -> dict:
        """
        Generate data for burndown chart visualization.

        Returns:
            Dictionary with dates and remaining work counts
        """
        if not self.roadmap:
            self._load_roadmap()
        if not self.archive:
            self._load_archive()

        # Calculate total scope
        total_phases = len(self.roadmap.get_all_phases())
        for phases in self.archive.entries.values():
            total_phases += len(phases)

        # Build burndown data points
        data_points = []

        # Sort archive dates
        dates = sorted(self.archive.entries.keys())

        remaining = total_phases
        for date in dates:
            completed_on_date = len(self.archive.entries[date])
            remaining -= completed_on_date
            data_points.append({
                "date": date,
                "remaining": remaining,
                "completed": total_phases - remaining
            })

        # Add today's remaining if not in archive
        today = datetime.now().strftime("%Y-%m-%d")
        if not dates or dates[-1] != today:
            current_remaining = len([p for p in self.roadmap.get_all_phases()
                                    if p.status != PhaseStatus.COMPLETE])
            data_points.append({
                "date": today,
                "remaining": current_remaining,
                "completed": total_phases - current_remaining
            })

        return {
            "total_scope": total_phases,
            "data_points": data_points,
            "current_remaining": len([p for p in self.roadmap.get_all_phases()
                                     if p.status != PhaseStatus.COMPLETE])
        }

    # =========================================================================
    # FILE I/O
    # =========================================================================

    def _write_roadmap(self):
        """Write roadmap to file."""
        roadmap_path = self.plans_dir / "roadmap.md"
        roadmap_path.write_text(self.roadmap.to_markdown())

    def _load_roadmap(self):
        """Load roadmap from file."""
        roadmap_path = self.plans_dir / "roadmap.md"
        if roadmap_path.exists():
            content = roadmap_path.read_text()
            self.roadmap = self._parse_roadmap(content)
        else:
            self.roadmap = Roadmap(feature_name="Unknown")

    def _parse_roadmap(self, content: str) -> Roadmap:
        """Parse roadmap markdown into Roadmap object."""
        # Simplified parser - in production would be more robust
        roadmap = Roadmap(feature_name="Parsed Roadmap")
        # For now, return empty roadmap if parsing needed
        # Full parsing would require regex patterns for the markdown format
        return roadmap

    def _write_archive(self):
        """Write archive to file."""
        archive_path = self.plans_dir / "completed" / "roadmap-archive.md"
        archive_path.write_text(self.archive.to_markdown())

    def _load_archive(self):
        """Load archive from file."""
        archive_path = self.plans_dir / "completed" / "roadmap-archive.md"
        if archive_path.exists():
            content = archive_path.read_text()
            self.archive = self._parse_archive(content)
        else:
            self.archive = Archive()

    def _parse_archive(self, content: str) -> Archive:
        """Parse archive markdown into Archive object."""
        # Simplified - return empty archive
        return Archive()

    def _slugify(self, text: str) -> str:
        """Convert text to slug for filenames."""
        return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')


# =============================================================================
# REPORT GENERATOR
# =============================================================================

class PMReportGenerator:
    """Generate various reports from the Project Manager."""

    @staticmethod
    def status_report(pm: ProjectManagerAgent) -> str:
        """Generate a status report."""
        status = pm.get_status()

        lines = [
            "# Project Status Report",
            f"**Feature:** {status['feature']}",
            f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "",
            "## Progress Summary",
            f"- **Total Phases:** {status['total_phases']}",
            f"- **Completed:** {status['completed']}",
            f"- **In Progress:** {status['in_progress']}",
            f"- **Not Started:** {status['not_started']}",
            f"- **Blocked:** {status['blocked']}",
            ""
        ]

        if status['current_work']:
            lines.append("## Current Work")
            for work in status['current_work']:
                lines.append(f"- **Phase {work['phase']}:** {work['goal']}")
                lines.append(f"  - Agent: @{work['agent']}")
                lines.append(f"  - Progress: {work['progress']}")
            lines.append("")

        if status['ready_to_start']:
            lines.append("## Ready to Start")
            for ready in status['ready_to_start']:
                lines.append(f"- **Phase {ready['phase']}:** {ready['goal']}")
            lines.append("")

        return "\n".join(lines)

    @staticmethod
    def dispatch_context(context: dict) -> str:
        """Generate dispatch context message for an agent."""
        lines = [
            f"# Dispatch: Phase {context['phase_id']}",
            "",
            f"**Agent:** @{context['agent']}",
            f"**Dispatched:** {context['dispatched_at']}",
            "",
            f"## Goal",
            context['goal'],
            "",
            "## Tasks",
            *[f"- [ ] {task}" for task in context['tasks']],
            "",
            f"## Effort",
            context['effort'],
            "",
            f"## Definition of Done",
            context['done_when'],
            ""
        ]

        if context['depends_on']:
            lines.extend([
                "## Dependencies (Completed)",
                *[f"- Phase {d}" for d in context['depends_on']],
                ""
            ])

        if context['plan_link']:
            lines.extend([
                "## Detailed Plan",
                f"See: [{context['plan_link']}]({context['plan_link']})",
                ""
            ])

        return "\n".join(lines)

    @staticmethod
    def velocity_report(pm: ProjectManagerAgent) -> str:
        """Generate a velocity metrics report."""
        velocity = pm.calculate_velocity()

        lines = [
            "# Velocity Report",
            f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "",
            "## Summary Metrics",
            "",
            "| Metric | Value |",
            "|--------|-------|",
            f"| Total Completed | {velocity.total_completed} phases |",
            f"| Days Tracked | {velocity.total_days_tracked} |",
            f"| Velocity | {velocity.phases_per_day:.2f} phases/day |",
            f"| Task Throughput | {velocity.tasks_per_day:.2f} tasks/day |",
            f"| Avg Phase Duration | {velocity.avg_phase_duration_days:.1f} days |",
            ""
        ]

        # Effort distribution
        if velocity.effort_distribution:
            lines.extend([
                "## Effort Distribution",
                "",
                "| Effort Size | Count |",
                "|-------------|-------|"
            ])
            for effort, count in velocity.effort_distribution.items():
                lines.append(f"| {effort} | {count} |")
            lines.append("")

        # Daily completions chart (ASCII)
        if velocity.daily_completions:
            lines.extend([
                "## Daily Completions",
                "",
                "```"
            ])
            max_count = max(velocity.daily_completions.values()) if velocity.daily_completions else 1
            for date in sorted(velocity.daily_completions.keys()):
                count = velocity.daily_completions[date]
                bar = "█" * int((count / max_count) * 20)
                lines.append(f"{date} | {bar} {count}")
            lines.extend(["```", ""])

        return "\n".join(lines)

    @staticmethod
    def workload_report(pm: ProjectManagerAgent) -> str:
        """Generate a workload distribution report."""
        workload = pm.get_workload_distribution()

        lines = [
            "# Workload Distribution Report",
            f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            ""
        ]

        if not workload:
            lines.append("No agents currently assigned to phases.")
            return "\n".join(lines)

        lines.extend([
            "## Agent Workload Summary",
            "",
            "| Agent | Phases | Tasks | Progress | Load |",
            "|-------|--------|-------|----------|------|"
        ])

        for entry in workload:
            progress = f"{entry.tasks_completed}/{entry.tasks_total}"
            phases_str = ", ".join(entry.phases_assigned)
            lines.append(f"| @{entry.agent} | {phases_str} | {entry.tasks_total} | {progress} | {entry.effort_total} |")

        lines.append("")

        # Workload visualization
        lines.extend([
            "## Load Visualization",
            "",
            "```"
        ])
        for entry in workload:
            load_indicator = {
                "Light": "▓░░░░",
                "Moderate": "▓▓▓░░",
                "Heavy": "▓▓▓▓▓"
            }.get(entry.effort_total, "░░░░░")
            lines.append(f"@{entry.agent:15} [{load_indicator}] {entry.effort_total}")
        lines.extend(["```", ""])

        return "\n".join(lines)

    @staticmethod
    def timeline_report(pm: ProjectManagerAgent) -> str:
        """Generate a timeline estimation report."""
        estimates = pm.estimate_timeline()

        lines = [
            "# Timeline Estimation Report",
            f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "",
            "## Current Status",
            "",
            f"- **Remaining Phases:** {estimates['remaining_phases']}",
            f"- **Weighted Effort Units:** {estimates['weighted_effort_units']}",
            ""
        ]

        # Remaining effort breakdown
        if estimates['remaining_effort']:
            lines.extend([
                "### Remaining Effort Breakdown",
                "",
                "| Size | Count |",
                "|------|-------|"
            ])
            for size, count in estimates['remaining_effort'].items():
                if count > 0:
                    lines.append(f"| {size} | {count} |")
            lines.append("")

        # Projection
        lines.extend([
            "## Projection",
            "",
            f"- **Velocity:** {estimates['velocity_phases_per_day']:.2f} phases/day",
            f"- **Estimated Days Remaining:** {estimates['estimated_days_remaining']}",
            f"- **Estimated Completion:** {estimates['estimated_completion_date'] or 'Unable to estimate'}",
            f"- **Confidence Level:** {estimates['confidence']}",
            ""
        ])

        # Assumptions
        lines.extend([
            "## Assumptions",
            "",
            *[f"- {a}" for a in estimates['assumptions']],
            ""
        ])

        # Burndown preview
        burndown = pm.generate_burndown_data()
        if burndown['data_points']:
            lines.extend([
                "## Burndown Preview",
                "",
                "```",
                f"Total Scope: {burndown['total_scope']} phases",
                f"Current Remaining: {burndown['current_remaining']} phases",
                "",
                "Date       | Remaining",
                "-----------|----------"
            ])
            for point in burndown['data_points'][-10:]:  # Last 10 points
                lines.append(f"{point['date']} | {'█' * point['remaining']} {point['remaining']}")
            lines.extend(["```", ""])

        return "\n".join(lines)


# =============================================================================
# CLI INTERFACE
# =============================================================================

def create_sample_feature() -> FeatureSpec:
    """Create a sample feature for demonstration."""
    return FeatureSpec(
        name="User Authentication System",
        description="Implement a complete user authentication system with login, registration, password reset, and session management. Includes both API endpoints and UI components.",
        affected_systems=[
            "Backend API service",
            "Frontend web application",
            "Database (users table)",
            "Email service"
        ],
        requirements=[
            "Existing database infrastructure",
            "SMTP service for emails"
        ],
        external_services=[
            "Email provider (SendGrid/SES)",
            "Optional: OAuth providers (Google, GitHub)"
        ],
        libraries=[
            "bcrypt for password hashing",
            "JWT library for tokens",
            "Form validation library"
        ],
        assumptions=[
            "PostgreSQL database already provisioned",
            "Basic application structure exists",
            "CI/CD pipeline is operational"
        ],
        risks=[
            "Security vulnerabilities: Conduct security review before launch",
            "OAuth complexity: Start with email/password, add OAuth in follow-up",
            "Session management: Use established library, don't roll our own"
        ],
        stakeholders=[
            "Security Team: Review authentication implementation",
            "UX Team: Validate login/registration flows"
        ]
    )


def interactive_mode():
    """Interactive mode for creating feature specs."""
    print("\n" + "="*60)
    print("PROJECT MANAGER AGENT - Feature Specification")
    print("="*60 + "\n")

    name = input("Feature Name: ").strip()
    description = input("Description: ").strip()

    print("\nAffected Systems (comma-separated):")
    systems = [s.strip() for s in input("> ").split(",") if s.strip()]

    print("\nRequired Libraries (comma-separated):")
    libs = [l.strip() for l in input("> ").split(",") if l.strip()]

    print("\nAssumptions (comma-separated):")
    assumptions = [a.strip() for a in input("> ").split(",") if a.strip()]

    return FeatureSpec(
        name=name or "New Feature",
        description=description or "Feature description",
        affected_systems=systems,
        libraries=libs,
        assumptions=assumptions
    )


def main():
    """Main entry point."""
    import sys

    print("\n" + "="*60)
    print("       PROJECT MANAGER AGENT")
    print("       Planning & Coordination System")
    print("="*60)

    pm = ProjectManagerAgent()

    if len(sys.argv) > 1:
        command = sys.argv[1]

        if command == "--demo":
            print("\nRunning demo planning with sample feature...")
            feature = create_sample_feature()
            plan = pm.plan_feature(feature)
            print("\n" + plan)
            print(f"\nRoadmap saved to: {pm.plans_dir}/roadmap.md")

        elif command == "--interactive":
            feature = interactive_mode()
            plan = pm.plan_feature(feature)
            print("\n" + plan)

        elif command == "--status":
            report = PMReportGenerator.status_report(pm)
            print("\n" + report)

        elif command == "--dispatch" and len(sys.argv) > 3:
            phase_id = sys.argv[2]
            agent = sys.argv[3]
            ctx = pm.dispatch_phase(phase_id, agent)
            print("\n" + PMReportGenerator.dispatch_context(ctx))

        elif command == "--complete" and len(sys.argv) > 2:
            phase_id = sys.argv[2]
            notes = sys.argv[3] if len(sys.argv) > 3 else ""
            result = pm.complete_phase(phase_id, notes)
            print(f"\nPhase {phase_id} archived.")
            if result['unblocked']:
                print(f"Unblocked phases: {', '.join(result['unblocked'])}")

        elif command == "--graph":
            # Dependency graph
            graph_format = sys.argv[2] if len(sys.argv) > 2 else "ascii"
            graph = pm.generate_dependency_graph(format=graph_format)
            print("\n" + graph)

        elif command == "--velocity":
            report = PMReportGenerator.velocity_report(pm)
            print("\n" + report)

        elif command == "--workload":
            report = PMReportGenerator.workload_report(pm)
            print("\n" + report)

        elif command == "--timeline":
            report = PMReportGenerator.timeline_report(pm)
            print("\n" + report)

        elif command == "--help":
            print("""
Usage: python project_manager_agent.py [command] [args]

Commands:
    --demo                      Run planning demo with sample feature
    --interactive               Create plan interactively
    --status                    Show current project status
    --dispatch <phase> <agent>  Dispatch phase to agent
    --complete <phase> [notes]  Mark phase as complete
    --graph [ascii|mermaid]     Show dependency graph visualization
    --velocity                  Show velocity metrics report
    --workload                  Show workload distribution across agents
    --timeline                  Show timeline estimation with projections
    --help                      Show this help

Examples:
    python project_manager_agent.py --demo
    python project_manager_agent.py --dispatch 1.1 code-agent
    python project_manager_agent.py --complete 1.1 "All tests passing"
    python project_manager_agent.py --graph mermaid
    python project_manager_agent.py --velocity
    python project_manager_agent.py --timeline
            """)
        else:
            print(f"Unknown command: {command}")
            print("Use --help for usage information")
    else:
        print("\nRunning demo (use --help for options)...")
        feature = create_sample_feature()
        plan = pm.plan_feature(feature)
        print("\n" + plan)


if __name__ == "__main__":
    main()
