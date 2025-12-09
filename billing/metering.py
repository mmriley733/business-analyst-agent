"""
Usage Metering
Owner: Dev (Coder Agent)

Track and aggregate usage for billing.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, List, Optional

from .models import UsageRecord, UsageType

logger = logging.getLogger(__name__)


@dataclass
class MeteringConfig:
    """Configuration for metering."""
    # Batching
    batch_size: int = 100
    flush_interval_seconds: int = 60

    # Retention
    retention_days: int = 90

    # Precision
    quantity_precision: int = 6

    # Real-time
    enable_realtime_aggregation: bool = True

    # Callbacks
    on_threshold_reached: Optional[Callable[[str, UsageType, float], None]] = None


@dataclass
class UsageReport:
    """Usage report for a period."""
    organization_id: str = ""
    period_start: datetime = field(default_factory=datetime.utcnow)
    period_end: datetime = field(default_factory=datetime.utcnow)

    # Totals by type
    by_type: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    # Totals
    total_quantity: float = 0.0
    total_cost: float = 0.0

    # Breakdown
    by_user: Dict[str, float] = field(default_factory=dict)
    by_agent: Dict[str, float] = field(default_factory=dict)
    by_day: Dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "organization_id": self.organization_id,
            "period_start": self.period_start.isoformat(),
            "period_end": self.period_end.isoformat(),
            "by_type": self.by_type,
            "total_quantity": self.total_quantity,
            "total_cost": self.total_cost,
            "by_user": self.by_user,
            "by_agent": self.by_agent,
        }


class UsageMeter:
    """
    Tracks usage events for billing.

    Features:
    - Real-time tracking
    - Batching for efficiency
    - Aggregation
    """

    def __init__(self, config: MeteringConfig = None):
        self.config = config or MeteringConfig()

        self._buffer: List[UsageRecord] = []
        self._records: List[UsageRecord] = []
        self._aggregates: Dict[str, Dict[str, float]] = {}  # org_id -> {type: total}
        self._last_flush: datetime = datetime.utcnow()

    def record(
        self,
        usage_type: UsageType,
        quantity: float,
        organization_id: str,
        user_id: str = "",
        agent_id: str = "",
        metadata: Dict[str, Any] = None,
    ) -> UsageRecord:
        """Record a usage event."""
        record = UsageRecord(
            usage_type=usage_type,
            quantity=round(quantity, self.config.quantity_precision),
            organization_id=organization_id,
            user_id=user_id,
            agent_id=agent_id,
            metadata=metadata or {},
        )

        self._buffer.append(record)

        # Update real-time aggregates
        if self.config.enable_realtime_aggregation:
            self._update_aggregate(record)

        # Check if should flush
        if len(self._buffer) >= self.config.batch_size:
            self.flush()

        return record

    def record_tokens(
        self,
        input_tokens: int,
        output_tokens: int,
        organization_id: str,
        **kwargs,
    ) -> List[UsageRecord]:
        """Convenience method to record token usage."""
        records = []

        if input_tokens > 0:
            records.append(self.record(
                usage_type=UsageType.TOKEN_INPUT,
                quantity=input_tokens,
                organization_id=organization_id,
                **kwargs,
            ))

        if output_tokens > 0:
            records.append(self.record(
                usage_type=UsageType.TOKEN_OUTPUT,
                quantity=output_tokens,
                organization_id=organization_id,
                **kwargs,
            ))

        return records

    def record_api_call(
        self,
        organization_id: str,
        endpoint: str = "",
        **kwargs,
    ) -> UsageRecord:
        """Record an API call."""
        return self.record(
            usage_type=UsageType.API_CALL,
            quantity=1,
            organization_id=organization_id,
            metadata={"endpoint": endpoint},
            **kwargs,
        )

    def _update_aggregate(self, record: UsageRecord):
        """Update real-time aggregate."""
        org_id = record.organization_id
        type_key = record.usage_type.value

        if org_id not in self._aggregates:
            self._aggregates[org_id] = {}

        if type_key not in self._aggregates[org_id]:
            self._aggregates[org_id][type_key] = 0.0

        self._aggregates[org_id][type_key] += record.quantity

    def flush(self):
        """Flush buffer to storage."""
        if not self._buffer:
            return

        self._records.extend(self._buffer)
        logger.debug(f"Flushed {len(self._buffer)} usage records")

        self._buffer = []
        self._last_flush = datetime.utcnow()

    def get_aggregate(
        self,
        organization_id: str,
        usage_type: UsageType = None,
    ) -> Dict[str, float]:
        """Get current aggregates for organization."""
        org_agg = self._aggregates.get(organization_id, {})

        if usage_type:
            return {usage_type.value: org_agg.get(usage_type.value, 0.0)}

        return org_agg

    def get_records(
        self,
        organization_id: str = None,
        usage_type: UsageType = None,
        start_time: datetime = None,
        end_time: datetime = None,
        limit: int = 1000,
    ) -> List[UsageRecord]:
        """Get usage records with filtering."""
        # Include buffered records
        all_records = self._records + self._buffer

        # Filter
        if organization_id:
            all_records = [r for r in all_records if r.organization_id == organization_id]

        if usage_type:
            all_records = [r for r in all_records if r.usage_type == usage_type]

        if start_time:
            all_records = [r for r in all_records if r.timestamp >= start_time]

        if end_time:
            all_records = [r for r in all_records if r.timestamp <= end_time]

        return all_records[-limit:]

    def get_stats(self) -> Dict[str, Any]:
        """Get metering statistics."""
        return {
            "buffer_size": len(self._buffer),
            "total_records": len(self._records),
            "organizations_tracked": len(self._aggregates),
            "last_flush": self._last_flush.isoformat(),
        }


class UsageAggregator:
    """
    Aggregates usage data for reporting.
    """

    def __init__(self, meter: UsageMeter):
        self.meter = meter

    def aggregate(
        self,
        organization_id: str,
        start_time: datetime,
        end_time: datetime,
    ) -> UsageReport:
        """Aggregate usage for a period."""
        records = self.meter.get_records(
            organization_id=organization_id,
            start_time=start_time,
            end_time=end_time,
            limit=100000,
        )

        report = UsageReport(
            organization_id=organization_id,
            period_start=start_time,
            period_end=end_time,
        )

        for record in records:
            type_key = record.usage_type.value

            # By type
            if type_key not in report.by_type:
                report.by_type[type_key] = {
                    "quantity": 0.0,
                    "cost": 0.0,
                    "count": 0,
                }
            report.by_type[type_key]["quantity"] += record.quantity
            report.by_type[type_key]["cost"] += record.total_price
            report.by_type[type_key]["count"] += 1

            # Totals
            report.total_quantity += record.quantity
            report.total_cost += record.total_price

            # By user
            if record.user_id:
                report.by_user[record.user_id] = report.by_user.get(record.user_id, 0.0) + record.quantity

            # By agent
            if record.agent_id:
                report.by_agent[record.agent_id] = report.by_agent.get(record.agent_id, 0.0) + record.quantity

            # By day
            day_key = record.timestamp.strftime("%Y-%m-%d")
            report.by_day[day_key] = report.by_day.get(day_key, 0.0) + record.quantity

        return report

    def get_daily_totals(
        self,
        organization_id: str,
        days: int = 30,
    ) -> List[Dict[str, Any]]:
        """Get daily usage totals."""
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(days=days)

        report = self.aggregate(organization_id, start_time, end_time)

        # Build daily list
        daily = []
        current = start_time
        while current <= end_time:
            day_key = current.strftime("%Y-%m-%d")
            daily.append({
                "date": day_key,
                "quantity": report.by_day.get(day_key, 0.0),
            })
            current += timedelta(days=1)

        return daily

    def get_top_users(
        self,
        organization_id: str,
        start_time: datetime,
        end_time: datetime,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Get top users by usage."""
        report = self.aggregate(organization_id, start_time, end_time)

        sorted_users = sorted(
            report.by_user.items(),
            key=lambda x: x[1],
            reverse=True
        )

        return [
            {"user_id": user_id, "quantity": quantity}
            for user_id, quantity in sorted_users[:limit]
        ]

    def get_top_agents(
        self,
        organization_id: str,
        start_time: datetime,
        end_time: datetime,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Get top agents by usage."""
        report = self.aggregate(organization_id, start_time, end_time)

        sorted_agents = sorted(
            report.by_agent.items(),
            key=lambda x: x[1],
            reverse=True
        )

        return [
            {"agent_id": agent_id, "quantity": quantity}
            for agent_id, quantity in sorted_agents[:limit]
        ]


class RealTimeMeter:
    """
    Real-time usage metering with thresholds.
    """

    def __init__(self, meter: UsageMeter):
        self.meter = meter
        self._thresholds: Dict[str, Dict[str, float]] = {}  # org_id -> {type: threshold}
        self._alerts_sent: Dict[str, set] = {}  # org_id -> set of type_threshold

    def set_threshold(
        self,
        organization_id: str,
        usage_type: UsageType,
        threshold: float,
    ):
        """Set usage threshold for alerting."""
        if organization_id not in self._thresholds:
            self._thresholds[organization_id] = {}

        self._thresholds[organization_id][usage_type.value] = threshold

    def check_thresholds(self, organization_id: str) -> List[Dict[str, Any]]:
        """Check if any thresholds are exceeded."""
        breaches = []

        if organization_id not in self._thresholds:
            return breaches

        current = self.meter.get_aggregate(organization_id)

        for type_key, threshold in self._thresholds[organization_id].items():
            current_value = current.get(type_key, 0.0)

            if current_value >= threshold:
                alert_key = f"{type_key}_{threshold}"

                if organization_id not in self._alerts_sent:
                    self._alerts_sent[organization_id] = set()

                if alert_key not in self._alerts_sent[organization_id]:
                    breaches.append({
                        "usage_type": type_key,
                        "threshold": threshold,
                        "current": current_value,
                        "percentage": (current_value / threshold * 100) if threshold > 0 else 0,
                    })
                    self._alerts_sent[organization_id].add(alert_key)

        return breaches

    def reset_alerts(self, organization_id: str):
        """Reset alert tracking for new period."""
        if organization_id in self._alerts_sent:
            self._alerts_sent[organization_id].clear()

    def get_current_usage(
        self,
        organization_id: str,
    ) -> Dict[str, Any]:
        """Get current usage with threshold status."""
        current = self.meter.get_aggregate(organization_id)
        thresholds = self._thresholds.get(organization_id, {})

        result = {}
        for type_key, value in current.items():
            threshold = thresholds.get(type_key)
            result[type_key] = {
                "current": value,
                "threshold": threshold,
                "percentage": (value / threshold * 100) if threshold else None,
                "exceeded": value >= threshold if threshold else False,
            }

        return result
