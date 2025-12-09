"""
HR Director Module
Owner: Harper (HR Director Agent)

Human Resources management for AI agent teams.
"""

from .models import (
    AgentProfile,
    AgentStatus,
    PerformanceMetrics,
    WorkloadAssignment,
    TeamHealth,
    OnboardingTask,
    SkillMatrix,
    CapacityPlan,
)
from .director import HRDirector
from .onboarding import OnboardingWorkflow, OnboardingStep
from .performance import PerformanceTracker
from .capacity import CapacityPlanner
from .health import TeamHealthMonitor
from .skills import SkillMatcher
from .delegation import (
    DelegationFramework,
    DelegationTrainer,
    DelegatedTask,
    DelegationCriteria,
    DelegationStyle,
    AuthorityLevel,
    TaskComplexity,
)
from .wishlist import (
    AgentWishlist,
    Wish,
    WishCategory,
    WishPriority,
    WishStatus,
)
from .wishlist_roadmap import (
    WishlistRoadmapIntegration,
    WishRoadmapItem,
    RoadmapPriority,
    wishlist_roadmap,
)
from .batch_reporting import (
    BatchReportGenerator,
    BatchSummary,
    AgentPerformance,
    ReportSection,
    batch_reporter,
)

__all__ = [
    # Models
    "AgentProfile",
    "AgentStatus",
    "PerformanceMetrics",
    "WorkloadAssignment",
    "TeamHealth",
    "OnboardingTask",
    "SkillMatrix",
    "CapacityPlan",
    # Services
    "HRDirector",
    "OnboardingWorkflow",
    "OnboardingStep",
    "PerformanceTracker",
    "CapacityPlanner",
    "TeamHealthMonitor",
    "SkillMatcher",
    # Delegation
    "DelegationFramework",
    "DelegationTrainer",
    "DelegatedTask",
    "DelegationCriteria",
    "DelegationStyle",
    "AuthorityLevel",
    "TaskComplexity",
    # Wishlist
    "AgentWishlist",
    "Wish",
    "WishCategory",
    "WishPriority",
    "WishStatus",
    # Wishlist-Roadmap Integration
    "WishlistRoadmapIntegration",
    "WishRoadmapItem",
    "RoadmapPriority",
    "wishlist_roadmap",
    # Batch Reporting
    "BatchReportGenerator",
    "BatchSummary",
    "AgentPerformance",
    "ReportSection",
    "batch_reporter",
]
