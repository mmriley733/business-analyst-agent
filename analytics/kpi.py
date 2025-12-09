"""
KPI Tracking

Key Performance Indicator tracking and alerting.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Union
from datetime import datetime, timedelta
from enum import Enum
import uuid
import asyncio


class KPIType(Enum):
    """Types of KPIs."""
    COUNTER = "counter"        # Cumulative count
    GAUGE = "gauge"            # Point-in-time value
    RATE = "rate"              # Rate of change
    RATIO = "ratio"            # Ratio of two values
    PERCENTAGE = "percentage"  # Percentage value
    CURRENCY = "currency"      # Monetary value


class TrendDirection(Enum):
    """Direction of KPI trend."""
    UP = "up"
    DOWN = "down"
    STABLE = "stable"
    VOLATILE = "volatile"


class ThresholdOperator(Enum):
    """Operators for threshold comparison."""
    GREATER_THAN = "gt"
    LESS_THAN = "lt"
    GREATER_EQUAL = "gte"
    LESS_EQUAL = "lte"
    EQUALS = "eq"
    NOT_EQUALS = "neq"
    BETWEEN = "between"
    OUTSIDE = "outside"


class AlertSeverity(Enum):
    """Severity levels for KPI alerts."""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class KPIThreshold:
    """Threshold configuration for KPI alerting."""
    id: str
    name: str
    operator: ThresholdOperator
    value: float
    upper_value: Optional[float] = None  # For BETWEEN/OUTSIDE
    severity: AlertSeverity = AlertSeverity.WARNING
    enabled: bool = True

    # Cooldown to prevent alert spam
    cooldown_minutes: int = 60
    last_triggered: Optional[datetime] = None

    def check(self, kpi_value: float) -> bool:
        """Check if threshold is breached."""
        if self.operator == ThresholdOperator.GREATER_THAN:
            return kpi_value > self.value
        elif self.operator == ThresholdOperator.LESS_THAN:
            return kpi_value < self.value
        elif self.operator == ThresholdOperator.GREATER_EQUAL:
            return kpi_value >= self.value
        elif self.operator == ThresholdOperator.LESS_EQUAL:
            return kpi_value <= self.value
        elif self.operator == ThresholdOperator.EQUALS:
            return kpi_value == self.value
        elif self.operator == ThresholdOperator.NOT_EQUALS:
            return kpi_value != self.value
        elif self.operator == ThresholdOperator.BETWEEN:
            return self.value <= kpi_value <= (self.upper_value or self.value)
        elif self.operator == ThresholdOperator.OUTSIDE:
            return kpi_value < self.value or kpi_value > (self.upper_value or self.value)
        return False

    def can_trigger(self) -> bool:
        """Check if threshold can trigger (cooldown check)."""
        if not self.last_triggered:
            return True
        cooldown = timedelta(minutes=self.cooldown_minutes)
        return datetime.now() - self.last_triggered >= cooldown


@dataclass
class KPIAlert:
    """An alert triggered by a KPI threshold."""
    id: str
    kpi_id: str
    kpi_name: str
    threshold_id: str
    threshold_name: str

    # Values
    current_value: float
    threshold_value: float
    severity: AlertSeverity

    # Timing
    triggered_at: datetime = field(default_factory=datetime.now)
    acknowledged_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None

    # Context
    message: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "kpi_id": self.kpi_id,
            "kpi_name": self.kpi_name,
            "threshold_name": self.threshold_name,
            "current_value": self.current_value,
            "threshold_value": self.threshold_value,
            "severity": self.severity.value,
            "triggered_at": self.triggered_at.isoformat(),
            "acknowledged_at": self.acknowledged_at.isoformat() if self.acknowledged_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "message": self.message,
        }


@dataclass
class KPIValue:
    """A recorded KPI value."""
    value: float
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class KPI:
    """A Key Performance Indicator."""
    id: str
    name: str
    description: str = ""
    kpi_type: KPIType = KPIType.GAUGE

    # Current value
    current_value: float = 0.0
    previous_value: Optional[float] = None

    # Formatting
    format_string: str = "{value:.2f}"
    unit: str = ""
    prefix: str = ""

    # Target
    target_value: Optional[float] = None
    target_direction: str = "up"  # up = higher is better, down = lower is better

    # Thresholds
    thresholds: List[KPIThreshold] = field(default_factory=list)

    # History
    history: List[KPIValue] = field(default_factory=list)
    history_limit: int = 1000

    # Metadata
    category: str = ""
    tags: List[str] = field(default_factory=list)
    owner: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def record(self, value: float, metadata: Optional[Dict[str, Any]] = None) -> None:
        """Record a new value."""
        self.previous_value = self.current_value
        self.current_value = value
        self.updated_at = datetime.now()

        # Add to history
        self.history.append(KPIValue(
            value=value,
            timestamp=datetime.now(),
            metadata=metadata or {}
        ))

        # Trim history
        if len(self.history) > self.history_limit:
            self.history = self.history[-self.history_limit:]

    @property
    def formatted_value(self) -> str:
        """Get formatted value string."""
        formatted = self.format_string.format(value=self.current_value)
        return f"{self.prefix}{formatted}{self.unit}"

    @property
    def change(self) -> Optional[float]:
        """Get change from previous value."""
        if self.previous_value is None:
            return None
        return self.current_value - self.previous_value

    @property
    def change_percent(self) -> Optional[float]:
        """Get percentage change from previous value."""
        if self.previous_value is None or self.previous_value == 0:
            return None
        return ((self.current_value - self.previous_value) / abs(self.previous_value)) * 100

    @property
    def trend(self) -> TrendDirection:
        """Get trend direction."""
        if len(self.history) < 3:
            return TrendDirection.STABLE

        recent = [v.value for v in self.history[-5:]]
        diffs = [recent[i+1] - recent[i] for i in range(len(recent)-1)]

        if all(d > 0 for d in diffs):
            return TrendDirection.UP
        elif all(d < 0 for d in diffs):
            return TrendDirection.DOWN
        elif max(abs(d) for d in diffs) > abs(sum(diffs) / len(diffs)) * 2:
            return TrendDirection.VOLATILE
        else:
            return TrendDirection.STABLE

    @property
    def target_progress(self) -> Optional[float]:
        """Get progress toward target as percentage."""
        if self.target_value is None:
            return None

        if self.target_direction == "up":
            return min(100, (self.current_value / self.target_value) * 100)
        else:
            return min(100, (self.target_value / self.current_value) * 100) if self.current_value > 0 else 100

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "type": self.kpi_type.value,
            "current_value": self.current_value,
            "formatted_value": self.formatted_value,
            "change": self.change,
            "change_percent": self.change_percent,
            "trend": self.trend.value,
            "target_value": self.target_value,
            "target_progress": self.target_progress,
            "category": self.category,
            "tags": self.tags,
            "updated_at": self.updated_at.isoformat(),
        }


class KPITracker:
    """
    Tracks and manages KPIs.

    Features:
    - KPI registration and updates
    - Threshold monitoring
    - Alert generation
    - Historical analysis
    """

    def __init__(self, alert_handler: Optional[Callable[[KPIAlert], None]] = None):
        self.alert_handler = alert_handler
        self._kpis: Dict[str, KPI] = {}
        self._alerts: List[KPIAlert] = []
        self._running = False
        self._lock = asyncio.Lock()

    async def start(self) -> None:
        """Start the KPI tracker."""
        self._running = True
        asyncio.create_task(self._monitor_loop())

    async def stop(self) -> None:
        """Stop the KPI tracker."""
        self._running = False

    def register_kpi(self, kpi: KPI) -> KPI:
        """Register a new KPI."""
        self._kpis[kpi.id] = kpi
        return kpi

    def create_kpi(
        self,
        name: str,
        kpi_type: KPIType = KPIType.GAUGE,
        description: str = "",
        unit: str = "",
        target: Optional[float] = None,
        category: str = "",
        tags: Optional[List[str]] = None
    ) -> KPI:
        """Create and register a new KPI."""
        kpi = KPI(
            id=str(uuid.uuid4()),
            name=name,
            description=description,
            kpi_type=kpi_type,
            unit=unit,
            target_value=target,
            category=category,
            tags=tags or []
        )
        return self.register_kpi(kpi)

    def get_kpi(self, kpi_id: str) -> Optional[KPI]:
        """Get a KPI by ID."""
        return self._kpis.get(kpi_id)

    def get_kpi_by_name(self, name: str) -> Optional[KPI]:
        """Get a KPI by name."""
        for kpi in self._kpis.values():
            if kpi.name == name:
                return kpi
        return None

    async def record_value(
        self,
        kpi_id: str,
        value: float,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[List[KPIAlert]]:
        """Record a value for a KPI and check thresholds."""
        async with self._lock:
            kpi = self._kpis.get(kpi_id)
            if not kpi:
                return None

            kpi.record(value, metadata)

            # Check thresholds
            alerts = self._check_thresholds(kpi)

            # Handle alerts
            for alert in alerts:
                self._alerts.append(alert)
                if self.alert_handler:
                    try:
                        if asyncio.iscoroutinefunction(self.alert_handler):
                            await self.alert_handler(alert)
                        else:
                            self.alert_handler(alert)
                    except Exception:
                        pass

            return alerts if alerts else None

    def add_threshold(
        self,
        kpi_id: str,
        name: str,
        operator: ThresholdOperator,
        value: float,
        severity: AlertSeverity = AlertSeverity.WARNING,
        upper_value: Optional[float] = None
    ) -> Optional[KPIThreshold]:
        """Add a threshold to a KPI."""
        kpi = self._kpis.get(kpi_id)
        if not kpi:
            return None

        threshold = KPIThreshold(
            id=str(uuid.uuid4()),
            name=name,
            operator=operator,
            value=value,
            upper_value=upper_value,
            severity=severity
        )

        kpi.thresholds.append(threshold)
        return threshold

    def _check_thresholds(self, kpi: KPI) -> List[KPIAlert]:
        """Check all thresholds for a KPI."""
        alerts = []

        for threshold in kpi.thresholds:
            if not threshold.enabled:
                continue

            if not threshold.can_trigger():
                continue

            if threshold.check(kpi.current_value):
                alert = KPIAlert(
                    id=str(uuid.uuid4()),
                    kpi_id=kpi.id,
                    kpi_name=kpi.name,
                    threshold_id=threshold.id,
                    threshold_name=threshold.name,
                    current_value=kpi.current_value,
                    threshold_value=threshold.value,
                    severity=threshold.severity,
                    message=f"{kpi.name} ({kpi.formatted_value}) breached threshold: {threshold.name}"
                )

                alerts.append(alert)
                threshold.last_triggered = datetime.now()

        return alerts

    async def _monitor_loop(self) -> None:
        """Periodic monitoring loop."""
        while self._running:
            try:
                await asyncio.sleep(60)  # Check every minute
                # Could add periodic threshold checks here
            except asyncio.CancelledError:
                break
            except Exception:
                pass

    def list_kpis(
        self,
        category: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> List[KPI]:
        """List KPIs with optional filtering."""
        results = []

        for kpi in self._kpis.values():
            if category and kpi.category != category:
                continue
            if tags and not any(t in kpi.tags for t in tags):
                continue
            results.append(kpi)

        return results

    def get_alerts(
        self,
        kpi_id: Optional[str] = None,
        severity: Optional[AlertSeverity] = None,
        unresolved_only: bool = False
    ) -> List[KPIAlert]:
        """Get alerts with optional filtering."""
        results = []

        for alert in self._alerts:
            if kpi_id and alert.kpi_id != kpi_id:
                continue
            if severity and alert.severity != severity:
                continue
            if unresolved_only and alert.resolved_at:
                continue
            results.append(alert)

        return results

    def acknowledge_alert(self, alert_id: str) -> bool:
        """Acknowledge an alert."""
        for alert in self._alerts:
            if alert.id == alert_id:
                alert.acknowledged_at = datetime.now()
                return True
        return False

    def resolve_alert(self, alert_id: str) -> bool:
        """Resolve an alert."""
        for alert in self._alerts:
            if alert.id == alert_id:
                alert.resolved_at = datetime.now()
                return True
        return False

    def get_dashboard_data(self) -> Dict[str, Any]:
        """Get summary data for KPI dashboard."""
        kpis_by_category: Dict[str, List[Dict]] = {}

        for kpi in self._kpis.values():
            category = kpi.category or "Uncategorized"
            if category not in kpis_by_category:
                kpis_by_category[category] = []
            kpis_by_category[category].append(kpi.to_dict())

        active_alerts = [a.to_dict() for a in self._alerts if not a.resolved_at]

        return {
            "total_kpis": len(self._kpis),
            "kpis_by_category": kpis_by_category,
            "active_alerts": len(active_alerts),
            "alerts": active_alerts[:10],  # Latest 10
            "categories": list(kpis_by_category.keys()),
        }

    def calculate_statistics(self, kpi_id: str, period_hours: int = 24) -> Dict[str, Any]:
        """Calculate statistics for a KPI over a period."""
        kpi = self._kpis.get(kpi_id)
        if not kpi:
            return {}

        cutoff = datetime.now() - timedelta(hours=period_hours)
        values = [v.value for v in kpi.history if v.timestamp > cutoff]

        if not values:
            return {}

        import statistics as stats

        return {
            "count": len(values),
            "min": min(values),
            "max": max(values),
            "mean": stats.mean(values),
            "median": stats.median(values),
            "std_dev": stats.stdev(values) if len(values) > 1 else 0,
            "first_value": values[0],
            "last_value": values[-1],
            "change": values[-1] - values[0],
            "change_percent": ((values[-1] - values[0]) / abs(values[0]) * 100) if values[0] != 0 else 0,
        }


# Global KPI tracker
kpi_tracker = KPITracker()
