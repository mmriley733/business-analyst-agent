"""
Advanced Workflow Patterns
Owner: Dev (Coder Agent)

Advanced patterns for complex workflow orchestration.
"""

from .mapreduce import MapReducePattern, MapReduceConfig, MapResult
from .scatter_gather import ScatterGatherPattern, ScatterGatherConfig
from .saga import SagaPattern, SagaStep, SagaConfig, CompensationResult
from .versioning import WorkflowVersionManager, WorkflowMigration, VersionedWorkflow

__all__ = [
    # Map-Reduce
    "MapReducePattern",
    "MapReduceConfig",
    "MapResult",
    # Scatter-Gather
    "ScatterGatherPattern",
    "ScatterGatherConfig",
    # Saga
    "SagaPattern",
    "SagaStep",
    "SagaConfig",
    "CompensationResult",
    # Versioning
    "WorkflowVersionManager",
    "WorkflowMigration",
    "VersionedWorkflow",
]
