"""
Backup Scheduler
Owner: Dev (Coder Agent)

Backup scheduling and retention policies.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from .models import BackupType, BackupTarget

logger = logging.getLogger(__name__)


class ScheduleFrequency(str, Enum):
    """Backup schedule frequencies."""
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    CUSTOM = "custom"


@dataclass
class BackupSchedule:
    """Backup schedule configuration."""
    id: str = ""
    target_id: str = ""

    # Frequency
    frequency: ScheduleFrequency = ScheduleFrequency.DAILY
    cron_expression: str = ""  # For custom schedules

    # Time settings
    time_of_day: str = "02:00"  # HH:MM
    day_of_week: int = 0  # 0=Monday for weekly
    day_of_month: int = 1  # For monthly

    # Type
    backup_type: BackupType = BackupType.FULL
    full_backup_frequency: int = 7  # Days between full backups

    # Status
    is_enabled: bool = True
    last_run_at: Optional[datetime] = None
    next_run_at: Optional[datetime] = None

    # Error handling
    retry_on_failure: bool = True
    max_retries: int = 3
    retry_delay_minutes: int = 30


@dataclass
class RetentionPolicy:
    """Backup retention policy."""
    id: str = ""
    name: str = ""

    # Retention periods
    keep_hourly: int = 24  # Keep last N hourly backups
    keep_daily: int = 7  # Keep last N daily backups
    keep_weekly: int = 4  # Keep last N weekly backups
    keep_monthly: int = 12  # Keep last N monthly backups
    keep_yearly: int = 3  # Keep last N yearly backups

    # Minimum retention
    min_retention_days: int = 7

    # Size limits
    max_total_size_gb: float = 0  # 0 = unlimited

    # Verification
    verify_before_delete: bool = True


@dataclass
class BackupPolicy:
    """Complete backup policy."""
    id: str = ""
    name: str = ""
    description: str = ""

    # Targets
    target_ids: List[str] = field(default_factory=list)

    # Schedule
    schedule: BackupSchedule = field(default_factory=BackupSchedule)

    # Retention
    retention: RetentionPolicy = field(default_factory=RetentionPolicy)

    # Notifications
    notify_on_success: bool = False
    notify_on_failure: bool = True
    notification_emails: List[str] = field(default_factory=list)

    # Status
    is_enabled: bool = True
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "target_count": len(self.target_ids),
            "frequency": self.schedule.frequency.value,
            "retention_days": self.retention.min_retention_days,
            "is_enabled": self.is_enabled,
        }


class BackupScheduler:
    """
    Schedules and manages backup jobs.
    """

    def __init__(self):
        self._policies: Dict[str, BackupPolicy] = {}
        self._schedules: Dict[str, BackupSchedule] = {}
        self._pending_jobs: List[Dict[str, Any]] = []

        # Callbacks
        self._on_backup_due: Optional[Callable[[str, BackupSchedule], None]] = None

    def add_policy(self, policy: BackupPolicy):
        """Add a backup policy."""
        self._policies[policy.id] = policy
        if policy.schedule:
            self._schedules[policy.id] = policy.schedule
            self._calculate_next_run(policy.schedule)

        logger.info(f"Added backup policy: {policy.name}")

    def get_policy(self, policy_id: str) -> Optional[BackupPolicy]:
        """Get policy by ID."""
        return self._policies.get(policy_id)

    def list_policies(self, enabled_only: bool = True) -> List[BackupPolicy]:
        """List backup policies."""
        policies = list(self._policies.values())
        if enabled_only:
            policies = [p for p in policies if p.is_enabled]
        return policies

    def enable_policy(self, policy_id: str):
        """Enable a policy."""
        policy = self._policies.get(policy_id)
        if policy:
            policy.is_enabled = True
            self._calculate_next_run(policy.schedule)

    def disable_policy(self, policy_id: str):
        """Disable a policy."""
        policy = self._policies.get(policy_id)
        if policy:
            policy.is_enabled = False
            policy.schedule.next_run_at = None

    def _calculate_next_run(self, schedule: BackupSchedule):
        """Calculate next run time for schedule."""
        now = datetime.utcnow()

        if schedule.frequency == ScheduleFrequency.HOURLY:
            # Next hour
            schedule.next_run_at = now.replace(
                minute=0, second=0, microsecond=0
            ) + timedelta(hours=1)

        elif schedule.frequency == ScheduleFrequency.DAILY:
            # Parse time
            hour, minute = map(int, schedule.time_of_day.split(":"))
            next_run = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if next_run <= now:
                next_run += timedelta(days=1)
            schedule.next_run_at = next_run

        elif schedule.frequency == ScheduleFrequency.WEEKLY:
            hour, minute = map(int, schedule.time_of_day.split(":"))
            days_ahead = schedule.day_of_week - now.weekday()
            if days_ahead < 0:
                days_ahead += 7
            next_run = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            next_run += timedelta(days=days_ahead)
            if next_run <= now:
                next_run += timedelta(weeks=1)
            schedule.next_run_at = next_run

        elif schedule.frequency == ScheduleFrequency.MONTHLY:
            hour, minute = map(int, schedule.time_of_day.split(":"))
            next_run = now.replace(
                day=min(schedule.day_of_month, 28),
                hour=hour, minute=minute, second=0, microsecond=0
            )
            if next_run <= now:
                if now.month == 12:
                    next_run = next_run.replace(year=now.year + 1, month=1)
                else:
                    next_run = next_run.replace(month=now.month + 1)
            schedule.next_run_at = next_run

    def get_due_backups(self) -> List[Dict[str, Any]]:
        """Get backups that are due to run."""
        now = datetime.utcnow()
        due = []

        for policy_id, schedule in self._schedules.items():
            policy = self._policies.get(policy_id)
            if not policy or not policy.is_enabled:
                continue

            if schedule.next_run_at and schedule.next_run_at <= now:
                for target_id in policy.target_ids:
                    due.append({
                        "policy_id": policy_id,
                        "target_id": target_id,
                        "schedule": schedule,
                        "backup_type": self._determine_backup_type(schedule),
                    })

        return due

    def _determine_backup_type(self, schedule: BackupSchedule) -> BackupType:
        """Determine backup type based on schedule."""
        if not schedule.last_run_at:
            return BackupType.FULL

        days_since_full = (datetime.utcnow() - schedule.last_run_at).days

        if days_since_full >= schedule.full_backup_frequency:
            return BackupType.FULL

        return schedule.backup_type

    def mark_completed(self, policy_id: str, schedule: BackupSchedule):
        """Mark backup as completed and schedule next."""
        schedule.last_run_at = datetime.utcnow()
        self._calculate_next_run(schedule)
        logger.info(f"Backup completed for policy {policy_id}, next run at {schedule.next_run_at}")

    def get_schedule_status(self) -> Dict[str, Any]:
        """Get status of all schedules."""
        statuses = []

        for policy_id, schedule in self._schedules.items():
            policy = self._policies.get(policy_id)
            statuses.append({
                "policy_id": policy_id,
                "policy_name": policy.name if policy else "Unknown",
                "frequency": schedule.frequency.value,
                "is_enabled": schedule.is_enabled,
                "last_run_at": schedule.last_run_at.isoformat() if schedule.last_run_at else None,
                "next_run_at": schedule.next_run_at.isoformat() if schedule.next_run_at else None,
            })

        return {
            "schedules": statuses,
            "total_policies": len(self._policies),
            "enabled_policies": len([p for p in self._policies.values() if p.is_enabled]),
        }


class RetentionEnforcer:
    """
    Enforces backup retention policies.
    """

    def __init__(self):
        self._policies: Dict[str, RetentionPolicy] = {}

    def add_policy(self, policy: RetentionPolicy):
        """Add a retention policy."""
        self._policies[policy.id] = policy

    def get_expired_backups(
        self,
        backups: List[Any],
        policy_id: str,
    ) -> List[str]:
        """Get list of backup IDs that should be deleted."""
        policy = self._policies.get(policy_id)
        if not policy:
            return []

        now = datetime.utcnow()
        expired = []

        # Group by time period
        hourly = []
        daily = []
        weekly = []
        monthly = []
        yearly = []

        for backup in backups:
            age_days = (now - backup.created_at).days

            if age_days < 1:
                hourly.append(backup)
            elif age_days < 7:
                daily.append(backup)
            elif age_days < 30:
                weekly.append(backup)
            elif age_days < 365:
                monthly.append(backup)
            else:
                yearly.append(backup)

        # Enforce limits
        def mark_expired(backup_list: List, keep_count: int):
            sorted_backups = sorted(
                backup_list,
                key=lambda b: b.created_at,
                reverse=True
            )
            for backup in sorted_backups[keep_count:]:
                if (now - backup.created_at).days >= policy.min_retention_days:
                    expired.append(backup.id)

        mark_expired(hourly, policy.keep_hourly)
        mark_expired(daily, policy.keep_daily)
        mark_expired(weekly, policy.keep_weekly)
        mark_expired(monthly, policy.keep_monthly)
        mark_expired(yearly, policy.keep_yearly)

        return expired

    def calculate_retention_summary(
        self,
        backups: List[Any],
    ) -> Dict[str, Any]:
        """Calculate retention summary."""
        now = datetime.utcnow()

        by_age = {
            "hourly": 0,
            "daily": 0,
            "weekly": 0,
            "monthly": 0,
            "yearly": 0,
        }

        total_size = 0

        for backup in backups:
            age_days = (now - backup.created_at).days
            total_size += backup.size_bytes

            if age_days < 1:
                by_age["hourly"] += 1
            elif age_days < 7:
                by_age["daily"] += 1
            elif age_days < 30:
                by_age["weekly"] += 1
            elif age_days < 365:
                by_age["monthly"] += 1
            else:
                by_age["yearly"] += 1

        return {
            "total_backups": len(backups),
            "by_age": by_age,
            "total_size_gb": round(total_size / (1024 ** 3), 2),
        }
