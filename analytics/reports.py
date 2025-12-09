"""
Report Builder

Generate and schedule business reports in various formats.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Union
from datetime import datetime, timedelta
from enum import Enum
import uuid
import asyncio


class ReportFormat(Enum):
    """Output formats for reports."""
    PDF = "pdf"
    HTML = "html"
    EXCEL = "excel"
    CSV = "csv"
    JSON = "json"
    MARKDOWN = "markdown"


class ReportFrequency(Enum):
    """Schedule frequency for reports."""
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"
    ON_DEMAND = "on_demand"


class SectionType(Enum):
    """Types of report sections."""
    HEADER = "header"
    SUMMARY = "summary"
    TABLE = "table"
    CHART = "chart"
    TEXT = "text"
    METRICS = "metrics"
    FOOTER = "footer"


@dataclass
class ReportSection:
    """A section of a report."""
    id: str
    section_type: SectionType
    title: str = ""
    content: Any = None

    # Data configuration
    query: str = ""
    data: Optional[Any] = None

    # Formatting
    style: Dict[str, Any] = field(default_factory=dict)
    page_break_before: bool = False
    page_break_after: bool = False


@dataclass
class ReportTemplate:
    """Template for generating reports."""
    id: str
    name: str
    description: str = ""

    # Sections
    sections: List[ReportSection] = field(default_factory=list)

    # Styling
    header_template: str = ""
    footer_template: str = ""
    css_styles: str = ""

    # Parameters
    parameters: Dict[str, Any] = field(default_factory=dict)

    # Metadata
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class Report:
    """A generated report."""
    id: str
    template_id: str
    name: str

    # Content
    sections: List[ReportSection] = field(default_factory=list)
    format: ReportFormat = ReportFormat.HTML

    # Output
    content: Optional[bytes] = None
    file_path: Optional[str] = None

    # Metadata
    generated_at: datetime = field(default_factory=datetime.now)
    parameters: Dict[str, Any] = field(default_factory=dict)
    execution_time_ms: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "template_id": self.template_id,
            "name": self.name,
            "format": self.format.value,
            "generated_at": self.generated_at.isoformat(),
            "parameters": self.parameters,
            "execution_time_ms": self.execution_time_ms,
        }


@dataclass
class ReportSchedule:
    """Schedule for automated report generation."""
    id: str
    template_id: str
    name: str

    # Schedule
    frequency: ReportFrequency
    day_of_week: Optional[int] = None  # 0=Monday for weekly
    day_of_month: Optional[int] = None  # 1-31 for monthly
    time_of_day: str = "08:00"  # HH:MM

    # Output
    format: ReportFormat = ReportFormat.PDF
    recipients: List[str] = field(default_factory=list)  # Email addresses
    storage_path: Optional[str] = None

    # Parameters
    parameters: Dict[str, Any] = field(default_factory=dict)

    # State
    enabled: bool = True
    last_run: Optional[datetime] = None
    next_run: Optional[datetime] = None
    run_count: int = 0


class ReportBuilder:
    """
    Builder for creating report templates and reports.

    Provides a fluent interface for constructing reports
    with various sections and data.
    """

    def __init__(self, name: str, description: str = ""):
        self._template = ReportTemplate(
            id=str(uuid.uuid4()),
            name=name,
            description=description
        )

    def add_header(
        self,
        title: str,
        subtitle: str = "",
        logo_url: Optional[str] = None
    ) -> 'ReportBuilder':
        """Add a header section."""
        section = ReportSection(
            id=str(uuid.uuid4()),
            section_type=SectionType.HEADER,
            title=title,
            content={
                "subtitle": subtitle,
                "logo_url": logo_url,
                "date": datetime.now().isoformat()
            }
        )
        self._template.sections.append(section)
        return self

    def add_summary(
        self,
        title: str,
        content: str,
        metrics: Optional[Dict[str, Any]] = None
    ) -> 'ReportBuilder':
        """Add an executive summary section."""
        section = ReportSection(
            id=str(uuid.uuid4()),
            section_type=SectionType.SUMMARY,
            title=title,
            content={
                "text": content,
                "metrics": metrics or {}
            }
        )
        self._template.sections.append(section)
        return self

    def add_table(
        self,
        title: str,
        query: str,
        columns: List[Dict[str, Any]],
        style: Optional[Dict[str, Any]] = None
    ) -> 'ReportBuilder':
        """Add a data table section."""
        section = ReportSection(
            id=str(uuid.uuid4()),
            section_type=SectionType.TABLE,
            title=title,
            query=query,
            content={"columns": columns},
            style=style or {}
        )
        self._template.sections.append(section)
        return self

    def add_chart(
        self,
        title: str,
        query: str,
        chart_type: str,
        x_field: str,
        y_field: str,
        series: Optional[List[str]] = None
    ) -> 'ReportBuilder':
        """Add a chart section."""
        section = ReportSection(
            id=str(uuid.uuid4()),
            section_type=SectionType.CHART,
            title=title,
            query=query,
            content={
                "chart_type": chart_type,
                "x_field": x_field,
                "y_field": y_field,
                "series": series or []
            }
        )
        self._template.sections.append(section)
        return self

    def add_metrics(
        self,
        title: str,
        metrics: List[Dict[str, Any]]
    ) -> 'ReportBuilder':
        """Add a metrics section."""
        section = ReportSection(
            id=str(uuid.uuid4()),
            section_type=SectionType.METRICS,
            title=title,
            content={"metrics": metrics}
        )
        self._template.sections.append(section)
        return self

    def add_text(
        self,
        title: str,
        content: str,
        is_markdown: bool = False
    ) -> 'ReportBuilder':
        """Add a text/narrative section."""
        section = ReportSection(
            id=str(uuid.uuid4()),
            section_type=SectionType.TEXT,
            title=title,
            content={
                "text": content,
                "is_markdown": is_markdown
            }
        )
        self._template.sections.append(section)
        return self

    def add_footer(
        self,
        content: str,
        include_page_numbers: bool = True
    ) -> 'ReportBuilder':
        """Add a footer section."""
        section = ReportSection(
            id=str(uuid.uuid4()),
            section_type=SectionType.FOOTER,
            content={
                "text": content,
                "page_numbers": include_page_numbers
            }
        )
        self._template.sections.append(section)
        return self

    def page_break(self) -> 'ReportBuilder':
        """Add a page break."""
        if self._template.sections:
            self._template.sections[-1].page_break_after = True
        return self

    def set_parameter(self, name: str, default_value: Any) -> 'ReportBuilder':
        """Set a template parameter."""
        self._template.parameters[name] = default_value
        return self

    def set_styles(self, css: str) -> 'ReportBuilder':
        """Set custom CSS styles."""
        self._template.css_styles = css
        return self

    def build(self) -> ReportTemplate:
        """Build the report template."""
        self._template.updated_at = datetime.now()
        return self._template


class ReportGenerator:
    """
    Generates reports from templates.

    Handles data fetching, formatting, and output generation.
    """

    def __init__(self, db_pool=None):
        self.db = db_pool
        self._renderers: Dict[ReportFormat, Callable] = {}
        self._setup_renderers()

    def _setup_renderers(self) -> None:
        """Set up format renderers."""
        self._renderers[ReportFormat.HTML] = self._render_html
        self._renderers[ReportFormat.JSON] = self._render_json
        self._renderers[ReportFormat.CSV] = self._render_csv
        self._renderers[ReportFormat.MARKDOWN] = self._render_markdown

    async def generate(
        self,
        template: ReportTemplate,
        format: ReportFormat = ReportFormat.HTML,
        parameters: Optional[Dict[str, Any]] = None
    ) -> Report:
        """Generate a report from template."""
        import time
        start_time = time.time()

        # Merge parameters
        params = {**template.parameters, **(parameters or {})}

        # Create report
        report = Report(
            id=str(uuid.uuid4()),
            template_id=template.id,
            name=template.name,
            format=format,
            parameters=params
        )

        # Fetch data for sections
        for section in template.sections:
            populated = await self._populate_section(section, params)
            report.sections.append(populated)

        # Render output
        renderer = self._renderers.get(format)
        if renderer:
            report.content = await renderer(report)

        report.execution_time_ms = (time.time() - start_time) * 1000

        return report

    async def _populate_section(
        self,
        section: ReportSection,
        parameters: Dict[str, Any]
    ) -> ReportSection:
        """Populate section with data."""
        populated = ReportSection(
            id=section.id,
            section_type=section.section_type,
            title=section.title,
            content=section.content,
            style=section.style,
            page_break_before=section.page_break_before,
            page_break_after=section.page_break_after
        )

        if section.query and self.db:
            # Substitute parameters in query
            query = section.query
            for key, value in parameters.items():
                query = query.replace(f"${{{key}}}", str(value))

            # Execute query
            try:
                async with self.db.acquire() as conn:
                    rows = await conn.fetch(query)
                    populated.data = [dict(row) for row in rows]
            except Exception as e:
                populated.data = {"error": str(e)}

        return populated

    async def _render_html(self, report: Report) -> bytes:
        """Render report as HTML."""
        html_parts = [
            "<!DOCTYPE html>",
            "<html><head>",
            "<meta charset='utf-8'>",
            f"<title>{report.name}</title>",
            "<style>",
            self._default_css(),
            "</style>",
            "</head><body>",
        ]

        for section in report.sections:
            html_parts.append(self._render_section_html(section))

        html_parts.extend(["</body></html>"])

        return "\n".join(html_parts).encode('utf-8')

    def _render_section_html(self, section: ReportSection) -> str:
        """Render a section as HTML."""
        html = []

        if section.page_break_before:
            html.append("<div class='page-break'></div>")

        if section.section_type == SectionType.HEADER:
            html.append(f"<header><h1>{section.title}</h1>")
            if section.content.get("subtitle"):
                html.append(f"<h2>{section.content['subtitle']}</h2>")
            html.append("</header>")

        elif section.section_type == SectionType.SUMMARY:
            html.append(f"<section class='summary'><h2>{section.title}</h2>")
            html.append(f"<p>{section.content.get('text', '')}</p>")
            if section.content.get("metrics"):
                html.append("<div class='metrics'>")
                for name, value in section.content["metrics"].items():
                    html.append(f"<div class='metric'><span>{name}</span><strong>{value}</strong></div>")
                html.append("</div>")
            html.append("</section>")

        elif section.section_type == SectionType.TABLE:
            html.append(f"<section class='table-section'><h2>{section.title}</h2>")
            html.append("<table><thead><tr>")

            columns = section.content.get("columns", [])
            for col in columns:
                html.append(f"<th>{col.get('header', col.get('field', ''))}</th>")
            html.append("</tr></thead><tbody>")

            if section.data:
                for row in section.data:
                    html.append("<tr>")
                    for col in columns:
                        field = col.get('field')
                        value = row.get(field, '')
                        html.append(f"<td>{value}</td>")
                    html.append("</tr>")

            html.append("</tbody></table></section>")

        elif section.section_type == SectionType.METRICS:
            html.append(f"<section class='metrics-section'><h2>{section.title}</h2>")
            html.append("<div class='metrics-grid'>")
            for metric in section.content.get("metrics", []):
                html.append(f"<div class='metric-card'>")
                html.append(f"<span class='label'>{metric.get('label', '')}</span>")
                html.append(f"<span class='value'>{metric.get('value', '')}</span>")
                if metric.get('trend'):
                    html.append(f"<span class='trend'>{metric['trend']}</span>")
                html.append("</div>")
            html.append("</div></section>")

        elif section.section_type == SectionType.TEXT:
            html.append(f"<section class='text-section'><h2>{section.title}</h2>")
            html.append(f"<div class='content'>{section.content.get('text', '')}</div>")
            html.append("</section>")

        elif section.section_type == SectionType.FOOTER:
            html.append("<footer>")
            html.append(f"<p>{section.content.get('text', '')}</p>")
            html.append("</footer>")

        if section.page_break_after:
            html.append("<div class='page-break'></div>")

        return "\n".join(html)

    def _default_css(self) -> str:
        """Default CSS styles for HTML reports."""
        return """
            body { font-family: Arial, sans-serif; margin: 40px; }
            header { border-bottom: 2px solid #333; margin-bottom: 20px; padding-bottom: 10px; }
            h1 { margin: 0; color: #333; }
            h2 { color: #666; font-weight: normal; }
            section { margin: 20px 0; }
            table { width: 100%; border-collapse: collapse; }
            th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
            th { background-color: #f5f5f5; }
            .metrics-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 20px; }
            .metric-card { background: #f9f9f9; padding: 20px; border-radius: 8px; text-align: center; }
            .metric-card .label { display: block; color: #666; font-size: 14px; }
            .metric-card .value { display: block; font-size: 24px; font-weight: bold; color: #333; }
            .page-break { page-break-after: always; }
            footer { margin-top: 40px; padding-top: 20px; border-top: 1px solid #ddd; color: #666; }
        """

    async def _render_json(self, report: Report) -> bytes:
        """Render report as JSON."""
        import json

        data = {
            "report": report.to_dict(),
            "sections": []
        }

        for section in report.sections:
            section_data = {
                "id": section.id,
                "type": section.section_type.value,
                "title": section.title,
                "content": section.content,
                "data": section.data
            }
            data["sections"].append(section_data)

        return json.dumps(data, indent=2, default=str).encode('utf-8')

    async def _render_csv(self, report: Report) -> bytes:
        """Render report as CSV (tables only)."""
        import csv
        import io

        output = io.StringIO()
        writer = csv.writer(output)

        for section in report.sections:
            if section.section_type == SectionType.TABLE and section.data:
                # Write section header
                writer.writerow([section.title])
                writer.writerow([])

                # Write column headers
                columns = section.content.get("columns", [])
                headers = [col.get('header', col.get('field', '')) for col in columns]
                writer.writerow(headers)

                # Write data rows
                for row in section.data:
                    values = [row.get(col.get('field'), '') for col in columns]
                    writer.writerow(values)

                writer.writerow([])

        return output.getvalue().encode('utf-8')

    async def _render_markdown(self, report: Report) -> bytes:
        """Render report as Markdown."""
        lines = [f"# {report.name}", ""]

        for section in report.sections:
            if section.section_type == SectionType.HEADER:
                lines.append(f"## {section.title}")
                if section.content.get("subtitle"):
                    lines.append(f"*{section.content['subtitle']}*")
                lines.append("")

            elif section.section_type == SectionType.SUMMARY:
                lines.append(f"## {section.title}")
                lines.append(section.content.get("text", ""))
                lines.append("")

            elif section.section_type == SectionType.TABLE:
                lines.append(f"## {section.title}")
                columns = section.content.get("columns", [])

                if columns:
                    headers = [col.get('header', col.get('field', '')) for col in columns]
                    lines.append("| " + " | ".join(headers) + " |")
                    lines.append("| " + " | ".join(["---"] * len(headers)) + " |")

                    if section.data:
                        for row in section.data:
                            values = [str(row.get(col.get('field'), '')) for col in columns]
                            lines.append("| " + " | ".join(values) + " |")

                lines.append("")

            elif section.section_type == SectionType.TEXT:
                lines.append(f"## {section.title}")
                lines.append(section.content.get("text", ""))
                lines.append("")

        return "\n".join(lines).encode('utf-8')


class ReportScheduler:
    """
    Schedules and manages automated report generation.
    """

    def __init__(self, generator: ReportGenerator):
        self.generator = generator
        self._schedules: Dict[str, ReportSchedule] = {}
        self._templates: Dict[str, ReportTemplate] = {}
        self._running = False
        self._task: Optional[asyncio.Task] = None

    async def start(self) -> None:
        """Start the scheduler."""
        self._running = True
        self._task = asyncio.create_task(self._scheduler_loop())

    async def stop(self) -> None:
        """Stop the scheduler."""
        self._running = False
        if self._task:
            self._task.cancel()

    def register_template(self, template: ReportTemplate) -> None:
        """Register a report template."""
        self._templates[template.id] = template

    def create_schedule(
        self,
        template_id: str,
        name: str,
        frequency: ReportFrequency,
        format: ReportFormat = ReportFormat.PDF,
        recipients: Optional[List[str]] = None,
        **kwargs
    ) -> ReportSchedule:
        """Create a new report schedule."""
        schedule = ReportSchedule(
            id=str(uuid.uuid4()),
            template_id=template_id,
            name=name,
            frequency=frequency,
            format=format,
            recipients=recipients or [],
            **kwargs
        )

        schedule.next_run = self._calculate_next_run(schedule)
        self._schedules[schedule.id] = schedule

        return schedule

    def _calculate_next_run(self, schedule: ReportSchedule) -> datetime:
        """Calculate next run time."""
        now = datetime.now()
        hour, minute = map(int, schedule.time_of_day.split(':'))

        if schedule.frequency == ReportFrequency.DAILY:
            next_run = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if next_run <= now:
                next_run += timedelta(days=1)

        elif schedule.frequency == ReportFrequency.WEEKLY:
            days_ahead = schedule.day_of_week - now.weekday()
            if days_ahead <= 0:
                days_ahead += 7
            next_run = now + timedelta(days=days_ahead)
            next_run = next_run.replace(hour=hour, minute=minute, second=0, microsecond=0)

        elif schedule.frequency == ReportFrequency.MONTHLY:
            next_run = now.replace(
                day=schedule.day_of_month or 1,
                hour=hour,
                minute=minute,
                second=0,
                microsecond=0
            )
            if next_run <= now:
                if now.month == 12:
                    next_run = next_run.replace(year=now.year + 1, month=1)
                else:
                    next_run = next_run.replace(month=now.month + 1)

        else:
            next_run = now + timedelta(days=1)

        return next_run

    async def _scheduler_loop(self) -> None:
        """Main scheduler loop."""
        while self._running:
            try:
                now = datetime.now()

                for schedule in list(self._schedules.values()):
                    if not schedule.enabled:
                        continue

                    if schedule.next_run and schedule.next_run <= now:
                        await self._run_schedule(schedule)

                await asyncio.sleep(60)  # Check every minute

            except asyncio.CancelledError:
                break
            except Exception:
                await asyncio.sleep(60)

    async def _run_schedule(self, schedule: ReportSchedule) -> None:
        """Run a scheduled report."""
        template = self._templates.get(schedule.template_id)
        if not template:
            return

        try:
            report = await self.generator.generate(
                template,
                schedule.format,
                schedule.parameters
            )

            # Save report
            if schedule.storage_path:
                await self._save_report(report, schedule.storage_path)

            # Send to recipients
            for recipient in schedule.recipients:
                await self._send_report(report, recipient)

            schedule.last_run = datetime.now()
            schedule.run_count += 1
            schedule.next_run = self._calculate_next_run(schedule)

        except Exception:
            pass

    async def _save_report(self, report: Report, path: str) -> None:
        """Save report to storage."""
        if report.content:
            filename = f"{report.name}_{report.generated_at.strftime('%Y%m%d_%H%M%S')}.{report.format.value}"
            filepath = f"{path}/{filename}"
            with open(filepath, 'wb') as f:
                f.write(report.content)
            report.file_path = filepath

    async def _send_report(self, report: Report, recipient: str) -> None:
        """Send report to recipient."""
        # In production, integrate with email service
        pass


# Global instances
report_generator = ReportGenerator()
report_scheduler = ReportScheduler(report_generator)
