"""
Cost Tracking

Track, allocate, and optimize costs for agent execution,
API usage, and infrastructure.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from enum import Enum
from datetime import datetime, timedelta
from collections import defaultdict
import json


class CostCategory(Enum):
    """Cost categories."""
    API_CALLS = "api_calls"
    TOKEN_USAGE = "token_usage"
    COMPUTE = "compute"
    STORAGE = "storage"
    NETWORK = "network"
    THIRD_PARTY = "third_party"
    INFRASTRUCTURE = "infrastructure"
    OTHER = "other"


class BudgetPeriod(Enum):
    """Budget period types."""
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    ANNUAL = "annual"


class AlertSeverity(Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class CostEntry:
    """Individual cost entry."""
    id: str
    timestamp: datetime
    category: CostCategory
    amount_usd: float
    description: str
    agent_id: Optional[str] = None
    execution_id: Optional[str] = None
    project_id: Optional[str] = None
    team_id: Optional[str] = None
    tags: Dict[str, str] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "category": self.category.value,
            "amount_usd": self.amount_usd,
            "description": self.description,
            "agent_id": self.agent_id,
            "execution_id": self.execution_id,
            "project_id": self.project_id,
            "team_id": self.team_id,
            "tags": self.tags,
            "metadata": self.metadata
        }


@dataclass
class CostAllocation:
    """Cost allocation rule."""
    id: str
    name: str
    description: str
    target_type: str  # project, team, agent, tag
    target_id: str
    allocation_percent: float = 100.0
    filters: Dict[str, Any] = field(default_factory=dict)
    priority: int = 0


@dataclass
class Budget:
    """Budget definition."""
    id: str
    name: str
    amount_usd: float
    period: BudgetPeriod
    target_type: str  # project, team, agent, global
    target_id: Optional[str] = None
    categories: List[CostCategory] = field(default_factory=list)
    alerts: List[Dict[str, Any]] = field(default_factory=list)  # threshold alerts
    current_spend: float = 0.0
    start_date: Optional[datetime] = None

    def get_period_dates(self) -> tuple:
        """Get current period start and end dates."""
        now = datetime.now()

        if self.period == BudgetPeriod.DAILY:
            start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            end = start + timedelta(days=1)
        elif self.period == BudgetPeriod.WEEKLY:
            start = now - timedelta(days=now.weekday())
            start = start.replace(hour=0, minute=0, second=0, microsecond=0)
            end = start + timedelta(weeks=1)
        elif self.period == BudgetPeriod.MONTHLY:
            start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            if now.month == 12:
                end = now.replace(year=now.year + 1, month=1, day=1)
            else:
                end = now.replace(month=now.month + 1, day=1)
        elif self.period == BudgetPeriod.QUARTERLY:
            quarter = (now.month - 1) // 3
            start = now.replace(month=quarter * 3 + 1, day=1, hour=0, minute=0, second=0, microsecond=0)
            end_month = (quarter + 1) * 3 + 1
            if end_month > 12:
                end = now.replace(year=now.year + 1, month=1, day=1)
            else:
                end = now.replace(month=end_month, day=1)
        else:  # ANNUAL
            start = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
            end = now.replace(year=now.year + 1, month=1, day=1)

        return start, end

    def get_utilization(self) -> float:
        """Get budget utilization percentage."""
        if self.amount_usd == 0:
            return 0.0
        return (self.current_spend / self.amount_usd) * 100


@dataclass
class UsageMetrics:
    """Usage metrics for billing."""
    timestamp: datetime
    agent_id: str
    tokens_input: int = 0
    tokens_output: int = 0
    api_calls: int = 0
    compute_seconds: float = 0.0
    storage_bytes: int = 0
    network_bytes: int = 0

    def calculate_cost(self, pricing: 'PricingConfig') -> float:
        """Calculate cost based on pricing."""
        token_cost = (
            (self.tokens_input / 1000) * pricing.input_token_cost_per_1k +
            (self.tokens_output / 1000) * pricing.output_token_cost_per_1k
        )
        api_cost = self.api_calls * pricing.api_call_cost
        compute_cost = (self.compute_seconds / 3600) * pricing.compute_cost_per_hour
        storage_cost = (self.storage_bytes / (1024 ** 3)) * pricing.storage_cost_per_gb_month / 30
        network_cost = (self.network_bytes / (1024 ** 3)) * pricing.network_cost_per_gb

        return token_cost + api_cost + compute_cost + storage_cost + network_cost


@dataclass
class PricingConfig:
    """Pricing configuration."""
    input_token_cost_per_1k: float = 0.003
    output_token_cost_per_1k: float = 0.015
    api_call_cost: float = 0.0
    compute_cost_per_hour: float = 0.10
    storage_cost_per_gb_month: float = 0.023
    network_cost_per_gb: float = 0.09


@dataclass
class CostReport:
    """Cost report."""
    period_start: datetime
    period_end: datetime
    total_cost_usd: float
    by_category: Dict[str, float]
    by_agent: Dict[str, float]
    by_project: Dict[str, float]
    by_team: Dict[str, float]
    daily_breakdown: List[Dict[str, Any]]
    top_costs: List[Dict[str, Any]]
    generated_at: datetime = field(default_factory=datetime.now)


class CostTracker:
    """
    Cost tracking and management.

    Tracks costs across categories, agents, projects,
    and provides allocation and reporting capabilities.
    """

    def __init__(self, pricing: Optional[PricingConfig] = None):
        self.pricing = pricing or PricingConfig()
        self.entries: List[CostEntry] = []
        self.allocations: Dict[str, CostAllocation] = {}
        self._alert_handlers: List[Callable[[str, AlertSeverity], None]] = []

    def record_cost(self, entry: CostEntry) -> None:
        """Record a cost entry."""
        self.entries.append(entry)
        self._apply_allocations(entry)

    def record_usage(
        self,
        metrics: UsageMetrics,
        agent_id: str,
        execution_id: Optional[str] = None
    ) -> CostEntry:
        """Record usage metrics and calculate cost."""
        cost = metrics.calculate_cost(self.pricing)

        entry = CostEntry(
            id=f"cost-{metrics.timestamp.timestamp()}-{agent_id}",
            timestamp=metrics.timestamp,
            category=CostCategory.TOKEN_USAGE,
            amount_usd=cost,
            description=f"Usage: {metrics.tokens_input + metrics.tokens_output} tokens",
            agent_id=agent_id,
            execution_id=execution_id,
            metadata={
                "tokens_input": metrics.tokens_input,
                "tokens_output": metrics.tokens_output,
                "api_calls": metrics.api_calls,
                "compute_seconds": metrics.compute_seconds
            }
        )

        self.record_cost(entry)
        return entry

    def add_allocation_rule(self, allocation: CostAllocation) -> None:
        """Add cost allocation rule."""
        self.allocations[allocation.id] = allocation

    def _apply_allocations(self, entry: CostEntry) -> None:
        """Apply allocation rules to entry."""
        for allocation in sorted(
            self.allocations.values(),
            key=lambda a: a.priority,
            reverse=True
        ):
            if self._matches_allocation(entry, allocation):
                if allocation.target_type == "project":
                    entry.project_id = allocation.target_id
                elif allocation.target_type == "team":
                    entry.team_id = allocation.target_id
                break

    def _matches_allocation(
        self,
        entry: CostEntry,
        allocation: CostAllocation
    ) -> bool:
        """Check if entry matches allocation filters."""
        filters = allocation.filters

        if "categories" in filters:
            if entry.category.value not in filters["categories"]:
                return False

        if "agent_ids" in filters:
            if entry.agent_id not in filters["agent_ids"]:
                return False

        if "tags" in filters:
            for key, value in filters["tags"].items():
                if entry.tags.get(key) != value:
                    return False

        return True

    def query_costs(
        self,
        start_time: datetime,
        end_time: datetime,
        category: Optional[CostCategory] = None,
        agent_id: Optional[str] = None,
        project_id: Optional[str] = None,
        team_id: Optional[str] = None
    ) -> List[CostEntry]:
        """Query cost entries."""
        results = [
            e for e in self.entries
            if start_time <= e.timestamp <= end_time
        ]

        if category:
            results = [e for e in results if e.category == category]
        if agent_id:
            results = [e for e in results if e.agent_id == agent_id]
        if project_id:
            results = [e for e in results if e.project_id == project_id]
        if team_id:
            results = [e for e in results if e.team_id == team_id]

        return results

    def get_total_cost(
        self,
        start_time: datetime,
        end_time: datetime,
        **filters
    ) -> float:
        """Get total cost for period."""
        entries = self.query_costs(start_time, end_time, **filters)
        return sum(e.amount_usd for e in entries)

    def get_cost_breakdown(
        self,
        start_time: datetime,
        end_time: datetime,
        group_by: str = "category"
    ) -> Dict[str, float]:
        """Get cost breakdown by dimension."""
        entries = self.query_costs(start_time, end_time)
        breakdown: Dict[str, float] = defaultdict(float)

        for entry in entries:
            if group_by == "category":
                key = entry.category.value
            elif group_by == "agent":
                key = entry.agent_id or "unassigned"
            elif group_by == "project":
                key = entry.project_id or "unassigned"
            elif group_by == "team":
                key = entry.team_id or "unassigned"
            else:
                key = "all"

            breakdown[key] += entry.amount_usd

        return dict(breakdown)

    def generate_report(
        self,
        start_time: datetime,
        end_time: datetime
    ) -> CostReport:
        """Generate comprehensive cost report."""
        entries = self.query_costs(start_time, end_time)
        total_cost = sum(e.amount_usd for e in entries)

        # Daily breakdown
        daily: Dict[str, float] = defaultdict(float)
        for entry in entries:
            day = entry.timestamp.strftime("%Y-%m-%d")
            daily[day] += entry.amount_usd

        daily_breakdown = [
            {"date": date, "cost": cost}
            for date, cost in sorted(daily.items())
        ]

        # Top costs
        top_costs = sorted(entries, key=lambda e: e.amount_usd, reverse=True)[:10]

        return CostReport(
            period_start=start_time,
            period_end=end_time,
            total_cost_usd=total_cost,
            by_category=self.get_cost_breakdown(start_time, end_time, "category"),
            by_agent=self.get_cost_breakdown(start_time, end_time, "agent"),
            by_project=self.get_cost_breakdown(start_time, end_time, "project"),
            by_team=self.get_cost_breakdown(start_time, end_time, "team"),
            daily_breakdown=daily_breakdown,
            top_costs=[e.to_dict() for e in top_costs]
        )


class BudgetManager:
    """Manage budgets and alerts."""

    def __init__(self, cost_tracker: CostTracker):
        self.cost_tracker = cost_tracker
        self.budgets: Dict[str, Budget] = {}
        self._alert_handlers: List[Callable[[Budget, str, AlertSeverity], None]] = []

    def create_budget(self, budget: Budget) -> None:
        """Create a new budget."""
        self.budgets[budget.id] = budget

    def update_budget_spend(self) -> None:
        """Update current spend for all budgets."""
        for budget in self.budgets.values():
            start, end = budget.get_period_dates()

            if budget.target_type == "project":
                total = self.cost_tracker.get_total_cost(
                    start, end, project_id=budget.target_id
                )
            elif budget.target_type == "team":
                total = self.cost_tracker.get_total_cost(
                    start, end, team_id=budget.target_id
                )
            elif budget.target_type == "agent":
                total = self.cost_tracker.get_total_cost(
                    start, end, agent_id=budget.target_id
                )
            else:
                total = self.cost_tracker.get_total_cost(start, end)

            budget.current_spend = total
            self._check_alerts(budget)

    def _check_alerts(self, budget: Budget) -> None:
        """Check budget alerts."""
        utilization = budget.get_utilization()

        for alert in budget.alerts:
            threshold = alert.get("threshold", 0)
            if utilization >= threshold:
                severity = AlertSeverity(alert.get("severity", "warning"))
                message = f"Budget '{budget.name}' at {utilization:.1f}% (${budget.current_spend:.2f}/${budget.amount_usd:.2f})"

                for handler in self._alert_handlers:
                    handler(budget, message, severity)

    def add_alert_handler(
        self,
        handler: Callable[[Budget, str, AlertSeverity], None]
    ) -> None:
        """Add budget alert handler."""
        self._alert_handlers.append(handler)

    def get_budget_status(self, budget_id: str) -> Dict[str, Any]:
        """Get budget status."""
        if budget_id not in self.budgets:
            return {"error": "Budget not found"}

        budget = self.budgets[budget_id]
        start, end = budget.get_period_dates()

        return {
            "id": budget.id,
            "name": budget.name,
            "period": budget.period.value,
            "amount_usd": budget.amount_usd,
            "current_spend": budget.current_spend,
            "utilization_percent": budget.get_utilization(),
            "remaining": budget.amount_usd - budget.current_spend,
            "period_start": start.isoformat(),
            "period_end": end.isoformat()
        }

    def forecast_budget(
        self,
        budget_id: str,
        days_ahead: int = 30
    ) -> Dict[str, Any]:
        """Forecast budget utilization."""
        if budget_id not in self.budgets:
            return {"error": "Budget not found"}

        budget = self.budgets[budget_id]
        start, end = budget.get_period_dates()

        # Get historical daily spend
        entries = self.cost_tracker.query_costs(start, datetime.now())
        if not entries:
            return {"forecast": "insufficient_data"}

        days_elapsed = (datetime.now() - start).days or 1
        daily_average = sum(e.amount_usd for e in entries) / days_elapsed

        # Project forward
        projected_spend = budget.current_spend + (daily_average * days_ahead)
        projected_utilization = (projected_spend / budget.amount_usd) * 100

        return {
            "budget_id": budget_id,
            "current_spend": budget.current_spend,
            "daily_average": daily_average,
            "days_ahead": days_ahead,
            "projected_spend": projected_spend,
            "projected_utilization": projected_utilization,
            "will_exceed": projected_spend > budget.amount_usd,
            "days_until_exceeded": (
                (budget.amount_usd - budget.current_spend) / daily_average
                if daily_average > 0 else None
            )
        }


class CostOptimizer:
    """Cost optimization recommendations."""

    def __init__(self, cost_tracker: CostTracker):
        self.cost_tracker = cost_tracker

    def analyze_costs(
        self,
        days: int = 30
    ) -> Dict[str, Any]:
        """Analyze costs and provide recommendations."""
        end_time = datetime.now()
        start_time = end_time - timedelta(days=days)

        entries = self.cost_tracker.query_costs(start_time, end_time)
        if not entries:
            return {"recommendations": []}

        total_cost = sum(e.amount_usd for e in entries)
        recommendations = []

        # Analyze by category
        by_category = self.cost_tracker.get_cost_breakdown(start_time, end_time, "category")

        # Token usage analysis
        token_cost = by_category.get(CostCategory.TOKEN_USAGE.value, 0)
        if token_cost > total_cost * 0.5:
            recommendations.append({
                "type": "token_optimization",
                "severity": "high",
                "message": f"Token usage accounts for {token_cost/total_cost*100:.1f}% of costs",
                "suggestions": [
                    "Consider using a smaller model for simple tasks",
                    "Implement response caching for repeated queries",
                    "Optimize prompt templates to reduce input tokens"
                ],
                "potential_savings": token_cost * 0.2
            })

        # Agent efficiency analysis
        by_agent = self.cost_tracker.get_cost_breakdown(start_time, end_time, "agent")
        if by_agent:
            top_agent = max(by_agent.items(), key=lambda x: x[1])
            if top_agent[1] > total_cost * 0.3:
                recommendations.append({
                    "type": "agent_concentration",
                    "severity": "medium",
                    "message": f"Agent '{top_agent[0]}' accounts for {top_agent[1]/total_cost*100:.1f}% of costs",
                    "suggestions": [
                        "Review agent configuration for efficiency",
                        "Consider task batching to reduce API calls",
                        "Evaluate if tasks can be distributed"
                    ]
                })

        # Compute analysis
        compute_cost = by_category.get(CostCategory.COMPUTE.value, 0)
        if compute_cost > total_cost * 0.25:
            recommendations.append({
                "type": "compute_optimization",
                "severity": "medium",
                "message": f"Compute costs are {compute_cost/total_cost*100:.1f}% of total",
                "suggestions": [
                    "Use spot/preemptible instances where possible",
                    "Right-size compute resources",
                    "Implement auto-scaling"
                ],
                "potential_savings": compute_cost * 0.3
            })

        return {
            "period_days": days,
            "total_cost": total_cost,
            "recommendations": recommendations,
            "potential_total_savings": sum(
                r.get("potential_savings", 0) for r in recommendations
            )
        }

    def get_unused_resources(
        self,
        days: int = 7
    ) -> List[Dict[str, Any]]:
        """Identify potentially unused resources."""
        end_time = datetime.now()
        start_time = end_time - timedelta(days=days)

        entries = self.cost_tracker.query_costs(start_time, end_time)

        # Group by agent
        agent_activity: Dict[str, Dict[str, Any]] = defaultdict(
            lambda: {"last_activity": None, "total_cost": 0}
        )

        for entry in entries:
            if entry.agent_id:
                agent_data = agent_activity[entry.agent_id]
                agent_data["total_cost"] += entry.amount_usd
                if (
                    agent_data["last_activity"] is None or
                    entry.timestamp > agent_data["last_activity"]
                ):
                    agent_data["last_activity"] = entry.timestamp

        # Find inactive agents with costs
        unused = []
        inactive_threshold = datetime.now() - timedelta(days=3)

        for agent_id, data in agent_activity.items():
            if (
                data["last_activity"] and
                data["last_activity"] < inactive_threshold and
                data["total_cost"] > 0
            ):
                unused.append({
                    "agent_id": agent_id,
                    "last_activity": data["last_activity"].isoformat(),
                    "days_inactive": (datetime.now() - data["last_activity"]).days,
                    "cost_while_inactive": data["total_cost"]
                })

        return unused

    def compare_periods(
        self,
        current_days: int = 7,
        comparison_days: int = 7
    ) -> Dict[str, Any]:
        """Compare costs between two periods."""
        now = datetime.now()

        current_start = now - timedelta(days=current_days)
        current_end = now

        comparison_end = current_start
        comparison_start = comparison_end - timedelta(days=comparison_days)

        current_cost = self.cost_tracker.get_total_cost(current_start, current_end)
        comparison_cost = self.cost_tracker.get_total_cost(comparison_start, comparison_end)

        change = current_cost - comparison_cost
        change_percent = (change / comparison_cost * 100) if comparison_cost > 0 else 0

        return {
            "current_period": {
                "start": current_start.isoformat(),
                "end": current_end.isoformat(),
                "cost": current_cost
            },
            "comparison_period": {
                "start": comparison_start.isoformat(),
                "end": comparison_end.isoformat(),
                "cost": comparison_cost
            },
            "change": change,
            "change_percent": change_percent,
            "trend": "increasing" if change > 0 else "decreasing" if change < 0 else "stable"
        }
