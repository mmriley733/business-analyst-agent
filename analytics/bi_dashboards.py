"""
Business Intelligence Dashboards
Owner: Max (Business Analyst Agent)

Executive dashboards, real-time metrics, drill-down analysis,
data visualization, KPI scorecards, and collaborative BI features.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Optional
from uuid import uuid4


class DashboardType(Enum):
    """Types of BI dashboards."""
    EXECUTIVE = "executive"
    OPERATIONAL = "operational"
    ANALYTICAL = "analytical"
    TACTICAL = "tactical"
    STRATEGIC = "strategic"


class VisualizationType(Enum):
    """Types of data visualizations."""
    LINE_CHART = "line_chart"
    BAR_CHART = "bar_chart"
    PIE_CHART = "pie_chart"
    SCATTER_PLOT = "scatter_plot"
    HEATMAP = "heatmap"
    TREEMAP = "treemap"
    SANKEY = "sankey"
    GAUGE = "gauge"
    KPI_CARD = "kpi_card"
    TABLE = "table"
    MAP = "map"
    FUNNEL = "funnel"
    WATERFALL = "waterfall"
    BUBBLE_CHART = "bubble_chart"


class RefreshMode(Enum):
    """Dashboard refresh modes."""
    REAL_TIME = "real_time"
    SCHEDULED = "scheduled"
    ON_DEMAND = "on_demand"
    STREAMING = "streaming"


class DrillDownLevel(Enum):
    """Drill-down hierarchy levels."""
    SUMMARY = "summary"
    CATEGORY = "category"
    SUBCATEGORY = "subcategory"
    DETAIL = "detail"
    RAW = "raw"


@dataclass
class DataSource:
    """Data source configuration."""
    id: str
    name: str
    source_type: str  # database, api, file, stream
    connection_string: str
    query: Optional[str] = None
    refresh_interval: int = 300  # seconds
    cache_enabled: bool = True
    transformations: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class Visualization:
    """Dashboard visualization component."""
    id: str
    title: str
    viz_type: VisualizationType
    data_source_id: str
    config: dict[str, Any]
    position: dict[str, int]  # x, y, width, height
    drill_down_enabled: bool = False
    drill_down_config: Optional[dict[str, Any]] = None
    filters: list[dict[str, Any]] = field(default_factory=list)
    conditional_formatting: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class KPIScorecard:
    """KPI scorecard for executive dashboards."""
    id: str
    name: str
    current_value: float
    target_value: float
    previous_value: float
    unit: str
    trend: str  # up, down, stable
    trend_percentage: float
    status: str  # on_track, at_risk, behind
    sparkline_data: list[float] = field(default_factory=list)

    @property
    def achievement_rate(self) -> float:
        """Calculate achievement rate against target."""
        if self.target_value == 0:
            return 0
        return (self.current_value / self.target_value) * 100

    def to_card(self) -> dict[str, Any]:
        """Convert to display card format."""
        return {
            "id": self.id,
            "name": self.name,
            "value": f"{self.current_value:,.2f} {self.unit}",
            "target": f"{self.target_value:,.2f} {self.unit}",
            "trend": f"{'▲' if self.trend == 'up' else '▼' if self.trend == 'down' else '━'} {abs(self.trend_percentage):.1f}%",
            "status_color": {
                "on_track": "green",
                "at_risk": "yellow",
                "behind": "red"
            }.get(self.status, "gray"),
            "achievement": f"{self.achievement_rate:.1f}%",
            "sparkline": self.sparkline_data,
        }


@dataclass
class DrillDownPath:
    """Drill-down navigation path."""
    levels: list[dict[str, Any]] = field(default_factory=list)
    current_level: int = 0

    def push(self, level_name: str, filters: dict[str, Any]) -> None:
        """Push a new drill-down level."""
        self.levels.append({
            "name": level_name,
            "filters": filters,
            "timestamp": datetime.now().isoformat()
        })
        self.current_level = len(self.levels) - 1

    def pop(self) -> Optional[dict[str, Any]]:
        """Pop back to previous level."""
        if self.levels:
            self.current_level = max(0, self.current_level - 1)
            return self.levels.pop()
        return None

    def get_breadcrumb(self) -> list[str]:
        """Get breadcrumb trail."""
        return [level["name"] for level in self.levels]


@dataclass
class BIDashboard:
    """Business Intelligence Dashboard."""
    id: str
    name: str
    dashboard_type: DashboardType
    owner: str
    description: str = ""
    data_sources: list[DataSource] = field(default_factory=list)
    visualizations: list[Visualization] = field(default_factory=list)
    kpi_scorecards: list[KPIScorecard] = field(default_factory=list)
    refresh_mode: RefreshMode = RefreshMode.SCHEDULED
    refresh_interval: int = 300
    filters: list[dict[str, Any]] = field(default_factory=list)
    shared_with: list[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def add_visualization(self, viz: Visualization) -> None:
        """Add a visualization to the dashboard."""
        self.visualizations.append(viz)
        self.updated_at = datetime.now()

    def add_kpi(self, kpi: KPIScorecard) -> None:
        """Add a KPI scorecard."""
        self.kpi_scorecards.append(kpi)
        self.updated_at = datetime.now()

    def get_layout(self) -> dict[str, Any]:
        """Get dashboard layout configuration."""
        return {
            "id": self.id,
            "name": self.name,
            "type": self.dashboard_type.value,
            "kpis": [kpi.to_card() for kpi in self.kpi_scorecards],
            "visualizations": [
                {
                    "id": v.id,
                    "title": v.title,
                    "type": v.viz_type.value,
                    "position": v.position,
                }
                for v in self.visualizations
            ],
            "refresh_mode": self.refresh_mode.value,
        }


class ExecutiveDashboardBuilder:
    """Builder for executive-level dashboards."""

    def __init__(self):
        self.dashboard: Optional[BIDashboard] = None
        self.kpi_templates: dict[str, Callable] = {
            "revenue": self._revenue_kpi,
            "growth": self._growth_kpi,
            "margin": self._margin_kpi,
            "customer_satisfaction": self._csat_kpi,
            "employee_engagement": self._engagement_kpi,
        }

    def create(self, name: str, owner: str, description: str = "") -> "ExecutiveDashboardBuilder":
        """Create a new executive dashboard."""
        self.dashboard = BIDashboard(
            id=str(uuid4()),
            name=name,
            dashboard_type=DashboardType.EXECUTIVE,
            owner=owner,
            description=description,
            refresh_mode=RefreshMode.REAL_TIME,
        )
        return self

    def add_kpi_row(self, kpis: list[str]) -> "ExecutiveDashboardBuilder":
        """Add a row of standard KPIs."""
        if not self.dashboard:
            raise ValueError("Dashboard not created")

        for kpi_name in kpis:
            if kpi_name in self.kpi_templates:
                kpi = self.kpi_templates[kpi_name]()
                self.dashboard.add_kpi(kpi)
        return self

    def add_trend_chart(self, title: str, data_source: DataSource) -> "ExecutiveDashboardBuilder":
        """Add a trend chart visualization."""
        if not self.dashboard:
            raise ValueError("Dashboard not created")

        self.dashboard.data_sources.append(data_source)
        viz = Visualization(
            id=str(uuid4()),
            title=title,
            viz_type=VisualizationType.LINE_CHART,
            data_source_id=data_source.id,
            config={"smooth": True, "show_legend": True},
            position={"x": 0, "y": len(self.dashboard.visualizations), "width": 12, "height": 4},
            drill_down_enabled=True,
        )
        self.dashboard.add_visualization(viz)
        return self

    def add_comparison_chart(self, title: str, data_source: DataSource) -> "ExecutiveDashboardBuilder":
        """Add a comparison bar chart."""
        if not self.dashboard:
            raise ValueError("Dashboard not created")

        self.dashboard.data_sources.append(data_source)
        viz = Visualization(
            id=str(uuid4()),
            title=title,
            viz_type=VisualizationType.BAR_CHART,
            data_source_id=data_source.id,
            config={"horizontal": True, "show_values": True},
            position={"x": 0, "y": len(self.dashboard.visualizations), "width": 6, "height": 4},
        )
        self.dashboard.add_visualization(viz)
        return self

    def build(self) -> BIDashboard:
        """Build and return the dashboard."""
        if not self.dashboard:
            raise ValueError("Dashboard not created")
        return self.dashboard

    def _revenue_kpi(self) -> KPIScorecard:
        return KPIScorecard(
            id=str(uuid4()),
            name="Total Revenue",
            current_value=2450000,
            target_value=2500000,
            previous_value=2320000,
            unit="$",
            trend="up",
            trend_percentage=5.6,
            status="on_track",
            sparkline_data=[2100, 2150, 2200, 2280, 2320, 2380, 2450],
        )

    def _growth_kpi(self) -> KPIScorecard:
        return KPIScorecard(
            id=str(uuid4()),
            name="YoY Growth",
            current_value=18.5,
            target_value=20.0,
            previous_value=15.2,
            unit="%",
            trend="up",
            trend_percentage=3.3,
            status="at_risk",
            sparkline_data=[12, 13, 14, 15, 15.2, 17, 18.5],
        )

    def _margin_kpi(self) -> KPIScorecard:
        return KPIScorecard(
            id=str(uuid4()),
            name="Gross Margin",
            current_value=42.3,
            target_value=45.0,
            previous_value=41.8,
            unit="%",
            trend="up",
            trend_percentage=0.5,
            status="behind",
            sparkline_data=[40, 40.5, 41, 41.5, 41.8, 42, 42.3],
        )

    def _csat_kpi(self) -> KPIScorecard:
        return KPIScorecard(
            id=str(uuid4()),
            name="Customer Satisfaction",
            current_value=4.6,
            target_value=4.5,
            previous_value=4.4,
            unit="/5",
            trend="up",
            trend_percentage=4.5,
            status="on_track",
            sparkline_data=[4.2, 4.25, 4.3, 4.35, 4.4, 4.5, 4.6],
        )

    def _engagement_kpi(self) -> KPIScorecard:
        return KPIScorecard(
            id=str(uuid4()),
            name="Employee Engagement",
            current_value=78,
            target_value=80,
            previous_value=75,
            unit="%",
            trend="up",
            trend_percentage=4.0,
            status="on_track",
            sparkline_data=[70, 72, 73, 74, 75, 77, 78],
        )


class DrillDownEngine:
    """Engine for drill-down analytics."""

    def __init__(self):
        self.paths: dict[str, DrillDownPath] = {}
        self.data_cache: dict[str, Any] = {}

    def start_drill_down(self, session_id: str, initial_context: dict[str, Any]) -> DrillDownPath:
        """Start a new drill-down session."""
        path = DrillDownPath()
        path.push("Summary", initial_context)
        self.paths[session_id] = path
        return path

    def drill_into(
        self,
        session_id: str,
        level_name: str,
        filters: dict[str, Any],
        data_fetcher: Callable[[dict[str, Any]], Any]
    ) -> dict[str, Any]:
        """Drill into a specific dimension."""
        path = self.paths.get(session_id)
        if not path:
            raise ValueError(f"No drill-down session: {session_id}")

        # Combine all filters from path
        combined_filters = {}
        for level in path.levels:
            combined_filters.update(level["filters"])
        combined_filters.update(filters)

        # Fetch data for this level
        data = data_fetcher(combined_filters)

        # Push new level
        path.push(level_name, filters)

        return {
            "level": level_name,
            "breadcrumb": path.get_breadcrumb(),
            "data": data,
            "filters_applied": combined_filters,
        }

    def drill_up(self, session_id: str) -> Optional[dict[str, Any]]:
        """Go back up one level."""
        path = self.paths.get(session_id)
        if not path:
            return None

        popped = path.pop()
        return {
            "previous_level": popped,
            "current_breadcrumb": path.get_breadcrumb(),
        }

    def get_drill_path(self, session_id: str) -> Optional[DrillDownPath]:
        """Get the current drill-down path."""
        return self.paths.get(session_id)


class RealTimeMetricsStream:
    """Real-time metrics streaming for dashboards."""

    def __init__(self):
        self.subscribers: dict[str, list[Callable]] = {}
        self.metrics_buffer: dict[str, list[dict[str, Any]]] = {}
        self.buffer_size: int = 100

    def subscribe(self, metric_id: str, callback: Callable[[dict[str, Any]], None]) -> str:
        """Subscribe to a metric stream."""
        subscription_id = str(uuid4())
        if metric_id not in self.subscribers:
            self.subscribers[metric_id] = []
        self.subscribers[metric_id].append(callback)
        return subscription_id

    def publish(self, metric_id: str, value: Any, metadata: Optional[dict[str, Any]] = None) -> None:
        """Publish a metric value."""
        event = {
            "metric_id": metric_id,
            "value": value,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {},
        }

        # Buffer the metric
        if metric_id not in self.metrics_buffer:
            self.metrics_buffer[metric_id] = []
        self.metrics_buffer[metric_id].append(event)
        if len(self.metrics_buffer[metric_id]) > self.buffer_size:
            self.metrics_buffer[metric_id].pop(0)

        # Notify subscribers
        for callback in self.subscribers.get(metric_id, []):
            callback(event)

    def get_history(self, metric_id: str, limit: int = 50) -> list[dict[str, Any]]:
        """Get recent metric history."""
        buffer = self.metrics_buffer.get(metric_id, [])
        return buffer[-limit:]


class DashboardCollaboration:
    """Collaborative features for BI dashboards."""

    def __init__(self):
        self.annotations: dict[str, list[dict[str, Any]]] = {}
        self.shared_views: dict[str, dict[str, Any]] = {}
        self.comments: dict[str, list[dict[str, Any]]] = {}

    def add_annotation(
        self,
        dashboard_id: str,
        visualization_id: str,
        user: str,
        text: str,
        data_point: Optional[dict[str, Any]] = None
    ) -> dict[str, Any]:
        """Add an annotation to a visualization."""
        annotation = {
            "id": str(uuid4()),
            "dashboard_id": dashboard_id,
            "visualization_id": visualization_id,
            "user": user,
            "text": text,
            "data_point": data_point,
            "created_at": datetime.now().isoformat(),
        }

        key = f"{dashboard_id}:{visualization_id}"
        if key not in self.annotations:
            self.annotations[key] = []
        self.annotations[key].append(annotation)
        return annotation

    def share_view(
        self,
        dashboard_id: str,
        user: str,
        filters: dict[str, Any],
        recipients: list[str],
        message: str = ""
    ) -> dict[str, Any]:
        """Share a specific dashboard view."""
        share_id = str(uuid4())
        shared_view = {
            "id": share_id,
            "dashboard_id": dashboard_id,
            "shared_by": user,
            "filters": filters,
            "recipients": recipients,
            "message": message,
            "created_at": datetime.now().isoformat(),
            "expires_at": (datetime.now() + timedelta(days=7)).isoformat(),
        }
        self.shared_views[share_id] = shared_view
        return shared_view

    def add_comment(
        self,
        dashboard_id: str,
        user: str,
        comment: str,
        parent_id: Optional[str] = None
    ) -> dict[str, Any]:
        """Add a comment to a dashboard."""
        comment_obj = {
            "id": str(uuid4()),
            "dashboard_id": dashboard_id,
            "user": user,
            "comment": comment,
            "parent_id": parent_id,
            "created_at": datetime.now().isoformat(),
            "reactions": [],
        }

        if dashboard_id not in self.comments:
            self.comments[dashboard_id] = []
        self.comments[dashboard_id].append(comment_obj)
        return comment_obj

    def get_annotations(self, dashboard_id: str, visualization_id: str) -> list[dict[str, Any]]:
        """Get annotations for a visualization."""
        key = f"{dashboard_id}:{visualization_id}"
        return self.annotations.get(key, [])

    def get_comments(self, dashboard_id: str) -> list[dict[str, Any]]:
        """Get comments for a dashboard."""
        return self.comments.get(dashboard_id, [])


class DataVisualizationEngine:
    """Engine for generating data visualizations."""

    def __init__(self):
        self.color_palettes: dict[str, list[str]] = {
            "default": ["#4E79A7", "#F28E2B", "#E15759", "#76B7B2", "#59A14F"],
            "corporate": ["#003366", "#0066CC", "#66CCFF", "#99CCFF", "#CCE5FF"],
            "warm": ["#FF6B6B", "#FFA07A", "#FFD93D", "#6BCB77", "#4D96FF"],
            "cool": ["#5C7AEA", "#A6E3E9", "#71C9CE", "#CBF1F5", "#E3FDFD"],
        }

    def generate_chart_config(
        self,
        viz_type: VisualizationType,
        data: list[dict[str, Any]],
        options: Optional[dict[str, Any]] = None
    ) -> dict[str, Any]:
        """Generate chart configuration for rendering."""
        options = options or {}
        palette = self.color_palettes.get(options.get("palette", "default"), self.color_palettes["default"])

        base_config = {
            "type": viz_type.value,
            "data": data,
            "colors": palette,
            "responsive": True,
            "animation": options.get("animation", True),
        }

        if viz_type == VisualizationType.LINE_CHART:
            base_config.update({
                "smooth": options.get("smooth", True),
                "show_points": options.get("show_points", True),
                "fill_area": options.get("fill_area", False),
            })
        elif viz_type == VisualizationType.BAR_CHART:
            base_config.update({
                "horizontal": options.get("horizontal", False),
                "stacked": options.get("stacked", False),
                "show_values": options.get("show_values", True),
            })
        elif viz_type == VisualizationType.PIE_CHART:
            base_config.update({
                "donut": options.get("donut", False),
                "show_labels": options.get("show_labels", True),
                "show_legend": options.get("show_legend", True),
            })
        elif viz_type == VisualizationType.GAUGE:
            base_config.update({
                "min": options.get("min", 0),
                "max": options.get("max", 100),
                "thresholds": options.get("thresholds", [30, 70]),
            })
        elif viz_type == VisualizationType.HEATMAP:
            base_config.update({
                "color_scale": options.get("color_scale", "viridis"),
                "show_values": options.get("show_values", False),
            })

        return base_config

    def render_to_svg(self, config: dict[str, Any]) -> str:
        """Render chart to SVG format."""
        viz_type = config.get("type", "bar_chart")

        svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 400">']
        svg.append('<rect width="100%" height="100%" fill="#ffffff"/>')

        if viz_type == "bar_chart":
            svg.extend(self._render_bar_chart(config))
        elif viz_type == "line_chart":
            svg.extend(self._render_line_chart(config))
        elif viz_type == "pie_chart":
            svg.extend(self._render_pie_chart(config))
        elif viz_type == "gauge":
            svg.extend(self._render_gauge(config))

        svg.append('</svg>')
        return '\n'.join(svg)

    def _render_bar_chart(self, config: dict[str, Any]) -> list[str]:
        elements = []
        data = config.get("data", [])
        colors = config.get("colors", ["#4E79A7"])

        if not data:
            return elements

        bar_width = 60
        spacing = 20
        max_value = max(d.get("value", 0) for d in data) or 1

        for i, item in enumerate(data):
            value = item.get("value", 0)
            height = (value / max_value) * 300
            x = 100 + i * (bar_width + spacing)
            y = 350 - height
            color = colors[i % len(colors)]

            elements.append(f'<rect x="{x}" y="{y}" width="{bar_width}" height="{height}" fill="{color}"/>')
            elements.append(f'<text x="{x + bar_width/2}" y="380" text-anchor="middle" font-size="12">{item.get("label", "")}</text>')

        return elements

    def _render_line_chart(self, config: dict[str, Any]) -> list[str]:
        elements = []
        data = config.get("data", [])
        colors = config.get("colors", ["#4E79A7"])

        if len(data) < 2:
            return elements

        max_value = max(d.get("value", 0) for d in data) or 1
        points = []

        for i, item in enumerate(data):
            x = 50 + (i / (len(data) - 1)) * 700
            y = 350 - (item.get("value", 0) / max_value) * 300
            points.append(f"{x},{y}")

        path = "M " + " L ".join(points)
        elements.append(f'<path d="{path}" stroke="{colors[0]}" stroke-width="2" fill="none"/>')

        for i, item in enumerate(data):
            x = 50 + (i / (len(data) - 1)) * 700
            y = 350 - (item.get("value", 0) / max_value) * 300
            elements.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{colors[0]}"/>')

        return elements

    def _render_pie_chart(self, config: dict[str, Any]) -> list[str]:
        elements = []
        data = config.get("data", [])
        colors = config.get("colors", ["#4E79A7"])

        if not data:
            return elements

        total = sum(d.get("value", 0) for d in data)
        if total == 0:
            return elements

        cx, cy, r = 400, 200, 150
        start_angle = 0

        for i, item in enumerate(data):
            value = item.get("value", 0)
            angle = (value / total) * 360
            end_angle = start_angle + angle

            # Calculate arc path
            import math
            start_rad = math.radians(start_angle - 90)
            end_rad = math.radians(end_angle - 90)

            x1 = cx + r * math.cos(start_rad)
            y1 = cy + r * math.sin(start_rad)
            x2 = cx + r * math.cos(end_rad)
            y2 = cy + r * math.sin(end_rad)

            large_arc = 1 if angle > 180 else 0
            color = colors[i % len(colors)]

            path = f"M {cx},{cy} L {x1},{y1} A {r},{r} 0 {large_arc},1 {x2},{y2} Z"
            elements.append(f'<path d="{path}" fill="{color}"/>')

            start_angle = end_angle

        return elements

    def _render_gauge(self, config: dict[str, Any]) -> list[str]:
        elements = []
        data = config.get("data", [{}])
        value = data[0].get("value", 0) if data else 0
        min_val = config.get("min", 0)
        max_val = config.get("max", 100)

        import math
        cx, cy, r = 400, 250, 150

        # Background arc
        elements.append(f'<path d="M {cx - r},{ cy} A {r},{r} 0 0,1 {cx + r},{cy}" stroke="#E0E0E0" stroke-width="20" fill="none"/>')

        # Value arc
        percentage = (value - min_val) / (max_val - min_val)
        angle = percentage * 180
        end_rad = math.radians(180 - angle)
        end_x = cx + r * math.cos(end_rad)
        end_y = cy - r * math.sin(end_rad)

        large_arc = 1 if angle > 90 else 0
        elements.append(f'<path d="M {cx - r},{cy} A {r},{r} 0 {large_arc},1 {end_x},{end_y}" stroke="#4E79A7" stroke-width="20" fill="none"/>')

        # Value text
        elements.append(f'<text x="{cx}" y="{cy + 20}" text-anchor="middle" font-size="36" font-weight="bold">{value}</text>')

        return elements


class BIDashboardEngine:
    """Main engine for Business Intelligence Dashboards."""

    def __init__(self):
        self.dashboards: dict[str, BIDashboard] = {}
        self.drill_down = DrillDownEngine()
        self.metrics_stream = RealTimeMetricsStream()
        self.collaboration = DashboardCollaboration()
        self.visualization = DataVisualizationEngine()

    def create_dashboard(
        self,
        name: str,
        dashboard_type: DashboardType,
        owner: str,
        description: str = ""
    ) -> BIDashboard:
        """Create a new BI dashboard."""
        dashboard = BIDashboard(
            id=str(uuid4()),
            name=name,
            dashboard_type=dashboard_type,
            owner=owner,
            description=description,
        )
        self.dashboards[dashboard.id] = dashboard
        return dashboard

    def create_executive_dashboard(self, name: str, owner: str) -> BIDashboard:
        """Create an executive dashboard with standard KPIs."""
        builder = ExecutiveDashboardBuilder()
        dashboard = (
            builder
            .create(name, owner, "Executive summary dashboard")
            .add_kpi_row(["revenue", "growth", "margin", "customer_satisfaction"])
            .build()
        )
        self.dashboards[dashboard.id] = dashboard
        return dashboard

    def get_dashboard(self, dashboard_id: str) -> Optional[BIDashboard]:
        """Get a dashboard by ID."""
        return self.dashboards.get(dashboard_id)

    def list_dashboards(self, owner: Optional[str] = None) -> list[BIDashboard]:
        """List all dashboards, optionally filtered by owner."""
        dashboards = list(self.dashboards.values())
        if owner:
            dashboards = [d for d in dashboards if d.owner == owner or owner in d.shared_with]
        return dashboards

    def add_visualization(
        self,
        dashboard_id: str,
        title: str,
        viz_type: VisualizationType,
        data_source: DataSource,
        position: dict[str, int],
        config: Optional[dict[str, Any]] = None
    ) -> Visualization:
        """Add a visualization to a dashboard."""
        dashboard = self.dashboards.get(dashboard_id)
        if not dashboard:
            raise ValueError(f"Dashboard not found: {dashboard_id}")

        dashboard.data_sources.append(data_source)

        viz = Visualization(
            id=str(uuid4()),
            title=title,
            viz_type=viz_type,
            data_source_id=data_source.id,
            config=config or {},
            position=position,
        )
        dashboard.add_visualization(viz)
        return viz

    def render_dashboard(self, dashboard_id: str) -> dict[str, Any]:
        """Render a dashboard for display."""
        dashboard = self.dashboards.get(dashboard_id)
        if not dashboard:
            raise ValueError(f"Dashboard not found: {dashboard_id}")

        rendered = {
            "id": dashboard.id,
            "name": dashboard.name,
            "type": dashboard.dashboard_type.value,
            "kpis": [kpi.to_card() for kpi in dashboard.kpi_scorecards],
            "visualizations": [],
            "filters": dashboard.filters,
            "refresh_mode": dashboard.refresh_mode.value,
            "last_updated": dashboard.updated_at.isoformat(),
        }

        for viz in dashboard.visualizations:
            rendered["visualizations"].append({
                "id": viz.id,
                "title": viz.title,
                "type": viz.viz_type.value,
                "position": viz.position,
                "config": viz.config,
                "drill_down_enabled": viz.drill_down_enabled,
            })

        return rendered

    def export_dashboard(self, dashboard_id: str, format: str = "json") -> str:
        """Export dashboard configuration."""
        dashboard = self.dashboards.get(dashboard_id)
        if not dashboard:
            raise ValueError(f"Dashboard not found: {dashboard_id}")

        if format == "json":
            import json
            return json.dumps(self.render_dashboard(dashboard_id), indent=2)
        elif format == "html":
            return self._render_html(dashboard)
        else:
            raise ValueError(f"Unsupported format: {format}")

    def _render_html(self, dashboard: BIDashboard) -> str:
        """Render dashboard as HTML."""
        html = [
            "<!DOCTYPE html>",
            "<html><head>",
            f"<title>{dashboard.name}</title>",
            "<style>",
            ".dashboard { font-family: Arial, sans-serif; padding: 20px; }",
            ".kpi-row { display: flex; gap: 20px; margin-bottom: 20px; }",
            ".kpi-card { background: #f5f5f5; padding: 15px; border-radius: 8px; min-width: 200px; }",
            ".kpi-value { font-size: 24px; font-weight: bold; }",
            ".kpi-trend { font-size: 14px; }",
            ".viz-grid { display: grid; grid-template-columns: repeat(12, 1fr); gap: 20px; }",
            ".visualization { background: white; border: 1px solid #ddd; border-radius: 8px; padding: 15px; }",
            "</style>",
            "</head><body>",
            f'<div class="dashboard">',
            f'<h1>{dashboard.name}</h1>',
            '<div class="kpi-row">',
        ]

        for kpi in dashboard.kpi_scorecards:
            card = kpi.to_card()
            html.append(f'<div class="kpi-card">')
            html.append(f'<div class="kpi-name">{card["name"]}</div>')
            html.append(f'<div class="kpi-value">{card["value"]}</div>')
            html.append(f'<div class="kpi-trend">{card["trend"]}</div>')
            html.append('</div>')

        html.append('</div>')
        html.append('<div class="viz-grid">')

        for viz in dashboard.visualizations:
            html.append(f'<div class="visualization" style="grid-column: span {viz.position.get("width", 6)};">')
            html.append(f'<h3>{viz.title}</h3>')
            html.append(f'<div class="chart">[{viz.viz_type.value}]</div>')
            html.append('</div>')

        html.append('</div>')
        html.append('</div></body></html>')

        return '\n'.join(html)


# Global instance
bi_dashboard_engine = BIDashboardEngine()
