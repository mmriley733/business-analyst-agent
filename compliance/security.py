"""
Security Scanning
Owner: Dev (Coder Agent)

Security vulnerability scanning and policy enforcement.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
import uuid
import re

logger = logging.getLogger(__name__)


class ThreatLevel(str, Enum):
    """Threat severity levels."""
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class VulnerabilityCategory(str, Enum):
    """Vulnerability categories."""
    INJECTION = "injection"
    AUTHENTICATION = "authentication"
    AUTHORIZATION = "authorization"
    CRYPTOGRAPHY = "cryptography"
    CONFIGURATION = "configuration"
    DATA_EXPOSURE = "data_exposure"
    DEPENDENCY = "dependency"
    INPUT_VALIDATION = "input_validation"
    LOGGING = "logging"
    NETWORK = "network"
    CUSTOM = "custom"


class ScanType(str, Enum):
    """Types of security scans."""
    CODE = "code"
    DEPENDENCY = "dependency"
    CONFIGURATION = "configuration"
    NETWORK = "network"
    CONTAINER = "container"
    API = "api"


class PolicyEnforcement(str, Enum):
    """Policy enforcement modes."""
    AUDIT = "audit"  # Log only
    WARN = "warn"  # Warn but allow
    BLOCK = "block"  # Block action
    AUTO_REMEDIATE = "auto_remediate"  # Fix automatically


@dataclass
class Vulnerability:
    """A security vulnerability."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    description: str = ""
    category: VulnerabilityCategory = VulnerabilityCategory.CUSTOM
    threat_level: ThreatLevel = ThreatLevel.MEDIUM

    # Location
    file_path: str = ""
    line_number: Optional[int] = None
    code_snippet: str = ""
    component: str = ""
    version: str = ""

    # References
    cve_id: Optional[str] = None
    cwe_id: Optional[str] = None
    cvss_score: Optional[float] = None
    references: List[str] = field(default_factory=list)

    # Remediation
    remediation: str = ""
    remediation_effort: str = ""  # low, medium, high
    fix_available: bool = False

    # Status
    status: str = "open"  # open, in_progress, resolved, ignored
    assigned_to: str = ""
    false_positive: bool = False

    # Timestamps
    discovered_at: datetime = field(default_factory=datetime.utcnow)
    resolved_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "category": self.category.value,
            "threat_level": self.threat_level.value,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "cve_id": self.cve_id,
            "cvss_score": self.cvss_score,
            "status": self.status,
            "fix_available": self.fix_available,
        }


@dataclass
class ScanRule:
    """A security scan rule."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    category: VulnerabilityCategory = VulnerabilityCategory.CUSTOM
    threat_level: ThreatLevel = ThreatLevel.MEDIUM

    # Detection
    pattern: str = ""  # Regex pattern
    file_patterns: List[str] = field(default_factory=list)  # File globs
    detector: Optional[Callable] = None  # Custom detector

    # Metadata
    cwe_id: str = ""
    remediation: str = ""
    enabled: bool = True

    def matches(self, content: str) -> List[Dict[str, Any]]:
        """Find matches in content."""
        if not self.pattern:
            return []

        matches = []
        for match in re.finditer(self.pattern, content, re.MULTILINE | re.IGNORECASE):
            # Calculate line number
            line_num = content[:match.start()].count('\n') + 1
            matches.append({
                "start": match.start(),
                "end": match.end(),
                "line": line_num,
                "text": match.group(),
            })
        return matches


@dataclass
class ScanResult:
    """Result of a security scan."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    scan_type: ScanType = ScanType.CODE

    # Vulnerabilities
    vulnerabilities: List[Vulnerability] = field(default_factory=list)

    # Summary
    total_issues: int = 0
    by_severity: Dict[str, int] = field(default_factory=dict)
    by_category: Dict[str, int] = field(default_factory=dict)

    # Scope
    files_scanned: int = 0
    lines_scanned: int = 0
    dependencies_checked: int = 0

    # Timing
    started_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    scan_duration_ms: float = 0.0

    # Status
    status: str = "running"  # running, completed, failed

    def add_vulnerability(self, vuln: Vulnerability) -> None:
        """Add a vulnerability."""
        self.vulnerabilities.append(vuln)
        self.total_issues += 1
        self.by_severity[vuln.threat_level.value] = self.by_severity.get(
            vuln.threat_level.value, 0
        ) + 1
        self.by_category[vuln.category.value] = self.by_category.get(
            vuln.category.value, 0
        ) + 1

    def complete(self) -> None:
        """Mark scan as complete."""
        self.completed_at = datetime.utcnow()
        self.scan_duration_ms = (self.completed_at - self.started_at).total_seconds() * 1000
        self.status = "completed"

    def get_critical_count(self) -> int:
        """Get count of critical issues."""
        return self.by_severity.get(ThreatLevel.CRITICAL.value, 0)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "scan_type": self.scan_type.value,
            "total_issues": self.total_issues,
            "by_severity": self.by_severity,
            "by_category": self.by_category,
            "files_scanned": self.files_scanned,
            "scan_duration_ms": self.scan_duration_ms,
            "status": self.status,
        }


@dataclass
class SecurityPolicy:
    """A security policy."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""

    # Rules
    rules: List[ScanRule] = field(default_factory=list)

    # Thresholds
    max_critical: int = 0
    max_high: int = 5
    max_medium: int = 20
    max_low: int = 100

    # Enforcement
    enforcement: PolicyEnforcement = PolicyEnforcement.WARN
    block_on_critical: bool = True

    # Scope
    applies_to_paths: List[str] = field(default_factory=list)
    excludes_paths: List[str] = field(default_factory=list)

    # Status
    active: bool = True

    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def check_thresholds(self, result: ScanResult) -> Dict[str, Any]:
        """Check if result exceeds thresholds."""
        violations = []

        critical = result.by_severity.get(ThreatLevel.CRITICAL.value, 0)
        high = result.by_severity.get(ThreatLevel.HIGH.value, 0)
        medium = result.by_severity.get(ThreatLevel.MEDIUM.value, 0)
        low = result.by_severity.get(ThreatLevel.LOW.value, 0)

        if critical > self.max_critical:
            violations.append({
                "level": "critical",
                "threshold": self.max_critical,
                "actual": critical,
            })
        if high > self.max_high:
            violations.append({
                "level": "high",
                "threshold": self.max_high,
                "actual": high,
            })
        if medium > self.max_medium:
            violations.append({
                "level": "medium",
                "threshold": self.max_medium,
                "actual": medium,
            })
        if low > self.max_low:
            violations.append({
                "level": "low",
                "threshold": self.max_low,
                "actual": low,
            })

        passed = len(violations) == 0
        should_block = not passed and (
            self.enforcement == PolicyEnforcement.BLOCK or
            (self.block_on_critical and critical > 0)
        )

        return {
            "passed": passed,
            "violations": violations,
            "should_block": should_block,
            "enforcement": self.enforcement.value,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "enforcement": self.enforcement.value,
            "rule_count": len(self.rules),
            "thresholds": {
                "critical": self.max_critical,
                "high": self.max_high,
                "medium": self.max_medium,
                "low": self.max_low,
            },
            "active": self.active,
        }


class SecurityScanner:
    """
    Security vulnerability scanner.

    Features:
    - Code scanning
    - Dependency scanning
    - Configuration scanning
    - Policy enforcement
    """

    def __init__(self):
        self._rules: Dict[str, ScanRule] = {}
        self._policies: Dict[str, SecurityPolicy] = {}
        self._scan_history: List[ScanResult] = []
        self._vulnerability_db: Dict[str, Vulnerability] = {}

        # Initialize default rules
        self._init_default_rules()

    def _init_default_rules(self):
        """Initialize default scanning rules."""
        rules = [
            # Injection
            ScanRule(
                name="SQL Injection",
                description="Potential SQL injection vulnerability",
                category=VulnerabilityCategory.INJECTION,
                threat_level=ThreatLevel.CRITICAL,
                pattern=r'(?:execute|query)\s*\(\s*["\'].*\+|f["\'].*\{.*\}.*(?:SELECT|INSERT|UPDATE|DELETE)',
                file_patterns=["*.py", "*.js", "*.ts"],
                cwe_id="CWE-89",
                remediation="Use parameterized queries or prepared statements",
            ),
            ScanRule(
                name="Command Injection",
                description="Potential command injection vulnerability",
                category=VulnerabilityCategory.INJECTION,
                threat_level=ThreatLevel.CRITICAL,
                pattern=r'(?:os\.system|subprocess\.call|exec)\s*\([^)]*\+',
                file_patterns=["*.py"],
                cwe_id="CWE-78",
                remediation="Use subprocess with shell=False and pass arguments as list",
            ),
            ScanRule(
                name="XSS Vulnerability",
                description="Potential cross-site scripting",
                category=VulnerabilityCategory.INJECTION,
                threat_level=ThreatLevel.HIGH,
                pattern=r'innerHTML\s*=|document\.write\s*\(',
                file_patterns=["*.js", "*.ts", "*.jsx", "*.tsx"],
                cwe_id="CWE-79",
                remediation="Use textContent or sanitize HTML",
            ),

            # Authentication
            ScanRule(
                name="Hardcoded Credentials",
                description="Hardcoded password or secret",
                category=VulnerabilityCategory.AUTHENTICATION,
                threat_level=ThreatLevel.HIGH,
                pattern=r'(?:password|secret|api_key|apikey|auth_token)\s*=\s*["\'][^"\']{8,}["\']',
                file_patterns=["*.py", "*.js", "*.ts", "*.json", "*.yaml", "*.yml"],
                cwe_id="CWE-798",
                remediation="Use environment variables or secret management",
            ),
            ScanRule(
                name="Weak Password Hashing",
                description="Use of weak hashing algorithm",
                category=VulnerabilityCategory.CRYPTOGRAPHY,
                threat_level=ThreatLevel.HIGH,
                pattern=r'(?:md5|sha1)\s*\(|hashlib\.(?:md5|sha1)',
                file_patterns=["*.py"],
                cwe_id="CWE-328",
                remediation="Use bcrypt, scrypt, or argon2 for passwords",
            ),

            # Cryptography
            ScanRule(
                name="Weak Encryption",
                description="Use of weak encryption algorithm",
                category=VulnerabilityCategory.CRYPTOGRAPHY,
                threat_level=ThreatLevel.MEDIUM,
                pattern=r'DES|RC4|Blowfish|ECB',
                file_patterns=["*.py", "*.js", "*.ts"],
                cwe_id="CWE-327",
                remediation="Use AES-GCM or ChaCha20-Poly1305",
            ),

            # Data Exposure
            ScanRule(
                name="Debug Mode Enabled",
                description="Debug mode enabled in production",
                category=VulnerabilityCategory.CONFIGURATION,
                threat_level=ThreatLevel.MEDIUM,
                pattern=r'DEBUG\s*=\s*True|app\.debug\s*=\s*True',
                file_patterns=["*.py", "settings.py", "config.py"],
                cwe_id="CWE-489",
                remediation="Disable debug mode in production",
            ),
            ScanRule(
                name="Sensitive Data Logging",
                description="Logging sensitive information",
                category=VulnerabilityCategory.LOGGING,
                threat_level=ThreatLevel.MEDIUM,
                pattern=r'log(?:ger)?\.(?:debug|info|warning|error)\s*\([^)]*(?:password|secret|token|key)',
                file_patterns=["*.py"],
                cwe_id="CWE-532",
                remediation="Redact sensitive data before logging",
            ),

            # Input Validation
            ScanRule(
                name="Path Traversal",
                description="Potential path traversal vulnerability",
                category=VulnerabilityCategory.INPUT_VALIDATION,
                threat_level=ThreatLevel.HIGH,
                pattern=r'open\s*\([^)]*\+|os\.path\.join\s*\([^)]*\+',
                file_patterns=["*.py"],
                cwe_id="CWE-22",
                remediation="Validate and sanitize file paths",
            ),

            # Network
            ScanRule(
                name="Insecure HTTP",
                description="Use of insecure HTTP connection",
                category=VulnerabilityCategory.NETWORK,
                threat_level=ThreatLevel.LOW,
                pattern=r'http://(?!localhost|127\.0\.0\.1)',
                file_patterns=["*.py", "*.js", "*.ts", "*.json"],
                cwe_id="CWE-319",
                remediation="Use HTTPS for external connections",
            ),
            ScanRule(
                name="SSL Verification Disabled",
                description="SSL certificate verification disabled",
                category=VulnerabilityCategory.NETWORK,
                threat_level=ThreatLevel.HIGH,
                pattern=r'verify\s*=\s*False|ssl_verify\s*=\s*False|NODE_TLS_REJECT_UNAUTHORIZED\s*=\s*["\']0["\']',
                file_patterns=["*.py", "*.js"],
                cwe_id="CWE-295",
                remediation="Enable SSL certificate verification",
            ),
        ]

        for rule in rules:
            self._rules[rule.id] = rule

    def add_rule(self, rule: ScanRule) -> None:
        """Add a scanning rule."""
        self._rules[rule.id] = rule

    def get_rule(self, rule_id: str) -> Optional[ScanRule]:
        """Get a rule."""
        return self._rules.get(rule_id)

    def list_rules(
        self,
        category: VulnerabilityCategory = None,
    ) -> List[ScanRule]:
        """List rules."""
        rules = [r for r in self._rules.values() if r.enabled]
        if category:
            rules = [r for r in rules if r.category == category]
        return rules

    async def scan_code(
        self,
        content: str,
        file_path: str = "",
        rules: List[ScanRule] = None,
    ) -> ScanResult:
        """Scan code for vulnerabilities."""
        result = ScanResult(scan_type=ScanType.CODE)
        result.files_scanned = 1
        result.lines_scanned = content.count('\n') + 1

        scan_rules = rules or list(self._rules.values())

        for rule in scan_rules:
            if not rule.enabled:
                continue

            # Check file pattern match
            if rule.file_patterns and file_path:
                import fnmatch
                if not any(fnmatch.fnmatch(file_path, p) for p in rule.file_patterns):
                    continue

            # Find matches
            matches = rule.matches(content)

            for match in matches:
                vuln = Vulnerability(
                    title=rule.name,
                    description=rule.description,
                    category=rule.category,
                    threat_level=rule.threat_level,
                    file_path=file_path,
                    line_number=match["line"],
                    code_snippet=match["text"],
                    cwe_id=rule.cwe_id,
                    remediation=rule.remediation,
                )
                result.add_vulnerability(vuln)
                self._vulnerability_db[vuln.id] = vuln

        result.complete()
        self._scan_history.append(result)

        return result

    async def scan_files(
        self,
        file_paths: List[str],
        rules: List[ScanRule] = None,
    ) -> ScanResult:
        """Scan multiple files."""
        result = ScanResult(scan_type=ScanType.CODE)

        for path in file_paths:
            try:
                # Would read file
                content = f"# Placeholder content for {path}"
                file_result = await self.scan_code(content, path, rules)

                for vuln in file_result.vulnerabilities:
                    result.add_vulnerability(vuln)

                result.files_scanned += 1
                result.lines_scanned += file_result.lines_scanned

            except Exception as e:
                logger.error(f"Failed to scan {path}: {e}")

        result.complete()
        self._scan_history.append(result)

        return result

    async def scan_dependencies(
        self,
        dependencies: List[Dict[str, str]],
    ) -> ScanResult:
        """Scan dependencies for vulnerabilities."""
        result = ScanResult(scan_type=ScanType.DEPENDENCY)
        result.dependencies_checked = len(dependencies)

        # Would check against vulnerability database
        # Mock some findings
        for dep in dependencies:
            name = dep.get("name", "")
            version = dep.get("version", "")

            # Mock vulnerability check
            if "old" in version or "1.0" in version:
                vuln = Vulnerability(
                    title=f"Outdated dependency: {name}",
                    description=f"Dependency {name}@{version} has known vulnerabilities",
                    category=VulnerabilityCategory.DEPENDENCY,
                    threat_level=ThreatLevel.MEDIUM,
                    component=name,
                    version=version,
                    fix_available=True,
                    remediation=f"Update {name} to latest version",
                )
                result.add_vulnerability(vuln)

        result.complete()
        self._scan_history.append(result)

        return result

    def create_policy(
        self,
        name: str,
        description: str = "",
        enforcement: PolicyEnforcement = PolicyEnforcement.WARN,
        **kwargs,
    ) -> SecurityPolicy:
        """Create a security policy."""
        policy = SecurityPolicy(
            name=name,
            description=description,
            enforcement=enforcement,
            **kwargs,
        )

        self._policies[policy.id] = policy
        logger.info(f"Security policy created: {name}")
        return policy

    def get_policy(self, policy_id: str) -> Optional[SecurityPolicy]:
        """Get a policy."""
        return self._policies.get(policy_id)

    def list_policies(self) -> List[SecurityPolicy]:
        """List policies."""
        return [p for p in self._policies.values() if p.active]

    def evaluate_against_policy(
        self,
        result: ScanResult,
        policy_id: str,
    ) -> Dict[str, Any]:
        """Evaluate scan result against a policy."""
        policy = self._policies.get(policy_id)
        if not policy:
            return {"error": "Policy not found"}

        return policy.check_thresholds(result)

    def get_vulnerability(
        self,
        vuln_id: str,
    ) -> Optional[Vulnerability]:
        """Get a vulnerability."""
        return self._vulnerability_db.get(vuln_id)

    def update_vulnerability_status(
        self,
        vuln_id: str,
        status: str,
        assigned_to: str = "",
        false_positive: bool = False,
    ) -> Optional[Vulnerability]:
        """Update vulnerability status."""
        vuln = self._vulnerability_db.get(vuln_id)
        if not vuln:
            return None

        vuln.status = status
        if assigned_to:
            vuln.assigned_to = assigned_to
        if false_positive:
            vuln.false_positive = True

        if status == "resolved":
            vuln.resolved_at = datetime.utcnow()

        return vuln

    def get_scan_history(
        self,
        limit: int = 50,
        scan_type: ScanType = None,
    ) -> List[ScanResult]:
        """Get scan history."""
        history = self._scan_history

        if scan_type:
            history = [s for s in history if s.scan_type == scan_type]

        return sorted(history, key=lambda s: s.started_at, reverse=True)[:limit]

    def get_open_vulnerabilities(
        self,
        min_severity: ThreatLevel = None,
    ) -> List[Vulnerability]:
        """Get open vulnerabilities."""
        vulns = [
            v for v in self._vulnerability_db.values()
            if v.status == "open" and not v.false_positive
        ]

        if min_severity:
            severity_order = [ThreatLevel.INFO, ThreatLevel.LOW, ThreatLevel.MEDIUM, ThreatLevel.HIGH, ThreatLevel.CRITICAL]
            min_index = severity_order.index(min_severity)
            vulns = [
                v for v in vulns
                if severity_order.index(v.threat_level) >= min_index
            ]

        return sorted(vulns, key=lambda v: v.discovered_at, reverse=True)

    def get_stats(self) -> Dict[str, Any]:
        """Get security statistics."""
        vulns = list(self._vulnerability_db.values())
        open_vulns = [v for v in vulns if v.status == "open"]

        return {
            "total_rules": len(self._rules),
            "active_rules": len([r for r in self._rules.values() if r.enabled]),
            "total_policies": len(self._policies),
            "total_scans": len(self._scan_history),
            "total_vulnerabilities": len(vulns),
            "open_vulnerabilities": len(open_vulns),
            "by_severity": {
                level.value: len([v for v in open_vulns if v.threat_level == level])
                for level in ThreatLevel
            },
        }
