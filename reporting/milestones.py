"""
Milestone Tracking

Defines milestone types, statuses, and tracking for
project lifecycle, workflow execution, business value, and agent collaboration.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from enum import Enum
from datetime import datetime
import uuid


class MilestoneType(Enum):
    """Types of milestones."""
    # Project Lifecycle
    PROJECT_INITIATION = "project_initiation"
    PROJECT_PLANNING = "project_planning"
    PROJECT_EXECUTION = "project_execution"
    PROJECT_MONITORING = "project_monitoring"
    PROJECT_COMPLETION = "project_completion"  # External Report Trigger
    PROJECT_CLOSED = "project_closed"

    # Workflow Execution
    WORKFLOW_QUEUED = "workflow_queued"
    WORKFLOW_STARTED = "workflow_started"
    WORKFLOW_CHECKPOINT = "workflow_checkpoint"
    WORKFLOW_REVIEW = "workflow_review"
    WORKFLOW_COMPLETED = "workflow_completed"  # External Report Trigger
    WORKFLOW_FAILED = "workflow_failed"

    # Business Value
    DISCOVERY_COMPLETE = "discovery_complete"
    DESIGN_APPROVED = "design_approved"
    MVP_READY = "mvp_ready"
    FULL_DELIVERY = "full_delivery"  # External Report Trigger
    VALUE_REALIZED = "value_realized"

    # Agent Collaboration
    AGENT_HANDOFF = "agent_handoff"
    AGENT_ESCALATION = "agent_escalation"
    AGENT_CONSENSUS = "agent_consensus"
    INTEGRATION_COMPLETE = "integration_complete"  # External Report Trigger


class MilestoneStatus(Enum):
    """Milestone status."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    SKIPPED = "skipped"
    BLOCKED = "blocked"
    FAILED = "failed"


class MilestoneCategory(Enum):
    """Milestone categories."""
    PROJECT_LIFECYCLE = "project_lifecycle"
    WORKFLOW_EXECUTION = "workflow_execution"
    BUSINESS_VALUE = "business_value"
    AGENT_COLLABORATION = "agent_collaboration"


# Map milestone types to categories
MILESTONE_CATEGORIES = {
    MilestoneType.PROJECT_INITIATION: MilestoneCategory.PROJECT_LIFECYCLE,
    MilestoneType.PROJECT_PLANNING: MilestoneCategory.PROJECT_LIFECYCLE,
    MilestoneType.PROJECT_EXECUTION: MilestoneCategory.PROJECT_LIFECYCLE,
    MilestoneType.PROJECT_MONITORING: MilestoneCategory.PROJECT_LIFECYCLE,
    MilestoneType.PROJECT_COMPLETION: MilestoneCategory.PROJECT_LIFECYCLE,
    MilestoneType.PROJECT_CLOSED: MilestoneCategory.PROJECT_LIFECYCLE,
    MilestoneType.WORKFLOW_QUEUED: MilestoneCategory.WORKFLOW_EXECUTION,
    MilestoneType.WORKFLOW_STARTED: MilestoneCategory.WORKFLOW_EXECUTION,
    MilestoneType.WORKFLOW_CHECKPOINT: MilestoneCategory.WORKFLOW_EXECUTION,
    MilestoneType.WORKFLOW_REVIEW: MilestoneCategory.WORKFLOW_EXECUTION,
    MilestoneType.WORKFLOW_COMPLETED: MilestoneCategory.WORKFLOW_EXECUTION,
    MilestoneType.WORKFLOW_FAILED: MilestoneCategory.WORKFLOW_EXECUTION,
    MilestoneType.DISCOVERY_COMPLETE: MilestoneCategory.BUSINESS_VALUE,
    MilestoneType.DESIGN_APPROVED: MilestoneCategory.BUSINESS_VALUE,
    MilestoneType.MVP_READY: MilestoneCategory.BUSINESS_VALUE,
    MilestoneType.FULL_DELIVERY: MilestoneCategory.BUSINESS_VALUE,
    MilestoneType.VALUE_REALIZED: MilestoneCategory.BUSINESS_VALUE,
    MilestoneType.AGENT_HANDOFF: MilestoneCategory.AGENT_COLLABORATION,
    MilestoneType.AGENT_ESCALATION: MilestoneCategory.AGENT_COLLABORATION,
    MilestoneType.AGENT_CONSENSUS: MilestoneCategory.AGENT_COLLABORATION,
    MilestoneType.INTEGRATION_COMPLETE: MilestoneCategory.AGENT_COLLABORATION,
}

# Milestones that trigger external reports
EXTERNAL_REPORT_MILESTONES = {
    MilestoneType.PROJECT_COMPLETION,
    MilestoneType.WORKFLOW_COMPLETED,
    MilestoneType.FULL_DELIVERY,
    MilestoneType.INTEGRATION_COMPLETE,
}


@dataclass
class Milestone:
    """Base milestone definition."""
    id: str
    milestone_type: MilestoneType
    name: str
    description: str
    status: MilestoneStatus = MilestoneStatus.PENDING
    target_date: Optional[datetime] = None
    actual_date: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)
    parent_id: Optional[str] = None  # For hierarchical milestones
    dependencies: List[str] = field(default_factory=list)  # IDs of dependent milestones

    @property
    def category(self) -> MilestoneCategory:
        """Get milestone category."""
        return MILESTONE_CATEGORIES[self.milestone_type]

    @property
    def triggers_external_report(self) -> bool:
        """Check if this milestone triggers an external report."""
        return self.milestone_type in EXTERNAL_REPORT_MILESTONES

    @property
    def is_overdue(self) -> bool:
        """Check if milestone is overdue."""
        if self.target_date and self.status not in (
            MilestoneStatus.COMPLETED,
            MilestoneStatus.SKIPPED
        ):
            return datetime.now() > self.target_date
        return False

    @property
    def duration_days(self) -> Optional[float]:
        """Get duration in days if completed."""
        if self.actual_date:
            return (self.actual_date - self.created_at).total_seconds() / 86400
        return None

    def complete(self) -> None:
        """Mark milestone as completed."""
        self.status = MilestoneStatus.COMPLETED
        self.actual_date = datetime.now()
        self.updated_at = datetime.now()

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "milestone_type": self.milestone_type.value,
            "category": self.category.value,
            "name": self.name,
            "description": self.description,
            "status": self.status.value,
            "target_date": self.target_date.isoformat() if self.target_date else None,
            "actual_date": self.actual_date.isoformat() if self.actual_date else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "is_overdue": self.is_overdue,
            "triggers_external_report": self.triggers_external_report,
            "duration_days": self.duration_days,
            "metadata": self.metadata,
        }


@dataclass
class ProjectMilestone(Milestone):
    """Project lifecycle milestone with additional context."""
    project_id: str = ""
    project_name: str = ""
    stakeholders: List[str] = field(default_factory=list)
    deliverables: List[Dict[str, Any]] = field(default_factory=list)
    budget_planned: float = 0.0
    budget_actual: float = 0.0
    team_members: List[str] = field(default_factory=list)
    sign_off_records: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary with project details."""
        base = super().to_dict()
        base.update({
            "project_id": self.project_id,
            "project_name": self.project_name,
            "stakeholders": self.stakeholders,
            "deliverables": self.deliverables,
            "budget_planned": self.budget_planned,
            "budget_actual": self.budget_actual,
            "budget_variance": self.budget_actual - self.budget_planned,
            "team_members": self.team_members,
            "sign_off_records": self.sign_off_records,
        })
        return base


@dataclass
class WorkflowMilestone(Milestone):
    """Workflow execution milestone with task details."""
    workflow_id: str = ""
    workflow_name: str = ""
    workflow_type: str = ""
    tasks: List[Dict[str, Any]] = field(default_factory=list)
    agents_involved: List[str] = field(default_factory=list)
    input_artifacts: List[str] = field(default_factory=list)
    output_artifacts: List[str] = field(default_factory=list)
    error_count: int = 0
    retry_count: int = 0
    sla_target_hours: Optional[float] = None
    sla_actual_hours: Optional[float] = None

    @property
    def sla_met(self) -> Optional[bool]:
        """Check if SLA was met."""
        if self.sla_target_hours and self.sla_actual_hours:
            return self.sla_actual_hours <= self.sla_target_hours
        return None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary with workflow details."""
        base = super().to_dict()
        base.update({
            "workflow_id": self.workflow_id,
            "workflow_name": self.workflow_name,
            "workflow_type": self.workflow_type,
            "task_count": len(self.tasks),
            "tasks": self.tasks,
            "agents_involved": self.agents_involved,
            "input_artifacts": self.input_artifacts,
            "output_artifacts": self.output_artifacts,
            "error_count": self.error_count,
            "retry_count": self.retry_count,
            "sla_target_hours": self.sla_target_hours,
            "sla_actual_hours": self.sla_actual_hours,
            "sla_met": self.sla_met,
        })
        return base


@dataclass
class BusinessValueMilestone(Milestone):
    """Business value milestone with outcome metrics."""
    business_objective: str = ""
    solution_components: List[str] = field(default_factory=list)
    acceptance_criteria: List[Dict[str, Any]] = field(default_factory=list)
    roi_projected: Optional[float] = None
    roi_actual: Optional[float] = None
    efficiency_gains: Dict[str, float] = field(default_factory=dict)
    stakeholder_feedback: List[Dict[str, Any]] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)

    @property
    def all_criteria_met(self) -> bool:
        """Check if all acceptance criteria are met."""
        if not self.acceptance_criteria:
            return True
        return all(c.get("met", False) for c in self.acceptance_criteria)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary with business value details."""
        base = super().to_dict()
        base.update({
            "business_objective": self.business_objective,
            "solution_components": self.solution_components,
            "acceptance_criteria": self.acceptance_criteria,
            "all_criteria_met": self.all_criteria_met,
            "roi_projected": self.roi_projected,
            "roi_actual": self.roi_actual,
            "efficiency_gains": self.efficiency_gains,
            "stakeholder_feedback": self.stakeholder_feedback,
            "recommendations": self.recommendations,
        })
        return base


@dataclass
class IntegrationMilestone(Milestone):
    """Agent collaboration/integration milestone."""
    source_systems: List[str] = field(default_factory=list)
    target_systems: List[str] = field(default_factory=list)
    agents_involved: List[str] = field(default_factory=list)
    artifacts_integrated: List[Dict[str, Any]] = field(default_factory=list)
    validation_results: List[Dict[str, Any]] = field(default_factory=list)
    data_consistency_score: Optional[float] = None
    completeness_score: Optional[float] = None
    downstream_impacts: List[str] = field(default_factory=list)
    rollback_info: Optional[Dict[str, Any]] = None

    @property
    def validation_passed(self) -> bool:
        """Check if all validations passed."""
        if not self.validation_results:
            return True
        return all(v.get("passed", False) for v in self.validation_results)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary with integration details."""
        base = super().to_dict()
        base.update({
            "source_systems": self.source_systems,
            "target_systems": self.target_systems,
            "agents_involved": self.agents_involved,
            "artifacts_integrated": self.artifacts_integrated,
            "validation_results": self.validation_results,
            "validation_passed": self.validation_passed,
            "data_consistency_score": self.data_consistency_score,
            "completeness_score": self.completeness_score,
            "downstream_impacts": self.downstream_impacts,
            "rollback_info": self.rollback_info,
        })
        return base


class MilestoneTracker:
    """
    Track milestones across projects, workflows, and integrations.

    Manages milestone lifecycle and triggers external reports
    when key milestones are reached.
    """

    def __init__(self):
        self.milestones: Dict[str, Milestone] = {}
        self.listeners: List[Callable[[Milestone], None]] = []
        self.external_report_handlers: List[Callable[[Milestone], None]] = []

    def create_milestone(
        self,
        milestone_type: MilestoneType,
        name: str,
        description: str,
        **kwargs
    ) -> Milestone:
        """Create a new milestone."""
        milestone_id = f"MS-{uuid.uuid4().hex[:8]}"

        # Choose appropriate milestone class based on category
        category = MILESTONE_CATEGORIES[milestone_type]

        if category == MilestoneCategory.PROJECT_LIFECYCLE:
            milestone = ProjectMilestone(
                id=milestone_id,
                milestone_type=milestone_type,
                name=name,
                description=description,
                **kwargs
            )
        elif category == MilestoneCategory.WORKFLOW_EXECUTION:
            milestone = WorkflowMilestone(
                id=milestone_id,
                milestone_type=milestone_type,
                name=name,
                description=description,
                **kwargs
            )
        elif category == MilestoneCategory.BUSINESS_VALUE:
            milestone = BusinessValueMilestone(
                id=milestone_id,
                milestone_type=milestone_type,
                name=name,
                description=description,
                **kwargs
            )
        elif category == MilestoneCategory.AGENT_COLLABORATION:
            milestone = IntegrationMilestone(
                id=milestone_id,
                milestone_type=milestone_type,
                name=name,
                description=description,
                **kwargs
            )
        else:
            milestone = Milestone(
                id=milestone_id,
                milestone_type=milestone_type,
                name=name,
                description=description,
                **kwargs
            )

        self.milestones[milestone_id] = milestone
        self._notify_listeners(milestone)
        return milestone

    def get_milestone(self, milestone_id: str) -> Optional[Milestone]:
        """Get a milestone by ID."""
        return self.milestones.get(milestone_id)

    def update_milestone(
        self,
        milestone_id: str,
        status: Optional[MilestoneStatus] = None,
        **kwargs
    ) -> Optional[Milestone]:
        """Update a milestone."""
        milestone = self.milestones.get(milestone_id)
        if not milestone:
            return None

        if status:
            milestone.status = status
            if status == MilestoneStatus.COMPLETED:
                milestone.actual_date = datetime.now()

        for key, value in kwargs.items():
            if hasattr(milestone, key):
                setattr(milestone, key, value)

        milestone.updated_at = datetime.now()
        self._notify_listeners(milestone)

        # Trigger external report if applicable
        if milestone.status == MilestoneStatus.COMPLETED and milestone.triggers_external_report:
            self._trigger_external_report(milestone)

        return milestone

    def complete_milestone(self, milestone_id: str, **kwargs) -> Optional[Milestone]:
        """Mark a milestone as completed."""
        return self.update_milestone(
            milestone_id,
            status=MilestoneStatus.COMPLETED,
            **kwargs
        )

    def get_milestones_by_category(
        self,
        category: MilestoneCategory
    ) -> List[Milestone]:
        """Get all milestones in a category."""
        return [
            m for m in self.milestones.values()
            if m.category == category
        ]

    def get_milestones_by_status(
        self,
        status: MilestoneStatus
    ) -> List[Milestone]:
        """Get all milestones with a status."""
        return [
            m for m in self.milestones.values()
            if m.status == status
        ]

    def get_overdue_milestones(self) -> List[Milestone]:
        """Get all overdue milestones."""
        return [m for m in self.milestones.values() if m.is_overdue]

    def get_external_report_milestones(self) -> List[Milestone]:
        """Get milestones that trigger external reports."""
        return [
            m for m in self.milestones.values()
            if m.triggers_external_report and m.status == MilestoneStatus.COMPLETED
        ]

    def add_listener(self, listener: Callable[[Milestone], None]) -> None:
        """Add a milestone change listener."""
        self.listeners.append(listener)

    def add_external_report_handler(
        self,
        handler: Callable[[Milestone], None]
    ) -> None:
        """Add a handler for external report triggers."""
        self.external_report_handlers.append(handler)

    def _notify_listeners(self, milestone: Milestone) -> None:
        """Notify all listeners of a milestone change."""
        for listener in self.listeners:
            try:
                listener(milestone)
            except Exception:
                pass

    def _trigger_external_report(self, milestone: Milestone) -> None:
        """Trigger external report handlers."""
        for handler in self.external_report_handlers:
            try:
                handler(milestone)
            except Exception:
                pass

    def get_summary(self) -> Dict[str, Any]:
        """Get milestone tracking summary."""
        by_status = {}
        for status in MilestoneStatus:
            by_status[status.value] = len(self.get_milestones_by_status(status))

        by_category = {}
        for category in MilestoneCategory:
            by_category[category.value] = len(self.get_milestones_by_category(category))

        return {
            "total": len(self.milestones),
            "by_status": by_status,
            "by_category": by_category,
            "overdue": len(self.get_overdue_milestones()),
            "external_reports_triggered": len(self.get_external_report_milestones()),
        }
