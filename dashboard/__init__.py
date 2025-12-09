"""
Dashboard Module
Owner: Betty (Project Manager Agent)

Real-time team dashboard showing agent statuses, tasks, blockers, and progress.
"""

from .team_dashboard import (
    TeamDashboard,
    DashboardDataAggregator,
    AgentStatusData,
    TaskProgressData,
    BlockerData,
    WorkloadData,
    DashboardMetrics,
    team_dashboard,
)

__all__ = [
    "TeamDashboard",
    "DashboardDataAggregator",
    "AgentStatusData",
    "TaskProgressData",
    "BlockerData",
    "WorkloadData",
    "DashboardMetrics",
    "team_dashboard",
]
