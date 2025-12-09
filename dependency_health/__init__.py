"""
Dependency Health Monitor
Owner: Dev (Coder Agent)

Track outdated dependencies, security vulnerabilities, and breaking changes
in libraries with CVE scanning, upgrade paths, and license compliance.
"""

from .engine import (
    DependencyHealthEngine,
    DependencyType,
    HealthStatus,
    VulnerabilitySeverity,
    LicenseCompatibility,
    UpdateType,
    Vulnerability,
    License,
    BreakingChange,
    Dependency,
    ScanResult,
    CVEDatabase,
    PackageRegistry,
    LicenseChecker,
    UpgradePathAnalyzer,
    PRCreator,
    dependency_health_engine,
)

__all__ = [
    "DependencyHealthEngine",
    "DependencyType",
    "HealthStatus",
    "VulnerabilitySeverity",
    "LicenseCompatibility",
    "UpdateType",
    "Vulnerability",
    "License",
    "BreakingChange",
    "Dependency",
    "ScanResult",
    "CVEDatabase",
    "PackageRegistry",
    "LicenseChecker",
    "UpgradePathAnalyzer",
    "PRCreator",
    "dependency_health_engine",
]
