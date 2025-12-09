"""
Advanced Reporting Suite
Owner: Iris (Data Analyst Agent)

Comprehensive reporting system with scheduled reports, custom templates,
and multi-format export capabilities.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set, Union
import hashlib
import json
import uuid


class ReportFormat(Enum):
    """Report output formats."""
    PDF = "pdf"
    HTML = "html"
    EXCEL = "excel"
    JSON = "json"
    MARKDOWN = "markdown"
    CSV = "csv"


class WidgetType(Enum):
    """Types of report widgets."""
    TEXT = "text"
    TABLE = "table"
    CHART_LINE = "chart_line"
    CHART_BAR = "chart_bar"
    CHART_PIE = "chart_pie"
    METRIC = "metric"
    IMAGE = "image"
    DIVIDER = "divider"
    SECTION_HEADER = "section_header"


class DistributionChannel(Enum):
    """Report distribution channels."""
    EMAIL = "email"
    SLACK = "slack"
    S3 = "s3"
    WEBHOOK = "webhook"
    TEAMS = "teams"


class ScheduleFrequency(Enum):
    """Report schedule frequency."""
    DAILY = "daily"
    WEEKLY = "weekly"
    BIWEEKLY = "biweekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    CUSTOM = "custom"


@dataclass
class ReportWidget:
    """A widget/element in a report."""
    id: str
    widget_type: WidgetType
    title: str = ""
    config: Dict[str, Any] = field(default_factory=dict)
    data: Any = None
    style: Dict[str, str] = field(default_factory=dict)
    order: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "widget_type": self.widget_type.value,
            "title": self.title,
            "config": self.config,
            "data": self.data,
        }

    def render_html(self) -> str:
        """Render widget as HTML."""
        if self.widget_type == WidgetType.TEXT:
            return f"<div class='widget-text'><p>{self.data}</p></div>"

        elif self.widget_type == WidgetType.TABLE:
            if not self.data:
                return ""
            headers = self.data.get("headers", [])
            rows = self.data.get("rows", [])
            html = ["<table class='report-table'>"]
            html.append("<thead><tr>")
            for h in headers:
                html.append(f"<th>{h}</th>")
            html.append("</tr></thead>")
            html.append("<tbody>")
            for row in rows:
                html.append("<tr>")
                for cell in row:
                    html.append(f"<td>{cell}</td>")
                html.append("</tr>")
            html.append("</tbody></table>")
            return "\n".join(html)

        elif self.widget_type == WidgetType.METRIC:
            value = self.data.get("value", 0)
            label = self.data.get("label", "")
            change = self.data.get("change", 0)
            return f"""
            <div class='widget-metric'>
                <div class='metric-value'>{value}</div>
                <div class='metric-label'>{label}</div>
                <div class='metric-change'>{'+' if change > 0 else ''}{change}%</div>
            </div>
            """

        elif self.widget_type == WidgetType.SECTION_HEADER:
            return f"<h2 class='section-header'>{self.title}</h2>"

        elif self.widget_type == WidgetType.DIVIDER:
            return "<hr class='widget-divider'/>"

        else:
            return f"<div class='widget'>{self.title}</div>"


@dataclass
class ReportSection:
    """A section in a report."""
    id: str
    title: str
    description: str = ""
    widgets: List[ReportWidget] = field(default_factory=list)
    order: int = 0
    collapsible: bool = False

    def add_widget(self, widget: ReportWidget):
        """Add a widget to the section."""
        widget.order = len(self.widgets)
        self.widgets.append(widget)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "widgets": [w.to_dict() for w in self.widgets],
        }

    def render_html(self) -> str:
        """Render section as HTML."""
        html = [f"<section class='report-section' id='{self.id}'>"]
        html.append(f"<h2>{self.title}</h2>")
        if self.description:
            html.append(f"<p class='section-desc'>{self.description}</p>")

        sorted_widgets = sorted(self.widgets, key=lambda w: w.order)
        for widget in sorted_widgets:
            html.append(widget.render_html())

        html.append("</section>")
        return "\n".join(html)


@dataclass
class ReportTemplate:
    """A reusable report template."""
    id: str
    name: str
    description: str
    category: str = "general"

    # Template structure
    sections: List[ReportSection] = field(default_factory=list)

    # Styling
    theme: str = "default"
    logo_url: Optional[str] = None
    header_html: Optional[str] = None
    footer_html: Optional[str] = None

    # Metadata
    author: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    version: str = "1.0.0"

    def add_section(self, section: ReportSection):
        """Add a section to the template."""
        section.order = len(self.sections)
        self.sections.append(section)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category,
            "sections": [s.to_dict() for s in self.sections],
            "theme": self.theme,
            "version": self.version,
        }


@dataclass
class ReportDistribution:
    """Report distribution configuration."""
    channel: DistributionChannel
    recipients: List[str] = field(default_factory=list)
    config: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "channel": self.channel.value,
            "recipients": self.recipients,
            "config": self.config,
        }


@dataclass
class ReportSchedule:
    """Report schedule configuration."""
    id: str
    report_id: str
    frequency: ScheduleFrequency
    cron_expression: Optional[str] = None  # For custom frequency
    timezone: str = "UTC"
    is_active: bool = True

    # Distribution
    distributions: List[ReportDistribution] = field(default_factory=list)

    # Execution
    last_run: Optional[datetime] = None
    next_run: Optional[datetime] = None
    run_count: int = 0

    def calculate_next_run(self) -> datetime:
        """Calculate next run time."""
        now = datetime.now()

        if self.frequency == ScheduleFrequency.DAILY:
            return now + timedelta(days=1)
        elif self.frequency == ScheduleFrequency.WEEKLY:
            return now + timedelta(weeks=1)
        elif self.frequency == ScheduleFrequency.BIWEEKLY:
            return now + timedelta(weeks=2)
        elif self.frequency == ScheduleFrequency.MONTHLY:
            return now + timedelta(days=30)
        elif self.frequency == ScheduleFrequency.QUARTERLY:
            return now + timedelta(days=90)
        else:
            return now + timedelta(days=1)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "report_id": self.report_id,
            "frequency": self.frequency.value,
            "is_active": self.is_active,
            "last_run": self.last_run.isoformat() if self.last_run else None,
            "next_run": self.next_run.isoformat() if self.next_run else None,
        }


@dataclass
class ReportVersion:
    """A version of a generated report."""
    id: str
    report_id: str
    version_number: int
    generated_at: datetime = field(default_factory=datetime.now)
    generated_by: str = ""
    format: ReportFormat = ReportFormat.HTML
    file_path: Optional[str] = None
    file_size_bytes: int = 0
    checksum: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "report_id": self.report_id,
            "version_number": self.version_number,
            "generated_at": self.generated_at.isoformat(),
            "format": self.format.value,
            "file_size_bytes": self.file_size_bytes,
        }


@dataclass
class ReportAccessControl:
    """Access control for reports."""
    report_id: str
    owner_id: str
    viewers: List[str] = field(default_factory=list)
    editors: List[str] = field(default_factory=list)
    is_public: bool = False
    share_link: Optional[str] = None
    share_expiry: Optional[datetime] = None

    def can_view(self, user_id: str) -> bool:
        """Check if user can view report."""
        if self.is_public:
            return True
        return user_id == self.owner_id or user_id in self.viewers or user_id in self.editors

    def can_edit(self, user_id: str) -> bool:
        """Check if user can edit report."""
        return user_id == self.owner_id or user_id in self.editors


@dataclass
class Report:
    """A report definition."""
    id: str
    name: str
    description: str

    # Template
    template_id: Optional[str] = None
    template: Optional[ReportTemplate] = None

    # Content
    sections: List[ReportSection] = field(default_factory=list)
    parameters: Dict[str, Any] = field(default_factory=dict)

    # Metadata
    author: str = ""
    category: str = "general"
    tags: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    # Versioning
    version: int = 1
    versions: List[ReportVersion] = field(default_factory=list)

    # Access control
    access_control: Optional[ReportAccessControl] = None

    def add_section(self, section: ReportSection):
        """Add a section to the report."""
        section.order = len(self.sections)
        self.sections.append(section)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "template_id": self.template_id,
            "sections": [s.to_dict() for s in self.sections],
            "author": self.author,
            "category": self.category,
            "tags": self.tags,
            "version": self.version,
        }


class ReportBuilder:
    """Builder for creating reports with drag-and-drop style."""

    def __init__(self):
        self._report: Optional[Report] = None
        self._current_section: Optional[ReportSection] = None

    def new_report(self, name: str, description: str = "") -> "ReportBuilder":
        """Start building a new report."""
        self._report = Report(
            id=str(uuid.uuid4()),
            name=name,
            description=description,
        )
        return self

    def from_template(self, template: ReportTemplate) -> "ReportBuilder":
        """Start from a template."""
        self._report = Report(
            id=str(uuid.uuid4()),
            name=template.name,
            description=template.description,
            template_id=template.id,
            template=template,
            sections=[s for s in template.sections],
        )
        return self

    def add_section(self, title: str, description: str = "") -> "ReportBuilder":
        """Add a new section."""
        section = ReportSection(
            id=str(uuid.uuid4()),
            title=title,
            description=description,
        )
        self._report.add_section(section)
        self._current_section = section
        return self

    def add_text(self, content: str, title: str = "") -> "ReportBuilder":
        """Add a text widget."""
        widget = ReportWidget(
            id=str(uuid.uuid4()),
            widget_type=WidgetType.TEXT,
            title=title,
            data=content,
        )
        self._current_section.add_widget(widget)
        return self

    def add_table(
        self,
        headers: List[str],
        rows: List[List[Any]],
        title: str = "",
    ) -> "ReportBuilder":
        """Add a table widget."""
        widget = ReportWidget(
            id=str(uuid.uuid4()),
            widget_type=WidgetType.TABLE,
            title=title,
            data={"headers": headers, "rows": rows},
        )
        self._current_section.add_widget(widget)
        return self

    def add_metric(
        self,
        value: Any,
        label: str,
        change: float = 0,
    ) -> "ReportBuilder":
        """Add a metric widget."""
        widget = ReportWidget(
            id=str(uuid.uuid4()),
            widget_type=WidgetType.METRIC,
            data={"value": value, "label": label, "change": change},
        )
        self._current_section.add_widget(widget)
        return self

    def add_chart(
        self,
        chart_type: WidgetType,
        data: Dict[str, Any],
        title: str = "",
    ) -> "ReportBuilder":
        """Add a chart widget."""
        widget = ReportWidget(
            id=str(uuid.uuid4()),
            widget_type=chart_type,
            title=title,
            data=data,
        )
        self._current_section.add_widget(widget)
        return self

    def add_divider(self) -> "ReportBuilder":
        """Add a divider."""
        widget = ReportWidget(
            id=str(uuid.uuid4()),
            widget_type=WidgetType.DIVIDER,
        )
        self._current_section.add_widget(widget)
        return self

    def set_parameters(self, **params) -> "ReportBuilder":
        """Set report parameters."""
        self._report.parameters.update(params)
        return self

    def set_author(self, author: str) -> "ReportBuilder":
        """Set report author."""
        self._report.author = author
        return self

    def set_tags(self, tags: List[str]) -> "ReportBuilder":
        """Set report tags."""
        self._report.tags = tags
        return self

    def build(self) -> Report:
        """Build and return the report."""
        return self._report


class ReportExporter:
    """Export reports to various formats."""

    def export(self, report: Report, format: ReportFormat) -> str:
        """Export report to specified format."""
        if format == ReportFormat.HTML:
            return self._export_html(report)
        elif format == ReportFormat.MARKDOWN:
            return self._export_markdown(report)
        elif format == ReportFormat.JSON:
            return self._export_json(report)
        elif format == ReportFormat.CSV:
            return self._export_csv(report)
        else:
            raise ValueError(f"Unsupported format: {format}")

    def _export_html(self, report: Report) -> str:
        """Export to HTML."""
        html = [
            "<!DOCTYPE html>",
            "<html>",
            "<head>",
            f"<title>{report.name}</title>",
            "<style>",
            "body { font-family: Arial, sans-serif; margin: 40px; }",
            ".report-header { margin-bottom: 30px; }",
            ".report-section { margin-bottom: 30px; }",
            ".report-table { border-collapse: collapse; width: 100%; }",
            ".report-table th, .report-table td { border: 1px solid #ddd; padding: 8px; text-align: left; }",
            ".report-table th { background-color: #f4f4f4; }",
            ".widget-metric { text-align: center; padding: 20px; }",
            ".metric-value { font-size: 36px; font-weight: bold; }",
            ".metric-label { color: #666; }",
            ".metric-change { color: #28a745; }",
            ".widget-divider { margin: 20px 0; }",
            "</style>",
            "</head>",
            "<body>",
            "<div class='report-header'>",
            f"<h1>{report.name}</h1>",
            f"<p>{report.description}</p>",
            f"<p class='meta'>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}</p>",
            "</div>",
        ]

        sorted_sections = sorted(report.sections, key=lambda s: s.order)
        for section in sorted_sections:
            html.append(section.render_html())

        html.extend([
            "</body>",
            "</html>",
        ])

        return "\n".join(html)

    def _export_markdown(self, report: Report) -> str:
        """Export to Markdown."""
        lines = [
            f"# {report.name}",
            "",
            f"{report.description}",
            "",
            f"*Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}*",
            "",
        ]

        for section in report.sections:
            lines.extend([
                f"## {section.title}",
                "",
                section.description,
                "",
            ])

            for widget in section.widgets:
                if widget.widget_type == WidgetType.TEXT:
                    lines.append(str(widget.data))
                elif widget.widget_type == WidgetType.TABLE:
                    headers = widget.data.get("headers", [])
                    rows = widget.data.get("rows", [])
                    lines.append("| " + " | ".join(headers) + " |")
                    lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
                    for row in rows:
                        lines.append("| " + " | ".join(str(c) for c in row) + " |")
                elif widget.widget_type == WidgetType.METRIC:
                    lines.append(f"**{widget.data.get('label')}:** {widget.data.get('value')}")
                elif widget.widget_type == WidgetType.DIVIDER:
                    lines.append("---")
                lines.append("")

        return "\n".join(lines)

    def _export_json(self, report: Report) -> str:
        """Export to JSON."""
        return json.dumps(report.to_dict(), indent=2, default=str)

    def _export_csv(self, report: Report) -> str:
        """Export tables to CSV."""
        lines = []
        for section in report.sections:
            for widget in section.widgets:
                if widget.widget_type == WidgetType.TABLE:
                    headers = widget.data.get("headers", [])
                    rows = widget.data.get("rows", [])
                    lines.append(",".join(f'"{h}"' for h in headers))
                    for row in rows:
                        lines.append(",".join(f'"{c}"' for c in row))
                    lines.append("")
        return "\n".join(lines)


class ReportScheduler:
    """Schedule and execute reports."""

    def __init__(self):
        self._schedules: Dict[str, ReportSchedule] = {}
        self._execution_history: List[Dict[str, Any]] = []

    def create_schedule(
        self,
        report_id: str,
        frequency: ScheduleFrequency,
        distributions: List[ReportDistribution] = None,
        cron_expression: Optional[str] = None,
    ) -> ReportSchedule:
        """Create a new schedule."""
        schedule = ReportSchedule(
            id=str(uuid.uuid4()),
            report_id=report_id,
            frequency=frequency,
            cron_expression=cron_expression,
            distributions=distributions or [],
        )
        schedule.next_run = schedule.calculate_next_run()
        self._schedules[schedule.id] = schedule
        return schedule

    def update_schedule(
        self,
        schedule_id: str,
        frequency: Optional[ScheduleFrequency] = None,
        is_active: Optional[bool] = None,
    ) -> Optional[ReportSchedule]:
        """Update a schedule."""
        schedule = self._schedules.get(schedule_id)
        if not schedule:
            return None

        if frequency is not None:
            schedule.frequency = frequency
            schedule.next_run = schedule.calculate_next_run()

        if is_active is not None:
            schedule.is_active = is_active

        return schedule

    def delete_schedule(self, schedule_id: str) -> bool:
        """Delete a schedule."""
        if schedule_id in self._schedules:
            del self._schedules[schedule_id]
            return True
        return False

    def get_schedule(self, schedule_id: str) -> Optional[ReportSchedule]:
        """Get schedule by ID."""
        return self._schedules.get(schedule_id)

    def get_schedules_for_report(self, report_id: str) -> List[ReportSchedule]:
        """Get all schedules for a report."""
        return [s for s in self._schedules.values() if s.report_id == report_id]

    def get_due_schedules(self) -> List[ReportSchedule]:
        """Get schedules that are due for execution."""
        now = datetime.now()
        return [
            s for s in self._schedules.values()
            if s.is_active and s.next_run and s.next_run <= now
        ]

    def record_execution(
        self,
        schedule: ReportSchedule,
        success: bool,
        error: Optional[str] = None,
    ):
        """Record schedule execution."""
        schedule.last_run = datetime.now()
        schedule.next_run = schedule.calculate_next_run()
        schedule.run_count += 1

        self._execution_history.append({
            "schedule_id": schedule.id,
            "report_id": schedule.report_id,
            "executed_at": datetime.now().isoformat(),
            "success": success,
            "error": error,
        })

    def get_execution_history(
        self,
        schedule_id: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Get execution history."""
        history = self._execution_history
        if schedule_id:
            history = [h for h in history if h["schedule_id"] == schedule_id]
        return history[-limit:]


class ReportingEngine:
    """
    Main reporting engine.

    Features:
    - Report creation and templating
    - Multi-format export (PDF, Excel, HTML, JSON)
    - Scheduled report generation
    - Report distribution
    - Access control
    - Versioning
    """

    def __init__(self):
        self._reports: Dict[str, Report] = {}
        self._templates: Dict[str, ReportTemplate] = {}
        self._exporter = ReportExporter()
        self._scheduler = ReportScheduler()
        self._access_controls: Dict[str, ReportAccessControl] = {}

        self._initialize_default_templates()

    def _initialize_default_templates(self):
        """Initialize default report templates."""
        # Executive Summary template
        exec_template = ReportTemplate(
            id="template-executive",
            name="Executive Summary",
            description="High-level executive summary report",
            category="executive",
            author="System",
        )
        exec_section = ReportSection(
            id="exec-overview",
            title="Overview",
            description="Key metrics and highlights",
        )
        exec_section.add_widget(ReportWidget(
            id="exec-kpis",
            widget_type=WidgetType.TEXT,
            title="Key Performance Indicators",
            data="[KPIs will be populated here]",
        ))
        exec_template.add_section(exec_section)
        self.add_template(exec_template)

        # Weekly Status template
        weekly_template = ReportTemplate(
            id="template-weekly",
            name="Weekly Status Report",
            description="Weekly progress and status report",
            category="operational",
            author="System",
        )
        summary_section = ReportSection(
            id="weekly-summary",
            title="Week Summary",
        )
        summary_section.add_widget(ReportWidget(
            id="weekly-highlights",
            widget_type=WidgetType.TEXT,
            title="Highlights",
            data="[Weekly highlights]",
        ))
        weekly_template.add_section(summary_section)
        self.add_template(weekly_template)

    def create_report(
        self,
        name: str,
        description: str = "",
        template_id: Optional[str] = None,
        author: str = "",
    ) -> Report:
        """Create a new report."""
        report = Report(
            id=str(uuid.uuid4()),
            name=name,
            description=description,
            template_id=template_id,
            author=author,
        )

        if template_id:
            template = self._templates.get(template_id)
            if template:
                report.template = template
                report.sections = [s for s in template.sections]

        self._reports[report.id] = report

        # Create default access control
        self._access_controls[report.id] = ReportAccessControl(
            report_id=report.id,
            owner_id=author,
        )

        return report

    def get_report(self, report_id: str) -> Optional[Report]:
        """Get report by ID."""
        return self._reports.get(report_id)

    def update_report(
        self,
        report_id: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
        sections: Optional[List[ReportSection]] = None,
    ) -> Optional[Report]:
        """Update a report."""
        report = self._reports.get(report_id)
        if not report:
            return None

        if name:
            report.name = name
        if description:
            report.description = description
        if sections:
            report.sections = sections

        report.updated_at = datetime.now()
        report.version += 1

        return report

    def delete_report(self, report_id: str) -> bool:
        """Delete a report."""
        if report_id in self._reports:
            del self._reports[report_id]
            if report_id in self._access_controls:
                del self._access_controls[report_id]
            return True
        return False

    def list_reports(
        self,
        category: Optional[str] = None,
        author: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> List[Report]:
        """List reports with optional filters."""
        reports = list(self._reports.values())

        if category:
            reports = [r for r in reports if r.category == category]

        if author:
            reports = [r for r in reports if r.author == author]

        if tags:
            reports = [r for r in reports if any(t in r.tags for t in tags)]

        return reports

    # Template methods
    def add_template(self, template: ReportTemplate):
        """Add a report template."""
        self._templates[template.id] = template

    def get_template(self, template_id: str) -> Optional[ReportTemplate]:
        """Get template by ID."""
        return self._templates.get(template_id)

    def list_templates(
        self,
        category: Optional[str] = None,
    ) -> List[ReportTemplate]:
        """List report templates."""
        templates = list(self._templates.values())
        if category:
            templates = [t for t in templates if t.category == category]
        return templates

    # Export methods
    def export_report(
        self,
        report_id: str,
        format: ReportFormat,
        user_id: str = "",
    ) -> Optional[str]:
        """Export a report to specified format."""
        report = self._reports.get(report_id)
        if not report:
            return None

        # Check access
        access = self._access_controls.get(report_id)
        if access and not access.can_view(user_id):
            return None

        content = self._exporter.export(report, format)

        # Create version record
        version = ReportVersion(
            id=str(uuid.uuid4()),
            report_id=report_id,
            version_number=len(report.versions) + 1,
            format=format,
            generated_by=user_id,
            file_size_bytes=len(content.encode()),
            checksum=hashlib.sha256(content.encode()).hexdigest()[:16],
        )
        report.versions.append(version)

        return content

    # Schedule methods
    def schedule_report(
        self,
        report_id: str,
        frequency: ScheduleFrequency,
        distributions: List[ReportDistribution] = None,
    ) -> Optional[ReportSchedule]:
        """Schedule a report for periodic generation."""
        if report_id not in self._reports:
            return None

        return self._scheduler.create_schedule(
            report_id, frequency, distributions
        )

    def get_report_schedules(self, report_id: str) -> List[ReportSchedule]:
        """Get schedules for a report."""
        return self._scheduler.get_schedules_for_report(report_id)

    # Access control methods
    def share_report(
        self,
        report_id: str,
        user_id: str,
        can_edit: bool = False,
    ) -> bool:
        """Share a report with a user."""
        access = self._access_controls.get(report_id)
        if not access:
            return False

        if can_edit:
            if user_id not in access.editors:
                access.editors.append(user_id)
        else:
            if user_id not in access.viewers:
                access.viewers.append(user_id)

        return True

    def create_share_link(
        self,
        report_id: str,
        expiry_days: int = 7,
    ) -> Optional[str]:
        """Create a shareable link for a report."""
        access = self._access_controls.get(report_id)
        if not access:
            return None

        link_id = uuid.uuid4().hex[:12]
        access.share_link = f"/reports/shared/{link_id}"
        access.share_expiry = datetime.now() + timedelta(days=expiry_days)
        access.is_public = True

        return access.share_link

    # Builder
    def builder(self) -> ReportBuilder:
        """Get a report builder."""
        return ReportBuilder()

    @property
    def scheduler(self) -> ReportScheduler:
        """Get the report scheduler."""
        return self._scheduler

    @property
    def exporter(self) -> ReportExporter:
        """Get the report exporter."""
        return self._exporter


# Global reporting engine instance
reporting_engine = ReportingEngine()
