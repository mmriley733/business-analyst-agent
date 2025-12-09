"""
Workflow Versioning and Migration
Owner: Dev (Coder Agent)

Manages workflow versions and migrations between versions.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
import uuid
import hashlib
import json

logger = logging.getLogger(__name__)


class VersionStatus(str, Enum):
    """Status of a workflow version."""
    DRAFT = "draft"
    ACTIVE = "active"
    DEPRECATED = "deprecated"
    RETIRED = "retired"


class MigrationStatus(str, Enum):
    """Status of a migration."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


@dataclass
class VersionedWorkflow:
    """A versioned workflow definition."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    version: str = "1.0.0"  # Semantic versioning
    status: VersionStatus = VersionStatus.DRAFT

    # Definition
    definition: Dict[str, Any] = field(default_factory=dict)
    schema_version: str = "1.0"

    # Metadata
    description: str = ""
    author: str = ""
    tags: List[str] = field(default_factory=list)

    # Hashing for change detection
    definition_hash: str = ""

    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    published_at: Optional[datetime] = None
    deprecated_at: Optional[datetime] = None

    # Links
    previous_version: Optional[str] = None
    migration_from: Optional[str] = None

    def __post_init__(self):
        if not self.definition_hash:
            self.definition_hash = self._compute_hash()

    def _compute_hash(self) -> str:
        """Compute hash of the definition."""
        content = json.dumps(self.definition, sort_keys=True)
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    def has_changed(self) -> bool:
        """Check if definition has changed since last hash."""
        return self._compute_hash() != self.definition_hash

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "version": self.version,
            "status": self.status.value,
            "definition": self.definition,
            "schema_version": self.schema_version,
            "description": self.description,
            "author": self.author,
            "tags": self.tags,
            "definition_hash": self.definition_hash,
            "created_at": self.created_at.isoformat(),
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "previous_version": self.previous_version,
        }


@dataclass
class WorkflowMigration:
    """Migration between workflow versions."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""

    # Version info
    from_version: str = ""
    to_version: str = ""

    # Migration functions
    migrate_fn: Optional[Callable] = None
    rollback_fn: Optional[Callable] = None

    # Status
    status: MigrationStatus = MigrationStatus.PENDING
    error: Optional[str] = None

    # Execution tracking
    executions_migrated: int = 0
    executions_failed: int = 0

    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "from_version": self.from_version,
            "to_version": self.to_version,
            "status": self.status.value,
            "error": self.error,
            "executions_migrated": self.executions_migrated,
            "executions_failed": self.executions_failed,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }


class WorkflowVersionManager:
    """
    Manages workflow versions and migrations.

    Features:
    - Semantic versioning
    - Version lifecycle (draft -> active -> deprecated -> retired)
    - Migration between versions
    - Rollback support
    - In-flight execution handling
    """

    def __init__(self):
        self._workflows: Dict[str, Dict[str, VersionedWorkflow]] = {}  # name -> version -> workflow
        self._active_versions: Dict[str, str] = {}  # name -> active version
        self._migrations: Dict[str, WorkflowMigration] = {}
        self._in_flight_executions: Dict[str, str] = {}  # execution_id -> version

    def create_workflow(
        self,
        name: str,
        definition: Dict[str, Any],
        version: str = "1.0.0",
        description: str = "",
        author: str = "",
        tags: List[str] = None,
    ) -> VersionedWorkflow:
        """
        Create a new workflow version.

        Args:
            name: Workflow name
            definition: Workflow definition
            version: Semantic version string
            description: Version description
            author: Author name
            tags: Optional tags

        Returns:
            The created workflow version
        """
        workflow = VersionedWorkflow(
            name=name,
            version=version,
            definition=definition,
            description=description,
            author=author,
            tags=tags or [],
        )

        # Check for existing versions
        if name in self._workflows:
            versions = self._workflows[name]
            if version in versions:
                raise ValueError(f"Version {version} already exists for {name}")

            # Link to previous version
            latest = self._get_latest_version(name)
            if latest:
                workflow.previous_version = latest.version
        else:
            self._workflows[name] = {}

        self._workflows[name][version] = workflow

        logger.info(f"Created workflow {name} version {version}")
        return workflow

    def _get_latest_version(self, name: str) -> Optional[VersionedWorkflow]:
        """Get the latest version of a workflow."""
        if name not in self._workflows:
            return None

        versions = self._workflows[name]
        if not versions:
            return None

        # Sort by version (semantic versioning)
        sorted_versions = sorted(
            versions.keys(),
            key=lambda v: [int(x) for x in v.split(".")],
            reverse=True
        )

        return versions[sorted_versions[0]]

    def publish(self, name: str, version: str) -> VersionedWorkflow:
        """
        Publish a workflow version (make it active).

        Args:
            name: Workflow name
            version: Version to publish

        Returns:
            The published workflow
        """
        workflow = self._get_workflow(name, version)

        if workflow.status != VersionStatus.DRAFT:
            raise ValueError(f"Only draft versions can be published")

        # Deprecate current active version
        if name in self._active_versions:
            current_version = self._active_versions[name]
            current = self._get_workflow(name, current_version)
            current.status = VersionStatus.DEPRECATED
            current.deprecated_at = datetime.utcnow()
            logger.info(f"Deprecated {name} version {current_version}")

        # Publish new version
        workflow.status = VersionStatus.ACTIVE
        workflow.published_at = datetime.utcnow()
        workflow.definition_hash = workflow._compute_hash()

        self._active_versions[name] = version

        logger.info(f"Published {name} version {version}")
        return workflow

    def deprecate(self, name: str, version: str) -> VersionedWorkflow:
        """Deprecate a workflow version."""
        workflow = self._get_workflow(name, version)

        if workflow.status == VersionStatus.RETIRED:
            raise ValueError("Cannot deprecate a retired version")

        workflow.status = VersionStatus.DEPRECATED
        workflow.deprecated_at = datetime.utcnow()

        # Update active version if needed
        if self._active_versions.get(name) == version:
            del self._active_versions[name]

        logger.info(f"Deprecated {name} version {version}")
        return workflow

    def retire(self, name: str, version: str) -> VersionedWorkflow:
        """Retire a workflow version (no longer usable)."""
        workflow = self._get_workflow(name, version)

        # Check for in-flight executions
        in_flight = self._get_in_flight_count(name, version)
        if in_flight > 0:
            raise ValueError(
                f"Cannot retire version with {in_flight} in-flight executions"
            )

        workflow.status = VersionStatus.RETIRED

        logger.info(f"Retired {name} version {version}")
        return workflow

    def _get_workflow(self, name: str, version: str) -> VersionedWorkflow:
        """Get a specific workflow version."""
        if name not in self._workflows:
            raise ValueError(f"Workflow not found: {name}")
        if version not in self._workflows[name]:
            raise ValueError(f"Version not found: {name}@{version}")
        return self._workflows[name][version]

    def get_active(self, name: str) -> Optional[VersionedWorkflow]:
        """Get the active version of a workflow."""
        if name not in self._active_versions:
            return None
        return self._get_workflow(name, self._active_versions[name])

    def list_versions(
        self,
        name: str,
        status: VersionStatus = None,
    ) -> List[VersionedWorkflow]:
        """List all versions of a workflow."""
        if name not in self._workflows:
            return []

        versions = list(self._workflows[name].values())

        if status:
            versions = [v for v in versions if v.status == status]

        return sorted(versions, key=lambda v: v.created_at, reverse=True)

    def _get_in_flight_count(self, name: str, version: str) -> int:
        """Get count of in-flight executions for a version."""
        return sum(
            1 for v in self._in_flight_executions.values()
            if v == f"{name}@{version}"
        )

    def register_execution(
        self,
        execution_id: str,
        name: str,
        version: str,
    ):
        """Register an in-flight execution."""
        self._in_flight_executions[execution_id] = f"{name}@{version}"

    def complete_execution(self, execution_id: str):
        """Mark an execution as complete."""
        if execution_id in self._in_flight_executions:
            del self._in_flight_executions[execution_id]

    # Migration methods

    def create_migration(
        self,
        name: str,
        from_version: str,
        to_version: str,
        migrate_fn: Callable,
        rollback_fn: Callable = None,
        description: str = "",
    ) -> WorkflowMigration:
        """
        Create a migration between versions.

        Args:
            name: Migration name
            from_version: Source version
            to_version: Target version
            migrate_fn: Function to migrate execution state
            rollback_fn: Function to rollback migration
            description: Migration description

        Returns:
            The created migration
        """
        migration = WorkflowMigration(
            name=name,
            description=description,
            from_version=from_version,
            to_version=to_version,
            migrate_fn=migrate_fn,
            rollback_fn=rollback_fn,
        )

        self._migrations[migration.id] = migration

        logger.info(f"Created migration: {from_version} -> {to_version}")
        return migration

    async def execute_migration(
        self,
        migration_id: str,
        execution_states: List[Dict[str, Any]],
    ) -> WorkflowMigration:
        """
        Execute a migration on execution states.

        Args:
            migration_id: Migration ID
            execution_states: List of execution states to migrate

        Returns:
            The updated migration
        """
        migration = self._migrations.get(migration_id)
        if not migration:
            raise ValueError(f"Migration not found: {migration_id}")

        if migration.status not in [MigrationStatus.PENDING, MigrationStatus.FAILED]:
            raise ValueError(f"Migration already executed: {migration.status}")

        migration.status = MigrationStatus.IN_PROGRESS
        migration.started_at = datetime.utcnow()

        logger.info(f"Executing migration: {migration.name}")

        try:
            for state in execution_states:
                try:
                    if asyncio.iscoroutinefunction(migration.migrate_fn):
                        await migration.migrate_fn(state)
                    else:
                        migration.migrate_fn(state)

                    migration.executions_migrated += 1

                except Exception as e:
                    logger.error(f"Migration error for execution: {e}")
                    migration.executions_failed += 1

            if migration.executions_failed == 0:
                migration.status = MigrationStatus.COMPLETED
            else:
                migration.status = MigrationStatus.FAILED
                migration.error = f"{migration.executions_failed} executions failed"

        except Exception as e:
            migration.status = MigrationStatus.FAILED
            migration.error = str(e)
            logger.error(f"Migration failed: {e}")

        migration.completed_at = datetime.utcnow()
        return migration

    async def rollback_migration(
        self,
        migration_id: str,
        execution_states: List[Dict[str, Any]],
    ) -> WorkflowMigration:
        """Rollback a migration."""
        migration = self._migrations.get(migration_id)
        if not migration:
            raise ValueError(f"Migration not found: {migration_id}")

        if not migration.rollback_fn:
            raise ValueError("Migration does not support rollback")

        logger.info(f"Rolling back migration: {migration.name}")

        try:
            for state in execution_states:
                if asyncio.iscoroutinefunction(migration.rollback_fn):
                    await migration.rollback_fn(state)
                else:
                    migration.rollback_fn(state)

            migration.status = MigrationStatus.ROLLED_BACK

        except Exception as e:
            logger.error(f"Rollback failed: {e}")
            migration.error = f"Rollback failed: {e}"

        return migration

    def get_migration_path(
        self,
        name: str,
        from_version: str,
        to_version: str,
    ) -> List[WorkflowMigration]:
        """
        Get migration path between versions.

        Returns list of migrations to apply in order.
        """
        # Simple path finding - could be enhanced with graph algorithms
        migrations = [
            m for m in self._migrations.values()
            if m.status != MigrationStatus.ROLLED_BACK
        ]

        path = []
        current = from_version

        while current != to_version:
            # Find migration from current version
            next_migration = next(
                (m for m in migrations if m.from_version == current),
                None
            )

            if not next_migration:
                raise ValueError(
                    f"No migration path found from {from_version} to {to_version}"
                )

            path.append(next_migration)
            current = next_migration.to_version

        return path

    def compare_versions(
        self,
        name: str,
        version1: str,
        version2: str,
    ) -> Dict[str, Any]:
        """Compare two workflow versions."""
        wf1 = self._get_workflow(name, version1)
        wf2 = self._get_workflow(name, version2)

        def deep_diff(d1: Dict, d2: Dict, path: str = "") -> List[Dict]:
            differences = []

            all_keys = set(d1.keys()) | set(d2.keys())

            for key in all_keys:
                current_path = f"{path}.{key}" if path else key
                v1 = d1.get(key)
                v2 = d2.get(key)

                if key not in d1:
                    differences.append({
                        "path": current_path,
                        "type": "added",
                        "value": v2,
                    })
                elif key not in d2:
                    differences.append({
                        "path": current_path,
                        "type": "removed",
                        "value": v1,
                    })
                elif isinstance(v1, dict) and isinstance(v2, dict):
                    differences.extend(deep_diff(v1, v2, current_path))
                elif v1 != v2:
                    differences.append({
                        "path": current_path,
                        "type": "changed",
                        "old_value": v1,
                        "new_value": v2,
                    })

            return differences

        differences = deep_diff(wf1.definition, wf2.definition)

        return {
            "workflow": name,
            "version1": version1,
            "version2": version2,
            "has_changes": len(differences) > 0,
            "differences": differences,
            "summary": {
                "added": len([d for d in differences if d["type"] == "added"]),
                "removed": len([d for d in differences if d["type"] == "removed"]),
                "changed": len([d for d in differences if d["type"] == "changed"]),
            },
        }

    def get_stats(self) -> Dict[str, Any]:
        """Get version management statistics."""
        all_workflows = []
        for versions in self._workflows.values():
            all_workflows.extend(versions.values())

        by_status = {}
        for wf in all_workflows:
            status = wf.status.value
            by_status[status] = by_status.get(status, 0) + 1

        return {
            "total_workflows": len(self._workflows),
            "total_versions": len(all_workflows),
            "active_versions": len(self._active_versions),
            "by_status": by_status,
            "total_migrations": len(self._migrations),
            "in_flight_executions": len(self._in_flight_executions),
        }
