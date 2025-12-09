"""
Escalation Management
Owner: Dev (Coder Agent)

Alert escalation and on-call scheduling.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional

from .models import (
    Alert,
    AlertState,
    AlertSeverity,
    EscalationPolicy,
    EscalationLevel,
    Notification,
    NotificationChannel,
    NotificationPriority,
)

logger = logging.getLogger(__name__)


class DayOfWeek(str, Enum):
    """Days of the week."""
    MONDAY = "monday"
    TUESDAY = "tuesday"
    WEDNESDAY = "wednesday"
    THURSDAY = "thursday"
    FRIDAY = "friday"
    SATURDAY = "saturday"
    SUNDAY = "sunday"


@dataclass
class OnCallShift:
    """An on-call shift."""
    id: str = ""
    user_id: str = ""

    # Schedule
    start_time: datetime = field(default_factory=datetime.utcnow)
    end_time: datetime = field(default_factory=datetime.utcnow)

    # Recurrence
    is_recurring: bool = False
    recurrence_days: List[DayOfWeek] = field(default_factory=list)

    # Override
    is_override: bool = False
    original_user_id: Optional[str] = None


@dataclass
class OnCallSchedule:
    """On-call schedule configuration."""
    id: str = ""
    name: str = ""
    team_id: str = ""

    # Schedule type
    schedule_type: str = "rotation"  # rotation, fixed, custom
    rotation_interval_days: int = 7

    # Members
    members: List[str] = field(default_factory=list)  # Ordered for rotation

    # Shifts
    shifts: List[OnCallShift] = field(default_factory=list)

    # Settings
    handoff_time: str = "09:00"  # HH:MM
    timezone: str = "UTC"

    # Current state
    current_on_call: Optional[str] = None
    rotation_start: Optional[datetime] = None

    def get_current_on_call(self, at_time: datetime = None) -> Optional[str]:
        """Get current on-call user."""
        at_time = at_time or datetime.utcnow()

        # Check for overrides first
        for shift in self.shifts:
            if shift.is_override and shift.start_time <= at_time < shift.end_time:
                return shift.user_id

        # Check regular shifts
        for shift in self.shifts:
            if not shift.is_override and shift.start_time <= at_time < shift.end_time:
                return shift.user_id

        # Fall back to rotation calculation
        if self.schedule_type == "rotation" and self.members and self.rotation_start:
            days_since_start = (at_time - self.rotation_start).days
            rotation_index = (days_since_start // self.rotation_interval_days) % len(self.members)
            return self.members[rotation_index]

        return self.current_on_call

    def get_next_on_call(self, after_time: datetime = None) -> Optional[str]:
        """Get next on-call user after current rotation."""
        after_time = after_time or datetime.utcnow()
        current = self.get_current_on_call(after_time)

        if not current or not self.members:
            return None

        try:
            current_idx = self.members.index(current)
            next_idx = (current_idx + 1) % len(self.members)
            return self.members[next_idx]
        except ValueError:
            return self.members[0] if self.members else None


@dataclass
class EscalationChain:
    """A chain of escalations for an alert."""
    alert_id: str = ""
    policy_id: str = ""

    # Current state
    current_level: int = 0
    started_at: datetime = field(default_factory=datetime.utcnow)
    last_escalation_at: Optional[datetime] = None

    # History
    notifications_sent: List[str] = field(default_factory=list)
    escalation_times: List[datetime] = field(default_factory=list)

    # Status
    is_acknowledged: bool = False
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime] = None


class EscalationManager:
    """
    Manages alert escalation.

    Features:
    - Escalation policies
    - On-call schedules
    - Automatic escalation
    - Acknowledgment tracking
    """

    def __init__(self):
        self._policies: Dict[str, EscalationPolicy] = {}
        self._schedules: Dict[str, OnCallSchedule] = {}
        self._active_chains: Dict[str, EscalationChain] = {}  # alert_id -> chain
        self._default_policy_id: Optional[str] = None

    def add_policy(self, policy: EscalationPolicy):
        """Add an escalation policy."""
        self._policies[policy.id] = policy

        if not self._default_policy_id:
            self._default_policy_id = policy.id

        logger.info(f"Added escalation policy: {policy.name}")

    def get_policy(self, policy_id: str) -> Optional[EscalationPolicy]:
        """Get an escalation policy."""
        return self._policies.get(policy_id)

    def set_default_policy(self, policy_id: str):
        """Set the default escalation policy."""
        if policy_id in self._policies:
            self._default_policy_id = policy_id

    def add_schedule(self, schedule: OnCallSchedule):
        """Add an on-call schedule."""
        self._schedules[schedule.id] = schedule
        logger.info(f"Added on-call schedule: {schedule.name}")

    def get_schedule(self, schedule_id: str) -> Optional[OnCallSchedule]:
        """Get an on-call schedule."""
        return self._schedules.get(schedule_id)

    def start_escalation(
        self,
        alert: Alert,
        policy_id: str = None,
    ) -> EscalationChain:
        """Start escalation for an alert."""
        policy_id = policy_id or self._default_policy_id

        chain = EscalationChain(
            alert_id=alert.id,
            policy_id=policy_id,
        )

        self._active_chains[alert.id] = chain
        logger.info(f"Started escalation for alert {alert.id}")

        return chain

    def get_escalation_targets(
        self,
        alert: Alert,
        chain: EscalationChain = None,
    ) -> List[Dict[str, Any]]:
        """Get current escalation targets for an alert."""
        chain = chain or self._active_chains.get(alert.id)
        if not chain:
            return []

        policy = self._policies.get(chain.policy_id)
        if not policy or chain.current_level >= len(policy.levels):
            return []

        level = policy.levels[chain.current_level]
        targets = []

        # Add specific users
        for user_id in level.notify_user_ids:
            targets.append({
                "type": "user",
                "user_id": user_id,
                "channels": level.notify_channels or [NotificationChannel.EMAIL],
            })

        # Add team on-call
        for team_id in level.notify_team_ids:
            schedule = self._get_team_schedule(team_id)
            if schedule:
                on_call = schedule.get_current_on_call()
                if on_call:
                    targets.append({
                        "type": "on_call",
                        "user_id": on_call,
                        "team_id": team_id,
                        "channels": level.notify_channels or [NotificationChannel.EMAIL],
                    })

        return targets

    def _get_team_schedule(self, team_id: str) -> Optional[OnCallSchedule]:
        """Get schedule for a team."""
        for schedule in self._schedules.values():
            if schedule.team_id == team_id:
                return schedule
        return None

    def should_escalate(
        self,
        alert: Alert,
    ) -> bool:
        """Check if alert should escalate to next level."""
        chain = self._active_chains.get(alert.id)
        if not chain or chain.is_acknowledged:
            return False

        policy = self._policies.get(chain.policy_id)
        if not policy:
            return False

        if chain.current_level >= len(policy.levels):
            return False

        current_level = policy.levels[chain.current_level]

        # Check time since last escalation
        last_time = chain.last_escalation_at or chain.started_at
        elapsed = (datetime.utcnow() - last_time).total_seconds() / 60

        return elapsed >= current_level.delay_minutes

    def escalate(
        self,
        alert: Alert,
    ) -> Optional[EscalationChain]:
        """Escalate alert to next level."""
        chain = self._active_chains.get(alert.id)
        if not chain:
            chain = self.start_escalation(alert)

        policy = self._policies.get(chain.policy_id)
        if not policy:
            return None

        if chain.current_level < len(policy.levels):
            chain.current_level += 1
            chain.last_escalation_at = datetime.utcnow()
            chain.escalation_times.append(datetime.utcnow())
            alert.escalation_level = chain.current_level

            logger.info(
                f"Escalated alert {alert.id} to level {chain.current_level}"
            )

        return chain

    def acknowledge(
        self,
        alert_id: str,
        user_id: str,
    ) -> bool:
        """Acknowledge an escalation."""
        chain = self._active_chains.get(alert_id)
        if not chain:
            return False

        chain.is_acknowledged = True
        chain.acknowledged_by = user_id
        chain.acknowledged_at = datetime.utcnow()

        logger.info(f"Escalation for alert {alert_id} acknowledged by {user_id}")
        return True

    def resolve(self, alert_id: str):
        """Resolve an escalation when alert resolves."""
        if alert_id in self._active_chains:
            del self._active_chains[alert_id]
            logger.info(f"Escalation for alert {alert_id} resolved")

    def get_active_escalations(self) -> List[EscalationChain]:
        """Get all active escalations."""
        return list(self._active_chains.values())

    def create_escalation_notifications(
        self,
        alert: Alert,
        chain: EscalationChain,
    ) -> List[Notification]:
        """Create notifications for current escalation level."""
        targets = self.get_escalation_targets(alert, chain)
        notifications = []

        severity_to_priority = {
            AlertSeverity.INFO: NotificationPriority.LOW,
            AlertSeverity.WARNING: NotificationPriority.NORMAL,
            AlertSeverity.ERROR: NotificationPriority.HIGH,
            AlertSeverity.CRITICAL: NotificationPriority.CRITICAL,
        }

        for target in targets:
            for channel in target.get("channels", [NotificationChannel.EMAIL]):
                notification = Notification(
                    title=f"[ESCALATION L{chain.current_level}] {alert.rule_name}",
                    message=(
                        f"Alert has been escalated to level {chain.current_level}.\n\n"
                        f"Alert: {alert.rule_name}\n"
                        f"Severity: {alert.severity.value}\n"
                        f"Current Value: {alert.current_value}\n"
                        f"Threshold: {alert.threshold_value}\n"
                        f"Started: {alert.started_at.isoformat()}\n"
                    ),
                    channel=channel,
                    priority=severity_to_priority.get(
                        alert.severity,
                        NotificationPriority.HIGH
                    ),
                    recipient_id=target["user_id"],
                    source_type="escalation",
                    source_id=alert.id,
                    metadata={
                        "alert_id": alert.id,
                        "escalation_level": chain.current_level,
                        "target_type": target["type"],
                    },
                )
                notifications.append(notification)

        return notifications

    def override_on_call(
        self,
        schedule_id: str,
        user_id: str,
        start_time: datetime,
        end_time: datetime,
    ) -> bool:
        """Create an on-call override."""
        schedule = self._schedules.get(schedule_id)
        if not schedule:
            return False

        original = schedule.get_current_on_call(start_time)

        shift = OnCallShift(
            id=f"override_{schedule_id}_{user_id}_{start_time.timestamp()}",
            user_id=user_id,
            start_time=start_time,
            end_time=end_time,
            is_override=True,
            original_user_id=original,
        )

        schedule.shifts.append(shift)
        logger.info(f"Created on-call override: {user_id} from {start_time} to {end_time}")

        return True

    def get_on_call_status(self, schedule_id: str) -> Dict[str, Any]:
        """Get current on-call status for a schedule."""
        schedule = self._schedules.get(schedule_id)
        if not schedule:
            return {"error": "Schedule not found"}

        current = schedule.get_current_on_call()
        next_user = schedule.get_next_on_call()

        # Calculate next handoff
        if schedule.rotation_start and schedule.rotation_interval_days:
            days_since_start = (datetime.utcnow() - schedule.rotation_start).days
            days_until_handoff = (
                schedule.rotation_interval_days -
                (days_since_start % schedule.rotation_interval_days)
            )
            next_handoff = datetime.utcnow() + timedelta(days=days_until_handoff)
        else:
            next_handoff = None

        return {
            "schedule_id": schedule_id,
            "schedule_name": schedule.name,
            "current_on_call": current,
            "next_on_call": next_user,
            "next_handoff": next_handoff.isoformat() if next_handoff else None,
            "team_size": len(schedule.members),
        }

    def get_stats(self) -> Dict[str, Any]:
        """Get escalation statistics."""
        active = list(self._active_chains.values())

        by_level = {}
        for chain in active:
            level = chain.current_level
            by_level[level] = by_level.get(level, 0) + 1

        return {
            "total_policies": len(self._policies),
            "total_schedules": len(self._schedules),
            "active_escalations": len(active),
            "acknowledged": len([c for c in active if c.is_acknowledged]),
            "by_level": by_level,
        }
