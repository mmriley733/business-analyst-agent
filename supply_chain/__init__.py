"""
Supply Chain Security

SBOM generation, vulnerability scanning, dependency analysis,
and software composition analysis.
"""

from .sbom import (
    SBOMGenerator,
    SBOMComponent,
    SBOMDocument,
    SBOMFormat,
    DependencyTree,
)

from .vulnerability import (
    VulnerabilityScanner,
    Vulnerability,
    ScanResult,
    VulnerabilityDatabase,
    CVSSScore,
)

from .dependency_analysis import (
    DependencyAnalyzer,
    DependencyRisk,
    LicenseChecker,
    VersionAnalyzer,
    DependencyGraph,
)

__all__ = [
    # SBOM
    "SBOMGenerator",
    "SBOMComponent",
    "SBOMDocument",
    "SBOMFormat",
    "DependencyTree",
    # Vulnerability
    "VulnerabilityScanner",
    "Vulnerability",
    "ScanResult",
    "VulnerabilityDatabase",
    "CVSSScore",
    # Dependency Analysis
    "DependencyAnalyzer",
    "DependencyRisk",
    "LicenseChecker",
    "VersionAnalyzer",
    "DependencyGraph",
]
