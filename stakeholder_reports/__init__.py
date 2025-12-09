"""
Automated Stakeholder Reports
Owner: Betty (Business Analyst Agent)

Automated generation of executive summaries, sprint reports,
and stakeholder-specific views with KPI tracking and visualizations.
"""

from .engine import (
    StakeholderReportEngine,
    Report,
    ReportType,
    ReportSection,
    Stakeholder,
    StakeholderType,
    KPIMetric,
    ReportSchedule,
    ExecutiveSummary,
    SprintReport,
    ProgressUpdate,
    RiskReport,
    ReportGenerator,
    KPITracker,
    VisualizationEngine,
    stakeholder_report_engine,
)

__all__ = [
    "StakeholderReportEngine",
    "Report",
    "ReportType",
    "ReportSection",
    "Stakeholder",
    "StakeholderType",
    "KPIMetric",
    "ReportSchedule",
    "ExecutiveSummary",
    "SprintReport",
    "ProgressUpdate",
    "RiskReport",
    "ReportGenerator",
    "KPITracker",
    "VisualizationEngine",
    "stakeholder_report_engine",
]
