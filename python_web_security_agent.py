#!/usr/bin/env python3
"""
Python Web Application Security Expert Agent - "Sage"

Sage is your wise security advisor who knows the hidden vulnerabilities in Python web apps.
Senior security architect specializing in Python web application security.
Applies OWASP standards, STRIDE threat modeling, and comprehensive security analysis.

Core Mindset:
- Defense in depth
- Secure by default
- Least privilege principle
- Input validation everywhere
- Output encoding always

Personality: Patient, educational, explains risks clearly, helps developers grow.

Usage:
    python3 python_web_security_agent.py --demo
    python3 python_web_security_agent.py --scan <file_or_directory>
    python3 python_web_security_agent.py --checklist
    python3 python_web_security_agent.py --headers
    python3 python_web_security_agent.py --cicd github|gitlab|jenkins
    python3 python_web_security_agent.py --report <scan_results.json>
"""

AGENT_NAME = "Sage"
AGENT_ROLE = "Python Web Security Expert"

import json
import re
import os
import sys
import hashlib
from dataclasses import dataclass, field, asdict
from typing import Optional, List, Dict, Any, Tuple
from enum import Enum
from pathlib import Path
from datetime import datetime


# =============================================================================
# ENUMS AND CONSTANTS
# =============================================================================

class Severity(Enum):
    """Vulnerability severity levels (CVSS-aligned)."""
    CRITICAL = "critical"  # 9.0-10.0
    HIGH = "high"          # 7.0-8.9
    MEDIUM = "medium"      # 4.0-6.9
    LOW = "low"            # 0.1-3.9
    INFO = "info"          # Informational


class STRIDECategory(Enum):
    """STRIDE threat modeling categories."""
    SPOOFING = "spoofing"
    TAMPERING = "tampering"
    REPUDIATION = "repudiation"
    INFORMATION_DISCLOSURE = "information_disclosure"
    DENIAL_OF_SERVICE = "denial_of_service"
    ELEVATION_OF_PRIVILEGE = "elevation_of_privilege"


class OWASPCategory(Enum):
    """OWASP Top 10 2021 categories."""
    A01_BROKEN_ACCESS_CONTROL = "A01:2021 - Broken Access Control"
    A02_CRYPTOGRAPHIC_FAILURES = "A02:2021 - Cryptographic Failures"
    A03_INJECTION = "A03:2021 - Injection"
    A04_INSECURE_DESIGN = "A04:2021 - Insecure Design"
    A05_SECURITY_MISCONFIGURATION = "A05:2021 - Security Misconfiguration"
    A06_VULNERABLE_COMPONENTS = "A06:2021 - Vulnerable and Outdated Components"
    A07_AUTH_FAILURES = "A07:2021 - Identification and Authentication Failures"
    A08_INTEGRITY_FAILURES = "A08:2021 - Software and Data Integrity Failures"
    A09_LOGGING_FAILURES = "A09:2021 - Security Logging and Monitoring Failures"
    A10_SSRF = "A10:2021 - Server-Side Request Forgery"


class VulnerabilityType(Enum):
    """Common Python web vulnerability types."""
    SQL_INJECTION = "sql_injection"
    XSS = "xss"
    COMMAND_INJECTION = "command_injection"
    PATH_TRAVERSAL = "path_traversal"
    SSRF = "ssrf"
    XXE = "xxe"
    DESERIALIZATION = "deserialization"
    SSTI = "ssti"
    OPEN_REDIRECT = "open_redirect"
    IDOR = "idor"
    CSRF = "csrf"
    WEAK_CRYPTO = "weak_crypto"
    HARDCODED_SECRET = "hardcoded_secret"
    DEBUG_ENABLED = "debug_enabled"
    INSECURE_COOKIE = "insecure_cookie"
    MISSING_AUTH = "missing_auth"
    WEAK_PASSWORD = "weak_password"
    RACE_CONDITION = "race_condition"
    MEMORY_LEAK = "memory_leak"
    REGEX_DOS = "regex_dos"
    # Framework-specific (Wishlist additions)
    DJANGO_ORM_INJECTION = "django_orm_injection"
    DJANGO_TEMPLATE_INJECTION = "django_template_injection"
    FASTAPI_VALIDATION_BYPASS = "fastapi_validation_bypass"
    FLASK_SESSION_VULN = "flask_session_vulnerability"
    ASYNC_RACE_CONDITION = "async_race_condition"
    ASYNC_RESOURCE_LEAK = "async_resource_leak"


class Framework(Enum):
    """Supported Python web frameworks."""
    DJANGO = "django"
    FLASK = "flask"
    FASTAPI = "fastapi"
    GENERIC = "generic"


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class SecurityFinding:
    """A security vulnerability or issue finding."""
    id: str
    title: str
    description: str
    severity: str
    vulnerability_type: str
    owasp_category: str
    stride_category: str
    file_path: Optional[str] = None
    line_number: Optional[int] = None
    code_snippet: Optional[str] = None
    cwe_id: Optional[str] = None
    cvss_score: Optional[float] = None
    recommendation: str = ""
    references: List[str] = field(default_factory=list)
    false_positive_likelihood: str = "low"
    effort_to_fix: str = "medium"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class VulnerabilityPattern:
    """A pattern for detecting vulnerabilities."""
    name: str
    pattern: str
    vulnerability_type: str
    severity: str
    description: str
    recommendation: str
    owasp_category: str
    stride_category: str
    cwe_id: str
    false_positive_hints: List[str] = field(default_factory=list)


@dataclass
class SecurityChecklistItem:
    """A security checklist item."""
    id: str
    category: str
    title: str
    description: str
    severity: str
    check_type: str  # manual, automated, both
    owasp_mapping: str
    verification_steps: List[str] = field(default_factory=list)
    code_examples: Dict[str, str] = field(default_factory=dict)


@dataclass
class ScanResult:
    """Result of a security scan."""
    scan_id: str
    timestamp: str
    target: str
    findings: List[SecurityFinding]
    summary: Dict[str, int]
    checklist_results: Dict[str, bool] = field(default_factory=dict)
    recommendations: List[str] = field(default_factory=list)


@dataclass
class ThreatModel:
    """STRIDE threat model for an application."""
    name: str
    description: str
    assets: List[str]
    threat_actors: List[str]
    entry_points: List[str]
    threats: Dict[str, List[Dict[str, Any]]]
    mitigations: Dict[str, List[str]]


# =============================================================================
# VULNERABILITY PATTERNS
# =============================================================================

VULNERABILITY_PATTERNS: List[VulnerabilityPattern] = [
    # SQL Injection
    VulnerabilityPattern(
        name="SQL Injection - String Formatting",
        pattern=r'execute\s*\(\s*["\'].*%s.*["\'].*%',
        vulnerability_type=VulnerabilityType.SQL_INJECTION.value,
        severity=Severity.CRITICAL.value,
        description="SQL query constructed using string formatting with user input",
        recommendation="Use parameterized queries with placeholders",
        owasp_category=OWASPCategory.A03_INJECTION.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-89"
    ),
    VulnerabilityPattern(
        name="SQL Injection - F-String",
        pattern=r'execute\s*\(\s*f["\'].*\{.*\}.*["\']',
        vulnerability_type=VulnerabilityType.SQL_INJECTION.value,
        severity=Severity.CRITICAL.value,
        description="SQL query constructed using f-string with variables",
        recommendation="Use parameterized queries, never interpolate variables",
        owasp_category=OWASPCategory.A03_INJECTION.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-89"
    ),
    VulnerabilityPattern(
        name="SQL Injection - Concatenation",
        pattern=r'execute\s*\([^)]*\+[^)]*\)',
        vulnerability_type=VulnerabilityType.SQL_INJECTION.value,
        severity=Severity.CRITICAL.value,
        description="SQL query constructed using string concatenation",
        recommendation="Use parameterized queries with cursor.execute(query, params)",
        owasp_category=OWASPCategory.A03_INJECTION.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-89"
    ),
    VulnerabilityPattern(
        name="SQL Injection - Raw Query",
        pattern=r'\.raw\s*\([^)]*%|\.raw\s*\(.*\+|\.raw\s*\(.*\.format\(',
        vulnerability_type=VulnerabilityType.SQL_INJECTION.value,
        severity=Severity.CRITICAL.value,
        description="Django/ORM raw query with string interpolation",
        recommendation="Use parameterized raw queries: Model.objects.raw(query, params)",
        owasp_category=OWASPCategory.A03_INJECTION.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-89"
    ),

    # Command Injection
    VulnerabilityPattern(
        name="Command Injection - os.system",
        pattern=r'os\.system\s*\([^)]*[\+%]|os\.system\s*\(.*\.format\(|os\.system\s*\(\s*f["\']',
        vulnerability_type=VulnerabilityType.COMMAND_INJECTION.value,
        severity=Severity.CRITICAL.value,
        description="Shell command execution with user input",
        recommendation="Use subprocess with shell=False and list arguments",
        owasp_category=OWASPCategory.A03_INJECTION.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-78"
    ),
    VulnerabilityPattern(
        name="Command Injection - subprocess shell=True",
        pattern=r'subprocess\.[a-z]+\s*\([^)]*shell\s*=\s*True',
        vulnerability_type=VulnerabilityType.COMMAND_INJECTION.value,
        severity=Severity.HIGH.value,
        description="Subprocess with shell=True can enable command injection",
        recommendation="Use subprocess with shell=False and pass command as list",
        owasp_category=OWASPCategory.A03_INJECTION.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-78"
    ),
    VulnerabilityPattern(
        name="Command Injection - eval",
        pattern=r'eval\s*\([^)]*request\.|eval\s*\([^)]*input\(|eval\s*\([^)]*argv',
        vulnerability_type=VulnerabilityType.COMMAND_INJECTION.value,
        severity=Severity.CRITICAL.value,
        description="eval() with user-controlled input",
        recommendation="Never use eval with user input. Use ast.literal_eval for data parsing",
        owasp_category=OWASPCategory.A03_INJECTION.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-95"
    ),
    VulnerabilityPattern(
        name="Command Injection - exec",
        pattern=r'exec\s*\([^)]*request\.|exec\s*\([^)]*input\(',
        vulnerability_type=VulnerabilityType.COMMAND_INJECTION.value,
        severity=Severity.CRITICAL.value,
        description="exec() with user-controlled input",
        recommendation="Never use exec with user input",
        owasp_category=OWASPCategory.A03_INJECTION.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-95"
    ),

    # XSS
    VulnerabilityPattern(
        name="XSS - mark_safe with user input",
        pattern=r'mark_safe\s*\([^)]*request\.|mark_safe\s*\(.*\+|mark_safe\s*\(.*\.format\(',
        vulnerability_type=VulnerabilityType.XSS.value,
        severity=Severity.HIGH.value,
        description="Django mark_safe with potentially untrusted content",
        recommendation="Sanitize content before marking safe, use escape()",
        owasp_category=OWASPCategory.A03_INJECTION.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-79"
    ),
    VulnerabilityPattern(
        name="XSS - Jinja2 autoescape disabled",
        pattern=r'\{%\s*autoescape\s+false\s*%\}|\{%\s*autoescape\s+off\s*%\}',
        vulnerability_type=VulnerabilityType.XSS.value,
        severity=Severity.HIGH.value,
        description="Jinja2 autoescape disabled, enabling XSS",
        recommendation="Keep autoescape enabled, use |safe filter selectively",
        owasp_category=OWASPCategory.A03_INJECTION.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-79"
    ),
    VulnerabilityPattern(
        name="XSS - render_template_string",
        pattern=r'render_template_string\s*\([^)]*request\.',
        vulnerability_type=VulnerabilityType.SSTI.value,
        severity=Severity.CRITICAL.value,
        description="Flask render_template_string with user input (SSTI)",
        recommendation="Use render_template with separate template files",
        owasp_category=OWASPCategory.A03_INJECTION.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-1336"
    ),

    # Path Traversal
    VulnerabilityPattern(
        name="Path Traversal - open() with user input",
        pattern=r'open\s*\([^)]*request\.|open\s*\([^)]*\+|open\s*\(.*\.format\(',
        vulnerability_type=VulnerabilityType.PATH_TRAVERSAL.value,
        severity=Severity.HIGH.value,
        description="File open with user-controlled path",
        recommendation="Validate and sanitize paths, use os.path.basename, check against whitelist",
        owasp_category=OWASPCategory.A01_BROKEN_ACCESS_CONTROL.value,
        stride_category=STRIDECategory.INFORMATION_DISCLOSURE.value,
        cwe_id="CWE-22"
    ),
    VulnerabilityPattern(
        name="Path Traversal - send_file with user input",
        pattern=r'send_file\s*\([^)]*request\.',
        vulnerability_type=VulnerabilityType.PATH_TRAVERSAL.value,
        severity=Severity.HIGH.value,
        description="Flask send_file with user-controlled path",
        recommendation="Use send_from_directory with validated filename",
        owasp_category=OWASPCategory.A01_BROKEN_ACCESS_CONTROL.value,
        stride_category=STRIDECategory.INFORMATION_DISCLOSURE.value,
        cwe_id="CWE-22"
    ),

    # SSRF
    VulnerabilityPattern(
        name="SSRF - requests with user URL",
        pattern=r'requests\.(get|post|put|delete|patch)\s*\([^)]*request\.',
        vulnerability_type=VulnerabilityType.SSRF.value,
        severity=Severity.HIGH.value,
        description="HTTP request with user-controlled URL",
        recommendation="Validate URLs against allowlist, block internal IPs",
        owasp_category=OWASPCategory.A10_SSRF.value,
        stride_category=STRIDECategory.INFORMATION_DISCLOSURE.value,
        cwe_id="CWE-918"
    ),
    VulnerabilityPattern(
        name="SSRF - urllib with user URL",
        pattern=r'urllib\.(request\.)?urlopen\s*\([^)]*request\.',
        vulnerability_type=VulnerabilityType.SSRF.value,
        severity=Severity.HIGH.value,
        description="URL open with user-controlled URL",
        recommendation="Validate URLs, use allowlist, block private IP ranges",
        owasp_category=OWASPCategory.A10_SSRF.value,
        stride_category=STRIDECategory.INFORMATION_DISCLOSURE.value,
        cwe_id="CWE-918"
    ),

    # Deserialization
    VulnerabilityPattern(
        name="Insecure Deserialization - pickle",
        pattern=r'pickle\.loads?\s*\(|cPickle\.loads?\s*\(',
        vulnerability_type=VulnerabilityType.DESERIALIZATION.value,
        severity=Severity.CRITICAL.value,
        description="Pickle deserialization can execute arbitrary code",
        recommendation="Use JSON or other safe serialization formats",
        owasp_category=OWASPCategory.A08_INTEGRITY_FAILURES.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-502"
    ),
    VulnerabilityPattern(
        name="Insecure Deserialization - yaml.load",
        pattern=r'yaml\.load\s*\([^)]*\)(?!\s*,\s*Loader\s*=\s*yaml\.SafeLoader)',
        vulnerability_type=VulnerabilityType.DESERIALIZATION.value,
        severity=Severity.CRITICAL.value,
        description="Unsafe YAML loading can execute arbitrary code",
        recommendation="Use yaml.safe_load() or yaml.load(data, Loader=yaml.SafeLoader)",
        owasp_category=OWASPCategory.A08_INTEGRITY_FAILURES.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-502"
    ),
    VulnerabilityPattern(
        name="Insecure Deserialization - marshal",
        pattern=r'marshal\.loads?\s*\(',
        vulnerability_type=VulnerabilityType.DESERIALIZATION.value,
        severity=Severity.HIGH.value,
        description="Marshal deserialization with untrusted data",
        recommendation="Use JSON for data serialization",
        owasp_category=OWASPCategory.A08_INTEGRITY_FAILURES.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-502"
    ),

    # XXE
    VulnerabilityPattern(
        name="XXE - lxml without defusing",
        pattern=r'etree\.parse\s*\(|etree\.fromstring\s*\(',
        vulnerability_type=VulnerabilityType.XXE.value,
        severity=Severity.HIGH.value,
        description="XML parsing without XXE protection",
        recommendation="Use defusedxml library or disable external entities",
        owasp_category=OWASPCategory.A05_SECURITY_MISCONFIGURATION.value,
        stride_category=STRIDECategory.INFORMATION_DISCLOSURE.value,
        cwe_id="CWE-611",
        false_positive_hints=["defusedxml", "resolve_entities=False"]
    ),

    # Hardcoded Secrets
    VulnerabilityPattern(
        name="Hardcoded Secret - API Key",
        pattern=r'["\'][a-zA-Z0-9_]*(?:api[_-]?key|apikey)["\']?\s*[:=]\s*["\'][a-zA-Z0-9_\-]{16,}["\']',
        vulnerability_type=VulnerabilityType.HARDCODED_SECRET.value,
        severity=Severity.HIGH.value,
        description="Hardcoded API key detected",
        recommendation="Use environment variables or secret management",
        owasp_category=OWASPCategory.A02_CRYPTOGRAPHIC_FAILURES.value,
        stride_category=STRIDECategory.INFORMATION_DISCLOSURE.value,
        cwe_id="CWE-798"
    ),
    VulnerabilityPattern(
        name="Hardcoded Secret - Password",
        pattern=r'(?:password|passwd|pwd)\s*[:=]\s*["\'][^"\']{8,}["\']',
        vulnerability_type=VulnerabilityType.HARDCODED_SECRET.value,
        severity=Severity.HIGH.value,
        description="Hardcoded password detected",
        recommendation="Use environment variables or secret management",
        owasp_category=OWASPCategory.A02_CRYPTOGRAPHIC_FAILURES.value,
        stride_category=STRIDECategory.INFORMATION_DISCLOSURE.value,
        cwe_id="CWE-798"
    ),
    VulnerabilityPattern(
        name="Hardcoded Secret - AWS Key",
        pattern=r'AKIA[0-9A-Z]{16}',
        vulnerability_type=VulnerabilityType.HARDCODED_SECRET.value,
        severity=Severity.CRITICAL.value,
        description="AWS Access Key ID detected",
        recommendation="Use IAM roles or environment variables",
        owasp_category=OWASPCategory.A02_CRYPTOGRAPHIC_FAILURES.value,
        stride_category=STRIDECategory.INFORMATION_DISCLOSURE.value,
        cwe_id="CWE-798"
    ),
    VulnerabilityPattern(
        name="Hardcoded Secret - JWT Secret",
        pattern=r'(?:jwt[_-]?secret|secret[_-]?key)\s*[:=]\s*["\'][^"\']{16,}["\']',
        vulnerability_type=VulnerabilityType.HARDCODED_SECRET.value,
        severity=Severity.CRITICAL.value,
        description="Hardcoded JWT secret detected",
        recommendation="Use environment variables, rotate secrets regularly",
        owasp_category=OWASPCategory.A02_CRYPTOGRAPHIC_FAILURES.value,
        stride_category=STRIDECategory.INFORMATION_DISCLOSURE.value,
        cwe_id="CWE-798"
    ),

    # Weak Cryptography
    VulnerabilityPattern(
        name="Weak Crypto - MD5",
        pattern=r'hashlib\.md5\s*\(|MD5\.new\s*\(',
        vulnerability_type=VulnerabilityType.WEAK_CRYPTO.value,
        severity=Severity.MEDIUM.value,
        description="MD5 is cryptographically weak",
        recommendation="Use SHA-256 or stronger for security purposes",
        owasp_category=OWASPCategory.A02_CRYPTOGRAPHIC_FAILURES.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-328",
        false_positive_hints=["checksum", "fingerprint", "cache"]
    ),
    VulnerabilityPattern(
        name="Weak Crypto - SHA1",
        pattern=r'hashlib\.sha1\s*\(|SHA\.new\s*\(',
        vulnerability_type=VulnerabilityType.WEAK_CRYPTO.value,
        severity=Severity.MEDIUM.value,
        description="SHA1 is cryptographically weak",
        recommendation="Use SHA-256 or stronger",
        owasp_category=OWASPCategory.A02_CRYPTOGRAPHIC_FAILURES.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-328",
        false_positive_hints=["git", "fingerprint"]
    ),
    VulnerabilityPattern(
        name="Weak Crypto - DES",
        pattern=r'DES\.new\s*\(|from Crypto\.Cipher import DES',
        vulnerability_type=VulnerabilityType.WEAK_CRYPTO.value,
        severity=Severity.HIGH.value,
        description="DES is deprecated and insecure",
        recommendation="Use AES-256-GCM or ChaCha20-Poly1305",
        owasp_category=OWASPCategory.A02_CRYPTOGRAPHIC_FAILURES.value,
        stride_category=STRIDECategory.INFORMATION_DISCLOSURE.value,
        cwe_id="CWE-327"
    ),
    VulnerabilityPattern(
        name="Weak Crypto - ECB Mode",
        pattern=r'MODE_ECB|mode=.*ECB',
        vulnerability_type=VulnerabilityType.WEAK_CRYPTO.value,
        severity=Severity.HIGH.value,
        description="ECB mode does not provide semantic security",
        recommendation="Use GCM, CBC with HMAC, or authenticated encryption",
        owasp_category=OWASPCategory.A02_CRYPTOGRAPHIC_FAILURES.value,
        stride_category=STRIDECategory.INFORMATION_DISCLOSURE.value,
        cwe_id="CWE-327"
    ),

    # Debug/Development Settings
    VulnerabilityPattern(
        name="Debug Mode Enabled",
        pattern=r'DEBUG\s*=\s*True|app\.debug\s*=\s*True|\.run\s*\([^)]*debug\s*=\s*True',
        vulnerability_type=VulnerabilityType.DEBUG_ENABLED.value,
        severity=Severity.HIGH.value,
        description="Debug mode enabled in production can leak sensitive info",
        recommendation="Disable debug mode in production",
        owasp_category=OWASPCategory.A05_SECURITY_MISCONFIGURATION.value,
        stride_category=STRIDECategory.INFORMATION_DISCLOSURE.value,
        cwe_id="CWE-489"
    ),

    # Insecure Cookies
    VulnerabilityPattern(
        name="Insecure Cookie - Missing Secure Flag",
        pattern=r'set_cookie\s*\([^)]*\)(?![^)]*secure\s*=\s*True)',
        vulnerability_type=VulnerabilityType.INSECURE_COOKIE.value,
        severity=Severity.MEDIUM.value,
        description="Cookie set without Secure flag",
        recommendation="Set secure=True for cookies containing sensitive data",
        owasp_category=OWASPCategory.A05_SECURITY_MISCONFIGURATION.value,
        stride_category=STRIDECategory.INFORMATION_DISCLOSURE.value,
        cwe_id="CWE-614"
    ),
    VulnerabilityPattern(
        name="Insecure Cookie - Missing HttpOnly",
        pattern=r'set_cookie\s*\([^)]*\)(?![^)]*httponly\s*=\s*True)',
        vulnerability_type=VulnerabilityType.INSECURE_COOKIE.value,
        severity=Severity.MEDIUM.value,
        description="Cookie set without HttpOnly flag",
        recommendation="Set httponly=True for session cookies",
        owasp_category=OWASPCategory.A05_SECURITY_MISCONFIGURATION.value,
        stride_category=STRIDECategory.INFORMATION_DISCLOSURE.value,
        cwe_id="CWE-1004"
    ),

    # Open Redirect
    VulnerabilityPattern(
        name="Open Redirect",
        pattern=r'redirect\s*\(\s*request\.(args|form|values)\.get\s*\(',
        vulnerability_type=VulnerabilityType.OPEN_REDIRECT.value,
        severity=Severity.MEDIUM.value,
        description="Redirect to user-controlled URL",
        recommendation="Validate redirect URLs against allowlist",
        owasp_category=OWASPCategory.A01_BROKEN_ACCESS_CONTROL.value,
        stride_category=STRIDECategory.SPOOFING.value,
        cwe_id="CWE-601"
    ),

    # Regex DoS
    VulnerabilityPattern(
        name="ReDoS - Nested Quantifiers",
        pattern=r're\.(match|search|findall)\s*\([^)]*\([^)]*[\*\+]\)[^)]*[\*\+]',
        vulnerability_type=VulnerabilityType.REGEX_DOS.value,
        severity=Severity.MEDIUM.value,
        description="Regex with nested quantifiers can cause ReDoS",
        recommendation="Use atomic groups or limit input length",
        owasp_category=OWASPCategory.A05_SECURITY_MISCONFIGURATION.value,
        stride_category=STRIDECategory.DENIAL_OF_SERVICE.value,
        cwe_id="CWE-1333"
    ),

    # CSRF
    VulnerabilityPattern(
        name="CSRF - Exempt Decorator",
        pattern=r'@csrf_exempt|@xframe_options_exempt',
        vulnerability_type=VulnerabilityType.CSRF.value,
        severity=Severity.MEDIUM.value,
        description="CSRF protection disabled for this view",
        recommendation="Ensure CSRF exemption is intentional and justified",
        owasp_category=OWASPCategory.A01_BROKEN_ACCESS_CONTROL.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-352",
        false_positive_hints=["API endpoint", "webhook"]
    ),
]


# =============================================================================
# FRAMEWORK-SPECIFIC PATTERNS (Wishlist Feature)
# =============================================================================

DJANGO_PATTERNS: list = [
    # ORM Injection patterns
    VulnerabilityPattern(
        name="Django ORM - extra() SQL Injection",
        pattern=r'\.extra\s*\([^)]*select\s*=.*%|\.extra\s*\([^)]*where\s*=.*\+|\.extra\s*\([^)]*where\s*=.*\.format\(',
        vulnerability_type=VulnerabilityType.DJANGO_ORM_INJECTION.value,
        severity=Severity.CRITICAL.value,
        description="Django extra() with unsanitized user input enables SQL injection",
        recommendation="Avoid extra(), use annotate() or F() expressions. If necessary, use params argument",
        owasp_category=OWASPCategory.A03_INJECTION.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-89"
    ),
    VulnerabilityPattern(
        name="Django ORM - RawSQL Injection",
        pattern=r'RawSQL\s*\([^)]*%|RawSQL\s*\([^)]*\+|RawSQL\s*\(.*\.format\(',
        vulnerability_type=VulnerabilityType.DJANGO_ORM_INJECTION.value,
        severity=Severity.CRITICAL.value,
        description="Django RawSQL with string interpolation",
        recommendation="Use RawSQL params argument: RawSQL(sql, params)",
        owasp_category=OWASPCategory.A03_INJECTION.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-89"
    ),
    VulnerabilityPattern(
        name="Django ORM - Unsafe filter with __contains",
        pattern=r'\.filter\s*\([^)]*__contains\s*=\s*request\.',
        vulnerability_type=VulnerabilityType.DJANGO_ORM_INJECTION.value,
        severity=Severity.MEDIUM.value,
        description="Unvalidated user input in ORM filter could expose data",
        recommendation="Validate and sanitize user input before using in filters",
        owasp_category=OWASPCategory.A03_INJECTION.value,
        stride_category=STRIDECategory.INFORMATION_DISCLOSURE.value,
        cwe_id="CWE-943"
    ),
    VulnerabilityPattern(
        name="Django ORM - Dynamic Field Lookup",
        pattern=r'\.filter\s*\(\*\*.*request\.|\.exclude\s*\(\*\*.*request\.',
        vulnerability_type=VulnerabilityType.DJANGO_ORM_INJECTION.value,
        severity=Severity.HIGH.value,
        description="Dynamic field lookup from user input can expose sensitive fields",
        recommendation="Whitelist allowed fields before using in filter kwargs",
        owasp_category=OWASPCategory.A01_BROKEN_ACCESS_CONTROL.value,
        stride_category=STRIDECategory.INFORMATION_DISCLOSURE.value,
        cwe_id="CWE-943"
    ),

    # Template issues
    VulnerabilityPattern(
        name="Django Template - Unsafe Variable",
        pattern=r'\{\{\s*[^}]*\|safe\s*\}\}',
        vulnerability_type=VulnerabilityType.DJANGO_TEMPLATE_INJECTION.value,
        severity=Severity.MEDIUM.value,
        description="Django template |safe filter bypasses autoescaping",
        recommendation="Only use |safe on trusted content, prefer |escape",
        owasp_category=OWASPCategory.A03_INJECTION.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-79",
        false_positive_hints=["static content", "trusted source"]
    ),
    VulnerabilityPattern(
        name="Django - ALLOWED_HOSTS Wildcard",
        pattern=r'ALLOWED_HOSTS\s*=\s*\[\s*[\'\"]\*[\'\"]\s*\]',
        vulnerability_type=VulnerabilityType.DEBUG_ENABLED.value,
        severity=Severity.HIGH.value,
        description="ALLOWED_HOSTS wildcard allows any host header",
        recommendation="Specify explicit hostnames in ALLOWED_HOSTS",
        owasp_category=OWASPCategory.A05_SECURITY_MISCONFIGURATION.value,
        stride_category=STRIDECategory.SPOOFING.value,
        cwe_id="CWE-942"
    ),
    VulnerabilityPattern(
        name="Django - Unsafe Model Field Default",
        pattern=r'models\.\w+Field\s*\([^)]*default\s*=\s*(list|dict)\s*[,)]',
        vulnerability_type=VulnerabilityType.DJANGO_ORM_INJECTION.value,
        severity=Severity.LOW.value,
        description="Mutable default value in model field",
        recommendation="Use default=list or default=dict (callable form)",
        owasp_category=OWASPCategory.A04_INSECURE_DESIGN.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-1188"
    ),
    VulnerabilityPattern(
        name="Django - Mass Assignment via Form",
        pattern=r'class\s+\w+Form\s*\([^)]*\):[^}]*fields\s*=\s*[\'\"]\*__all__[\'\"]',
        vulnerability_type=VulnerabilityType.IDOR.value,
        severity=Severity.MEDIUM.value,
        description="Form with fields = '__all__' may expose sensitive fields",
        recommendation="Explicitly list allowed fields in form Meta",
        owasp_category=OWASPCategory.A01_BROKEN_ACCESS_CONTROL.value,
        stride_category=STRIDECategory.ELEVATION_OF_PRIVILEGE.value,
        cwe_id="CWE-915"
    ),
]

FLASK_PATTERNS: list = [
    # Session vulnerabilities
    VulnerabilityPattern(
        name="Flask - Weak Secret Key",
        pattern=r'app\.secret_key\s*=\s*[\'\"]\w{1,16}[\'\"]',
        vulnerability_type=VulnerabilityType.FLASK_SESSION_VULN.value,
        severity=Severity.HIGH.value,
        description="Flask secret key appears to be weak (< 16 chars)",
        recommendation="Use secrets.token_hex(32) for secret key",
        owasp_category=OWASPCategory.A02_CRYPTOGRAPHIC_FAILURES.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-331"
    ),
    VulnerabilityPattern(
        name="Flask - Session Cookie Without Secure Flag",
        pattern=r'SESSION_COOKIE_SECURE\s*=\s*False',
        vulnerability_type=VulnerabilityType.FLASK_SESSION_VULN.value,
        severity=Severity.MEDIUM.value,
        description="Session cookie not marked as secure",
        recommendation="Set SESSION_COOKIE_SECURE = True in production",
        owasp_category=OWASPCategory.A05_SECURITY_MISCONFIGURATION.value,
        stride_category=STRIDECategory.INFORMATION_DISCLOSURE.value,
        cwe_id="CWE-614"
    ),
    VulnerabilityPattern(
        name="Flask - JSON Response Without Proper Headers",
        pattern=r'jsonify\s*\([^)]*\)(?!.*content_type)',
        vulnerability_type=VulnerabilityType.XSS.value,
        severity=Severity.LOW.value,
        description="JSON response should have proper content-type",
        recommendation="Flask jsonify sets content-type automatically, ensure not overridden",
        owasp_category=OWASPCategory.A05_SECURITY_MISCONFIGURATION.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-79",
        false_positive_hints=["API response"]
    ),
    VulnerabilityPattern(
        name="Flask - Blueprint Without URL Prefix",
        pattern=r'Blueprint\s*\([^)]*\)(?![^)]*url_prefix)',
        vulnerability_type=VulnerabilityType.MISSING_AUTH.value,
        severity=Severity.INFO.value,
        description="Blueprint registered without url_prefix",
        recommendation="Consider adding url_prefix for better route organization",
        owasp_category=OWASPCategory.A04_INSECURE_DESIGN.value,
        stride_category=STRIDECategory.INFORMATION_DISCLOSURE.value,
        cwe_id="CWE-1188",
        false_positive_hints=["main blueprint", "root"]
    ),
    VulnerabilityPattern(
        name="Flask - g Object Without Initialization Check",
        pattern=r'from flask import.*\bg\b.*\n.*g\.\w+\s*=',
        vulnerability_type=VulnerabilityType.RACE_CONDITION.value,
        severity=Severity.LOW.value,
        description="Flask g object should be used with proper initialization",
        recommendation="Initialize g attributes in before_request or check existence",
        owasp_category=OWASPCategory.A04_INSECURE_DESIGN.value,
        stride_category=STRIDECategory.DENIAL_OF_SERVICE.value,
        cwe_id="CWE-665"
    ),
    VulnerabilityPattern(
        name="Flask - Debug Mode in Production",
        pattern=r'app\.run\s*\([^)]*debug\s*=\s*True[^)]*\)|FLASK_DEBUG\s*=\s*[\'\"](1|true|yes)[\'\"]',
        vulnerability_type=VulnerabilityType.DEBUG_ENABLED.value,
        severity=Severity.CRITICAL.value,
        description="Flask debug mode exposes Werkzeug debugger in production",
        recommendation="Never enable debug mode in production, use FLASK_ENV=production",
        owasp_category=OWASPCategory.A05_SECURITY_MISCONFIGURATION.value,
        stride_category=STRIDECategory.INFORMATION_DISCLOSURE.value,
        cwe_id="CWE-489"
    ),
]

FASTAPI_PATTERNS: list = [
    # Pydantic validation issues
    VulnerabilityPattern(
        name="FastAPI - Pydantic Model Without Validation",
        pattern=r'class\s+\w+\s*\(\s*BaseModel\s*\):[^}]*:\s*Any\b',
        vulnerability_type=VulnerabilityType.FASTAPI_VALIDATION_BYPASS.value,
        severity=Severity.MEDIUM.value,
        description="Pydantic model field with Any type bypasses validation",
        recommendation="Use specific types instead of Any for input validation",
        owasp_category=OWASPCategory.A03_INJECTION.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-20"
    ),
    VulnerabilityPattern(
        name="FastAPI - Missing Response Model",
        pattern=r'@app\.(get|post|put|delete|patch)\s*\([^)]*\)(?![^)]*response_model)',
        vulnerability_type=VulnerabilityType.FASTAPI_VALIDATION_BYPASS.value,
        severity=Severity.LOW.value,
        description="Endpoint without response_model may leak sensitive data",
        recommendation="Add response_model to filter output fields",
        owasp_category=OWASPCategory.A01_BROKEN_ACCESS_CONTROL.value,
        stride_category=STRIDECategory.INFORMATION_DISCLOSURE.value,
        cwe_id="CWE-200",
        false_positive_hints=["health check", "internal"]
    ),
    VulnerabilityPattern(
        name="FastAPI - Dependency Injection Without Validation",
        pattern=r'Depends\s*\([^)]*\)(?![^)]*validate)',
        vulnerability_type=VulnerabilityType.FASTAPI_VALIDATION_BYPASS.value,
        severity=Severity.INFO.value,
        description="Dependency injection should include validation",
        recommendation="Add validation logic to dependency functions",
        owasp_category=OWASPCategory.A04_INSECURE_DESIGN.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-20",
        false_positive_hints=["database", "get_db"]
    ),
    VulnerabilityPattern(
        name="FastAPI - Unrestricted File Upload",
        pattern=r'UploadFile\s*(?![^)]*content_type)',
        vulnerability_type=VulnerabilityType.PATH_TRAVERSAL.value,
        severity=Severity.MEDIUM.value,
        description="File upload without content type validation",
        recommendation="Validate content_type and file extension, use secure storage",
        owasp_category=OWASPCategory.A04_INSECURE_DESIGN.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-434"
    ),
    VulnerabilityPattern(
        name="FastAPI - SQL Model Without Read-Only Fields",
        pattern=r'class\s+\w+\s*\(\s*SQLModel\s*\):[^}]*(?!created_at|updated_at)',
        vulnerability_type=VulnerabilityType.IDOR.value,
        severity=Severity.LOW.value,
        description="SQLModel without timestamp fields for audit trail",
        recommendation="Add created_at, updated_at fields for audit purposes",
        owasp_category=OWASPCategory.A09_LOGGING_FAILURES.value,
        stride_category=STRIDECategory.REPUDIATION.value,
        cwe_id="CWE-778",
        false_positive_hints=["junction table", "enum"]
    ),
    VulnerabilityPattern(
        name="FastAPI - Direct Query Params in SQL",
        pattern=r'@app\.(get|post).*\n.*async def.*\(.*:\s*str.*\).*\n.*execute\s*\(.*\+',
        vulnerability_type=VulnerabilityType.SQL_INJECTION.value,
        severity=Severity.CRITICAL.value,
        description="Query parameter used directly in SQL query",
        recommendation="Use SQLAlchemy ORM or parameterized queries",
        owasp_category=OWASPCategory.A03_INJECTION.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-89"
    ),
]

ASYNC_PATTERNS: list = [
    # Race conditions
    VulnerabilityPattern(
        name="Async - Race Condition in Balance Check",
        pattern=r'async def.*\n.*balance.*>=.*\n.*await.*\n.*balance\s*[-+]=',
        vulnerability_type=VulnerabilityType.ASYNC_RACE_CONDITION.value,
        severity=Severity.HIGH.value,
        description="Check-then-act pattern in async code can cause race conditions",
        recommendation="Use database transactions or locks for atomic operations",
        owasp_category=OWASPCategory.A04_INSECURE_DESIGN.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-362"
    ),
    VulnerabilityPattern(
        name="Async - Shared State Without Lock",
        pattern=r'(?<!async with\s)(?<!async with\s\w+\.)global_\w+\s*[+\-*]=|(?<!with\s)shared_\w+\s*[+\-*]=',
        vulnerability_type=VulnerabilityType.ASYNC_RACE_CONDITION.value,
        severity=Severity.MEDIUM.value,
        description="Shared mutable state modified without async lock",
        recommendation="Use asyncio.Lock for shared state in async code",
        owasp_category=OWASPCategory.A04_INSECURE_DESIGN.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-362"
    ),
    VulnerabilityPattern(
        name="Async - Missing Lock in Critical Section",
        pattern=r'async def.*\n(?:.*\n)*?(?<!async with\s+\w+)(?:increment|decrement|counter|balance)',
        vulnerability_type=VulnerabilityType.ASYNC_RACE_CONDITION.value,
        severity=Severity.MEDIUM.value,
        description="Critical section in async function without lock protection",
        recommendation="Wrap critical sections with 'async with lock:'",
        owasp_category=OWASPCategory.A04_INSECURE_DESIGN.value,
        stride_category=STRIDECategory.TAMPERING.value,
        cwe_id="CWE-362",
        false_positive_hints=["read-only", "logging"]
    ),

    # Resource leaks
    VulnerabilityPattern(
        name="Async - Unclosed aiohttp Session",
        pattern=r'aiohttp\.ClientSession\s*\(\)(?!.*async with)',
        vulnerability_type=VulnerabilityType.ASYNC_RESOURCE_LEAK.value,
        severity=Severity.MEDIUM.value,
        description="aiohttp ClientSession not used as async context manager",
        recommendation="Use 'async with aiohttp.ClientSession() as session:'",
        owasp_category=OWASPCategory.A05_SECURITY_MISCONFIGURATION.value,
        stride_category=STRIDECategory.DENIAL_OF_SERVICE.value,
        cwe_id="CWE-772"
    ),
    VulnerabilityPattern(
        name="Async - Unclosed Database Connection",
        pattern=r'await\s+\w+\.connect\s*\(\)(?!.*finally.*close)',
        vulnerability_type=VulnerabilityType.ASYNC_RESOURCE_LEAK.value,
        severity=Severity.MEDIUM.value,
        description="Async database connection may not be properly closed",
        recommendation="Use async context manager or ensure close() in finally block",
        owasp_category=OWASPCategory.A05_SECURITY_MISCONFIGURATION.value,
        stride_category=STRIDECategory.DENIAL_OF_SERVICE.value,
        cwe_id="CWE-772"
    ),
    VulnerabilityPattern(
        name="Async - Missing Timeout",
        pattern=r'await\s+\w+\.(get|post|fetch|request)\s*\([^)]*\)(?![^)]*timeout)',
        vulnerability_type=VulnerabilityType.ASYNC_RESOURCE_LEAK.value,
        severity=Severity.MEDIUM.value,
        description="Async HTTP request without timeout can hang indefinitely",
        recommendation="Add timeout parameter to async HTTP requests",
        owasp_category=OWASPCategory.A05_SECURITY_MISCONFIGURATION.value,
        stride_category=STRIDECategory.DENIAL_OF_SERVICE.value,
        cwe_id="CWE-400"
    ),
    VulnerabilityPattern(
        name="Async - Fire and Forget Without Error Handling",
        pattern=r'asyncio\.create_task\s*\([^)]*\)(?!.*add_done_callback)',
        vulnerability_type=VulnerabilityType.ASYNC_RESOURCE_LEAK.value,
        severity=Severity.LOW.value,
        description="Background task without error handling may silently fail",
        recommendation="Add done callback or await the task to catch exceptions",
        owasp_category=OWASPCategory.A09_LOGGING_FAILURES.value,
        stride_category=STRIDECategory.REPUDIATION.value,
        cwe_id="CWE-755",
        false_positive_hints=["background", "non-critical"]
    ),
    VulnerabilityPattern(
        name="Async - Unprotected gather()",
        pattern=r'asyncio\.gather\s*\([^)]*\)(?![^)]*return_exceptions)',
        vulnerability_type=VulnerabilityType.ASYNC_RESOURCE_LEAK.value,
        severity=Severity.LOW.value,
        description="asyncio.gather without return_exceptions can leave tasks running on error",
        recommendation="Add return_exceptions=True to handle partial failures",
        owasp_category=OWASPCategory.A05_SECURITY_MISCONFIGURATION.value,
        stride_category=STRIDECategory.DENIAL_OF_SERVICE.value,
        cwe_id="CWE-755",
        false_positive_hints=["all must succeed"]
    ),
]


# =============================================================================
# SECURITY CHECKLIST
# =============================================================================

SECURITY_CHECKLIST: List[SecurityChecklistItem] = [
    # Session Management
    SecurityChecklistItem(
        id="SEC-001",
        category="Session Management",
        title="Secure session configuration",
        description="Sessions use secure cookies with proper flags",
        severity=Severity.HIGH.value,
        check_type="both",
        owasp_mapping=OWASPCategory.A07_AUTH_FAILURES.value,
        verification_steps=[
            "Verify SESSION_COOKIE_SECURE = True",
            "Verify SESSION_COOKIE_HTTPONLY = True",
            "Verify SESSION_COOKIE_SAMESITE = 'Lax' or 'Strict'",
            "Check session timeout is configured"
        ],
        code_examples={
            "django": "SESSION_COOKIE_SECURE = True\nSESSION_COOKIE_HTTPONLY = True\nSESSION_COOKIE_SAMESITE = 'Lax'",
            "flask": "app.config['SESSION_COOKIE_SECURE'] = True\napp.config['SESSION_COOKIE_HTTPONLY'] = True"
        }
    ),
    SecurityChecklistItem(
        id="SEC-002",
        category="Session Management",
        title="Session regeneration on authentication",
        description="Session ID regenerated after login to prevent fixation",
        severity=Severity.HIGH.value,
        check_type="manual",
        owasp_mapping=OWASPCategory.A07_AUTH_FAILURES.value,
        verification_steps=[
            "Verify session.cycle_key() or equivalent called on login",
            "Test that session ID changes after authentication"
        ]
    ),
    SecurityChecklistItem(
        id="SEC-003",
        category="Session Management",
        title="Session timeout configured",
        description="Sessions expire after reasonable inactivity period",
        severity=Severity.MEDIUM.value,
        check_type="both",
        owasp_mapping=OWASPCategory.A07_AUTH_FAILURES.value,
        verification_steps=[
            "Verify SESSION_COOKIE_AGE is set (e.g., 3600 for 1 hour)",
            "Test that sessions expire after timeout"
        ]
    ),

    # Authentication
    SecurityChecklistItem(
        id="SEC-004",
        category="Authentication",
        title="Strong password requirements",
        description="Password policy enforces minimum complexity",
        severity=Severity.HIGH.value,
        check_type="both",
        owasp_mapping=OWASPCategory.A07_AUTH_FAILURES.value,
        verification_steps=[
            "Minimum 12 characters required",
            "Mixed case, numbers, special characters",
            "Password strength meter shown to users",
            "Common passwords blocked"
        ],
        code_examples={
            "django": "AUTH_PASSWORD_VALIDATORS = [\n    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 12}},\n    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},\n]"
        }
    ),
    SecurityChecklistItem(
        id="SEC-005",
        category="Authentication",
        title="Secure password hashing",
        description="Passwords hashed with modern algorithm (bcrypt, argon2, scrypt)",
        severity=Severity.CRITICAL.value,
        check_type="automated",
        owasp_mapping=OWASPCategory.A02_CRYPTOGRAPHIC_FAILURES.value,
        verification_steps=[
            "Verify bcrypt, argon2, or scrypt is used",
            "Check work factor is appropriate (bcrypt >= 12 rounds)",
            "No MD5, SHA1, or plain SHA256 for passwords"
        ],
        code_examples={
            "django": "PASSWORD_HASHERS = ['django.contrib.auth.hashers.Argon2PasswordHasher']",
            "flask": "from werkzeug.security import generate_password_hash\nhash = generate_password_hash(password, method='pbkdf2:sha256:260000')"
        }
    ),
    SecurityChecklistItem(
        id="SEC-006",
        category="Authentication",
        title="Rate limiting on authentication",
        description="Login attempts rate-limited to prevent brute force",
        severity=Severity.HIGH.value,
        check_type="both",
        owasp_mapping=OWASPCategory.A07_AUTH_FAILURES.value,
        verification_steps=[
            "Verify rate limiting on /login endpoint",
            "Check account lockout after N failed attempts",
            "Test CAPTCHA after failed attempts"
        ]
    ),
    SecurityChecklistItem(
        id="SEC-007",
        category="Authentication",
        title="Multi-factor authentication available",
        description="MFA/2FA option available for users",
        severity=Severity.MEDIUM.value,
        check_type="manual",
        owasp_mapping=OWASPCategory.A07_AUTH_FAILURES.value,
        verification_steps=[
            "TOTP or hardware key support implemented",
            "MFA required for privileged accounts",
            "Backup codes provided"
        ]
    ),

    # CSRF Protection
    SecurityChecklistItem(
        id="SEC-008",
        category="CSRF Protection",
        title="CSRF tokens on all forms",
        description="All state-changing forms include CSRF token",
        severity=Severity.HIGH.value,
        check_type="automated",
        owasp_mapping=OWASPCategory.A01_BROKEN_ACCESS_CONTROL.value,
        verification_steps=[
            "Verify {% csrf_token %} or equivalent in forms",
            "Check CSRF middleware is enabled",
            "Test that requests without token are rejected"
        ],
        code_examples={
            "django": "# In template:\n{% csrf_token %}\n\n# In settings:\nMIDDLEWARE = ['django.middleware.csrf.CsrfViewMiddleware']",
            "flask": "from flask_wtf.csrf import CSRFProtect\ncsrf = CSRFProtect(app)"
        }
    ),
    SecurityChecklistItem(
        id="SEC-009",
        category="CSRF Protection",
        title="SameSite cookie attribute",
        description="Cookies use SameSite attribute for CSRF protection",
        severity=Severity.MEDIUM.value,
        check_type="automated",
        owasp_mapping=OWASPCategory.A01_BROKEN_ACCESS_CONTROL.value,
        verification_steps=[
            "Verify SameSite=Lax or SameSite=Strict",
            "Check all session cookies have attribute"
        ]
    ),

    # Input Validation
    SecurityChecklistItem(
        id="SEC-010",
        category="Input Validation",
        title="Server-side input validation",
        description="All user input validated on server side",
        severity=Severity.CRITICAL.value,
        check_type="manual",
        owasp_mapping=OWASPCategory.A03_INJECTION.value,
        verification_steps=[
            "Forms use validation (Django forms, WTForms, etc.)",
            "API endpoints validate input schemas",
            "Validation not only client-side"
        ]
    ),
    SecurityChecklistItem(
        id="SEC-011",
        category="Input Validation",
        title="Parameterized queries",
        description="All database queries use parameterized statements",
        severity=Severity.CRITICAL.value,
        check_type="automated",
        owasp_mapping=OWASPCategory.A03_INJECTION.value,
        verification_steps=[
            "No string formatting in SQL queries",
            "ORM used where possible",
            "Raw queries use parameter binding"
        ],
        code_examples={
            "safe": "cursor.execute('SELECT * FROM users WHERE id = %s', [user_id])",
            "unsafe": "cursor.execute(f'SELECT * FROM users WHERE id = {user_id}')"
        }
    ),
    SecurityChecklistItem(
        id="SEC-012",
        category="Input Validation",
        title="File upload validation",
        description="Uploaded files validated for type, size, and content",
        severity=Severity.HIGH.value,
        check_type="both",
        owasp_mapping=OWASPCategory.A04_INSECURE_DESIGN.value,
        verification_steps=[
            "File extension validated against allowlist",
            "MIME type verified",
            "File size limited",
            "Content scanned for malware",
            "Files stored outside webroot"
        ]
    ),

    # Cryptography
    SecurityChecklistItem(
        id="SEC-013",
        category="Cryptography",
        title="TLS 1.2+ required",
        description="Application requires TLS 1.2 or higher",
        severity=Severity.HIGH.value,
        check_type="manual",
        owasp_mapping=OWASPCategory.A02_CRYPTOGRAPHIC_FAILURES.value,
        verification_steps=[
            "SSL/TLS 1.0 and 1.1 disabled",
            "Strong cipher suites configured",
            "HSTS header present"
        ]
    ),
    SecurityChecklistItem(
        id="SEC-014",
        category="Cryptography",
        title="Secrets management",
        description="Secrets stored securely, not in code",
        severity=Severity.CRITICAL.value,
        check_type="automated",
        owasp_mapping=OWASPCategory.A02_CRYPTOGRAPHIC_FAILURES.value,
        verification_steps=[
            "No hardcoded secrets in source",
            "Environment variables or secrets manager used",
            "Secrets rotated regularly",
            ".env files in .gitignore"
        ]
    ),
    SecurityChecklistItem(
        id="SEC-015",
        category="Cryptography",
        title="Secure random number generation",
        description="Cryptographic operations use secure RNG",
        severity=Severity.HIGH.value,
        check_type="automated",
        owasp_mapping=OWASPCategory.A02_CRYPTOGRAPHIC_FAILURES.value,
        verification_steps=[
            "secrets module used for tokens",
            "os.urandom() for cryptographic operations",
            "No random.random() for security purposes"
        ],
        code_examples={
            "safe": "import secrets\ntoken = secrets.token_urlsafe(32)",
            "unsafe": "import random\ntoken = ''.join(random.choices(string.ascii_letters, k=32))"
        }
    ),

    # Logging
    SecurityChecklistItem(
        id="SEC-016",
        category="Logging",
        title="Security event logging",
        description="Security-relevant events are logged",
        severity=Severity.HIGH.value,
        check_type="manual",
        owasp_mapping=OWASPCategory.A09_LOGGING_FAILURES.value,
        verification_steps=[
            "Failed login attempts logged",
            "Permission denied events logged",
            "Admin actions logged",
            "Logs include timestamp, user, IP, action"
        ]
    ),
    SecurityChecklistItem(
        id="SEC-017",
        category="Logging",
        title="No sensitive data in logs",
        description="Passwords, tokens, PII not logged",
        severity=Severity.HIGH.value,
        check_type="automated",
        owasp_mapping=OWASPCategory.A09_LOGGING_FAILURES.value,
        verification_steps=[
            "Password fields filtered from logs",
            "Credit card numbers masked",
            "Session tokens not logged",
            "Log sanitization in place"
        ]
    ),

    # File Operations
    SecurityChecklistItem(
        id="SEC-018",
        category="File Operations",
        title="Path traversal prevention",
        description="File operations validate paths",
        severity=Severity.HIGH.value,
        check_type="automated",
        owasp_mapping=OWASPCategory.A01_BROKEN_ACCESS_CONTROL.value,
        verification_steps=[
            "User input not directly in file paths",
            "os.path.basename() used for filenames",
            "Paths resolved and validated against base directory"
        ],
        code_examples={
            "safe": "safe_path = os.path.join(UPLOAD_DIR, os.path.basename(filename))\nif not os.path.abspath(safe_path).startswith(os.path.abspath(UPLOAD_DIR)):\n    raise SecurityError('Path traversal detected')"
        }
    ),

    # API Security
    SecurityChecklistItem(
        id="SEC-019",
        category="API Security",
        title="API authentication required",
        description="All API endpoints require authentication",
        severity=Severity.HIGH.value,
        check_type="manual",
        owasp_mapping=OWASPCategory.A01_BROKEN_ACCESS_CONTROL.value,
        verification_steps=[
            "JWT or API key required for access",
            "Public endpoints explicitly marked",
            "Authentication checked on each request"
        ]
    ),
    SecurityChecklistItem(
        id="SEC-020",
        category="API Security",
        title="API rate limiting",
        description="API endpoints are rate-limited",
        severity=Severity.MEDIUM.value,
        check_type="both",
        owasp_mapping=OWASPCategory.A04_INSECURE_DESIGN.value,
        verification_steps=[
            "Rate limiting per user/IP",
            "429 status returned when exceeded",
            "Different limits for different endpoints"
        ]
    ),
    SecurityChecklistItem(
        id="SEC-021",
        category="API Security",
        title="API response filtering",
        description="API responses don't leak sensitive data",
        severity=Severity.HIGH.value,
        check_type="manual",
        owasp_mapping=OWASPCategory.A01_BROKEN_ACCESS_CONTROL.value,
        verification_steps=[
            "Serializers exclude sensitive fields",
            "Password hashes never returned",
            "Internal IDs not exposed unnecessarily"
        ]
    ),

    # Database Security
    SecurityChecklistItem(
        id="SEC-022",
        category="Database Security",
        title="Principle of least privilege",
        description="Database user has minimal required permissions",
        severity=Severity.MEDIUM.value,
        check_type="manual",
        owasp_mapping=OWASPCategory.A01_BROKEN_ACCESS_CONTROL.value,
        verification_steps=[
            "App user cannot DROP tables",
            "Separate users for migrations and runtime",
            "No root/admin database access from app"
        ]
    ),
    SecurityChecklistItem(
        id="SEC-023",
        category="Database Security",
        title="Database connection security",
        description="Database connections encrypted and authenticated",
        severity=Severity.HIGH.value,
        check_type="manual",
        owasp_mapping=OWASPCategory.A02_CRYPTOGRAPHIC_FAILURES.value,
        verification_steps=[
            "SSL/TLS used for database connections",
            "Connection string credentials secured",
            "Connection pooling configured securely"
        ]
    ),

    # Error Handling
    SecurityChecklistItem(
        id="SEC-024",
        category="Error Handling",
        title="Generic error messages",
        description="Error messages don't leak sensitive info",
        severity=Severity.MEDIUM.value,
        check_type="manual",
        owasp_mapping=OWASPCategory.A05_SECURITY_MISCONFIGURATION.value,
        verification_steps=[
            "Stack traces not shown in production",
            "Database errors not exposed",
            "Custom error pages configured"
        ]
    ),
    SecurityChecklistItem(
        id="SEC-025",
        category="Error Handling",
        title="Debug mode disabled",
        description="Debug mode off in production",
        severity=Severity.HIGH.value,
        check_type="automated",
        owasp_mapping=OWASPCategory.A05_SECURITY_MISCONFIGURATION.value,
        verification_steps=[
            "DEBUG = False in production",
            "No debug toolbar in production",
            "Detailed errors only in logs"
        ]
    ),

    # Headers
    SecurityChecklistItem(
        id="SEC-026",
        category="Security Headers",
        title="Content-Security-Policy",
        description="CSP header configured to prevent XSS",
        severity=Severity.HIGH.value,
        check_type="automated",
        owasp_mapping=OWASPCategory.A05_SECURITY_MISCONFIGURATION.value,
        verification_steps=[
            "CSP header present",
            "No unsafe-inline for scripts",
            "Report-uri configured"
        ]
    ),
    SecurityChecklistItem(
        id="SEC-027",
        category="Security Headers",
        title="X-Content-Type-Options",
        description="MIME type sniffing prevented",
        severity=Severity.LOW.value,
        check_type="automated",
        owasp_mapping=OWASPCategory.A05_SECURITY_MISCONFIGURATION.value,
        verification_steps=["X-Content-Type-Options: nosniff header present"]
    ),
    SecurityChecklistItem(
        id="SEC-028",
        category="Security Headers",
        title="X-Frame-Options",
        description="Clickjacking protection enabled",
        severity=Severity.MEDIUM.value,
        check_type="automated",
        owasp_mapping=OWASPCategory.A05_SECURITY_MISCONFIGURATION.value,
        verification_steps=["X-Frame-Options: DENY or SAMEORIGIN header present"]
    ),
    SecurityChecklistItem(
        id="SEC-029",
        category="Security Headers",
        title="Strict-Transport-Security",
        description="HSTS header forces HTTPS",
        severity=Severity.HIGH.value,
        check_type="automated",
        owasp_mapping=OWASPCategory.A05_SECURITY_MISCONFIGURATION.value,
        verification_steps=[
            "HSTS header present with max-age >= 31536000",
            "includeSubDomains directive present"
        ]
    ),

    # Dependency Security
    SecurityChecklistItem(
        id="SEC-030",
        category="Dependencies",
        title="Dependency vulnerability scanning",
        description="Dependencies scanned for known vulnerabilities",
        severity=Severity.HIGH.value,
        check_type="automated",
        owasp_mapping=OWASPCategory.A06_VULNERABLE_COMPONENTS.value,
        verification_steps=[
            "pip-audit or safety used in CI",
            "Dependabot or Snyk configured",
            "Regular dependency updates"
        ]
    ),
]


# =============================================================================
# SECURITY HEADERS CONFIGURATION
# =============================================================================

SECURITY_HEADERS = {
    "Content-Security-Policy": {
        "recommended": "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; font-src 'self'; frame-ancestors 'none'; form-action 'self'; base-uri 'self'",
        "strict": "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; form-action 'self'; base-uri 'self'; require-trusted-types-for 'script'",
        "description": "Prevents XSS by controlling resource loading"
    },
    "Strict-Transport-Security": {
        "recommended": "max-age=31536000; includeSubDomains",
        "strict": "max-age=63072000; includeSubDomains; preload",
        "description": "Forces HTTPS connections"
    },
    "X-Content-Type-Options": {
        "recommended": "nosniff",
        "description": "Prevents MIME type sniffing"
    },
    "X-Frame-Options": {
        "recommended": "DENY",
        "description": "Prevents clickjacking"
    },
    "X-XSS-Protection": {
        "recommended": "0",
        "description": "Disabled (superseded by CSP)"
    },
    "Referrer-Policy": {
        "recommended": "strict-origin-when-cross-origin",
        "strict": "no-referrer",
        "description": "Controls referrer information leakage"
    },
    "Permissions-Policy": {
        "recommended": "geolocation=(), microphone=(), camera=(), payment=()",
        "description": "Restricts browser features"
    },
    "Cache-Control": {
        "recommended": "no-store, max-age=0",
        "description": "For sensitive pages to prevent caching"
    }
}


# =============================================================================
# CI/CD TEMPLATES
# =============================================================================

CICD_TEMPLATES = {
    "github": '''# .github/workflows/security.yml
name: Security Scan

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]
  schedule:
    - cron: '0 0 * * 0'  # Weekly

jobs:
  security-scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: |
          pip install bandit safety pip-audit semgrep
          pip install -r requirements.txt

      - name: Bandit Security Scan
        run: bandit -r . -f json -o bandit-results.json || true

      - name: Safety Dependency Check
        run: safety check --json > safety-results.json || true

      - name: pip-audit
        run: pip-audit --format json > pip-audit-results.json || true

      - name: Semgrep SAST
        run: semgrep --config=auto --json -o semgrep-results.json . || true

      - name: Upload Results
        uses: actions/upload-artifact@v4
        with:
          name: security-results
          path: |
            bandit-results.json
            safety-results.json
            pip-audit-results.json
            semgrep-results.json

      - name: Check for Critical Issues
        run: |
          python3 -c "
          import json
          import sys

          critical = False

          # Check Bandit
          try:
              with open('bandit-results.json') as f:
                  data = json.load(f)
                  high_sev = [r for r in data.get('results', []) if r.get('issue_severity') == 'HIGH']
                  if high_sev:
                      print(f'Bandit: {len(high_sev)} HIGH severity issues')
                      critical = True
          except: pass

          # Check Safety
          try:
              with open('safety-results.json') as f:
                  data = json.load(f)
                  vulns = data.get('vulnerabilities', [])
                  if vulns:
                      print(f'Safety: {len(vulns)} vulnerable dependencies')
                      critical = True
          except: pass

          if critical:
              print('Critical security issues found!')
              sys.exit(1)
          print('No critical issues found')
          "
''',
    "gitlab": '''# .gitlab-ci.yml
stages:
  - security

variables:
  PIP_CACHE_DIR: "$CI_PROJECT_DIR/.pip-cache"

security-scan:
  stage: security
  image: python:3.11
  cache:
    paths:
      - .pip-cache/
  before_script:
    - pip install bandit safety pip-audit semgrep
    - pip install -r requirements.txt
  script:
    - bandit -r . -f json -o bandit-results.json || true
    - safety check --json > safety-results.json || true
    - pip-audit --format json > pip-audit-results.json || true
    - semgrep --config=auto --json -o semgrep-results.json . || true
  artifacts:
    reports:
      sast: semgrep-results.json
    paths:
      - bandit-results.json
      - safety-results.json
      - pip-audit-results.json
      - semgrep-results.json
    expire_in: 1 week
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_COMMIT_BRANCH == "main"
    - if: $CI_COMMIT_BRANCH == "develop"
''',
    "jenkins": """// Jenkinsfile
pipeline {
    agent any

    environment {
        PYTHON_VERSION = '3.11'
    }

    stages {
        stage('Setup') {
            steps {
                sh '''
                    python3 -m venv venv
                    . venv/bin/activate
                    pip install bandit safety pip-audit semgrep
                    pip install -r requirements.txt
                '''
            }
        }

        stage('Security Scan') {
            parallel {
                stage('Bandit') {
                    steps {
                        sh '''
                            . venv/bin/activate
                            bandit -r . -f json -o bandit-results.json || true
                        '''
                    }
                }
                stage('Safety') {
                    steps {
                        sh '''
                            . venv/bin/activate
                            safety check --json > safety-results.json || true
                        '''
                    }
                }
                stage('pip-audit') {
                    steps {
                        sh '''
                            . venv/bin/activate
                            pip-audit --format json > pip-audit-results.json || true
                        '''
                    }
                }
                stage('Semgrep') {
                    steps {
                        sh '''
                            . venv/bin/activate
                            semgrep --config=auto --json -o semgrep-results.json . || true
                        '''
                    }
                }
            }
        }

        stage('Analyze Results') {
            steps {
                script {
                    def banditResults = readJSON file: 'bandit-results.json'
                    def highSeverity = banditResults.results.findAll { it.issue_severity == 'HIGH' }

                    if (highSeverity.size() > 0) {
                        unstable("${highSeverity.size()} HIGH severity issues found")
                    }
                }
            }
        }
    }

    post {
        always {
            archiveArtifacts artifacts: '*-results.json', fingerprint: true
        }
    }
}
"""
}


# =============================================================================
# PYTHON WEB SECURITY AGENT
# =============================================================================

class PythonWebSecurityAgent:
    """
    Senior security architect for Python web applications.
    Applies OWASP standards, STRIDE modeling, and comprehensive security analysis.
    """

    def __init__(self, framework: Framework = Framework.GENERIC):
        self.framework = framework
        self.patterns = VULNERABILITY_PATTERNS.copy()
        self.checklist = SECURITY_CHECKLIST
        self.headers = SECURITY_HEADERS
        self.findings: List[SecurityFinding] = []

        # Load framework-specific patterns
        self._load_framework_patterns()

    def _load_framework_patterns(self):
        """Load patterns specific to the detected or selected framework."""
        # Always include async patterns
        self.patterns.extend(ASYNC_PATTERNS)

        # Add framework-specific patterns
        if self.framework == Framework.DJANGO:
            self.patterns.extend(DJANGO_PATTERNS)
        elif self.framework == Framework.FLASK:
            self.patterns.extend(FLASK_PATTERNS)
        elif self.framework == Framework.FASTAPI:
            self.patterns.extend(FASTAPI_PATTERNS)
        elif self.framework == Framework.GENERIC:
            # Include all framework patterns for generic scans
            self.patterns.extend(DJANGO_PATTERNS)
            self.patterns.extend(FLASK_PATTERNS)
            self.patterns.extend(FASTAPI_PATTERNS)

    def detect_framework(self, code_content: str) -> Framework:
        """Detect which framework is being used based on imports."""
        if 'from django' in code_content or 'import django' in code_content:
            return Framework.DJANGO
        elif 'from fastapi' in code_content or 'import fastapi' in code_content:
            return Framework.FASTAPI
        elif 'from flask' in code_content or 'import flask' in code_content:
            return Framework.FLASK
        return Framework.GENERIC

    def set_framework(self, framework: Framework):
        """Set the framework and reload patterns."""
        self.framework = framework
        self.patterns = VULNERABILITY_PATTERNS.copy()
        self._load_framework_patterns()

    # -------------------------------------------------------------------------
    # Code Scanning
    # -------------------------------------------------------------------------

    def scan_file(self, file_path: str) -> List[SecurityFinding]:
        """Scan a single file for vulnerabilities."""
        findings = []

        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                lines = content.split('\n')
        except Exception as e:
            return findings

        for pattern in self.patterns:
            try:
                regex = re.compile(pattern.pattern, re.IGNORECASE | re.MULTILINE)
                for match in regex.finditer(content):
                    # Calculate line number
                    line_num = content[:match.start()].count('\n') + 1

                    # Get code snippet (context)
                    start_line = max(0, line_num - 2)
                    end_line = min(len(lines), line_num + 2)
                    snippet = '\n'.join(lines[start_line:end_line])

                    # Check for false positive hints
                    is_fp = False
                    for hint in pattern.false_positive_hints:
                        if hint.lower() in content[max(0, match.start()-100):match.end()+100].lower():
                            is_fp = True
                            break

                    if not is_fp:
                        finding = SecurityFinding(
                            id=self._generate_finding_id(file_path, line_num, pattern.name),
                            title=pattern.name,
                            description=pattern.description,
                            severity=pattern.severity,
                            vulnerability_type=pattern.vulnerability_type,
                            owasp_category=pattern.owasp_category,
                            stride_category=pattern.stride_category,
                            file_path=file_path,
                            line_number=line_num,
                            code_snippet=snippet,
                            cwe_id=pattern.cwe_id,
                            recommendation=pattern.recommendation
                        )
                        findings.append(finding)
            except re.error:
                continue

        return findings

    def scan_directory(self, directory: str,
                       extensions: List[str] = ['.py']) -> ScanResult:
        """Scan a directory for vulnerabilities."""
        all_findings = []
        scanned_files = 0

        for root, dirs, files in os.walk(directory):
            # Skip common non-source directories
            dirs[:] = [d for d in dirs if d not in [
                'venv', 'env', '.venv', 'node_modules', '__pycache__',
                '.git', '.tox', 'build', 'dist', '.eggs'
            ]]

            for file in files:
                if any(file.endswith(ext) for ext in extensions):
                    file_path = os.path.join(root, file)
                    findings = self.scan_file(file_path)
                    all_findings.extend(findings)
                    scanned_files += 1

        # Generate summary
        summary = {
            "total_findings": len(all_findings),
            "critical": len([f for f in all_findings if f.severity == Severity.CRITICAL.value]),
            "high": len([f for f in all_findings if f.severity == Severity.HIGH.value]),
            "medium": len([f for f in all_findings if f.severity == Severity.MEDIUM.value]),
            "low": len([f for f in all_findings if f.severity == Severity.LOW.value]),
            "files_scanned": scanned_files
        }

        return ScanResult(
            scan_id=self._generate_scan_id(),
            timestamp=datetime.now().isoformat(),
            target=directory,
            findings=all_findings,
            summary=summary,
            recommendations=self._generate_recommendations(all_findings)
        )

    def _generate_finding_id(self, file_path: str, line: int, pattern: str) -> str:
        """Generate unique finding ID."""
        content = f"{file_path}:{line}:{pattern}"
        return hashlib.sha256(content.encode()).hexdigest()[:12]

    def _generate_scan_id(self) -> str:
        """Generate unique scan ID."""
        return hashlib.sha256(
            f"{datetime.now().isoformat()}:{os.getpid()}".encode()
        ).hexdigest()[:16]

    def _generate_recommendations(self, findings: List[SecurityFinding]) -> List[str]:
        """Generate prioritized recommendations based on findings."""
        recommendations = []

        # Group by vulnerability type
        vuln_types = {}
        for f in findings:
            if f.vulnerability_type not in vuln_types:
                vuln_types[f.vulnerability_type] = []
            vuln_types[f.vulnerability_type].append(f)

        # Priority order based on severity
        severity_order = [Severity.CRITICAL.value, Severity.HIGH.value,
                          Severity.MEDIUM.value, Severity.LOW.value]

        for severity in severity_order:
            for vuln_type, type_findings in vuln_types.items():
                sev_findings = [f for f in type_findings if f.severity == severity]
                if sev_findings:
                    recommendations.append(
                        f"[{severity.upper()}] Fix {len(sev_findings)} {vuln_type} "
                        f"issue(s): {sev_findings[0].recommendation}"
                    )

        return recommendations[:10]  # Top 10 recommendations

    # -------------------------------------------------------------------------
    # STRIDE Threat Modeling
    # -------------------------------------------------------------------------

    def create_stride_model(self, app_name: str, description: str,
                            assets: List[str], entry_points: List[str],
                            threat_actors: List[str] = None) -> ThreatModel:
        """Create a STRIDE threat model for an application."""

        if threat_actors is None:
            threat_actors = [
                "External Attacker",
                "Malicious Insider",
                "Automated Bot/Scanner",
                "Compromised Third-party"
            ]

        threats = {
            STRIDECategory.SPOOFING.value: [
                {
                    "threat": "Session hijacking",
                    "description": "Attacker steals session token to impersonate user",
                    "likelihood": "Medium",
                    "impact": "High",
                    "affected_assets": ["User Sessions", "Authentication"]
                },
                {
                    "threat": "Credential stuffing",
                    "description": "Automated login attempts with leaked credentials",
                    "likelihood": "High",
                    "impact": "High",
                    "affected_assets": ["User Accounts"]
                }
            ],
            STRIDECategory.TAMPERING.value: [
                {
                    "threat": "SQL Injection",
                    "description": "Attacker modifies database queries via input",
                    "likelihood": "Medium",
                    "impact": "Critical",
                    "affected_assets": ["Database", "User Data"]
                },
                {
                    "threat": "Parameter tampering",
                    "description": "Modification of request parameters to bypass controls",
                    "likelihood": "High",
                    "impact": "Medium",
                    "affected_assets": ["API Endpoints", "Business Logic"]
                }
            ],
            STRIDECategory.REPUDIATION.value: [
                {
                    "threat": "Log deletion",
                    "description": "Attacker covers tracks by deleting logs",
                    "likelihood": "Low",
                    "impact": "Medium",
                    "affected_assets": ["Audit Logs"]
                },
                {
                    "threat": "Action denial",
                    "description": "User denies performing an action",
                    "likelihood": "Medium",
                    "impact": "Low",
                    "affected_assets": ["Transaction Records"]
                }
            ],
            STRIDECategory.INFORMATION_DISCLOSURE.value: [
                {
                    "threat": "Path traversal",
                    "description": "Access to files outside intended directory",
                    "likelihood": "Medium",
                    "impact": "High",
                    "affected_assets": ["File System", "Configuration"]
                },
                {
                    "threat": "Error message leakage",
                    "description": "Detailed errors reveal system internals",
                    "likelihood": "High",
                    "impact": "Medium",
                    "affected_assets": ["System Architecture"]
                }
            ],
            STRIDECategory.DENIAL_OF_SERVICE.value: [
                {
                    "threat": "Resource exhaustion",
                    "description": "Overwhelming server resources",
                    "likelihood": "Medium",
                    "impact": "High",
                    "affected_assets": ["Application Availability"]
                },
                {
                    "threat": "ReDoS",
                    "description": "Regex patterns causing CPU exhaustion",
                    "likelihood": "Low",
                    "impact": "Medium",
                    "affected_assets": ["Application Availability"]
                }
            ],
            STRIDECategory.ELEVATION_OF_PRIVILEGE.value: [
                {
                    "threat": "IDOR",
                    "description": "Accessing other users' resources via ID manipulation",
                    "likelihood": "High",
                    "impact": "High",
                    "affected_assets": ["User Data", "Authorization"]
                },
                {
                    "threat": "Role manipulation",
                    "description": "Escalating to admin privileges",
                    "likelihood": "Low",
                    "impact": "Critical",
                    "affected_assets": ["Role-Based Access Control"]
                }
            ]
        }

        mitigations = {
            STRIDECategory.SPOOFING.value: [
                "Implement MFA",
                "Use secure session management",
                "Rate limit authentication attempts",
                "Implement account lockout"
            ],
            STRIDECategory.TAMPERING.value: [
                "Use parameterized queries",
                "Validate all input server-side",
                "Implement request signing",
                "Use integrity checks (HMAC)"
            ],
            STRIDECategory.REPUDIATION.value: [
                "Implement comprehensive logging",
                "Use tamper-evident logs",
                "Require authentication for sensitive actions",
                "Implement audit trails"
            ],
            STRIDECategory.INFORMATION_DISCLOSURE.value: [
                "Validate file paths",
                "Use generic error messages",
                "Implement proper access controls",
                "Encrypt sensitive data"
            ],
            STRIDECategory.DENIAL_OF_SERVICE.value: [
                "Implement rate limiting",
                "Use input length limits",
                "Audit regex patterns",
                "Use CDN and caching"
            ],
            STRIDECategory.ELEVATION_OF_PRIVILEGE.value: [
                "Implement proper authorization checks",
                "Use indirect object references",
                "Validate permissions on every request",
                "Apply principle of least privilege"
            ]
        }

        return ThreatModel(
            name=app_name,
            description=description,
            assets=assets,
            threat_actors=threat_actors,
            entry_points=entry_points,
            threats=threats,
            mitigations=mitigations
        )

    # -------------------------------------------------------------------------
    # Checklist Validation
    # -------------------------------------------------------------------------

    def get_checklist(self, category: Optional[str] = None) -> List[SecurityChecklistItem]:
        """Get security checklist, optionally filtered by category."""
        if category:
            return [c for c in self.checklist if c.category.lower() == category.lower()]
        return self.checklist

    def validate_checklist_item(self, item_id: str,
                                 code_content: str) -> Tuple[bool, str]:
        """Validate a specific checklist item against code."""
        item = next((c for c in self.checklist if c.id == item_id), None)
        if not item:
            return False, f"Unknown checklist item: {item_id}"

        # Perform automated checks based on item
        if item.id == "SEC-025":  # Debug mode
            if re.search(r'DEBUG\s*=\s*True', code_content):
                return False, "DEBUG = True found in code"
            return True, "Debug mode not enabled"

        if item.id == "SEC-011":  # Parameterized queries
            unsafe_patterns = [
                r'execute\s*\(\s*["\'].*%s.*["\'].*%',
                r'execute\s*\(\s*f["\']',
                r'execute\s*\([^)]*\+[^)]*\)'
            ]
            for pattern in unsafe_patterns:
                if re.search(pattern, code_content, re.IGNORECASE):
                    return False, "Unsafe query pattern detected"
            return True, "No unsafe query patterns found"

        return True, "Manual verification required"

    # -------------------------------------------------------------------------
    # Security Headers
    # -------------------------------------------------------------------------

    def get_security_headers(self, strict: bool = False) -> Dict[str, str]:
        """Get recommended security headers configuration."""
        headers = {}
        for name, config in self.headers.items():
            if strict and 'strict' in config:
                headers[name] = config['strict']
            else:
                headers[name] = config['recommended']
        return headers

    def generate_headers_middleware(self, framework: str = "django") -> str:
        """Generate security headers middleware code."""
        headers = self.get_security_headers()

        if framework.lower() == "django":
            return f'''# security_middleware.py
class SecurityHeadersMiddleware:
    """Add security headers to all responses."""

    def __init__(self, get_response):
        self.get_response = get_response
        self.headers = {json.dumps(headers, indent=8)}

    def __call__(self, request):
        response = self.get_response(request)
        for header, value in self.headers.items():
            response[header] = value
        return response

# Add to MIDDLEWARE in settings.py:
# MIDDLEWARE = [
#     'path.to.security_middleware.SecurityHeadersMiddleware',
#     ...
# ]
'''
        elif framework.lower() == "flask":
            return f'''# security_headers.py
from flask import Flask

def add_security_headers(app: Flask):
    """Add security headers to all responses."""

    headers = {json.dumps(headers, indent=8)}

    @app.after_request
    def set_security_headers(response):
        for header, value in headers.items():
            response.headers[header] = value
        return response

    return app

# Usage:
# app = Flask(__name__)
# add_security_headers(app)
'''
        elif framework.lower() == "fastapi":
            return f'''# security_headers.py
from fastapi import FastAPI
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security headers to all responses."""

    headers = {json.dumps(headers, indent=8)}

    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)
        for header, value in self.headers.items():
            response.headers[header] = value
        return response

# Usage:
# app = FastAPI()
# app.add_middleware(SecurityHeadersMiddleware)
'''
        return ""

    # -------------------------------------------------------------------------
    # CI/CD Integration
    # -------------------------------------------------------------------------

    def get_cicd_template(self, platform: str) -> str:
        """Get CI/CD security scan template for a platform."""
        return CICD_TEMPLATES.get(platform.lower(), "")

    # -------------------------------------------------------------------------
    # Report Generation
    # -------------------------------------------------------------------------

    def generate_report(self, scan_result: ScanResult,
                        format: str = "markdown") -> str:
        """Generate a security assessment report."""
        if format == "markdown":
            return self._generate_markdown_report(scan_result)
        elif format == "json":
            return json.dumps(asdict(scan_result), indent=2)
        return ""

    def _generate_markdown_report(self, result: ScanResult) -> str:
        """Generate markdown report."""
        report = []
        report.append("# Security Assessment Report\n")
        report.append(f"**Scan ID:** {result.scan_id}")
        report.append(f"**Date:** {result.timestamp}")
        report.append(f"**Target:** {result.target}\n")

        # Executive Summary
        report.append("## Executive Summary\n")
        report.append(f"| Severity | Count |")
        report.append(f"|----------|-------|")
        report.append(f"| Critical | {result.summary.get('critical', 0)} |")
        report.append(f"| High | {result.summary.get('high', 0)} |")
        report.append(f"| Medium | {result.summary.get('medium', 0)} |")
        report.append(f"| Low | {result.summary.get('low', 0)} |")
        report.append(f"| **Total** | **{result.summary.get('total_findings', 0)}** |")
        report.append(f"\nFiles Scanned: {result.summary.get('files_scanned', 0)}\n")

        # Findings
        if result.findings:
            report.append("## Findings\n")

            # Group by severity
            for severity in [Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW]:
                sev_findings = [f for f in result.findings if f.severity == severity.value]
                if sev_findings:
                    report.append(f"### {severity.value.upper()} Severity\n")

                    for i, finding in enumerate(sev_findings, 1):
                        report.append(f"#### {i}. {finding.title}")
                        report.append(f"- **File:** `{finding.file_path}:{finding.line_number}`")
                        report.append(f"- **Type:** {finding.vulnerability_type}")
                        report.append(f"- **OWASP:** {finding.owasp_category}")
                        report.append(f"- **CWE:** {finding.cwe_id}")
                        report.append(f"\n**Description:** {finding.description}")
                        report.append(f"\n**Recommendation:** {finding.recommendation}")
                        if finding.code_snippet:
                            report.append(f"\n```python\n{finding.code_snippet}\n```")
                        report.append("")

        # Recommendations
        if result.recommendations:
            report.append("## Prioritized Recommendations\n")
            for i, rec in enumerate(result.recommendations, 1):
                report.append(f"{i}. {rec}")
            report.append("")

        # Appendix
        report.append("## Appendix: Security Checklist\n")
        report.append("| ID | Category | Check | Severity |")
        report.append("|----|----------|-------|----------|")
        for item in self.checklist[:15]:  # First 15 items
            report.append(f"| {item.id} | {item.category} | {item.title} | {item.severity} |")

        return '\n'.join(report)


# =============================================================================
# CLI INTERFACE
# =============================================================================

def print_banner():
    """Print CLI banner."""
    banner = """
╔══════════════════════════════════════════════════════════════════╗
║          Python Web Application Security Expert                   ║
║                                                                   ║
║  OWASP Top 10 | STRIDE | Secure Code Analysis | CI/CD Security  ║
╚══════════════════════════════════════════════════════════════════╝
"""
    print(banner)


def cmd_demo(agent: PythonWebSecurityAgent):
    """Run demonstration of the security agent."""
    print("\n## Security Agent Demo\n")

    # Demo vulnerable code
    demo_code = '''
# DEMO: Vulnerable code examples

import os
import pickle
import sqlite3
from flask import Flask, request, render_template_string

app = Flask(__name__)
app.debug = True  # SEC: Debug enabled

SECRET_KEY = "super_secret_key_12345"  # SEC: Hardcoded secret

@app.route('/search')
def search():
    query = request.args.get('q')
    # SEC: SQL Injection
    cursor.execute(f"SELECT * FROM products WHERE name = '{query}'")
    return cursor.fetchall()

@app.route('/run')
def run_command():
    cmd = request.args.get('cmd')
    # SEC: Command Injection
    os.system(cmd)
    return "Done"

@app.route('/load')
def load_data():
    data = request.get_data()
    # SEC: Insecure deserialization
    return pickle.loads(data)

@app.route('/template')
def template():
    name = request.args.get('name')
    # SEC: SSTI
    return render_template_string(f'<h1>Hello {name}</h1>')
'''

    print("### Scanning vulnerable demo code...\n")

    # Write demo code to temp file
    demo_file = "/tmp/demo_vulnerable.py"
    with open(demo_file, 'w') as f:
        f.write(demo_code)

    # Scan
    findings = agent.scan_file(demo_file)

    print(f"Found **{len(findings)}** security issues:\n")

    for i, finding in enumerate(findings, 1):
        severity_icon = {
            "critical": "🔴",
            "high": "🟠",
            "medium": "🟡",
            "low": "🟢"
        }.get(finding.severity, "⚪")

        print(f"{i}. {severity_icon} **{finding.title}**")
        print(f"   Severity: {finding.severity.upper()}")
        print(f"   Line: {finding.line_number}")
        print(f"   OWASP: {finding.owasp_category}")
        print(f"   Fix: {finding.recommendation}\n")

    # Clean up
    os.remove(demo_file)

    # Show STRIDE model
    print("\n### STRIDE Threat Model Example\n")
    model = agent.create_stride_model(
        app_name="E-Commerce API",
        description="REST API for online shopping",
        assets=["User Data", "Payment Info", "Product Catalog"],
        entry_points=["/api/auth", "/api/products", "/api/orders"]
    )

    print(f"**Application:** {model.name}")
    print(f"**Assets:** {', '.join(model.assets)}")
    print(f"**Entry Points:** {', '.join(model.entry_points)}\n")

    print("| STRIDE Category | Threats | Mitigations |")
    print("|-----------------|---------|-------------|")
    for category in STRIDECategory:
        threats = model.threats.get(category.value, [])
        mitigations = model.mitigations.get(category.value, [])
        print(f"| {category.value} | {len(threats)} | {len(mitigations)} |")

    print("\n### Demo Complete!")


def cmd_scan(agent: PythonWebSecurityAgent, target: str):
    """Scan a file or directory."""
    print(f"\n## Scanning: {target}\n")

    if os.path.isfile(target):
        findings = agent.scan_file(target)
        print(f"Found {len(findings)} issues in {target}\n")
        for f in findings:
            print(f"- [{f.severity.upper()}] {f.title} (line {f.line_number})")
    elif os.path.isdir(target):
        result = agent.scan_directory(target)
        report = agent.generate_report(result)
        print(report)
    else:
        print(f"Error: {target} not found")


def cmd_checklist(agent: PythonWebSecurityAgent, category: Optional[str] = None):
    """Display security checklist."""
    print("\n## Python Web Security Checklist\n")

    items = agent.get_checklist(category)

    current_category = None
    for item in items:
        if item.category != current_category:
            current_category = item.category
            print(f"\n### {current_category}\n")

        severity_icon = {
            "critical": "🔴",
            "high": "🟠",
            "medium": "🟡",
            "low": "🟢"
        }.get(item.severity, "⚪")

        print(f"- [ ] {severity_icon} **{item.id}: {item.title}**")
        print(f"      {item.description}")
        print(f"      OWASP: {item.owasp_mapping}")


def cmd_headers(agent: PythonWebSecurityAgent, framework: str = "django"):
    """Show security headers configuration."""
    print("\n## Security Headers Configuration\n")

    headers = agent.get_security_headers()

    print("### Recommended Headers\n")
    print("| Header | Value |")
    print("|--------|-------|")
    for name, value in headers.items():
        print(f"| {name} | `{value[:50]}...` |")

    print(f"\n### {framework.title()} Middleware\n")
    print("```python")
    print(agent.generate_headers_middleware(framework))
    print("```")


def cmd_cicd(agent: PythonWebSecurityAgent, platform: str):
    """Generate CI/CD security template."""
    print(f"\n## CI/CD Security Template ({platform})\n")

    template = agent.get_cicd_template(platform)
    if template:
        print("```yaml")
        print(template)
        print("```")
    else:
        print(f"Unknown platform: {platform}")
        print("Supported: github, gitlab, jenkins")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Python Web Application Security Expert",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --demo                    Run demonstration
  %(prog)s --scan ./src              Scan directory
  %(prog)s --scan app.py             Scan single file
  %(prog)s --checklist               Show security checklist
  %(prog)s --checklist --category Authentication
  %(prog)s --headers                 Show security headers
  %(prog)s --headers --framework flask
  %(prog)s --cicd github             Generate CI/CD template
        """
    )

    parser.add_argument("--demo", action="store_true",
                        help="Run demonstration")
    parser.add_argument("--scan", metavar="TARGET",
                        help="Scan file or directory")
    parser.add_argument("--checklist", action="store_true",
                        help="Show security checklist")
    parser.add_argument("--category", metavar="CAT",
                        help="Filter checklist by category")
    parser.add_argument("--headers", action="store_true",
                        help="Show security headers configuration")
    parser.add_argument("--framework", default="django",
                        help="Framework for headers middleware (django, flask, fastapi)")
    parser.add_argument("--cicd", metavar="PLATFORM",
                        help="Generate CI/CD template (github, gitlab, jenkins)")
    parser.add_argument("--report", metavar="RESULTS",
                        help="Generate report from scan results JSON")
    parser.add_argument("--target-framework", metavar="FRAMEWORK",
                        choices=["django", "flask", "fastapi", "generic"],
                        default="generic",
                        help="Target framework for scanning (django, flask, fastapi, generic)")
    parser.add_argument("--patterns", action="store_true",
                        help="Show loaded vulnerability patterns")

    args = parser.parse_args()

    print_banner()

    # Create agent with specified framework
    framework_map = {
        "django": Framework.DJANGO,
        "flask": Framework.FLASK,
        "fastapi": Framework.FASTAPI,
        "generic": Framework.GENERIC
    }
    framework = framework_map.get(args.target_framework, Framework.GENERIC)
    agent = PythonWebSecurityAgent(framework=framework)

    if args.demo:
        cmd_demo(agent)
    elif args.scan:
        cmd_scan(agent, args.scan)
    elif args.checklist:
        cmd_checklist(agent, args.category)
    elif args.headers:
        cmd_headers(agent, args.framework)
    elif args.cicd:
        cmd_cicd(agent, args.cicd)
    elif args.report:
        with open(args.report) as f:
            data = json.load(f)
        result = ScanResult(**data)
        print(agent.generate_report(result))
    elif args.patterns:
        print(f"\n## Loaded Patterns ({len(agent.patterns)} total)\n")
        print(f"**Framework:** {agent.framework.value}\n")

        # Group by vulnerability type
        by_type = {}
        for p in agent.patterns:
            vtype = p.vulnerability_type
            if vtype not in by_type:
                by_type[vtype] = []
            by_type[vtype].append(p)

        for vtype, patterns in sorted(by_type.items()):
            print(f"### {vtype} ({len(patterns)} patterns)")
            for p in patterns:
                severity_icon = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}.get(p.severity, "⚪")
                print(f"- {severity_icon} {p.name}")
            print()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
