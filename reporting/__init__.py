"""
Reporting System

Milestone tracking, external reporting, Matrix integration,
and advanced reporting suite for comprehensive report generation.
"""

from .milestones import (
    MilestoneTracker,
    Milestone,
    MilestoneType,
    MilestoneStatus,
    ProjectMilestone,
    WorkflowMilestone,
    BusinessValueMilestone,
    IntegrationMilestone,
)

from .reports import (
    ReportGenerator,
    ProjectCompletionReport,
    WorkflowCompletionReport,
    FullDeliveryReport,
    IntegrationCompleteReport,
    ReportFormat,
)

from .matrix_client import (
    MatrixReporter,
    MatrixConfig,
    MatrixRoom,
)

from .suite import (
    ReportingEngine,
    Report,
    ReportTemplate,
    ReportSchedule,
    ReportDistribution,
    DistributionChannel,
    ReportBuilder,
    ReportSection,
    ReportWidget,
    WidgetType,
    ReportExporter,
    ReportScheduler,
    ReportAccessControl,
    ReportVersion,
    reporting_engine,
)

__all__ = [
    # Milestones
    "MilestoneTracker",
    "Milestone",
    "MilestoneType",
    "MilestoneStatus",
    "ProjectMilestone",
    "WorkflowMilestone",
    "BusinessValueMilestone",
    "IntegrationMilestone",
    # Reports
    "ReportGenerator",
    "ProjectCompletionReport",
    "WorkflowCompletionReport",
    "FullDeliveryReport",
    "IntegrationCompleteReport",
    "ReportFormat",
    # Matrix
    "MatrixReporter",
    "MatrixConfig",
    "MatrixRoom",
    # Advanced Reporting Suite
    "ReportingEngine",
    "Report",
    "ReportTemplate",
    "ReportSchedule",
    "ReportDistribution",
    "DistributionChannel",
    "ReportBuilder",
    "ReportSection",
    "ReportWidget",
    "WidgetType",
    "ReportExporter",
    "ReportScheduler",
    "ReportAccessControl",
    "ReportVersion",
    "reporting_engine",
]
