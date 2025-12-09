"""
Continuous Security Scanning
Owner: Vera (MCP Security Agent)

Always-on security scanning that catches vulnerabilities as code is written.
Integrates with existing security capabilities for shift-left security.
"""

import hashlib
import re
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set
from queue import Queue
import fnmatch


class VulnerabilitySeverity(Enum):
    """Severity levels for vulnerabilities."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class VulnerabilityCategory(Enum):
    """OWASP Top 10 and other categories."""
    INJECTION = "A01:2021-Injection"
    BROKEN_AUTH = "A02:2021-Broken Authentication"
    SENSITIVE_DATA = "A03:2021-Sensitive Data Exposure"
    XXE = "A04:2021-XXE"
    BROKEN_ACCESS = "A05:2021-Broken Access Control"
    SECURITY_MISCONFIG = "A06:2021-Security Misconfiguration"
    XSS = "A07:2021-XSS"
    INSECURE_DESERIALIZATION = "A08:2021-Insecure Deserialization"
    VULNERABLE_COMPONENTS = "A09:2021-Vulnerable Components"
    INSUFFICIENT_LOGGING = "A10:2021-Insufficient Logging"
    SECRETS = "secrets"
    CRYPTO = "cryptography"
    INPUT_VALIDATION = "input_validation"


@dataclass
class SecurityFinding:
    """A security vulnerability finding."""
    id: str
    title: str
    description: str
    category: VulnerabilityCategory
    severity: VulnerabilitySeverity
    file_path: str
    line_number: Optional[int] = None
    code_snippet: str = ""
    remediation: str = ""
    cwe_id: Optional[str] = None
    confidence: float = 1.0
    false_positive: bool = False
    suppressed: bool = False
    detected_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "category": self.category.value,
            "severity": self.severity.value,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "cwe_id": self.cwe_id,
            "confidence": self.confidence,
            "false_positive": self.false_positive,
            "detected_at": self.detected_at.isoformat(),
        }


@dataclass
class ScanResult:
    """Result of a security scan."""
    files_scanned: int
    findings: List[SecurityFinding]
    scan_duration_ms: float
    scanned_at: datetime = field(default_factory=datetime.now)

    @property
    def critical_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == VulnerabilitySeverity.CRITICAL and not f.suppressed)

    @property
    def high_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == VulnerabilitySeverity.HIGH and not f.suppressed)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "files_scanned": self.files_scanned,
            "total_findings": len(self.findings),
            "critical": self.critical_count,
            "high": self.high_count,
            "scan_duration_ms": round(self.scan_duration_ms, 2),
            "scanned_at": self.scanned_at.isoformat(),
        }


class SecurityRule:
    """A security scanning rule."""

    def __init__(
        self,
        rule_id: str,
        title: str,
        pattern: str,
        category: VulnerabilityCategory,
        severity: VulnerabilitySeverity,
        description: str,
        remediation: str,
        cwe_id: Optional[str] = None,
        file_patterns: List[str] = None,
        confidence: float = 0.9,
    ):
        self.rule_id = rule_id
        self.title = title
        self.pattern = re.compile(pattern, re.MULTILINE | re.IGNORECASE)
        self.category = category
        self.severity = severity
        self.description = description
        self.remediation = remediation
        self.cwe_id = cwe_id
        self.file_patterns = file_patterns or ["*"]
        self.confidence = confidence

    def matches_file(self, file_path: str) -> bool:
        """Check if rule applies to file."""
        return any(fnmatch.fnmatch(file_path, pattern) for pattern in self.file_patterns)

    def scan(self, code: str, file_path: str) -> List[SecurityFinding]:
        """Scan code for this rule's pattern."""
        if not self.matches_file(file_path):
            return []

        findings = []
        for match in self.pattern.finditer(code):
            line_number = code[:match.start()].count('\n') + 1
            lines = code.split('\n')
            start_line = max(0, line_number - 2)
            end_line = min(len(lines), line_number + 2)
            snippet = '\n'.join(lines[start_line:end_line])

            findings.append(SecurityFinding(
                id=f"{self.rule_id}-{line_number}",
                title=self.title,
                description=self.description,
                category=self.category,
                severity=self.severity,
                file_path=file_path,
                line_number=line_number,
                code_snippet=snippet,
                remediation=self.remediation,
                cwe_id=self.cwe_id,
                confidence=self.confidence,
            ))

        return findings


class SecurityRuleSet:
    """Collection of security rules."""

    def __init__(self):
        self._rules: List[SecurityRule] = []
        self._load_default_rules()

    def _load_default_rules(self):
        """Load OWASP Top 10 and common security rules."""

        # A01:2021 - Injection
        self._rules.extend([
            SecurityRule(
                rule_id="INJ001",
                title="SQL Injection - String Formatting",
                pattern=r'execute\s*\(\s*["\'].*(%s|{}).*["\']',
                category=VulnerabilityCategory.INJECTION,
                severity=VulnerabilitySeverity.CRITICAL,
                description="SQL query uses string formatting which is vulnerable to injection.",
                remediation="Use parameterized queries with placeholders.",
                cwe_id="CWE-89",
                file_patterns=["*.py"],
            ),
            SecurityRule(
                rule_id="INJ002",
                title="SQL Injection - f-string",
                pattern=r'execute\s*\(\s*f["\']',
                category=VulnerabilityCategory.INJECTION,
                severity=VulnerabilitySeverity.CRITICAL,
                description="SQL query uses f-string which is vulnerable to injection.",
                remediation="Use parameterized queries with placeholders.",
                cwe_id="CWE-89",
                file_patterns=["*.py"],
            ),
            SecurityRule(
                rule_id="INJ003",
                title="Command Injection Risk",
                pattern=r'(subprocess\.call|os\.system|os\.popen)\s*\(\s*[^)]*\+',
                category=VulnerabilityCategory.INJECTION,
                severity=VulnerabilitySeverity.HIGH,
                description="Command execution with string concatenation may allow injection.",
                remediation="Use subprocess with shell=False and pass arguments as list.",
                cwe_id="CWE-78",
                file_patterns=["*.py"],
            ),
        ])

        # A03:2021 - Sensitive Data Exposure
        self._rules.extend([
            SecurityRule(
                rule_id="SEC001",
                title="Hardcoded Password",
                pattern=r'(?:password|passwd|pwd)\s*=\s*["\'][^"\']{4,}["\']',
                category=VulnerabilityCategory.SECRETS,
                severity=VulnerabilitySeverity.CRITICAL,
                description="Hardcoded password detected in source code.",
                remediation="Use environment variables or secrets management system.",
                cwe_id="CWE-798",
            ),
            SecurityRule(
                rule_id="SEC002",
                title="Hardcoded API Key",
                pattern=r'(?:api[_-]?key|apikey|api[_-]?secret)\s*=\s*["\'][^"\']{8,}["\']',
                category=VulnerabilityCategory.SECRETS,
                severity=VulnerabilitySeverity.CRITICAL,
                description="Hardcoded API key detected in source code.",
                remediation="Use environment variables or secrets management system.",
                cwe_id="CWE-798",
            ),
            SecurityRule(
                rule_id="SEC003",
                title="Hardcoded Token",
                pattern=r'(?:token|bearer|jwt)\s*=\s*["\'][A-Za-z0-9_\-\.]{20,}["\']',
                category=VulnerabilityCategory.SECRETS,
                severity=VulnerabilitySeverity.HIGH,
                description="Hardcoded token detected in source code.",
                remediation="Use environment variables or secrets management system.",
                cwe_id="CWE-798",
            ),
            SecurityRule(
                rule_id="SEC004",
                title="Private Key in Code",
                pattern=r'-----BEGIN (?:RSA |EC )?PRIVATE KEY-----',
                category=VulnerabilityCategory.SECRETS,
                severity=VulnerabilitySeverity.CRITICAL,
                description="Private key embedded in source code.",
                remediation="Store private keys in secure key management system.",
                cwe_id="CWE-321",
            ),
            SecurityRule(
                rule_id="SEC005",
                title="AWS Credentials",
                pattern=r'(?:AKIA|ASIA)[A-Z0-9]{16}',
                category=VulnerabilityCategory.SECRETS,
                severity=VulnerabilitySeverity.CRITICAL,
                description="AWS access key ID detected in source code.",
                remediation="Use IAM roles or AWS Secrets Manager.",
                cwe_id="CWE-798",
            ),
        ])

        # A07:2021 - XSS
        self._rules.extend([
            SecurityRule(
                rule_id="XSS001",
                title="Potential XSS - innerHTML",
                pattern=r'\.innerHTML\s*=',
                category=VulnerabilityCategory.XSS,
                severity=VulnerabilitySeverity.HIGH,
                description="Direct innerHTML assignment may lead to XSS.",
                remediation="Use textContent or sanitize input before assignment.",
                cwe_id="CWE-79",
                file_patterns=["*.js", "*.ts", "*.jsx", "*.tsx"],
            ),
            SecurityRule(
                rule_id="XSS002",
                title="Potential XSS - document.write",
                pattern=r'document\.write\s*\(',
                category=VulnerabilityCategory.XSS,
                severity=VulnerabilitySeverity.HIGH,
                description="document.write with user input may lead to XSS.",
                remediation="Use DOM manipulation methods instead.",
                cwe_id="CWE-79",
                file_patterns=["*.js", "*.ts", "*.html"],
            ),
        ])

        # A08:2021 - Insecure Deserialization
        self._rules.extend([
            SecurityRule(
                rule_id="DES001",
                title="Unsafe Pickle Deserialization",
                pattern=r'pickle\.loads?\s*\(',
                category=VulnerabilityCategory.INSECURE_DESERIALIZATION,
                severity=VulnerabilitySeverity.HIGH,
                description="Pickle deserialization of untrusted data can execute arbitrary code.",
                remediation="Use safer formats like JSON, or verify data source.",
                cwe_id="CWE-502",
                file_patterns=["*.py"],
            ),
            SecurityRule(
                rule_id="DES002",
                title="Unsafe YAML Load",
                pattern=r'yaml\.load\s*\([^)]*\)(?!\s*,\s*Loader)',
                category=VulnerabilityCategory.INSECURE_DESERIALIZATION,
                severity=VulnerabilitySeverity.HIGH,
                description="yaml.load without safe Loader can execute arbitrary code.",
                remediation="Use yaml.safe_load() or specify Loader=yaml.SafeLoader.",
                cwe_id="CWE-502",
                file_patterns=["*.py"],
            ),
        ])

        # Cryptography Issues
        self._rules.extend([
            SecurityRule(
                rule_id="CRYPTO001",
                title="Weak Hash Algorithm - MD5",
                pattern=r'(?:hashlib\.)?md5\s*\(',
                category=VulnerabilityCategory.CRYPTO,
                severity=VulnerabilitySeverity.MEDIUM,
                description="MD5 is cryptographically weak and should not be used for security.",
                remediation="Use SHA-256 or stronger hash algorithms.",
                cwe_id="CWE-328",
                file_patterns=["*.py"],
            ),
            SecurityRule(
                rule_id="CRYPTO002",
                title="Weak Hash Algorithm - SHA1",
                pattern=r'(?:hashlib\.)?sha1\s*\(',
                category=VulnerabilityCategory.CRYPTO,
                severity=VulnerabilitySeverity.LOW,
                description="SHA1 is deprecated for security-sensitive operations.",
                remediation="Use SHA-256 or stronger hash algorithms.",
                cwe_id="CWE-328",
                file_patterns=["*.py"],
            ),
            SecurityRule(
                rule_id="CRYPTO003",
                title="Hardcoded Encryption Key",
                pattern=r'(?:aes|encrypt|cipher).*key\s*=\s*b?["\'][^"\']{8,}["\']',
                category=VulnerabilityCategory.CRYPTO,
                severity=VulnerabilitySeverity.HIGH,
                description="Hardcoded encryption key detected.",
                remediation="Use key management system or environment variables.",
                cwe_id="CWE-321",
                file_patterns=["*.py"],
            ),
        ])

        # Security Misconfiguration
        self._rules.extend([
            SecurityRule(
                rule_id="CFG001",
                title="Debug Mode Enabled",
                pattern=r'DEBUG\s*=\s*True',
                category=VulnerabilityCategory.SECURITY_MISCONFIG,
                severity=VulnerabilitySeverity.MEDIUM,
                description="Debug mode appears to be enabled.",
                remediation="Ensure DEBUG is False in production.",
                cwe_id="CWE-489",
            ),
            SecurityRule(
                rule_id="CFG002",
                title="SSL Verification Disabled",
                pattern=r'verify\s*=\s*False',
                category=VulnerabilityCategory.SECURITY_MISCONFIG,
                severity=VulnerabilitySeverity.HIGH,
                description="SSL certificate verification is disabled.",
                remediation="Enable SSL verification for secure connections.",
                cwe_id="CWE-295",
                file_patterns=["*.py"],
            ),
        ])

        # Dangerous Functions
        self._rules.extend([
            SecurityRule(
                rule_id="DNG001",
                title="Use of eval()",
                pattern=r'\beval\s*\(',
                category=VulnerabilityCategory.INJECTION,
                severity=VulnerabilitySeverity.HIGH,
                description="eval() can execute arbitrary code.",
                remediation="Use ast.literal_eval() for data parsing or avoid eval.",
                cwe_id="CWE-95",
                file_patterns=["*.py"],
            ),
            SecurityRule(
                rule_id="DNG002",
                title="Use of exec()",
                pattern=r'\bexec\s*\(',
                category=VulnerabilityCategory.INJECTION,
                severity=VulnerabilitySeverity.HIGH,
                description="exec() can execute arbitrary code.",
                remediation="Avoid exec() or strictly validate input.",
                cwe_id="CWE-95",
                file_patterns=["*.py"],
            ),
        ])

    def add_rule(self, rule: SecurityRule):
        """Add a custom rule."""
        self._rules.append(rule)

    def scan(self, code: str, file_path: str) -> List[SecurityFinding]:
        """Scan code with all rules."""
        findings = []
        for rule in self._rules:
            findings.extend(rule.scan(code, file_path))
        return findings


class FalsePositiveManager:
    """Manages false positive suppressions."""

    def __init__(self):
        self._suppressions: Dict[str, Set[str]] = {}  # file_path -> set of rule_ids
        self._global_suppressions: Set[str] = set()  # rule_ids suppressed globally
        self._finding_suppressions: Set[str] = set()  # specific finding IDs

    def suppress_rule_for_file(self, rule_id: str, file_path: str):
        """Suppress a rule for a specific file."""
        if file_path not in self._suppressions:
            self._suppressions[file_path] = set()
        self._suppressions[file_path].add(rule_id)

    def suppress_rule_globally(self, rule_id: str):
        """Suppress a rule globally."""
        self._global_suppressions.add(rule_id)

    def suppress_finding(self, finding_id: str):
        """Suppress a specific finding."""
        self._finding_suppressions.add(finding_id)

    def is_suppressed(self, finding: SecurityFinding) -> bool:
        """Check if a finding is suppressed."""
        rule_id = finding.id.split('-')[0]

        # Check global suppressions
        if rule_id in self._global_suppressions:
            return True

        # Check file-level suppressions
        if finding.file_path in self._suppressions:
            if rule_id in self._suppressions[finding.file_path]:
                return True

        # Check specific finding suppression
        if finding.id in self._finding_suppressions:
            return True

        return False

    def filter_findings(self, findings: List[SecurityFinding]) -> List[SecurityFinding]:
        """Mark suppressed findings."""
        for finding in findings:
            if self.is_suppressed(finding):
                finding.suppressed = True
        return findings


class ContinuousSecurityScanner:
    """
    Continuous security scanner with real-time file watching.

    Usage:
        scanner = ContinuousSecurityScanner()

        # Scan a single file
        result = scanner.scan_file("path/to/file.py")

        # Scan a directory
        result = scanner.scan_directory("src/")

        # Start continuous watching
        scanner.start_watching("src/", callback=on_finding)
    """

    def __init__(self):
        self._rule_set = SecurityRuleSet()
        self._fp_manager = FalsePositiveManager()
        self._file_hashes: Dict[str, str] = {}  # file_path -> content hash
        self._findings_cache: Dict[str, List[SecurityFinding]] = {}
        self._watch_thread: Optional[threading.Thread] = None
        self._watching = False
        self._finding_callbacks: List[Callable[[SecurityFinding], None]] = []
        self._lock = threading.RLock()

    def add_rule(self, rule: SecurityRule):
        """Add a custom security rule."""
        self._rule_set.add_rule(rule)

    def suppress_rule(self, rule_id: str, file_path: Optional[str] = None):
        """Suppress a rule globally or for a specific file."""
        if file_path:
            self._fp_manager.suppress_rule_for_file(rule_id, file_path)
        else:
            self._fp_manager.suppress_rule_globally(rule_id)

    def mark_false_positive(self, finding_id: str):
        """Mark a finding as false positive."""
        self._fp_manager.suppress_finding(finding_id)

    def on_finding(self, callback: Callable[[SecurityFinding], None]):
        """Register callback for new findings."""
        self._finding_callbacks.append(callback)

    def _get_file_hash(self, content: str) -> str:
        """Get hash of file content."""
        return hashlib.md5(content.encode()).hexdigest()

    def _file_changed(self, file_path: str, content: str) -> bool:
        """Check if file has changed since last scan."""
        current_hash = self._get_file_hash(content)
        previous_hash = self._file_hashes.get(file_path)
        self._file_hashes[file_path] = current_hash
        return previous_hash != current_hash

    def scan_file(self, file_path: str, incremental: bool = True) -> ScanResult:
        """
        Scan a single file for security issues.

        Args:
            file_path: Path to file
            incremental: Only scan if file changed

        Returns:
            ScanResult with findings
        """
        start_time = time.time()
        path = Path(file_path)

        if not path.exists():
            return ScanResult(
                files_scanned=0,
                findings=[],
                scan_duration_ms=0,
            )

        try:
            content = path.read_text()
        except Exception:
            return ScanResult(
                files_scanned=0,
                findings=[],
                scan_duration_ms=0,
            )

        # Check if file changed (for incremental scanning)
        if incremental and not self._file_changed(file_path, content):
            # Return cached findings
            cached = self._findings_cache.get(file_path, [])
            return ScanResult(
                files_scanned=1,
                findings=cached,
                scan_duration_ms=0,
            )

        # Scan for vulnerabilities
        findings = self._rule_set.scan(content, file_path)

        # Apply false positive filtering
        findings = self._fp_manager.filter_findings(findings)

        # Cache results
        self._findings_cache[file_path] = findings

        # Notify callbacks for new critical/high findings
        for finding in findings:
            if not finding.suppressed and finding.severity in [
                VulnerabilitySeverity.CRITICAL,
                VulnerabilitySeverity.HIGH
            ]:
                for callback in self._finding_callbacks:
                    try:
                        callback(finding)
                    except Exception:
                        pass

        duration_ms = (time.time() - start_time) * 1000

        return ScanResult(
            files_scanned=1,
            findings=findings,
            scan_duration_ms=duration_ms,
        )

    def scan_directory(
        self,
        directory: str,
        extensions: List[str] = None,
        exclude_patterns: List[str] = None,
    ) -> ScanResult:
        """
        Scan all files in a directory.

        Args:
            directory: Directory path
            extensions: File extensions to scan (default: common code files)
            exclude_patterns: Glob patterns to exclude

        Returns:
            Aggregated ScanResult
        """
        start_time = time.time()

        if extensions is None:
            extensions = ['.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.go', '.rb']

        if exclude_patterns is None:
            exclude_patterns = ['**/node_modules/**', '**/.git/**', '**/venv/**', '**/__pycache__/**']

        path = Path(directory)
        if not path.exists():
            return ScanResult(files_scanned=0, findings=[], scan_duration_ms=0)

        all_findings = []
        files_scanned = 0

        for ext in extensions:
            for file_path in path.rglob(f'*{ext}'):
                # Check exclusions
                str_path = str(file_path)
                if any(fnmatch.fnmatch(str_path, pattern) for pattern in exclude_patterns):
                    continue

                result = self.scan_file(str_path, incremental=True)
                all_findings.extend(result.findings)
                files_scanned += 1

        duration_ms = (time.time() - start_time) * 1000

        return ScanResult(
            files_scanned=files_scanned,
            findings=all_findings,
            scan_duration_ms=duration_ms,
        )

    def get_security_report(self, findings: List[SecurityFinding] = None) -> str:
        """Generate security report."""
        if findings is None:
            findings = []
            for cached_findings in self._findings_cache.values():
                findings.extend(cached_findings)

        active_findings = [f for f in findings if not f.suppressed]

        lines = [
            "# Security Scan Report",
            f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "",
            "## Summary",
            "",
            f"- **Total Findings:** {len(active_findings)}",
            f"- **Critical:** {sum(1 for f in active_findings if f.severity == VulnerabilitySeverity.CRITICAL)}",
            f"- **High:** {sum(1 for f in active_findings if f.severity == VulnerabilitySeverity.HIGH)}",
            f"- **Medium:** {sum(1 for f in active_findings if f.severity == VulnerabilitySeverity.MEDIUM)}",
            f"- **Low:** {sum(1 for f in active_findings if f.severity == VulnerabilitySeverity.LOW)}",
            "",
        ]

        if active_findings:
            lines.extend(["## Findings", ""])

            # Group by severity
            for severity in [VulnerabilitySeverity.CRITICAL, VulnerabilitySeverity.HIGH,
                           VulnerabilitySeverity.MEDIUM, VulnerabilitySeverity.LOW]:
                severity_findings = [f for f in active_findings if f.severity == severity]
                if severity_findings:
                    lines.append(f"### {severity.value.upper()}")
                    lines.append("")
                    for finding in severity_findings:
                        lines.append(f"#### {finding.title}")
                        lines.append(f"- **File:** {finding.file_path}:{finding.line_number or '?'}")
                        lines.append(f"- **Category:** {finding.category.value}")
                        if finding.cwe_id:
                            lines.append(f"- **CWE:** {finding.cwe_id}")
                        lines.append("")
                        lines.append(finding.description)
                        lines.append("")
                        lines.append(f"**Remediation:** {finding.remediation}")
                        lines.append("")

        return "\n".join(lines)

    def get_trends(self) -> Dict[str, Any]:
        """Get security trends over time."""
        all_findings = []
        for cached_findings in self._findings_cache.values():
            all_findings.extend(cached_findings)

        active = [f for f in all_findings if not f.suppressed]

        by_category = {}
        for finding in active:
            cat = finding.category.value
            by_category[cat] = by_category.get(cat, 0) + 1

        return {
            "total_files_scanned": len(self._findings_cache),
            "total_findings": len(active),
            "by_severity": {
                "critical": sum(1 for f in active if f.severity == VulnerabilitySeverity.CRITICAL),
                "high": sum(1 for f in active if f.severity == VulnerabilitySeverity.HIGH),
                "medium": sum(1 for f in active if f.severity == VulnerabilitySeverity.MEDIUM),
                "low": sum(1 for f in active if f.severity == VulnerabilitySeverity.LOW),
            },
            "by_category": by_category,
        }


# Global scanner instance
continuous_security_scanner = ContinuousSecurityScanner()
