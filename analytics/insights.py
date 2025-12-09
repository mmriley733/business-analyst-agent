"""
Insight Engine

Automated insight generation and trend analysis.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Tuple
from datetime import datetime, timedelta
from enum import Enum
import statistics
import math


class InsightType(Enum):
    """Types of automated insights."""
    TREND = "trend"                # Trend analysis
    ANOMALY = "anomaly"            # Anomaly detection
    CORRELATION = "correlation"    # Correlation discovery
    FORECAST = "forecast"          # Prediction/forecast
    COMPARISON = "comparison"      # Period comparison
    THRESHOLD = "threshold"        # Threshold breach
    PATTERN = "pattern"            # Pattern recognition
    RECOMMENDATION = "recommendation"  # Action recommendation


class InsightSeverity(Enum):
    """Severity/importance of insights."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TrendType(Enum):
    """Types of trends."""
    INCREASING = "increasing"
    DECREASING = "decreasing"
    STABLE = "stable"
    VOLATILE = "volatile"
    SEASONAL = "seasonal"
    CYCLICAL = "cyclical"


@dataclass
class Insight:
    """An automatically generated insight."""
    id: str
    insight_type: InsightType
    title: str
    description: str

    # Data
    metric_name: str = ""
    metric_value: Optional[float] = None
    comparison_value: Optional[float] = None
    change_percent: Optional[float] = None

    # Classification
    severity: InsightSeverity = InsightSeverity.MEDIUM
    confidence: float = 0.0  # 0-1

    # Context
    time_period: str = ""
    affected_dimensions: List[str] = field(default_factory=list)

    # Actionable
    recommendation: str = ""
    related_insights: List[str] = field(default_factory=list)

    # Metadata
    generated_at: datetime = field(default_factory=datetime.now)
    expires_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.insight_type.value,
            "title": self.title,
            "description": self.description,
            "metric_name": self.metric_name,
            "metric_value": self.metric_value,
            "change_percent": self.change_percent,
            "severity": self.severity.value,
            "confidence": self.confidence,
            "recommendation": self.recommendation,
            "generated_at": self.generated_at.isoformat(),
        }


@dataclass
class TrendResult:
    """Result of trend analysis."""
    trend_type: TrendType
    slope: float
    r_squared: float  # Goodness of fit
    direction: str  # "up", "down", "flat"
    strength: str  # "strong", "moderate", "weak"
    forecast_value: Optional[float] = None
    confidence: float = 0.0


class TrendAnalyzer:
    """
    Analyzes trends in time series data.

    Features:
    - Linear trend detection
    - Seasonality detection
    - Change point detection
    - Forecasting
    """

    def __init__(self, min_data_points: int = 7):
        self.min_data_points = min_data_points

    def analyze(
        self,
        values: List[float],
        timestamps: Optional[List[datetime]] = None
    ) -> TrendResult:
        """Analyze trend in values."""
        if len(values) < self.min_data_points:
            return TrendResult(
                trend_type=TrendType.STABLE,
                slope=0.0,
                r_squared=0.0,
                direction="flat",
                strength="weak",
                confidence=0.0
            )

        # Calculate linear regression
        x = list(range(len(values)))
        slope, intercept, r_squared = self._linear_regression(x, values)

        # Determine direction and strength
        direction = "up" if slope > 0 else "down" if slope < 0 else "flat"

        avg_value = statistics.mean(values)
        relative_slope = abs(slope) / abs(avg_value) if avg_value != 0 else 0

        if relative_slope > 0.1:
            strength = "strong"
        elif relative_slope > 0.03:
            strength = "moderate"
        else:
            strength = "weak"

        # Determine trend type
        if r_squared > 0.8 and relative_slope > 0.03:
            trend_type = TrendType.INCREASING if slope > 0 else TrendType.DECREASING
        elif self._is_volatile(values):
            trend_type = TrendType.VOLATILE
        elif self._is_seasonal(values):
            trend_type = TrendType.SEASONAL
        else:
            trend_type = TrendType.STABLE

        # Forecast next value
        forecast = slope * len(values) + intercept

        return TrendResult(
            trend_type=trend_type,
            slope=slope,
            r_squared=r_squared,
            direction=direction,
            strength=strength,
            forecast_value=forecast,
            confidence=r_squared
        )

    def detect_anomalies(
        self,
        values: List[float],
        threshold_std: float = 2.5
    ) -> List[Tuple[int, float, str]]:
        """Detect anomalies in values."""
        if len(values) < 3:
            return []

        mean = statistics.mean(values)
        std = statistics.stdev(values)

        if std == 0:
            return []

        anomalies = []
        for i, value in enumerate(values):
            z_score = (value - mean) / std
            if abs(z_score) > threshold_std:
                anomaly_type = "high" if z_score > 0 else "low"
                anomalies.append((i, value, anomaly_type))

        return anomalies

    def detect_change_points(
        self,
        values: List[float],
        min_segment_size: int = 5
    ) -> List[int]:
        """Detect significant change points in data."""
        if len(values) < min_segment_size * 2:
            return []

        change_points = []

        for i in range(min_segment_size, len(values) - min_segment_size):
            left = values[i-min_segment_size:i]
            right = values[i:i+min_segment_size]

            left_mean = statistics.mean(left)
            right_mean = statistics.mean(right)

            # Check if means are significantly different
            pooled_std = statistics.stdev(values)
            if pooled_std > 0:
                t_stat = abs(left_mean - right_mean) / (pooled_std * math.sqrt(2/min_segment_size))
                if t_stat > 2.0:  # Approximate significance
                    change_points.append(i)

        return change_points

    def _linear_regression(
        self,
        x: List[float],
        y: List[float]
    ) -> Tuple[float, float, float]:
        """Calculate linear regression."""
        n = len(x)
        sum_x = sum(x)
        sum_y = sum(y)
        sum_xy = sum(xi * yi for xi, yi in zip(x, y))
        sum_x2 = sum(xi ** 2 for xi in x)

        denominator = n * sum_x2 - sum_x ** 2
        if denominator == 0:
            return 0.0, statistics.mean(y), 0.0

        slope = (n * sum_xy - sum_x * sum_y) / denominator
        intercept = (sum_y - slope * sum_x) / n

        # Calculate R-squared
        y_pred = [slope * xi + intercept for xi in x]
        ss_res = sum((yi - ypi) ** 2 for yi, ypi in zip(y, y_pred))
        ss_tot = sum((yi - sum_y/n) ** 2 for yi in y)

        r_squared = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0

        return slope, intercept, max(0, r_squared)

    def _is_volatile(self, values: List[float]) -> bool:
        """Check if values are volatile."""
        if len(values) < 3:
            return False

        mean = statistics.mean(values)
        if mean == 0:
            return False

        cv = statistics.stdev(values) / abs(mean)  # Coefficient of variation
        return cv > 0.3

    def _is_seasonal(self, values: List[float], period: int = 7) -> bool:
        """Check for seasonality (simplified)."""
        if len(values) < period * 2:
            return False

        # Compare same positions across periods
        correlations = []
        for offset in range(period):
            period_values = [values[i] for i in range(offset, len(values), period)]
            if len(period_values) > 2:
                correlations.append(statistics.stdev(period_values))

        if not correlations:
            return False

        # If within-period variance is less than overall, likely seasonal
        return statistics.mean(correlations) < statistics.stdev(values) * 0.7


class InsightEngine:
    """
    Generates automated insights from data.

    Features:
    - Trend insights
    - Anomaly insights
    - Comparison insights
    - Recommendations
    """

    def __init__(self):
        self.trend_analyzer = TrendAnalyzer()
        self._insight_generators: List[Callable] = []
        self._insights: List[Insight] = []
        self._setup_generators()

    def _setup_generators(self) -> None:
        """Set up insight generators."""
        self._insight_generators = [
            self._generate_trend_insights,
            self._generate_anomaly_insights,
            self._generate_comparison_insights,
        ]

    async def analyze(
        self,
        data: Dict[str, List[float]],
        timestamps: Optional[List[datetime]] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> List[Insight]:
        """Analyze data and generate insights."""
        import uuid
        insights = []

        for metric_name, values in data.items():
            if not values:
                continue

            # Run all generators
            for generator in self._insight_generators:
                try:
                    generated = generator(metric_name, values, timestamps, context)
                    insights.extend(generated)
                except Exception:
                    pass

        # Store and return
        self._insights.extend(insights)
        return insights

    def _generate_trend_insights(
        self,
        metric_name: str,
        values: List[float],
        timestamps: Optional[List[datetime]],
        context: Optional[Dict[str, Any]]
    ) -> List[Insight]:
        """Generate trend-based insights."""
        import uuid
        insights = []

        trend = self.trend_analyzer.analyze(values, timestamps)

        if trend.trend_type in (TrendType.INCREASING, TrendType.DECREASING):
            if trend.strength in ("strong", "moderate"):
                direction = "increasing" if trend.trend_type == TrendType.INCREASING else "decreasing"
                change = values[-1] - values[0]
                change_pct = (change / abs(values[0]) * 100) if values[0] != 0 else 0

                insights.append(Insight(
                    id=str(uuid.uuid4()),
                    insight_type=InsightType.TREND,
                    title=f"{metric_name} is {direction}",
                    description=f"{metric_name} has been {direction} over the analyzed period with {trend.strength} momentum.",
                    metric_name=metric_name,
                    metric_value=values[-1],
                    comparison_value=values[0],
                    change_percent=change_pct,
                    severity=InsightSeverity.HIGH if trend.strength == "strong" else InsightSeverity.MEDIUM,
                    confidence=trend.r_squared,
                    recommendation=self._get_trend_recommendation(metric_name, trend)
                ))

        if trend.trend_type == TrendType.VOLATILE:
            insights.append(Insight(
                id=str(uuid.uuid4()),
                insight_type=InsightType.TREND,
                title=f"{metric_name} shows high volatility",
                description=f"{metric_name} has been highly volatile, which may indicate instability or external factors.",
                metric_name=metric_name,
                metric_value=values[-1],
                severity=InsightSeverity.MEDIUM,
                confidence=0.7,
                recommendation="Consider investigating sources of volatility and implementing stabilization measures."
            ))

        return insights

    def _generate_anomaly_insights(
        self,
        metric_name: str,
        values: List[float],
        timestamps: Optional[List[datetime]],
        context: Optional[Dict[str, Any]]
    ) -> List[Insight]:
        """Generate anomaly-based insights."""
        import uuid
        insights = []

        anomalies = self.trend_analyzer.detect_anomalies(values)

        for idx, value, anomaly_type in anomalies:
            # Only report recent anomalies (last 20% of data)
            if idx >= len(values) * 0.8:
                mean = statistics.mean(values)
                deviation = ((value - mean) / mean * 100) if mean != 0 else 0

                insights.append(Insight(
                    id=str(uuid.uuid4()),
                    insight_type=InsightType.ANOMALY,
                    title=f"Unusual {anomaly_type} value detected in {metric_name}",
                    description=f"{metric_name} recorded an unusually {anomaly_type} value of {value:.2f}, which is {abs(deviation):.1f}% {'above' if anomaly_type == 'high' else 'below'} average.",
                    metric_name=metric_name,
                    metric_value=value,
                    comparison_value=mean,
                    change_percent=deviation,
                    severity=InsightSeverity.HIGH if abs(deviation) > 50 else InsightSeverity.MEDIUM,
                    confidence=0.85,
                    recommendation="Investigate the cause of this anomaly and determine if action is needed."
                ))

        return insights

    def _generate_comparison_insights(
        self,
        metric_name: str,
        values: List[float],
        timestamps: Optional[List[datetime]],
        context: Optional[Dict[str, Any]]
    ) -> List[Insight]:
        """Generate period comparison insights."""
        import uuid
        insights = []

        if len(values) < 14:
            return insights

        # Compare recent week to previous week
        recent = values[-7:]
        previous = values[-14:-7]

        recent_avg = statistics.mean(recent)
        previous_avg = statistics.mean(previous)

        if previous_avg != 0:
            change_pct = ((recent_avg - previous_avg) / abs(previous_avg)) * 100

            if abs(change_pct) > 10:
                direction = "increased" if change_pct > 0 else "decreased"
                severity = InsightSeverity.HIGH if abs(change_pct) > 30 else InsightSeverity.MEDIUM

                insights.append(Insight(
                    id=str(uuid.uuid4()),
                    insight_type=InsightType.COMPARISON,
                    title=f"{metric_name} {direction} week-over-week",
                    description=f"{metric_name} has {direction} by {abs(change_pct):.1f}% compared to the previous week.",
                    metric_name=metric_name,
                    metric_value=recent_avg,
                    comparison_value=previous_avg,
                    change_percent=change_pct,
                    time_period="week-over-week",
                    severity=severity,
                    confidence=0.9,
                    recommendation=f"Review factors contributing to this {'improvement' if (change_pct > 0) == (context.get('higher_is_better', True)) else 'decline'}."
                ))

        return insights

    def _get_trend_recommendation(self, metric_name: str, trend: TrendResult) -> str:
        """Get recommendation based on trend."""
        if trend.trend_type == TrendType.INCREASING:
            if trend.strength == "strong":
                return f"Monitor {metric_name} closely as it's growing rapidly. Consider capacity planning if this represents demand."
            return f"Continue monitoring {metric_name} as it shows healthy growth."

        elif trend.trend_type == TrendType.DECREASING:
            if trend.strength == "strong":
                return f"Investigate the rapid decline in {metric_name}. Identify root causes and take corrective action."
            return f"Review factors affecting {metric_name} to understand the downward trend."

        return "No specific action recommended at this time."

    def get_insights(
        self,
        insight_type: Optional[InsightType] = None,
        severity: Optional[InsightSeverity] = None,
        metric_name: Optional[str] = None,
        limit: int = 50
    ) -> List[Insight]:
        """Get insights with optional filtering."""
        results = []

        for insight in reversed(self._insights):
            if insight_type and insight.insight_type != insight_type:
                continue
            if severity and insight.severity != severity:
                continue
            if metric_name and insight.metric_name != metric_name:
                continue

            results.append(insight)

            if len(results) >= limit:
                break

        return results

    def get_summary(self) -> Dict[str, Any]:
        """Get summary of insights."""
        by_type: Dict[str, int] = {}
        by_severity: Dict[str, int] = {}

        for insight in self._insights:
            by_type[insight.insight_type.value] = by_type.get(insight.insight_type.value, 0) + 1
            by_severity[insight.severity.value] = by_severity.get(insight.severity.value, 0) + 1

        return {
            "total_insights": len(self._insights),
            "by_type": by_type,
            "by_severity": by_severity,
            "recent": [i.to_dict() for i in self._insights[-10:]],
        }


# Global insight engine
insight_engine = InsightEngine()
