"""
Report Generators

Generate formatted reports for external milestone notifications.
Supports multiple output formats for different channels.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from enum import Enum
from datetime import datetime
import json

from .milestones import (
    Milestone,
    MilestoneType,
    ProjectMilestone,
    WorkflowMilestone,
    BusinessValueMilestone,
    IntegrationMilestone,
)


class ReportFormat(Enum):
    """Output format for reports."""
    MARKDOWN = "markdown"
    HTML = "html"
    JSON = "json"
    PLAIN_TEXT = "plain_text"


@dataclass
class BaseReport:
    """Base report structure."""
    report_id: str
    report_type: str
    title: str
    generated_at: datetime = field(default_factory=datetime.now)
    milestone_id: str = ""
    summary: str = ""
    sections: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "report_id": self.report_id,
            "report_type": self.report_type,
            "title": self.title,
            "generated_at": self.generated_at.isoformat(),
            "milestone_id": self.milestone_id,
            "summary": self.summary,
            "sections": self.sections,
            "metadata": self.metadata,
        }

    def to_markdown(self) -> str:
        """Convert to Markdown format."""
        lines = [
            f"# {self.title}",
            "",
            f"**Report ID:** {self.report_id}",
            f"**Generated:** {self.generated_at.strftime('%Y-%m-%d %H:%M:%S UTC')}",
            "",
            "---",
            "",
            f"## Summary",
            "",
            self.summary,
            "",
        ]

        for section in self.sections:
            lines.append(f"## {section.get('title', 'Section')}")
            lines.append("")

            content = section.get("content", "")
            if isinstance(content, str):
                lines.append(content)
            elif isinstance(content, list):
                for item in content:
                    if isinstance(item, dict):
                        for key, value in item.items():
                            lines.append(f"- **{key}:** {value}")
                    else:
                        lines.append(f"- {item}")
            elif isinstance(content, dict):
                for key, value in content.items():
                    lines.append(f"- **{key}:** {value}")

            lines.append("")

        return "\n".join(lines)

    def to_html(self) -> str:
        """Convert to HTML format."""
        sections_html = ""
        for section in self.sections:
            content_html = ""
            content = section.get("content", "")

            if isinstance(content, str):
                content_html = f"<p>{content}</p>"
            elif isinstance(content, list):
                items = "".join(
                    f"<li>{item}</li>" if not isinstance(item, dict)
                    else "".join(f"<li><strong>{k}:</strong> {v}</li>" for k, v in item.items())
                    for item in content
                )
                content_html = f"<ul>{items}</ul>"
            elif isinstance(content, dict):
                items = "".join(
                    f"<li><strong>{k}:</strong> {v}</li>"
                    for k, v in content.items()
                )
                content_html = f"<ul>{items}</ul>"

            sections_html += f"""
            <section>
                <h2>{section.get('title', 'Section')}</h2>
                {content_html}
            </section>
            """

        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>{self.title}</title>
            <style>
                body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                       max-width: 800px; margin: 0 auto; padding: 20px; }}
                h1 {{ color: #1a1a1a; border-bottom: 2px solid #4f46e5; padding-bottom: 10px; }}
                h2 {{ color: #374151; margin-top: 24px; }}
                .meta {{ color: #6b7280; font-size: 0.9em; }}
                ul {{ padding-left: 20px; }}
                li {{ margin: 8px 0; }}
                .summary {{ background: #f3f4f6; padding: 16px; border-radius: 8px; margin: 16px 0; }}
            </style>
        </head>
        <body>
            <h1>{self.title}</h1>
            <div class="meta">
                <p><strong>Report ID:</strong> {self.report_id}</p>
                <p><strong>Generated:</strong> {self.generated_at.strftime('%Y-%m-%d %H:%M:%S UTC')}</p>
            </div>
            <div class="summary">
                <h2>Summary</h2>
                <p>{self.summary}</p>
            </div>
            {sections_html}
        </body>
        </html>
        """

    def to_json(self) -> str:
        """Convert to JSON format."""
        return json.dumps(self.to_dict(), indent=2, default=str)

    def to_plain_text(self) -> str:
        """Convert to plain text format."""
        lines = [
            "=" * 60,
            self.title.upper(),
            "=" * 60,
            "",
            f"Report ID: {self.report_id}",
            f"Generated: {self.generated_at.strftime('%Y-%m-%d %H:%M:%S UTC')}",
            "",
            "-" * 60,
            "SUMMARY",
            "-" * 60,
            self.summary,
            "",
        ]

        for section in self.sections:
            lines.append("-" * 60)
            lines.append(section.get("title", "Section").upper())
            lines.append("-" * 60)

            content = section.get("content", "")
            if isinstance(content, str):
                lines.append(content)
            elif isinstance(content, list):
                for item in content:
                    if isinstance(item, dict):
                        for key, value in item.items():
                            lines.append(f"  * {key}: {value}")
                    else:
                        lines.append(f"  * {item}")
            elif isinstance(content, dict):
                for key, value in content.items():
                    lines.append(f"  * {key}: {value}")

            lines.append("")

        lines.append("=" * 60)
        return "\n".join(lines)

    def format(self, fmt: ReportFormat) -> str:
        """Format report in specified format."""
        if fmt == ReportFormat.MARKDOWN:
            return self.to_markdown()
        elif fmt == ReportFormat.HTML:
            return self.to_html()
        elif fmt == ReportFormat.JSON:
            return self.to_json()
        else:
            return self.to_plain_text()


@dataclass
class ProjectCompletionReport(BaseReport):
    """Report for Project Completion milestone."""
    project_id: str = ""
    project_name: str = ""
    duration_days: float = 0.0
    team_members: List[str] = field(default_factory=list)
    deliverables: List[Dict[str, Any]] = field(default_factory=list)
    budget_planned: float = 0.0
    budget_actual: float = 0.0
    key_outcomes: List[str] = field(default_factory=list)
    issues_resolved: List[Dict[str, Any]] = field(default_factory=list)
    sign_offs: List[Dict[str, Any]] = field(default_factory=list)

    def __post_init__(self):
        self.report_type = "project_completion"
        self._build_sections()

    def _build_sections(self):
        """Build report sections."""
        self.sections = [
            {
                "title": "Project Overview",
                "content": {
                    "Project ID": self.project_id,
                    "Project Name": self.project_name,
                    "Duration": f"{self.duration_days:.1f} days",
                    "Team Size": len(self.team_members),
                }
            },
            {
                "title": "Team Members",
                "content": self.team_members or ["No team members recorded"]
            },
            {
                "title": "Deliverables",
                "content": [
                    {d.get("name", "Deliverable"): d.get("status", "Unknown")}
                    for d in self.deliverables
                ] or ["No deliverables recorded"]
            },
            {
                "title": "Budget Summary",
                "content": {
                    "Planned": f"${self.budget_planned:,.2f}",
                    "Actual": f"${self.budget_actual:,.2f}",
                    "Variance": f"${self.budget_actual - self.budget_planned:,.2f}",
                    "Variance %": f"{((self.budget_actual - self.budget_planned) / self.budget_planned * 100) if self.budget_planned else 0:.1f}%"
                }
            },
            {
                "title": "Key Outcomes",
                "content": self.key_outcomes or ["No outcomes recorded"]
            },
            {
                "title": "Issues Resolved",
                "content": [
                    {i.get("issue", "Issue"): i.get("resolution", "Resolved")}
                    for i in self.issues_resolved
                ] or ["No issues recorded"]
            },
            {
                "title": "Sign-Off Records",
                "content": [
                    {s.get("stakeholder", "Stakeholder"): f"Signed on {s.get('date', 'N/A')}"}
                    for s in self.sign_offs
                ] or ["No sign-offs recorded"]
            },
        ]


@dataclass
class WorkflowCompletionReport(BaseReport):
    """Report for Workflow Completed milestone."""
    workflow_id: str = ""
    workflow_name: str = ""
    workflow_type: str = ""
    duration_hours: float = 0.0
    tasks: List[Dict[str, Any]] = field(default_factory=list)
    agents_involved: List[str] = field(default_factory=list)
    input_artifacts: List[str] = field(default_factory=list)
    output_artifacts: List[str] = field(default_factory=list)
    error_count: int = 0
    retry_count: int = 0
    sla_target: Optional[float] = None
    sla_actual: Optional[float] = None

    def __post_init__(self):
        self.report_type = "workflow_completion"
        self._build_sections()

    def _build_sections(self):
        """Build report sections."""
        sla_status = "N/A"
        if self.sla_target and self.sla_actual:
            sla_status = "Met" if self.sla_actual <= self.sla_target else "Missed"

        self.sections = [
            {
                "title": "Workflow Overview",
                "content": {
                    "Workflow ID": self.workflow_id,
                    "Workflow Name": self.workflow_name,
                    "Type": self.workflow_type,
                    "Duration": f"{self.duration_hours:.2f} hours",
                }
            },
            {
                "title": "Task Summary",
                "content": {
                    "Total Tasks": len(self.tasks),
                    "Completed": sum(1 for t in self.tasks if t.get("status") == "completed"),
                    "Errors": self.error_count,
                    "Retries": self.retry_count,
                }
            },
            {
                "title": "Tasks Breakdown",
                "content": [
                    {
                        t.get("name", "Task"): f"{t.get('status', 'Unknown')} ({t.get('agent', 'N/A')})"
                    }
                    for t in self.tasks
                ] or ["No tasks recorded"]
            },
            {
                "title": "Agents Involved",
                "content": self.agents_involved or ["No agents recorded"]
            },
            {
                "title": "Input Artifacts",
                "content": self.input_artifacts or ["No input artifacts"]
            },
            {
                "title": "Output Artifacts",
                "content": self.output_artifacts or ["No output artifacts"]
            },
            {
                "title": "SLA Performance",
                "content": {
                    "Target": f"{self.sla_target:.2f} hours" if self.sla_target else "N/A",
                    "Actual": f"{self.sla_actual:.2f} hours" if self.sla_actual else "N/A",
                    "Status": sla_status,
                }
            },
        ]


@dataclass
class FullDeliveryReport(BaseReport):
    """Report for Full Delivery milestone."""
    business_objective: str = ""
    solution_components: List[str] = field(default_factory=list)
    acceptance_criteria: List[Dict[str, Any]] = field(default_factory=list)
    roi_projected: Optional[float] = None
    roi_actual: Optional[float] = None
    efficiency_gains: Dict[str, float] = field(default_factory=dict)
    stakeholder_feedback: List[Dict[str, Any]] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)

    def __post_init__(self):
        self.report_type = "full_delivery"
        self._build_sections()

    def _build_sections(self):
        """Build report sections."""
        criteria_met = sum(1 for c in self.acceptance_criteria if c.get("met", False))
        criteria_total = len(self.acceptance_criteria)

        self.sections = [
            {
                "title": "Business Objective",
                "content": self.business_objective or "No objective specified"
            },
            {
                "title": "Solution Components Delivered",
                "content": self.solution_components or ["No components recorded"]
            },
            {
                "title": "Acceptance Criteria",
                "content": {
                    "Total Criteria": criteria_total,
                    "Criteria Met": criteria_met,
                    "Compliance": f"{(criteria_met / criteria_total * 100) if criteria_total else 0:.0f}%",
                }
            },
            {
                "title": "Acceptance Criteria Details",
                "content": [
                    {
                        c.get("criterion", "Criterion"): "Met" if c.get("met") else "Not Met"
                    }
                    for c in self.acceptance_criteria
                ] or ["No criteria recorded"]
            },
            {
                "title": "Value Metrics",
                "content": {
                    "ROI Projected": f"{self.roi_projected:.1f}%" if self.roi_projected else "N/A",
                    "ROI Actual": f"{self.roi_actual:.1f}%" if self.roi_actual else "Pending",
                }
            },
            {
                "title": "Efficiency Gains",
                "content": {
                    k: f"{v:.1f}%" for k, v in self.efficiency_gains.items()
                } or {"Status": "No efficiency gains recorded"}
            },
            {
                "title": "Stakeholder Feedback",
                "content": [
                    {
                        f.get("stakeholder", "Stakeholder"): f"{f.get('rating', 'N/A')}/5 - {f.get('comment', '')}"
                    }
                    for f in self.stakeholder_feedback
                ] or ["No feedback recorded"]
            },
            {
                "title": "Recommendations",
                "content": self.recommendations or ["No recommendations"]
            },
        ]


@dataclass
class IntegrationCompleteReport(BaseReport):
    """Report for Integration Complete milestone."""
    source_systems: List[str] = field(default_factory=list)
    target_systems: List[str] = field(default_factory=list)
    agents_involved: List[str] = field(default_factory=list)
    artifacts_integrated: List[Dict[str, Any]] = field(default_factory=list)
    validation_results: List[Dict[str, Any]] = field(default_factory=list)
    data_consistency_score: Optional[float] = None
    completeness_score: Optional[float] = None
    downstream_impacts: List[str] = field(default_factory=list)
    rollback_available: bool = False

    def __post_init__(self):
        self.report_type = "integration_complete"
        self._build_sections()

    def _build_sections(self):
        """Build report sections."""
        validations_passed = sum(1 for v in self.validation_results if v.get("passed", False))
        validations_total = len(self.validation_results)

        self.sections = [
            {
                "title": "Integration Overview",
                "content": {
                    "Source Systems": len(self.source_systems),
                    "Target Systems": len(self.target_systems),
                    "Agents Involved": len(self.agents_involved),
                    "Artifacts Integrated": len(self.artifacts_integrated),
                }
            },
            {
                "title": "Source Systems",
                "content": self.source_systems or ["No source systems recorded"]
            },
            {
                "title": "Target Systems",
                "content": self.target_systems or ["No target systems recorded"]
            },
            {
                "title": "Agents Involved",
                "content": self.agents_involved or ["No agents recorded"]
            },
            {
                "title": "Artifacts Integrated",
                "content": [
                    {
                        a.get("name", "Artifact"): a.get("status", "Unknown")
                    }
                    for a in self.artifacts_integrated
                ] or ["No artifacts recorded"]
            },
            {
                "title": "Validation Summary",
                "content": {
                    "Total Validations": validations_total,
                    "Passed": validations_passed,
                    "Failed": validations_total - validations_passed,
                    "Pass Rate": f"{(validations_passed / validations_total * 100) if validations_total else 0:.0f}%",
                }
            },
            {
                "title": "Quality Scores",
                "content": {
                    "Data Consistency": f"{self.data_consistency_score:.1f}%" if self.data_consistency_score else "N/A",
                    "Completeness": f"{self.completeness_score:.1f}%" if self.completeness_score else "N/A",
                }
            },
            {
                "title": "Downstream Impacts",
                "content": self.downstream_impacts or ["No downstream impacts identified"]
            },
            {
                "title": "Rollback Information",
                "content": {
                    "Rollback Available": "Yes" if self.rollback_available else "No",
                }
            },
        ]


class ReportGenerator:
    """
    Generate reports from milestones.

    Creates appropriate report type based on milestone type.
    """

    def __init__(self):
        self.report_counter = 0

    def generate_report_id(self) -> str:
        """Generate unique report ID."""
        self.report_counter += 1
        return f"RPT-{datetime.now().strftime('%Y%m%d')}-{self.report_counter:04d}"

    def from_milestone(self, milestone: Milestone) -> BaseReport:
        """Generate report from milestone."""
        report_id = self.generate_report_id()

        if isinstance(milestone, ProjectMilestone):
            return self._create_project_report(milestone, report_id)
        elif isinstance(milestone, WorkflowMilestone):
            return self._create_workflow_report(milestone, report_id)
        elif isinstance(milestone, BusinessValueMilestone):
            return self._create_business_value_report(milestone, report_id)
        elif isinstance(milestone, IntegrationMilestone):
            return self._create_integration_report(milestone, report_id)
        else:
            return self._create_generic_report(milestone, report_id)

    def _create_project_report(
        self,
        milestone: ProjectMilestone,
        report_id: str
    ) -> ProjectCompletionReport:
        """Create project completion report."""
        return ProjectCompletionReport(
            report_id=report_id,
            title=f"Project Completion: {milestone.project_name}",
            milestone_id=milestone.id,
            summary=f"Project '{milestone.project_name}' has been completed. "
                    f"Duration: {milestone.duration_days or 0:.1f} days. "
                    f"Team size: {len(milestone.team_members)}.",
            project_id=milestone.project_id,
            project_name=milestone.project_name,
            duration_days=milestone.duration_days or 0,
            team_members=milestone.team_members,
            deliverables=milestone.deliverables,
            budget_planned=milestone.budget_planned,
            budget_actual=milestone.budget_actual,
            key_outcomes=milestone.metadata.get("key_outcomes", []),
            issues_resolved=milestone.metadata.get("issues_resolved", []),
            sign_offs=milestone.sign_off_records,
        )

    def _create_workflow_report(
        self,
        milestone: WorkflowMilestone,
        report_id: str
    ) -> WorkflowCompletionReport:
        """Create workflow completion report."""
        return WorkflowCompletionReport(
            report_id=report_id,
            title=f"Workflow Completed: {milestone.workflow_name}",
            milestone_id=milestone.id,
            summary=f"Workflow '{milestone.workflow_name}' ({milestone.workflow_type}) completed. "
                    f"Tasks: {len(milestone.tasks)}. Agents: {len(milestone.agents_involved)}.",
            workflow_id=milestone.workflow_id,
            workflow_name=milestone.workflow_name,
            workflow_type=milestone.workflow_type,
            duration_hours=milestone.sla_actual_hours or 0,
            tasks=milestone.tasks,
            agents_involved=milestone.agents_involved,
            input_artifacts=milestone.input_artifacts,
            output_artifacts=milestone.output_artifacts,
            error_count=milestone.error_count,
            retry_count=milestone.retry_count,
            sla_target=milestone.sla_target_hours,
            sla_actual=milestone.sla_actual_hours,
        )

    def _create_business_value_report(
        self,
        milestone: BusinessValueMilestone,
        report_id: str
    ) -> FullDeliveryReport:
        """Create full delivery report."""
        criteria_met = sum(1 for c in milestone.acceptance_criteria if c.get("met", False))

        return FullDeliveryReport(
            report_id=report_id,
            title=f"Full Delivery: {milestone.name}",
            milestone_id=milestone.id,
            summary=f"Full delivery completed for '{milestone.business_objective}'. "
                    f"Acceptance criteria: {criteria_met}/{len(milestone.acceptance_criteria)} met.",
            business_objective=milestone.business_objective,
            solution_components=milestone.solution_components,
            acceptance_criteria=milestone.acceptance_criteria,
            roi_projected=milestone.roi_projected,
            roi_actual=milestone.roi_actual,
            efficiency_gains=milestone.efficiency_gains,
            stakeholder_feedback=milestone.stakeholder_feedback,
            recommendations=milestone.recommendations,
        )

    def _create_integration_report(
        self,
        milestone: IntegrationMilestone,
        report_id: str
    ) -> IntegrationCompleteReport:
        """Create integration complete report."""
        validations_passed = sum(1 for v in milestone.validation_results if v.get("passed", False))

        return IntegrationCompleteReport(
            report_id=report_id,
            title=f"Integration Complete: {milestone.name}",
            milestone_id=milestone.id,
            summary=f"Integration completed. Systems: {len(milestone.source_systems)} source, "
                    f"{len(milestone.target_systems)} target. "
                    f"Validations: {validations_passed}/{len(milestone.validation_results)} passed.",
            source_systems=milestone.source_systems,
            target_systems=milestone.target_systems,
            agents_involved=milestone.agents_involved,
            artifacts_integrated=milestone.artifacts_integrated,
            validation_results=milestone.validation_results,
            data_consistency_score=milestone.data_consistency_score,
            completeness_score=milestone.completeness_score,
            downstream_impacts=milestone.downstream_impacts,
            rollback_available=milestone.rollback_info is not None,
        )

    def _create_generic_report(
        self,
        milestone: Milestone,
        report_id: str
    ) -> BaseReport:
        """Create generic milestone report."""
        return BaseReport(
            report_id=report_id,
            report_type="milestone",
            title=f"Milestone: {milestone.name}",
            milestone_id=milestone.id,
            summary=milestone.description,
            sections=[
                {
                    "title": "Milestone Details",
                    "content": {
                        "Type": milestone.milestone_type.value,
                        "Category": milestone.category.value,
                        "Status": milestone.status.value,
                        "Created": milestone.created_at.isoformat(),
                        "Completed": milestone.actual_date.isoformat() if milestone.actual_date else "N/A",
                    }
                }
            ],
            metadata=milestone.metadata,
        )
