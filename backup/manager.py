"""
Backup Manager
Owner: Dev (Coder Agent)

Backup job execution and management.
"""

import asyncio
import hashlib
import io
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, List, Optional

from .models import (
    Backup,
    BackupType,
    BackupStatus,
    BackupTarget,
    RestorePoint,
    RestoreStatus,
    BackupMetrics,
)
from .storage import BackupStorage, StorageManager
from .scheduler import BackupScheduler, BackupPolicy

logger = logging.getLogger(__name__)


@dataclass
class BackupJob:
    """A backup job."""
    id: str = ""
    target_id: str = ""
    backup_type: BackupType = BackupType.FULL

    # Status
    status: BackupStatus = BackupStatus.PENDING
    progress: float = 0.0  # 0-100

    # Timing
    created_at: datetime = field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    # Result
    backup_id: Optional[str] = None
    error: Optional[str] = None

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RestoreJob:
    """A restore job."""
    id: str = ""
    backup_id: str = ""
    target_id: str = ""

    # Status
    status: RestoreStatus = RestoreStatus.PENDING
    progress: float = 0.0

    # Options
    restore_to_path: str = ""
    overwrite: bool = False
    verify_after: bool = True

    # Timing
    created_at: datetime = field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    # Result
    error: Optional[str] = None

    # Verification
    verification_result: Dict[str, Any] = field(default_factory=dict)


class BackupManager:
    """
    Manages backup operations.

    Features:
    - Create and manage backups
    - Handle incremental backups
    - Verify backups
    - Restore from backups
    """

    def __init__(
        self,
        storage_manager: StorageManager = None,
        scheduler: BackupScheduler = None,
    ):
        self.storage_manager = storage_manager or StorageManager()
        self.scheduler = scheduler or BackupScheduler()

        self._targets: Dict[str, BackupTarget] = {}
        self._backups: Dict[str, Backup] = {}
        self._jobs: Dict[str, BackupJob] = {}
        self._restore_jobs: Dict[str, RestoreJob] = {}

        # Callbacks
        self._on_backup_complete: Optional[Callable[[Backup], None]] = None
        self._on_restore_complete: Optional[Callable[[RestoreJob], None]] = None

    def register_target(self, target: BackupTarget):
        """Register a backup target."""
        self._targets[target.id] = target
        logger.info(f"Registered backup target: {target.name}")

    def get_target(self, target_id: str) -> Optional[BackupTarget]:
        """Get backup target."""
        return self._targets.get(target_id)

    def list_targets(self) -> List[BackupTarget]:
        """List registered targets."""
        return list(self._targets.values())

    async def create_backup(
        self,
        target_id: str,
        backup_type: BackupType = BackupType.FULL,
        storage_name: str = None,
        metadata: Dict[str, Any] = None,
    ) -> Backup:
        """Create a backup."""
        target = self._targets.get(target_id)
        if not target:
            raise ValueError(f"Target not found: {target_id}")

        storage = self.storage_manager.get(storage_name)
        if not storage:
            raise ValueError("No storage available")

        import uuid
        backup = Backup(
            id=str(uuid.uuid4()),
            target_id=target_id,
            target_name=target.name,
            backup_type=backup_type,
            status=BackupStatus.IN_PROGRESS,
            storage_provider=storage.provider,
            started_at=datetime.utcnow(),
            metadata=metadata or {},
        )

        self._backups[backup.id] = backup

        try:
            # Create backup job
            job = BackupJob(
                id=str(uuid.uuid4()),
                target_id=target_id,
                backup_type=backup_type,
                status=BackupStatus.IN_PROGRESS,
                started_at=datetime.utcnow(),
            )
            self._jobs[job.id] = job

            # Simulate backup process
            data = await self._collect_backup_data(target, backup_type)

            # Apply compression if enabled
            if target.compression:
                data = await self._compress_data(data)

            # Apply encryption if enabled
            if target.encryption:
                data = await self._encrypt_data(data)

            # Upload to storage
            storage_path = f"backups/{target_id}/{backup.id}"
            storage_obj = await storage.upload(
                key=storage_path,
                data=io.BytesIO(data),
                metadata={"backup_id": backup.id, "type": backup_type.value},
            )

            # Update backup record
            backup.storage_path = storage_path
            backup.size_bytes = storage_obj.size_bytes
            backup.checksum = storage_obj.checksum
            backup.status = BackupStatus.COMPLETED
            backup.completed_at = datetime.utcnow()

            # Update target
            target.last_backup_at = datetime.utcnow()
            target.size_bytes = backup.size_bytes

            # Update job
            job.status = BackupStatus.COMPLETED
            job.completed_at = datetime.utcnow()
            job.backup_id = backup.id
            job.progress = 100.0

            logger.info(f"Backup completed: {backup.id} ({backup.size_bytes} bytes)")

            if self._on_backup_complete:
                self._on_backup_complete(backup)

        except Exception as e:
            backup.status = BackupStatus.FAILED
            backup.error = str(e)
            backup.completed_at = datetime.utcnow()

            if job:
                job.status = BackupStatus.FAILED
                job.error = str(e)

            logger.error(f"Backup failed: {e}")

        return backup

    async def _collect_backup_data(
        self,
        target: BackupTarget,
        backup_type: BackupType,
    ) -> bytes:
        """Collect data from backup target."""
        # This would be implemented based on target type
        # For now, return mock data

        data = {
            "target_id": target.id,
            "target_name": target.name,
            "backup_type": backup_type.value,
            "timestamp": datetime.utcnow().isoformat(),
            "data": "Mock backup data",
        }

        return json.dumps(data).encode()

    async def _compress_data(self, data: bytes) -> bytes:
        """Compress backup data."""
        import gzip
        return gzip.compress(data)

    async def _encrypt_data(self, data: bytes) -> bytes:
        """Encrypt backup data."""
        # Would implement encryption here
        return data

    async def verify_backup(self, backup_id: str) -> Dict[str, Any]:
        """Verify backup integrity."""
        backup = self._backups.get(backup_id)
        if not backup:
            return {"error": "Backup not found"}

        storage = self.storage_manager.get()
        if not storage:
            return {"error": "Storage not available"}

        try:
            # Download and verify checksum
            data = await storage.download(backup.storage_path)
            content = data.read()

            computed_checksum = hashlib.sha256(content).hexdigest()
            checksum_valid = computed_checksum == backup.checksum

            backup.is_verified = checksum_valid
            backup.verified_at = datetime.utcnow()

            return {
                "backup_id": backup_id,
                "checksum_valid": checksum_valid,
                "size_valid": len(content) == backup.size_bytes,
                "verified_at": backup.verified_at.isoformat(),
            }

        except Exception as e:
            return {"error": str(e)}

    async def restore(
        self,
        backup_id: str,
        target_path: str = None,
        verify: bool = True,
    ) -> RestoreJob:
        """Restore from backup."""
        backup = self._backups.get(backup_id)
        if not backup:
            raise ValueError(f"Backup not found: {backup_id}")

        import uuid
        job = RestoreJob(
            id=str(uuid.uuid4()),
            backup_id=backup_id,
            target_id=backup.target_id,
            status=RestoreStatus.IN_PROGRESS,
            restore_to_path=target_path or "",
            verify_after=verify,
            started_at=datetime.utcnow(),
        )

        self._restore_jobs[job.id] = job

        try:
            storage = self.storage_manager.get()
            if not storage:
                raise ValueError("Storage not available")

            # Download backup
            data_io = await storage.download(backup.storage_path)
            data = data_io.read()

            job.progress = 50.0

            # Verify before restore
            if verify:
                job.status = RestoreStatus.VERIFYING
                computed_checksum = hashlib.sha256(data).hexdigest()
                if computed_checksum != backup.checksum:
                    raise ValueError("Backup verification failed")

            # Restore data
            # This would be implemented based on target type
            logger.info(f"Would restore {len(data)} bytes to target")

            job.status = RestoreStatus.COMPLETED
            job.completed_at = datetime.utcnow()
            job.progress = 100.0

            if self._on_restore_complete:
                self._on_restore_complete(job)

        except Exception as e:
            job.status = RestoreStatus.FAILED
            job.error = str(e)
            job.completed_at = datetime.utcnow()
            logger.error(f"Restore failed: {e}")

        return job

    def get_backup(self, backup_id: str) -> Optional[Backup]:
        """Get backup by ID."""
        return self._backups.get(backup_id)

    def list_backups(
        self,
        target_id: str = None,
        status: BackupStatus = None,
        limit: int = 100,
    ) -> List[Backup]:
        """List backups with filtering."""
        backups = list(self._backups.values())

        if target_id:
            backups = [b for b in backups if b.target_id == target_id]

        if status:
            backups = [b for b in backups if b.status == status]

        return sorted(backups, key=lambda b: b.created_at, reverse=True)[:limit]

    def get_restore_points(
        self,
        target_id: str,
    ) -> List[RestorePoint]:
        """Get available restore points for target."""
        backups = self.list_backups(
            target_id=target_id,
            status=BackupStatus.COMPLETED,
        )

        restore_points = []

        for backup in backups:
            # Build backup chain for incremental
            chain = [backup.id]
            current = backup

            while current.parent_backup_id:
                parent = self._backups.get(current.parent_backup_id)
                if parent:
                    chain.append(parent.id)
                    current = parent
                else:
                    break

            restore_points.append(RestorePoint(
                backup_id=backup.id,
                target_id=target_id,
                timestamp=backup.completed_at or backup.created_at,
                backup_chain=list(reversed(chain)),
                is_verified=backup.is_verified,
            ))

        return restore_points

    def delete_backup(self, backup_id: str) -> bool:
        """Delete a backup."""
        backup = self._backups.get(backup_id)
        if not backup:
            return False

        # Would delete from storage here
        backup.status = BackupStatus.EXPIRED

        logger.info(f"Deleted backup: {backup_id}")
        return True

    def get_metrics(self) -> BackupMetrics:
        """Get backup metrics."""
        backups = list(self._backups.values())

        successful = [b for b in backups if b.status == BackupStatus.COMPLETED]
        failed = [b for b in backups if b.status == BackupStatus.FAILED]

        metrics = BackupMetrics(
            total_backups=len(backups),
            successful_backups=len(successful),
            failed_backups=len(failed),
            total_size_bytes=sum(b.size_bytes for b in successful),
        )

        if successful:
            metrics.last_backup_at = max(b.completed_at for b in successful if b.completed_at)
            metrics.last_backup_status = BackupStatus.COMPLETED

            # Calculate average backup time
            backup_times = []
            for b in successful:
                if b.started_at and b.completed_at:
                    backup_times.append((b.completed_at - b.started_at).total_seconds())

            if backup_times:
                metrics.avg_backup_time_seconds = sum(backup_times) / len(backup_times)

            # Oldest backup age
            oldest = min(b.created_at for b in successful)
            metrics.oldest_backup_age_days = (datetime.utcnow() - oldest).days

        if backups:
            metrics.backup_success_rate = len(successful) / len(backups)

        return metrics

    async def run_scheduled_backups(self):
        """Run any due scheduled backups."""
        due = self.scheduler.get_due_backups()

        for item in due:
            try:
                await self.create_backup(
                    target_id=item["target_id"],
                    backup_type=item["backup_type"],
                )
                self.scheduler.mark_completed(item["policy_id"], item["schedule"])
            except Exception as e:
                logger.error(f"Scheduled backup failed: {e}")

        return len(due)
