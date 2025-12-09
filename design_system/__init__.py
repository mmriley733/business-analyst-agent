"""
Design System Sync
Owner: Felix (Frontend Agent)

Automatically sync design tokens and components between Figma and code,
with drift detection, visual diff, and automatic updates.
"""

from .bridge import (
    DesignSystemBridge,
    DesignToken,
    TokenType,
    ComponentMapping,
    DesignDrift,
    DriftSeverity,
    DesignChangelog,
    FigmaClient,
    TokenExtractor,
    ComponentMapper,
    DriftDetector,
    VisualDiff,
    design_system_bridge,
)

__all__ = [
    "DesignSystemBridge",
    "DesignToken",
    "TokenType",
    "ComponentMapping",
    "DesignDrift",
    "DriftSeverity",
    "DesignChangelog",
    "FigmaClient",
    "TokenExtractor",
    "ComponentMapper",
    "DriftDetector",
    "VisualDiff",
    "design_system_bridge",
]
