"""
Development Environment Module
Owner: Stratos (CloudFormation Agent)

Containerized development environment management with
templates, hot-reload, and snapshot support.
"""

from .manager import (
    DevEnvManager,
    DevEnvironment,
    ContainerRuntime,
    ServiceStatus,
    ProjectType,
    ServiceConfig,
    EnvironmentTemplate,
    EnvironmentSnapshot,
    ResourceUsage,
    ContainerOrchestrator,
    TemplateLibrary,
    EnvironmentDriftDetector,
    devenv_manager,
)

__all__ = [
    "DevEnvManager",
    "DevEnvironment",
    "ContainerRuntime",
    "ServiceStatus",
    "ProjectType",
    "ServiceConfig",
    "EnvironmentTemplate",
    "EnvironmentSnapshot",
    "ResourceUsage",
    "ContainerOrchestrator",
    "TemplateLibrary",
    "EnvironmentDriftDetector",
    "devenv_manager",
]
