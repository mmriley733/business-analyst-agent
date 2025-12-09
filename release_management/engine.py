"""
Automated Release Management Engine
Owner: Gideon (DevOps Agent)

Automated release orchestration with semantic versioning, changelog
generation, rollback capabilities, and deployment pipeline management.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Optional, Callable
import hashlib
import re
import json


class ReleaseType(Enum):
    """Types of releases."""
    MAJOR = "major"
    MINOR = "minor"
    PATCH = "patch"
    HOTFIX = "hotfix"
    PRERELEASE = "prerelease"


class ReleaseStatus(Enum):
    """Release status states."""
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    DEPLOYING = "deploying"
    DEPLOYED = "deployed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"
    CANCELLED = "cancelled"


class EnvironmentType(Enum):
    """Deployment environment types."""
    DEVELOPMENT = "development"
    STAGING = "staging"
    UAT = "uat"
    PRODUCTION = "production"
    DR = "disaster_recovery"


class StageStatus(Enum):
    """Pipeline stage status."""
    PENDING = "pending"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    WAITING_APPROVAL = "waiting_approval"


class GateType(Enum):
    """Release gate types."""
    MANUAL_APPROVAL = "manual_approval"
    AUTOMATED_TEST = "automated_test"
    SECURITY_SCAN = "security_scan"
    PERFORMANCE_CHECK = "performance_check"
    COMPLIANCE_CHECK = "compliance_check"
    CANARY_ANALYSIS = "canary_analysis"


@dataclass
class ChangelogEntry:
    """A single changelog entry."""
    entry_id: str
    category: str  # "feat", "fix", "docs", "refactor", "perf", "test", "chore"
    message: str
    commit_hash: Optional[str] = None
    author: Optional[str] = None
    issue_refs: list[str] = field(default_factory=list)
    breaking: bool = False

    @classmethod
    def from_commit(cls, commit: dict[str, Any]) -> 'ChangelogEntry':
        """Parse changelog entry from commit message."""
        message = commit.get('message', '')
        entry_id = commit.get('hash', '')[:8]

        # Parse conventional commit format
        pattern = r'^(?P<type>\w+)(?:\((?P<scope>[^)]+)\))?(?P<breaking>!)?: (?P<desc>.+)'
        match = re.match(pattern, message)

        if match:
            category = match.group('type')
            desc = match.group('desc')
            breaking = bool(match.group('breaking'))
        else:
            category = 'other'
            desc = message
            breaking = False

        # Extract issue references
        issue_refs = re.findall(r'#(\d+)', message)

        return cls(
            entry_id=entry_id,
            category=category,
            message=desc,
            commit_hash=commit.get('hash'),
            author=commit.get('author'),
            issue_refs=issue_refs,
            breaking=breaking
        )


@dataclass
class ReleaseGate:
    """Release gate that must pass before proceeding."""
    gate_id: str
    name: str
    gate_type: GateType
    required: bool = True
    passed: bool = False
    checked_at: Optional[datetime] = None
    details: dict[str, Any] = field(default_factory=dict)
    approver: Optional[str] = None

    def check(self, context: dict[str, Any]) -> bool:
        """Execute gate check."""
        self.checked_at = datetime.now()
        # Gate check logic would be implemented here
        return self.passed


@dataclass
class Environment:
    """Deployment environment."""
    env_id: str
    name: str
    env_type: EnvironmentType
    url: Optional[str] = None
    config: dict[str, Any] = field(default_factory=dict)
    current_version: Optional[str] = None
    last_deploy: Optional[datetime] = None
    health_check_url: Optional[str] = None

    def is_healthy(self) -> bool:
        """Check if environment is healthy."""
        # Would implement actual health check
        return True


@dataclass
class PipelineStage:
    """A stage in the deployment pipeline."""
    stage_id: str
    name: str
    order: int
    status: StageStatus = StageStatus.PENDING
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    logs: list[str] = field(default_factory=list)
    gates: list[ReleaseGate] = field(default_factory=list)
    actions: list[str] = field(default_factory=list)
    rollback_actions: list[str] = field(default_factory=list)

    def run(self, context: dict[str, Any]) -> bool:
        """Execute stage."""
        self.status = StageStatus.RUNNING
        self.started_at = datetime.now()
        self.logs.append(f"Starting stage: {self.name}")

        # Check gates
        for gate in self.gates:
            if not gate.check(context):
                if gate.required:
                    self.status = StageStatus.FAILED
                    self.logs.append(f"Gate failed: {gate.name}")
                    return False

        # Execute actions
        for action in self.actions:
            self.logs.append(f"Executing: {action}")

        self.status = StageStatus.PASSED
        self.completed_at = datetime.now()
        return True

    @property
    def duration(self) -> Optional[timedelta]:
        """Get stage duration."""
        if self.started_at and self.completed_at:
            return self.completed_at - self.started_at
        return None


@dataclass
class DeploymentPipeline:
    """Deployment pipeline definition."""
    pipeline_id: str
    name: str
    stages: list[PipelineStage] = field(default_factory=list)
    target_environment: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    config: dict[str, Any] = field(default_factory=dict)

    def add_stage(
        self,
        name: str,
        actions: list[str],
        gates: Optional[list[ReleaseGate]] = None
    ) -> PipelineStage:
        """Add a stage to the pipeline."""
        stage_id = hashlib.md5(f"{self.pipeline_id}_{name}".encode()).hexdigest()[:8]
        stage = PipelineStage(
            stage_id=stage_id,
            name=name,
            order=len(self.stages),
            actions=actions,
            gates=gates or []
        )
        self.stages.append(stage)
        return stage

    def get_current_stage(self) -> Optional[PipelineStage]:
        """Get current running or next pending stage."""
        for stage in self.stages:
            if stage.status in [StageStatus.PENDING, StageStatus.RUNNING]:
                return stage
        return None

    @property
    def status(self) -> StageStatus:
        """Get overall pipeline status."""
        if any(s.status == StageStatus.FAILED for s in self.stages):
            return StageStatus.FAILED
        if all(s.status == StageStatus.PASSED for s in self.stages):
            return StageStatus.PASSED
        if any(s.status == StageStatus.RUNNING for s in self.stages):
            return StageStatus.RUNNING
        return StageStatus.PENDING


@dataclass
class RollbackPlan:
    """Rollback plan for a release."""
    plan_id: str
    release_id: str
    previous_version: str
    steps: list[dict[str, Any]] = field(default_factory=list)
    estimated_duration: timedelta = field(default_factory=lambda: timedelta(minutes=15))
    tested: bool = False
    last_tested: Optional[datetime] = None

    def add_step(
        self,
        description: str,
        action: str,
        verify: Optional[str] = None
    ) -> None:
        """Add a rollback step."""
        self.steps.append({
            'order': len(self.steps) + 1,
            'description': description,
            'action': action,
            'verify': verify
        })


@dataclass
class Release:
    """A software release."""
    release_id: str
    version: str
    release_type: ReleaseType
    status: ReleaseStatus = ReleaseStatus.DRAFT
    created_at: datetime = field(default_factory=datetime.now)
    deployed_at: Optional[datetime] = None
    changelog: list[ChangelogEntry] = field(default_factory=list)
    artifacts: list[str] = field(default_factory=list)
    pipeline: Optional[DeploymentPipeline] = None
    rollback_plan: Optional[RollbackPlan] = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def add_changelog_entry(self, entry: ChangelogEntry) -> None:
        """Add a changelog entry."""
        self.changelog.append(entry)

    @property
    def has_breaking_changes(self) -> bool:
        """Check if release has breaking changes."""
        return any(e.breaking for e in self.changelog)

    def generate_changelog_markdown(self) -> str:
        """Generate changelog in markdown format."""
        lines = [
            f"## [{self.version}] - {self.created_at.strftime('%Y-%m-%d')}",
            ""
        ]

        # Group by category
        categories = {
            'feat': 'Features',
            'fix': 'Bug Fixes',
            'perf': 'Performance',
            'refactor': 'Refactoring',
            'docs': 'Documentation',
            'test': 'Tests',
            'chore': 'Maintenance',
            'other': 'Other'
        }

        by_category: dict[str, list[ChangelogEntry]] = {}
        for entry in self.changelog:
            cat = entry.category if entry.category in categories else 'other'
            if cat not in by_category:
                by_category[cat] = []
            by_category[cat].append(entry)

        # Breaking changes first
        breaking = [e for e in self.changelog if e.breaking]
        if breaking:
            lines.append("### ⚠️ Breaking Changes")
            lines.append("")
            for entry in breaking:
                lines.append(f"- {entry.message}")
            lines.append("")

        # Other categories
        for cat_key, cat_name in categories.items():
            entries = by_category.get(cat_key, [])
            entries = [e for e in entries if not e.breaking]
            if entries:
                lines.append(f"### {cat_name}")
                lines.append("")
                for entry in entries:
                    refs = " ".join(f"(#{r})" for r in entry.issue_refs)
                    lines.append(f"- {entry.message} {refs}".strip())
                lines.append("")

        return "\n".join(lines)


class VersionManager:
    """Manages semantic versioning."""

    def __init__(self, current_version: str = "0.0.0") -> None:
        self.current_version = current_version
        self.version_history: list[tuple[str, datetime]] = []

    def parse_version(self, version: str) -> tuple[int, int, int, str]:
        """Parse semantic version string."""
        # Handle prerelease tags
        prerelease = ""
        if "-" in version:
            version, prerelease = version.split("-", 1)

        # Remove v prefix if present
        version = version.lstrip("v")

        parts = version.split(".")
        major = int(parts[0]) if len(parts) > 0 else 0
        minor = int(parts[1]) if len(parts) > 1 else 0
        patch = int(parts[2]) if len(parts) > 2 else 0

        return major, minor, patch, prerelease

    def bump_version(
        self,
        bump_type: ReleaseType,
        prerelease_tag: Optional[str] = None
    ) -> str:
        """Bump version based on type."""
        major, minor, patch, _ = self.parse_version(self.current_version)

        if bump_type == ReleaseType.MAJOR:
            major += 1
            minor = 0
            patch = 0
        elif bump_type == ReleaseType.MINOR:
            minor += 1
            patch = 0
        elif bump_type in [ReleaseType.PATCH, ReleaseType.HOTFIX]:
            patch += 1
        elif bump_type == ReleaseType.PRERELEASE:
            if prerelease_tag:
                return f"{major}.{minor}.{patch}-{prerelease_tag}"
            else:
                patch += 1

        new_version = f"{major}.{minor}.{patch}"
        if prerelease_tag:
            new_version += f"-{prerelease_tag}"

        self.version_history.append((self.current_version, datetime.now()))
        self.current_version = new_version
        return new_version

    def calculate_bump_type(
        self,
        commits: list[dict[str, Any]]
    ) -> ReleaseType:
        """Calculate bump type from commits."""
        has_breaking = False
        has_feature = False

        for commit in commits:
            message = commit.get('message', '')

            # Check for breaking change
            if '!' in message.split(':')[0] or 'BREAKING CHANGE' in message:
                has_breaking = True

            # Check for feature
            if message.startswith('feat'):
                has_feature = True

        if has_breaking:
            return ReleaseType.MAJOR
        elif has_feature:
            return ReleaseType.MINOR
        else:
            return ReleaseType.PATCH

    def compare_versions(self, v1: str, v2: str) -> int:
        """Compare two versions. Returns -1, 0, or 1."""
        parts1 = self.parse_version(v1)[:3]
        parts2 = self.parse_version(v2)[:3]

        for p1, p2 in zip(parts1, parts2):
            if p1 < p2:
                return -1
            elif p1 > p2:
                return 1
        return 0


class ChangelogGenerator:
    """Generates changelogs from commits."""

    def __init__(self) -> None:
        self.templates: dict[str, str] = {}
        self.category_order = [
            'feat', 'fix', 'perf', 'refactor', 'docs', 'test', 'chore'
        ]

    def generate_from_commits(
        self,
        commits: list[dict[str, Any]],
        version: str
    ) -> tuple[list[ChangelogEntry], str]:
        """Generate changelog entries and markdown from commits."""
        entries = []

        for commit in commits:
            entry = ChangelogEntry.from_commit(commit)
            entries.append(entry)

        # Generate markdown
        release = Release(
            release_id="temp",
            version=version,
            release_type=ReleaseType.PATCH,
            changelog=entries
        )

        return entries, release.generate_changelog_markdown()

    def merge_changelogs(
        self,
        existing: str,
        new_content: str
    ) -> str:
        """Merge new changelog content with existing."""
        lines = existing.split("\n")

        # Find insertion point (after header)
        insert_idx = 0
        for i, line in enumerate(lines):
            if line.startswith("## "):
                insert_idx = i
                break

        if insert_idx == 0:
            # No existing version sections, add after any header content
            for i, line in enumerate(lines):
                if line.strip() == "" and i > 0:
                    insert_idx = i + 1
                    break

        # Insert new content
        new_lines = lines[:insert_idx] + [new_content, ""] + lines[insert_idx:]
        return "\n".join(new_lines)


class DeploymentOrchestrator:
    """Orchestrates deployments across environments."""

    def __init__(self) -> None:
        self.environments: dict[str, Environment] = {}
        self.active_deployments: dict[str, Release] = {}

    def register_environment(
        self,
        name: str,
        env_type: EnvironmentType,
        url: Optional[str] = None,
        config: Optional[dict[str, Any]] = None
    ) -> Environment:
        """Register a deployment environment."""
        env_id = hashlib.md5(name.encode()).hexdigest()[:8]

        env = Environment(
            env_id=env_id,
            name=name,
            env_type=env_type,
            url=url,
            config=config or {}
        )

        self.environments[env_id] = env
        return env

    def create_pipeline(
        self,
        name: str,
        target_env: str,
        stages: Optional[list[dict[str, Any]]] = None
    ) -> DeploymentPipeline:
        """Create a deployment pipeline."""
        pipeline_id = hashlib.md5(f"{name}_{datetime.now()}".encode()).hexdigest()[:8]

        pipeline = DeploymentPipeline(
            pipeline_id=pipeline_id,
            name=name,
            target_environment=target_env
        )

        if stages:
            for stage_def in stages:
                pipeline.add_stage(
                    name=stage_def.get('name', ''),
                    actions=stage_def.get('actions', []),
                    gates=stage_def.get('gates')
                )
        else:
            # Default stages
            pipeline.add_stage("Build", ["compile", "test", "package"])
            pipeline.add_stage("Deploy", ["upload_artifacts", "deploy"])
            pipeline.add_stage("Verify", ["health_check", "smoke_test"])

        return pipeline

    def deploy(
        self,
        release: Release,
        environment: Environment,
        dry_run: bool = False
    ) -> dict[str, Any]:
        """Deploy a release to an environment."""
        result = {
            'release': release.version,
            'environment': environment.name,
            'status': 'pending',
            'stages': [],
            'dry_run': dry_run
        }

        if not release.pipeline:
            release.pipeline = self.create_pipeline(
                f"deploy_{release.version}",
                environment.env_id
            )

        release.status = ReleaseStatus.DEPLOYING
        self.active_deployments[release.release_id] = release

        # Execute pipeline stages
        context = {
            'release': release,
            'environment': environment,
            'dry_run': dry_run
        }

        for stage in release.pipeline.stages:
            if dry_run:
                stage.status = StageStatus.SKIPPED
                stage.logs.append("Skipped (dry run)")
                result['stages'].append({
                    'name': stage.name,
                    'status': 'skipped'
                })
            else:
                success = stage.run(context)
                result['stages'].append({
                    'name': stage.name,
                    'status': stage.status.value,
                    'duration': str(stage.duration) if stage.duration else None
                })

                if not success:
                    release.status = ReleaseStatus.FAILED
                    result['status'] = 'failed'
                    return result

        # Update environment
        if not dry_run:
            environment.current_version = release.version
            environment.last_deploy = datetime.now()
            release.status = ReleaseStatus.DEPLOYED
            release.deployed_at = datetime.now()
            result['status'] = 'success'

        del self.active_deployments[release.release_id]
        return result

    def get_deployment_status(self, release_id: str) -> Optional[dict[str, Any]]:
        """Get status of an active deployment."""
        release = self.active_deployments.get(release_id)
        if not release:
            return None

        pipeline = release.pipeline
        current_stage = pipeline.get_current_stage() if pipeline else None

        return {
            'release_id': release_id,
            'version': release.version,
            'status': release.status.value,
            'current_stage': current_stage.name if current_stage else None,
            'pipeline_status': pipeline.status.value if pipeline else None
        }


class RollbackManager:
    """Manages rollback operations."""

    def __init__(self, orchestrator: DeploymentOrchestrator) -> None:
        self.orchestrator = orchestrator
        self.rollback_history: list[dict[str, Any]] = []

    def create_rollback_plan(
        self,
        release: Release,
        previous_version: str
    ) -> RollbackPlan:
        """Create a rollback plan for a release."""
        plan_id = hashlib.md5(
            f"rollback_{release.release_id}".encode()
        ).hexdigest()[:8]

        plan = RollbackPlan(
            plan_id=plan_id,
            release_id=release.release_id,
            previous_version=previous_version
        )

        # Add standard rollback steps
        plan.add_step(
            "Stop current deployment",
            "kubectl rollout pause deployment/app",
            "kubectl get deployment app -o jsonpath='{.status.conditions[0].status}'"
        )
        plan.add_step(
            "Rollback to previous version",
            f"kubectl rollout undo deployment/app --to-revision={previous_version}",
            "kubectl rollout status deployment/app"
        )
        plan.add_step(
            "Verify rollback",
            "curl -f http://app/health",
            "Response should return 200 OK"
        )
        plan.add_step(
            "Resume if needed",
            "kubectl rollout resume deployment/app",
            None
        )

        return plan

    def execute_rollback(
        self,
        release: Release,
        environment: Environment,
        reason: str
    ) -> dict[str, Any]:
        """Execute a rollback operation."""
        result = {
            'release': release.version,
            'environment': environment.name,
            'reason': reason,
            'status': 'pending',
            'steps': [],
            'started_at': datetime.now().isoformat()
        }

        if not release.rollback_plan:
            result['error'] = "No rollback plan available"
            result['status'] = 'failed'
            return result

        plan = release.rollback_plan

        # Execute rollback steps
        for step in plan.steps:
            step_result = {
                'order': step['order'],
                'description': step['description'],
                'status': 'success'  # Would execute and check
            }
            result['steps'].append(step_result)

        # Update state
        environment.current_version = plan.previous_version
        release.status = ReleaseStatus.ROLLED_BACK
        result['status'] = 'success'
        result['completed_at'] = datetime.now().isoformat()

        # Record in history
        self.rollback_history.append(result)

        return result

    def get_rollback_history(
        self,
        limit: int = 10
    ) -> list[dict[str, Any]]:
        """Get recent rollback history."""
        return self.rollback_history[-limit:]


class ReleaseManagementEngine:
    """
    Main engine for automated release management.

    Provides release orchestration with semantic versioning, changelog
    generation, rollback capabilities, and deployment pipeline management.
    """

    def __init__(self) -> None:
        self.version_manager = VersionManager()
        self.changelog_generator = ChangelogGenerator()
        self.orchestrator = DeploymentOrchestrator()
        self.rollback_manager = RollbackManager(self.orchestrator)
        self.releases: dict[str, Release] = {}
        self.release_hooks: dict[str, list[Callable]] = {
            'pre_release': [],
            'post_release': [],
            'pre_deploy': [],
            'post_deploy': [],
            'on_failure': []
        }

    def set_current_version(self, version: str) -> None:
        """Set the current version."""
        self.version_manager.current_version = version

    def create_release(
        self,
        release_type: Optional[ReleaseType] = None,
        commits: Optional[list[dict[str, Any]]] = None,
        version: Optional[str] = None
    ) -> Release:
        """Create a new release."""
        # Determine release type from commits if not specified
        if not release_type and commits:
            release_type = self.version_manager.calculate_bump_type(commits)
        elif not release_type:
            release_type = ReleaseType.PATCH

        # Calculate version
        if not version:
            version = self.version_manager.bump_version(release_type)

        release_id = hashlib.md5(
            f"release_{version}_{datetime.now()}".encode()
        ).hexdigest()[:12]

        release = Release(
            release_id=release_id,
            version=version,
            release_type=release_type
        )

        # Generate changelog from commits
        if commits:
            entries, _ = self.changelog_generator.generate_from_commits(
                commits, version
            )
            for entry in entries:
                release.add_changelog_entry(entry)

        self.releases[release_id] = release
        return release

    def register_environment(
        self,
        name: str,
        env_type: EnvironmentType,
        url: Optional[str] = None
    ) -> Environment:
        """Register a deployment environment."""
        return self.orchestrator.register_environment(name, env_type, url)

    def deploy_release(
        self,
        release_id: str,
        environment_name: str,
        create_rollback_plan: bool = True
    ) -> dict[str, Any]:
        """Deploy a release to an environment."""
        release = self.releases.get(release_id)
        if not release:
            return {'error': f'Release not found: {release_id}'}

        # Find environment
        env = None
        for e in self.orchestrator.environments.values():
            if e.name == environment_name:
                env = e
                break

        if not env:
            return {'error': f'Environment not found: {environment_name}'}

        # Create rollback plan
        if create_rollback_plan and env.current_version:
            release.rollback_plan = self.rollback_manager.create_rollback_plan(
                release, env.current_version
            )

        # Run pre-deploy hooks
        for hook in self.release_hooks['pre_deploy']:
            hook(release, env)

        # Deploy
        result = self.orchestrator.deploy(release, env)

        # Run post-deploy hooks
        if result['status'] == 'success':
            for hook in self.release_hooks['post_deploy']:
                hook(release, env)
        else:
            for hook in self.release_hooks['on_failure']:
                hook(release, env, result)

        return result

    def rollback(
        self,
        release_id: str,
        environment_name: str,
        reason: str
    ) -> dict[str, Any]:
        """Rollback a release."""
        release = self.releases.get(release_id)
        if not release:
            return {'error': f'Release not found: {release_id}'}

        env = None
        for e in self.orchestrator.environments.values():
            if e.name == environment_name:
                env = e
                break

        if not env:
            return {'error': f'Environment not found: {environment_name}'}

        return self.rollback_manager.execute_rollback(release, env, reason)

    def approve_release(
        self,
        release_id: str,
        approver: str
    ) -> bool:
        """Approve a release for deployment."""
        release = self.releases.get(release_id)
        if not release:
            return False

        if release.status != ReleaseStatus.PENDING_APPROVAL:
            return False

        release.status = ReleaseStatus.APPROVED
        release.metadata['approved_by'] = approver
        release.metadata['approved_at'] = datetime.now().isoformat()
        return True

    def get_release_status(self, release_id: str) -> Optional[dict[str, Any]]:
        """Get status of a release."""
        release = self.releases.get(release_id)
        if not release:
            return None

        return {
            'release_id': release_id,
            'version': release.version,
            'status': release.status.value,
            'release_type': release.release_type.value,
            'created_at': release.created_at.isoformat(),
            'deployed_at': release.deployed_at.isoformat() if release.deployed_at else None,
            'has_breaking_changes': release.has_breaking_changes,
            'changelog_entries': len(release.changelog),
            'pipeline_status': release.pipeline.status.value if release.pipeline else None
        }

    def generate_changelog(
        self,
        release_id: Optional[str] = None,
        include_all: bool = False
    ) -> str:
        """Generate changelog markdown."""
        if release_id:
            release = self.releases.get(release_id)
            if release:
                return release.generate_changelog_markdown()
            return ""

        if include_all:
            # Generate for all releases
            lines = ["# Changelog", ""]
            sorted_releases = sorted(
                self.releases.values(),
                key=lambda r: r.created_at,
                reverse=True
            )
            for release in sorted_releases:
                lines.append(release.generate_changelog_markdown())
            return "\n".join(lines)

        return ""

    def add_hook(
        self,
        event: str,
        callback: Callable
    ) -> None:
        """Add a release lifecycle hook."""
        if event in self.release_hooks:
            self.release_hooks[event].append(callback)

    def get_deployment_history(
        self,
        environment_name: Optional[str] = None,
        limit: int = 10
    ) -> list[dict[str, Any]]:
        """Get deployment history."""
        deployments = []

        for release in self.releases.values():
            if release.status == ReleaseStatus.DEPLOYED:
                deployments.append({
                    'version': release.version,
                    'deployed_at': release.deployed_at.isoformat() if release.deployed_at else None,
                    'release_type': release.release_type.value
                })

        # Sort by deploy time
        deployments.sort(
            key=lambda d: d['deployed_at'] or '',
            reverse=True
        )

        return deployments[:limit]

    def get_environments(self) -> list[dict[str, Any]]:
        """Get all environments."""
        return [
            {
                'name': env.name,
                'type': env.env_type.value,
                'current_version': env.current_version,
                'last_deploy': env.last_deploy.isoformat() if env.last_deploy else None,
                'url': env.url
            }
            for env in self.orchestrator.environments.values()
        ]

    def create_hotfix(
        self,
        base_version: str,
        commits: list[dict[str, Any]],
        description: str
    ) -> Release:
        """Create a hotfix release."""
        # Parse base version and increment patch
        major, minor, patch, _ = self.version_manager.parse_version(base_version)
        hotfix_version = f"{major}.{minor}.{patch + 1}"

        release = self.create_release(
            release_type=ReleaseType.HOTFIX,
            commits=commits,
            version=hotfix_version
        )

        release.metadata['hotfix'] = True
        release.metadata['description'] = description
        release.metadata['base_version'] = base_version

        return release


# Global instance
release_management_engine = ReleaseManagementEngine()
