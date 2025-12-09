"""
Planning Module
Owner: Betty (Project Manager Agent)

Batch definitions, roadmap management, and project planning.
"""

from .batch_definitions import (
    Batch,
    Phase,
    PhaseStatus,
    BatchStatus,
    BatchManager,
    batch_manager,
    BATCH_16,
    COMPLETED_BATCHES,
    BATCH_17_PREVIEW,
    BATCH_18_PREVIEW,
    BATCH_19_PREVIEW,
)

__all__ = [
    # Classes
    "Batch",
    "Phase",
    "PhaseStatus",
    "BatchStatus",
    "BatchManager",
    # Instances
    "batch_manager",
    # Batch Definitions
    "BATCH_16",
    "COMPLETED_BATCHES",
    "BATCH_17_PREVIEW",
    "BATCH_18_PREVIEW",
    "BATCH_19_PREVIEW",
]
