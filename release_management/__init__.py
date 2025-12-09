"""
Automated Release Management
Owner: Gideon (DevOps Agent)

Automated release orchestration with semantic versioning, changelog
generation, rollback capabilities, and deployment pipeline management.
"""

from .engine import (
    ReleaseManagementEngine,
    Release,
    ReleaseStatus,
    ReleaseType,
    Environment,
    EnvironmentType,
    DeploymentPipeline,
    PipelineStage,
    StageStatus,
    ChangelogEntry,
    RollbackPlan,
    ReleaseGate,
    GateType,
    VersionManager,
    ChangelogGenerator,
    DeploymentOrchestrator,
    RollbackManager,
    release_management_engine,
)

__all__ = [
    "ReleaseManagementEngine",
    "Release",
    "ReleaseStatus",
    "ReleaseType",
    "Environment",
    "EnvironmentType",
    "DeploymentPipeline",
    "PipelineStage",
    "StageStatus",
    "ChangelogEntry",
    "RollbackPlan",
    "ReleaseGate",
    "GateType",
    "VersionManager",
    "ChangelogGenerator",
    "DeploymentOrchestrator",
    "RollbackManager",
    "release_management_engine",
]
