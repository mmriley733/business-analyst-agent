"""
Advanced Analytics & BI

Dashboard builder, report generation, KPI tracking, and business intelligence.
"""

from .dashboard import (
    Dashboard,
    DashboardBuilder,
    Widget,
    WidgetType,
    Layout,
)

from .reports import (
    ReportBuilder,
    Report,
    ReportFormat,
    ReportScheduler,
)

from .kpi import (
    KPI,
    KPITracker,
    KPIThreshold,
    KPIAlert,
)

from .insights import (
    InsightEngine,
    Insight,
    InsightType,
    TrendAnalyzer,
)

from .nl_data_query import (
    NaturalLanguageDataQuery,
    QueryResult,
    ParsedQuery,
    TableSchema,
    ColumnInfo,
    nl_data_query,
)

from .bi_dashboards import (
    BIDashboardEngine,
    BIDashboard,
    DashboardType,
    VisualizationType,
    RefreshMode,
    DrillDownLevel,
    DataSource,
    Visualization,
    KPIScorecard,
    DrillDownPath,
    DrillDownEngine,
    RealTimeMetricsStream,
    DashboardCollaboration,
    DataVisualizationEngine,
    ExecutiveDashboardBuilder,
    bi_dashboard_engine,
)

__all__ = [
    # Dashboard
    "Dashboard",
    "DashboardBuilder",
    "Widget",
    "WidgetType",
    "Layout",
    # Reports
    "ReportBuilder",
    "Report",
    "ReportFormat",
    "ReportScheduler",
    # KPI
    "KPI",
    "KPITracker",
    "KPIThreshold",
    "KPIAlert",
    # Insights
    "InsightEngine",
    "Insight",
    "InsightType",
    "TrendAnalyzer",
    # Natural Language Data Query
    "NaturalLanguageDataQuery",
    "QueryResult",
    "ParsedQuery",
    "TableSchema",
    "ColumnInfo",
    "nl_data_query",
    # Business Intelligence Dashboards
    "BIDashboardEngine",
    "BIDashboard",
    "DashboardType",
    "VisualizationType",
    "RefreshMode",
    "DrillDownLevel",
    "DataSource",
    "Visualization",
    "KPIScorecard",
    "DrillDownPath",
    "DrillDownEngine",
    "RealTimeMetricsStream",
    "DashboardCollaboration",
    "DataVisualizationEngine",
    "ExecutiveDashboardBuilder",
    "bi_dashboard_engine",
]
