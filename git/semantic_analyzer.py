"""
Semantic Git Analysis Engine
Owner: Gideon (Git Expert Agent)

AI-powered commit analysis with conventional commit validation,
automated changelog generation, and release notes automation.
"""

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple


class CommitType(Enum):
    """Conventional commit types."""
    FEAT = "feat"           # New feature
    FIX = "fix"             # Bug fix
    DOCS = "docs"           # Documentation
    STYLE = "style"         # Formatting, no code change
    REFACTOR = "refactor"   # Code change, no new feature or fix
    PERF = "perf"           # Performance improvement
    TEST = "test"           # Adding tests
    BUILD = "build"         # Build system changes
    CI = "ci"               # CI/CD changes
    CHORE = "chore"         # Maintenance
    REVERT = "revert"       # Revert previous commit
    WIP = "wip"             # Work in progress
    UNKNOWN = "unknown"     # Cannot determine type


class CommitScope(Enum):
    """Common commit scopes."""
    API = "api"
    UI = "ui"
    DB = "db"
    AUTH = "auth"
    CORE = "core"
    DEPS = "deps"
    CONFIG = "config"
    TESTS = "tests"
    DOCS = "docs"
    CUSTOM = "custom"


class SeverityLevel(Enum):
    """Severity levels for issues."""
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass
class CommitIntent:
    """Detected intent of a commit."""
    commit_type: CommitType
    scope: Optional[str] = None
    is_breaking: bool = False
    confidence: float = 0.0
    keywords: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.commit_type.value,
            "scope": self.scope,
            "is_breaking": self.is_breaking,
            "confidence": f"{self.confidence:.0%}",
        }


@dataclass
class CommitValidation:
    """Validation result for a commit message."""
    is_valid: bool
    issues: List[Tuple[SeverityLevel, str]] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)
    improved_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_valid": self.is_valid,
            "issues": [
                {"severity": s.value, "message": m}
                for s, m in self.issues
            ],
            "suggestions": self.suggestions,
            "improved_message": self.improved_message,
        }


@dataclass
class FileChange:
    """A file change in a commit."""
    path: str
    change_type: str  # added, modified, deleted, renamed
    additions: int = 0
    deletions: int = 0
    old_path: Optional[str] = None  # For renames

    def to_dict(self) -> Dict[str, Any]:
        return {
            "path": self.path,
            "change_type": self.change_type,
            "additions": self.additions,
            "deletions": self.deletions,
        }


@dataclass
class CommitAnalysis:
    """Complete analysis of a commit."""
    sha: str
    message: str
    author: str
    timestamp: datetime
    intent: CommitIntent
    validation: CommitValidation
    files: List[FileChange] = field(default_factory=list)
    complexity_score: float = 0.0
    impact_areas: List[str] = field(default_factory=list)
    related_issues: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "sha": self.sha[:8],
            "message": self.message.split("\n")[0][:80],
            "author": self.author,
            "timestamp": self.timestamp.isoformat(),
            "intent": self.intent.to_dict(),
            "validation": self.validation.to_dict(),
            "complexity_score": f"{self.complexity_score:.1f}",
            "impact_areas": self.impact_areas,
        }


@dataclass
class ChangelogEntry:
    """An entry in the changelog."""
    commit_type: CommitType
    scope: Optional[str]
    description: str
    sha: str
    is_breaking: bool = False
    related_issues: List[str] = field(default_factory=list)

    def to_markdown(self) -> str:
        """Convert to markdown format."""
        scope_str = f"**{self.scope}:** " if self.scope else ""
        breaking = "**BREAKING CHANGE:** " if self.is_breaking else ""
        issues = f" ({', '.join(self.related_issues)})" if self.related_issues else ""

        return f"- {breaking}{scope_str}{self.description}{issues} ({self.sha[:8]})"


@dataclass
class ReleaseNotes:
    """Generated release notes."""
    version: str
    date: str
    summary: str
    breaking_changes: List[ChangelogEntry] = field(default_factory=list)
    features: List[ChangelogEntry] = field(default_factory=list)
    fixes: List[ChangelogEntry] = field(default_factory=list)
    other_changes: List[ChangelogEntry] = field(default_factory=list)
    contributors: List[str] = field(default_factory=list)

    def to_markdown(self) -> str:
        """Generate markdown release notes."""
        lines = [
            f"# Release {self.version}",
            f"*{self.date}*",
            "",
            self.summary,
            "",
        ]

        if self.breaking_changes:
            lines.extend([
                "## Breaking Changes",
                "",
            ])
            for entry in self.breaking_changes:
                lines.append(entry.to_markdown())
            lines.append("")

        if self.features:
            lines.extend([
                "## Features",
                "",
            ])
            for entry in self.features:
                lines.append(entry.to_markdown())
            lines.append("")

        if self.fixes:
            lines.extend([
                "## Bug Fixes",
                "",
            ])
            for entry in self.fixes:
                lines.append(entry.to_markdown())
            lines.append("")

        if self.other_changes:
            lines.extend([
                "## Other Changes",
                "",
            ])
            for entry in self.other_changes:
                lines.append(entry.to_markdown())
            lines.append("")

        if self.contributors:
            lines.extend([
                "## Contributors",
                "",
            ])
            for contributor in self.contributors:
                lines.append(f"- {contributor}")
            lines.append("")

        return "\n".join(lines)


class IntentDetector:
    """
    NLP-based commit intent detection.
    """

    def __init__(self):
        # Keywords for each commit type
        self._type_keywords = {
            CommitType.FEAT: [
                "add", "added", "adding", "implement", "implemented",
                "create", "created", "new", "feature", "introduce",
                "support", "enable"
            ],
            CommitType.FIX: [
                "fix", "fixed", "fixing", "bug", "issue", "resolve",
                "resolved", "patch", "correct", "repair", "solve"
            ],
            CommitType.DOCS: [
                "doc", "docs", "document", "documentation", "readme",
                "comment", "comments", "typo", "spelling"
            ],
            CommitType.STYLE: [
                "style", "format", "formatting", "lint", "linting",
                "whitespace", "indent", "indentation", "prettier"
            ],
            CommitType.REFACTOR: [
                "refactor", "refactoring", "restructure", "reorganize",
                "cleanup", "clean up", "simplify", "extract", "rename"
            ],
            CommitType.PERF: [
                "perf", "performance", "optimize", "optimized", "optimization",
                "speed", "faster", "improve", "cache", "caching"
            ],
            CommitType.TEST: [
                "test", "tests", "testing", "spec", "specs", "coverage",
                "unit test", "e2e", "integration test"
            ],
            CommitType.BUILD: [
                "build", "webpack", "rollup", "vite", "bundle", "compile",
                "npm", "yarn", "package"
            ],
            CommitType.CI: [
                "ci", "cd", "pipeline", "workflow", "github action",
                "jenkins", "travis", "circle"
            ],
            CommitType.CHORE: [
                "chore", "update", "upgrade", "bump", "dependency",
                "dependencies", "maintain", "maintenance"
            ],
            CommitType.REVERT: [
                "revert", "reverted", "reverting", "rollback", "undo"
            ],
        }

        # Breaking change indicators
        self._breaking_indicators = [
            "breaking", "break", "incompatible", "migration required",
            "major change", "removed", "deprecated and removed"
        ]

        # Issue reference patterns
        self._issue_patterns = [
            r"#(\d+)",
            r"(?:fixes|closes|resolves)\s+#(\d+)",
            r"(?:JIRA|ISSUE)-(\d+)",
        ]

    def detect(self, message: str, files: Optional[List[FileChange]] = None) -> CommitIntent:
        """Detect commit intent from message and files."""
        message_lower = message.lower()

        # Check for conventional commit format first
        conventional = self._parse_conventional(message)
        if conventional:
            return conventional

        # NLP-based detection
        detected_type = CommitType.UNKNOWN
        max_confidence = 0.0
        found_keywords = []

        for commit_type, keywords in self._type_keywords.items():
            matches = [kw for kw in keywords if kw in message_lower]
            if matches:
                confidence = len(matches) / len(keywords)
                if confidence > max_confidence:
                    max_confidence = confidence
                    detected_type = commit_type
                    found_keywords = matches

        # Boost confidence based on file patterns
        if files:
            file_type = self._infer_from_files(files)
            if file_type and detected_type == CommitType.UNKNOWN:
                detected_type = file_type
                max_confidence = 0.6

        # Check for breaking changes
        is_breaking = any(
            indicator in message_lower
            for indicator in self._breaking_indicators
        )

        # Extract scope from file paths
        scope = self._infer_scope(files) if files else None

        return CommitIntent(
            commit_type=detected_type,
            scope=scope,
            is_breaking=is_breaking,
            confidence=min(max_confidence + 0.3, 0.95),  # Base confidence boost
            keywords=found_keywords,
        )

    def _parse_conventional(self, message: str) -> Optional[CommitIntent]:
        """Parse conventional commit format."""
        # Pattern: type(scope)!: description
        pattern = r"^(\w+)(?:\(([^)]+)\))?(!)?\s*:\s*(.+)"
        match = re.match(pattern, message, re.IGNORECASE)

        if not match:
            return None

        type_str, scope, breaking, _ = match.groups()
        type_str = type_str.lower()

        # Map to CommitType
        type_map = {t.value: t for t in CommitType}
        commit_type = type_map.get(type_str, CommitType.UNKNOWN)

        return CommitIntent(
            commit_type=commit_type,
            scope=scope,
            is_breaking=breaking == "!",
            confidence=0.95,
        )

    def _infer_from_files(self, files: List[FileChange]) -> Optional[CommitType]:
        """Infer commit type from changed files."""
        paths = [f.path.lower() for f in files]

        if all("test" in p or "spec" in p for p in paths):
            return CommitType.TEST
        if all("doc" in p or "readme" in p for p in paths):
            return CommitType.DOCS
        if all(".md" in p for p in paths):
            return CommitType.DOCS
        if any("package.json" in p or "requirements.txt" in p for p in paths):
            return CommitType.CHORE

        return None

    def _infer_scope(self, files: List[FileChange]) -> Optional[str]:
        """Infer scope from file paths."""
        if not files:
            return None

        # Find common directory
        paths = [Path(f.path) for f in files]

        if len(paths) == 1:
            # Single file - use parent directory
            return paths[0].parent.name if paths[0].parent.name != "." else None

        # Find common prefix
        common_parts = []
        for parts in zip(*[p.parts for p in paths]):
            if len(set(parts)) == 1:
                common_parts.append(parts[0])
            else:
                break

        if common_parts:
            return common_parts[-1] if common_parts[-1] != "." else None

        return None


class ConventionalCommitValidator:
    """
    Validates commit messages against conventional commit standard.
    """

    def __init__(self):
        self._valid_types = [t.value for t in CommitType if t != CommitType.UNKNOWN]
        self._max_subject_length = 72
        self._max_body_line_length = 100

    def validate(self, message: str) -> CommitValidation:
        """Validate a commit message."""
        issues = []
        suggestions = []

        lines = message.split("\n")
        subject = lines[0]

        # Check subject line
        subject_issues = self._validate_subject(subject)
        issues.extend(subject_issues)

        # Check body if present
        if len(lines) > 1:
            body_issues = self._validate_body(lines[1:])
            issues.extend(body_issues)

        # Generate suggestions
        if issues:
            suggestions = self._generate_suggestions(issues)

        # Generate improved message
        improved = None
        if any(severity == SeverityLevel.ERROR for severity, _ in issues):
            improved = self._improve_message(message)

        is_valid = not any(severity == SeverityLevel.ERROR for severity, _ in issues)

        return CommitValidation(
            is_valid=is_valid,
            issues=issues,
            suggestions=suggestions,
            improved_message=improved,
        )

    def _validate_subject(self, subject: str) -> List[Tuple[SeverityLevel, str]]:
        """Validate subject line."""
        issues = []

        if not subject:
            issues.append((SeverityLevel.ERROR, "Subject line is empty"))
            return issues

        # Check for conventional commit format
        pattern = r"^(\w+)(?:\([^)]+\))?(!)?\s*:\s*(.+)"
        match = re.match(pattern, subject, re.IGNORECASE)

        if not match:
            issues.append((
                SeverityLevel.ERROR,
                "Subject does not follow conventional commit format: type(scope): description"
            ))
        else:
            type_str = match.group(1).lower()
            if type_str not in self._valid_types:
                issues.append((
                    SeverityLevel.WARNING,
                    f"Unknown commit type '{type_str}'. Valid types: {', '.join(self._valid_types)}"
                ))

        # Check length
        if len(subject) > self._max_subject_length:
            issues.append((
                SeverityLevel.WARNING,
                f"Subject line exceeds {self._max_subject_length} characters ({len(subject)})"
            ))

        # Check capitalization of description
        if match:
            description = match.group(3)
            if description and description[0].isupper():
                issues.append((
                    SeverityLevel.INFO,
                    "Description should start with lowercase letter"
                ))

        # Check for period at end
        if subject.endswith("."):
            issues.append((
                SeverityLevel.INFO,
                "Subject line should not end with a period"
            ))

        return issues

    def _validate_body(self, body_lines: List[str]) -> List[Tuple[SeverityLevel, str]]:
        """Validate commit body."""
        issues = []

        # Check for blank line after subject
        if body_lines and body_lines[0].strip():
            issues.append((
                SeverityLevel.WARNING,
                "Add blank line between subject and body"
            ))

        # Check line lengths
        for i, line in enumerate(body_lines, start=2):
            if len(line) > self._max_body_line_length:
                issues.append((
                    SeverityLevel.INFO,
                    f"Line {i} exceeds {self._max_body_line_length} characters"
                ))

        return issues

    def _generate_suggestions(
        self,
        issues: List[Tuple[SeverityLevel, str]],
    ) -> List[str]:
        """Generate suggestions based on issues."""
        suggestions = []

        for severity, message in issues:
            if "conventional commit format" in message:
                suggestions.append(
                    "Use format: type(scope): description\n"
                    "Example: feat(auth): add OAuth2 support"
                )
            if "Unknown commit type" in message:
                suggestions.append(
                    "Common types: feat, fix, docs, style, refactor, perf, test, build, ci, chore"
                )
            if "exceeds" in message and "Subject" in message:
                suggestions.append(
                    "Keep subject concise. Move details to the commit body."
                )

        return list(set(suggestions))

    def _improve_message(self, message: str) -> str:
        """Attempt to improve a commit message."""
        lines = message.split("\n")
        subject = lines[0]

        # Try to detect intent and reformat
        detector = IntentDetector()
        intent = detector.detect(message)

        if intent.commit_type != CommitType.UNKNOWN:
            # Extract description from subject
            description = subject

            # Remove common prefixes
            for prefix in ["added", "fixed", "updated", "implemented"]:
                if description.lower().startswith(prefix):
                    description = description[len(prefix):].strip()

            # Format as conventional commit
            scope_str = f"({intent.scope})" if intent.scope else ""
            breaking_str = "!" if intent.is_breaking else ""
            improved_subject = f"{intent.commit_type.value}{scope_str}{breaking_str}: {description.lower()}"

            improved_lines = [improved_subject]
            if len(lines) > 1:
                improved_lines.append("")  # Blank line
                improved_lines.extend(lines[1:])

            return "\n".join(improved_lines)

        return message


class ChangelogGenerator:
    """
    Generates changelogs from commit history.
    """

    def __init__(self):
        self._type_sections = {
            CommitType.FEAT: "Features",
            CommitType.FIX: "Bug Fixes",
            CommitType.PERF: "Performance Improvements",
            CommitType.REFACTOR: "Code Refactoring",
            CommitType.DOCS: "Documentation",
            CommitType.STYLE: "Styles",
            CommitType.TEST: "Tests",
            CommitType.BUILD: "Build System",
            CommitType.CI: "Continuous Integration",
            CommitType.CHORE: "Chores",
            CommitType.REVERT: "Reverts",
        }

    def generate(
        self,
        analyses: List[CommitAnalysis],
        version: str,
        previous_version: Optional[str] = None,
    ) -> str:
        """Generate changelog from commit analyses."""
        # Group commits by type
        grouped: Dict[CommitType, List[ChangelogEntry]] = {}
        breaking_changes = []

        for analysis in analyses:
            entry = ChangelogEntry(
                commit_type=analysis.intent.commit_type,
                scope=analysis.intent.scope,
                description=self._extract_description(analysis.message),
                sha=analysis.sha,
                is_breaking=analysis.intent.is_breaking,
                related_issues=analysis.related_issues,
            )

            if entry.is_breaking:
                breaking_changes.append(entry)

            if analysis.intent.commit_type not in grouped:
                grouped[analysis.intent.commit_type] = []
            grouped[analysis.intent.commit_type].append(entry)

        # Generate markdown
        lines = [
            f"# Changelog",
            "",
            f"## [{version}] - {datetime.now().strftime('%Y-%m-%d')}",
            "",
        ]

        if previous_version:
            lines.append(f"*Changes since {previous_version}*")
            lines.append("")

        # Breaking changes first
        if breaking_changes:
            lines.extend([
                "### BREAKING CHANGES",
                "",
            ])
            for entry in breaking_changes:
                lines.append(entry.to_markdown())
            lines.append("")

        # Other sections
        for commit_type in [CommitType.FEAT, CommitType.FIX, CommitType.PERF,
                           CommitType.REFACTOR, CommitType.DOCS]:
            if commit_type in grouped:
                section_name = self._type_sections.get(commit_type, "Other")
                lines.extend([
                    f"### {section_name}",
                    "",
                ])
                for entry in grouped[commit_type]:
                    if not entry.is_breaking:  # Already shown above
                        lines.append(entry.to_markdown())
                lines.append("")

        return "\n".join(lines)

    def _extract_description(self, message: str) -> str:
        """Extract description from commit message."""
        subject = message.split("\n")[0]

        # Parse conventional commit
        pattern = r"^(?:\w+)(?:\([^)]+\))?!?\s*:\s*(.+)"
        match = re.match(pattern, subject)

        if match:
            return match.group(1)

        return subject


class ReleaseNotesGenerator:
    """
    Generates release notes from commits.
    """

    def __init__(self):
        self._changelog_gen = ChangelogGenerator()

    def generate(
        self,
        analyses: List[CommitAnalysis],
        version: str,
        summary: str = "",
    ) -> ReleaseNotes:
        """Generate release notes."""
        breaking = []
        features = []
        fixes = []
        other = []
        contributors = set()

        for analysis in analyses:
            entry = ChangelogEntry(
                commit_type=analysis.intent.commit_type,
                scope=analysis.intent.scope,
                description=self._extract_description(analysis.message),
                sha=analysis.sha,
                is_breaking=analysis.intent.is_breaking,
                related_issues=analysis.related_issues,
            )

            contributors.add(analysis.author)

            if entry.is_breaking:
                breaking.append(entry)
            elif analysis.intent.commit_type == CommitType.FEAT:
                features.append(entry)
            elif analysis.intent.commit_type == CommitType.FIX:
                fixes.append(entry)
            else:
                other.append(entry)

        # Generate summary if not provided
        if not summary:
            summary = self._generate_summary(len(features), len(fixes), len(breaking))

        return ReleaseNotes(
            version=version,
            date=datetime.now().strftime("%Y-%m-%d"),
            summary=summary,
            breaking_changes=breaking,
            features=features,
            fixes=fixes,
            other_changes=other,
            contributors=sorted(contributors),
        )

    def _extract_description(self, message: str) -> str:
        """Extract description from commit message."""
        subject = message.split("\n")[0]
        pattern = r"^(?:\w+)(?:\([^)]+\))?!?\s*:\s*(.+)"
        match = re.match(pattern, subject)
        return match.group(1) if match else subject

    def _generate_summary(
        self,
        features: int,
        fixes: int,
        breaking: int,
    ) -> str:
        """Generate release summary."""
        parts = []

        if breaking:
            parts.append(f"{breaking} breaking change{'s' if breaking > 1 else ''}")
        if features:
            parts.append(f"{features} new feature{'s' if features > 1 else ''}")
        if fixes:
            parts.append(f"{fixes} bug fix{'es' if fixes > 1 else ''}")

        if not parts:
            return "Maintenance release with various improvements."

        return f"This release includes {', '.join(parts)}."


class BranchNamingEnforcer:
    """
    Enforces branch naming conventions.
    """

    def __init__(self):
        self._patterns = {
            "feature": r"^feature/[a-z0-9-]+$",
            "bugfix": r"^(bug)?fix/[a-z0-9-]+$",
            "hotfix": r"^hotfix/[a-z0-9-]+$",
            "release": r"^release/v?\d+\.\d+\.\d+$",
            "chore": r"^chore/[a-z0-9-]+$",
        }

    def validate(self, branch_name: str) -> Tuple[bool, List[str]]:
        """Validate a branch name."""
        issues = []

        # Check for valid pattern
        is_valid = False
        for pattern_name, pattern in self._patterns.items():
            if re.match(pattern, branch_name):
                is_valid = True
                break

        if not is_valid:
            issues.append(
                f"Branch name '{branch_name}' does not follow naming convention. "
                f"Use: feature/*, fix/*, hotfix/*, release/*, chore/*"
            )

        # Check for uppercase
        if branch_name != branch_name.lower():
            issues.append("Branch names should be lowercase")

        # Check for spaces
        if " " in branch_name:
            issues.append("Branch names should not contain spaces")

        return len(issues) == 0, issues

    def suggest_name(self, description: str, branch_type: str = "feature") -> str:
        """Suggest a branch name based on description."""
        # Normalize description
        normalized = description.lower()
        normalized = re.sub(r"[^a-z0-9\s-]", "", normalized)
        normalized = re.sub(r"\s+", "-", normalized)
        normalized = normalized[:50]  # Limit length

        return f"{branch_type}/{normalized}"


class SemanticCommitAnalyzer:
    """
    Main semantic commit analysis engine.
    """

    def __init__(self, storage_path: str = "./git_analysis"):
        self._storage_path = Path(storage_path)
        self._storage_path.mkdir(parents=True, exist_ok=True)

        self._intent_detector = IntentDetector()
        self._validator = ConventionalCommitValidator()
        self._changelog_gen = ChangelogGenerator()
        self._release_notes_gen = ReleaseNotesGenerator()
        self._branch_enforcer = BranchNamingEnforcer()

        self._analyses: Dict[str, CommitAnalysis] = {}

    def analyze_commit(
        self,
        sha: str,
        message: str,
        author: str,
        files: Optional[List[FileChange]] = None,
        timestamp: Optional[datetime] = None,
    ) -> CommitAnalysis:
        """Analyze a single commit."""
        # Detect intent
        intent = self._intent_detector.detect(message, files)

        # Validate message
        validation = self._validator.validate(message)

        # Calculate complexity
        complexity = self._calculate_complexity(files or [])

        # Detect impact areas
        impact_areas = self._detect_impact_areas(files or [])

        # Extract related issues
        related_issues = self._extract_issues(message)

        analysis = CommitAnalysis(
            sha=sha,
            message=message,
            author=author,
            timestamp=timestamp or datetime.now(),
            intent=intent,
            validation=validation,
            files=files or [],
            complexity_score=complexity,
            impact_areas=impact_areas,
            related_issues=related_issues,
        )

        self._analyses[sha] = analysis
        return analysis

    def _calculate_complexity(self, files: List[FileChange]) -> float:
        """Calculate commit complexity score."""
        if not files:
            return 1.0

        total_changes = sum(f.additions + f.deletions for f in files)
        file_count = len(files)

        # Base complexity on changes and files
        complexity = (total_changes / 100) + (file_count / 5)

        return min(complexity, 10.0)

    def _detect_impact_areas(self, files: List[FileChange]) -> List[str]:
        """Detect areas impacted by the commit."""
        areas = set()

        for file in files:
            path_lower = file.path.lower()

            if "api" in path_lower or "routes" in path_lower:
                areas.add("API")
            if "ui" in path_lower or "component" in path_lower:
                areas.add("UI")
            if "db" in path_lower or "model" in path_lower or "migration" in path_lower:
                areas.add("Database")
            if "auth" in path_lower or "security" in path_lower:
                areas.add("Security")
            if "test" in path_lower or "spec" in path_lower:
                areas.add("Tests")
            if "config" in path_lower or ".env" in path_lower:
                areas.add("Configuration")
            if "doc" in path_lower or "readme" in path_lower:
                areas.add("Documentation")

        return list(areas)

    def _extract_issues(self, message: str) -> List[str]:
        """Extract issue references from commit message."""
        issues = []

        patterns = [
            r"#(\d+)",
            r"(?:fixes|closes|resolves)\s+#(\d+)",
        ]

        for pattern in patterns:
            matches = re.findall(pattern, message, re.IGNORECASE)
            issues.extend([f"#{m}" for m in matches])

        return list(set(issues))

    def improve_message(self, message: str) -> str:
        """Improve a commit message."""
        validation = self._validator.validate(message)
        return validation.improved_message or message

    def validate_message(self, message: str) -> CommitValidation:
        """Validate a commit message."""
        return self._validator.validate(message)

    def generate_changelog(
        self,
        version: str,
        previous_version: Optional[str] = None,
    ) -> str:
        """Generate changelog from analyzed commits."""
        analyses = list(self._analyses.values())
        return self._changelog_gen.generate(analyses, version, previous_version)

    def generate_release_notes(
        self,
        version: str,
        summary: str = "",
    ) -> ReleaseNotes:
        """Generate release notes."""
        analyses = list(self._analyses.values())
        return self._release_notes_gen.generate(analyses, version, summary)

    def validate_branch_name(self, branch_name: str) -> Tuple[bool, List[str]]:
        """Validate a branch name."""
        return self._branch_enforcer.validate(branch_name)

    def suggest_branch_name(self, description: str, branch_type: str = "feature") -> str:
        """Suggest a branch name."""
        return self._branch_enforcer.suggest_name(description, branch_type)

    def get_commit_summary(self) -> Dict[str, Any]:
        """Get summary of analyzed commits."""
        analyses = list(self._analyses.values())

        by_type = {}
        for t in CommitType:
            by_type[t.value] = len([a for a in analyses if a.intent.commit_type == t])

        valid_count = len([a for a in analyses if a.validation.is_valid])
        breaking_count = len([a for a in analyses if a.intent.is_breaking])

        return {
            "total_commits": len(analyses),
            "by_type": by_type,
            "valid_messages": valid_count,
            "invalid_messages": len(analyses) - valid_count,
            "breaking_changes": breaking_count,
            "unique_authors": len(set(a.author for a in analyses)),
        }

    def clear_analyses(self):
        """Clear stored analyses."""
        self._analyses.clear()


# Global semantic analyzer instance
semantic_analyzer = SemanticCommitAnalyzer()
