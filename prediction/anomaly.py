"""
Anomaly Detection

Statistical and ML-based anomaly detection.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from enum import Enum
import math
import statistics


class AnomalyType(Enum):
    """Types of anomalies."""
    POINT = "point"            # Single point anomaly
    CONTEXTUAL = "contextual"  # Contextually anomalous
    COLLECTIVE = "collective"  # Group of anomalous points
    TREND = "trend"            # Trend anomaly
    LEVEL_SHIFT = "level_shift"  # Sudden level change


class AnomalyModel(Enum):
    """Anomaly detection models."""
    STATISTICAL = "statistical"    # Z-score, IQR
    MOVING_AVERAGE = "moving_average"
    EXPONENTIAL = "exponential"
    ISOLATION_FOREST = "isolation_forest"
    DBSCAN = "dbscan"


class AnomalySeverity(Enum):
    """Severity of detected anomaly."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class Anomaly:
    """A detected anomaly."""
    id: str
    anomaly_type: AnomalyType
    severity: AnomalySeverity

    # Location
    index: int
    timestamp: Optional[datetime] = None

    # Values
    value: float = 0.0
    expected_value: float = 0.0
    deviation: float = 0.0

    # Scores
    anomaly_score: float = 0.0
    confidence: float = 0.0

    # Context
    context: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.anomaly_type.value,
            "severity": self.severity.value,
            "index": self.index,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "value": self.value,
            "expected_value": self.expected_value,
            "deviation": self.deviation,
            "anomaly_score": self.anomaly_score,
            "confidence": self.confidence,
        }


@dataclass
class DetectionResult:
    """Result of anomaly detection."""
    anomalies: List[Anomaly]
    model: AnomalyModel
    threshold: float

    # Statistics
    total_points: int = 0
    anomaly_count: int = 0
    anomaly_rate: float = 0.0

    # Model parameters
    parameters: Dict[str, Any] = field(default_factory=dict)


class AnomalyDetector:
    """
    Anomaly detection engine.

    Features:
    - Multiple detection algorithms
    - Automatic threshold selection
    - Contextual detection
    - Collective anomaly detection
    """

    def __init__(
        self,
        model: AnomalyModel = AnomalyModel.STATISTICAL,
        sensitivity: float = 0.5  # 0 = less sensitive, 1 = more sensitive
    ):
        self.model = model
        self.sensitivity = sensitivity
        self._counter = 0

    def detect(
        self,
        values: List[float],
        timestamps: Optional[List[datetime]] = None,
        threshold: Optional[float] = None
    ) -> DetectionResult:
        """Detect anomalies in data."""
        if len(values) < 3:
            return DetectionResult(
                anomalies=[],
                model=self.model,
                threshold=0,
                total_points=len(values)
            )

        # Calculate threshold if not provided
        if threshold is None:
            threshold = self._calculate_threshold(values)

        # Detect based on model
        if self.model == AnomalyModel.STATISTICAL:
            anomalies = self._statistical_detection(values, timestamps, threshold)
        elif self.model == AnomalyModel.MOVING_AVERAGE:
            anomalies = self._moving_average_detection(values, timestamps, threshold)
        elif self.model == AnomalyModel.EXPONENTIAL:
            anomalies = self._exponential_detection(values, timestamps, threshold)
        else:
            anomalies = self._statistical_detection(values, timestamps, threshold)

        # Detect collective anomalies
        collective = self._detect_collective(anomalies, values)
        anomalies.extend(collective)

        # Detect trend anomalies
        trend_anomalies = self._detect_trend_anomalies(values, timestamps)
        anomalies.extend(trend_anomalies)

        return DetectionResult(
            anomalies=anomalies,
            model=self.model,
            threshold=threshold,
            total_points=len(values),
            anomaly_count=len(anomalies),
            anomaly_rate=len(anomalies) / len(values) if values else 0,
            parameters={
                "sensitivity": self.sensitivity,
                "threshold": threshold,
            }
        )

    def _calculate_threshold(self, values: List[float]) -> float:
        """Calculate adaptive threshold based on data."""
        # Base threshold on standard deviation
        base_threshold = 3.0  # 3 sigma

        # Adjust for sensitivity
        threshold = base_threshold * (1 - self.sensitivity * 0.5)

        return threshold

    def _statistical_detection(
        self,
        values: List[float],
        timestamps: Optional[List[datetime]],
        threshold: float
    ) -> List[Anomaly]:
        """Statistical anomaly detection using Z-score and IQR."""
        anomalies = []

        mean = statistics.mean(values)
        std = statistics.stdev(values) if len(values) > 1 else 0

        if std == 0:
            return anomalies

        # Also calculate IQR
        sorted_values = sorted(values)
        q1_idx = len(sorted_values) // 4
        q3_idx = 3 * len(sorted_values) // 4
        q1 = sorted_values[q1_idx]
        q3 = sorted_values[q3_idx]
        iqr = q3 - q1

        for i, value in enumerate(values):
            # Z-score method
            z_score = abs(value - mean) / std

            # IQR method
            is_iqr_anomaly = (value < q1 - 1.5 * iqr) or (value > q3 + 1.5 * iqr)

            if z_score > threshold or is_iqr_anomaly:
                self._counter += 1
                severity = self._calculate_severity(z_score, threshold)

                anomalies.append(Anomaly(
                    id=f"anomaly_{self._counter}",
                    anomaly_type=AnomalyType.POINT,
                    severity=severity,
                    index=i,
                    timestamp=timestamps[i] if timestamps else None,
                    value=value,
                    expected_value=mean,
                    deviation=value - mean,
                    anomaly_score=z_score / threshold,
                    confidence=min(z_score / threshold, 1.0),
                    context={"z_score": z_score, "mean": mean, "std": std}
                ))

        return anomalies

    def _moving_average_detection(
        self,
        values: List[float],
        timestamps: Optional[List[datetime]],
        threshold: float,
        window: int = 5
    ) -> List[Anomaly]:
        """Moving average based anomaly detection."""
        anomalies = []

        if len(values) < window:
            return anomalies

        # Calculate moving average and standard deviation
        for i in range(window, len(values)):
            window_values = values[i-window:i]
            ma = statistics.mean(window_values)
            ma_std = statistics.stdev(window_values) if len(window_values) > 1 else 0

            if ma_std == 0:
                continue

            value = values[i]
            z_score = abs(value - ma) / ma_std

            if z_score > threshold:
                self._counter += 1
                severity = self._calculate_severity(z_score, threshold)

                anomalies.append(Anomaly(
                    id=f"anomaly_{self._counter}",
                    anomaly_type=AnomalyType.CONTEXTUAL,
                    severity=severity,
                    index=i,
                    timestamp=timestamps[i] if timestamps else None,
                    value=value,
                    expected_value=ma,
                    deviation=value - ma,
                    anomaly_score=z_score / threshold,
                    confidence=min(z_score / threshold, 1.0),
                    context={"moving_avg": ma, "window": window}
                ))

        return anomalies

    def _exponential_detection(
        self,
        values: List[float],
        timestamps: Optional[List[datetime]],
        threshold: float,
        alpha: float = 0.3
    ) -> List[Anomaly]:
        """Exponential smoothing based anomaly detection."""
        anomalies = []

        if len(values) < 2:
            return anomalies

        # Exponential smoothing
        level = values[0]
        residuals = []

        for i in range(1, len(values)):
            value = values[i]
            prediction = level
            residual = value - prediction

            level = alpha * value + (1 - alpha) * level
            residuals.append(residual)

        if not residuals:
            return anomalies

        # Calculate residual statistics
        residual_mean = statistics.mean(residuals)
        residual_std = statistics.stdev(residuals) if len(residuals) > 1 else 0

        if residual_std == 0:
            return anomalies

        # Find anomalies in residuals
        for i, residual in enumerate(residuals):
            z_score = abs(residual - residual_mean) / residual_std

            if z_score > threshold:
                self._counter += 1
                severity = self._calculate_severity(z_score, threshold)
                actual_idx = i + 1

                anomalies.append(Anomaly(
                    id=f"anomaly_{self._counter}",
                    anomaly_type=AnomalyType.CONTEXTUAL,
                    severity=severity,
                    index=actual_idx,
                    timestamp=timestamps[actual_idx] if timestamps else None,
                    value=values[actual_idx],
                    expected_value=values[actual_idx] - residual,
                    deviation=residual,
                    anomaly_score=z_score / threshold,
                    confidence=min(z_score / threshold, 1.0),
                    context={"alpha": alpha, "residual": residual}
                ))

        return anomalies

    def _detect_collective(
        self,
        point_anomalies: List[Anomaly],
        values: List[float]
    ) -> List[Anomaly]:
        """Detect collective anomalies from point anomalies."""
        collective = []

        if len(point_anomalies) < 3:
            return collective

        # Find consecutive anomalies
        indices = sorted([a.index for a in point_anomalies])
        groups = []
        current_group = [indices[0]]

        for i in range(1, len(indices)):
            if indices[i] - indices[i-1] <= 2:
                current_group.append(indices[i])
            else:
                if len(current_group) >= 3:
                    groups.append(current_group)
                current_group = [indices[i]]

        if len(current_group) >= 3:
            groups.append(current_group)

        # Create collective anomalies
        for group in groups:
            self._counter += 1
            start_idx = group[0]
            end_idx = group[-1]
            group_values = values[start_idx:end_idx+1]

            collective.append(Anomaly(
                id=f"anomaly_{self._counter}",
                anomaly_type=AnomalyType.COLLECTIVE,
                severity=AnomalySeverity.HIGH,
                index=start_idx,
                value=statistics.mean(group_values),
                expected_value=0,
                deviation=0,
                anomaly_score=len(group) / len(values),
                confidence=0.9,
                context={
                    "start_index": start_idx,
                    "end_index": end_idx,
                    "length": len(group)
                }
            ))

        return collective

    def _detect_trend_anomalies(
        self,
        values: List[float],
        timestamps: Optional[List[datetime]]
    ) -> List[Anomaly]:
        """Detect trend anomalies and level shifts."""
        anomalies = []

        if len(values) < 10:
            return anomalies

        # Detect level shifts using CUSUM-like approach
        mean = statistics.mean(values)
        cumsum_pos = 0
        cumsum_neg = 0
        threshold = statistics.stdev(values) * 2 if len(values) > 1 else 0

        for i, value in enumerate(values):
            diff = value - mean
            cumsum_pos = max(0, cumsum_pos + diff)
            cumsum_neg = min(0, cumsum_neg + diff)

            if cumsum_pos > threshold or abs(cumsum_neg) > threshold:
                self._counter += 1
                shift_direction = "up" if cumsum_pos > threshold else "down"

                anomalies.append(Anomaly(
                    id=f"anomaly_{self._counter}",
                    anomaly_type=AnomalyType.LEVEL_SHIFT,
                    severity=AnomalySeverity.MEDIUM,
                    index=i,
                    timestamp=timestamps[i] if timestamps else None,
                    value=value,
                    expected_value=mean,
                    deviation=value - mean,
                    anomaly_score=max(cumsum_pos, abs(cumsum_neg)) / threshold,
                    confidence=0.8,
                    context={"direction": shift_direction}
                ))

                # Reset CUSUM
                cumsum_pos = 0
                cumsum_neg = 0
                mean = statistics.mean(values[max(0, i-10):i+1])

        return anomalies

    def _calculate_severity(
        self,
        score: float,
        threshold: float
    ) -> AnomalySeverity:
        """Calculate severity based on score."""
        ratio = score / threshold

        if ratio > 3:
            return AnomalySeverity.CRITICAL
        elif ratio > 2:
            return AnomalySeverity.HIGH
        elif ratio > 1.5:
            return AnomalySeverity.MEDIUM
        else:
            return AnomalySeverity.LOW

    def set_sensitivity(self, sensitivity: float) -> None:
        """Set detection sensitivity."""
        self.sensitivity = max(0, min(1, sensitivity))


# Global anomaly detector
anomaly_detector = AnomalyDetector()
