"""
Cross-Cloud Cost Optimization Engine
Owner: Stratos (CloudFormation Agent)

Intelligent cost optimization across AWS, GCP, and Azure with
resource right-sizing, reserved instance recommendations,
spot instance management, and cost anomaly detection.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Optional, Callable
import statistics
import json


class CloudProvider(Enum):
    """Supported cloud providers."""
    AWS = "aws"
    GCP = "gcp"
    AZURE = "azure"
    ALL = "all"


class ResourceCategory(Enum):
    """Resource cost categories."""
    COMPUTE = "compute"
    STORAGE = "storage"
    DATABASE = "database"
    NETWORK = "network"
    SERVERLESS = "serverless"
    CONTAINER = "container"
    ML_AI = "ml_ai"
    ANALYTICS = "analytics"
    OTHER = "other"


class OptimizationType(Enum):
    """Types of cost optimizations."""
    RIGHT_SIZING = "right_sizing"
    RESERVED_INSTANCE = "reserved_instance"
    SPOT_INSTANCE = "spot_instance"
    SAVINGS_PLAN = "savings_plan"
    IDLE_RESOURCE = "idle_resource"
    STORAGE_TIER = "storage_tier"
    REGION_ARBITRAGE = "region_arbitrage"
    SCHEDULE_BASED = "schedule_based"
    ARCHITECTURE_CHANGE = "architecture_change"


class PricingModel(Enum):
    """Cloud pricing models."""
    ON_DEMAND = "on_demand"
    RESERVED = "reserved"
    SPOT = "spot"
    COMMITTED = "committed"
    SAVINGS_PLAN = "savings_plan"


class AnomalyType(Enum):
    """Cost anomaly types."""
    SPIKE = "spike"
    GRADUAL_INCREASE = "gradual_increase"
    UNEXPECTED_SERVICE = "unexpected_service"
    UNUSUAL_REGION = "unusual_region"
    DATA_TRANSFER = "data_transfer"


class SeverityLevel(Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class CostDataPoint:
    """Individual cost data point."""
    timestamp: datetime
    provider: CloudProvider
    resource_id: str
    resource_type: str
    category: ResourceCategory
    cost: float
    currency: str = "USD"
    usage_quantity: float = 0.0
    usage_unit: str = ""
    region: str = ""
    tags: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
            "provider": self.provider.value,
            "resource_id": self.resource_id,
            "resource_type": self.resource_type,
            "category": self.category.value,
            "cost": self.cost,
            "currency": self.currency,
            "usage_quantity": self.usage_quantity,
            "usage_unit": self.usage_unit,
            "region": self.region,
            "tags": self.tags,
        }


@dataclass
class ResourceMetrics:
    """Resource utilization metrics."""
    resource_id: str
    provider: CloudProvider
    cpu_utilization: float = 0.0  # 0-100%
    memory_utilization: float = 0.0  # 0-100%
    storage_utilization: float = 0.0  # 0-100%
    network_in_bytes: float = 0.0
    network_out_bytes: float = 0.0
    request_count: int = 0
    error_rate: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)

    def average_utilization(self) -> float:
        """Calculate average utilization."""
        return (self.cpu_utilization + self.memory_utilization) / 2


@dataclass
class OptimizationRecommendation:
    """Cost optimization recommendation."""
    recommendation_id: str
    optimization_type: OptimizationType
    provider: CloudProvider
    resource_id: str
    resource_type: str
    current_config: dict[str, Any]
    recommended_config: dict[str, Any]
    current_monthly_cost: float
    projected_monthly_cost: float
    monthly_savings: float
    savings_percentage: float
    confidence: float
    risk_level: str
    implementation_effort: str
    rationale: str
    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict[str, Any]:
        return {
            "recommendation_id": self.recommendation_id,
            "optimization_type": self.optimization_type.value,
            "provider": self.provider.value,
            "resource_id": self.resource_id,
            "resource_type": self.resource_type,
            "current_config": self.current_config,
            "recommended_config": self.recommended_config,
            "current_monthly_cost": self.current_monthly_cost,
            "projected_monthly_cost": self.projected_monthly_cost,
            "monthly_savings": self.monthly_savings,
            "savings_percentage": self.savings_percentage,
            "confidence": self.confidence,
            "risk_level": self.risk_level,
            "implementation_effort": self.implementation_effort,
            "rationale": self.rationale,
            "created_at": self.created_at.isoformat(),
        }


@dataclass
class CostAnomaly:
    """Detected cost anomaly."""
    anomaly_id: str
    anomaly_type: AnomalyType
    severity: SeverityLevel
    provider: CloudProvider
    resource_id: Optional[str]
    category: ResourceCategory
    expected_cost: float
    actual_cost: float
    deviation_percentage: float
    detection_time: datetime = field(default_factory=datetime.now)
    description: str = ""
    root_cause: str = ""
    recommended_action: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "anomaly_id": self.anomaly_id,
            "anomaly_type": self.anomaly_type.value,
            "severity": self.severity.value,
            "provider": self.provider.value,
            "resource_id": self.resource_id,
            "category": self.category.value,
            "expected_cost": self.expected_cost,
            "actual_cost": self.actual_cost,
            "deviation_percentage": self.deviation_percentage,
            "detection_time": self.detection_time.isoformat(),
            "description": self.description,
            "root_cause": self.root_cause,
            "recommended_action": self.recommended_action,
        }


@dataclass
class Budget:
    """Cloud budget configuration."""
    budget_id: str
    name: str
    provider: CloudProvider
    category: Optional[ResourceCategory]
    monthly_limit: float
    alert_thresholds: list[float] = field(default_factory=lambda: [0.5, 0.8, 1.0])
    current_spend: float = 0.0
    forecast_spend: float = 0.0
    tags_filter: dict[str, str] = field(default_factory=dict)

    def utilization_percentage(self) -> float:
        return (self.current_spend / self.monthly_limit * 100) if self.monthly_limit > 0 else 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "budget_id": self.budget_id,
            "name": self.name,
            "provider": self.provider.value,
            "category": self.category.value if self.category else None,
            "monthly_limit": self.monthly_limit,
            "alert_thresholds": self.alert_thresholds,
            "current_spend": self.current_spend,
            "forecast_spend": self.forecast_spend,
            "utilization_percentage": self.utilization_percentage(),
            "tags_filter": self.tags_filter,
        }


@dataclass
class CostReport:
    """Comprehensive cost report."""
    report_id: str
    period_start: datetime
    period_end: datetime
    generated_at: datetime = field(default_factory=datetime.now)
    total_cost: float = 0.0
    cost_by_provider: dict[str, float] = field(default_factory=dict)
    cost_by_category: dict[str, float] = field(default_factory=dict)
    cost_by_region: dict[str, float] = field(default_factory=dict)
    top_resources: list[dict[str, Any]] = field(default_factory=list)
    month_over_month_change: float = 0.0
    recommendations: list[OptimizationRecommendation] = field(default_factory=list)
    anomalies: list[CostAnomaly] = field(default_factory=list)
    potential_savings: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "report_id": self.report_id,
            "period_start": self.period_start.isoformat(),
            "period_end": self.period_end.isoformat(),
            "generated_at": self.generated_at.isoformat(),
            "total_cost": self.total_cost,
            "cost_by_provider": self.cost_by_provider,
            "cost_by_category": self.cost_by_category,
            "cost_by_region": self.cost_by_region,
            "top_resources": self.top_resources,
            "month_over_month_change": self.month_over_month_change,
            "recommendations": [r.to_dict() for r in self.recommendations],
            "anomalies": [a.to_dict() for a in self.anomalies],
            "potential_savings": self.potential_savings,
        }


class RightSizingAnalyzer:
    """Analyze resources for right-sizing opportunities."""

    def __init__(self):
        self.utilization_thresholds = {
            "underutilized": 20.0,  # Below 20% = underutilized
            "optimal": 70.0,  # 20-70% = optimal
            "overutilized": 90.0,  # Above 90% = overutilized
        }

    def analyze(
        self,
        resource_id: str,
        provider: CloudProvider,
        resource_type: str,
        metrics: list[ResourceMetrics],
        current_cost: float,
        instance_catalog: dict[str, dict[str, Any]],
    ) -> Optional[OptimizationRecommendation]:
        """Analyze a resource for right-sizing."""
        if not metrics:
            return None

        # Calculate average utilization
        avg_cpu = statistics.mean([m.cpu_utilization for m in metrics])
        avg_memory = statistics.mean([m.memory_utilization for m in metrics])
        peak_cpu = max([m.cpu_utilization for m in metrics])
        peak_memory = max([m.memory_utilization for m in metrics])

        # Determine if underutilized
        if avg_cpu < self.utilization_thresholds["underutilized"] and \
           avg_memory < self.utilization_thresholds["underutilized"]:

            # Find smaller instance
            smaller_instance = self._find_smaller_instance(
                resource_type, peak_cpu, peak_memory, instance_catalog
            )

            if smaller_instance:
                new_cost = smaller_instance.get("cost", current_cost * 0.5)
                savings = current_cost - new_cost

                return OptimizationRecommendation(
                    recommendation_id=f"rs-{resource_id}-{datetime.now().timestamp():.0f}",
                    optimization_type=OptimizationType.RIGHT_SIZING,
                    provider=provider,
                    resource_id=resource_id,
                    resource_type=resource_type,
                    current_config={"instance_type": resource_type},
                    recommended_config={"instance_type": smaller_instance["type"]},
                    current_monthly_cost=current_cost,
                    projected_monthly_cost=new_cost,
                    monthly_savings=savings,
                    savings_percentage=(savings / current_cost * 100) if current_cost > 0 else 0,
                    confidence=0.85,
                    risk_level="low",
                    implementation_effort="medium",
                    rationale=f"Resource underutilized: avg CPU {avg_cpu:.1f}%, "
                              f"avg memory {avg_memory:.1f}%",
                )

        return None

    def _find_smaller_instance(
        self,
        current_type: str,
        peak_cpu: float,
        peak_memory: float,
        catalog: dict[str, dict[str, Any]],
    ) -> Optional[dict[str, Any]]:
        """Find a smaller instance that can handle peak load."""
        current = catalog.get(current_type)
        if not current:
            return None

        current_vcpu = current.get("vcpu", 2)
        current_memory = current.get("memory_gb", 4)

        # Calculate required resources with 30% headroom
        required_vcpu = (peak_cpu / 100) * current_vcpu * 1.3
        required_memory = (peak_memory / 100) * current_memory * 1.3

        # Find smallest instance that meets requirements
        candidates = []
        for instance_type, specs in catalog.items():
            if instance_type != current_type:
                if specs.get("vcpu", 0) >= required_vcpu and \
                   specs.get("memory_gb", 0) >= required_memory and \
                   specs.get("cost", float("inf")) < current.get("cost", 0):
                    candidates.append({
                        "type": instance_type,
                        **specs,
                    })

        if candidates:
            candidates.sort(key=lambda x: x.get("cost", 0))
            return candidates[0]

        return None


class ReservedInstanceAdvisor:
    """Recommend reserved instance purchases."""

    def __init__(self):
        self.min_utilization_for_ri = 0.7  # 70% utilization threshold
        self.min_hours_history = 720  # 30 days of hourly data

    def analyze(
        self,
        resource_id: str,
        provider: CloudProvider,
        resource_type: str,
        usage_history: list[CostDataPoint],
        on_demand_rate: float,
        reserved_rates: dict[str, float],  # term -> rate
    ) -> Optional[OptimizationRecommendation]:
        """Analyze for reserved instance recommendation."""
        if len(usage_history) < self.min_hours_history:
            return None

        # Calculate utilization consistency
        total_hours = len(usage_history)
        running_hours = len([d for d in usage_history if d.usage_quantity > 0])
        utilization = running_hours / total_hours

        if utilization < self.min_utilization_for_ri:
            return None

        # Calculate savings for each term
        best_term = None
        best_savings = 0.0
        best_rate = on_demand_rate

        for term, rate in reserved_rates.items():
            monthly_on_demand = on_demand_rate * 730  # Avg hours per month
            monthly_reserved = rate * 730
            savings = monthly_on_demand - monthly_reserved

            if savings > best_savings:
                best_savings = savings
                best_term = term
                best_rate = rate

        if best_term and best_savings > 0:
            return OptimizationRecommendation(
                recommendation_id=f"ri-{resource_id}-{datetime.now().timestamp():.0f}",
                optimization_type=OptimizationType.RESERVED_INSTANCE,
                provider=provider,
                resource_id=resource_id,
                resource_type=resource_type,
                current_config={"pricing_model": "on_demand"},
                recommended_config={
                    "pricing_model": "reserved",
                    "term": best_term,
                },
                current_monthly_cost=on_demand_rate * 730,
                projected_monthly_cost=best_rate * 730,
                monthly_savings=best_savings,
                savings_percentage=(best_savings / (on_demand_rate * 730) * 100),
                confidence=0.9,
                risk_level="low" if utilization > 0.9 else "medium",
                implementation_effort="low",
                rationale=f"Resource runs {utilization*100:.1f}% of time. "
                          f"{best_term} reserved instance recommended.",
            )

        return None


class SpotInstanceManager:
    """Manage spot/preemptible instance opportunities."""

    def __init__(self):
        self.spot_discount_target = 0.6  # Target 60% discount
        self.interruption_tolerance = 0.1  # 10% interruption rate

    def analyze(
        self,
        resource_id: str,
        provider: CloudProvider,
        resource_type: str,
        workload_type: str,
        on_demand_cost: float,
        spot_prices: list[tuple[datetime, float]],
    ) -> Optional[OptimizationRecommendation]:
        """Analyze spot instance viability."""
        # Check if workload is spot-eligible
        spot_eligible_workloads = [
            "batch", "stateless", "dev", "test", "ci", "analytics",
        ]
        if workload_type.lower() not in spot_eligible_workloads:
            return None

        if not spot_prices:
            return None

        # Analyze spot price history
        avg_spot = statistics.mean([p for _, p in spot_prices])
        max_spot = max([p for _, p in spot_prices])
        min_spot = min([p for _, p in spot_prices])

        discount = 1 - (avg_spot / on_demand_cost)

        if discount >= self.spot_discount_target:
            monthly_savings = (on_demand_cost - avg_spot) * 730

            return OptimizationRecommendation(
                recommendation_id=f"spot-{resource_id}-{datetime.now().timestamp():.0f}",
                optimization_type=OptimizationType.SPOT_INSTANCE,
                provider=provider,
                resource_id=resource_id,
                resource_type=resource_type,
                current_config={"pricing_model": "on_demand"},
                recommended_config={
                    "pricing_model": "spot",
                    "bid_price": max_spot * 1.1,  # 10% above max
                },
                current_monthly_cost=on_demand_cost * 730,
                projected_monthly_cost=avg_spot * 730,
                monthly_savings=monthly_savings,
                savings_percentage=discount * 100,
                confidence=0.7,
                risk_level="medium",
                implementation_effort="medium",
                rationale=f"Spot discount {discount*100:.1f}% available. "
                          f"Workload type '{workload_type}' is spot-eligible.",
            )

        return None


class IdleResourceDetector:
    """Detect idle and unused resources."""

    def __init__(self):
        self.idle_thresholds = {
            "compute": {"cpu": 1.0, "network": 1000},  # 1% CPU, 1KB/s
            "storage": {"access_rate": 0.01},  # Less than 1% accessed
            "database": {"connections": 0, "queries": 10},
        }

    def detect(
        self,
        resource_id: str,
        provider: CloudProvider,
        resource_type: str,
        category: ResourceCategory,
        metrics: list[ResourceMetrics],
        current_cost: float,
    ) -> Optional[OptimizationRecommendation]:
        """Detect if resource is idle."""
        if not metrics or len(metrics) < 24:  # Need at least 24 hours
            return None

        is_idle = False
        rationale = ""

        if category == ResourceCategory.COMPUTE:
            avg_cpu = statistics.mean([m.cpu_utilization for m in metrics])
            avg_network = statistics.mean([
                m.network_in_bytes + m.network_out_bytes for m in metrics
            ])

            if avg_cpu < self.idle_thresholds["compute"]["cpu"] and \
               avg_network < self.idle_thresholds["compute"]["network"]:
                is_idle = True
                rationale = f"Compute idle: avg CPU {avg_cpu:.2f}%, minimal network activity"

        elif category == ResourceCategory.DATABASE:
            # Simplified check based on request count
            total_requests = sum([m.request_count for m in metrics])
            if total_requests < self.idle_thresholds["database"]["queries"]:
                is_idle = True
                rationale = f"Database idle: only {total_requests} queries in period"

        if is_idle:
            return OptimizationRecommendation(
                recommendation_id=f"idle-{resource_id}-{datetime.now().timestamp():.0f}",
                optimization_type=OptimizationType.IDLE_RESOURCE,
                provider=provider,
                resource_id=resource_id,
                resource_type=resource_type,
                current_config={"status": "running"},
                recommended_config={"status": "terminated"},
                current_monthly_cost=current_cost,
                projected_monthly_cost=0.0,
                monthly_savings=current_cost,
                savings_percentage=100.0,
                confidence=0.95,
                risk_level="low",
                implementation_effort="low",
                rationale=rationale,
            )

        return None


class CostAnomalyDetector:
    """Detect cost anomalies using statistical analysis."""

    def __init__(self):
        self.spike_threshold = 2.0  # 2x standard deviation
        self.gradual_increase_threshold = 0.1  # 10% week-over-week

    def detect_anomalies(
        self,
        cost_history: list[CostDataPoint],
        provider: CloudProvider,
        category: ResourceCategory,
    ) -> list[CostAnomaly]:
        """Detect anomalies in cost data."""
        anomalies = []

        if len(cost_history) < 7:
            return anomalies

        # Group by day
        daily_costs: dict[str, float] = {}
        for point in cost_history:
            day = point.timestamp.strftime("%Y-%m-%d")
            daily_costs[day] = daily_costs.get(day, 0) + point.cost

        costs = list(daily_costs.values())

        # Detect spikes
        if len(costs) >= 7:
            mean_cost = statistics.mean(costs[:-1])  # Exclude latest
            stdev = statistics.stdev(costs[:-1]) if len(costs) > 2 else 0
            latest_cost = costs[-1]

            if stdev > 0 and (latest_cost - mean_cost) > (self.spike_threshold * stdev):
                anomalies.append(CostAnomaly(
                    anomaly_id=f"spike-{datetime.now().timestamp():.0f}",
                    anomaly_type=AnomalyType.SPIKE,
                    severity=SeverityLevel.WARNING if latest_cost < mean_cost * 3 else SeverityLevel.CRITICAL,
                    provider=provider,
                    resource_id=None,
                    category=category,
                    expected_cost=mean_cost,
                    actual_cost=latest_cost,
                    deviation_percentage=((latest_cost - mean_cost) / mean_cost * 100),
                    description=f"Cost spike detected: ${latest_cost:.2f} vs expected ${mean_cost:.2f}",
                    root_cause="Under investigation",
                    recommended_action="Review recent resource provisioning and usage patterns",
                ))

        # Detect gradual increases
        if len(costs) >= 14:
            week1_avg = statistics.mean(costs[:7])
            week2_avg = statistics.mean(costs[7:14])

            increase = (week2_avg - week1_avg) / week1_avg if week1_avg > 0 else 0

            if increase > self.gradual_increase_threshold:
                anomalies.append(CostAnomaly(
                    anomaly_id=f"increase-{datetime.now().timestamp():.0f}",
                    anomaly_type=AnomalyType.GRADUAL_INCREASE,
                    severity=SeverityLevel.INFO if increase < 0.25 else SeverityLevel.WARNING,
                    provider=provider,
                    resource_id=None,
                    category=category,
                    expected_cost=week1_avg,
                    actual_cost=week2_avg,
                    deviation_percentage=increase * 100,
                    description=f"Gradual cost increase: {increase*100:.1f}% week-over-week",
                    root_cause="Increased resource usage or new resources",
                    recommended_action="Review resource scaling and usage trends",
                ))

        return anomalies


class BudgetManager:
    """Manage cloud budgets and alerts."""

    def __init__(self):
        self.budgets: dict[str, Budget] = {}
        self.alert_handlers: list[Callable[[Budget, float], None]] = []

    def create_budget(self, budget: Budget) -> None:
        """Create a new budget."""
        self.budgets[budget.budget_id] = budget

    def update_spend(
        self,
        budget_id: str,
        current_spend: float,
        forecast_spend: float,
    ) -> list[str]:
        """Update budget spend and check thresholds."""
        alerts = []

        budget = self.budgets.get(budget_id)
        if not budget:
            return alerts

        budget.current_spend = current_spend
        budget.forecast_spend = forecast_spend

        utilization = budget.utilization_percentage()

        for threshold in budget.alert_thresholds:
            if utilization >= threshold * 100:
                alert_msg = (
                    f"Budget '{budget.name}' has reached {utilization:.1f}% "
                    f"(threshold: {threshold*100:.0f}%)"
                )
                alerts.append(alert_msg)

                for handler in self.alert_handlers:
                    handler(budget, utilization)

        return alerts

    def add_alert_handler(self, handler: Callable[[Budget, float], None]) -> None:
        """Add a budget alert handler."""
        self.alert_handlers.append(handler)

    def get_all_budgets(self) -> list[Budget]:
        """Get all budgets."""
        return list(self.budgets.values())


class CrossCloudCostOptimizer:
    """Main engine for cross-cloud cost optimization."""

    def __init__(self):
        self.cost_data: list[CostDataPoint] = []
        self.metrics_data: dict[str, list[ResourceMetrics]] = {}
        self.recommendations: list[OptimizationRecommendation] = []
        self.anomalies: list[CostAnomaly] = []

        self.right_sizing = RightSizingAnalyzer()
        self.ri_advisor = ReservedInstanceAdvisor()
        self.spot_manager = SpotInstanceManager()
        self.idle_detector = IdleResourceDetector()
        self.anomaly_detector = CostAnomalyDetector()
        self.budget_manager = BudgetManager()

        # Instance catalog (simplified)
        self.instance_catalog = self._build_instance_catalog()

    def _build_instance_catalog(self) -> dict[str, dict[str, Any]]:
        """Build catalog of instance types and costs."""
        return {
            # AWS
            "t3.micro": {"vcpu": 2, "memory_gb": 1, "cost": 7.59},
            "t3.small": {"vcpu": 2, "memory_gb": 2, "cost": 15.18},
            "t3.medium": {"vcpu": 2, "memory_gb": 4, "cost": 30.37},
            "t3.large": {"vcpu": 2, "memory_gb": 8, "cost": 60.74},
            "m5.large": {"vcpu": 2, "memory_gb": 8, "cost": 70.08},
            "m5.xlarge": {"vcpu": 4, "memory_gb": 16, "cost": 140.16},
            "m5.2xlarge": {"vcpu": 8, "memory_gb": 32, "cost": 280.32},
            # GCP
            "e2-micro": {"vcpu": 2, "memory_gb": 1, "cost": 6.11},
            "e2-small": {"vcpu": 2, "memory_gb": 2, "cost": 12.23},
            "e2-medium": {"vcpu": 2, "memory_gb": 4, "cost": 24.46},
            "n1-standard-1": {"vcpu": 1, "memory_gb": 3.75, "cost": 24.27},
            "n1-standard-2": {"vcpu": 2, "memory_gb": 7.5, "cost": 48.55},
            # Azure
            "B1s": {"vcpu": 1, "memory_gb": 1, "cost": 7.59},
            "B2s": {"vcpu": 2, "memory_gb": 4, "cost": 30.37},
            "D2s_v3": {"vcpu": 2, "memory_gb": 8, "cost": 70.08},
            "D4s_v3": {"vcpu": 4, "memory_gb": 16, "cost": 140.16},
        }

    def ingest_cost_data(self, data_points: list[CostDataPoint]) -> None:
        """Ingest cost data points."""
        self.cost_data.extend(data_points)

    def ingest_metrics(self, resource_id: str, metrics: list[ResourceMetrics]) -> None:
        """Ingest resource metrics."""
        if resource_id not in self.metrics_data:
            self.metrics_data[resource_id] = []
        self.metrics_data[resource_id].extend(metrics)

    def run_optimization_analysis(self) -> list[OptimizationRecommendation]:
        """Run comprehensive optimization analysis."""
        new_recommendations = []

        # Group cost data by resource
        resources: dict[str, list[CostDataPoint]] = {}
        for point in self.cost_data:
            if point.resource_id not in resources:
                resources[point.resource_id] = []
            resources[point.resource_id].append(point)

        for resource_id, cost_points in resources.items():
            if not cost_points:
                continue

            latest = cost_points[-1]
            metrics = self.metrics_data.get(resource_id, [])
            current_cost = sum(p.cost for p in cost_points[-30:])  # Last 30 days

            # Right-sizing analysis
            rs_rec = self.right_sizing.analyze(
                resource_id=resource_id,
                provider=latest.provider,
                resource_type=latest.resource_type,
                metrics=metrics,
                current_cost=current_cost,
                instance_catalog=self.instance_catalog,
            )
            if rs_rec:
                new_recommendations.append(rs_rec)

            # Reserved instance analysis
            ri_rec = self.ri_advisor.analyze(
                resource_id=resource_id,
                provider=latest.provider,
                resource_type=latest.resource_type,
                usage_history=cost_points,
                on_demand_rate=current_cost / 730,
                reserved_rates={
                    "1-year": current_cost / 730 * 0.6,
                    "3-year": current_cost / 730 * 0.4,
                },
            )
            if ri_rec:
                new_recommendations.append(ri_rec)

            # Idle resource detection
            idle_rec = self.idle_detector.detect(
                resource_id=resource_id,
                provider=latest.provider,
                resource_type=latest.resource_type,
                category=latest.category,
                metrics=metrics,
                current_cost=current_cost,
            )
            if idle_rec:
                new_recommendations.append(idle_rec)

        self.recommendations.extend(new_recommendations)
        return new_recommendations

    def detect_anomalies(self) -> list[CostAnomaly]:
        """Run anomaly detection across all data."""
        new_anomalies = []

        # Group by provider and category
        grouped: dict[tuple[CloudProvider, ResourceCategory], list[CostDataPoint]] = {}
        for point in self.cost_data:
            key = (point.provider, point.category)
            if key not in grouped:
                grouped[key] = []
            grouped[key].append(point)

        for (provider, category), points in grouped.items():
            anomalies = self.anomaly_detector.detect_anomalies(points, provider, category)
            new_anomalies.extend(anomalies)

        self.anomalies.extend(new_anomalies)
        return new_anomalies

    def generate_cost_report(
        self,
        period_days: int = 30,
    ) -> CostReport:
        """Generate comprehensive cost report."""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=period_days)

        # Filter data for period
        period_data = [
            p for p in self.cost_data
            if start_date <= p.timestamp <= end_date
        ]

        # Calculate totals
        total_cost = sum(p.cost for p in period_data)

        # By provider
        cost_by_provider: dict[str, float] = {}
        for point in period_data:
            provider = point.provider.value
            cost_by_provider[provider] = cost_by_provider.get(provider, 0) + point.cost

        # By category
        cost_by_category: dict[str, float] = {}
        for point in period_data:
            category = point.category.value
            cost_by_category[category] = cost_by_category.get(category, 0) + point.cost

        # By region
        cost_by_region: dict[str, float] = {}
        for point in period_data:
            if point.region:
                cost_by_region[point.region] = cost_by_region.get(point.region, 0) + point.cost

        # Top resources
        resource_costs: dict[str, float] = {}
        for point in period_data:
            resource_costs[point.resource_id] = resource_costs.get(point.resource_id, 0) + point.cost

        top_resources = [
            {"resource_id": rid, "cost": cost}
            for rid, cost in sorted(resource_costs.items(), key=lambda x: x[1], reverse=True)[:10]
        ]

        # Calculate MoM change
        prev_start = start_date - timedelta(days=period_days)
        prev_data = [
            p for p in self.cost_data
            if prev_start <= p.timestamp < start_date
        ]
        prev_total = sum(p.cost for p in prev_data)
        mom_change = ((total_cost - prev_total) / prev_total * 100) if prev_total > 0 else 0

        # Total potential savings
        potential_savings = sum(r.monthly_savings for r in self.recommendations)

        return CostReport(
            report_id=f"report-{datetime.now().timestamp():.0f}",
            period_start=start_date,
            period_end=end_date,
            total_cost=total_cost,
            cost_by_provider=cost_by_provider,
            cost_by_category=cost_by_category,
            cost_by_region=cost_by_region,
            top_resources=top_resources,
            month_over_month_change=mom_change,
            recommendations=self.recommendations,
            anomalies=self.anomalies,
            potential_savings=potential_savings,
        )

    def get_savings_summary(self) -> dict[str, Any]:
        """Get summary of potential savings."""
        by_type: dict[str, float] = {}
        by_provider: dict[str, float] = {}

        for rec in self.recommendations:
            opt_type = rec.optimization_type.value
            by_type[opt_type] = by_type.get(opt_type, 0) + rec.monthly_savings

            provider = rec.provider.value
            by_provider[provider] = by_provider.get(provider, 0) + rec.monthly_savings

        return {
            "total_monthly_savings": sum(r.monthly_savings for r in self.recommendations),
            "total_annual_savings": sum(r.monthly_savings for r in self.recommendations) * 12,
            "recommendation_count": len(self.recommendations),
            "savings_by_type": by_type,
            "savings_by_provider": by_provider,
        }

    def export_data(self, format: str = "json") -> str:
        """Export all optimization data."""
        data = {
            "cost_data": [p.to_dict() for p in self.cost_data[-1000:]],  # Last 1000
            "recommendations": [r.to_dict() for r in self.recommendations],
            "anomalies": [a.to_dict() for a in self.anomalies],
            "budgets": [b.to_dict() for b in self.budget_manager.get_all_budgets()],
            "savings_summary": self.get_savings_summary(),
            "generated_at": datetime.now().isoformat(),
        }

        if format == "json":
            return json.dumps(data, indent=2)
        return json.dumps(data)


# Global instance
cross_cloud_cost_optimizer = CrossCloudCostOptimizer()
