"""
Dashboard Builder

Create and manage interactive dashboards with various widgets.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Union
from datetime import datetime, timedelta
from enum import Enum
import uuid
import asyncio


class WidgetType(Enum):
    """Types of dashboard widgets."""
    METRIC = "metric"          # Single value with trend
    CHART = "chart"            # Line, bar, pie charts
    TABLE = "table"            # Data table
    MAP = "map"                # Geographic visualization
    GAUGE = "gauge"            # Gauge/dial indicator
    HEATMAP = "heatmap"        # Heatmap visualization
    TIMELINE = "timeline"      # Timeline events
    TEXT = "text"              # Rich text/markdown
    FILTER = "filter"          # Interactive filter
    CUSTOM = "custom"          # Custom widget


class ChartType(Enum):
    """Types of charts."""
    LINE = "line"
    BAR = "bar"
    PIE = "pie"
    AREA = "area"
    SCATTER = "scatter"
    DONUT = "donut"
    STACKED_BAR = "stacked_bar"
    HISTOGRAM = "histogram"


class AggregationType(Enum):
    """Types of data aggregation."""
    SUM = "sum"
    AVG = "avg"
    COUNT = "count"
    MIN = "min"
    MAX = "max"
    MEDIAN = "median"
    PERCENTILE = "percentile"


@dataclass
class DataSource:
    """Configuration for widget data source."""
    query: str = ""
    table: str = ""
    columns: List[str] = field(default_factory=list)
    filters: Dict[str, Any] = field(default_factory=dict)
    aggregation: Optional[AggregationType] = None
    group_by: Optional[str] = None
    order_by: Optional[str] = None
    limit: Optional[int] = None

    # Refresh settings
    refresh_interval_seconds: int = 300
    cache_ttl_seconds: int = 60


@dataclass
class WidgetStyle:
    """Styling options for widgets."""
    background_color: str = "#ffffff"
    text_color: str = "#333333"
    border_color: str = "#e0e0e0"
    border_radius: int = 8
    padding: int = 16

    # Chart-specific
    color_palette: List[str] = field(default_factory=lambda: [
        "#4285f4", "#ea4335", "#fbbc05", "#34a853",
        "#ff6d01", "#46bdc6", "#7baaf7", "#f07b72"
    ])

    # Font
    font_family: str = "Inter, sans-serif"
    font_size: int = 14


@dataclass
class WidgetConfig:
    """Configuration for a widget."""
    widget_type: WidgetType
    title: str = ""
    description: str = ""

    # Data
    data_source: Optional[DataSource] = None

    # Chart specific
    chart_type: Optional[ChartType] = None
    x_axis: Optional[str] = None
    y_axis: Optional[str] = None
    series: List[str] = field(default_factory=list)

    # Metric specific
    metric_format: str = "{value}"
    trend_period: str = "day"  # day, week, month
    show_trend: bool = True

    # Table specific
    columns_config: List[Dict[str, Any]] = field(default_factory=list)
    sortable: bool = True
    paginated: bool = True
    page_size: int = 10

    # Styling
    style: WidgetStyle = field(default_factory=WidgetStyle)

    # Interactivity
    drilldown_enabled: bool = False
    click_action: Optional[str] = None


@dataclass
class Widget:
    """A dashboard widget."""
    id: str
    config: WidgetConfig

    # Position in layout
    row: int = 0
    col: int = 0
    width: int = 4  # Grid columns (1-12)
    height: int = 2  # Grid rows

    # State
    data: Optional[Any] = None
    last_updated: Optional[datetime] = None
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.config.widget_type.value,
            "title": self.config.title,
            "row": self.row,
            "col": self.col,
            "width": self.width,
            "height": self.height,
            "data": self.data,
            "last_updated": self.last_updated.isoformat() if self.last_updated else None,
            "error": self.error,
        }


@dataclass
class Layout:
    """Dashboard layout configuration."""
    columns: int = 12
    row_height: int = 80
    gap: int = 16
    responsive: bool = True

    # Breakpoints for responsive layouts
    breakpoints: Dict[str, int] = field(default_factory=lambda: {
        "lg": 1200,
        "md": 996,
        "sm": 768,
        "xs": 480,
    })


@dataclass
class Dashboard:
    """A complete dashboard."""
    id: str
    name: str
    description: str = ""

    # Widgets
    widgets: List[Widget] = field(default_factory=list)
    layout: Layout = field(default_factory=Layout)

    # Metadata
    owner: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    # Access control
    public: bool = False
    shared_with: List[str] = field(default_factory=list)

    # Global filters
    global_filters: Dict[str, Any] = field(default_factory=dict)
    time_range: Optional[str] = None  # "1h", "1d", "7d", "30d", "custom"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "widgets": [w.to_dict() for w in self.widgets],
            "layout": {
                "columns": self.layout.columns,
                "row_height": self.layout.row_height,
                "gap": self.layout.gap,
            },
            "owner": self.owner,
            "tags": self.tags,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "time_range": self.time_range,
        }


class DashboardBuilder:
    """
    Builder for creating dashboards.

    Provides a fluent interface for constructing dashboards
    with widgets and layout.
    """

    def __init__(self, name: str, description: str = ""):
        self._dashboard = Dashboard(
            id=str(uuid.uuid4()),
            name=name,
            description=description
        )
        self._current_row = 0
        self._current_col = 0

    def set_layout(
        self,
        columns: int = 12,
        row_height: int = 80,
        gap: int = 16
    ) -> 'DashboardBuilder':
        """Set layout configuration."""
        self._dashboard.layout = Layout(
            columns=columns,
            row_height=row_height,
            gap=gap
        )
        return self

    def set_owner(self, owner: str) -> 'DashboardBuilder':
        """Set dashboard owner."""
        self._dashboard.owner = owner
        return self

    def add_tags(self, *tags: str) -> 'DashboardBuilder':
        """Add tags to dashboard."""
        self._dashboard.tags.extend(tags)
        return self

    def set_time_range(self, time_range: str) -> 'DashboardBuilder':
        """Set global time range."""
        self._dashboard.time_range = time_range
        return self

    def add_filter(self, name: str, value: Any) -> 'DashboardBuilder':
        """Add global filter."""
        self._dashboard.global_filters[name] = value
        return self

    def add_metric_widget(
        self,
        title: str,
        data_source: DataSource,
        format: str = "{value}",
        width: int = 3,
        height: int = 2,
        show_trend: bool = True
    ) -> 'DashboardBuilder':
        """Add a metric widget."""
        config = WidgetConfig(
            widget_type=WidgetType.METRIC,
            title=title,
            data_source=data_source,
            metric_format=format,
            show_trend=show_trend
        )

        return self._add_widget(config, width, height)

    def add_chart_widget(
        self,
        title: str,
        chart_type: ChartType,
        data_source: DataSource,
        x_axis: str,
        y_axis: str,
        series: Optional[List[str]] = None,
        width: int = 6,
        height: int = 4
    ) -> 'DashboardBuilder':
        """Add a chart widget."""
        config = WidgetConfig(
            widget_type=WidgetType.CHART,
            title=title,
            data_source=data_source,
            chart_type=chart_type,
            x_axis=x_axis,
            y_axis=y_axis,
            series=series or []
        )

        return self._add_widget(config, width, height)

    def add_table_widget(
        self,
        title: str,
        data_source: DataSource,
        columns_config: List[Dict[str, Any]],
        width: int = 6,
        height: int = 4,
        page_size: int = 10
    ) -> 'DashboardBuilder':
        """Add a table widget."""
        config = WidgetConfig(
            widget_type=WidgetType.TABLE,
            title=title,
            data_source=data_source,
            columns_config=columns_config,
            page_size=page_size
        )

        return self._add_widget(config, width, height)

    def add_gauge_widget(
        self,
        title: str,
        data_source: DataSource,
        min_value: float = 0,
        max_value: float = 100,
        width: int = 3,
        height: int = 3
    ) -> 'DashboardBuilder':
        """Add a gauge widget."""
        config = WidgetConfig(
            widget_type=WidgetType.GAUGE,
            title=title,
            data_source=data_source
        )
        config.style.color_palette = ["#ea4335", "#fbbc05", "#34a853"]  # Red, Yellow, Green

        return self._add_widget(config, width, height)

    def add_text_widget(
        self,
        content: str,
        title: str = "",
        width: int = 4,
        height: int = 2
    ) -> 'DashboardBuilder':
        """Add a text/markdown widget."""
        config = WidgetConfig(
            widget_type=WidgetType.TEXT,
            title=title,
            description=content
        )

        return self._add_widget(config, width, height)

    def new_row(self) -> 'DashboardBuilder':
        """Move to a new row."""
        self._current_row += 1
        self._current_col = 0
        return self

    def _add_widget(
        self,
        config: WidgetConfig,
        width: int,
        height: int
    ) -> 'DashboardBuilder':
        """Add a widget to the dashboard."""
        # Check if we need to wrap to next row
        if self._current_col + width > self._dashboard.layout.columns:
            self._current_row += 1
            self._current_col = 0

        widget = Widget(
            id=str(uuid.uuid4()),
            config=config,
            row=self._current_row,
            col=self._current_col,
            width=width,
            height=height
        )

        self._dashboard.widgets.append(widget)
        self._current_col += width

        # Track max row height
        if self._current_col >= self._dashboard.layout.columns:
            self._current_row += 1
            self._current_col = 0

        return self

    def build(self) -> Dashboard:
        """Build the dashboard."""
        self._dashboard.updated_at = datetime.now()
        return self._dashboard


class DashboardService:
    """
    Service for managing dashboards.

    Handles CRUD operations, data fetching, and sharing.
    """

    def __init__(self, db_pool=None, cache=None):
        self.db = db_pool
        self.cache = cache
        self._dashboards: Dict[str, Dashboard] = {}
        self._data_fetchers: Dict[str, Callable] = {}

    def register_data_fetcher(
        self,
        name: str,
        fetcher: Callable[[DataSource], Any]
    ) -> None:
        """Register a data fetcher for widgets."""
        self._data_fetchers[name] = fetcher

    async def create_dashboard(self, dashboard: Dashboard) -> Dashboard:
        """Create a new dashboard."""
        self._dashboards[dashboard.id] = dashboard

        if self.db:
            await self._save_to_db(dashboard)

        return dashboard

    async def get_dashboard(self, dashboard_id: str) -> Optional[Dashboard]:
        """Get a dashboard by ID."""
        return self._dashboards.get(dashboard_id)

    async def update_dashboard(self, dashboard: Dashboard) -> Dashboard:
        """Update a dashboard."""
        dashboard.updated_at = datetime.now()
        self._dashboards[dashboard.id] = dashboard

        if self.db:
            await self._save_to_db(dashboard)

        return dashboard

    async def delete_dashboard(self, dashboard_id: str) -> bool:
        """Delete a dashboard."""
        if dashboard_id in self._dashboards:
            del self._dashboards[dashboard_id]
            return True
        return False

    async def list_dashboards(
        self,
        owner: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> List[Dashboard]:
        """List dashboards with optional filters."""
        results = []

        for dashboard in self._dashboards.values():
            if owner and dashboard.owner != owner:
                continue
            if tags and not any(t in dashboard.tags for t in tags):
                continue
            results.append(dashboard)

        return results

    async def refresh_widget(
        self,
        dashboard_id: str,
        widget_id: str
    ) -> Optional[Widget]:
        """Refresh data for a widget."""
        dashboard = self._dashboards.get(dashboard_id)
        if not dashboard:
            return None

        for widget in dashboard.widgets:
            if widget.id == widget_id:
                await self._fetch_widget_data(widget, dashboard.global_filters)
                return widget

        return None

    async def refresh_dashboard(self, dashboard_id: str) -> Optional[Dashboard]:
        """Refresh all widgets in a dashboard."""
        dashboard = self._dashboards.get(dashboard_id)
        if not dashboard:
            return None

        # Refresh all widgets concurrently
        tasks = [
            self._fetch_widget_data(widget, dashboard.global_filters)
            for widget in dashboard.widgets
        ]
        await asyncio.gather(*tasks, return_exceptions=True)

        return dashboard

    async def _fetch_widget_data(
        self,
        widget: Widget,
        global_filters: Dict[str, Any]
    ) -> None:
        """Fetch data for a widget."""
        if not widget.config.data_source:
            return

        try:
            # Check cache first
            cache_key = f"widget:{widget.id}"
            if self.cache:
                cached = await self.cache.get(cache_key)
                if cached:
                    widget.data = cached
                    return

            # Merge global filters
            data_source = widget.config.data_source
            filters = {**global_filters, **data_source.filters}
            data_source.filters = filters

            # Use registered fetcher or default
            if "default" in self._data_fetchers:
                fetcher = self._data_fetchers["default"]
                widget.data = await fetcher(data_source)
            else:
                # Mock data for testing
                widget.data = await self._mock_fetch(widget.config)

            widget.last_updated = datetime.now()
            widget.error = None

            # Cache result
            if self.cache:
                await self.cache.set(
                    cache_key,
                    widget.data,
                    ttl=data_source.cache_ttl_seconds
                )

        except Exception as e:
            widget.error = str(e)

    async def _mock_fetch(self, config: WidgetConfig) -> Any:
        """Generate mock data for testing."""
        import random

        if config.widget_type == WidgetType.METRIC:
            return {
                "value": random.randint(1000, 10000),
                "trend": random.uniform(-0.2, 0.2),
                "previous": random.randint(1000, 10000),
            }

        elif config.widget_type == WidgetType.CHART:
            return {
                "labels": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
                "datasets": [
                    {
                        "label": "Series 1",
                        "data": [random.randint(10, 100) for _ in range(6)]
                    }
                ]
            }

        elif config.widget_type == WidgetType.TABLE:
            return {
                "columns": ["ID", "Name", "Value", "Status"],
                "rows": [
                    [i, f"Item {i}", random.randint(100, 1000), "Active"]
                    for i in range(1, 11)
                ]
            }

        elif config.widget_type == WidgetType.GAUGE:
            return {"value": random.randint(0, 100)}

        return None

    async def _save_to_db(self, dashboard: Dashboard) -> None:
        """Save dashboard to database."""
        if not self.db:
            return

        import json
        async with self.db.acquire() as conn:
            await conn.execute('''
                INSERT INTO dashboards (id, name, owner, data, updated_at)
                VALUES ($1, $2, $3, $4, $5)
                ON CONFLICT (id) DO UPDATE SET
                    name = EXCLUDED.name,
                    data = EXCLUDED.data,
                    updated_at = EXCLUDED.updated_at
            ''', dashboard.id, dashboard.name, dashboard.owner,
                json.dumps(dashboard.to_dict()), dashboard.updated_at)


# Global dashboard service
dashboard_service = DashboardService()
