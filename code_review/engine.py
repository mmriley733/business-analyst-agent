"""
Code Review Engine
Owner: Dev (Coder Agent)

AI-powered code review that checks for patterns, security issues,
and suggests improvements before human review.
"""

import ast
import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set
import threading


class FindingSeverity(Enum):
    """Severity levels for findings."""
    CRITICAL = "critical"   # Must fix before merge
    HIGH = "high"           # Should fix before merge
    MEDIUM = "medium"       # Consider fixing
    LOW = "low"             # Nice to have
    INFO = "info"           # Informational only


class FindingCategory(Enum):
    """Categories of review findings."""
    SECURITY = "security"
    PERFORMANCE = "performance"
    MAINTAINABILITY = "maintainability"
    BEST_PRACTICE = "best_practice"
    BUG_RISK = "bug_risk"
    CODE_STYLE = "code_style"
    DOCUMENTATION = "documentation"
    TESTING = "testing"
    COMPLEXITY = "complexity"
    DUPLICATION = "duplication"


@dataclass
class ReviewFinding:
    """A single finding from code review."""
    id: str
    title: str
    description: str
    category: FindingCategory
    severity: FindingSeverity
    file_path: str
    line_number: Optional[int] = None
    end_line: Optional[int] = None
    code_snippet: str = ""
    suggestion: str = ""
    confidence: float = 1.0  # 0.0 - 1.0
    auto_fixable: bool = False
    fix_code: str = ""
    references: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "category": self.category.value,
            "severity": self.severity.value,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "end_line": self.end_line,
            "code_snippet": self.code_snippet[:200] if self.code_snippet else "",
            "suggestion": self.suggestion,
            "confidence": self.confidence,
            "auto_fixable": self.auto_fixable,
        }


@dataclass
class ReviewResult:
    """Result of a code review."""
    files_reviewed: List[str]
    findings: List[ReviewFinding]
    metrics: Dict[str, Any]
    summary: str
    reviewed_at: datetime = field(default_factory=datetime.now)
    duration_seconds: float = 0.0

    @property
    def critical_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == FindingSeverity.CRITICAL)

    @property
    def high_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == FindingSeverity.HIGH)

    @property
    def passed(self) -> bool:
        """Review passes if no critical or high severity findings."""
        return self.critical_count == 0 and self.high_count == 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "files_reviewed": len(self.files_reviewed),
            "total_findings": len(self.findings),
            "critical": self.critical_count,
            "high": self.high_count,
            "passed": self.passed,
            "metrics": self.metrics,
            "summary": self.summary,
            "reviewed_at": self.reviewed_at.isoformat(),
            "duration_seconds": round(self.duration_seconds, 2),
        }

    def to_markdown(self) -> str:
        """Generate markdown report."""
        lines = [
            "# Code Review Report",
            f"**Date:** {self.reviewed_at.strftime('%Y-%m-%d %H:%M')}",
            f"**Files Reviewed:** {len(self.files_reviewed)}",
            f"**Duration:** {self.duration_seconds:.1f}s",
            "",
            "## Summary",
            "",
            self.summary,
            "",
            f"**Result:** {'PASSED' if self.passed else 'FAILED'}",
            "",
            "## Findings by Severity",
            "",
            f"- Critical: {self.critical_count}",
            f"- High: {self.high_count}",
            f"- Medium: {sum(1 for f in self.findings if f.severity == FindingSeverity.MEDIUM)}",
            f"- Low: {sum(1 for f in self.findings if f.severity == FindingSeverity.LOW)}",
            f"- Info: {sum(1 for f in self.findings if f.severity == FindingSeverity.INFO)}",
            "",
        ]

        if self.findings:
            lines.extend([
                "## Detailed Findings",
                "",
            ])

            # Group by severity
            for severity in [FindingSeverity.CRITICAL, FindingSeverity.HIGH,
                           FindingSeverity.MEDIUM, FindingSeverity.LOW]:
                findings = [f for f in self.findings if f.severity == severity]
                if findings:
                    lines.append(f"### {severity.value.upper()}")
                    lines.append("")
                    for finding in findings:
                        lines.append(f"#### {finding.title}")
                        lines.append(f"- **File:** {finding.file_path}:{finding.line_number or '?'}")
                        lines.append(f"- **Category:** {finding.category.value}")
                        lines.append(f"- **Confidence:** {finding.confidence * 100:.0f}%")
                        lines.append("")
                        lines.append(finding.description)
                        if finding.suggestion:
                            lines.append("")
                            lines.append(f"**Suggestion:** {finding.suggestion}")
                        if finding.code_snippet:
                            lines.append("")
                            lines.append("```python")
                            lines.append(finding.code_snippet[:500])
                            lines.append("```")
                        lines.append("")

        return "\n".join(lines)


class PatternDetector:
    """Detects code patterns and anti-patterns."""

    def __init__(self):
        self._patterns: List[Dict[str, Any]] = []
        self._register_default_patterns()

    def _register_default_patterns(self):
        """Register default detection patterns."""

        # Security patterns
        self._patterns.extend([
            {
                "id": "SEC001",
                "title": "Hardcoded password or secret",
                "pattern": r'(?i)(password|secret|api_key|token)\s*=\s*["\'][^"\']+["\']',
                "category": FindingCategory.SECURITY,
                "severity": FindingSeverity.CRITICAL,
                "description": "Hardcoded credentials detected. Use environment variables or secrets management.",
                "suggestion": "Move secrets to environment variables or a secrets manager.",
            },
            {
                "id": "SEC002",
                "title": "SQL injection risk",
                "pattern": r'execute\s*\(\s*["\'].*%s.*["\'].*%',
                "category": FindingCategory.SECURITY,
                "severity": FindingSeverity.HIGH,
                "description": "Potential SQL injection vulnerability using string formatting.",
                "suggestion": "Use parameterized queries instead of string formatting.",
            },
            {
                "id": "SEC003",
                "title": "Unsafe eval usage",
                "pattern": r'\beval\s*\(',
                "category": FindingCategory.SECURITY,
                "severity": FindingSeverity.HIGH,
                "description": "eval() can execute arbitrary code and is a security risk.",
                "suggestion": "Use ast.literal_eval() for parsing or avoid eval entirely.",
            },
            {
                "id": "SEC004",
                "title": "Unsafe pickle usage",
                "pattern": r'pickle\.loads?\(',
                "category": FindingCategory.SECURITY,
                "severity": FindingSeverity.MEDIUM,
                "description": "pickle can execute arbitrary code during deserialization.",
                "suggestion": "Use safer alternatives like JSON for data serialization.",
            },
        ])

        # Performance patterns
        self._patterns.extend([
            {
                "id": "PERF001",
                "title": "Inefficient list concatenation in loop",
                "pattern": r'for\s+\w+\s+in\s+.*:\s*\n\s*\w+\s*\+=\s*\[',
                "category": FindingCategory.PERFORMANCE,
                "severity": FindingSeverity.MEDIUM,
                "description": "List concatenation in loop is O(n^2). Use list.append() or list comprehension.",
                "suggestion": "Use list.append() or list comprehension instead.",
            },
            {
                "id": "PERF002",
                "title": "Repeated function call in loop",
                "pattern": r'for\s+\w+\s+in\s+range\(len\(\w+\)\)',
                "category": FindingCategory.PERFORMANCE,
                "severity": FindingSeverity.LOW,
                "description": "Using range(len()) is less Pythonic and slightly slower.",
                "suggestion": "Use 'for item in iterable' or 'for i, item in enumerate(iterable)'.",
            },
        ])

        # Best practice patterns
        self._patterns.extend([
            {
                "id": "BP001",
                "title": "Bare except clause",
                "pattern": r'except\s*:',
                "category": FindingCategory.BEST_PRACTICE,
                "severity": FindingSeverity.MEDIUM,
                "description": "Bare except catches all exceptions including SystemExit and KeyboardInterrupt.",
                "suggestion": "Use 'except Exception:' or catch specific exceptions.",
            },
            {
                "id": "BP002",
                "title": "Mutable default argument",
                "pattern": r'def\s+\w+\s*\([^)]*=\s*(\[\]|\{\})\s*[,)]',
                "category": FindingCategory.BUG_RISK,
                "severity": FindingSeverity.HIGH,
                "description": "Mutable default arguments are shared between function calls.",
                "suggestion": "Use None as default and create the mutable object inside the function.",
            },
            {
                "id": "BP003",
                "title": "Star import",
                "pattern": r'from\s+\w+\s+import\s+\*',
                "category": FindingCategory.BEST_PRACTICE,
                "severity": FindingSeverity.LOW,
                "description": "Star imports pollute namespace and make code harder to understand.",
                "suggestion": "Import specific names or use qualified imports.",
            },
            {
                "id": "BP004",
                "title": "TODO or FIXME comment",
                "pattern": r'#\s*(TODO|FIXME|XXX|HACK)',
                "category": FindingCategory.MAINTAINABILITY,
                "severity": FindingSeverity.INFO,
                "description": "TODO/FIXME comment found. Consider addressing before merge.",
                "suggestion": "Address the TODO or create a ticket to track it.",
            },
        ])

        # Complexity patterns
        self._patterns.extend([
            {
                "id": "CX001",
                "title": "Deeply nested code",
                "pattern": r'^\s{16,}',  # 4+ levels of indentation
                "category": FindingCategory.COMPLEXITY,
                "severity": FindingSeverity.MEDIUM,
                "description": "Deeply nested code is hard to read and maintain.",
                "suggestion": "Consider extracting logic into separate functions or using early returns.",
            },
        ])

    def detect(self, code: str, file_path: str) -> List[ReviewFinding]:
        """Detect patterns in code."""
        findings = []

        for pattern_def in self._patterns:
            matches = list(re.finditer(pattern_def["pattern"], code, re.MULTILINE))

            for match in matches:
                # Find line number
                line_number = code[:match.start()].count('\n') + 1

                # Get code snippet (the matching line and surrounding context)
                lines = code.split('\n')
                start_line = max(0, line_number - 2)
                end_line = min(len(lines), line_number + 2)
                snippet = '\n'.join(lines[start_line:end_line])

                findings.append(ReviewFinding(
                    id=f"{pattern_def['id']}-{len(findings)}",
                    title=pattern_def["title"],
                    description=pattern_def["description"],
                    category=pattern_def["category"],
                    severity=pattern_def["severity"],
                    file_path=file_path,
                    line_number=line_number,
                    code_snippet=snippet,
                    suggestion=pattern_def.get("suggestion", ""),
                    confidence=0.9,
                ))

        return findings


class CodeAnalyzer:
    """Analyzes Python code using AST for deeper insights."""

    def __init__(self):
        self._finding_count = 0

    def _next_id(self, prefix: str) -> str:
        self._finding_count += 1
        return f"{prefix}-{self._finding_count}"

    def analyze(self, code: str, file_path: str) -> List[ReviewFinding]:
        """Analyze code using AST."""
        findings = []

        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            findings.append(ReviewFinding(
                id=self._next_id("SYN"),
                title="Syntax error",
                description=f"Code has syntax error: {e.msg}",
                category=FindingCategory.BUG_RISK,
                severity=FindingSeverity.CRITICAL,
                file_path=file_path,
                line_number=e.lineno,
                confidence=1.0,
            ))
            return findings

        # Analyze the AST
        findings.extend(self._check_function_complexity(tree, file_path))
        findings.extend(self._check_class_design(tree, file_path))
        findings.extend(self._check_imports(tree, file_path))
        findings.extend(self._check_exception_handling(tree, file_path))

        return findings

    def _check_function_complexity(self, tree: ast.AST, file_path: str) -> List[ReviewFinding]:
        """Check function complexity metrics."""
        findings = []

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                # Check function length
                lines = node.end_lineno - node.lineno if hasattr(node, 'end_lineno') else 0
                if lines > 50:
                    findings.append(ReviewFinding(
                        id=self._next_id("CX"),
                        title="Long function",
                        description=f"Function '{node.name}' is {lines} lines. Consider breaking it up.",
                        category=FindingCategory.COMPLEXITY,
                        severity=FindingSeverity.MEDIUM if lines < 100 else FindingSeverity.HIGH,
                        file_path=file_path,
                        line_number=node.lineno,
                        suggestion="Break into smaller, focused functions.",
                        confidence=0.95,
                    ))

                # Check number of parameters
                args = node.args
                param_count = len(args.args) + len(args.kwonlyargs)
                if param_count > 5:
                    findings.append(ReviewFinding(
                        id=self._next_id("CX"),
                        title="Too many parameters",
                        description=f"Function '{node.name}' has {param_count} parameters.",
                        category=FindingCategory.COMPLEXITY,
                        severity=FindingSeverity.LOW if param_count < 8 else FindingSeverity.MEDIUM,
                        file_path=file_path,
                        line_number=node.lineno,
                        suggestion="Consider using a configuration object or dataclass.",
                        confidence=0.9,
                    ))

                # Check cyclomatic complexity (simplified)
                complexity = self._calculate_complexity(node)
                if complexity > 10:
                    findings.append(ReviewFinding(
                        id=self._next_id("CX"),
                        title="High cyclomatic complexity",
                        description=f"Function '{node.name}' has complexity of {complexity}.",
                        category=FindingCategory.COMPLEXITY,
                        severity=FindingSeverity.MEDIUM if complexity < 15 else FindingSeverity.HIGH,
                        file_path=file_path,
                        line_number=node.lineno,
                        suggestion="Simplify logic or extract complex conditions.",
                        confidence=0.85,
                    ))

        return findings

    def _calculate_complexity(self, node: ast.AST) -> int:
        """Calculate cyclomatic complexity of a function."""
        complexity = 1  # Base complexity

        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.While, ast.For, ast.AsyncFor)):
                complexity += 1
            elif isinstance(child, ast.ExceptHandler):
                complexity += 1
            elif isinstance(child, (ast.And, ast.Or)):
                complexity += 1
            elif isinstance(child, ast.comprehension):
                complexity += 1
                if child.ifs:
                    complexity += len(child.ifs)

        return complexity

    def _check_class_design(self, tree: ast.AST, file_path: str) -> List[ReviewFinding]:
        """Check class design issues."""
        findings = []

        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                # Check for too many methods
                methods = [n for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
                if len(methods) > 20:
                    findings.append(ReviewFinding(
                        id=self._next_id("DS"),
                        title="Class has too many methods",
                        description=f"Class '{node.name}' has {len(methods)} methods.",
                        category=FindingCategory.MAINTAINABILITY,
                        severity=FindingSeverity.MEDIUM,
                        file_path=file_path,
                        line_number=node.lineno,
                        suggestion="Consider splitting into smaller, focused classes.",
                        confidence=0.85,
                    ))

                # Check for missing __init__
                has_init = any(
                    isinstance(n, ast.FunctionDef) and n.name == '__init__'
                    for n in node.body
                )
                # Only flag if class has instance methods that might use self
                if not has_init and methods:
                    instance_methods = [m for m in methods if m.args.args and m.args.args[0].arg == 'self']
                    if instance_methods:
                        findings.append(ReviewFinding(
                            id=self._next_id("DS"),
                            title="Class missing __init__",
                            description=f"Class '{node.name}' has no __init__ method.",
                            category=FindingCategory.BEST_PRACTICE,
                            severity=FindingSeverity.INFO,
                            file_path=file_path,
                            line_number=node.lineno,
                            suggestion="Consider adding __init__ for explicit initialization.",
                            confidence=0.7,
                        ))

        return findings

    def _check_imports(self, tree: ast.AST, file_path: str) -> List[ReviewFinding]:
        """Check import issues."""
        findings = []
        imports = []

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append((alias.name, node.lineno))
            elif isinstance(node, ast.ImportFrom):
                imports.append((f"{node.module}.{node.names[0].name}" if node.module else node.names[0].name, node.lineno))

        # Check for too many imports
        if len(imports) > 30:
            findings.append(ReviewFinding(
                id=self._next_id("IMP"),
                title="Too many imports",
                description=f"File has {len(imports)} imports. Consider if all are needed.",
                category=FindingCategory.MAINTAINABILITY,
                severity=FindingSeverity.LOW,
                file_path=file_path,
                line_number=1,
                suggestion="Review and remove unused imports.",
                confidence=0.75,
            ))

        return findings

    def _check_exception_handling(self, tree: ast.AST, file_path: str) -> List[ReviewFinding]:
        """Check exception handling patterns."""
        findings = []

        for node in ast.walk(tree):
            if isinstance(node, ast.Try):
                # Check for empty except handlers
                for handler in node.handlers:
                    if isinstance(handler.body[0], ast.Pass):
                        findings.append(ReviewFinding(
                            id=self._next_id("EXC"),
                            title="Silent exception swallowing",
                            description="Exception is caught but silently ignored with pass.",
                            category=FindingCategory.BUG_RISK,
                            severity=FindingSeverity.MEDIUM,
                            file_path=file_path,
                            line_number=handler.lineno,
                            suggestion="At minimum, log the exception. Consider re-raising.",
                            confidence=0.95,
                        ))

        return findings


class CodeReviewEngine:
    """
    Main code review engine that orchestrates analyzers.

    Usage:
        engine = CodeReviewEngine()
        result = engine.review_file("path/to/file.py")
        print(result.to_markdown())
    """

    def __init__(self):
        self._pattern_detector = PatternDetector()
        self._code_analyzer = CodeAnalyzer()
        self._custom_analyzers: List[Callable[[str, str], List[ReviewFinding]]] = []
        self._lock = threading.RLock()

    def add_analyzer(self, analyzer: Callable[[str, str], List[ReviewFinding]]):
        """Add a custom analyzer function."""
        with self._lock:
            self._custom_analyzers.append(analyzer)

    def review_file(self, file_path: str) -> ReviewResult:
        """
        Review a single file.

        Args:
            file_path: Path to the file to review

        Returns:
            ReviewResult with findings
        """
        import time
        start_time = time.time()

        path = Path(file_path)
        if not path.exists():
            return ReviewResult(
                files_reviewed=[file_path],
                findings=[ReviewFinding(
                    id="ERR-001",
                    title="File not found",
                    description=f"File does not exist: {file_path}",
                    category=FindingCategory.BUG_RISK,
                    severity=FindingSeverity.CRITICAL,
                    file_path=file_path,
                )],
                metrics={},
                summary="Review failed: file not found",
            )

        try:
            code = path.read_text()
        except Exception as e:
            return ReviewResult(
                files_reviewed=[file_path],
                findings=[ReviewFinding(
                    id="ERR-002",
                    title="File read error",
                    description=f"Could not read file: {str(e)}",
                    category=FindingCategory.BUG_RISK,
                    severity=FindingSeverity.CRITICAL,
                    file_path=file_path,
                )],
                metrics={},
                summary="Review failed: could not read file",
            )

        findings = []

        # Run pattern detection
        findings.extend(self._pattern_detector.detect(code, file_path))

        # Run AST analysis for Python files
        if path.suffix == '.py':
            findings.extend(self._code_analyzer.analyze(code, file_path))

        # Run custom analyzers
        for analyzer in self._custom_analyzers:
            try:
                findings.extend(analyzer(code, file_path))
            except Exception:
                pass  # Don't let custom analyzer errors break review

        duration = time.time() - start_time

        # Calculate metrics
        lines = len(code.split('\n'))
        metrics = {
            "lines_of_code": lines,
            "findings_per_100_lines": round(len(findings) / lines * 100, 2) if lines > 0 else 0,
        }

        # Generate summary
        summary = self._generate_summary(findings, file_path)

        return ReviewResult(
            files_reviewed=[file_path],
            findings=findings,
            metrics=metrics,
            summary=summary,
            duration_seconds=duration,
        )

    def review_files(self, file_paths: List[str]) -> ReviewResult:
        """Review multiple files."""
        import time
        start_time = time.time()

        all_findings = []
        total_lines = 0

        for file_path in file_paths:
            result = self.review_file(file_path)
            all_findings.extend(result.findings)
            total_lines += result.metrics.get("lines_of_code", 0)

        duration = time.time() - start_time

        metrics = {
            "lines_of_code": total_lines,
            "files_reviewed": len(file_paths),
            "findings_per_100_lines": round(len(all_findings) / total_lines * 100, 2) if total_lines > 0 else 0,
        }

        summary = self._generate_summary(all_findings, f"{len(file_paths)} files")

        return ReviewResult(
            files_reviewed=file_paths,
            findings=all_findings,
            metrics=metrics,
            summary=summary,
            duration_seconds=duration,
        )

    def review_diff(self, diff_text: str, base_path: str = "") -> ReviewResult:
        """
        Review a git diff.

        Args:
            diff_text: The git diff content
            base_path: Base path for relative file paths

        Returns:
            ReviewResult for changed code
        """
        # Parse diff to extract changed files and lines
        # Simplified implementation - in production would parse diff properly
        findings = []

        # Check for common issues in diffs
        if "password" in diff_text.lower() or "secret" in diff_text.lower():
            findings.append(ReviewFinding(
                id="DIFF-SEC001",
                title="Potential secret in diff",
                description="Diff may contain sensitive information.",
                category=FindingCategory.SECURITY,
                severity=FindingSeverity.HIGH,
                file_path="diff",
                suggestion="Review carefully for hardcoded credentials.",
                confidence=0.7,
            ))

        return ReviewResult(
            files_reviewed=["diff"],
            findings=findings,
            metrics={"diff_lines": len(diff_text.split('\n'))},
            summary=f"Reviewed diff with {len(findings)} findings",
        )

    def _generate_summary(self, findings: List[ReviewFinding], target: str) -> str:
        """Generate review summary."""
        critical = sum(1 for f in findings if f.severity == FindingSeverity.CRITICAL)
        high = sum(1 for f in findings if f.severity == FindingSeverity.HIGH)
        medium = sum(1 for f in findings if f.severity == FindingSeverity.MEDIUM)

        if critical > 0:
            return f"Review of {target}: {critical} critical issues found. Must fix before merge."
        elif high > 0:
            return f"Review of {target}: {high} high-severity issues found. Should address before merge."
        elif medium > 0:
            return f"Review of {target}: {medium} medium-severity issues found. Consider addressing."
        elif findings:
            return f"Review of {target}: {len(findings)} minor issues found. Code is generally good."
        else:
            return f"Review of {target}: No issues found. Code looks good!"


# Global instance
code_review_engine = CodeReviewEngine()
