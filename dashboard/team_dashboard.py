"""
Real-time Team Dashboard
Owner: Betty (Project Manager Agent)

Live dashboard showing all agent statuses, current tasks, blockers, and progress.
Provides at-a-glance visibility into team health and progress.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
import threading
import time


class AgentState(Enum):
    """Agent activity states."""
    IDLE = "idle"
    WORKING = "working"
    BLOCKED = "blocked"
    OFFLINE = "offline"
    BREAK = "break"


class BlockerSeverity(Enum):
    """Severity of blockers."""
    CRITICAL = "critical"  # Completely blocked
    HIGH = "high"          # Significantly impacted
    MEDIUM = "medium"      # Slowed down
    LOW = "low"            # Minor inconvenience


@dataclass
class AgentStatusData:
    """Status data for a single agent."""
    agent_id: str
    agent_name: str
    role: str
    state: AgentState = AgentState.IDLE
    current_task: Optional[str] = None
    current_phase: Optional[str] = None
    tasks_completed_today: int = 0
    tasks_in_progress: int = 0
    last_activity: datetime = field(default_factory=datetime.now)
    utilization_percent: float = 0.0
    mood: str = "neutral"  # happy, neutral, stressed

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "role": self.role,
            "state": self.state.value,
            "current_task": self.current_task,
            "current_phase": self.current_phase,
            "tasks_completed_today": self.tasks_completed_today,
            "tasks_in_progress": self.tasks_in_progress,
            "last_activity": self.last_activity.isoformat(),
            "utilization_percent": round(self.utilization_percent, 1),
        }


@dataclass
class TaskProgressData:
    """Progress data for a task."""
    task_id: str
    title: str
    phase_id: str
    assigned_agent: str
    status: str  # not_started, in_progress, completed, blocked
    progress_percent: float = 0.0
    started_at: Optional[datetime] = None
    estimated_completion: Optional[datetime] = None
    subtasks_total: int = 0
    subtasks_completed: int = 0
    blockers: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "title": self.title,
            "phase_id": self.phase_id,
            "assigned_agent": self.assigned_agent,
            "status": self.status,
            "progress_percent": round(self.progress_percent, 1),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "subtasks": f"{self.subtasks_completed}/{self.subtasks_total}",
            "has_blockers": len(self.blockers) > 0,
        }


@dataclass
class BlockerData:
    """Data about a blocker."""
    blocker_id: str
    title: str
    description: str
    severity: BlockerSeverity
    affected_agents: List[str]
    affected_tasks: List[str]
    created_at: datetime = field(default_factory=datetime.now)
    reported_by: str = ""
    assigned_to: Optional[str] = None
    status: str = "open"  # open, investigating, resolved
    resolution: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "blocker_id": self.blocker_id,
            "title": self.title,
            "severity": self.severity.value,
            "affected_agents": self.affected_agents,
            "affected_tasks": self.affected_tasks,
            "created_at": self.created_at.isoformat(),
            "status": self.status,
            "age_hours": round((datetime.now() - self.created_at).total_seconds() / 3600, 1),
        }


@dataclass
class WorkloadData:
    """Workload distribution data."""
    agent_id: str
    agent_name: str
    tasks_assigned: int = 0
    tasks_completed: int = 0
    effort_points: float = 0.0  # Weighted effort
    workload_status: str = "balanced"  # light, balanced, heavy, overloaded

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "tasks_assigned": self.tasks_assigned,
            "tasks_completed": self.tasks_completed,
            "completion_rate": f"{(self.tasks_completed / self.tasks_assigned * 100):.0f}%" if self.tasks_assigned > 0 else "N/A",
            "workload_status": self.workload_status,
        }


@dataclass
class DashboardMetrics:
    """Aggregate dashboard metrics."""
    total_agents: int = 0
    agents_working: int = 0
    agents_idle: int = 0
    agents_blocked: int = 0
    total_tasks: int = 0
    tasks_completed: int = 0
    tasks_in_progress: int = 0
    tasks_blocked: int = 0
    open_blockers: int = 0
    critical_blockers: int = 0
    overall_progress: float = 0.0
    team_velocity: float = 0.0  # Tasks per day
    estimated_completion: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agents": {
                "total": self.total_agents,
                "working": self.agents_working,
                "idle": self.agents_idle,
                "blocked": self.agents_blocked,
            },
            "tasks": {
                "total": self.total_tasks,
                "completed": self.tasks_completed,
                "in_progress": self.tasks_in_progress,
                "blocked": self.tasks_blocked,
            },
            "blockers": {
                "open": self.open_blockers,
                "critical": self.critical_blockers,
            },
            "progress": {
                "overall_percent": round(self.overall_progress, 1),
                "velocity": round(self.team_velocity, 2),
                "estimated_completion": self.estimated_completion,
            },
        }


class DashboardDataAggregator:
    """
    Aggregates data from various sources for the dashboard.
    """

    def __init__(self):
        self._agent_status: Dict[str, AgentStatusData] = {}
        self._tasks: Dict[str, TaskProgressData] = {}
        self._blockers: Dict[str, BlockerData] = {}
        self._workload: Dict[str, WorkloadData] = {}
        self._history: List[Dict[str, Any]] = []  # Historical snapshots
        self._lock = threading.RLock()

    def update_agent_status(self, status: AgentStatusData):
        """Update agent status."""
        with self._lock:
            self._agent_status[status.agent_id] = status

    def update_task(self, task: TaskProgressData):
        """Update task progress."""
        with self._lock:
            self._tasks[task.task_id] = task

    def add_blocker(self, blocker: BlockerData):
        """Add a blocker."""
        with self._lock:
            self._blockers[blocker.blocker_id] = blocker

    def resolve_blocker(self, blocker_id: str, resolution: str = ""):
        """Resolve a blocker."""
        with self._lock:
            if blocker_id in self._blockers:
                self._blockers[blocker_id].status = "resolved"
                self._blockers[blocker_id].resolution = resolution

    def update_workload(self, workload: WorkloadData):
        """Update workload data."""
        with self._lock:
            self._workload[workload.agent_id] = workload

    def get_metrics(self) -> DashboardMetrics:
        """Calculate aggregate metrics."""
        with self._lock:
            metrics = DashboardMetrics()

            # Agent metrics
            agents = list(self._agent_status.values())
            metrics.total_agents = len(agents)
            metrics.agents_working = sum(1 for a in agents if a.state == AgentState.WORKING)
            metrics.agents_idle = sum(1 for a in agents if a.state == AgentState.IDLE)
            metrics.agents_blocked = sum(1 for a in agents if a.state == AgentState.BLOCKED)

            # Task metrics
            tasks = list(self._tasks.values())
            metrics.total_tasks = len(tasks)
            metrics.tasks_completed = sum(1 for t in tasks if t.status == "completed")
            metrics.tasks_in_progress = sum(1 for t in tasks if t.status == "in_progress")
            metrics.tasks_blocked = sum(1 for t in tasks if t.status == "blocked")

            # Blocker metrics
            blockers = [b for b in self._blockers.values() if b.status == "open"]
            metrics.open_blockers = len(blockers)
            metrics.critical_blockers = sum(1 for b in blockers if b.severity == BlockerSeverity.CRITICAL)

            # Overall progress
            if metrics.total_tasks > 0:
                metrics.overall_progress = (metrics.tasks_completed / metrics.total_tasks) * 100

            return metrics

    def take_snapshot(self):
        """Take a snapshot of current state for history."""
        with self._lock:
            snapshot = {
                "timestamp": datetime.now().isoformat(),
                "metrics": self.get_metrics().to_dict(),
                "agents": len(self._agent_status),
                "tasks": len(self._tasks),
            }
            self._history.append(snapshot)

            # Keep last 100 snapshots
            if len(self._history) > 100:
                self._history = self._history[-100:]


class TeamDashboard:
    """
    Real-time team dashboard.

    Usage:
        dashboard = TeamDashboard()

        # Update agent status
        dashboard.update_agent("dev-coder", state=AgentState.WORKING, task="Implement feature X")

        # Get dashboard data
        data = dashboard.get_dashboard_data()
        print(dashboard.render_text())
    """

    def __init__(self):
        self._aggregator = DashboardDataAggregator()
        self._update_callbacks: List[Callable[[Dict[str, Any]], None]] = []
        self._lock = threading.RLock()

    def update_agent(
        self,
        agent_id: str,
        agent_name: str = "",
        role: str = "",
        state: AgentState = None,
        task: Optional[str] = None,
        phase: Optional[str] = None,
    ):
        """Update agent status."""
        with self._lock:
            # Get existing or create new
            existing = self._aggregator._agent_status.get(agent_id)
            if existing:
                if state:
                    existing.state = state
                if task is not None:
                    existing.current_task = task
                if phase is not None:
                    existing.current_phase = phase
                existing.last_activity = datetime.now()
            else:
                status = AgentStatusData(
                    agent_id=agent_id,
                    agent_name=agent_name or agent_id,
                    role=role,
                    state=state or AgentState.IDLE,
                    current_task=task,
                    current_phase=phase,
                )
                self._aggregator.update_agent_status(status)

            self._notify_update()

    def update_task(
        self,
        task_id: str,
        title: str,
        phase_id: str,
        assigned_agent: str,
        status: str = "not_started",
        progress: float = 0.0,
        subtasks_total: int = 0,
        subtasks_completed: int = 0,
    ):
        """Update task progress."""
        task = TaskProgressData(
            task_id=task_id,
            title=title,
            phase_id=phase_id,
            assigned_agent=assigned_agent,
            status=status,
            progress_percent=progress,
            subtasks_total=subtasks_total,
            subtasks_completed=subtasks_completed,
            started_at=datetime.now() if status == "in_progress" else None,
        )
        self._aggregator.update_task(task)
        self._notify_update()

    def report_blocker(
        self,
        title: str,
        description: str,
        severity: BlockerSeverity,
        affected_agents: List[str],
        affected_tasks: List[str] = None,
        reported_by: str = "",
    ) -> str:
        """Report a new blocker."""
        blocker_id = f"BLK-{int(time.time())}"
        blocker = BlockerData(
            blocker_id=blocker_id,
            title=title,
            description=description,
            severity=severity,
            affected_agents=affected_agents,
            affected_tasks=affected_tasks or [],
            reported_by=reported_by,
        )
        self._aggregator.add_blocker(blocker)
        self._notify_update()
        return blocker_id

    def resolve_blocker(self, blocker_id: str, resolution: str = ""):
        """Resolve a blocker."""
        self._aggregator.resolve_blocker(blocker_id, resolution)
        self._notify_update()

    def on_update(self, callback: Callable[[Dict[str, Any]], None]):
        """Register callback for dashboard updates."""
        self._update_callbacks.append(callback)

    def _notify_update(self):
        """Notify all update callbacks."""
        data = self.get_dashboard_data()
        for callback in self._update_callbacks:
            try:
                callback(data)
            except Exception:
                pass

    def get_dashboard_data(self) -> Dict[str, Any]:
        """Get complete dashboard data."""
        with self._lock:
            metrics = self._aggregator.get_metrics()

            return {
                "timestamp": datetime.now().isoformat(),
                "metrics": metrics.to_dict(),
                "agents": [a.to_dict() for a in self._aggregator._agent_status.values()],
                "tasks": [t.to_dict() for t in self._aggregator._tasks.values()],
                "blockers": [
                    b.to_dict() for b in self._aggregator._blockers.values()
                    if b.status == "open"
                ],
                "workload": [w.to_dict() for w in self._aggregator._workload.values()],
            }

    def get_agent_summary(self) -> List[Dict[str, Any]]:
        """Get summary of all agents."""
        return [a.to_dict() for a in self._aggregator._agent_status.values()]

    def get_blockers(self, include_resolved: bool = False) -> List[Dict[str, Any]]:
        """Get all blockers."""
        blockers = self._aggregator._blockers.values()
        if not include_resolved:
            blockers = [b for b in blockers if b.status == "open"]
        return [b.to_dict() for b in blockers]

    def render_text(self) -> str:
        """Render dashboard as text."""
        data = self.get_dashboard_data()
        metrics = data["metrics"]

        lines = [
            "=" * 60,
            "                    TEAM DASHBOARD",
            f"              {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "=" * 60,
            "",
            "TEAM STATUS",
            "-" * 40,
            f"  Total Agents:    {metrics['agents']['total']}",
            f"  Working:         {metrics['agents']['working']} {'[OK]' if metrics['agents']['working'] > 0 else '[!]'}",
            f"  Idle:            {metrics['agents']['idle']}",
            f"  Blocked:         {metrics['agents']['blocked']} {'[!!]' if metrics['agents']['blocked'] > 0 else ''}",
            "",
            "TASK PROGRESS",
            "-" * 40,
            f"  Total Tasks:     {metrics['tasks']['total']}",
            f"  Completed:       {metrics['tasks']['completed']}",
            f"  In Progress:     {metrics['tasks']['in_progress']}",
            f"  Blocked:         {metrics['tasks']['blocked']} {'[!!]' if metrics['tasks']['blocked'] > 0 else ''}",
            f"  Progress:        {metrics['progress']['overall_percent']:.1f}%",
            "",
        ]

        # Progress bar
        progress = int(metrics['progress']['overall_percent'] / 5)
        bar = "█" * progress + "░" * (20 - progress)
        lines.append(f"  [{bar}] {metrics['progress']['overall_percent']:.1f}%")
        lines.append("")

        # Blockers
        if metrics['blockers']['open'] > 0:
            lines.extend([
                "BLOCKERS",
                "-" * 40,
                f"  Open:      {metrics['blockers']['open']}",
                f"  Critical:  {metrics['blockers']['critical']} {'[!!!]' if metrics['blockers']['critical'] > 0 else ''}",
            ])
            for blocker in data["blockers"][:3]:  # Show top 3
                lines.append(f"  - [{blocker['severity']}] {blocker['title']}")
            lines.append("")

        # Agent list
        lines.extend([
            "AGENTS",
            "-" * 40,
        ])

        state_icons = {
            "idle": "○",
            "working": "●",
            "blocked": "✗",
            "offline": "◌",
        }

        for agent in data["agents"]:
            icon = state_icons.get(agent["state"], "?")
            task_info = f" → {agent['current_task'][:30]}..." if agent["current_task"] else ""
            lines.append(f"  {icon} {agent['agent_name']:12} ({agent['role'][:15]}){task_info}")

        lines.extend([
            "",
            "=" * 60,
            "Legend: ● Working  ○ Idle  ✗ Blocked  ◌ Offline",
            "=" * 60,
        ])

        return "\n".join(lines)

    def render_markdown(self) -> str:
        """Render dashboard as markdown."""
        data = self.get_dashboard_data()
        metrics = data["metrics"]

        lines = [
            "# Team Dashboard",
            f"*Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*",
            "",
            "## Overview",
            "",
            "| Metric | Value |",
            "|--------|-------|",
            f"| Overall Progress | {metrics['progress']['overall_percent']:.1f}% |",
            f"| Agents Working | {metrics['agents']['working']}/{metrics['agents']['total']} |",
            f"| Tasks Completed | {metrics['tasks']['completed']}/{metrics['tasks']['total']} |",
            f"| Open Blockers | {metrics['blockers']['open']} |",
            "",
        ]

        # Blockers section
        if metrics['blockers']['open'] > 0:
            lines.extend([
                "## Blockers",
                "",
            ])
            for blocker in data["blockers"]:
                severity_emoji = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}.get(blocker["severity"], "⚪")
                lines.append(f"- {severity_emoji} **{blocker['title']}** - Affecting: {', '.join(blocker['affected_agents'])}")
            lines.append("")

        # Agents section
        lines.extend([
            "## Team Status",
            "",
            "| Agent | Role | Status | Current Task |",
            "|-------|------|--------|--------------|",
        ])

        for agent in data["agents"]:
            status_emoji = {"working": "🟢", "idle": "⚪", "blocked": "🔴", "offline": "⚫"}.get(agent["state"], "❓")
            task = agent["current_task"][:30] + "..." if agent["current_task"] and len(agent["current_task"]) > 30 else (agent["current_task"] or "-")
            lines.append(f"| {agent['agent_name']} | {agent['role']} | {status_emoji} {agent['state']} | {task} |")

        lines.append("")

        return "\n".join(lines)


# Global dashboard instance
team_dashboard = TeamDashboard()
