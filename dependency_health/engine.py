"""
Dependency Health Monitor Engine
Owner: Dev (Coder Agent)

Track outdated dependencies, security vulnerabilities, and breaking changes
in libraries with CVE scanning, upgrade paths, and license compliance.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple
import hashlib
import uuid


class DependencyType(Enum):
    """Types of dependencies."""
    RUNTIME = "runtime"
    DEVELOPMENT = "development"
    BUILD = "build"
    TEST = "test"
    OPTIONAL = "optional"


class HealthStatus(Enum):
    """Health status of a dependency."""
    HEALTHY = "healthy"
    OUTDATED = "outdated"
    VULNERABLE = "vulnerable"
    DEPRECATED = "deprecated"
    UNMAINTAINED = "unmaintained"
    LICENSE_ISSUE = "license_issue"


class VulnerabilitySeverity(Enum):
    """Severity levels for vulnerabilities."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNKNOWN = "unknown"


class LicenseCompatibility(Enum):
    """License compatibility status."""
    COMPATIBLE = "compatible"
    REQUIRES_REVIEW = "requires_review"
    INCOMPATIBLE = "incompatible"
    UNKNOWN = "unknown"


class UpdateType(Enum):
    """Types of updates."""
    PATCH = "patch"
    MINOR = "minor"
    MAJOR = "major"


@dataclass
class Vulnerability:
    """A security vulnerability."""
    id: str = ""  # CVE ID
    title: str = ""
    description: str = ""
    severity: VulnerabilitySeverity = VulnerabilitySeverity.UNKNOWN
    cvss_score: float = 0.0
    affected_versions: str = ""
    fixed_version: Optional[str] = None
    published_at: datetime = field(default_factory=datetime.now)
    references: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "severity": self.severity.value,
            "cvss_score": self.cvss_score,
            "fixed_version": self.fixed_version,
            "published_at": self.published_at.isoformat(),
        }


@dataclass
class License:
    """Software license information."""
    spdx_id: str = ""
    name: str = ""
    url: str = ""
    is_osi_approved: bool = False
    is_copyleft: bool = False
    compatibility: LicenseCompatibility = LicenseCompatibility.UNKNOWN

    def to_dict(self) -> Dict[str, Any]:
        return {
            "spdx_id": self.spdx_id,
            "name": self.name,
            "is_osi_approved": self.is_osi_approved,
            "compatibility": self.compatibility.value,
        }


@dataclass
class BreakingChange:
    """A breaking change in a dependency."""
    version: str = ""
    description: str = ""
    migration_guide: str = ""
    affected_apis: List[str] = field(default_factory=list)
    impact_level: str = "medium"


@dataclass
class Dependency:
    """A project dependency."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    current_version: str = ""
    latest_version: str = ""
    latest_stable: str = ""
    dep_type: DependencyType = DependencyType.RUNTIME
    health_status: HealthStatus = HealthStatus.HEALTHY
    repository_url: str = ""

    # Vulnerability tracking
    vulnerabilities: List[Vulnerability] = field(default_factory=list)

    # Version info
    last_published: Optional[datetime] = None
    last_commit: Optional[datetime] = None

    # License
    license: Optional[License] = None

    # Breaking changes
    breaking_changes: List[BreakingChange] = field(default_factory=list)

    # Metrics
    weekly_downloads: int = 0
    stars: int = 0
    open_issues: int = 0
    days_since_update: int = 0

    @property
    def has_vulnerabilities(self) -> bool:
        return len(self.vulnerabilities) > 0

    @property
    def update_available(self) -> bool:
        return self.current_version != self.latest_version

    def get_update_type(self) -> Optional[UpdateType]:
        """Determine the type of update available."""
        if not self.update_available:
            return None

        current = self._parse_version(self.current_version)
        latest = self._parse_version(self.latest_version)

        if current[0] != latest[0]:
            return UpdateType.MAJOR
        elif current[1] != latest[1]:
            return UpdateType.MINOR
        else:
            return UpdateType.PATCH

    def _parse_version(self, version: str) -> Tuple[int, int, int]:
        """Parse semantic version."""
        parts = version.lstrip("v^~").split(".")
        return (
            int(parts[0]) if len(parts) > 0 else 0,
            int(parts[1]) if len(parts) > 1 else 0,
            int(parts[2].split("-")[0]) if len(parts) > 2 else 0,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "current_version": self.current_version,
            "latest_version": self.latest_version,
            "dep_type": self.dep_type.value,
            "health_status": self.health_status.value,
            "vulnerability_count": len(self.vulnerabilities),
            "update_available": self.update_available,
            "update_type": self.get_update_type().value if self.get_update_type() else None,
            "license": self.license.spdx_id if self.license else "Unknown",
        }


@dataclass
class ScanResult:
    """Results of a dependency scan."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    scanned_at: datetime = field(default_factory=datetime.now)
    project_name: str = ""
    total_dependencies: int = 0
    dependencies: List[Dependency] = field(default_factory=list)
    vulnerability_count: int = 0
    outdated_count: int = 0
    license_issues: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "scanned_at": self.scanned_at.isoformat(),
            "project_name": self.project_name,
            "total_dependencies": self.total_dependencies,
            "vulnerability_count": self.vulnerability_count,
            "outdated_count": self.outdated_count,
            "license_issues": self.license_issues,
        }


class CVEDatabase:
    """Vulnerability database (CVE, NVD, OSV)."""

    def __init__(self):
        self._vulnerabilities: Dict[str, List[Vulnerability]] = {}
        self._initialize_sample_data()

    def _initialize_sample_data(self):
        """Initialize with sample vulnerability data."""
        self._vulnerabilities = {
            "lodash": [
                Vulnerability(
                    id="CVE-2021-23337",
                    title="Command Injection in lodash",
                    severity=VulnerabilitySeverity.HIGH,
                    cvss_score=7.2,
                    affected_versions="<4.17.21",
                    fixed_version="4.17.21",
                ),
            ],
            "axios": [
                Vulnerability(
                    id="CVE-2023-45857",
                    title="SSRF in axios",
                    severity=VulnerabilitySeverity.MEDIUM,
                    cvss_score=5.9,
                    affected_versions="<1.6.0",
                    fixed_version="1.6.0",
                ),
            ],
        }

    def get_vulnerabilities(self, package_name: str, version: str) -> List[Vulnerability]:
        """Get vulnerabilities for a package version."""
        return self._vulnerabilities.get(package_name.lower(), [])

    def lookup_cve(self, cve_id: str) -> Optional[Vulnerability]:
        """Look up a specific CVE."""
        for vulns in self._vulnerabilities.values():
            for vuln in vulns:
                if vuln.id == cve_id:
                    return vuln
        return None


class PackageRegistry:
    """Package registry interface (npm, PyPI, etc.)."""

    def __init__(self):
        self._packages: Dict[str, Dict[str, Any]] = {}
        self._initialize_sample_data()

    def _initialize_sample_data(self):
        """Initialize with sample package data."""
        self._packages = {
            "react": {
                "latest": "18.2.0",
                "latest_stable": "18.2.0",
                "license": "MIT",
                "last_published": datetime.now() - timedelta(days=30),
                "weekly_downloads": 15000000,
            },
            "lodash": {
                "latest": "4.17.21",
                "latest_stable": "4.17.21",
                "license": "MIT",
                "last_published": datetime.now() - timedelta(days=180),
                "weekly_downloads": 30000000,
            },
            "axios": {
                "latest": "1.6.2",
                "latest_stable": "1.6.2",
                "license": "MIT",
                "last_published": datetime.now() - timedelta(days=7),
                "weekly_downloads": 20000000,
            },
        }

    def get_package_info(self, name: str) -> Optional[Dict[str, Any]]:
        """Get package information."""
        return self._packages.get(name.lower())

    def get_latest_version(self, name: str) -> Optional[str]:
        """Get latest version of a package."""
        info = self._packages.get(name.lower())
        return info["latest"] if info else None


class LicenseChecker:
    """Checks license compatibility."""

    def __init__(self):
        self._compatible_licenses: Set[str] = {
            "MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause",
            "ISC", "Unlicense", "CC0-1.0",
        }
        self._copyleft_licenses: Set[str] = {
            "GPL-2.0", "GPL-3.0", "LGPL-2.1", "LGPL-3.0",
            "AGPL-3.0", "MPL-2.0",
        }

    def check_license(self, spdx_id: str) -> License:
        """Check license compatibility."""
        license_info = License(
            spdx_id=spdx_id,
            name=spdx_id,
            is_osi_approved=spdx_id in self._compatible_licenses or
                           spdx_id in self._copyleft_licenses,
            is_copyleft=spdx_id in self._copyleft_licenses,
        )

        if spdx_id in self._compatible_licenses:
            license_info.compatibility = LicenseCompatibility.COMPATIBLE
        elif spdx_id in self._copyleft_licenses:
            license_info.compatibility = LicenseCompatibility.REQUIRES_REVIEW
        else:
            license_info.compatibility = LicenseCompatibility.UNKNOWN

        return license_info


class UpgradePathAnalyzer:
    """Analyzes upgrade paths for dependencies."""

    def analyze(
        self,
        dependency: Dependency,
        target_version: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Analyze upgrade path for a dependency."""
        target = target_version or dependency.latest_version
        update_type = dependency.get_update_type()

        path = {
            "current": dependency.current_version,
            "target": target,
            "update_type": update_type.value if update_type else None,
            "breaking_changes": [],
            "risk_level": "low",
            "recommendation": "",
        }

        if update_type == UpdateType.MAJOR:
            path["risk_level"] = "high"
            path["breaking_changes"] = [
                bc.__dict__ for bc in dependency.breaking_changes
            ]
            path["recommendation"] = "Review breaking changes carefully before upgrading"
        elif update_type == UpdateType.MINOR:
            path["risk_level"] = "medium"
            path["recommendation"] = "Test thoroughly in staging environment"
        else:
            path["risk_level"] = "low"
            path["recommendation"] = "Safe to upgrade"

        return path


class PRCreator:
    """Creates automated PRs for dependency updates."""

    def create_update_pr(
        self,
        dependency: Dependency,
        target_version: str,
    ) -> Dict[str, Any]:
        """Create a PR for dependency update (simulated)."""
        return {
            "success": True,
            "pr_id": str(uuid.uuid4())[:8],
            "title": f"chore(deps): update {dependency.name} from {dependency.current_version} to {target_version}",
            "branch": f"deps/{dependency.name}-{target_version}",
            "status": "created",
            "changes": [
                f"Updated {dependency.name} to {target_version}",
            ],
        }

    def create_security_pr(
        self,
        dependency: Dependency,
        vulnerability: Vulnerability,
    ) -> Dict[str, Any]:
        """Create a PR to fix a security vulnerability."""
        return {
            "success": True,
            "pr_id": str(uuid.uuid4())[:8],
            "title": f"security: fix {vulnerability.id} in {dependency.name}",
            "branch": f"security/{vulnerability.id}",
            "status": "created",
            "priority": "high" if vulnerability.severity in [
                VulnerabilitySeverity.CRITICAL,
                VulnerabilitySeverity.HIGH
            ] else "normal",
        }


class DependencyHealthEngine:
    """
    Main dependency health monitoring engine.

    Features:
    - Vulnerability detection from CVE databases
    - Outdated package detection
    - Breaking change impact analysis
    - License compliance checking
    - Automated PR creation for updates
    """

    def __init__(self):
        self.cve_db = CVEDatabase()
        self.registry = PackageRegistry()
        self.license_checker = LicenseChecker()
        self.upgrade_analyzer = UpgradePathAnalyzer()
        self.pr_creator = PRCreator()
        self._scans: Dict[str, ScanResult] = {}

    def scan_dependencies(
        self,
        project_name: str,
        dependencies: List[Dict[str, str]],
    ) -> ScanResult:
        """Scan project dependencies for issues."""
        result = ScanResult(project_name=project_name)

        for dep_info in dependencies:
            name = dep_info.get("name", "")
            version = dep_info.get("version", "")
            dep_type = dep_info.get("type", "runtime")

            dependency = self._analyze_dependency(name, version, dep_type)
            result.dependencies.append(dependency)

            if dependency.has_vulnerabilities:
                result.vulnerability_count += len(dependency.vulnerabilities)

            if dependency.update_available:
                result.outdated_count += 1

            if dependency.license and \
               dependency.license.compatibility != LicenseCompatibility.COMPATIBLE:
                result.license_issues += 1

        result.total_dependencies = len(result.dependencies)

        # Determine overall health
        for dep in result.dependencies:
            if dep.has_vulnerabilities:
                dep.health_status = HealthStatus.VULNERABLE
            elif dep.update_available:
                update_type = dep.get_update_type()
                if update_type == UpdateType.MAJOR:
                    dep.health_status = HealthStatus.OUTDATED
            elif dep.days_since_update > 365:
                dep.health_status = HealthStatus.UNMAINTAINED

        self._scans[result.id] = result
        return result

    def _analyze_dependency(
        self,
        name: str,
        version: str,
        dep_type: str,
    ) -> Dependency:
        """Analyze a single dependency."""
        dependency = Dependency(
            name=name,
            current_version=version,
            dep_type=DependencyType(dep_type) if dep_type in [
                e.value for e in DependencyType
            ] else DependencyType.RUNTIME,
        )

        # Get package info
        pkg_info = self.registry.get_package_info(name)
        if pkg_info:
            dependency.latest_version = pkg_info.get("latest", version)
            dependency.latest_stable = pkg_info.get("latest_stable", version)
            dependency.weekly_downloads = pkg_info.get("weekly_downloads", 0)

            if pkg_info.get("last_published"):
                dependency.last_published = pkg_info["last_published"]
                dependency.days_since_update = (
                    datetime.now() - dependency.last_published
                ).days

            # Check license
            if pkg_info.get("license"):
                dependency.license = self.license_checker.check_license(
                    pkg_info["license"]
                )
        else:
            dependency.latest_version = version

        # Check for vulnerabilities
        dependency.vulnerabilities = self.cve_db.get_vulnerabilities(name, version)

        return dependency

    def get_vulnerability_report(self, scan_id: str) -> Dict[str, Any]:
        """Get a vulnerability report for a scan."""
        scan = self._scans.get(scan_id)
        if not scan:
            return {"error": "Scan not found"}

        vulnerable_deps = [
            d for d in scan.dependencies if d.has_vulnerabilities
        ]

        all_vulns = []
        for dep in vulnerable_deps:
            for vuln in dep.vulnerabilities:
                all_vulns.append({
                    "dependency": dep.name,
                    "version": dep.current_version,
                    **vuln.to_dict(),
                })

        # Sort by severity
        severity_order = {
            VulnerabilitySeverity.CRITICAL: 0,
            VulnerabilitySeverity.HIGH: 1,
            VulnerabilitySeverity.MEDIUM: 2,
            VulnerabilitySeverity.LOW: 3,
            VulnerabilitySeverity.UNKNOWN: 4,
        }

        all_vulns.sort(key=lambda v: severity_order.get(
            VulnerabilitySeverity(v["severity"]), 4
        ))

        return {
            "scan_id": scan_id,
            "total_vulnerabilities": len(all_vulns),
            "critical": len([v for v in all_vulns if v["severity"] == "critical"]),
            "high": len([v for v in all_vulns if v["severity"] == "high"]),
            "medium": len([v for v in all_vulns if v["severity"] == "medium"]),
            "low": len([v for v in all_vulns if v["severity"] == "low"]),
            "vulnerabilities": all_vulns,
        }

    def get_upgrade_recommendations(self, scan_id: str) -> List[Dict[str, Any]]:
        """Get upgrade recommendations for a scan."""
        scan = self._scans.get(scan_id)
        if not scan:
            return []

        recommendations = []

        for dep in scan.dependencies:
            if not dep.update_available:
                continue

            path = self.upgrade_analyzer.analyze(dep)

            recommendations.append({
                "dependency": dep.name,
                "current": dep.current_version,
                "recommended": dep.latest_stable or dep.latest_version,
                "update_type": path["update_type"],
                "risk_level": path["risk_level"],
                "has_vulnerabilities": dep.has_vulnerabilities,
                "recommendation": path["recommendation"],
            })

        # Sort: vulnerabilities first, then by risk
        recommendations.sort(
            key=lambda r: (
                not r["has_vulnerabilities"],
                {"high": 0, "medium": 1, "low": 2}.get(r["risk_level"], 3)
            )
        )

        return recommendations

    def create_update_pr(
        self,
        dependency_name: str,
        target_version: str,
        scan_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create an automated PR for a dependency update."""
        # Find dependency
        dep = None
        if scan_id and scan_id in self._scans:
            for d in self._scans[scan_id].dependencies:
                if d.name == dependency_name:
                    dep = d
                    break

        if not dep:
            dep = self._analyze_dependency(dependency_name, "0.0.0", "runtime")
            dep.latest_version = target_version

        return self.pr_creator.create_update_pr(dep, target_version)

    def get_license_report(self, scan_id: str) -> Dict[str, Any]:
        """Get a license compliance report."""
        scan = self._scans.get(scan_id)
        if not scan:
            return {"error": "Scan not found"}

        licenses = {}
        issues = []

        for dep in scan.dependencies:
            if not dep.license:
                issues.append({
                    "dependency": dep.name,
                    "issue": "Unknown license",
                })
                continue

            spdx = dep.license.spdx_id
            if spdx not in licenses:
                licenses[spdx] = []
            licenses[spdx].append(dep.name)

            if dep.license.compatibility == LicenseCompatibility.REQUIRES_REVIEW:
                issues.append({
                    "dependency": dep.name,
                    "license": spdx,
                    "issue": "Copyleft license requires review",
                })
            elif dep.license.compatibility == LicenseCompatibility.INCOMPATIBLE:
                issues.append({
                    "dependency": dep.name,
                    "license": spdx,
                    "issue": "Potentially incompatible license",
                })

        return {
            "scan_id": scan_id,
            "licenses": licenses,
            "issue_count": len(issues),
            "issues": issues,
        }

    def get_health_summary(self, scan_id: str) -> Dict[str, Any]:
        """Get overall health summary."""
        scan = self._scans.get(scan_id)
        if not scan:
            return {"error": "Scan not found"}

        health_counts = {status.value: 0 for status in HealthStatus}
        for dep in scan.dependencies:
            health_counts[dep.health_status.value] += 1

        return {
            "scan_id": scan_id,
            "project": scan.project_name,
            "total_dependencies": scan.total_dependencies,
            "health_distribution": health_counts,
            "vulnerability_count": scan.vulnerability_count,
            "outdated_count": scan.outdated_count,
            "license_issues": scan.license_issues,
            "health_score": self._calculate_health_score(scan),
        }

    def _calculate_health_score(self, scan: ScanResult) -> float:
        """Calculate overall health score (0-100)."""
        if scan.total_dependencies == 0:
            return 100.0

        score = 100.0

        # Deduct for vulnerabilities
        score -= min(50, scan.vulnerability_count * 10)

        # Deduct for outdated
        outdated_ratio = scan.outdated_count / scan.total_dependencies
        score -= outdated_ratio * 20

        # Deduct for license issues
        score -= min(20, scan.license_issues * 5)

        return max(0, score)


# Global instance
dependency_health_engine = DependencyHealthEngine()
