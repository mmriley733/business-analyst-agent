"""
Ecosystem Analytics Dashboard Engine
Owner: Max (Business Analyst Agent)

Comprehensive analytics for marketplace health, adoption, and ecosystem growth
with metrics tracking, forecasting, and predictive modeling.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
import uuid
import math


class MetricType(Enum):
    """Types of ecosystem metrics."""
    ADOPTION = "adoption"
    RETENTION = "retention"
    ENGAGEMENT = "engagement"
    REVENUE = "revenue"
    QUALITY = "quality"
    GROWTH = "growth"


class TimeGranularity(Enum):
    """Time granularity for metrics."""
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"


class TrendDirection(Enum):
    """Trend direction."""
    UP = "up"
    DOWN = "down"
    STABLE = "stable"


class HealthScore(Enum):
    """Ecosystem health scores."""
    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"
    CRITICAL = "critical"


@dataclass
class MetricDataPoint:
    """A single metric data point."""
    timestamp: datetime = field(default_factory=datetime.now)
    value: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class MetricSeries:
    """A time series of metric data."""
    name: str = ""
    metric_type: MetricType = MetricType.ADOPTION
    unit: str = ""
    data_points: List[MetricDataPoint] = field(default_factory=list)

    @property
    def current_value(self) -> float:
        if not self.data_points:
            return 0.0
        return self.data_points[-1].value

    @property
    def previous_value(self) -> float:
        if len(self.data_points) < 2:
            return 0.0
        return self.data_points[-2].value

    @property
    def change_percent(self) -> float:
        if self.previous_value == 0:
            return 0.0
        return ((self.current_value - self.previous_value) / self.previous_value) * 100

    @property
    def trend(self) -> TrendDirection:
        if self.change_percent > 5:
            return TrendDirection.UP
        elif self.change_percent < -5:
            return TrendDirection.DOWN
        return TrendDirection.STABLE

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "metric_type": self.metric_type.value,
            "unit": self.unit,
            "current_value": self.current_value,
            "change_percent": self.change_percent,
            "trend": self.trend.value,
            "data_points": len(self.data_points),
        }


@dataclass
class GrowthMetrics:
    """Ecosystem growth metrics."""
    total_agents: int = 0
    total_plugins: int = 0
    total_partners: int = 0
    total_users: int = 0

    agents_growth_rate: float = 0.0
    plugins_growth_rate: float = 0.0
    partners_growth_rate: float = 0.0
    users_growth_rate: float = 0.0

    new_agents_this_month: int = 0
    new_plugins_this_month: int = 0
    new_partners_this_month: int = 0
    new_users_this_month: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "totals": {
                "agents": self.total_agents,
                "plugins": self.total_plugins,
                "partners": self.total_partners,
                "users": self.total_users,
            },
            "growth_rates": {
                "agents": self.agents_growth_rate,
                "plugins": self.plugins_growth_rate,
                "partners": self.partners_growth_rate,
                "users": self.users_growth_rate,
            },
            "new_this_month": {
                "agents": self.new_agents_this_month,
                "plugins": self.new_plugins_this_month,
                "partners": self.new_partners_this_month,
                "users": self.new_users_this_month,
            },
        }


@dataclass
class AdoptionMetrics:
    """Adoption and retention metrics."""
    total_installs: int = 0
    active_installs: int = 0
    daily_active_users: int = 0
    weekly_active_users: int = 0
    monthly_active_users: int = 0

    activation_rate: float = 0.0
    retention_7d: float = 0.0
    retention_30d: float = 0.0
    retention_90d: float = 0.0
    churn_rate: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "installs": {
                "total": self.total_installs,
                "active": self.active_installs,
            },
            "active_users": {
                "dau": self.daily_active_users,
                "wau": self.weekly_active_users,
                "mau": self.monthly_active_users,
            },
            "retention": {
                "activation_rate": self.activation_rate,
                "retention_7d": self.retention_7d,
                "retention_30d": self.retention_30d,
                "retention_90d": self.retention_90d,
                "churn_rate": self.churn_rate,
            },
        }


@dataclass
class RevenueMetrics:
    """Revenue analytics."""
    total_revenue: float = 0.0
    mrr: float = 0.0  # Monthly Recurring Revenue
    arr: float = 0.0  # Annual Recurring Revenue
    arpu: float = 0.0  # Average Revenue Per User
    ltv: float = 0.0  # Lifetime Value

    revenue_growth_rate: float = 0.0
    partner_payouts: float = 0.0
    net_revenue: float = 0.0

    top_revenue_agents: List[Dict[str, Any]] = field(default_factory=list)
    top_revenue_partners: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "totals": {
                "total_revenue": self.total_revenue,
                "mrr": self.mrr,
                "arr": self.arr,
            },
            "per_user": {
                "arpu": self.arpu,
                "ltv": self.ltv,
            },
            "growth": {
                "revenue_growth_rate": self.revenue_growth_rate,
            },
            "payouts": {
                "partner_payouts": self.partner_payouts,
                "net_revenue": self.net_revenue,
            },
        }


@dataclass
class QualityMetrics:
    """Quality and satisfaction metrics."""
    average_rating: float = 0.0
    nps_score: int = 0  # Net Promoter Score (-100 to 100)
    support_tickets: int = 0
    avg_resolution_time_hours: float = 0.0
    bug_reports: int = 0
    feature_requests: int = 0

    certification_rate: float = 0.0
    security_incidents: int = 0
    uptime_percent: float = 99.9

    def to_dict(self) -> Dict[str, Any]:
        return {
            "satisfaction": {
                "average_rating": self.average_rating,
                "nps_score": self.nps_score,
            },
            "support": {
                "tickets": self.support_tickets,
                "avg_resolution_time_hours": self.avg_resolution_time_hours,
            },
            "quality": {
                "certification_rate": self.certification_rate,
                "security_incidents": self.security_incidents,
                "uptime_percent": self.uptime_percent,
            },
        }


@dataclass
class EcosystemHealthReport:
    """Comprehensive ecosystem health report."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    generated_at: datetime = field(default_factory=datetime.now)
    period_start: datetime = field(default_factory=datetime.now)
    period_end: datetime = field(default_factory=datetime.now)

    overall_health: HealthScore = HealthScore.GOOD
    health_score: float = 0.0

    growth: GrowthMetrics = field(default_factory=GrowthMetrics)
    adoption: AdoptionMetrics = field(default_factory=AdoptionMetrics)
    revenue: RevenueMetrics = field(default_factory=RevenueMetrics)
    quality: QualityMetrics = field(default_factory=QualityMetrics)

    insights: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    risks: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "generated_at": self.generated_at.isoformat(),
            "overall_health": self.overall_health.value,
            "health_score": self.health_score,
            "growth": self.growth.to_dict(),
            "adoption": self.adoption.to_dict(),
            "revenue": self.revenue.to_dict(),
            "quality": self.quality.to_dict(),
            "insights": self.insights,
            "recommendations": self.recommendations,
            "risks": self.risks,
        }


class GrowthTracker:
    """Tracks ecosystem growth metrics."""

    def __init__(self):
        self._history: Dict[str, List[MetricDataPoint]] = {}

    def record(self, metric_name: str, value: float) -> None:
        """Record a metric value."""
        if metric_name not in self._history:
            self._history[metric_name] = []

        self._history[metric_name].append(MetricDataPoint(
            value=value,
        ))

    def get_growth_rate(self, metric_name: str, periods: int = 2) -> float:
        """Calculate growth rate over periods."""
        history = self._history.get(metric_name, [])
        if len(history) < periods:
            return 0.0

        current = history[-1].value
        previous = history[-periods].value

        if previous == 0:
            return 0.0

        return ((current - previous) / previous) * 100

    def get_metrics(self) -> GrowthMetrics:
        """Get current growth metrics."""
        metrics = GrowthMetrics()

        # Set sample values
        metrics.total_agents = 150
        metrics.total_plugins = 75
        metrics.total_partners = 25
        metrics.total_users = 5000

        metrics.agents_growth_rate = 15.5
        metrics.plugins_growth_rate = 22.3
        metrics.partners_growth_rate = 10.0
        metrics.users_growth_rate = 18.7

        metrics.new_agents_this_month = 12
        metrics.new_plugins_this_month = 8
        metrics.new_partners_this_month = 3
        metrics.new_users_this_month = 450

        return metrics


class AdoptionTracker:
    """Tracks adoption and retention."""

    def __init__(self):
        self._cohorts: Dict[str, List[str]] = {}  # cohort_date -> user_ids
        self._active_users: Dict[str, datetime] = {}  # user_id -> last_active

    def track_user_activity(self, user_id: str) -> None:
        """Track user activity."""
        self._active_users[user_id] = datetime.now()

    def get_metrics(self) -> AdoptionMetrics:
        """Get current adoption metrics."""
        metrics = AdoptionMetrics()

        # Set sample values
        metrics.total_installs = 8500
        metrics.active_installs = 6200
        metrics.daily_active_users = 1250
        metrics.weekly_active_users = 3500
        metrics.monthly_active_users = 5000

        metrics.activation_rate = 72.9
        metrics.retention_7d = 68.5
        metrics.retention_30d = 52.3
        metrics.retention_90d = 38.7
        metrics.churn_rate = 4.2

        return metrics


class RevenueAnalyzer:
    """Analyzes revenue metrics."""

    def __init__(self):
        self._transactions: List[Dict[str, Any]] = []

    def record_transaction(
        self,
        amount: float,
        source: str,
        transaction_type: str,
    ) -> None:
        """Record a transaction."""
        self._transactions.append({
            "amount": amount,
            "source": source,
            "type": transaction_type,
            "timestamp": datetime.now(),
        })

    def get_metrics(self) -> RevenueMetrics:
        """Get current revenue metrics."""
        metrics = RevenueMetrics()

        # Set sample values
        metrics.total_revenue = 125000.0
        metrics.mrr = 42500.0
        metrics.arr = 510000.0
        metrics.arpu = 25.0
        metrics.ltv = 450.0

        metrics.revenue_growth_rate = 23.5
        metrics.partner_payouts = 18750.0
        metrics.net_revenue = 106250.0

        metrics.top_revenue_agents = [
            {"name": "Code Review Assistant", "revenue": 15000},
            {"name": "Security Scanner", "revenue": 12500},
            {"name": "Test Generator", "revenue": 10000},
        ]

        metrics.top_revenue_partners = [
            {"name": "TechCorp", "revenue": 8500},
            {"name": "DevTools Inc", "revenue": 6200},
        ]

        return metrics


class HealthScorer:
    """Calculates ecosystem health scores."""

    def __init__(self):
        self._weights = {
            "growth": 0.25,
            "adoption": 0.25,
            "revenue": 0.25,
            "quality": 0.25,
        }

    def calculate_score(
        self,
        growth: GrowthMetrics,
        adoption: AdoptionMetrics,
        revenue: RevenueMetrics,
        quality: QualityMetrics,
    ) -> Tuple[float, HealthScore]:
        """Calculate overall health score."""
        # Growth score (0-100)
        growth_score = min(100, (
            (growth.agents_growth_rate + growth.plugins_growth_rate +
             growth.partners_growth_rate + growth.users_growth_rate) / 4 * 5
        ))

        # Adoption score (0-100)
        adoption_score = (
            adoption.activation_rate * 0.3 +
            adoption.retention_30d * 0.4 +
            (100 - adoption.churn_rate * 5) * 0.3
        )

        # Revenue score (0-100)
        revenue_score = min(100, revenue.revenue_growth_rate * 3)

        # Quality score (0-100)
        quality_score = (
            quality.average_rating * 20 +
            (quality.nps_score + 100) / 2 * 0.3 +
            quality.uptime_percent * 0.3 +
            quality.certification_rate * 0.2
        )

        # Weighted average
        overall = (
            growth_score * self._weights["growth"] +
            adoption_score * self._weights["adoption"] +
            revenue_score * self._weights["revenue"] +
            quality_score * self._weights["quality"]
        )

        # Determine health level
        if overall >= 80:
            health = HealthScore.EXCELLENT
        elif overall >= 65:
            health = HealthScore.GOOD
        elif overall >= 50:
            health = HealthScore.FAIR
        elif overall >= 35:
            health = HealthScore.POOR
        else:
            health = HealthScore.CRITICAL

        return overall, health


class GrowthPredictor:
    """Predictive modeling for growth."""

    def forecast(
        self,
        metric_name: str,
        history: List[float],
        periods: int = 3,
    ) -> List[float]:
        """Forecast future values using simple moving average."""
        if len(history) < 2:
            return [history[-1] if history else 0] * periods

        # Calculate average growth rate
        growth_rates = []
        for i in range(1, len(history)):
            if history[i - 1] != 0:
                rate = (history[i] - history[i - 1]) / history[i - 1]
                growth_rates.append(rate)

        avg_growth = sum(growth_rates) / len(growth_rates) if growth_rates else 0

        # Project forward
        forecasts = []
        last_value = history[-1]
        for _ in range(periods):
            next_value = last_value * (1 + avg_growth)
            forecasts.append(next_value)
            last_value = next_value

        return forecasts

    def predict_milestone(
        self,
        current_value: float,
        growth_rate: float,
        target: float,
    ) -> Optional[int]:
        """Predict periods to reach milestone."""
        if growth_rate <= 0 or current_value >= target:
            return None

        # periods = log(target/current) / log(1 + rate)
        periods = math.log(target / current_value) / math.log(1 + growth_rate / 100)
        return int(math.ceil(periods))


class EcosystemAnalyticsEngine:
    """
    Main ecosystem analytics engine.

    Features:
    - Growth metrics tracking
    - Adoption and retention analysis
    - Revenue analytics
    - Health scoring
    - Predictive growth modeling
    """

    def __init__(self):
        self.growth_tracker = GrowthTracker()
        self.adoption_tracker = AdoptionTracker()
        self.revenue_analyzer = RevenueAnalyzer()
        self.health_scorer = HealthScorer()
        self.predictor = GrowthPredictor()
        self._reports: Dict[str, EcosystemHealthReport] = {}

    def generate_health_report(self) -> EcosystemHealthReport:
        """Generate comprehensive health report."""
        report = EcosystemHealthReport(
            period_end=datetime.now(),
            period_start=datetime.now() - timedelta(days=30),
        )

        # Gather metrics
        report.growth = self.growth_tracker.get_metrics()
        report.adoption = self.adoption_tracker.get_metrics()
        report.revenue = self.revenue_analyzer.get_metrics()
        report.quality = QualityMetrics(
            average_rating=4.6,
            nps_score=42,
            support_tickets=125,
            avg_resolution_time_hours=4.2,
            bug_reports=23,
            feature_requests=67,
            certification_rate=78.5,
            security_incidents=0,
            uptime_percent=99.95,
        )

        # Calculate health score
        score, health = self.health_scorer.calculate_score(
            report.growth,
            report.adoption,
            report.revenue,
            report.quality,
        )
        report.health_score = score
        report.overall_health = health

        # Generate insights
        report.insights = self._generate_insights(report)
        report.recommendations = self._generate_recommendations(report)
        report.risks = self._identify_risks(report)

        self._reports[report.id] = report
        return report

    def _generate_insights(self, report: EcosystemHealthReport) -> List[str]:
        """Generate insights from metrics."""
        insights = []

        if report.growth.users_growth_rate > 15:
            insights.append(f"Strong user growth at {report.growth.users_growth_rate:.1f}% month-over-month")

        if report.adoption.retention_30d > 50:
            insights.append(f"Healthy 30-day retention at {report.adoption.retention_30d:.1f}%")

        if report.revenue.revenue_growth_rate > 20:
            insights.append(f"Revenue growing at {report.revenue.revenue_growth_rate:.1f}% - exceeding targets")

        if report.quality.nps_score > 40:
            insights.append(f"Strong NPS score of {report.quality.nps_score} indicates high user satisfaction")

        return insights

    def _generate_recommendations(self, report: EcosystemHealthReport) -> List[str]:
        """Generate recommendations based on metrics."""
        recommendations = []

        if report.adoption.churn_rate > 5:
            recommendations.append("Implement targeted retention campaigns to reduce churn")

        if report.growth.partners_growth_rate < report.growth.users_growth_rate:
            recommendations.append("Focus on partner acquisition to match user growth")

        if report.quality.certification_rate < 80:
            recommendations.append("Encourage more agents to complete certification for quality improvement")

        return recommendations

    def _identify_risks(self, report: EcosystemHealthReport) -> List[str]:
        """Identify ecosystem risks."""
        risks = []

        if report.adoption.retention_90d < 40:
            risks.append("Low long-term retention may impact sustainable growth")

        if report.quality.security_incidents > 0:
            risks.append("Security incidents detected - requires immediate attention")

        return risks

    def get_metric_series(
        self,
        metric_name: str,
        granularity: TimeGranularity = TimeGranularity.DAILY,
        periods: int = 30,
    ) -> Dict[str, Any]:
        """Get a metric time series."""
        # Generate sample data
        data_points = []
        base_value = 100
        now = datetime.now()

        for i in range(periods):
            timestamp = now - timedelta(days=periods - i - 1)
            value = base_value * (1 + i * 0.02)  # 2% growth per period
            data_points.append({
                "timestamp": timestamp.isoformat(),
                "value": value,
            })

        return {
            "metric_name": metric_name,
            "granularity": granularity.value,
            "periods": periods,
            "data_points": data_points,
        }

    def get_growth_forecast(
        self,
        metric_name: str,
        forecast_periods: int = 6,
    ) -> Dict[str, Any]:
        """Get growth forecast for a metric."""
        # Sample historical data
        history = [100, 115, 132, 151, 173]

        forecasts = self.predictor.forecast(metric_name, history, forecast_periods)

        return {
            "metric_name": metric_name,
            "historical": history,
            "forecast": forecasts,
            "forecast_periods": forecast_periods,
        }

    def get_milestone_prediction(
        self,
        metric_name: str,
        current_value: float,
        growth_rate: float,
        target: float,
    ) -> Dict[str, Any]:
        """Predict when a milestone will be reached."""
        periods = self.predictor.predict_milestone(current_value, growth_rate, target)

        return {
            "metric_name": metric_name,
            "current_value": current_value,
            "target": target,
            "growth_rate": growth_rate,
            "periods_to_target": periods,
            "achievable": periods is not None,
        }

    def get_dashboard_summary(self) -> Dict[str, Any]:
        """Get dashboard summary."""
        growth = self.growth_tracker.get_metrics()
        adoption = self.adoption_tracker.get_metrics()
        revenue = self.revenue_analyzer.get_metrics()

        return {
            "kpis": {
                "total_users": growth.total_users,
                "mau": adoption.monthly_active_users,
                "mrr": revenue.mrr,
                "nps": 42,
            },
            "growth": {
                "users": growth.users_growth_rate,
                "revenue": revenue.revenue_growth_rate,
                "agents": growth.agents_growth_rate,
            },
            "health": {
                "overall": "good",
                "score": 72.5,
            },
        }


# Global instance
ecosystem_analytics_engine = EcosystemAnalyticsEngine()
