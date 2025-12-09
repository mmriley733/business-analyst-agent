"""
Backup Models
Owner: Dev (Coder Agent)

Data models for backup and disaster recovery.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid


class BackupType(str, Enum):
    """Types of backups."""
    FULL = "full"
    INCREMENTAL = "incremental"
    DIFFERENTIAL = "differential"
    SNAPSHOT = "snapshot"


class BackupStatus(str, Enum):
    """Backup job status."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


class RestoreStatus(str, Enum):
    """Restore job status."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    VERIFYING = "verifying"
    COMPLETED = "completed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


class StorageProvider(str, Enum):
    """Backup storage providers."""
    LOCAL = "local"
    S3 = "s3"
    GCS = "gcs"
    AZURE = "azure"
    REMOTE = "remote"


@dataclass
class BackupTarget:
    """A target to be backed up."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    target_type: str = ""  # database, files, config, state

    # Connection info
    connection_string: str = ""
    path: str = ""
    credentials: Dict[str, str] = field(default_factory=dict)

    # Settings
    include_patterns: List[str] = field(default_factory=list)
    exclude_patterns: List[str] = field(default_factory=list)
    compression: bool = True
    encryption: bool = True

    # Metadata
    size_bytes: int = 0
    last_backup_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "target_type": self.target_type,
            "path": self.path,
            "compression": self.compression,
            "encryption": self.encryption,
            "last_backup_at": self.last_backup_at.isoformat() if self.last_backup_at else None,
        }


@dataclass
class Backup:
    """A backup record."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    target_id: str = ""
    target_name: str = ""

    # Type and status
    backup_type: BackupType = BackupType.FULL
    status: BackupStatus = BackupStatus.PENDING

    # Storage
    storage_provider: StorageProvider = StorageProvider.LOCAL
    storage_path: str = ""
    storage_bucket: str = ""

    # Size and checksums
    size_bytes: int = 0
    checksum: str = ""
    checksum_algorithm: str = "sha256"

    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)

    # Parent (for incremental)
    parent_backup_id: Optional[str] = None

    # Error info
    error: Optional[str] = None

    # Verification
    is_verified: bool = False
    verified_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "target_id": self.target_id,
            "target_name": self.target_name,
            "backup_type": self.backup_type.value,
            "status": self.status.value,
            "storage_provider": self.storage_provider.value,
            "storage_path": self.storage_path,
            "size_bytes": self.size_bytes,
            "created_at": self.created_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "is_verified": self.is_verified,
        }


@dataclass
class RestorePoint:
    """A point-in-time restore point."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    backup_id: str = ""
    target_id: str = ""

    # Point in time
    timestamp: datetime = field(default_factory=datetime.utcnow)
    name: str = ""
    description: str = ""

    # Chain of backups needed for restore
    backup_chain: List[str] = field(default_factory=list)

    # Verification
    is_verified: bool = False
    estimated_restore_time_seconds: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "backup_id": self.backup_id,
            "timestamp": self.timestamp.isoformat(),
            "name": self.name,
            "backup_chain_length": len(self.backup_chain),
            "is_verified": self.is_verified,
        }


@dataclass
class DisasterScenario:
    """A disaster scenario for planning."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    severity: str = "medium"  # low, medium, high, critical

    # Impact
    affected_systems: List[str] = field(default_factory=list)
    affected_services: List[str] = field(default_factory=list)
    estimated_downtime_minutes: int = 0
    data_loss_risk: str = "low"  # none, low, medium, high

    # Recovery
    recovery_steps: List[str] = field(default_factory=list)
    recovery_time_objective_minutes: int = 60  # RTO
    recovery_point_objective_minutes: int = 15  # RPO

    # Testing
    last_tested_at: Optional[datetime] = None
    test_results: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RecoveryPlan:
    """A disaster recovery plan."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    version: str = "1.0"

    # Scenarios covered
    scenarios: List[DisasterScenario] = field(default_factory=list)

    # Team
    owner_id: str = ""
    responders: List[str] = field(default_factory=list)
    escalation_contacts: List[Dict[str, str]] = field(default_factory=list)

    # Objectives
    rto_minutes: int = 60  # Recovery Time Objective
    rpo_minutes: int = 15  # Recovery Point Objective

    # Steps
    detection_steps: List[str] = field(default_factory=list)
    response_steps: List[str] = field(default_factory=list)
    recovery_steps: List[str] = field(default_factory=list)
    validation_steps: List[str] = field(default_factory=list)

    # Resources
    runbooks: List[str] = field(default_factory=list)
    documentation_links: List[str] = field(default_factory=list)

    # Status
    is_active: bool = True
    last_updated_at: datetime = field(default_factory=datetime.utcnow)
    last_tested_at: Optional[datetime] = None
    next_test_date: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "version": self.version,
            "rto_minutes": self.rto_minutes,
            "rpo_minutes": self.rpo_minutes,
            "scenario_count": len(self.scenarios),
            "is_active": self.is_active,
            "last_tested_at": self.last_tested_at.isoformat() if self.last_tested_at else None,
        }


@dataclass
class BackupMetrics:
    """Backup system metrics."""
    total_backups: int = 0
    successful_backups: int = 0
    failed_backups: int = 0
    total_size_bytes: int = 0

    # Recent
    last_backup_at: Optional[datetime] = None
    last_backup_status: Optional[BackupStatus] = None

    # Performance
    avg_backup_time_seconds: float = 0.0
    avg_restore_time_seconds: float = 0.0

    # Health
    oldest_backup_age_days: int = 0
    backup_success_rate: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_backups": self.total_backups,
            "successful_backups": self.successful_backups,
            "failed_backups": self.failed_backups,
            "total_size_gb": round(self.total_size_bytes / (1024 ** 3), 2),
            "backup_success_rate": round(self.backup_success_rate * 100, 1),
            "avg_backup_time_seconds": self.avg_backup_time_seconds,
        }
