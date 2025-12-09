"""
Community Plugin System
Owner: Dev (Coder Agent)

Enable community-contributed plugins with sandboxing, review,
moderation, and distribution capabilities.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set
import hashlib
import uuid


class PluginType(Enum):
    """Types of community plugins."""
    WORKFLOW_STEP = "workflow_step"
    DATA_CONNECTOR = "data_connector"
    NOTIFICATION = "notification"
    FORMATTER = "formatter"
    VALIDATOR = "validator"
    TRANSFORMER = "transformer"
    INTEGRATION = "integration"
    UI_COMPONENT = "ui_component"
    THEME = "theme"
    OTHER = "other"


class PluginStatus(Enum):
    """Plugin lifecycle status."""
    DRAFT = "draft"
    SUBMITTED = "submitted"
    IN_REVIEW = "in_review"
    APPROVED = "approved"
    PUBLISHED = "published"
    REJECTED = "rejected"
    SUSPENDED = "suspended"
    DEPRECATED = "deprecated"


class ReviewStatus(Enum):
    """Status of plugin review."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    APPROVED = "approved"
    CHANGES_REQUESTED = "changes_requested"
    REJECTED = "rejected"


class SecurityScanResult(Enum):
    """Results of security scanning."""
    PASSED = "passed"
    WARNING = "warning"
    FAILED = "failed"
    PENDING = "pending"


@dataclass
class PluginDependency:
    """A plugin dependency."""
    name: str = ""
    version_requirement: str = "*"
    optional: bool = False


@dataclass
class SecurityScan:
    """Security scan results for a plugin."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    scanned_at: datetime = field(default_factory=datetime.now)
    result: SecurityScanResult = SecurityScanResult.PENDING
    vulnerabilities: List[Dict[str, Any]] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    code_quality_score: float = 0.0
    sandbox_compatible: bool = True
    permissions_required: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "scanned_at": self.scanned_at.isoformat(),
            "result": self.result.value,
            "vulnerability_count": len(self.vulnerabilities),
            "warning_count": len(self.warnings),
            "code_quality_score": self.code_quality_score,
            "sandbox_compatible": self.sandbox_compatible,
        }


@dataclass
class PluginReview:
    """A moderation review of a plugin."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    reviewer_id: str = ""
    reviewer_name: str = ""
    status: ReviewStatus = ReviewStatus.PENDING
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    comments: str = ""
    checklist: Dict[str, bool] = field(default_factory=dict)
    rejection_reason: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "reviewer_name": self.reviewer_name,
            "status": self.status.value,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "comments": self.comments,
        }


@dataclass
class CommunityReview:
    """A community review/rating of a plugin."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    user_name: str = ""
    rating: int = 5
    title: str = ""
    content: str = ""
    helpful_votes: int = 0
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class PluginVersion:
    """A version of a plugin."""
    version: str = ""
    source_code_hash: str = ""
    release_notes: str = ""
    min_platform_version: str = "1.0.0"
    dependencies: List[PluginDependency] = field(default_factory=list)
    security_scan: Optional[SecurityScan] = None
    review: Optional[PluginReview] = None
    published_at: Optional[datetime] = None
    downloads: int = 0


@dataclass
class Plugin:
    """A community plugin."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    display_name: str = ""
    description: str = ""
    long_description: str = ""
    plugin_type: PluginType = PluginType.OTHER
    tags: List[str] = field(default_factory=list)

    # Author info
    author_id: str = ""
    author_name: str = ""
    author_email: str = ""

    # Status
    status: PluginStatus = PluginStatus.DRAFT
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    # Versions
    versions: List[PluginVersion] = field(default_factory=list)
    current_version: str = ""

    # Metrics
    total_downloads: int = 0
    weekly_downloads: int = 0
    active_installs: int = 0
    rating_count: int = 0
    average_rating: float = 0.0

    # Community reviews
    community_reviews: List[CommunityReview] = field(default_factory=list)

    # Media
    icon_url: str = ""
    screenshots: List[str] = field(default_factory=list)
    documentation_url: str = ""
    repository_url: str = ""

    def add_version(self, version: PluginVersion) -> None:
        """Add a new version."""
        self.versions.append(version)
        self.current_version = version.version
        self.updated_at = datetime.now()

    def add_community_review(self, review: CommunityReview) -> None:
        """Add a community review."""
        self.community_reviews.append(review)
        self.rating_count = len(self.community_reviews)
        total = sum(r.rating for r in self.community_reviews)
        self.average_rating = total / self.rating_count

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "display_name": self.display_name,
            "description": self.description,
            "plugin_type": self.plugin_type.value,
            "tags": self.tags,
            "author_name": self.author_name,
            "status": self.status.value,
            "current_version": self.current_version,
            "total_downloads": self.total_downloads,
            "average_rating": self.average_rating,
            "rating_count": self.rating_count,
        }


class PluginSandbox:
    """Sandboxed execution environment for plugins."""

    def __init__(self):
        self._allowed_modules: Set[str] = {
            "json", "re", "datetime", "collections",
            "itertools", "functools", "typing", "dataclasses",
        }
        self._blocked_modules: Set[str] = {
            "os", "sys", "subprocess", "socket", "shutil",
            "importlib", "ctypes", "pickle", "marshal",
        }
        self._resource_limits = {
            "max_memory_mb": 256,
            "max_cpu_seconds": 10,
            "max_file_size_mb": 10,
            "network_access": False,
        }

    def is_module_allowed(self, module_name: str) -> bool:
        """Check if a module is allowed in the sandbox."""
        if module_name in self._blocked_modules:
            return False
        base_module = module_name.split(".")[0]
        return base_module in self._allowed_modules

    def execute(self, plugin_code: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute plugin code in sandbox (simulated)."""
        # In production, this would use a real sandbox
        return {
            "success": True,
            "result": None,
            "execution_time_ms": 50,
            "memory_used_mb": 12,
        }

    def validate_code(self, code: str) -> Dict[str, Any]:
        """Validate plugin code for sandbox compatibility."""
        issues = []
        warnings = []

        # Check for blocked imports
        for blocked in self._blocked_modules:
            if f"import {blocked}" in code or f"from {blocked}" in code:
                issues.append(f"Blocked module import: {blocked}")

        # Check for dangerous patterns
        dangerous_patterns = [
            ("exec(", "Use of exec() is not allowed"),
            ("eval(", "Use of eval() is not allowed"),
            ("__import__", "Dynamic imports are not allowed"),
            ("open(", "File operations require explicit permission"),
        ]

        for pattern, message in dangerous_patterns:
            if pattern in code:
                issues.append(message)

        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "warnings": warnings,
        }


class SecurityScanner:
    """Scans plugins for security vulnerabilities."""

    def __init__(self):
        self._vulnerability_patterns = [
            (r"subprocess\.", "Command injection risk"),
            (r"os\.system", "Command injection risk"),
            (r"pickle\.loads", "Deserialization vulnerability"),
            (r"yaml\.load\([^,]+\)", "Unsafe YAML loading"),
            (r"sql.*\+.*input", "Potential SQL injection"),
        ]

    def scan(self, plugin: Plugin, version: PluginVersion) -> SecurityScan:
        """Perform security scan on a plugin version."""
        scan = SecurityScan(
            result=SecurityScanResult.PASSED,
            code_quality_score=85.0,
            sandbox_compatible=True,
        )

        # Simulate vulnerability detection
        # In production, this would analyze actual code

        # Check dependencies
        for dep in version.dependencies:
            if not dep.version_requirement or dep.version_requirement == "*":
                scan.warnings.append(
                    f"Unpinned dependency: {dep.name}"
                )

        if scan.vulnerabilities:
            scan.result = SecurityScanResult.FAILED
        elif scan.warnings:
            scan.result = SecurityScanResult.WARNING

        return scan


class ModerationQueue:
    """Queue for plugin moderation."""

    def __init__(self):
        self._queue: List[str] = []  # Plugin IDs
        self._reviewers: Dict[str, str] = {}  # plugin_id -> reviewer_id

    def submit(self, plugin_id: str) -> int:
        """Submit a plugin for review."""
        if plugin_id not in self._queue:
            self._queue.append(plugin_id)
        return self._queue.index(plugin_id) + 1

    def assign_reviewer(self, plugin_id: str, reviewer_id: str) -> bool:
        """Assign a reviewer to a plugin."""
        if plugin_id not in self._queue:
            return False
        self._reviewers[plugin_id] = reviewer_id
        return True

    def get_queue_position(self, plugin_id: str) -> int:
        """Get position in the queue."""
        try:
            return self._queue.index(plugin_id) + 1
        except ValueError:
            return -1

    def get_pending(self) -> List[str]:
        """Get all pending plugins."""
        return [pid for pid in self._queue if pid not in self._reviewers]


class PluginDocGenerator:
    """Generates documentation for plugins."""

    def generate(self, plugin: Plugin) -> str:
        """Generate documentation for a plugin."""
        lines = [
            f"# {plugin.display_name}",
            "",
            f"**Type:** {plugin.plugin_type.value}",
            f"**Version:** {plugin.current_version}",
            f"**Author:** {plugin.author_name}",
            "",
            "## Description",
            "",
            plugin.description,
            "",
        ]

        if plugin.long_description:
            lines.extend([
                "## Details",
                "",
                plugin.long_description,
                "",
            ])

        if plugin.tags:
            lines.extend([
                "## Tags",
                "",
                ", ".join(f"`{tag}`" for tag in plugin.tags),
                "",
            ])

        # Add version history
        if plugin.versions:
            lines.extend([
                "## Version History",
                "",
            ])
            for version in reversed(plugin.versions[-5:]):
                lines.append(f"- **{version.version}**: {version.release_notes}")
            lines.append("")

        return "\n".join(lines)


class CommunityPluginEngine:
    """
    Main engine for community plugin management.

    Features:
    - Plugin submission and review workflow
    - Security scanning and sandboxing
    - Community moderation
    - Documentation generation
    - Analytics and popularity tracking
    """

    def __init__(self):
        self._plugins: Dict[str, Plugin] = {}
        self._by_type: Dict[PluginType, Set[str]] = {
            pt: set() for pt in PluginType
        }
        self.sandbox = PluginSandbox()
        self.scanner = SecurityScanner()
        self.moderation = ModerationQueue()
        self.doc_generator = PluginDocGenerator()
        self._initialize_sample_plugins()

    def _initialize_sample_plugins(self):
        """Initialize with sample plugins."""
        samples = [
            Plugin(
                name="slack-notifier",
                display_name="Slack Notifier",
                description="Send notifications to Slack channels",
                plugin_type=PluginType.NOTIFICATION,
                tags=["slack", "notifications", "messaging"],
                author_name="Community",
                status=PluginStatus.PUBLISHED,
                total_downloads=1250,
                average_rating=4.6,
                rating_count=45,
            ),
            Plugin(
                name="json-transformer",
                display_name="JSON Transformer",
                description="Transform and manipulate JSON data",
                plugin_type=PluginType.TRANSFORMER,
                tags=["json", "data", "transformation"],
                author_name="Community",
                status=PluginStatus.PUBLISHED,
                total_downloads=890,
                average_rating=4.4,
                rating_count=32,
            ),
            Plugin(
                name="csv-connector",
                display_name="CSV Data Connector",
                description="Import and export CSV files",
                plugin_type=PluginType.DATA_CONNECTOR,
                tags=["csv", "data", "import", "export"],
                author_name="Community",
                status=PluginStatus.PUBLISHED,
                total_downloads=2100,
                average_rating=4.7,
                rating_count=78,
            ),
        ]

        for plugin in samples:
            plugin.add_version(PluginVersion(
                version="1.0.0",
                release_notes="Initial release",
            ))
            self._plugins[plugin.id] = plugin
            self._by_type[plugin.plugin_type].add(plugin.id)

    def submit_plugin(
        self,
        name: str,
        display_name: str,
        description: str,
        plugin_type: PluginType,
        author_id: str,
        author_name: str,
        source_code: str,
        version: str = "1.0.0",
        tags: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Submit a new plugin for review."""
        # Validate code for sandbox
        validation = self.sandbox.validate_code(source_code)
        if not validation["valid"]:
            return {
                "success": False,
                "error": "Code validation failed",
                "issues": validation["issues"],
            }

        # Create plugin
        plugin = Plugin(
            name=name,
            display_name=display_name,
            description=description,
            plugin_type=plugin_type,
            tags=tags or [],
            author_id=author_id,
            author_name=author_name,
            status=PluginStatus.SUBMITTED,
        )

        # Create version
        plugin_version = PluginVersion(
            version=version,
            source_code_hash=hashlib.sha256(source_code.encode()).hexdigest(),
            release_notes="Initial submission",
        )

        # Run security scan
        plugin_version.security_scan = self.scanner.scan(plugin, plugin_version)

        plugin.add_version(plugin_version)

        # Add to registry
        self._plugins[plugin.id] = plugin
        self._by_type[plugin_type].add(plugin.id)

        # Add to moderation queue
        queue_position = self.moderation.submit(plugin.id)

        return {
            "success": True,
            "plugin_id": plugin.id,
            "queue_position": queue_position,
            "security_scan": plugin_version.security_scan.to_dict(),
        }

    def approve_plugin(self, plugin_id: str, reviewer_id: str, comments: str = "") -> bool:
        """Approve a plugin for publication."""
        plugin = self._plugins.get(plugin_id)
        if not plugin or plugin.status != PluginStatus.SUBMITTED:
            return False

        # Update review
        if plugin.versions:
            plugin.versions[-1].review = PluginReview(
                reviewer_id=reviewer_id,
                status=ReviewStatus.APPROVED,
                completed_at=datetime.now(),
                comments=comments,
            )
            plugin.versions[-1].published_at = datetime.now()

        plugin.status = PluginStatus.PUBLISHED
        plugin.updated_at = datetime.now()

        return True

    def reject_plugin(self, plugin_id: str, reviewer_id: str, reason: str) -> bool:
        """Reject a plugin."""
        plugin = self._plugins.get(plugin_id)
        if not plugin or plugin.status != PluginStatus.SUBMITTED:
            return False

        if plugin.versions:
            plugin.versions[-1].review = PluginReview(
                reviewer_id=reviewer_id,
                status=ReviewStatus.REJECTED,
                completed_at=datetime.now(),
                rejection_reason=reason,
            )

        plugin.status = PluginStatus.REJECTED

        return True

    def search_plugins(
        self,
        query: str = "",
        plugin_type: Optional[PluginType] = None,
        tags: Optional[List[str]] = None,
        min_rating: float = 0.0,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Search for plugins."""
        results = []

        for plugin in self._plugins.values():
            if plugin.status != PluginStatus.PUBLISHED:
                continue

            if plugin_type and plugin.plugin_type != plugin_type:
                continue

            if tags and not any(t in plugin.tags for t in tags):
                continue

            if plugin.average_rating < min_rating:
                continue

            if query:
                query_lower = query.lower()
                if not any([
                    query_lower in plugin.name.lower(),
                    query_lower in plugin.display_name.lower(),
                    query_lower in plugin.description.lower(),
                ]):
                    continue

            results.append(plugin)

        results.sort(key=lambda x: x.total_downloads, reverse=True)
        return [p.to_dict() for p in results[:limit]]

    def get_plugin(self, plugin_id: str) -> Optional[Dict[str, Any]]:
        """Get plugin details."""
        plugin = self._plugins.get(plugin_id)
        return plugin.to_dict() if plugin else None

    def get_plugin_stats(self) -> Dict[str, Any]:
        """Get community plugin statistics."""
        published = [p for p in self._plugins.values() if p.status == PluginStatus.PUBLISHED]

        return {
            "total_plugins": len(published),
            "total_downloads": sum(p.total_downloads for p in published),
            "by_type": {
                pt.value: len([p for p in published if p.plugin_type == pt])
                for pt in PluginType
            },
            "pending_review": len(self.moderation.get_pending()),
            "top_plugins": sorted(
                [p.to_dict() for p in published],
                key=lambda x: x["total_downloads"],
                reverse=True
            )[:5],
        }


# Global instance
community_plugin_engine = CommunityPluginEngine()
