"""
Execution Predictions

Machine learning-based predictions for execution time,
resource usage, anomaly detection, and capacity forecasting.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
from datetime import datetime, timedelta
from collections import defaultdict
import statistics
import math


class PredictionType(Enum):
    """Types of predictions."""
    EXECUTION_TIME = "execution_time"
    RESOURCE_USAGE = "resource_usage"
    COST = "cost"
    SUCCESS_RATE = "success_rate"
    CAPACITY = "capacity"


class AnomalyType(Enum):
    """Types of anomalies."""
    SPIKE = "spike"
    DROP = "drop"
    TREND_CHANGE = "trend_change"
    PATTERN_DEVIATION = "pattern_deviation"
    OUTLIER = "outlier"


class ModelType(Enum):
    """Prediction model types."""
    LINEAR_REGRESSION = "linear_regression"
    MOVING_AVERAGE = "moving_average"
    EXPONENTIAL_SMOOTHING = "exponential_smoothing"
    SEASONAL = "seasonal"
    ENSEMBLE = "ensemble"


@dataclass
class Prediction:
    """Prediction result."""
    prediction_type: PredictionType
    value: float
    confidence: float  # 0-1
    lower_bound: float
    upper_bound: float
    timestamp: datetime
    model_used: ModelType
    features_used: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Anomaly:
    """Detected anomaly."""
    anomaly_type: AnomalyType
    timestamp: datetime
    metric_name: str
    actual_value: float
    expected_value: float
    deviation: float
    severity: float  # 0-1
    context: Dict[str, Any] = field(default_factory=dict)


@dataclass
class CapacityForecast:
    """Capacity forecast."""
    resource: str
    current_usage: float
    current_capacity: float
    forecasts: List[Dict[str, Any]]  # {timestamp, predicted_usage, confidence}
    time_to_saturation: Optional[timedelta]
    recommendations: List[str]
    generated_at: datetime = field(default_factory=datetime.now)


@dataclass
class PredictionModel:
    """Base prediction model."""
    model_type: ModelType
    name: str
    trained_at: Optional[datetime] = None
    accuracy: float = 0.0
    features: List[str] = field(default_factory=list)
    parameters: Dict[str, Any] = field(default_factory=dict)

    def predict(self, features: Dict[str, float]) -> float:
        """Make prediction (override in subclass)."""
        raise NotImplementedError


class LinearRegressionModel(PredictionModel):
    """Simple linear regression model."""

    def __init__(self, name: str):
        super().__init__(
            model_type=ModelType.LINEAR_REGRESSION,
            name=name
        )
        self.coefficients: Dict[str, float] = {}
        self.intercept: float = 0.0

    def fit(
        self,
        X: List[Dict[str, float]],
        y: List[float]
    ) -> None:
        """Fit the model."""
        if not X or not y:
            return

        # Simple single-feature linear regression
        self.features = list(X[0].keys()) if X else []

        if len(self.features) == 1:
            feature = self.features[0]
            x_values = [d[feature] for d in X]

            x_mean = statistics.mean(x_values)
            y_mean = statistics.mean(y)

            numerator = sum((x - x_mean) * (yi - y_mean) for x, yi in zip(x_values, y))
            denominator = sum((x - x_mean) ** 2 for x in x_values)

            if denominator != 0:
                self.coefficients[feature] = numerator / denominator
                self.intercept = y_mean - self.coefficients[feature] * x_mean

        self.trained_at = datetime.now()

        # Calculate R-squared
        predictions = [self.predict(d) for d in X]
        ss_res = sum((yi - pred) ** 2 for yi, pred in zip(y, predictions))
        ss_tot = sum((yi - statistics.mean(y)) ** 2 for yi in y)
        self.accuracy = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0

    def predict(self, features: Dict[str, float]) -> float:
        """Make prediction."""
        result = self.intercept
        for feature, coef in self.coefficients.items():
            result += coef * features.get(feature, 0)
        return result


class MovingAverageModel(PredictionModel):
    """Moving average model."""

    def __init__(self, name: str, window: int = 7):
        super().__init__(
            model_type=ModelType.MOVING_AVERAGE,
            name=name,
            parameters={"window": window}
        )
        self.history: List[float] = []
        self.window = window

    def update(self, value: float) -> None:
        """Update with new value."""
        self.history.append(value)
        if len(self.history) > self.window * 2:
            self.history = self.history[-self.window * 2:]

    def predict(self, features: Dict[str, float] = None) -> float:
        """Predict next value."""
        if len(self.history) < self.window:
            return statistics.mean(self.history) if self.history else 0

        return statistics.mean(self.history[-self.window:])

    def predict_n(self, n: int) -> List[float]:
        """Predict next n values."""
        predictions = []
        temp_history = self.history.copy()

        for _ in range(n):
            pred = statistics.mean(temp_history[-self.window:])
            predictions.append(pred)
            temp_history.append(pred)

        return predictions


class ExponentialSmoothingModel(PredictionModel):
    """Exponential smoothing model."""

    def __init__(self, name: str, alpha: float = 0.3):
        super().__init__(
            model_type=ModelType.EXPONENTIAL_SMOOTHING,
            name=name,
            parameters={"alpha": alpha}
        )
        self.alpha = alpha
        self.level: Optional[float] = None
        self.history: List[float] = []

    def update(self, value: float) -> None:
        """Update with new value."""
        self.history.append(value)

        if self.level is None:
            self.level = value
        else:
            self.level = self.alpha * value + (1 - self.alpha) * self.level

    def predict(self, features: Dict[str, float] = None) -> float:
        """Predict next value."""
        return self.level if self.level is not None else 0

    def predict_with_trend(
        self,
        periods: int,
        beta: float = 0.1
    ) -> List[float]:
        """Predict with trend component."""
        if len(self.history) < 2:
            return [self.level or 0] * periods

        # Calculate trend
        trend = self.history[-1] - self.history[-2]

        predictions = []
        level = self.level or 0

        for i in range(periods):
            pred = level + (i + 1) * trend
            predictions.append(pred)

        return predictions


class ExecutionPredictor:
    """Predict execution metrics."""

    def __init__(self):
        self.models: Dict[str, PredictionModel] = {}
        self.execution_history: List[Dict[str, Any]] = []

    def record_execution(
        self,
        agent_id: str,
        task_type: str,
        duration_ms: float,
        tokens_used: int,
        success: bool,
        features: Dict[str, Any]
    ) -> None:
        """Record execution for training."""
        self.execution_history.append({
            "agent_id": agent_id,
            "task_type": task_type,
            "duration_ms": duration_ms,
            "tokens_used": tokens_used,
            "success": success,
            "features": features,
            "timestamp": datetime.now()
        })

        # Keep last 10000 records
        if len(self.execution_history) > 10000:
            self.execution_history = self.execution_history[-10000:]

    def train_models(self) -> None:
        """Train prediction models from history."""
        if len(self.execution_history) < 100:
            return

        # Train duration prediction model
        duration_model = LinearRegressionModel("duration_predictor")

        X = []
        y = []
        for record in self.execution_history:
            features = record.get("features", {})
            if "input_size" in features:
                X.append({"input_size": features["input_size"]})
                y.append(record["duration_ms"])

        if X and y:
            duration_model.fit(X, y)
            self.models["duration"] = duration_model

        # Train token prediction model
        token_model = LinearRegressionModel("token_predictor")

        X = []
        y = []
        for record in self.execution_history:
            features = record.get("features", {})
            if "input_size" in features:
                X.append({"input_size": features["input_size"]})
                y.append(record["tokens_used"])

        if X and y:
            token_model.fit(X, y)
            self.models["tokens"] = token_model

    def predict_execution_time(
        self,
        agent_id: str,
        task_type: str,
        input_size: int
    ) -> Prediction:
        """Predict execution time."""
        # Get historical data for this agent/task
        relevant = [
            r for r in self.execution_history
            if r["agent_id"] == agent_id and r["task_type"] == task_type
        ]

        if len(relevant) < 5:
            # Not enough data, use global model or default
            if "duration" in self.models:
                pred_value = self.models["duration"].predict({"input_size": input_size})
            else:
                pred_value = 1000.0  # Default 1 second

            return Prediction(
                prediction_type=PredictionType.EXECUTION_TIME,
                value=pred_value,
                confidence=0.3,
                lower_bound=pred_value * 0.5,
                upper_bound=pred_value * 2.0,
                timestamp=datetime.now(),
                model_used=ModelType.LINEAR_REGRESSION,
                features_used=["input_size"]
            )

        # Use historical data for this specific agent/task
        durations = [r["duration_ms"] for r in relevant]
        avg_duration = statistics.mean(durations)
        std_duration = statistics.stdev(durations) if len(durations) > 1 else avg_duration * 0.2

        # Adjust for input size
        sizes = [r["features"].get("input_size", 100) for r in relevant]
        avg_size = statistics.mean(sizes)
        size_factor = input_size / avg_size if avg_size > 0 else 1.0

        pred_value = avg_duration * size_factor

        return Prediction(
            prediction_type=PredictionType.EXECUTION_TIME,
            value=pred_value,
            confidence=0.7,
            lower_bound=pred_value - 2 * std_duration,
            upper_bound=pred_value + 2 * std_duration,
            timestamp=datetime.now(),
            model_used=ModelType.ENSEMBLE,
            features_used=["historical_duration", "input_size"],
            metadata={
                "samples": len(relevant),
                "avg_duration": avg_duration,
                "size_factor": size_factor
            }
        )

    def predict_success_rate(
        self,
        agent_id: str,
        task_type: str
    ) -> Prediction:
        """Predict success rate."""
        relevant = [
            r for r in self.execution_history
            if r["agent_id"] == agent_id and r["task_type"] == task_type
        ]

        if len(relevant) < 10:
            return Prediction(
                prediction_type=PredictionType.SUCCESS_RATE,
                value=0.95,
                confidence=0.3,
                lower_bound=0.8,
                upper_bound=1.0,
                timestamp=datetime.now(),
                model_used=ModelType.MOVING_AVERAGE
            )

        successes = sum(1 for r in relevant if r["success"])
        rate = successes / len(relevant)

        # Wilson score interval for confidence
        n = len(relevant)
        z = 1.96  # 95% confidence
        denominator = 1 + z * z / n
        center = (rate + z * z / (2 * n)) / denominator
        spread = z * math.sqrt((rate * (1 - rate) + z * z / (4 * n)) / n) / denominator

        return Prediction(
            prediction_type=PredictionType.SUCCESS_RATE,
            value=rate,
            confidence=0.8,
            lower_bound=max(0, center - spread),
            upper_bound=min(1, center + spread),
            timestamp=datetime.now(),
            model_used=ModelType.MOVING_AVERAGE,
            metadata={"samples": n}
        )


class ResourcePredictor:
    """Predict resource usage."""

    def __init__(self):
        self.cpu_model = ExponentialSmoothingModel("cpu_predictor", alpha=0.3)
        self.memory_model = ExponentialSmoothingModel("memory_predictor", alpha=0.3)
        self.history: List[Dict[str, float]] = []

    def record_usage(
        self,
        cpu_percent: float,
        memory_percent: float,
        timestamp: Optional[datetime] = None
    ) -> None:
        """Record resource usage."""
        self.cpu_model.update(cpu_percent)
        self.memory_model.update(memory_percent)

        self.history.append({
            "cpu": cpu_percent,
            "memory": memory_percent,
            "timestamp": timestamp or datetime.now()
        })

        if len(self.history) > 1440:  # Keep 24 hours at 1-min intervals
            self.history = self.history[-1440:]

    def predict_usage(
        self,
        minutes_ahead: int = 60
    ) -> Dict[str, Prediction]:
        """Predict resource usage."""
        cpu_pred = self.cpu_model.predict()
        memory_pred = self.memory_model.predict()

        # Calculate confidence based on history variance
        if len(self.history) > 10:
            cpu_values = [h["cpu"] for h in self.history[-100:]]
            memory_values = [h["memory"] for h in self.history[-100:]]

            cpu_std = statistics.stdev(cpu_values)
            memory_std = statistics.stdev(memory_values)
        else:
            cpu_std = 10.0
            memory_std = 10.0

        return {
            "cpu": Prediction(
                prediction_type=PredictionType.RESOURCE_USAGE,
                value=cpu_pred,
                confidence=0.7,
                lower_bound=max(0, cpu_pred - 2 * cpu_std),
                upper_bound=min(100, cpu_pred + 2 * cpu_std),
                timestamp=datetime.now() + timedelta(minutes=minutes_ahead),
                model_used=ModelType.EXPONENTIAL_SMOOTHING,
                metadata={"resource": "cpu"}
            ),
            "memory": Prediction(
                prediction_type=PredictionType.RESOURCE_USAGE,
                value=memory_pred,
                confidence=0.7,
                lower_bound=max(0, memory_pred - 2 * memory_std),
                upper_bound=min(100, memory_pred + 2 * memory_std),
                timestamp=datetime.now() + timedelta(minutes=minutes_ahead),
                model_used=ModelType.EXPONENTIAL_SMOOTHING,
                metadata={"resource": "memory"}
            )
        }

    def get_peak_hours(self) -> Dict[str, List[int]]:
        """Identify peak usage hours."""
        if len(self.history) < 24:
            return {"cpu": [], "memory": []}

        # Group by hour
        hourly_cpu: Dict[int, List[float]] = defaultdict(list)
        hourly_memory: Dict[int, List[float]] = defaultdict(list)

        for record in self.history:
            hour = record["timestamp"].hour
            hourly_cpu[hour].append(record["cpu"])
            hourly_memory[hour].append(record["memory"])

        # Find peak hours (above 80th percentile)
        cpu_averages = {h: statistics.mean(v) for h, v in hourly_cpu.items()}
        memory_averages = {h: statistics.mean(v) for h, v in hourly_memory.items()}

        cpu_threshold = sorted(cpu_averages.values())[int(len(cpu_averages) * 0.8)] if cpu_averages else 0
        memory_threshold = sorted(memory_averages.values())[int(len(memory_averages) * 0.8)] if memory_averages else 0

        return {
            "cpu": [h for h, v in cpu_averages.items() if v >= cpu_threshold],
            "memory": [h for h, v in memory_averages.items() if v >= memory_threshold]
        }


class AnomalyDetector:
    """Detect anomalies in metrics."""

    def __init__(
        self,
        sensitivity: float = 2.0,
        min_samples: int = 30
    ):
        self.sensitivity = sensitivity
        self.min_samples = min_samples
        self.baselines: Dict[str, Dict[str, float]] = {}
        self.history: Dict[str, List[Tuple[datetime, float]]] = defaultdict(list)

    def record_metric(
        self,
        metric_name: str,
        value: float,
        timestamp: Optional[datetime] = None
    ) -> Optional[Anomaly]:
        """Record metric and check for anomalies."""
        ts = timestamp or datetime.now()
        self.history[metric_name].append((ts, value))

        # Keep last 1000 samples
        if len(self.history[metric_name]) > 1000:
            self.history[metric_name] = self.history[metric_name][-1000:]

        # Update baseline
        self._update_baseline(metric_name)

        # Check for anomaly
        return self._detect_anomaly(metric_name, value, ts)

    def _update_baseline(self, metric_name: str) -> None:
        """Update baseline statistics."""
        values = [v for _, v in self.history[metric_name]]

        if len(values) < self.min_samples:
            return

        self.baselines[metric_name] = {
            "mean": statistics.mean(values),
            "std": statistics.stdev(values) if len(values) > 1 else 0,
            "min": min(values),
            "max": max(values)
        }

    def _detect_anomaly(
        self,
        metric_name: str,
        value: float,
        timestamp: datetime
    ) -> Optional[Anomaly]:
        """Detect if value is anomalous."""
        if metric_name not in self.baselines:
            return None

        baseline = self.baselines[metric_name]
        mean = baseline["mean"]
        std = baseline["std"]

        if std == 0:
            return None

        z_score = abs(value - mean) / std

        if z_score < self.sensitivity:
            return None

        # Determine anomaly type
        if value > mean:
            anomaly_type = AnomalyType.SPIKE
        else:
            anomaly_type = AnomalyType.DROP

        severity = min(1.0, z_score / (self.sensitivity * 2))

        return Anomaly(
            anomaly_type=anomaly_type,
            timestamp=timestamp,
            metric_name=metric_name,
            actual_value=value,
            expected_value=mean,
            deviation=z_score,
            severity=severity,
            context={
                "baseline_mean": mean,
                "baseline_std": std,
                "z_score": z_score
            }
        )

    def detect_trend_change(
        self,
        metric_name: str,
        window: int = 20
    ) -> Optional[Anomaly]:
        """Detect significant trend changes."""
        if metric_name not in self.history:
            return None

        values = [v for _, v in self.history[metric_name]]

        if len(values) < window * 2:
            return None

        # Compare recent trend to historical
        recent = values[-window:]
        historical = values[-window * 2:-window]

        recent_slope = self._calculate_slope(recent)
        historical_slope = self._calculate_slope(historical)

        slope_change = abs(recent_slope - historical_slope)
        slope_std = statistics.stdev([recent_slope, historical_slope]) if recent_slope != historical_slope else 1

        if slope_change / slope_std > self.sensitivity:
            return Anomaly(
                anomaly_type=AnomalyType.TREND_CHANGE,
                timestamp=datetime.now(),
                metric_name=metric_name,
                actual_value=recent_slope,
                expected_value=historical_slope,
                deviation=slope_change,
                severity=min(1.0, slope_change / slope_std / 3),
                context={
                    "recent_slope": recent_slope,
                    "historical_slope": historical_slope,
                    "direction": "increasing" if recent_slope > historical_slope else "decreasing"
                }
            )

        return None

    def _calculate_slope(self, values: List[float]) -> float:
        """Calculate slope of values."""
        n = len(values)
        if n < 2:
            return 0.0

        x_mean = (n - 1) / 2
        y_mean = sum(values) / n

        numerator = sum((i - x_mean) * (values[i] - y_mean) for i in range(n))
        denominator = sum((i - x_mean) ** 2 for i in range(n))

        return numerator / denominator if denominator != 0 else 0.0


class CapacityForecaster:
    """Forecast capacity needs."""

    def __init__(self):
        self.resource_history: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        self.capacity_limits: Dict[str, float] = {}

    def record_usage(
        self,
        resource: str,
        usage: float,
        capacity: float,
        timestamp: Optional[datetime] = None
    ) -> None:
        """Record resource usage."""
        self.resource_history[resource].append({
            "usage": usage,
            "capacity": capacity,
            "timestamp": timestamp or datetime.now()
        })
        self.capacity_limits[resource] = capacity

        # Keep 90 days of data
        cutoff = datetime.now() - timedelta(days=90)
        self.resource_history[resource] = [
            r for r in self.resource_history[resource]
            if r["timestamp"] >= cutoff
        ]

    def forecast(
        self,
        resource: str,
        days_ahead: int = 30
    ) -> CapacityForecast:
        """Forecast capacity needs."""
        if resource not in self.resource_history:
            return CapacityForecast(
                resource=resource,
                current_usage=0,
                current_capacity=0,
                forecasts=[],
                time_to_saturation=None,
                recommendations=["Insufficient data for forecast"]
            )

        history = self.resource_history[resource]
        if len(history) < 7:
            return CapacityForecast(
                resource=resource,
                current_usage=history[-1]["usage"] if history else 0,
                current_capacity=self.capacity_limits.get(resource, 0),
                forecasts=[],
                time_to_saturation=None,
                recommendations=["Need at least 7 days of data"]
            )

        # Calculate growth rate
        usages = [r["usage"] for r in history]
        daily_growth = self._calculate_daily_growth(usages)

        current_usage = usages[-1]
        capacity = self.capacity_limits.get(resource, current_usage * 2)

        # Generate forecasts
        forecasts = []
        for day in range(1, days_ahead + 1):
            projected = current_usage * (1 + daily_growth) ** day
            confidence = max(0.5, 1 - day * 0.01)  # Decreases with time

            forecasts.append({
                "timestamp": (datetime.now() + timedelta(days=day)).isoformat(),
                "predicted_usage": projected,
                "confidence": confidence,
                "utilization_percent": (projected / capacity) * 100 if capacity > 0 else 0
            })

        # Calculate time to saturation
        time_to_saturation = None
        if daily_growth > 0:
            days_to_80 = math.log(0.8 * capacity / current_usage) / math.log(1 + daily_growth)
            if days_to_80 > 0:
                time_to_saturation = timedelta(days=days_to_80)

        # Generate recommendations
        recommendations = []
        utilization = (current_usage / capacity) * 100 if capacity > 0 else 0

        if utilization > 80:
            recommendations.append("URGENT: Current utilization above 80%")
        if time_to_saturation and time_to_saturation.days < 30:
            recommendations.append(f"Capacity will reach 80% in {time_to_saturation.days} days")
        if daily_growth > 0.05:
            recommendations.append(f"High growth rate: {daily_growth*100:.1f}% daily")

        return CapacityForecast(
            resource=resource,
            current_usage=current_usage,
            current_capacity=capacity,
            forecasts=forecasts,
            time_to_saturation=time_to_saturation,
            recommendations=recommendations or ["Capacity levels healthy"]
        )

    def _calculate_daily_growth(self, values: List[float]) -> float:
        """Calculate average daily growth rate."""
        if len(values) < 2:
            return 0.0

        # Use geometric mean of daily growth rates
        growth_rates = []
        for i in range(1, len(values)):
            if values[i - 1] > 0:
                rate = (values[i] / values[i - 1]) - 1
                growth_rates.append(rate)

        if not growth_rates:
            return 0.0

        # Filter out extreme values
        filtered = [r for r in growth_rates if -0.5 < r < 0.5]
        return statistics.mean(filtered) if filtered else 0.0
