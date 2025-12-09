"""
Data Transfer
Owner: Dev (Coder Agent)

Data export, import, and migration tools.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, BinaryIO, Callable, Dict, List, Optional, Set
import uuid
import json
import io

logger = logging.getLogger(__name__)


class ExportFormat(str, Enum):
    """Supported export formats."""
    JSON = "json"
    JSONL = "jsonl"
    CSV = "csv"
    PARQUET = "parquet"
    YAML = "yaml"
    XML = "xml"
    SQLITE = "sqlite"
    ZIP = "zip"


class ImportStatus(str, Enum):
    """Import job status."""
    PENDING = "pending"
    VALIDATING = "validating"
    IMPORTING = "importing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ExportStatus(str, Enum):
    """Export job status."""
    PENDING = "pending"
    EXPORTING = "exporting"
    COMPRESSING = "compressing"
    COMPLETED = "completed"
    FAILED = "failed"


class MigrationStatus(str, Enum):
    """Migration status."""
    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


@dataclass
class ExportConfig:
    """Export configuration."""
    format: ExportFormat = ExportFormat.JSON
    include_metadata: bool = True
    include_history: bool = False
    compress: bool = True
    encryption_key: Optional[str] = None

    # Filtering
    resource_types: List[str] = field(default_factory=list)  # Empty = all
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None

    # Output
    chunk_size: int = 1000
    max_file_size_mb: int = 100


@dataclass
class ExportResult:
    """Result of an export operation."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: ExportStatus = ExportStatus.PENDING
    format: ExportFormat = ExportFormat.JSON

    # Progress
    total_records: int = 0
    exported_records: int = 0

    # Output
    file_path: str = ""
    file_size_bytes: int = 0
    checksum: str = ""

    # Timing
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    # Error
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "status": self.status.value,
            "format": self.format.value,
            "progress": {
                "total": self.total_records,
                "exported": self.exported_records,
                "percent": (self.exported_records / self.total_records * 100) if self.total_records else 0,
            },
            "file_path": self.file_path,
            "file_size_bytes": self.file_size_bytes,
        }


@dataclass
class ImportConfig:
    """Import configuration."""
    format: ExportFormat = ExportFormat.JSON
    validate_before_import: bool = True
    dry_run: bool = False
    skip_duplicates: bool = True
    update_existing: bool = False
    batch_size: int = 100

    # Mapping
    field_mappings: Dict[str, str] = field(default_factory=dict)
    transformations: Dict[str, Callable] = field(default_factory=dict)

    # Error handling
    stop_on_error: bool = False
    max_errors: int = 100


@dataclass
class ImportResult:
    """Result of an import operation."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: ImportStatus = ImportStatus.PENDING

    # Progress
    total_records: int = 0
    imported_records: int = 0
    skipped_records: int = 0
    failed_records: int = 0

    # Errors
    errors: List[Dict[str, Any]] = field(default_factory=list)

    # Timing
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    # Dry run results
    dry_run_results: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "status": self.status.value,
            "progress": {
                "total": self.total_records,
                "imported": self.imported_records,
                "skipped": self.skipped_records,
                "failed": self.failed_records,
            },
            "error_count": len(self.errors),
        }


@dataclass
class MigrationStep:
    """A migration step."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""

    # Actions
    up_action: Callable = None
    down_action: Callable = None  # Rollback

    # Status
    executed: bool = False
    executed_at: Optional[datetime] = None

    # Result
    success: bool = False
    error: Optional[str] = None
    affected_records: int = 0


@dataclass
class Migration:
    """A data migration."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    version: str = ""

    # Steps
    steps: List[MigrationStep] = field(default_factory=list)
    current_step: int = 0

    # Status
    status: MigrationStatus = MigrationStatus.PENDING

    # Timing
    created_at: datetime = field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    # Rollback
    can_rollback: bool = True
    rollback_on_failure: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "version": self.version,
            "status": self.status.value,
            "progress": {
                "current_step": self.current_step,
                "total_steps": len(self.steps),
            },
        }


class DataExporter:
    """
    Exports platform data.

    Features:
    - Multiple formats (JSON, CSV, Parquet)
    - Filtering and selection
    - Compression
    - Incremental export
    """

    def __init__(self, data_source: Any = None):
        self.data_source = data_source
        self._active_exports: Dict[str, ExportResult] = {}

    async def export(
        self,
        config: ExportConfig,
        output_path: str = None,
    ) -> ExportResult:
        """Export data."""
        result = ExportResult(format=config.format)
        self._active_exports[result.id] = result

        try:
            result.status = ExportStatus.EXPORTING
            result.started_at = datetime.utcnow()

            # Get data to export
            data = await self._fetch_data(config)
            result.total_records = len(data)

            # Export based on format
            if config.format == ExportFormat.JSON:
                content = await self._export_json(data, config)
            elif config.format == ExportFormat.JSONL:
                content = await self._export_jsonl(data, config)
            elif config.format == ExportFormat.CSV:
                content = await self._export_csv(data, config)
            else:
                content = await self._export_json(data, config)

            result.exported_records = result.total_records

            # Compress if requested
            if config.compress:
                result.status = ExportStatus.COMPRESSING
                content = await self._compress(content)

            # Write output
            output_path = output_path or f"/tmp/export_{result.id}.{config.format.value}"
            if config.compress:
                output_path += ".gz"

            await self._write_output(output_path, content)

            result.file_path = output_path
            result.file_size_bytes = len(content)
            result.checksum = await self._calculate_checksum(content)
            result.status = ExportStatus.COMPLETED
            result.completed_at = datetime.utcnow()

            logger.info(f"Export completed: {result.id}")

        except Exception as e:
            result.status = ExportStatus.FAILED
            result.error = str(e)
            result.completed_at = datetime.utcnow()
            logger.error(f"Export failed: {e}")

        return result

    async def _fetch_data(self, config: ExportConfig) -> List[Dict[str, Any]]:
        """Fetch data to export."""
        # Would query data source
        logger.info(f"Would fetch data with config: {config.resource_types}")
        return [
            {"id": "1", "name": "Item 1", "created_at": datetime.utcnow().isoformat()},
            {"id": "2", "name": "Item 2", "created_at": datetime.utcnow().isoformat()},
        ]

    async def _export_json(
        self,
        data: List[Dict[str, Any]],
        config: ExportConfig,
    ) -> bytes:
        """Export to JSON format."""
        export_data = {
            "version": "1.0",
            "exported_at": datetime.utcnow().isoformat(),
            "record_count": len(data),
            "data": data,
        }
        if config.include_metadata:
            export_data["metadata"] = {
                "format": config.format.value,
                "filters": {
                    "resource_types": config.resource_types,
                },
            }
        return json.dumps(export_data, indent=2, default=str).encode()

    async def _export_jsonl(
        self,
        data: List[Dict[str, Any]],
        config: ExportConfig,
    ) -> bytes:
        """Export to JSONL format."""
        lines = [json.dumps(record, default=str) for record in data]
        return "\n".join(lines).encode()

    async def _export_csv(
        self,
        data: List[Dict[str, Any]],
        config: ExportConfig,
    ) -> bytes:
        """Export to CSV format."""
        if not data:
            return b""

        # Get headers from first record
        headers = list(data[0].keys())
        lines = [",".join(headers)]

        for record in data:
            values = [str(record.get(h, "")) for h in headers]
            lines.append(",".join(values))

        return "\n".join(lines).encode()

    async def _compress(self, content: bytes) -> bytes:
        """Compress content."""
        import gzip
        return gzip.compress(content)

    async def _write_output(self, path: str, content: bytes) -> None:
        """Write output to file."""
        # Would write to file system or cloud storage
        logger.info(f"Would write {len(content)} bytes to {path}")

    async def _calculate_checksum(self, content: bytes) -> str:
        """Calculate content checksum."""
        import hashlib
        return hashlib.sha256(content).hexdigest()

    def get_export(self, export_id: str) -> Optional[ExportResult]:
        """Get export result."""
        return self._active_exports.get(export_id)

    def list_exports(self) -> List[ExportResult]:
        """List all exports."""
        return list(self._active_exports.values())


class DataImporter:
    """
    Imports data into the platform.

    Features:
    - Validation before import
    - Field mapping
    - Dry run mode
    - Error handling
    """

    def __init__(self, data_target: Any = None):
        self.data_target = data_target
        self._active_imports: Dict[str, ImportResult] = {}

    async def import_data(
        self,
        source: str,
        config: ImportConfig,
    ) -> ImportResult:
        """Import data from source."""
        result = ImportResult()
        self._active_imports[result.id] = result

        try:
            result.started_at = datetime.utcnow()

            # Read source data
            data = await self._read_source(source, config.format)
            result.total_records = len(data)

            # Validate if requested
            if config.validate_before_import:
                result.status = ImportStatus.VALIDATING
                validation_errors = await self._validate(data, config)
                if validation_errors and config.stop_on_error:
                    result.status = ImportStatus.FAILED
                    result.errors = validation_errors
                    return result

            # Dry run
            if config.dry_run:
                result.dry_run_results = await self._dry_run(data, config)
                result.status = ImportStatus.COMPLETED
                return result

            # Import
            result.status = ImportStatus.IMPORTING
            await self._import_records(data, config, result)

            result.status = ImportStatus.COMPLETED
            result.completed_at = datetime.utcnow()

            logger.info(f"Import completed: {result.id}")

        except Exception as e:
            result.status = ImportStatus.FAILED
            result.errors.append({"error": str(e), "type": "fatal"})
            result.completed_at = datetime.utcnow()
            logger.error(f"Import failed: {e}")

        return result

    async def _read_source(
        self,
        source: str,
        format: ExportFormat,
    ) -> List[Dict[str, Any]]:
        """Read source data."""
        # Would read from file or URL
        logger.info(f"Would read {format.value} from {source}")
        return [
            {"id": "1", "name": "Import Item 1"},
            {"id": "2", "name": "Import Item 2"},
        ]

    async def _validate(
        self,
        data: List[Dict[str, Any]],
        config: ImportConfig,
    ) -> List[Dict[str, Any]]:
        """Validate import data."""
        errors = []
        for i, record in enumerate(data):
            if not record.get("id"):
                errors.append({
                    "index": i,
                    "error": "Missing required field: id",
                })
        return errors

    async def _dry_run(
        self,
        data: List[Dict[str, Any]],
        config: ImportConfig,
    ) -> Dict[str, Any]:
        """Perform dry run."""
        return {
            "would_import": len(data),
            "would_update": 0,
            "would_skip": 0,
            "sample_records": data[:5],
        }

    async def _import_records(
        self,
        data: List[Dict[str, Any]],
        config: ImportConfig,
        result: ImportResult,
    ) -> None:
        """Import records in batches."""
        for i in range(0, len(data), config.batch_size):
            batch = data[i:i + config.batch_size]

            for record in batch:
                try:
                    # Apply field mappings
                    mapped = self._apply_mappings(record, config.field_mappings)

                    # Apply transformations
                    transformed = self._apply_transformations(mapped, config.transformations)

                    # Check for duplicates
                    exists = await self._check_exists(transformed)

                    if exists and config.skip_duplicates:
                        result.skipped_records += 1
                        continue

                    if exists and config.update_existing:
                        await self._update_record(transformed)
                    else:
                        await self._insert_record(transformed)

                    result.imported_records += 1

                except Exception as e:
                    result.failed_records += 1
                    result.errors.append({
                        "record_id": record.get("id"),
                        "error": str(e),
                    })

                    if config.stop_on_error:
                        raise

                    if len(result.errors) >= config.max_errors:
                        logger.warning("Max errors reached, stopping import")
                        break

    def _apply_mappings(
        self,
        record: Dict[str, Any],
        mappings: Dict[str, str],
    ) -> Dict[str, Any]:
        """Apply field mappings."""
        if not mappings:
            return record

        mapped = {}
        for source_field, value in record.items():
            target_field = mappings.get(source_field, source_field)
            mapped[target_field] = value
        return mapped

    def _apply_transformations(
        self,
        record: Dict[str, Any],
        transformations: Dict[str, Callable],
    ) -> Dict[str, Any]:
        """Apply field transformations."""
        for field, transform_fn in transformations.items():
            if field in record:
                record[field] = transform_fn(record[field])
        return record

    async def _check_exists(self, record: Dict[str, Any]) -> bool:
        """Check if record exists."""
        # Would query data target
        return False

    async def _insert_record(self, record: Dict[str, Any]) -> None:
        """Insert a record."""
        # Would insert into data target
        logger.debug(f"Would insert: {record.get('id')}")

    async def _update_record(self, record: Dict[str, Any]) -> None:
        """Update a record."""
        # Would update in data target
        logger.debug(f"Would update: {record.get('id')}")

    def get_import(self, import_id: str) -> Optional[ImportResult]:
        """Get import result."""
        return self._active_imports.get(import_id)

    def cancel_import(self, import_id: str) -> bool:
        """Cancel an import."""
        result = self._active_imports.get(import_id)
        if result and result.status == ImportStatus.IMPORTING:
            result.status = ImportStatus.CANCELLED
            return True
        return False


class MigrationManager:
    """
    Manages data migrations.

    Features:
    - Version tracking
    - Step-by-step execution
    - Rollback support
    - Migration history
    """

    def __init__(self):
        self._migrations: Dict[str, Migration] = {}
        self._applied_migrations: List[str] = []  # Ordered list of applied migration IDs

    def create_migration(
        self,
        name: str,
        description: str = "",
        version: str = None,
    ) -> Migration:
        """Create a new migration."""
        version = version or datetime.utcnow().strftime("%Y%m%d%H%M%S")

        migration = Migration(
            name=name,
            description=description,
            version=version,
        )

        self._migrations[migration.id] = migration
        logger.info(f"Created migration: {name} (v{version})")
        return migration

    def add_step(
        self,
        migration_id: str,
        name: str,
        up_action: Callable,
        down_action: Callable = None,
        description: str = "",
    ) -> Optional[MigrationStep]:
        """Add a step to a migration."""
        migration = self._migrations.get(migration_id)
        if not migration:
            return None

        step = MigrationStep(
            name=name,
            description=description,
            up_action=up_action,
            down_action=down_action,
        )

        migration.steps.append(step)
        return step

    async def run_migration(
        self,
        migration_id: str,
    ) -> Migration:
        """Run a migration."""
        migration = self._migrations.get(migration_id)
        if not migration:
            raise ValueError(f"Migration not found: {migration_id}")

        if migration.status != MigrationStatus.PENDING:
            raise ValueError(f"Migration already {migration.status.value}")

        migration.status = MigrationStatus.RUNNING
        migration.started_at = datetime.utcnow()

        try:
            for i, step in enumerate(migration.steps):
                migration.current_step = i

                logger.info(f"Running step {i + 1}/{len(migration.steps)}: {step.name}")

                try:
                    if step.up_action:
                        result = await step.up_action()
                        step.affected_records = result.get("affected", 0) if isinstance(result, dict) else 0

                    step.executed = True
                    step.executed_at = datetime.utcnow()
                    step.success = True

                except Exception as e:
                    step.error = str(e)
                    step.success = False

                    if migration.rollback_on_failure:
                        await self._rollback_migration(migration, i)
                        migration.status = MigrationStatus.ROLLED_BACK
                    else:
                        migration.status = MigrationStatus.FAILED

                    raise

            migration.status = MigrationStatus.COMPLETED
            migration.completed_at = datetime.utcnow()
            self._applied_migrations.append(migration_id)

            logger.info(f"Migration completed: {migration.name}")

        except Exception as e:
            logger.error(f"Migration failed: {e}")

        return migration

    async def _rollback_migration(
        self,
        migration: Migration,
        failed_step: int,
    ) -> None:
        """Rollback migration steps."""
        logger.info(f"Rolling back migration: {migration.name}")

        # Rollback in reverse order
        for i in range(failed_step - 1, -1, -1):
            step = migration.steps[i]

            if step.executed and step.down_action:
                try:
                    await step.down_action()
                    step.executed = False
                    logger.info(f"Rolled back step: {step.name}")
                except Exception as e:
                    logger.error(f"Rollback failed for step {step.name}: {e}")

    async def rollback_migration(
        self,
        migration_id: str,
    ) -> Migration:
        """Rollback a completed migration."""
        migration = self._migrations.get(migration_id)
        if not migration:
            raise ValueError(f"Migration not found: {migration_id}")

        if migration.status != MigrationStatus.COMPLETED:
            raise ValueError("Can only rollback completed migrations")

        if not migration.can_rollback:
            raise ValueError("Migration does not support rollback")

        # Find last executed step
        last_step = len([s for s in migration.steps if s.executed]) - 1

        await self._rollback_migration(migration, last_step + 1)

        migration.status = MigrationStatus.ROLLED_BACK
        self._applied_migrations.remove(migration_id)

        return migration

    def get_migration(self, migration_id: str) -> Optional[Migration]:
        """Get a migration by ID."""
        return self._migrations.get(migration_id)

    def list_migrations(
        self,
        status: MigrationStatus = None,
    ) -> List[Migration]:
        """List migrations."""
        migrations = list(self._migrations.values())

        if status:
            migrations = [m for m in migrations if m.status == status]

        return sorted(migrations, key=lambda m: m.version)

    def get_pending_migrations(self) -> List[Migration]:
        """Get pending migrations."""
        return self.list_migrations(status=MigrationStatus.PENDING)

    def get_applied_migrations(self) -> List[Migration]:
        """Get applied migrations in order."""
        return [self._migrations[mid] for mid in self._applied_migrations if mid in self._migrations]

    def get_stats(self) -> Dict[str, Any]:
        """Get migration statistics."""
        migrations = list(self._migrations.values())

        return {
            "total_migrations": len(migrations),
            "pending": len([m for m in migrations if m.status == MigrationStatus.PENDING]),
            "completed": len([m for m in migrations if m.status == MigrationStatus.COMPLETED]),
            "failed": len([m for m in migrations if m.status == MigrationStatus.FAILED]),
            "rolled_back": len([m for m in migrations if m.status == MigrationStatus.ROLLED_BACK]),
        }


class DataTransferManager:
    """
    Unified data transfer manager.

    Provides single interface for:
    - Export
    - Import
    - Migration
    """

    def __init__(self):
        self.exporter = DataExporter()
        self.importer = DataImporter()
        self.migration_manager = MigrationManager()

    async def export(
        self,
        format: ExportFormat = ExportFormat.JSON,
        resource_types: List[str] = None,
        compress: bool = True,
        output_path: str = None,
    ) -> ExportResult:
        """Export data."""
        config = ExportConfig(
            format=format,
            resource_types=resource_types or [],
            compress=compress,
        )
        return await self.exporter.export(config, output_path)

    async def import_from_file(
        self,
        file_path: str,
        format: ExportFormat = ExportFormat.JSON,
        dry_run: bool = False,
        update_existing: bool = False,
    ) -> ImportResult:
        """Import data from file."""
        config = ImportConfig(
            format=format,
            dry_run=dry_run,
            update_existing=update_existing,
        )
        return await self.importer.import_data(file_path, config)

    async def create_backup(
        self,
        output_path: str = None,
    ) -> ExportResult:
        """Create full backup."""
        config = ExportConfig(
            format=ExportFormat.JSON,
            include_metadata=True,
            include_history=True,
            compress=True,
        )
        return await self.exporter.export(config, output_path)

    async def restore_backup(
        self,
        backup_path: str,
    ) -> ImportResult:
        """Restore from backup."""
        config = ImportConfig(
            format=ExportFormat.JSON,
            validate_before_import=True,
            update_existing=True,
        )
        return await self.importer.import_data(backup_path, config)

    def get_stats(self) -> Dict[str, Any]:
        """Get transfer statistics."""
        return {
            "exports": len(self.exporter.list_exports()),
            "imports": len(self.importer._active_imports),
            "migrations": self.migration_manager.get_stats(),
        }
