"""
SLA Management Module
Owner: Nova (SRE Agent)

Service Level Agreement management, SLI/SLO tracking,
error budgets, and breach alerting.
"""

from .manager import (
    SLAManager,
    SLA,
    SLO,
    SLI,
    SLIType,
    SLAStatus,
    ErrorBudget,
    SLABreach,
    BurnRateAlert,
    sla_manager,
)

__all__ = [
    "SLAManager",
    "SLA",
    "SLO",
    "SLI",
    "SLIType",
    "SLAStatus",
    "ErrorBudget",
    "SLABreach",
    "BurnRateAlert",
    "sla_manager",
]
