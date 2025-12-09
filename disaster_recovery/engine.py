"""
Disaster Recovery Automation Engine
Owner: Nova (Infrastructure Agent)

Automated disaster recovery with backup management, replication,
failover orchestration, recovery testing, and RTO/RPO monitoring.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Optional, Callable
import json
import hashlib


class RecoveryType(Enum):
    """Types of disaster recovery strategies."""
    BACKUP_RESTORE = "backup_restore"
    PILOT_LIGHT = "pilot_light"
    WARM_STANDBY = "warm_standby"
    HOT_STANDBY = "hot_standby"
    ACTIVE_ACTIVE = "active_active"


class ResourceType(Enum):
    """Types of recoverable resources."""
    DATABASE = "database"
    FILE_STORAGE = "file_storage"
    APPLICATION = "application"
    CONFIGURATION = "configuration"
    NETWORK = "network"
    COMPUTE = "compute"
    CONTAINER = "container"
    KUBERNETES = "kubernetes"


class BackupType(Enum):
    """Types of backups."""
    FULL = "full"
    INCREMENTAL = "incremental"
    DIFFERENTIAL = "differential"
    SNAPSHOT = "snapshot"
    CONTINUOUS = "continuous"


class BackupStatus(Enum):
    """Status of a backup."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    EXPIRED = "expired"
    DELETED = "deleted"


class RecoveryStatus(Enum):
    """Status of recovery operations."""
    NOT_STARTED = "not_started"
    INITIALIZING = "initializing"
    IN_PROGRESS = "in_progress"
    VALIDATING = "validating"
    COMPLETED = "completed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


class HealthState(Enum):
    """Health state of DR components."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


class AlertSeverity(Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class RecoveryObjective:
    """Recovery Time/Point Objective definitions."""
    resource_id: str
    rto_minutes: int  # Recovery Time Objective
    rpo_minutes: int  # Recovery Point Objective
    priority: int = 1  # 1 = highest
    dependencies: list[str] = field(default_factory=list)
    current_rto: Optional[float] = None
    current_rpo: Optional[float] = None

    def rto_met(self) -> bool:
        """Check if RTO is being met."""
        if self.current_rto is None:
            return False
        return self.current_rto <= self.rto_minutes

    def rpo_met(self) -> bool:
        """Check if RPO is being met."""
        if self.current_rpo is None:
            return False
        return self.current_rpo <= self.rpo_minutes

    def to_dict(self) -> dict[str, Any]:
        return {
            "resource_id": self.resource_id,
            "rto_minutes": self.rto_minutes,
            "rpo_minutes": self.rpo_minutes,
            "priority": self.priority,
            "dependencies": self.dependencies,
            "current_rto": self.current_rto,
            "current_rpo": self.current_rpo,
            "rto_met": self.rto_met(),
            "rpo_met": self.rpo_met(),
        }


@dataclass
class Backup:
    """Backup record."""
    backup_id: str
    resource_id: str
    resource_type: ResourceType
    backup_type: BackupType
    status: BackupStatus = BackupStatus.PENDING
    size_bytes: int = 0
    created_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    location: str = ""
    checksum: str = ""
    parent_backup_id: Optional[str] = None  # For incremental/differential
    metadata: dict[str, Any] = field(default_factory=dict)
    encryption_enabled: bool = True
    retention_days: int = 30

    def is_valid(self) -> bool:
        """Check if backup is valid and not expired."""
        if self.status != BackupStatus.COMPLETED:
            return False
        if self.expires_at and datetime.now() > self.expires_at:
            return False
        return True

    def to_dict(self) -> dict[str, Any]:
        return {
            "backup_id": self.backup_id,
            "resource_id": self.resource_id,
            "resource_type": self.resource_type.value,
            "backup_type": self.backup_type.value,
            "status": self.status.value,
            "size_bytes": self.size_bytes,
            "created_at": self.created_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "location": self.location,
            "checksum": self.checksum,
            "is_valid": self.is_valid(),
            "encryption_enabled": self.encryption_enabled,
        }


@dataclass
class ReplicationConfig:
    """Replication configuration."""
    config_id: str
    source_region: str
    target_region: str
    resource_type: ResourceType
    mode: str = "async"  # sync, async
    lag_threshold_seconds: int = 60
    enabled: bool = True
    current_lag_seconds: float = 0.0
    last_sync: Optional[datetime] = None

    def is_healthy(self) -> bool:
        """Check if replication is healthy."""
        if not self.enabled:
            return True
        return self.current_lag_seconds <= self.lag_threshold_seconds

    def to_dict(self) -> dict[str, Any]:
        return {
            "config_id": self.config_id,
            "source_region": self.source_region,
            "target_region": self.target_region,
            "resource_type": self.resource_type.value,
            "mode": self.mode,
            "lag_threshold_seconds": self.lag_threshold_seconds,
            "enabled": self.enabled,
            "current_lag_seconds": self.current_lag_seconds,
            "last_sync": self.last_sync.isoformat() if self.last_sync else None,
            "is_healthy": self.is_healthy(),
        }


@dataclass
class RecoveryPlan:
    """Disaster recovery plan."""
    plan_id: str
    name: str
    description: str
    recovery_type: RecoveryType
    primary_region: str
    dr_region: str
    resources: list[str] = field(default_factory=list)
    recovery_order: list[list[str]] = field(default_factory=list)  # Grouped by phase
    pre_recovery_checks: list[str] = field(default_factory=list)
    post_recovery_checks: list[str] = field(default_factory=list)
    estimated_rto_minutes: int = 60
    last_tested: Optional[datetime] = None
    test_result: Optional[str] = None
    owner: str = ""
    version: str = "1.0"
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "name": self.name,
            "description": self.description,
            "recovery_type": self.recovery_type.value,
            "primary_region": self.primary_region,
            "dr_region": self.dr_region,
            "resources": self.resources,
            "recovery_order": self.recovery_order,
            "estimated_rto_minutes": self.estimated_rto_minutes,
            "last_tested": self.last_tested.isoformat() if self.last_tested else None,
            "test_result": self.test_result,
            "owner": self.owner,
            "version": self.version,
        }


@dataclass
class RecoveryExecution:
    """Record of a recovery execution."""
    execution_id: str
    plan_id: str
    status: RecoveryStatus = RecoveryStatus.NOT_STARTED
    started_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    is_test: bool = False
    trigger: str = ""  # manual, automatic, scheduled_test
    current_phase: int = 0
    phases_completed: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    recovered_resources: list[str] = field(default_factory=list)
    actual_rto_minutes: Optional[float] = None
    executed_by: str = ""
    notes: str = ""

    def duration_minutes(self) -> float:
        """Calculate execution duration."""
        end = self.completed_at or datetime.now()
        return (end - self.started_at).total_seconds() / 60

    def to_dict(self) -> dict[str, Any]:
        return {
            "execution_id": self.execution_id,
            "plan_id": self.plan_id,
            "status": self.status.value,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "is_test": self.is_test,
            "trigger": self.trigger,
            "current_phase": self.current_phase,
            "phases_completed": self.phases_completed,
            "errors": self.errors,
            "recovered_resources": self.recovered_resources,
            "actual_rto_minutes": self.actual_rto_minutes,
            "duration_minutes": self.duration_minutes(),
        }


@dataclass
class DRAlert:
    """Disaster recovery alert."""
    alert_id: str
    severity: AlertSeverity
    title: str
    message: str
    resource_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    acknowledged: bool = False
    acknowledged_by: Optional[str] = None
    resolved: bool = False
    resolved_at: Optional[datetime] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "alert_id": self.alert_id,
            "severity": self.severity.value,
            "title": self.title,
            "message": self.message,
            "resource_id": self.resource_id,
            "created_at": self.created_at.isoformat(),
            "acknowledged": self.acknowledged,
            "resolved": self.resolved,
        }


@dataclass
class DRHealthReport:
    """Overall DR health report."""
    report_id: str
    generated_at: datetime = field(default_factory=datetime.now)
    overall_health: HealthState = HealthState.UNKNOWN
    backup_health: HealthState = HealthState.UNKNOWN
    replication_health: HealthState = HealthState.UNKNOWN
    rto_compliance: float = 0.0
    rpo_compliance: float = 0.0
    total_backups: int = 0
    valid_backups: int = 0
    active_replications: int = 0
    healthy_replications: int = 0
    pending_alerts: int = 0
    recommendations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "report_id": self.report_id,
            "generated_at": self.generated_at.isoformat(),
            "overall_health": self.overall_health.value,
            "backup_health": self.backup_health.value,
            "replication_health": self.replication_health.value,
            "rto_compliance": self.rto_compliance,
            "rpo_compliance": self.rpo_compliance,
            "total_backups": self.total_backups,
            "valid_backups": self.valid_backups,
            "active_replications": self.active_replications,
            "healthy_replications": self.healthy_replications,
            "pending_alerts": self.pending_alerts,
            "recommendations": self.recommendations,
        }


class BackupManager:
    """Manage backup operations."""

    def __init__(self):
        self.backups: dict[str, Backup] = {}
        self.schedules: dict[str, dict[str, Any]] = {}

    def create_backup(
        self,
        resource_id: str,
        resource_type: ResourceType,
        backup_type: BackupType = BackupType.FULL,
        retention_days: int = 30,
    ) -> Backup:
        """Create a new backup."""
        backup_id = f"bkp-{datetime.now().timestamp():.0f}"

        # Find parent for incremental/differential
        parent_id = None
        if backup_type in [BackupType.INCREMENTAL, BackupType.DIFFERENTIAL]:
            parent = self._find_latest_full_backup(resource_id)
            if parent:
                parent_id = parent.backup_id

        backup = Backup(
            backup_id=backup_id,
            resource_id=resource_id,
            resource_type=resource_type,
            backup_type=backup_type,
            status=BackupStatus.IN_PROGRESS,
            parent_backup_id=parent_id,
            retention_days=retention_days,
            expires_at=datetime.now() + timedelta(days=retention_days),
        )

        self.backups[backup_id] = backup
        return backup

    def complete_backup(
        self,
        backup_id: str,
        size_bytes: int,
        location: str,
        checksum: str,
    ) -> bool:
        """Mark backup as completed."""
        backup = self.backups.get(backup_id)
        if not backup:
            return False

        backup.status = BackupStatus.COMPLETED
        backup.completed_at = datetime.now()
        backup.size_bytes = size_bytes
        backup.location = location
        backup.checksum = checksum

        return True

    def fail_backup(self, backup_id: str, error: str) -> bool:
        """Mark backup as failed."""
        backup = self.backups.get(backup_id)
        if not backup:
            return False

        backup.status = BackupStatus.FAILED
        backup.metadata["error"] = error
        return True

    def _find_latest_full_backup(self, resource_id: str) -> Optional[Backup]:
        """Find the latest full backup for a resource."""
        full_backups = [
            b for b in self.backups.values()
            if b.resource_id == resource_id
            and b.backup_type == BackupType.FULL
            and b.is_valid()
        ]
        if not full_backups:
            return None
        return max(full_backups, key=lambda b: b.created_at)

    def get_valid_backups(self, resource_id: str) -> list[Backup]:
        """Get all valid backups for a resource."""
        return [
            b for b in self.backups.values()
            if b.resource_id == resource_id and b.is_valid()
        ]

    def get_latest_backup(self, resource_id: str) -> Optional[Backup]:
        """Get the latest valid backup for a resource."""
        valid = self.get_valid_backups(resource_id)
        if not valid:
            return None
        return max(valid, key=lambda b: b.created_at)

    def schedule_backup(
        self,
        resource_id: str,
        schedule: str,  # cron expression
        backup_type: BackupType = BackupType.FULL,
        retention_days: int = 30,
    ) -> str:
        """Schedule recurring backups."""
        schedule_id = f"sched-{resource_id}-{datetime.now().timestamp():.0f}"
        self.schedules[schedule_id] = {
            "resource_id": resource_id,
            "schedule": schedule,
            "backup_type": backup_type.value,
            "retention_days": retention_days,
            "enabled": True,
            "last_run": None,
        }
        return schedule_id

    def cleanup_expired(self) -> int:
        """Clean up expired backups."""
        expired = [
            b for b in self.backups.values()
            if b.expires_at and datetime.now() > b.expires_at
        ]
        for backup in expired:
            backup.status = BackupStatus.EXPIRED
        return len(expired)


class ReplicationManager:
    """Manage data replication."""

    def __init__(self):
        self.configs: dict[str, ReplicationConfig] = {}
        self.replication_logs: list[dict[str, Any]] = []

    def configure_replication(
        self,
        config_id: str,
        source_region: str,
        target_region: str,
        resource_type: ResourceType,
        mode: str = "async",
        lag_threshold: int = 60,
    ) -> ReplicationConfig:
        """Configure replication."""
        config = ReplicationConfig(
            config_id=config_id,
            source_region=source_region,
            target_region=target_region,
            resource_type=resource_type,
            mode=mode,
            lag_threshold_seconds=lag_threshold,
        )
        self.configs[config_id] = config
        return config

    def update_replication_status(
        self,
        config_id: str,
        lag_seconds: float,
    ) -> bool:
        """Update replication lag status."""
        config = self.configs.get(config_id)
        if not config:
            return False

        config.current_lag_seconds = lag_seconds
        config.last_sync = datetime.now()

        self.replication_logs.append({
            "config_id": config_id,
            "lag_seconds": lag_seconds,
            "timestamp": datetime.now().isoformat(),
        })

        return True

    def get_unhealthy_replications(self) -> list[ReplicationConfig]:
        """Get replications with excessive lag."""
        return [c for c in self.configs.values() if not c.is_healthy()]

    def pause_replication(self, config_id: str) -> bool:
        """Pause replication."""
        config = self.configs.get(config_id)
        if config:
            config.enabled = False
            return True
        return False

    def resume_replication(self, config_id: str) -> bool:
        """Resume replication."""
        config = self.configs.get(config_id)
        if config:
            config.enabled = True
            return True
        return False


class RecoveryOrchestrator:
    """Orchestrate recovery operations."""

    def __init__(self, backup_manager: BackupManager):
        self.backup_manager = backup_manager
        self.plans: dict[str, RecoveryPlan] = {}
        self.executions: list[RecoveryExecution] = []
        self.recovery_handlers: dict[ResourceType, Callable] = {}

    def register_plan(self, plan: RecoveryPlan) -> None:
        """Register a recovery plan."""
        self.plans[plan.plan_id] = plan

    def register_handler(
        self,
        resource_type: ResourceType,
        handler: Callable[[str, Backup], bool],
    ) -> None:
        """Register a resource recovery handler."""
        self.recovery_handlers[resource_type] = handler

    def start_recovery(
        self,
        plan_id: str,
        is_test: bool = False,
        trigger: str = "manual",
        executed_by: str = "",
    ) -> Optional[RecoveryExecution]:
        """Start recovery execution."""
        plan = self.plans.get(plan_id)
        if not plan:
            return None

        execution = RecoveryExecution(
            execution_id=f"exec-{datetime.now().timestamp():.0f}",
            plan_id=plan_id,
            status=RecoveryStatus.INITIALIZING,
            is_test=is_test,
            trigger=trigger,
            executed_by=executed_by,
        )

        self.executions.append(execution)

        # Run pre-recovery checks
        if not self._run_pre_checks(plan, execution):
            execution.status = RecoveryStatus.FAILED
            execution.errors.append("Pre-recovery checks failed")
            return execution

        execution.status = RecoveryStatus.IN_PROGRESS

        # Execute recovery phases
        for phase_idx, phase_resources in enumerate(plan.recovery_order):
            execution.current_phase = phase_idx

            for resource_id in phase_resources:
                success = self._recover_resource(resource_id, execution)
                if success:
                    execution.recovered_resources.append(resource_id)
                else:
                    execution.errors.append(f"Failed to recover {resource_id}")
                    if not is_test:  # In production, failures are critical
                        execution.status = RecoveryStatus.FAILED
                        return execution

            execution.phases_completed.append(f"Phase {phase_idx + 1}")

        # Run post-recovery checks
        execution.status = RecoveryStatus.VALIDATING
        if self._run_post_checks(plan, execution):
            execution.status = RecoveryStatus.COMPLETED
        else:
            execution.status = RecoveryStatus.FAILED
            execution.errors.append("Post-recovery validation failed")

        execution.completed_at = datetime.now()
        execution.actual_rto_minutes = execution.duration_minutes()

        return execution

    def _run_pre_checks(
        self,
        plan: RecoveryPlan,
        execution: RecoveryExecution,
    ) -> bool:
        """Run pre-recovery checks."""
        # Verify backups exist for all resources
        for resource_id in plan.resources:
            backup = self.backup_manager.get_latest_backup(resource_id)
            if not backup:
                execution.errors.append(f"No valid backup for {resource_id}")
                return False
        return True

    def _run_post_checks(
        self,
        plan: RecoveryPlan,
        execution: RecoveryExecution,
    ) -> bool:
        """Run post-recovery validation."""
        # In production, would run health checks on recovered resources
        return len(execution.errors) == 0

    def _recover_resource(
        self,
        resource_id: str,
        execution: RecoveryExecution,
    ) -> bool:
        """Recover a single resource."""
        backup = self.backup_manager.get_latest_backup(resource_id)
        if not backup:
            return False

        handler = self.recovery_handlers.get(backup.resource_type)
        if handler:
            try:
                return handler(resource_id, backup)
            except Exception as e:
                execution.errors.append(f"Handler error for {resource_id}: {str(e)}")
                return False

        # Default handler (simulated success)
        return True

    def get_execution_history(self, plan_id: Optional[str] = None) -> list[RecoveryExecution]:
        """Get recovery execution history."""
        if plan_id:
            return [e for e in self.executions if e.plan_id == plan_id]
        return self.executions


class RTORPOMonitor:
    """Monitor RTO/RPO compliance."""

    def __init__(self, backup_manager: BackupManager):
        self.backup_manager = backup_manager
        self.objectives: dict[str, RecoveryObjective] = {}

    def set_objective(self, objective: RecoveryObjective) -> None:
        """Set RTO/RPO objectives for a resource."""
        self.objectives[objective.resource_id] = objective

    def calculate_current_rpo(self, resource_id: str) -> Optional[float]:
        """Calculate current RPO based on latest backup."""
        backup = self.backup_manager.get_latest_backup(resource_id)
        if not backup or not backup.completed_at:
            return None

        minutes_since_backup = (datetime.now() - backup.completed_at).total_seconds() / 60
        return minutes_since_backup

    def update_metrics(self) -> dict[str, dict[str, Any]]:
        """Update all RTO/RPO metrics."""
        results = {}

        for resource_id, objective in self.objectives.items():
            current_rpo = self.calculate_current_rpo(resource_id)
            objective.current_rpo = current_rpo

            results[resource_id] = {
                "rpo_target": objective.rpo_minutes,
                "rpo_current": current_rpo,
                "rpo_met": objective.rpo_met(),
                "rto_target": objective.rto_minutes,
                "rto_current": objective.current_rto,
                "rto_met": objective.rto_met(),
            }

        return results

    def get_compliance_summary(self) -> dict[str, Any]:
        """Get overall RTO/RPO compliance summary."""
        total = len(self.objectives)
        rpo_met = len([o for o in self.objectives.values() if o.rpo_met()])
        rto_met = len([o for o in self.objectives.values() if o.rto_met()])

        return {
            "total_objectives": total,
            "rpo_compliant": rpo_met,
            "rpo_compliance_rate": (rpo_met / total * 100) if total > 0 else 0,
            "rto_compliant": rto_met,
            "rto_compliance_rate": (rto_met / total * 100) if total > 0 else 0,
        }


class AlertManager:
    """Manage DR alerts."""

    def __init__(self):
        self.alerts: list[DRAlert] = []
        self.handlers: list[Callable[[DRAlert], None]] = []

    def create_alert(
        self,
        severity: AlertSeverity,
        title: str,
        message: str,
        resource_id: Optional[str] = None,
    ) -> DRAlert:
        """Create a new alert."""
        alert = DRAlert(
            alert_id=f"alert-{datetime.now().timestamp():.0f}",
            severity=severity,
            title=title,
            message=message,
            resource_id=resource_id,
        )
        self.alerts.append(alert)

        # Notify handlers
        for handler in self.handlers:
            try:
                handler(alert)
            except Exception:
                pass

        return alert

    def acknowledge_alert(self, alert_id: str, by: str) -> bool:
        """Acknowledge an alert."""
        for alert in self.alerts:
            if alert.alert_id == alert_id:
                alert.acknowledged = True
                alert.acknowledged_by = by
                return True
        return False

    def resolve_alert(self, alert_id: str) -> bool:
        """Resolve an alert."""
        for alert in self.alerts:
            if alert.alert_id == alert_id:
                alert.resolved = True
                alert.resolved_at = datetime.now()
                return True
        return False

    def get_pending_alerts(self) -> list[DRAlert]:
        """Get unresolved alerts."""
        return [a for a in self.alerts if not a.resolved]

    def add_handler(self, handler: Callable[[DRAlert], None]) -> None:
        """Add an alert handler."""
        self.handlers.append(handler)


class DisasterRecoveryEngine:
    """Main disaster recovery automation engine."""

    def __init__(self):
        self.backup_manager = BackupManager()
        self.replication_manager = ReplicationManager()
        self.recovery_orchestrator = RecoveryOrchestrator(self.backup_manager)
        self.rto_rpo_monitor = RTORPOMonitor(self.backup_manager)
        self.alert_manager = AlertManager()

    def create_backup(
        self,
        resource_id: str,
        resource_type: ResourceType,
        backup_type: BackupType = BackupType.FULL,
    ) -> Backup:
        """Create a backup for a resource."""
        return self.backup_manager.create_backup(
            resource_id, resource_type, backup_type
        )

    def configure_replication(
        self,
        source_region: str,
        target_region: str,
        resource_type: ResourceType,
        mode: str = "async",
    ) -> ReplicationConfig:
        """Configure replication between regions."""
        config_id = f"repl-{source_region}-{target_region}"
        return self.replication_manager.configure_replication(
            config_id, source_region, target_region, resource_type, mode
        )

    def create_recovery_plan(
        self,
        plan_id: str,
        name: str,
        description: str,
        recovery_type: RecoveryType,
        primary_region: str,
        dr_region: str,
        resources: list[str],
        recovery_order: list[list[str]],
    ) -> RecoveryPlan:
        """Create a recovery plan."""
        plan = RecoveryPlan(
            plan_id=plan_id,
            name=name,
            description=description,
            recovery_type=recovery_type,
            primary_region=primary_region,
            dr_region=dr_region,
            resources=resources,
            recovery_order=recovery_order,
        )
        self.recovery_orchestrator.register_plan(plan)
        return plan

    def set_recovery_objectives(
        self,
        resource_id: str,
        rto_minutes: int,
        rpo_minutes: int,
        priority: int = 1,
    ) -> RecoveryObjective:
        """Set RTO/RPO objectives for a resource."""
        objective = RecoveryObjective(
            resource_id=resource_id,
            rto_minutes=rto_minutes,
            rpo_minutes=rpo_minutes,
            priority=priority,
        )
        self.rto_rpo_monitor.set_objective(objective)
        return objective

    def execute_recovery(
        self,
        plan_id: str,
        is_test: bool = False,
        executed_by: str = "system",
    ) -> Optional[RecoveryExecution]:
        """Execute a recovery plan."""
        execution = self.recovery_orchestrator.start_recovery(
            plan_id=plan_id,
            is_test=is_test,
            trigger="test" if is_test else "manual",
            executed_by=executed_by,
        )

        if execution and execution.status == RecoveryStatus.FAILED:
            self.alert_manager.create_alert(
                AlertSeverity.CRITICAL,
                "Recovery Failed",
                f"Recovery plan {plan_id} failed: {', '.join(execution.errors)}",
            )

        return execution

    def run_health_check(self) -> DRHealthReport:
        """Run comprehensive DR health check."""
        report_id = f"health-{datetime.now().timestamp():.0f}"

        # Check backups
        all_backups = list(self.backup_manager.backups.values())
        valid_backups = [b for b in all_backups if b.is_valid()]
        backup_health = HealthState.HEALTHY
        if len(valid_backups) < len(all_backups) * 0.8:
            backup_health = HealthState.DEGRADED
        if len(valid_backups) < len(all_backups) * 0.5:
            backup_health = HealthState.CRITICAL

        # Check replications
        all_replications = list(self.replication_manager.configs.values())
        active = [r for r in all_replications if r.enabled]
        healthy = [r for r in active if r.is_healthy()]
        replication_health = HealthState.HEALTHY
        if len(healthy) < len(active) * 0.8:
            replication_health = HealthState.DEGRADED
        if len(healthy) < len(active) * 0.5:
            replication_health = HealthState.CRITICAL

        # RTO/RPO compliance
        compliance = self.rto_rpo_monitor.get_compliance_summary()
        rto_compliance = compliance.get("rto_compliance_rate", 0)
        rpo_compliance = compliance.get("rpo_compliance_rate", 0)

        # Pending alerts
        pending = len(self.alert_manager.get_pending_alerts())

        # Determine overall health
        overall = HealthState.HEALTHY
        if backup_health == HealthState.CRITICAL or \
           replication_health == HealthState.CRITICAL or \
           rpo_compliance < 80:
            overall = HealthState.CRITICAL
        elif backup_health == HealthState.DEGRADED or \
             replication_health == HealthState.DEGRADED or \
             rpo_compliance < 95:
            overall = HealthState.DEGRADED

        # Generate recommendations
        recommendations = []
        if backup_health != HealthState.HEALTHY:
            recommendations.append("Review and remediate backup failures")
        if replication_health != HealthState.HEALTHY:
            recommendations.append("Investigate replication lag issues")
        if rpo_compliance < 100:
            recommendations.append("Address RPO violations")
        if pending > 0:
            recommendations.append(f"Review {pending} pending alerts")

        return DRHealthReport(
            report_id=report_id,
            overall_health=overall,
            backup_health=backup_health,
            replication_health=replication_health,
            rto_compliance=rto_compliance,
            rpo_compliance=rpo_compliance,
            total_backups=len(all_backups),
            valid_backups=len(valid_backups),
            active_replications=len(active),
            healthy_replications=len(healthy),
            pending_alerts=pending,
            recommendations=recommendations,
        )

    def get_status(self) -> dict[str, Any]:
        """Get overall DR status."""
        health = self.run_health_check()
        return {
            "health": health.to_dict(),
            "backup_count": len(self.backup_manager.backups),
            "replication_count": len(self.replication_manager.configs),
            "plan_count": len(self.recovery_orchestrator.plans),
            "recent_executions": [
                e.to_dict()
                for e in self.recovery_orchestrator.executions[-10:]
            ],
            "pending_alerts": [
                a.to_dict()
                for a in self.alert_manager.get_pending_alerts()
            ],
        }

    def export_configuration(self) -> str:
        """Export DR configuration."""
        config = {
            "plans": [p.to_dict() for p in self.recovery_orchestrator.plans.values()],
            "replications": [r.to_dict() for r in self.replication_manager.configs.values()],
            "objectives": [o.to_dict() for o in self.rto_rpo_monitor.objectives.values()],
            "backup_schedules": self.backup_manager.schedules,
            "exported_at": datetime.now().isoformat(),
        }
        return json.dumps(config, indent=2)


# Global instance
disaster_recovery_engine = DisasterRecoveryEngine()
