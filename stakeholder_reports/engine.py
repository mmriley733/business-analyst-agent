"""
Automated Stakeholder Reports Engine
Owner: Betty (Business Analyst Agent)

Automated generation of executive summaries, sprint reports,
and stakeholder-specific views with KPI tracking and visualizations.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Optional, Callable
import hashlib
import json


class ReportType(Enum):
    """Types of stakeholder reports."""
    EXECUTIVE_SUMMARY = "executive_summary"
    SPRINT_REPORT = "sprint_report"
    PROGRESS_UPDATE = "progress_update"
    RISK_REPORT = "risk_report"
    BUDGET_REPORT = "budget_report"
    TECHNICAL_REPORT = "technical_report"
    COMPLIANCE_REPORT = "compliance_report"
    CUSTOM = "custom"


class StakeholderType(Enum):
    """Types of stakeholders."""
    EXECUTIVE = "executive"
    PROJECT_MANAGER = "project_manager"
    TECHNICAL_LEAD = "technical_lead"
    DEVELOPER = "developer"
    QA = "qa"
    PRODUCT_OWNER = "product_owner"
    CLIENT = "client"
    INVESTOR = "investor"


class KPIStatus(Enum):
    """KPI health status."""
    ON_TRACK = "on_track"
    AT_RISK = "at_risk"
    OFF_TRACK = "off_track"
    EXCEEDED = "exceeded"


@dataclass
class Stakeholder:
    """Stakeholder profile."""
    stakeholder_id: str
    name: str
    role: str
    stakeholder_type: StakeholderType
    email: Optional[str] = None
    preferences: dict[str, Any] = field(default_factory=dict)
    subscriptions: list[ReportType] = field(default_factory=list)

    def prefers_detail_level(self) -> str:
        """Get preferred detail level based on stakeholder type."""
        if self.stakeholder_type in [StakeholderType.EXECUTIVE, StakeholderType.INVESTOR]:
            return "high_level"
        elif self.stakeholder_type in [StakeholderType.DEVELOPER, StakeholderType.TECHNICAL_LEAD]:
            return "detailed"
        else:
            return "moderate"


@dataclass
class KPIMetric:
    """Key Performance Indicator metric."""
    kpi_id: str
    name: str
    description: str
    current_value: float
    target_value: float
    unit: str
    trend: str  # "up", "down", "stable"
    trend_percent: float
    history: list[tuple[datetime, float]] = field(default_factory=list)

    @property
    def status(self) -> KPIStatus:
        """Calculate KPI status."""
        ratio = self.current_value / self.target_value if self.target_value else 0

        if ratio >= 1.1:
            return KPIStatus.EXCEEDED
        elif ratio >= 0.9:
            return KPIStatus.ON_TRACK
        elif ratio >= 0.7:
            return KPIStatus.AT_RISK
        else:
            return KPIStatus.OFF_TRACK

    @property
    def progress_percent(self) -> float:
        """Calculate progress percentage."""
        if self.target_value == 0:
            return 100.0
        return min((self.current_value / self.target_value) * 100, 100.0)

    def record_value(self, value: float) -> None:
        """Record a new value."""
        old_value = self.current_value
        self.current_value = value
        self.history.append((datetime.now(), value))

        # Update trend
        if old_value > 0:
            change = ((value - old_value) / old_value) * 100
            self.trend_percent = change
            if change > 5:
                self.trend = "up"
            elif change < -5:
                self.trend = "down"
            else:
                self.trend = "stable"


@dataclass
class ReportSection:
    """Section within a report."""
    section_id: str
    title: str
    content: str
    order: int
    section_type: str  # "text", "table", "chart", "kpi", "list"
    data: Optional[dict[str, Any]] = None
    visible_to: list[StakeholderType] = field(default_factory=list)

    def is_visible_to(self, stakeholder_type: StakeholderType) -> bool:
        """Check if section is visible to stakeholder type."""
        if not self.visible_to:
            return True
        return stakeholder_type in self.visible_to


@dataclass
class ReportSchedule:
    """Report scheduling configuration."""
    schedule_id: str
    report_type: ReportType
    frequency: str  # "daily", "weekly", "biweekly", "monthly", "quarterly"
    day_of_week: Optional[int] = None  # 0=Monday
    day_of_month: Optional[int] = None
    time_of_day: str = "09:00"
    recipients: list[str] = field(default_factory=list)
    enabled: bool = True
    last_run: Optional[datetime] = None
    next_run: Optional[datetime] = None

    def calculate_next_run(self) -> datetime:
        """Calculate next scheduled run time."""
        now = datetime.now()
        hour, minute = map(int, self.time_of_day.split(':'))

        if self.frequency == "daily":
            next_run = now.replace(hour=hour, minute=minute, second=0)
            if next_run <= now:
                next_run += timedelta(days=1)

        elif self.frequency == "weekly":
            days_ahead = (self.day_of_week or 0) - now.weekday()
            if days_ahead <= 0:
                days_ahead += 7
            next_run = now + timedelta(days=days_ahead)
            next_run = next_run.replace(hour=hour, minute=minute, second=0)

        elif self.frequency == "biweekly":
            days_ahead = (self.day_of_week or 0) - now.weekday()
            if days_ahead <= 0:
                days_ahead += 14
            next_run = now + timedelta(days=days_ahead)
            next_run = next_run.replace(hour=hour, minute=minute, second=0)

        elif self.frequency == "monthly":
            day = self.day_of_month or 1
            if now.day >= day:
                month = now.month + 1
                year = now.year
                if month > 12:
                    month = 1
                    year += 1
            else:
                month = now.month
                year = now.year
            next_run = datetime(year, month, day, hour, minute)

        else:  # quarterly
            next_quarter_month = ((now.month - 1) // 3 + 1) * 3 + 1
            year = now.year
            if next_quarter_month > 12:
                next_quarter_month = 1
                year += 1
            next_run = datetime(year, next_quarter_month, 1, hour, minute)

        self.next_run = next_run
        return next_run


@dataclass
class Report:
    """Generated report."""
    report_id: str
    title: str
    report_type: ReportType
    generated_at: datetime
    period_start: datetime
    period_end: datetime
    sections: list[ReportSection] = field(default_factory=list)
    summary: str = ""
    kpis: list[KPIMetric] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def add_section(self, section: ReportSection) -> None:
        """Add a section to the report."""
        self.sections.append(section)
        self.sections.sort(key=lambda s: s.order)

    def get_sections_for(self, stakeholder_type: StakeholderType) -> list[ReportSection]:
        """Get sections visible to stakeholder type."""
        return [s for s in self.sections if s.is_visible_to(stakeholder_type)]

    def to_markdown(self) -> str:
        """Export report as Markdown."""
        lines = [
            f"# {self.title}",
            "",
            f"**Generated:** {self.generated_at.strftime('%Y-%m-%d %H:%M')}",
            f"**Period:** {self.period_start.strftime('%Y-%m-%d')} to {self.period_end.strftime('%Y-%m-%d')}",
            "",
            "## Executive Summary",
            "",
            self.summary,
            ""
        ]

        # Add KPIs
        if self.kpis:
            lines.extend([
                "## Key Metrics",
                "",
                "| Metric | Current | Target | Status | Trend |",
                "|--------|---------|--------|--------|-------|"
            ])
            for kpi in self.kpis:
                trend_arrow = {"up": "↑", "down": "↓", "stable": "→"}.get(kpi.trend, "")
                lines.append(
                    f"| {kpi.name} | {kpi.current_value} {kpi.unit} | "
                    f"{kpi.target_value} {kpi.unit} | {kpi.status.value} | "
                    f"{trend_arrow} {kpi.trend_percent:+.1f}% |"
                )
            lines.append("")

        # Add sections
        for section in self.sections:
            lines.extend([
                f"## {section.title}",
                "",
                section.content,
                ""
            ])

        return "\n".join(lines)

    def to_html(self) -> str:
        """Export report as HTML."""
        html = [
            "<!DOCTYPE html>",
            "<html><head>",
            "<style>",
            "body { font-family: Arial, sans-serif; max-width: 900px; margin: 0 auto; padding: 20px; }",
            "h1 { color: #333; border-bottom: 2px solid #007bff; padding-bottom: 10px; }",
            "h2 { color: #555; margin-top: 30px; }",
            ".metadata { color: #666; font-size: 0.9em; }",
            ".summary { background: #f8f9fa; padding: 15px; border-radius: 5px; }",
            "table { width: 100%; border-collapse: collapse; margin: 15px 0; }",
            "th, td { border: 1px solid #ddd; padding: 10px; text-align: left; }",
            "th { background: #007bff; color: white; }",
            ".status-on_track { color: green; }",
            ".status-at_risk { color: orange; }",
            ".status-off_track { color: red; }",
            ".status-exceeded { color: blue; }",
            "</style>",
            "</head><body>",
            f"<h1>{self.title}</h1>",
            f"<p class='metadata'>Generated: {self.generated_at.strftime('%Y-%m-%d %H:%M')}<br>",
            f"Period: {self.period_start.strftime('%Y-%m-%d')} to {self.period_end.strftime('%Y-%m-%d')}</p>",
            "<h2>Executive Summary</h2>",
            f"<div class='summary'>{self.summary}</div>"
        ]

        # Add KPIs
        if self.kpis:
            html.extend([
                "<h2>Key Metrics</h2>",
                "<table>",
                "<tr><th>Metric</th><th>Current</th><th>Target</th><th>Status</th><th>Trend</th></tr>"
            ])
            for kpi in self.kpis:
                trend_arrow = {"up": "↑", "down": "↓", "stable": "→"}.get(kpi.trend, "")
                html.append(
                    f"<tr><td>{kpi.name}</td>"
                    f"<td>{kpi.current_value} {kpi.unit}</td>"
                    f"<td>{kpi.target_value} {kpi.unit}</td>"
                    f"<td class='status-{kpi.status.value}'>{kpi.status.value.replace('_', ' ').title()}</td>"
                    f"<td>{trend_arrow} {kpi.trend_percent:+.1f}%</td></tr>"
                )
            html.append("</table>")

        # Add sections
        for section in self.sections:
            html.extend([
                f"<h2>{section.title}</h2>",
                f"<div>{section.content}</div>"
            ])

        html.extend(["</body></html>"])
        return "\n".join(html)


@dataclass
class ExecutiveSummary:
    """Executive summary data."""
    headline: str
    key_achievements: list[str]
    key_challenges: list[str]
    upcoming_milestones: list[dict[str, Any]]
    budget_status: dict[str, Any]
    overall_health: str  # "green", "yellow", "red"


@dataclass
class SprintReport:
    """Sprint report data."""
    sprint_number: int
    sprint_goal: str
    completed_stories: list[dict[str, Any]]
    incomplete_stories: list[dict[str, Any]]
    velocity: float
    planned_velocity: float
    blockers: list[str]
    team_capacity: float
    burndown_data: list[tuple[str, float]]


@dataclass
class ProgressUpdate:
    """Progress update data."""
    completed_items: list[str]
    in_progress_items: list[str]
    blocked_items: list[str]
    percent_complete: float
    on_track: bool
    notes: str


@dataclass
class RiskReport:
    """Risk report data."""
    risks: list[dict[str, Any]]
    new_risks: list[dict[str, Any]]
    mitigated_risks: list[dict[str, Any]]
    overall_risk_level: str


class KPITracker:
    """Tracks and manages KPIs."""

    def __init__(self) -> None:
        self.kpis: dict[str, KPIMetric] = {}
        self.thresholds: dict[str, dict[str, float]] = {}

    def register_kpi(
        self,
        name: str,
        description: str,
        target: float,
        unit: str = "",
        warning_threshold: float = 0.8,
        critical_threshold: float = 0.6
    ) -> KPIMetric:
        """Register a new KPI."""
        kpi_id = hashlib.md5(name.encode()).hexdigest()[:8]

        kpi = KPIMetric(
            kpi_id=kpi_id,
            name=name,
            description=description,
            current_value=0.0,
            target_value=target,
            unit=unit,
            trend="stable",
            trend_percent=0.0
        )

        self.kpis[kpi_id] = kpi
        self.thresholds[kpi_id] = {
            'warning': warning_threshold,
            'critical': critical_threshold
        }

        return kpi

    def update_kpi(self, name_or_id: str, value: float) -> Optional[KPIMetric]:
        """Update a KPI value."""
        kpi = self.get_kpi(name_or_id)
        if kpi:
            kpi.record_value(value)
            return kpi
        return None

    def get_kpi(self, name_or_id: str) -> Optional[KPIMetric]:
        """Get a KPI by name or ID."""
        if name_or_id in self.kpis:
            return self.kpis[name_or_id]

        for kpi in self.kpis.values():
            if kpi.name == name_or_id:
                return kpi
        return None

    def get_all_kpis(self) -> list[KPIMetric]:
        """Get all KPIs."""
        return list(self.kpis.values())

    def get_alerts(self) -> list[dict[str, Any]]:
        """Get KPIs that are at risk or off track."""
        alerts = []
        for kpi in self.kpis.values():
            if kpi.status in [KPIStatus.AT_RISK, KPIStatus.OFF_TRACK]:
                alerts.append({
                    'kpi': kpi.name,
                    'status': kpi.status.value,
                    'current': kpi.current_value,
                    'target': kpi.target_value,
                    'gap': kpi.target_value - kpi.current_value
                })
        return alerts

    def get_dashboard_data(self) -> dict[str, Any]:
        """Get data for KPI dashboard."""
        return {
            'total_kpis': len(self.kpis),
            'on_track': len([k for k in self.kpis.values()
                           if k.status == KPIStatus.ON_TRACK]),
            'at_risk': len([k for k in self.kpis.values()
                          if k.status == KPIStatus.AT_RISK]),
            'off_track': len([k for k in self.kpis.values()
                            if k.status == KPIStatus.OFF_TRACK]),
            'exceeded': len([k for k in self.kpis.values()
                           if k.status == KPIStatus.EXCEEDED]),
            'kpis': [
                {
                    'name': k.name,
                    'current': k.current_value,
                    'target': k.target_value,
                    'unit': k.unit,
                    'status': k.status.value,
                    'progress': k.progress_percent,
                    'trend': k.trend,
                    'trend_percent': k.trend_percent
                }
                for k in self.kpis.values()
            ]
        }


class VisualizationEngine:
    """Generates visualizations for reports."""

    def __init__(self) -> None:
        self.chart_configs: dict[str, dict[str, Any]] = {}

    def create_bar_chart_data(
        self,
        labels: list[str],
        values: list[float],
        title: str = ""
    ) -> dict[str, Any]:
        """Create bar chart data structure."""
        return {
            'type': 'bar',
            'title': title,
            'data': {
                'labels': labels,
                'datasets': [{
                    'data': values,
                    'backgroundColor': self._generate_colors(len(values))
                }]
            }
        }

    def create_line_chart_data(
        self,
        labels: list[str],
        datasets: list[dict[str, Any]],
        title: str = ""
    ) -> dict[str, Any]:
        """Create line chart data structure."""
        colors = self._generate_colors(len(datasets))
        for i, ds in enumerate(datasets):
            ds['borderColor'] = colors[i]
            ds['fill'] = False

        return {
            'type': 'line',
            'title': title,
            'data': {
                'labels': labels,
                'datasets': datasets
            }
        }

    def create_pie_chart_data(
        self,
        labels: list[str],
        values: list[float],
        title: str = ""
    ) -> dict[str, Any]:
        """Create pie chart data structure."""
        return {
            'type': 'pie',
            'title': title,
            'data': {
                'labels': labels,
                'datasets': [{
                    'data': values,
                    'backgroundColor': self._generate_colors(len(values))
                }]
            }
        }

    def create_burndown_chart(
        self,
        dates: list[str],
        ideal: list[float],
        actual: list[float]
    ) -> dict[str, Any]:
        """Create sprint burndown chart."""
        return self.create_line_chart_data(
            labels=dates,
            datasets=[
                {'label': 'Ideal', 'data': ideal},
                {'label': 'Actual', 'data': actual}
            ],
            title='Sprint Burndown'
        )

    def create_velocity_chart(
        self,
        sprints: list[str],
        velocity: list[float],
        committed: list[float]
    ) -> dict[str, Any]:
        """Create velocity trend chart."""
        return {
            'type': 'bar',
            'title': 'Velocity Trend',
            'data': {
                'labels': sprints,
                'datasets': [
                    {'label': 'Completed', 'data': velocity, 'backgroundColor': '#28a745'},
                    {'label': 'Committed', 'data': committed, 'backgroundColor': '#6c757d'}
                ]
            }
        }

    def create_kpi_gauge(self, kpi: KPIMetric) -> dict[str, Any]:
        """Create KPI gauge visualization."""
        return {
            'type': 'gauge',
            'title': kpi.name,
            'data': {
                'value': kpi.current_value,
                'min': 0,
                'max': kpi.target_value * 1.2,
                'target': kpi.target_value,
                'thresholds': {
                    'red': kpi.target_value * 0.6,
                    'yellow': kpi.target_value * 0.8,
                    'green': kpi.target_value
                }
            }
        }

    def _generate_colors(self, count: int) -> list[str]:
        """Generate chart colors."""
        base_colors = [
            '#007bff', '#28a745', '#ffc107', '#dc3545',
            '#17a2b8', '#6f42c1', '#fd7e14', '#20c997'
        ]
        colors = []
        for i in range(count):
            colors.append(base_colors[i % len(base_colors)])
        return colors


class ReportGenerator:
    """Generates various report types."""

    def __init__(
        self,
        kpi_tracker: KPITracker,
        viz_engine: VisualizationEngine
    ) -> None:
        self.kpi_tracker = kpi_tracker
        self.viz_engine = viz_engine
        self.templates: dict[ReportType, Callable] = {}

    def generate_executive_summary(
        self,
        data: ExecutiveSummary,
        period_start: datetime,
        period_end: datetime
    ) -> Report:
        """Generate executive summary report."""
        report_id = hashlib.md5(
            f"exec_{datetime.now().isoformat()}".encode()
        ).hexdigest()[:12]

        report = Report(
            report_id=report_id,
            title="Executive Summary",
            report_type=ReportType.EXECUTIVE_SUMMARY,
            generated_at=datetime.now(),
            period_start=period_start,
            period_end=period_end,
            summary=data.headline,
            kpis=self.kpi_tracker.get_all_kpis()
        )

        # Health status section
        health_color = {"green": "🟢", "yellow": "🟡", "red": "🔴"}.get(
            data.overall_health, "⚪"
        )
        report.add_section(ReportSection(
            section_id="health",
            title="Project Health",
            content=f"{health_color} Overall Status: {data.overall_health.upper()}",
            order=1,
            section_type="text"
        ))

        # Achievements
        achievements = "\n".join(f"- {a}" for a in data.key_achievements)
        report.add_section(ReportSection(
            section_id="achievements",
            title="Key Achievements",
            content=achievements,
            order=2,
            section_type="list"
        ))

        # Challenges
        challenges = "\n".join(f"- {c}" for c in data.key_challenges)
        report.add_section(ReportSection(
            section_id="challenges",
            title="Key Challenges",
            content=challenges,
            order=3,
            section_type="list"
        ))

        # Milestones
        milestone_table = "| Milestone | Due Date | Status |\n|-----------|----------|--------|\n"
        for m in data.upcoming_milestones:
            milestone_table += f"| {m.get('name', '')} | {m.get('due', '')} | {m.get('status', '')} |\n"
        report.add_section(ReportSection(
            section_id="milestones",
            title="Upcoming Milestones",
            content=milestone_table,
            order=4,
            section_type="table"
        ))

        # Budget status (executives only)
        budget = data.budget_status
        budget_content = (
            f"**Allocated:** ${budget.get('allocated', 0):,.0f}\n"
            f"**Spent:** ${budget.get('spent', 0):,.0f}\n"
            f"**Remaining:** ${budget.get('remaining', 0):,.0f}\n"
            f"**Burn Rate:** ${budget.get('burn_rate', 0):,.0f}/week"
        )
        report.add_section(ReportSection(
            section_id="budget",
            title="Budget Status",
            content=budget_content,
            order=5,
            section_type="text",
            visible_to=[StakeholderType.EXECUTIVE, StakeholderType.INVESTOR]
        ))

        return report

    def generate_sprint_report(
        self,
        data: SprintReport,
        period_start: datetime,
        period_end: datetime
    ) -> Report:
        """Generate sprint report."""
        report_id = hashlib.md5(
            f"sprint_{data.sprint_number}_{datetime.now().isoformat()}".encode()
        ).hexdigest()[:12]

        velocity_pct = (data.velocity / data.planned_velocity * 100) if data.planned_velocity else 0
        summary = (
            f"Sprint {data.sprint_number} completed with {velocity_pct:.0f}% velocity "
            f"({data.velocity:.0f} of {data.planned_velocity:.0f} points). "
            f"Goal: {data.sprint_goal}"
        )

        report = Report(
            report_id=report_id,
            title=f"Sprint {data.sprint_number} Report",
            report_type=ReportType.SPRINT_REPORT,
            generated_at=datetime.now(),
            period_start=period_start,
            period_end=period_end,
            summary=summary
        )

        # Sprint metrics
        metrics = (
            f"**Velocity:** {data.velocity:.0f} / {data.planned_velocity:.0f} points\n"
            f"**Team Capacity:** {data.team_capacity:.0f}%\n"
            f"**Completed Stories:** {len(data.completed_stories)}\n"
            f"**Incomplete Stories:** {len(data.incomplete_stories)}"
        )
        report.add_section(ReportSection(
            section_id="metrics",
            title="Sprint Metrics",
            content=metrics,
            order=1,
            section_type="text"
        ))

        # Completed work
        completed = "| Story | Points | Assignee |\n|-------|--------|----------|\n"
        for story in data.completed_stories:
            completed += f"| {story.get('title', '')} | {story.get('points', 0)} | {story.get('assignee', '')} |\n"
        report.add_section(ReportSection(
            section_id="completed",
            title="Completed Stories",
            content=completed,
            order=2,
            section_type="table"
        ))

        # Incomplete work
        if data.incomplete_stories:
            incomplete = "| Story | Points | Reason |\n|-------|--------|--------|\n"
            for story in data.incomplete_stories:
                incomplete += f"| {story.get('title', '')} | {story.get('points', 0)} | {story.get('reason', '')} |\n"
            report.add_section(ReportSection(
                section_id="incomplete",
                title="Incomplete Stories",
                content=incomplete,
                order=3,
                section_type="table"
            ))

        # Blockers
        if data.blockers:
            blockers = "\n".join(f"- ⚠️ {b}" for b in data.blockers)
            report.add_section(ReportSection(
                section_id="blockers",
                title="Blockers",
                content=blockers,
                order=4,
                section_type="list"
            ))

        # Burndown chart data
        chart_data = self.viz_engine.create_burndown_chart(
            dates=[d for d, _ in data.burndown_data],
            ideal=[],  # Would calculate ideal line
            actual=[v for _, v in data.burndown_data]
        )
        report.add_section(ReportSection(
            section_id="burndown",
            title="Burndown Chart",
            content="See attached burndown chart",
            order=5,
            section_type="chart",
            data=chart_data
        ))

        return report

    def generate_progress_update(
        self,
        data: ProgressUpdate,
        period_start: datetime,
        period_end: datetime
    ) -> Report:
        """Generate progress update report."""
        report_id = hashlib.md5(
            f"progress_{datetime.now().isoformat()}".encode()
        ).hexdigest()[:12]

        status = "✅ On Track" if data.on_track else "⚠️ At Risk"
        summary = (
            f"{status} - {data.percent_complete:.0f}% Complete. {data.notes}"
        )

        report = Report(
            report_id=report_id,
            title="Progress Update",
            report_type=ReportType.PROGRESS_UPDATE,
            generated_at=datetime.now(),
            period_start=period_start,
            period_end=period_end,
            summary=summary
        )

        # Progress bar visualization
        filled = int(data.percent_complete / 5)
        empty = 20 - filled
        bar = f"[{'█' * filled}{'░' * empty}] {data.percent_complete:.0f}%"
        report.add_section(ReportSection(
            section_id="progress",
            title="Overall Progress",
            content=bar,
            order=1,
            section_type="text"
        ))

        # Completed items
        if data.completed_items:
            completed = "\n".join(f"- ✅ {item}" for item in data.completed_items)
            report.add_section(ReportSection(
                section_id="completed",
                title="Completed This Period",
                content=completed,
                order=2,
                section_type="list"
            ))

        # In progress
        if data.in_progress_items:
            in_progress = "\n".join(f"- 🔄 {item}" for item in data.in_progress_items)
            report.add_section(ReportSection(
                section_id="in_progress",
                title="In Progress",
                content=in_progress,
                order=3,
                section_type="list"
            ))

        # Blocked items
        if data.blocked_items:
            blocked = "\n".join(f"- 🚫 {item}" for item in data.blocked_items)
            report.add_section(ReportSection(
                section_id="blocked",
                title="Blocked Items",
                content=blocked,
                order=4,
                section_type="list"
            ))

        return report

    def generate_risk_report(
        self,
        data: RiskReport,
        period_start: datetime,
        period_end: datetime
    ) -> Report:
        """Generate risk report."""
        report_id = hashlib.md5(
            f"risk_{datetime.now().isoformat()}".encode()
        ).hexdigest()[:12]

        risk_emoji = {"low": "🟢", "medium": "🟡", "high": "🔴"}.get(
            data.overall_risk_level, "⚪"
        )
        summary = f"{risk_emoji} Overall Risk Level: {data.overall_risk_level.upper()}"

        report = Report(
            report_id=report_id,
            title="Risk Report",
            report_type=ReportType.RISK_REPORT,
            generated_at=datetime.now(),
            period_start=period_start,
            period_end=period_end,
            summary=summary
        )

        # Risk summary
        report.add_section(ReportSection(
            section_id="summary",
            title="Risk Summary",
            content=(
                f"**Total Active Risks:** {len(data.risks)}\n"
                f"**New Risks:** {len(data.new_risks)}\n"
                f"**Mitigated Risks:** {len(data.mitigated_risks)}"
            ),
            order=1,
            section_type="text"
        ))

        # Active risks table
        if data.risks:
            risk_table = "| Risk | Impact | Probability | Mitigation |\n"
            risk_table += "|------|--------|-------------|------------|\n"
            for risk in data.risks:
                risk_table += (
                    f"| {risk.get('description', '')} | "
                    f"{risk.get('impact', '')} | "
                    f"{risk.get('probability', '')} | "
                    f"{risk.get('mitigation', '')} |\n"
                )
            report.add_section(ReportSection(
                section_id="active_risks",
                title="Active Risks",
                content=risk_table,
                order=2,
                section_type="table"
            ))

        # New risks
        if data.new_risks:
            new_risks = "\n".join(
                f"- 🆕 {r.get('description', '')} (Impact: {r.get('impact', '')})"
                for r in data.new_risks
            )
            report.add_section(ReportSection(
                section_id="new_risks",
                title="New Risks This Period",
                content=new_risks,
                order=3,
                section_type="list"
            ))

        # Mitigated risks
        if data.mitigated_risks:
            mitigated = "\n".join(
                f"- ✅ {r.get('description', '')}"
                for r in data.mitigated_risks
            )
            report.add_section(ReportSection(
                section_id="mitigated",
                title="Mitigated Risks",
                content=mitigated,
                order=4,
                section_type="list"
            ))

        return report


class StakeholderReportEngine:
    """
    Main engine for automated stakeholder reports.

    Generates executive summaries, sprint reports, and stakeholder-specific
    views with KPI tracking and visualizations.
    """

    def __init__(self) -> None:
        self.stakeholders: dict[str, Stakeholder] = {}
        self.kpi_tracker = KPITracker()
        self.viz_engine = VisualizationEngine()
        self.report_generator = ReportGenerator(self.kpi_tracker, self.viz_engine)
        self.schedules: dict[str, ReportSchedule] = {}
        self.generated_reports: list[Report] = []

    def register_stakeholder(
        self,
        name: str,
        role: str,
        stakeholder_type: StakeholderType,
        email: Optional[str] = None,
        subscriptions: Optional[list[ReportType]] = None
    ) -> Stakeholder:
        """Register a stakeholder."""
        stakeholder_id = hashlib.md5(f"{name}_{role}".encode()).hexdigest()[:8]

        stakeholder = Stakeholder(
            stakeholder_id=stakeholder_id,
            name=name,
            role=role,
            stakeholder_type=stakeholder_type,
            email=email,
            subscriptions=subscriptions or []
        )

        self.stakeholders[stakeholder_id] = stakeholder
        return stakeholder

    def register_kpi(
        self,
        name: str,
        description: str,
        target: float,
        unit: str = ""
    ) -> KPIMetric:
        """Register a KPI for tracking."""
        return self.kpi_tracker.register_kpi(name, description, target, unit)

    def update_kpi(self, name: str, value: float) -> Optional[KPIMetric]:
        """Update a KPI value."""
        return self.kpi_tracker.update_kpi(name, value)

    def schedule_report(
        self,
        report_type: ReportType,
        frequency: str,
        recipients: list[str],
        day_of_week: Optional[int] = None,
        time_of_day: str = "09:00"
    ) -> ReportSchedule:
        """Schedule a recurring report."""
        schedule_id = hashlib.md5(
            f"{report_type.value}_{frequency}".encode()
        ).hexdigest()[:8]

        schedule = ReportSchedule(
            schedule_id=schedule_id,
            report_type=report_type,
            frequency=frequency,
            day_of_week=day_of_week,
            time_of_day=time_of_day,
            recipients=recipients
        )
        schedule.calculate_next_run()

        self.schedules[schedule_id] = schedule
        return schedule

    def generate_report(
        self,
        report_type: ReportType,
        data: Any,
        period_start: Optional[datetime] = None,
        period_end: Optional[datetime] = None
    ) -> Report:
        """Generate a report of the specified type."""
        if period_end is None:
            period_end = datetime.now()
        if period_start is None:
            period_start = period_end - timedelta(days=7)

        if report_type == ReportType.EXECUTIVE_SUMMARY:
            report = self.report_generator.generate_executive_summary(
                data, period_start, period_end
            )
        elif report_type == ReportType.SPRINT_REPORT:
            report = self.report_generator.generate_sprint_report(
                data, period_start, period_end
            )
        elif report_type == ReportType.PROGRESS_UPDATE:
            report = self.report_generator.generate_progress_update(
                data, period_start, period_end
            )
        elif report_type == ReportType.RISK_REPORT:
            report = self.report_generator.generate_risk_report(
                data, period_start, period_end
            )
        else:
            raise ValueError(f"Unsupported report type: {report_type}")

        self.generated_reports.append(report)
        return report

    def get_report_for_stakeholder(
        self,
        report: Report,
        stakeholder_id: str
    ) -> Report:
        """Filter report content for specific stakeholder."""
        stakeholder = self.stakeholders.get(stakeholder_id)
        if not stakeholder:
            return report

        # Create filtered copy
        filtered = Report(
            report_id=report.report_id,
            title=report.title,
            report_type=report.report_type,
            generated_at=report.generated_at,
            period_start=report.period_start,
            period_end=report.period_end,
            summary=report.summary,
            kpis=report.kpis,
            metadata=report.metadata
        )

        # Filter sections
        filtered.sections = report.get_sections_for(stakeholder.stakeholder_type)

        return filtered

    def get_due_schedules(self) -> list[ReportSchedule]:
        """Get schedules that are due for execution."""
        now = datetime.now()
        due = []

        for schedule in self.schedules.values():
            if schedule.enabled and schedule.next_run and schedule.next_run <= now:
                due.append(schedule)

        return due

    def get_kpi_dashboard(self) -> dict[str, Any]:
        """Get KPI dashboard data."""
        return self.kpi_tracker.get_dashboard_data()

    def get_kpi_alerts(self) -> list[dict[str, Any]]:
        """Get KPI alerts for at-risk or off-track metrics."""
        return self.kpi_tracker.get_alerts()

    def export_report(
        self,
        report: Report,
        format: str = "markdown"
    ) -> str:
        """Export report to specified format."""
        if format == "markdown":
            return report.to_markdown()
        elif format == "html":
            return report.to_html()
        elif format == "json":
            return json.dumps({
                'report_id': report.report_id,
                'title': report.title,
                'type': report.report_type.value,
                'generated_at': report.generated_at.isoformat(),
                'period_start': report.period_start.isoformat(),
                'period_end': report.period_end.isoformat(),
                'summary': report.summary,
                'sections': [
                    {
                        'title': s.title,
                        'content': s.content,
                        'type': s.section_type
                    }
                    for s in report.sections
                ],
                'kpis': [
                    {
                        'name': k.name,
                        'current': k.current_value,
                        'target': k.target_value,
                        'status': k.status.value
                    }
                    for k in report.kpis
                ]
            }, indent=2)
        else:
            raise ValueError(f"Unsupported format: {format}")

    def get_recent_reports(
        self,
        count: int = 10,
        report_type: Optional[ReportType] = None
    ) -> list[Report]:
        """Get recent generated reports."""
        reports = self.generated_reports
        if report_type:
            reports = [r for r in reports if r.report_type == report_type]
        return sorted(reports, key=lambda r: r.generated_at, reverse=True)[:count]


# Global instance
stakeholder_report_engine = StakeholderReportEngine()
