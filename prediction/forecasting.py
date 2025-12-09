"""
Forecasting

Time series forecasting and prediction models.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from enum import Enum
import math
import statistics


class TimeSeriesModel(Enum):
    """Types of time series models."""
    NAIVE = "naive"                    # Last value
    MOVING_AVERAGE = "moving_average"  # Simple moving average
    EXPONENTIAL = "exponential"        # Exponential smoothing
    HOLT = "holt"                      # Holt's linear trend
    HOLT_WINTERS = "holt_winters"      # Holt-Winters seasonal
    ARIMA = "arima"                    # ARIMA model


class SeasonalPattern(Enum):
    """Types of seasonal patterns."""
    NONE = "none"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    YEARLY = "yearly"


@dataclass
class SeasonalDecomposition:
    """Decomposed time series components."""
    trend: List[float]
    seasonal: List[float]
    residual: List[float]
    period: int
    pattern: SeasonalPattern


@dataclass
class ForecastResult:
    """Result of a forecast."""
    values: List[float]
    timestamps: List[datetime]

    # Confidence intervals
    lower_bound: List[float] = field(default_factory=list)
    upper_bound: List[float] = field(default_factory=list)
    confidence_level: float = 0.95

    # Model info
    model: TimeSeriesModel = TimeSeriesModel.MOVING_AVERAGE
    parameters: Dict[str, Any] = field(default_factory=dict)

    # Accuracy metrics (if historical)
    mape: Optional[float] = None  # Mean Absolute Percentage Error
    rmse: Optional[float] = None  # Root Mean Square Error
    mae: Optional[float] = None   # Mean Absolute Error

    def to_dict(self) -> Dict[str, Any]:
        return {
            "values": self.values,
            "timestamps": [t.isoformat() for t in self.timestamps],
            "lower_bound": self.lower_bound,
            "upper_bound": self.upper_bound,
            "confidence_level": self.confidence_level,
            "model": self.model.value,
            "mape": self.mape,
            "rmse": self.rmse,
        }


class Forecaster:
    """
    Time series forecasting engine.

    Features:
    - Multiple forecasting models
    - Automatic model selection
    - Seasonal decomposition
    - Confidence intervals
    """

    def __init__(self):
        self._models: Dict[str, Dict[str, Any]] = {}  # Named model configs

    def forecast(
        self,
        values: List[float],
        periods: int,
        timestamps: Optional[List[datetime]] = None,
        model: Optional[TimeSeriesModel] = None,
        confidence_level: float = 0.95
    ) -> ForecastResult:
        """Generate forecast for future periods."""
        if len(values) < 3:
            raise ValueError("Need at least 3 data points for forecasting")

        # Auto-select model if not specified
        if model is None:
            model = self._select_model(values)

        # Generate timestamps if not provided
        if timestamps is None:
            timestamps = [
                datetime.now() - timedelta(days=len(values) - i - 1)
                for i in range(len(values))
            ]

        # Generate future timestamps
        last_ts = timestamps[-1]
        interval = timestamps[-1] - timestamps[-2] if len(timestamps) > 1 else timedelta(days=1)
        future_timestamps = [
            last_ts + interval * (i + 1)
            for i in range(periods)
        ]

        # Apply model
        if model == TimeSeriesModel.NAIVE:
            forecast_values = self._naive_forecast(values, periods)
        elif model == TimeSeriesModel.MOVING_AVERAGE:
            forecast_values = self._moving_average_forecast(values, periods)
        elif model == TimeSeriesModel.EXPONENTIAL:
            forecast_values = self._exponential_smoothing(values, periods)
        elif model == TimeSeriesModel.HOLT:
            forecast_values = self._holt_linear(values, periods)
        elif model == TimeSeriesModel.HOLT_WINTERS:
            forecast_values = self._holt_winters(values, periods)
        else:
            forecast_values = self._moving_average_forecast(values, periods)

        # Calculate confidence intervals
        residuals = self._calculate_residuals(values, model)
        std_error = statistics.stdev(residuals) if len(residuals) > 1 else 0

        z_score = 1.96 if confidence_level == 0.95 else 2.576  # 95% or 99%

        lower_bound = [v - z_score * std_error for v in forecast_values]
        upper_bound = [v + z_score * std_error for v in forecast_values]

        # Calculate accuracy on historical data
        mape, rmse, mae = self._calculate_accuracy(values, model)

        return ForecastResult(
            values=forecast_values,
            timestamps=future_timestamps,
            lower_bound=lower_bound,
            upper_bound=upper_bound,
            confidence_level=confidence_level,
            model=model,
            mape=mape,
            rmse=rmse,
            mae=mae
        )

    def decompose(
        self,
        values: List[float],
        period: Optional[int] = None
    ) -> SeasonalDecomposition:
        """Decompose time series into trend, seasonal, and residual."""
        if period is None:
            period = self._detect_period(values)

        # Detect pattern type
        pattern = self._period_to_pattern(period)

        # Calculate trend using moving average
        trend = self._calculate_trend(values, period)

        # Calculate seasonal component
        seasonal = self._calculate_seasonal(values, trend, period)

        # Calculate residual
        residual = [
            v - t - s
            for v, t, s in zip(values, trend, seasonal)
        ]

        return SeasonalDecomposition(
            trend=trend,
            seasonal=seasonal,
            residual=residual,
            period=period,
            pattern=pattern
        )

    def _select_model(self, values: List[float]) -> TimeSeriesModel:
        """Auto-select best model based on data characteristics."""
        # Check for seasonality
        period = self._detect_period(values)

        # Check for trend
        has_trend = self._has_trend(values)

        if period and period < len(values) // 2:
            if has_trend:
                return TimeSeriesModel.HOLT_WINTERS
            return TimeSeriesModel.MOVING_AVERAGE

        if has_trend:
            return TimeSeriesModel.HOLT

        return TimeSeriesModel.EXPONENTIAL

    def _naive_forecast(
        self,
        values: List[float],
        periods: int
    ) -> List[float]:
        """Naive forecast: repeat last value."""
        return [values[-1]] * periods

    def _moving_average_forecast(
        self,
        values: List[float],
        periods: int,
        window: int = 5
    ) -> List[float]:
        """Moving average forecast."""
        window = min(window, len(values))
        ma = sum(values[-window:]) / window

        return [ma] * periods

    def _exponential_smoothing(
        self,
        values: List[float],
        periods: int,
        alpha: float = 0.3
    ) -> List[float]:
        """Simple exponential smoothing."""
        # Initialize
        level = values[0]

        # Fit
        for value in values[1:]:
            level = alpha * value + (1 - alpha) * level

        return [level] * periods

    def _holt_linear(
        self,
        values: List[float],
        periods: int,
        alpha: float = 0.3,
        beta: float = 0.1
    ) -> List[float]:
        """Holt's linear trend method."""
        # Initialize
        level = values[0]
        trend = values[1] - values[0] if len(values) > 1 else 0

        # Fit
        for value in values[1:]:
            new_level = alpha * value + (1 - alpha) * (level + trend)
            trend = beta * (new_level - level) + (1 - beta) * trend
            level = new_level

        # Forecast
        forecasts = []
        for h in range(1, periods + 1):
            forecasts.append(level + h * trend)

        return forecasts

    def _holt_winters(
        self,
        values: List[float],
        periods: int,
        alpha: float = 0.3,
        beta: float = 0.1,
        gamma: float = 0.1,
        season_length: Optional[int] = None
    ) -> List[float]:
        """Holt-Winters seasonal method (additive)."""
        if season_length is None:
            season_length = self._detect_period(values) or 7

        if len(values) < 2 * season_length:
            return self._holt_linear(values, periods, alpha, beta)

        # Initialize
        level = sum(values[:season_length]) / season_length
        trend = (
            sum(values[season_length:2*season_length]) / season_length -
            sum(values[:season_length]) / season_length
        ) / season_length

        # Initialize seasonal indices
        seasonal = []
        for i in range(season_length):
            seasonal.append(values[i] - level)

        # Fit
        for i in range(season_length, len(values)):
            value = values[i]
            season_idx = i % season_length

            new_level = alpha * (value - seasonal[season_idx]) + (1 - alpha) * (level + trend)
            new_trend = beta * (new_level - level) + (1 - beta) * trend
            seasonal[season_idx] = gamma * (value - new_level) + (1 - gamma) * seasonal[season_idx]

            level = new_level
            trend = new_trend

        # Forecast
        forecasts = []
        for h in range(1, periods + 1):
            season_idx = (len(values) + h - 1) % season_length
            forecasts.append(level + h * trend + seasonal[season_idx])

        return forecasts

    def _detect_period(self, values: List[float]) -> Optional[int]:
        """Detect seasonality period using autocorrelation."""
        if len(values) < 10:
            return None

        # Try common periods
        candidates = [7, 12, 24, 30, 52, 365]

        best_period = None
        best_score = 0

        for period in candidates:
            if period >= len(values) // 2:
                continue

            # Calculate autocorrelation at this lag
            autocorr = self._autocorrelation(values, period)

            if autocorr > best_score and autocorr > 0.3:
                best_score = autocorr
                best_period = period

        return best_period

    def _autocorrelation(self, values: List[float], lag: int) -> float:
        """Calculate autocorrelation at given lag."""
        n = len(values)
        if lag >= n:
            return 0

        mean = statistics.mean(values)
        var = statistics.variance(values) if n > 1 else 1

        if var == 0:
            return 0

        autocov = sum(
            (values[i] - mean) * (values[i + lag] - mean)
            for i in range(n - lag)
        ) / (n - lag)

        return autocov / var

    def _has_trend(self, values: List[float]) -> bool:
        """Check if series has a trend."""
        if len(values) < 5:
            return False

        # Simple linear regression slope significance
        n = len(values)
        x = list(range(n))

        x_mean = statistics.mean(x)
        y_mean = statistics.mean(values)

        numerator = sum((xi - x_mean) * (yi - y_mean) for xi, yi in zip(x, values))
        denominator = sum((xi - x_mean) ** 2 for xi in x)

        if denominator == 0:
            return False

        slope = numerator / denominator

        # Check if slope is significant relative to data variation
        std = statistics.stdev(values) if len(values) > 1 else 1
        return abs(slope * n) > std * 0.5

    def _calculate_trend(
        self,
        values: List[float],
        period: int
    ) -> List[float]:
        """Calculate trend component using centered moving average."""
        trend = []

        half_period = period // 2

        for i in range(len(values)):
            start = max(0, i - half_period)
            end = min(len(values), i + half_period + 1)
            window = values[start:end]
            trend.append(statistics.mean(window))

        return trend

    def _calculate_seasonal(
        self,
        values: List[float],
        trend: List[float],
        period: int
    ) -> List[float]:
        """Calculate seasonal component."""
        # Detrended values
        detrended = [v - t for v, t in zip(values, trend)]

        # Average seasonal indices
        seasonal_indices = []
        for i in range(period):
            indices = [
                detrended[j]
                for j in range(i, len(detrended), period)
            ]
            seasonal_indices.append(statistics.mean(indices) if indices else 0)

        # Repeat seasonal pattern
        seasonal = []
        for i in range(len(values)):
            seasonal.append(seasonal_indices[i % period])

        return seasonal

    def _calculate_residuals(
        self,
        values: List[float],
        model: TimeSeriesModel
    ) -> List[float]:
        """Calculate in-sample residuals."""
        if len(values) < 5:
            return [0]

        # One-step-ahead forecasts
        forecasts = []
        for i in range(5, len(values)):
            if model == TimeSeriesModel.MOVING_AVERAGE:
                forecasts.append(statistics.mean(values[i-5:i]))
            elif model == TimeSeriesModel.EXPONENTIAL:
                forecasts.append(self._exponential_smoothing(values[:i], 1)[0])
            else:
                forecasts.append(values[i-1])

        actuals = values[5:]
        return [a - f for a, f in zip(actuals, forecasts)]

    def _calculate_accuracy(
        self,
        values: List[float],
        model: TimeSeriesModel
    ) -> Tuple[float, float, float]:
        """Calculate accuracy metrics using time series cross-validation."""
        if len(values) < 10:
            return None, None, None

        errors = []
        abs_errors = []
        pct_errors = []

        # Use last 30% of data for validation
        train_size = int(len(values) * 0.7)

        for i in range(train_size, len(values)):
            train = values[:i]

            if model == TimeSeriesModel.MOVING_AVERAGE:
                forecast = self._moving_average_forecast(train, 1)[0]
            elif model == TimeSeriesModel.EXPONENTIAL:
                forecast = self._exponential_smoothing(train, 1)[0]
            elif model == TimeSeriesModel.HOLT:
                forecast = self._holt_linear(train, 1)[0]
            else:
                forecast = train[-1]

            actual = values[i]
            error = actual - forecast

            errors.append(error ** 2)
            abs_errors.append(abs(error))
            if actual != 0:
                pct_errors.append(abs(error / actual) * 100)

        rmse = math.sqrt(statistics.mean(errors)) if errors else None
        mae = statistics.mean(abs_errors) if abs_errors else None
        mape = statistics.mean(pct_errors) if pct_errors else None

        return mape, rmse, mae

    def _period_to_pattern(self, period: Optional[int]) -> SeasonalPattern:
        """Convert period to seasonal pattern type."""
        if period is None:
            return SeasonalPattern.NONE

        if period <= 1:
            return SeasonalPattern.NONE
        elif period <= 7:
            return SeasonalPattern.DAILY
        elif period <= 14:
            return SeasonalPattern.WEEKLY
        elif period <= 31:
            return SeasonalPattern.MONTHLY
        else:
            return SeasonalPattern.YEARLY


# Global forecaster
forecaster = Forecaster()
