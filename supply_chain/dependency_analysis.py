"""
Dependency Analysis

Analyze dependencies for risks, licenses, versions,
and maintain dependency health.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Set, Tuple
from enum import Enum
from datetime import datetime, timedelta
import re


class RiskLevel(Enum):
    """Dependency risk levels."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    NONE = "none"


class LicenseCategory(Enum):
    """License categories."""
    PERMISSIVE = "permissive"
    WEAK_COPYLEFT = "weak_copyleft"
    STRONG_COPYLEFT = "strong_copyleft"
    PROPRIETARY = "proprietary"
    UNKNOWN = "unknown"


class HealthStatus(Enum):
    """Dependency health status."""
    HEALTHY = "healthy"
    NEEDS_UPDATE = "needs_update"
    OUTDATED = "outdated"
    DEPRECATED = "deprecated"
    ABANDONED = "abandoned"
    UNKNOWN = "unknown"


@dataclass
class DependencyRisk:
    """Risk assessment for a dependency."""
    package_name: str
    version: str
    overall_risk: RiskLevel
    risk_factors: List[Dict[str, Any]] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    last_assessed: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "package_name": self.package_name,
            "version": self.version,
            "overall_risk": self.overall_risk.value,
            "risk_factors": self.risk_factors,
            "recommendations": self.recommendations,
            "last_assessed": self.last_assessed.isoformat()
        }


@dataclass
class LicenseInfo:
    """License information."""
    spdx_id: str
    name: str
    category: LicenseCategory
    url: Optional[str] = None
    commercial_use: bool = True
    modification: bool = True
    distribution: bool = True
    patent_grant: bool = False
    copyleft: bool = False

    def is_compatible_with(self, other: 'LicenseInfo') -> bool:
        """Check if license is compatible with another."""
        # Strong copyleft is only compatible with itself
        if self.category == LicenseCategory.STRONG_COPYLEFT:
            return other.category == LicenseCategory.STRONG_COPYLEFT and self.spdx_id == other.spdx_id

        # Weak copyleft is compatible with permissive and itself
        if self.category == LicenseCategory.WEAK_COPYLEFT:
            return other.category in [LicenseCategory.PERMISSIVE, LicenseCategory.WEAK_COPYLEFT]

        # Permissive is compatible with everything except proprietary
        if self.category == LicenseCategory.PERMISSIVE:
            return other.category != LicenseCategory.PROPRIETARY

        return False


@dataclass
class VersionInfo:
    """Version information for a package."""
    package_name: str
    current_version: str
    latest_version: str
    latest_stable_version: str
    published_date: Optional[datetime] = None
    is_outdated: bool = False
    is_deprecated: bool = False
    versions_behind: int = 0
    security_updates_available: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "package_name": self.package_name,
            "current_version": self.current_version,
            "latest_version": self.latest_version,
            "latest_stable_version": self.latest_stable_version,
            "is_outdated": self.is_outdated,
            "is_deprecated": self.is_deprecated,
            "versions_behind": self.versions_behind,
            "security_updates_available": self.security_updates_available
        }


class DependencyGraph:
    """Dependency graph for analysis."""

    def __init__(self):
        self.nodes: Dict[str, Dict[str, Any]] = {}
        self.edges: List[Tuple[str, str]] = []

    def add_node(
        self,
        package_id: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Add package node."""
        self.nodes[package_id] = metadata or {}

    def add_edge(self, from_pkg: str, to_pkg: str) -> None:
        """Add dependency edge."""
        if (from_pkg, to_pkg) not in self.edges:
            self.edges.append((from_pkg, to_pkg))

    def get_dependencies(self, package_id: str) -> List[str]:
        """Get direct dependencies."""
        return [to_pkg for from_pkg, to_pkg in self.edges if from_pkg == package_id]

    def get_dependents(self, package_id: str) -> List[str]:
        """Get packages that depend on this one."""
        return [from_pkg for from_pkg, to_pkg in self.edges if to_pkg == package_id]

    def get_transitive_dependencies(
        self,
        package_id: str,
        visited: Optional[Set[str]] = None
    ) -> Set[str]:
        """Get all transitive dependencies."""
        if visited is None:
            visited = set()

        if package_id in visited:
            return visited

        visited.add(package_id)

        for dep in self.get_dependencies(package_id):
            self.get_transitive_dependencies(dep, visited)

        return visited

    def find_paths(
        self,
        from_pkg: str,
        to_pkg: str,
        path: Optional[List[str]] = None,
        all_paths: Optional[List[List[str]]] = None
    ) -> List[List[str]]:
        """Find all paths between two packages."""
        if path is None:
            path = []
        if all_paths is None:
            all_paths = []

        path = path + [from_pkg]

        if from_pkg == to_pkg:
            all_paths.append(path)
            return all_paths

        for dep in self.get_dependencies(from_pkg):
            if dep not in path:  # Avoid cycles
                self.find_paths(dep, to_pkg, path, all_paths)

        return all_paths

    def topological_sort(self) -> List[str]:
        """Return topologically sorted package list."""
        visited = set()
        result = []

        def visit(node: str) -> None:
            if node in visited:
                return
            visited.add(node)
            for dep in self.get_dependencies(node):
                visit(dep)
            result.append(node)

        for node in self.nodes:
            visit(node)

        return list(reversed(result))

    def get_statistics(self) -> Dict[str, Any]:
        """Get graph statistics."""
        in_degrees = {node: 0 for node in self.nodes}
        out_degrees = {node: 0 for node in self.nodes}

        for from_pkg, to_pkg in self.edges:
            out_degrees[from_pkg] = out_degrees.get(from_pkg, 0) + 1
            in_degrees[to_pkg] = in_degrees.get(to_pkg, 0) + 1

        # Find root packages (no dependents)
        roots = [n for n, d in in_degrees.items() if d == 0]

        # Find leaf packages (no dependencies)
        leaves = [n for n, d in out_degrees.items() if d == 0]

        return {
            "total_packages": len(self.nodes),
            "total_dependencies": len(self.edges),
            "root_packages": len(roots),
            "leaf_packages": len(leaves),
            "avg_dependencies": len(self.edges) / len(self.nodes) if self.nodes else 0,
            "max_out_degree": max(out_degrees.values()) if out_degrees else 0,
            "max_in_degree": max(in_degrees.values()) if in_degrees else 0
        }


class LicenseChecker:
    """Check and validate licenses."""

    # Common open source licenses
    LICENSES: Dict[str, LicenseInfo] = {
        "MIT": LicenseInfo("MIT", "MIT License", LicenseCategory.PERMISSIVE),
        "Apache-2.0": LicenseInfo("Apache-2.0", "Apache License 2.0", LicenseCategory.PERMISSIVE, patent_grant=True),
        "BSD-2-Clause": LicenseInfo("BSD-2-Clause", "BSD 2-Clause", LicenseCategory.PERMISSIVE),
        "BSD-3-Clause": LicenseInfo("BSD-3-Clause", "BSD 3-Clause", LicenseCategory.PERMISSIVE),
        "ISC": LicenseInfo("ISC", "ISC License", LicenseCategory.PERMISSIVE),
        "MPL-2.0": LicenseInfo("MPL-2.0", "Mozilla Public License 2.0", LicenseCategory.WEAK_COPYLEFT, copyleft=True),
        "LGPL-2.1": LicenseInfo("LGPL-2.1", "GNU Lesser GPL 2.1", LicenseCategory.WEAK_COPYLEFT, copyleft=True),
        "LGPL-3.0": LicenseInfo("LGPL-3.0", "GNU Lesser GPL 3.0", LicenseCategory.WEAK_COPYLEFT, copyleft=True),
        "GPL-2.0": LicenseInfo("GPL-2.0", "GNU GPL 2.0", LicenseCategory.STRONG_COPYLEFT, copyleft=True),
        "GPL-3.0": LicenseInfo("GPL-3.0", "GNU GPL 3.0", LicenseCategory.STRONG_COPYLEFT, copyleft=True),
        "AGPL-3.0": LicenseInfo("AGPL-3.0", "GNU Affero GPL 3.0", LicenseCategory.STRONG_COPYLEFT, copyleft=True),
        "Unlicense": LicenseInfo("Unlicense", "The Unlicense", LicenseCategory.PERMISSIVE),
        "CC0-1.0": LicenseInfo("CC0-1.0", "CC0 1.0 Universal", LicenseCategory.PERMISSIVE),
    }

    def __init__(self, allowed_licenses: Optional[List[str]] = None):
        self.allowed_licenses = allowed_licenses or list(self.LICENSES.keys())
        self.denied_licenses: List[str] = []

    def get_license_info(self, spdx_id: str) -> Optional[LicenseInfo]:
        """Get license information."""
        return self.LICENSES.get(spdx_id)

    def is_allowed(self, spdx_id: str) -> bool:
        """Check if license is allowed."""
        if spdx_id in self.denied_licenses:
            return False
        if self.allowed_licenses:
            return spdx_id in self.allowed_licenses
        return True

    def check_compatibility(
        self,
        project_license: str,
        dependency_licenses: List[str]
    ) -> Dict[str, Any]:
        """Check license compatibility."""
        project_info = self.get_license_info(project_license)
        if not project_info:
            return {"error": f"Unknown project license: {project_license}"}

        results = {
            "project_license": project_license,
            "compatible": [],
            "incompatible": [],
            "unknown": []
        }

        for dep_license in dependency_licenses:
            dep_info = self.get_license_info(dep_license)
            if not dep_info:
                results["unknown"].append(dep_license)
            elif project_info.is_compatible_with(dep_info):
                results["compatible"].append(dep_license)
            else:
                results["incompatible"].append(dep_license)

        results["all_compatible"] = len(results["incompatible"]) == 0

        return results

    def analyze_licenses(
        self,
        packages: List[Dict[str, str]]
    ) -> Dict[str, Any]:
        """Analyze licenses for a set of packages."""
        analysis = {
            "total_packages": len(packages),
            "by_category": {cat.value: 0 for cat in LicenseCategory},
            "by_license": {},
            "copyleft_packages": [],
            "denied_packages": [],
            "unknown_packages": []
        }

        for pkg in packages:
            license_id = pkg.get("license", "UNKNOWN")
            pkg_name = pkg.get("name", "unknown")

            license_info = self.get_license_info(license_id)

            if not license_info:
                analysis["unknown_packages"].append(pkg_name)
                analysis["by_category"]["unknown"] += 1
            else:
                analysis["by_category"][license_info.category.value] += 1

                if license_info.copyleft:
                    analysis["copyleft_packages"].append({
                        "name": pkg_name,
                        "license": license_id
                    })

            if license_id not in analysis["by_license"]:
                analysis["by_license"][license_id] = 0
            analysis["by_license"][license_id] += 1

            if not self.is_allowed(license_id):
                analysis["denied_packages"].append({
                    "name": pkg_name,
                    "license": license_id
                })

        return analysis


class VersionAnalyzer:
    """Analyze package versions."""

    def __init__(self):
        self.version_cache: Dict[str, VersionInfo] = {}

    def parse_version(self, version: str) -> Tuple[int, ...]:
        """Parse version string to comparable tuple."""
        version = version.lstrip('v')
        parts = []

        for part in re.split(r'[.\-_]', version):
            # Handle pre-release identifiers
            if part in ['alpha', 'beta', 'rc', 'dev']:
                parts.append(-1)
            else:
                try:
                    parts.append(int(re.sub(r'[^0-9]', '', part) or '0'))
                except ValueError:
                    parts.append(0)

        return tuple(parts)

    def compare_versions(self, v1: str, v2: str) -> int:
        """Compare two versions. Returns -1, 0, or 1."""
        parts1 = self.parse_version(v1)
        parts2 = self.parse_version(v2)

        # Pad with zeros
        max_len = max(len(parts1), len(parts2))
        parts1 = parts1 + (0,) * (max_len - len(parts1))
        parts2 = parts2 + (0,) * (max_len - len(parts2))

        if parts1 < parts2:
            return -1
        elif parts1 > parts2:
            return 1
        return 0

    def is_major_update(self, current: str, latest: str) -> bool:
        """Check if update is a major version bump."""
        current_parts = self.parse_version(current)
        latest_parts = self.parse_version(latest)

        if not current_parts or not latest_parts:
            return False

        return latest_parts[0] > current_parts[0]

    def is_minor_update(self, current: str, latest: str) -> bool:
        """Check if update is a minor version bump."""
        current_parts = self.parse_version(current)
        latest_parts = self.parse_version(latest)

        if len(current_parts) < 2 or len(latest_parts) < 2:
            return False

        return (
            latest_parts[0] == current_parts[0] and
            latest_parts[1] > current_parts[1]
        )

    def count_versions_behind(
        self,
        current: str,
        available_versions: List[str]
    ) -> int:
        """Count how many versions behind current is."""
        sorted_versions = sorted(
            available_versions,
            key=lambda v: self.parse_version(v),
            reverse=True
        )

        count = 0
        for version in sorted_versions:
            if self.compare_versions(current, version) < 0:
                count += 1
            else:
                break

        return count

    def get_update_recommendation(
        self,
        current: str,
        latest: str
    ) -> Dict[str, Any]:
        """Get update recommendation."""
        if self.compare_versions(current, latest) >= 0:
            return {
                "recommendation": "up_to_date",
                "urgency": "none",
                "message": "Package is up to date"
            }

        if self.is_major_update(current, latest):
            return {
                "recommendation": "major_update",
                "urgency": "low",
                "message": f"Major update available: {current} -> {latest}. Review breaking changes.",
                "current": current,
                "latest": latest
            }

        if self.is_minor_update(current, latest):
            return {
                "recommendation": "minor_update",
                "urgency": "medium",
                "message": f"Minor update available: {current} -> {latest}",
                "current": current,
                "latest": latest
            }

        return {
            "recommendation": "patch_update",
            "urgency": "high",
            "message": f"Patch update available: {current} -> {latest}. May contain security fixes.",
            "current": current,
            "latest": latest
        }


class DependencyAnalyzer:
    """
    Comprehensive dependency analysis.

    Combines risk assessment, license checking,
    and version analysis.
    """

    def __init__(self):
        self.license_checker = LicenseChecker()
        self.version_analyzer = VersionAnalyzer()
        self.graph = DependencyGraph()

    def analyze_package(
        self,
        name: str,
        version: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> DependencyRisk:
        """Analyze a single package."""
        metadata = metadata or {}
        risk_factors = []
        recommendations = []

        # Check maintenance status
        last_updated = metadata.get("last_updated")
        if last_updated:
            if isinstance(last_updated, str):
                last_updated = datetime.fromisoformat(last_updated)
            days_since_update = (datetime.now() - last_updated).days

            if days_since_update > 365 * 2:
                risk_factors.append({
                    "factor": "abandoned",
                    "severity": "high",
                    "description": f"No updates in {days_since_update} days"
                })
                recommendations.append("Consider finding an actively maintained alternative")
            elif days_since_update > 365:
                risk_factors.append({
                    "factor": "stale",
                    "severity": "medium",
                    "description": f"No updates in {days_since_update} days"
                })

        # Check download count (popularity indicator)
        downloads = metadata.get("weekly_downloads", 0)
        if downloads < 100:
            risk_factors.append({
                "factor": "low_adoption",
                "severity": "medium",
                "description": f"Low weekly downloads: {downloads}"
            })
            recommendations.append("Verify package quality and maintainer reliability")

        # Check license
        license_id = metadata.get("license")
        if license_id:
            if not self.license_checker.is_allowed(license_id):
                risk_factors.append({
                    "factor": "license_denied",
                    "severity": "critical",
                    "description": f"License {license_id} is not allowed"
                })
                recommendations.append(f"Replace with a package using an approved license")

            license_info = self.license_checker.get_license_info(license_id)
            if license_info and license_info.copyleft:
                risk_factors.append({
                    "factor": "copyleft_license",
                    "severity": "medium",
                    "description": f"Package uses copyleft license: {license_id}"
                })
                recommendations.append("Review copyleft implications for your project")
        else:
            risk_factors.append({
                "factor": "unknown_license",
                "severity": "high",
                "description": "No license information available"
            })
            recommendations.append("Verify license before using in production")

        # Check version
        latest_version = metadata.get("latest_version")
        if latest_version and version != latest_version:
            update_rec = self.version_analyzer.get_update_recommendation(version, latest_version)
            if update_rec["urgency"] == "high":
                risk_factors.append({
                    "factor": "outdated_patch",
                    "severity": "high",
                    "description": f"Patch updates available: {version} -> {latest_version}"
                })
                recommendations.append(f"Update to {latest_version} for potential security fixes")

        # Calculate overall risk
        if any(rf["severity"] == "critical" for rf in risk_factors):
            overall_risk = RiskLevel.CRITICAL
        elif any(rf["severity"] == "high" for rf in risk_factors):
            overall_risk = RiskLevel.HIGH
        elif any(rf["severity"] == "medium" for rf in risk_factors):
            overall_risk = RiskLevel.MEDIUM
        elif risk_factors:
            overall_risk = RiskLevel.LOW
        else:
            overall_risk = RiskLevel.NONE

        return DependencyRisk(
            package_name=name,
            version=version,
            overall_risk=overall_risk,
            risk_factors=risk_factors,
            recommendations=recommendations
        )

    def analyze_dependencies(
        self,
        packages: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Analyze all dependencies."""
        results = {
            "total_packages": len(packages),
            "by_risk": {level.value: 0 for level in RiskLevel},
            "critical_packages": [],
            "high_risk_packages": [],
            "license_analysis": self.license_checker.analyze_licenses(packages),
            "recommendations": []
        }

        for pkg in packages:
            risk = self.analyze_package(
                pkg.get("name", ""),
                pkg.get("version", ""),
                pkg
            )

            results["by_risk"][risk.overall_risk.value] += 1

            if risk.overall_risk == RiskLevel.CRITICAL:
                results["critical_packages"].append(risk.to_dict())
            elif risk.overall_risk == RiskLevel.HIGH:
                results["high_risk_packages"].append(risk.to_dict())

        # Generate overall recommendations
        if results["by_risk"]["critical"] > 0:
            results["recommendations"].append(
                f"URGENT: {results['by_risk']['critical']} packages have critical risks"
            )

        if results["by_risk"]["high"] > 0:
            results["recommendations"].append(
                f"Review {results['by_risk']['high']} high-risk packages"
            )

        if results["license_analysis"]["copyleft_packages"]:
            results["recommendations"].append(
                f"{len(results['license_analysis']['copyleft_packages'])} packages use copyleft licenses"
            )

        return results

    def get_health_score(self, analysis: Dict[str, Any]) -> float:
        """Calculate overall dependency health score (0-100)."""
        total = analysis.get("total_packages", 0)
        if total == 0:
            return 100.0

        # Weight each risk level
        weights = {
            "critical": 25,
            "high": 15,
            "medium": 5,
            "low": 1,
            "none": 0
        }

        penalty = sum(
            analysis["by_risk"].get(level, 0) * weight
            for level, weight in weights.items()
        )

        max_penalty = total * 25  # If all were critical
        score = max(0, 100 - (penalty / max_penalty * 100))

        return round(score, 1)
