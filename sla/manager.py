"""
SLA Management & Monitoring
Owner: Nova (SRE Agent)

Define, track, and alert on Service Level Agreements and Objectives.
Implements SLI/SLO/SLA framework with error budget tracking.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
import threading
import time


class SLIType(Enum):
    """Types of Service Level Indicators."""
    AVAILABILITY = "availability"      # Uptime percentage
    LATENCY = "latency"               # Response time
    THROUGHPUT = "throughput"         # Requests per second
    ERROR_RATE = "error_rate"         # Percentage of errors
    SATURATION = "saturation"         # Resource utilization
    CORRECTNESS = "correctness"       # Data accuracy


class SLAStatus(Enum):
    """Status of an SLA."""
    HEALTHY = "healthy"           # Meeting all SLOs
    AT_RISK = "at_risk"          # Error budget low
    BREACHED = "breached"        # SLO not met
    UNKNOWN = "unknown"          # No data


@dataclass
class SLI:
    """
    Service Level Indicator - a metric that measures service performance.

    Example: "Percentage of requests completed in < 200ms"
    """
    id: str
    name: str
    description: str
    sli_type: SLIType
    unit: str  # "percent", "ms", "requests/sec"
    collector: Callable[[], float]  # Function to collect current value
    good_threshold: float  # Value considered "good"
    comparison: str = "gte"  # "gte", "lte", "eq" (good if value >= threshold, etc.)

    def collect(self) -> float:
        """Collect current SLI value."""
        try:
            return self.collector()
        except Exception:
            return -1.0  # Indicates collection failure

    def is_good(self, value: float) -> bool:
        """Check if value meets good threshold."""
        if self.comparison == "gte":
            return value >= self.good_threshold
        elif self.comparison == "lte":
            return value <= self.good_threshold
        elif self.comparison == "eq":
            return value == self.good_threshold
        return False


@dataclass
class SLO:
    """
    Service Level Objective - a target for an SLI over a time window.

    Example: "99.9% of requests complete in < 200ms over 30 days"
    """
    id: str
    name: str
    description: str
    sli: SLI
    target_percent: float  # e.g., 99.9 means 99.9% good
    window_days: int = 30
    enabled: bool = True

    @property
    def error_budget_percent(self) -> float:
        """Error budget as percentage."""
        return 100.0 - self.target_percent

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "sli": self.sli.name,
            "target_percent": self.target_percent,
            "window_days": self.window_days,
            "error_budget_percent": self.error_budget_percent,
            "enabled": self.enabled,
        }


@dataclass
class SLA:
    """
    Service Level Agreement - a contract with SLOs.

    Contains one or more SLOs that must be met.
    """
    id: str
    name: str
    description: str
    slos: List[SLO]
    customer: str = ""
    effective_date: datetime = field(default_factory=datetime.now)
    expiry_date: Optional[datetime] = None
    penalty_description: str = ""
    enabled: bool = True

    def is_active(self) -> bool:
        """Check if SLA is currently active."""
        if not self.enabled:
            return False
        now = datetime.now()
        if self.expiry_date and now > self.expiry_date:
            return False
        return now >= self.effective_date

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "slos": [slo.to_dict() for slo in self.slos],
            "customer": self.customer,
            "effective_date": self.effective_date.isoformat(),
            "expiry_date": self.expiry_date.isoformat() if self.expiry_date else None,
            "is_active": self.is_active(),
        }


@dataclass
class ErrorBudget:
    """
    Error budget tracking for an SLO.

    Tracks how much "bad" time is allowed vs consumed.
    """
    slo_id: str
    slo_name: str
    target_percent: float
    window_days: int

    # Tracking
    total_measurements: int = 0
    good_measurements: int = 0
    bad_measurements: int = 0
    window_start: datetime = field(default_factory=datetime.now)

    @property
    def current_percent(self) -> float:
        """Current percentage of good measurements."""
        if self.total_measurements == 0:
            return 100.0
        return (self.good_measurements / self.total_measurements) * 100

    @property
    def budget_total(self) -> float:
        """Total error budget (in percentage points)."""
        return 100.0 - self.target_percent

    @property
    def budget_consumed(self) -> float:
        """Error budget consumed (in percentage points)."""
        if self.total_measurements == 0:
            return 0.0
        return ((self.bad_measurements / self.total_measurements) * 100)

    @property
    def budget_remaining(self) -> float:
        """Error budget remaining (in percentage points)."""
        return max(0.0, self.budget_total - self.budget_consumed)

    @property
    def budget_remaining_percent(self) -> float:
        """Percentage of error budget remaining."""
        if self.budget_total == 0:
            return 0.0
        return (self.budget_remaining / self.budget_total) * 100

    @property
    def is_exhausted(self) -> bool:
        """Check if error budget is exhausted."""
        return self.budget_remaining <= 0

    def record_measurement(self, is_good: bool):
        """Record a measurement."""
        self.total_measurements += 1
        if is_good:
            self.good_measurements += 1
        else:
            self.bad_measurements += 1

    def reset(self):
        """Reset for new window."""
        self.total_measurements = 0
        self.good_measurements = 0
        self.bad_measurements = 0
        self.window_start = datetime.now()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "slo_id": self.slo_id,
            "slo_name": self.slo_name,
            "target_percent": self.target_percent,
            "current_percent": round(self.current_percent, 2),
            "budget_total": round(self.budget_total, 3),
            "budget_consumed": round(self.budget_consumed, 3),
            "budget_remaining": round(self.budget_remaining, 3),
            "budget_remaining_percent": round(self.budget_remaining_percent, 1),
            "is_exhausted": self.is_exhausted,
            "total_measurements": self.total_measurements,
            "good_measurements": self.good_measurements,
            "bad_measurements": self.bad_measurements,
            "window_start": self.window_start.isoformat(),
        }


@dataclass
class SLABreach:
    """Record of an SLA breach."""
    id: str
    sla_id: str
    sla_name: str
    slo_id: str
    slo_name: str
    breached_at: datetime
    current_value: float
    target_value: float
    description: str
    severity: str = "high"  # high, medium, low
    acknowledged: bool = False
    resolved: bool = False
    resolved_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "sla_id": self.sla_id,
            "sla_name": self.sla_name,
            "slo_id": self.slo_id,
            "slo_name": self.slo_name,
            "breached_at": self.breached_at.isoformat(),
            "current_value": self.current_value,
            "target_value": self.target_value,
            "description": self.description,
            "severity": self.severity,
            "acknowledged": self.acknowledged,
            "resolved": self.resolved,
        }


@dataclass
class BurnRateAlert:
    """Alert for high error budget burn rate."""
    id: str
    slo_id: str
    slo_name: str
    burn_rate: float  # Multiple of expected burn rate
    window_hours: int
    triggered_at: datetime
    severity: str
    description: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "slo_id": self.slo_id,
            "slo_name": self.slo_name,
            "burn_rate": round(self.burn_rate, 2),
            "window_hours": self.window_hours,
            "triggered_at": self.triggered_at.isoformat(),
            "severity": self.severity,
            "description": self.description,
        }


class SLAManager:
    """
    Main SLA management system.

    Tracks SLAs, collects SLIs, monitors SLOs, and manages error budgets.

    Usage:
        manager = SLAManager()

        # Define SLI
        latency_sli = SLI(
            id="api-latency",
            name="API Latency",
            description="P99 latency of API requests",
            sli_type=SLIType.LATENCY,
            unit="ms",
            collector=get_p99_latency,
            good_threshold=200,
            comparison="lte",
        )

        # Define SLO
        latency_slo = SLO(
            id="api-latency-slo",
            name="API Latency SLO",
            description="99.9% of requests under 200ms",
            sli=latency_sli,
            target_percent=99.9,
            window_days=30,
        )

        # Define SLA
        sla = SLA(
            id="customer-sla",
            name="Customer SLA",
            description="Production API SLA",
            slos=[latency_slo],
        )

        manager.register_sla(sla)
        manager.start_monitoring()
    """

    def __init__(self, collection_interval_seconds: float = 60.0):
        self._slas: Dict[str, SLA] = {}
        self._slos: Dict[str, SLO] = {}
        self._slis: Dict[str, SLI] = {}
        self._error_budgets: Dict[str, ErrorBudget] = {}
        self._breaches: List[SLABreach] = []
        self._burn_rate_alerts: List[BurnRateAlert] = []
        self._breach_callbacks: List[Callable[[SLABreach], None]] = []
        self._alert_callbacks: List[Callable[[BurnRateAlert], None]] = []

        self._collection_interval = collection_interval_seconds
        self._monitoring = False
        self._monitor_thread: Optional[threading.Thread] = None
        self._lock = threading.RLock()

    def register_sli(self, sli: SLI):
        """Register an SLI."""
        with self._lock:
            self._slis[sli.id] = sli

    def register_slo(self, slo: SLO):
        """Register an SLO and its error budget."""
        with self._lock:
            self._slos[slo.id] = slo
            self._slis[slo.sli.id] = slo.sli

            # Create error budget tracker
            self._error_budgets[slo.id] = ErrorBudget(
                slo_id=slo.id,
                slo_name=slo.name,
                target_percent=slo.target_percent,
                window_days=slo.window_days,
            )

    def register_sla(self, sla: SLA):
        """Register an SLA with all its SLOs."""
        with self._lock:
            self._slas[sla.id] = sla
            for slo in sla.slos:
                self.register_slo(slo)

    def on_breach(self, callback: Callable[[SLABreach], None]):
        """Register callback for SLA breaches."""
        self._breach_callbacks.append(callback)

    def on_burn_rate_alert(self, callback: Callable[[BurnRateAlert], None]):
        """Register callback for burn rate alerts."""
        self._alert_callbacks.append(callback)

    def start_monitoring(self):
        """Start background SLI collection."""
        if self._monitoring:
            return

        self._monitoring = True
        self._monitor_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self._monitor_thread.start()

    def stop_monitoring(self):
        """Stop background monitoring."""
        self._monitoring = False

    def _monitoring_loop(self):
        """Background monitoring loop."""
        while self._monitoring:
            try:
                self.collect_all()
                self.check_burn_rates()
            except Exception:
                pass  # Don't let errors stop monitoring

            time.sleep(self._collection_interval)

    def collect_all(self):
        """Collect all SLI values and update error budgets."""
        with self._lock:
            for slo_id, slo in self._slos.items():
                if not slo.enabled:
                    continue

                # Collect SLI value
                value = slo.sli.collect()
                if value < 0:
                    continue  # Collection failed

                # Check if good
                is_good = slo.sli.is_good(value)

                # Update error budget
                budget = self._error_budgets.get(slo_id)
                if budget:
                    budget.record_measurement(is_good)

                    # Check for breach
                    if budget.is_exhausted:
                        self._record_breach(slo, budget, value)

    def check_burn_rates(self):
        """Check for high error budget burn rates."""
        with self._lock:
            for slo_id, budget in self._error_budgets.items():
                slo = self._slos.get(slo_id)
                if not slo:
                    continue

                # Calculate burn rate (simplified)
                # In production, would use multiple time windows
                if budget.total_measurements < 10:
                    continue

                expected_burn_per_measurement = budget.budget_total / (slo.window_days * 24 * 60)  # Per minute
                actual_burn = budget.budget_consumed / budget.total_measurements if budget.total_measurements > 0 else 0

                burn_rate = actual_burn / expected_burn_per_measurement if expected_burn_per_measurement > 0 else 0

                # Alert if burning too fast
                if burn_rate > 14.4:  # 14.4x burns budget in 2 hours
                    self._trigger_burn_rate_alert(slo, burn_rate, "critical", 1)
                elif burn_rate > 6:  # 6x burns budget in ~6 hours
                    self._trigger_burn_rate_alert(slo, burn_rate, "high", 6)
                elif burn_rate > 3:  # 3x burns budget faster than expected
                    self._trigger_burn_rate_alert(slo, burn_rate, "medium", 24)

    def _record_breach(self, slo: SLO, budget: ErrorBudget, current_value: float):
        """Record an SLA breach."""
        # Find parent SLA
        parent_sla = None
        for sla in self._slas.values():
            if slo in sla.slos:
                parent_sla = sla
                break

        breach = SLABreach(
            id=f"breach-{slo.id}-{int(time.time())}",
            sla_id=parent_sla.id if parent_sla else "",
            sla_name=parent_sla.name if parent_sla else "",
            slo_id=slo.id,
            slo_name=slo.name,
            breached_at=datetime.now(),
            current_value=budget.current_percent,
            target_value=slo.target_percent,
            description=f"SLO breached: {budget.current_percent:.2f}% vs target {slo.target_percent}%",
            severity="high",
        )

        self._breaches.append(breach)

        # Notify callbacks
        for callback in self._breach_callbacks:
            try:
                callback(breach)
            except Exception:
                pass

    def _trigger_burn_rate_alert(
        self,
        slo: SLO,
        burn_rate: float,
        severity: str,
        window_hours: int
    ):
        """Trigger a burn rate alert."""
        alert = BurnRateAlert(
            id=f"burn-{slo.id}-{int(time.time())}",
            slo_id=slo.id,
            slo_name=slo.name,
            burn_rate=burn_rate,
            window_hours=window_hours,
            triggered_at=datetime.now(),
            severity=severity,
            description=f"Error budget burning at {burn_rate:.1f}x normal rate",
        )

        self._burn_rate_alerts.append(alert)

        # Notify callbacks
        for callback in self._alert_callbacks:
            try:
                callback(alert)
            except Exception:
                pass

    def get_sla_status(self, sla_id: str) -> Dict[str, Any]:
        """Get current status of an SLA."""
        sla = self._slas.get(sla_id)
        if not sla:
            return {"error": "SLA not found"}

        slo_statuses = []
        overall_status = SLAStatus.HEALTHY

        for slo in sla.slos:
            budget = self._error_budgets.get(slo.id)
            if not budget:
                continue

            slo_status = SLAStatus.HEALTHY
            if budget.is_exhausted:
                slo_status = SLAStatus.BREACHED
                overall_status = SLAStatus.BREACHED
            elif budget.budget_remaining_percent < 20:
                slo_status = SLAStatus.AT_RISK
                if overall_status == SLAStatus.HEALTHY:
                    overall_status = SLAStatus.AT_RISK

            slo_statuses.append({
                "slo_id": slo.id,
                "slo_name": slo.name,
                "status": slo_status.value,
                "current_percent": budget.current_percent,
                "target_percent": slo.target_percent,
                "budget_remaining_percent": budget.budget_remaining_percent,
            })

        return {
            "sla_id": sla.id,
            "sla_name": sla.name,
            "status": overall_status.value,
            "is_active": sla.is_active(),
            "slos": slo_statuses,
        }

    def get_all_error_budgets(self) -> List[Dict[str, Any]]:
        """Get all error budgets."""
        return [budget.to_dict() for budget in self._error_budgets.values()]

    def get_recent_breaches(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent SLA breaches."""
        return [b.to_dict() for b in self._breaches[-limit:]]

    def get_burn_rate_alerts(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent burn rate alerts."""
        return [a.to_dict() for a in self._burn_rate_alerts[-limit:]]

    def acknowledge_breach(self, breach_id: str) -> bool:
        """Acknowledge a breach."""
        for breach in self._breaches:
            if breach.id == breach_id:
                breach.acknowledged = True
                return True
        return False

    def resolve_breach(self, breach_id: str) -> bool:
        """Mark a breach as resolved."""
        for breach in self._breaches:
            if breach.id == breach_id:
                breach.resolved = True
                breach.resolved_at = datetime.now()
                return True
        return False

    def generate_report(self) -> str:
        """Generate SLA status report."""
        lines = [
            "# SLA Status Report",
            f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "",
            "## Summary",
            "",
        ]

        # Overall status
        total_slas = len(self._slas)
        healthy = sum(
            1 for sla_id in self._slas
            if self.get_sla_status(sla_id).get("status") == "healthy"
        )
        at_risk = sum(
            1 for sla_id in self._slas
            if self.get_sla_status(sla_id).get("status") == "at_risk"
        )
        breached = sum(
            1 for sla_id in self._slas
            if self.get_sla_status(sla_id).get("status") == "breached"
        )

        lines.extend([
            f"- **Total SLAs:** {total_slas}",
            f"- **Healthy:** {healthy}",
            f"- **At Risk:** {at_risk}",
            f"- **Breached:** {breached}",
            "",
        ])

        # Error budgets
        lines.extend([
            "## Error Budgets",
            "",
            "| SLO | Current | Target | Budget Remaining |",
            "|-----|---------|--------|------------------|",
        ])

        for budget in self._error_budgets.values():
            status_icon = "🟢" if budget.budget_remaining_percent > 50 else ("🟡" if budget.budget_remaining_percent > 20 else "🔴")
            lines.append(
                f"| {budget.slo_name} | {budget.current_percent:.2f}% | {budget.target_percent}% | {status_icon} {budget.budget_remaining_percent:.1f}% |"
            )

        lines.append("")

        # Recent breaches
        if self._breaches:
            lines.extend([
                "## Recent Breaches",
                "",
            ])
            for breach in self._breaches[-5:]:
                resolved = "Resolved" if breach.resolved else ("Acknowledged" if breach.acknowledged else "Open")
                lines.append(f"- **{breach.slo_name}** ({breach.breached_at.strftime('%Y-%m-%d %H:%M')}) - {resolved}")
            lines.append("")

        # Burn rate alerts
        if self._burn_rate_alerts:
            lines.extend([
                "## Burn Rate Alerts",
                "",
            ])
            for alert in self._burn_rate_alerts[-5:]:
                lines.append(f"- **{alert.slo_name}** - {alert.burn_rate:.1f}x burn rate ({alert.severity})")

        return "\n".join(lines)


# Global SLA manager instance
sla_manager = SLAManager()


# Helper to create common SLIs
def create_availability_sli(
    name: str,
    collector: Callable[[], float],
    target: float = 99.9
) -> SLI:
    """Create an availability SLI."""
    return SLI(
        id=f"availability-{name}",
        name=f"{name} Availability",
        description=f"Uptime percentage of {name}",
        sli_type=SLIType.AVAILABILITY,
        unit="percent",
        collector=collector,
        good_threshold=target,
        comparison="gte",
    )


def create_latency_sli(
    name: str,
    collector: Callable[[], float],
    threshold_ms: float = 200
) -> SLI:
    """Create a latency SLI."""
    return SLI(
        id=f"latency-{name}",
        name=f"{name} Latency",
        description=f"Response latency of {name}",
        sli_type=SLIType.LATENCY,
        unit="ms",
        collector=collector,
        good_threshold=threshold_ms,
        comparison="lte",
    )


def create_error_rate_sli(
    name: str,
    collector: Callable[[], float],
    threshold_percent: float = 1.0
) -> SLI:
    """Create an error rate SLI."""
    return SLI(
        id=f"error-rate-{name}",
        name=f"{name} Error Rate",
        description=f"Error rate of {name}",
        sli_type=SLIType.ERROR_RATE,
        unit="percent",
        collector=collector,
        good_threshold=threshold_percent,
        comparison="lte",
    )
