"""
Capacity Planning

Resource utilization forecasting and scaling recommendations.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from enum import Enum
import statistics


class ResourceType(Enum):
    """Types of resources to plan."""
    CPU = "cpu"
    MEMORY = "memory"
    STORAGE = "storage"
    NETWORK = "network"
    DATABASE_CONNECTIONS = "db_connections"
    API_REQUESTS = "api_requests"
    USERS = "users"
    CUSTOM = "custom"


class ScalingDirection(Enum):
    """Scaling direction."""
    UP = "up"
    DOWN = "down"
    NONE = "none"


class ScalingUrgency(Enum):
    """Urgency of scaling action."""
    IMMEDIATE = "immediate"  # Within hours
    SOON = "soon"            # Within days
    PLANNED = "planned"      # Within weeks
    OPTIONAL = "optional"    # Nice to have


@dataclass
class ResourceUtilization:
    """Current resource utilization."""
    resource_type: ResourceType
    current_usage: float
    capacity: float
    unit: str = ""

    # Timestamps
    timestamp: datetime = field(default_factory=datetime.now)

    # History
    history: List[Tuple[datetime, float]] = field(default_factory=list)

    @property
    def utilization_percent(self) -> float:
        if self.capacity == 0:
            return 0.0
        return (self.current_usage / self.capacity) * 100

    @property
    def available(self) -> float:
        return max(0, self.capacity - self.current_usage)


@dataclass
class CapacityForecast:
    """Forecast for resource capacity."""
    resource_type: ResourceType
    current_utilization: float

    # Forecast values
    forecast_values: List[float] = field(default_factory=list)
    forecast_timestamps: List[datetime] = field(default_factory=list)

    # Key predictions
    time_to_threshold: Optional[timedelta] = None  # Time until hitting threshold
    peak_utilization: float = 0.0
    avg_utilization: float = 0.0

    # Confidence
    confidence: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "resource": self.resource_type.value,
            "current_utilization": self.current_utilization,
            "peak_utilization": self.peak_utilization,
            "avg_utilization": self.avg_utilization,
            "time_to_threshold": str(self.time_to_threshold) if self.time_to_threshold else None,
            "confidence": self.confidence,
        }


@dataclass
class ScalingRecommendation:
    """Recommendation for scaling resources."""
    resource_type: ResourceType
    direction: ScalingDirection
    urgency: ScalingUrgency

    # Details
    current_capacity: float
    recommended_capacity: float
    change_amount: float
    change_percent: float

    # Reasoning
    reason: str
    supporting_data: Dict[str, Any] = field(default_factory=dict)

    # Cost impact (if available)
    estimated_cost_change: Optional[float] = None

    # Timing
    recommended_by: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "resource": self.resource_type.value,
            "direction": self.direction.value,
            "urgency": self.urgency.value,
            "current_capacity": self.current_capacity,
            "recommended_capacity": self.recommended_capacity,
            "change_percent": self.change_percent,
            "reason": self.reason,
            "recommended_by": self.recommended_by.isoformat() if self.recommended_by else None,
        }


class CapacityPlanner:
    """
    Capacity planning engine.

    Features:
    - Resource utilization tracking
    - Capacity forecasting
    - Scaling recommendations
    - Threshold alerting
    """

    def __init__(self):
        self._resources: Dict[ResourceType, ResourceUtilization] = {}
        self._thresholds: Dict[ResourceType, float] = {}
        self._history_limit = 1000

        self._setup_default_thresholds()

    def _setup_default_thresholds(self) -> None:
        """Set up default warning thresholds."""
        self._thresholds = {
            ResourceType.CPU: 80.0,
            ResourceType.MEMORY: 85.0,
            ResourceType.STORAGE: 90.0,
            ResourceType.NETWORK: 75.0,
            ResourceType.DATABASE_CONNECTIONS: 80.0,
            ResourceType.API_REQUESTS: 85.0,
            ResourceType.USERS: 90.0,
            ResourceType.CUSTOM: 80.0,
        }

    def record_utilization(
        self,
        resource_type: ResourceType,
        current_usage: float,
        capacity: float,
        unit: str = ""
    ) -> ResourceUtilization:
        """Record current resource utilization."""
        if resource_type not in self._resources:
            self._resources[resource_type] = ResourceUtilization(
                resource_type=resource_type,
                current_usage=current_usage,
                capacity=capacity,
                unit=unit
            )
        else:
            resource = self._resources[resource_type]
            # Add to history
            resource.history.append((datetime.now(), resource.current_usage))

            # Trim history
            if len(resource.history) > self._history_limit:
                resource.history = resource.history[-self._history_limit:]

            # Update current
            resource.current_usage = current_usage
            resource.capacity = capacity
            resource.timestamp = datetime.now()

        return self._resources[resource_type]

    def get_forecast(
        self,
        resource_type: ResourceType,
        periods: int = 24,
        interval_hours: int = 1
    ) -> CapacityForecast:
        """Forecast resource utilization."""
        resource = self._resources.get(resource_type)

        if not resource or len(resource.history) < 5:
            return CapacityForecast(
                resource_type=resource_type,
                current_utilization=resource.utilization_percent if resource else 0,
                confidence=0.0
            )

        # Extract historical values
        values = [h[1] for h in resource.history]
        capacity = resource.capacity

        # Calculate utilization percentages
        utilization_history = [(v / capacity) * 100 for v in values]

        # Simple exponential smoothing forecast
        alpha = 0.3
        level = utilization_history[0]

        for value in utilization_history[1:]:
            level = alpha * value + (1 - alpha) * level

        # Calculate trend
        if len(utilization_history) > 10:
            recent = utilization_history[-10:]
            older = utilization_history[-20:-10] if len(utilization_history) >= 20 else utilization_history[:10]
            trend = (statistics.mean(recent) - statistics.mean(older)) / 10
        else:
            trend = 0

        # Generate forecast
        forecast_values = []
        forecast_timestamps = []
        current_level = level

        for i in range(periods):
            forecast_value = current_level + trend * i
            forecast_values.append(min(100, max(0, forecast_value)))
            forecast_timestamps.append(
                datetime.now() + timedelta(hours=interval_hours * (i + 1))
            )

        # Calculate time to threshold
        threshold = self._thresholds.get(resource_type, 80)
        time_to_threshold = None

        if level < threshold and trend > 0:
            periods_to_threshold = (threshold - level) / trend
            if periods_to_threshold > 0:
                time_to_threshold = timedelta(hours=interval_hours * periods_to_threshold)

        # Calculate confidence
        if len(utilization_history) > 20:
            residuals = [
                utilization_history[i] - (utilization_history[i-1] * (1-alpha) + alpha * utilization_history[i-1])
                for i in range(1, len(utilization_history))
            ]
            std_error = statistics.stdev(residuals) if len(residuals) > 1 else 10
            confidence = max(0, 1 - (std_error / 50))
        else:
            confidence = 0.5

        return CapacityForecast(
            resource_type=resource_type,
            current_utilization=resource.utilization_percent,
            forecast_values=forecast_values,
            forecast_timestamps=forecast_timestamps,
            time_to_threshold=time_to_threshold,
            peak_utilization=max(forecast_values) if forecast_values else 0,
            avg_utilization=statistics.mean(forecast_values) if forecast_values else 0,
            confidence=confidence
        )

    def get_recommendations(
        self,
        resource_type: Optional[ResourceType] = None
    ) -> List[ScalingRecommendation]:
        """Get scaling recommendations."""
        recommendations = []

        resources = [resource_type] if resource_type else list(self._resources.keys())

        for res_type in resources:
            resource = self._resources.get(res_type)
            if not resource:
                continue

            forecast = self.get_forecast(res_type)
            recommendation = self._generate_recommendation(resource, forecast)

            if recommendation:
                recommendations.append(recommendation)

        # Sort by urgency
        urgency_order = {
            ScalingUrgency.IMMEDIATE: 0,
            ScalingUrgency.SOON: 1,
            ScalingUrgency.PLANNED: 2,
            ScalingUrgency.OPTIONAL: 3,
        }
        recommendations.sort(key=lambda r: urgency_order[r.urgency])

        return recommendations

    def _generate_recommendation(
        self,
        resource: ResourceUtilization,
        forecast: CapacityForecast
    ) -> Optional[ScalingRecommendation]:
        """Generate scaling recommendation for a resource."""
        threshold = self._thresholds.get(resource.resource_type, 80)
        current_util = resource.utilization_percent

        # Check if scaling up is needed
        if current_util > threshold:
            # Immediate scaling needed
            new_capacity = resource.capacity * 1.5
            return ScalingRecommendation(
                resource_type=resource.resource_type,
                direction=ScalingDirection.UP,
                urgency=ScalingUrgency.IMMEDIATE,
                current_capacity=resource.capacity,
                recommended_capacity=new_capacity,
                change_amount=new_capacity - resource.capacity,
                change_percent=50.0,
                reason=f"Current utilization ({current_util:.1f}%) exceeds threshold ({threshold:.1f}%)",
                recommended_by=datetime.now() + timedelta(hours=1),
                supporting_data={
                    "current_utilization": current_util,
                    "threshold": threshold,
                }
            )

        elif forecast.peak_utilization > threshold:
            # Proactive scaling needed
            urgency = ScalingUrgency.SOON if forecast.peak_utilization > threshold + 10 else ScalingUrgency.PLANNED

            # Calculate needed capacity
            needed_headroom = 1.2  # 20% headroom
            peak_usage = (forecast.peak_utilization / 100) * resource.capacity
            new_capacity = peak_usage * needed_headroom

            if new_capacity > resource.capacity:
                return ScalingRecommendation(
                    resource_type=resource.resource_type,
                    direction=ScalingDirection.UP,
                    urgency=urgency,
                    current_capacity=resource.capacity,
                    recommended_capacity=new_capacity,
                    change_amount=new_capacity - resource.capacity,
                    change_percent=((new_capacity / resource.capacity) - 1) * 100,
                    reason=f"Forecasted peak utilization ({forecast.peak_utilization:.1f}%) will exceed threshold",
                    recommended_by=datetime.now() + timedelta(days=7 if urgency == ScalingUrgency.PLANNED else 2),
                    supporting_data={
                        "forecasted_peak": forecast.peak_utilization,
                        "time_to_threshold": str(forecast.time_to_threshold) if forecast.time_to_threshold else None,
                    }
                )

        elif current_util < threshold * 0.3 and forecast.avg_utilization < threshold * 0.3:
            # Consider scaling down
            new_capacity = resource.capacity * 0.5
            min_capacity = resource.current_usage * 1.5  # Keep 50% headroom

            if new_capacity >= min_capacity:
                return ScalingRecommendation(
                    resource_type=resource.resource_type,
                    direction=ScalingDirection.DOWN,
                    urgency=ScalingUrgency.OPTIONAL,
                    current_capacity=resource.capacity,
                    recommended_capacity=max(new_capacity, min_capacity),
                    change_amount=resource.capacity - new_capacity,
                    change_percent=50.0,
                    reason=f"Consistently low utilization ({current_util:.1f}%) suggests over-provisioning",
                    supporting_data={
                        "avg_utilization": forecast.avg_utilization,
                    }
                )

        return None

    def set_threshold(self, resource_type: ResourceType, threshold: float) -> None:
        """Set warning threshold for a resource type."""
        self._thresholds[resource_type] = max(0, min(100, threshold))

    def get_status_summary(self) -> Dict[str, Any]:
        """Get summary of all resource statuses."""
        summary = {
            "resources": {},
            "alerts": [],
            "recommendations_count": 0,
        }

        for res_type, resource in self._resources.items():
            threshold = self._thresholds.get(res_type, 80)
            status = "ok"

            if resource.utilization_percent >= threshold:
                status = "critical"
                summary["alerts"].append({
                    "resource": res_type.value,
                    "utilization": resource.utilization_percent,
                    "threshold": threshold,
                })
            elif resource.utilization_percent >= threshold * 0.8:
                status = "warning"

            summary["resources"][res_type.value] = {
                "utilization": resource.utilization_percent,
                "capacity": resource.capacity,
                "current_usage": resource.current_usage,
                "threshold": threshold,
                "status": status,
            }

        recommendations = self.get_recommendations()
        summary["recommendations_count"] = len(recommendations)

        return summary

    def get_history(
        self,
        resource_type: ResourceType,
        hours: int = 24
    ) -> List[Tuple[datetime, float]]:
        """Get utilization history for a resource."""
        resource = self._resources.get(resource_type)
        if not resource:
            return []

        cutoff = datetime.now() - timedelta(hours=hours)
        return [
            (ts, (value / resource.capacity) * 100)
            for ts, value in resource.history
            if ts >= cutoff
        ]


# Global capacity planner
capacity_planner = CapacityPlanner()
