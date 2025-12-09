"""
Execution Analytics

Comprehensive analytics for agent execution, performance
tracking, and operational insights.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Tuple
from enum import Enum
from datetime import datetime, timedelta
from collections import defaultdict
import statistics
import json


class EventType(Enum):
    """Analytics event types."""
    EXECUTION_START = "execution_start"
    EXECUTION_END = "execution_end"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    ERROR = "error"
    RETRY = "retry"
    TIMEOUT = "timeout"
    QUEUE = "queue"
    RESOURCE_USAGE = "resource_usage"
    USER_INTERACTION = "user_interaction"
    CUSTOM = "custom"


class AggregationType(Enum):
    """Metric aggregation types."""
    SUM = "sum"
    AVG = "avg"
    MIN = "min"
    MAX = "max"
    COUNT = "count"
    P50 = "p50"
    P90 = "p90"
    P95 = "p95"
    P99 = "p99"
    RATE = "rate"
    HISTOGRAM = "histogram"


class TimeGranularity(Enum):
    """Time granularity for aggregations."""
    MINUTE = "minute"
    HOUR = "hour"
    DAY = "day"
    WEEK = "week"
    MONTH = "month"


@dataclass
class AnalyticsEvent:
    """Analytics event."""
    id: str
    event_type: EventType
    timestamp: datetime
    agent_id: str
    execution_id: Optional[str] = None
    task_id: Optional[str] = None
    data: Dict[str, Any] = field(default_factory=dict)
    tags: Dict[str, str] = field(default_factory=dict)
    duration_ms: Optional[float] = None
    success: Optional[bool] = None
    error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "event_type": self.event_type.value,
            "timestamp": self.timestamp.isoformat(),
            "agent_id": self.agent_id,
            "execution_id": self.execution_id,
            "task_id": self.task_id,
            "data": self.data,
            "tags": self.tags,
            "duration_ms": self.duration_ms,
            "success": self.success,
            "error_message": self.error_message
        }


@dataclass
class MetricAggregation:
    """Aggregated metric."""
    name: str
    aggregation_type: AggregationType
    value: float
    timestamp: datetime
    period: TimeGranularity
    tags: Dict[str, str] = field(default_factory=dict)
    sample_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExecutionSummary:
    """Execution summary statistics."""
    execution_id: str
    agent_id: str
    start_time: datetime
    end_time: Optional[datetime]
    duration_ms: float
    status: str
    tool_calls: int
    tool_errors: int
    retries: int
    tokens_used: int
    cost_usd: float
    tags: Dict[str, str] = field(default_factory=dict)


class ExecutionAnalytics:
    """
    Execution analytics engine.

    Collects, aggregates, and analyzes execution metrics
    for comprehensive operational insights.
    """

    def __init__(self, retention_days: int = 90):
        self.retention_days = retention_days
        self.events: List[AnalyticsEvent] = []
        self.aggregations: Dict[str, List[MetricAggregation]] = defaultdict(list)
        self._event_handlers: List[Callable[[AnalyticsEvent], None]] = []

    def record_event(self, event: AnalyticsEvent) -> None:
        """Record an analytics event."""
        self.events.append(event)
        self._cleanup_old_events()

        # Notify handlers
        for handler in self._event_handlers:
            try:
                handler(event)
            except Exception:
                pass

    def add_event_handler(
        self,
        handler: Callable[[AnalyticsEvent], None]
    ) -> None:
        """Add event handler for real-time processing."""
        self._event_handlers.append(handler)

    def _cleanup_old_events(self) -> None:
        """Remove events older than retention period."""
        cutoff = datetime.now() - timedelta(days=self.retention_days)
        self.events = [e for e in self.events if e.timestamp >= cutoff]

    def query_events(
        self,
        event_type: Optional[EventType] = None,
        agent_id: Optional[str] = None,
        execution_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        tags: Optional[Dict[str, str]] = None,
        limit: int = 1000
    ) -> List[AnalyticsEvent]:
        """Query events with filters."""
        results = self.events

        if event_type:
            results = [e for e in results if e.event_type == event_type]
        if agent_id:
            results = [e for e in results if e.agent_id == agent_id]
        if execution_id:
            results = [e for e in results if e.execution_id == execution_id]
        if start_time:
            results = [e for e in results if e.timestamp >= start_time]
        if end_time:
            results = [e for e in results if e.timestamp <= end_time]
        if tags:
            results = [
                e for e in results
                if all(e.tags.get(k) == v for k, v in tags.items())
            ]

        return sorted(results, key=lambda e: e.timestamp, reverse=True)[:limit]

    def aggregate_metric(
        self,
        metric_name: str,
        aggregation_type: AggregationType,
        granularity: TimeGranularity,
        start_time: datetime,
        end_time: datetime,
        filter_tags: Optional[Dict[str, str]] = None
    ) -> List[MetricAggregation]:
        """Aggregate metrics over time."""
        events = self.query_events(
            start_time=start_time,
            end_time=end_time,
            tags=filter_tags
        )

        # Group by time bucket
        buckets: Dict[datetime, List[float]] = defaultdict(list)

        for event in events:
            if metric_name in event.data:
                bucket = self._get_time_bucket(event.timestamp, granularity)
                buckets[bucket].append(float(event.data[metric_name]))
            elif metric_name == "duration" and event.duration_ms:
                bucket = self._get_time_bucket(event.timestamp, granularity)
                buckets[bucket].append(event.duration_ms)

        # Calculate aggregations
        results = []
        for bucket_time, values in sorted(buckets.items()):
            agg_value = self._calculate_aggregation(values, aggregation_type)
            results.append(MetricAggregation(
                name=metric_name,
                aggregation_type=aggregation_type,
                value=agg_value,
                timestamp=bucket_time,
                period=granularity,
                tags=filter_tags or {},
                sample_count=len(values)
            ))

        return results

    def _get_time_bucket(
        self,
        timestamp: datetime,
        granularity: TimeGranularity
    ) -> datetime:
        """Get time bucket for timestamp."""
        if granularity == TimeGranularity.MINUTE:
            return timestamp.replace(second=0, microsecond=0)
        elif granularity == TimeGranularity.HOUR:
            return timestamp.replace(minute=0, second=0, microsecond=0)
        elif granularity == TimeGranularity.DAY:
            return timestamp.replace(hour=0, minute=0, second=0, microsecond=0)
        elif granularity == TimeGranularity.WEEK:
            start_of_week = timestamp - timedelta(days=timestamp.weekday())
            return start_of_week.replace(hour=0, minute=0, second=0, microsecond=0)
        elif granularity == TimeGranularity.MONTH:
            return timestamp.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        return timestamp

    def _calculate_aggregation(
        self,
        values: List[float],
        aggregation_type: AggregationType
    ) -> float:
        """Calculate aggregation value."""
        if not values:
            return 0.0

        if aggregation_type == AggregationType.SUM:
            return sum(values)
        elif aggregation_type == AggregationType.AVG:
            return statistics.mean(values)
        elif aggregation_type == AggregationType.MIN:
            return min(values)
        elif aggregation_type == AggregationType.MAX:
            return max(values)
        elif aggregation_type == AggregationType.COUNT:
            return float(len(values))
        elif aggregation_type == AggregationType.P50:
            return self._percentile(values, 50)
        elif aggregation_type == AggregationType.P90:
            return self._percentile(values, 90)
        elif aggregation_type == AggregationType.P95:
            return self._percentile(values, 95)
        elif aggregation_type == AggregationType.P99:
            return self._percentile(values, 99)
        return 0.0

    def _percentile(self, values: List[float], percentile: int) -> float:
        """Calculate percentile."""
        if not values:
            return 0.0
        sorted_values = sorted(values)
        index = int(len(sorted_values) * percentile / 100)
        return sorted_values[min(index, len(sorted_values) - 1)]

    def get_execution_summary(
        self,
        execution_id: str
    ) -> Optional[ExecutionSummary]:
        """Get summary for an execution."""
        events = self.query_events(execution_id=execution_id)
        if not events:
            return None

        start_event = next(
            (e for e in events if e.event_type == EventType.EXECUTION_START),
            None
        )
        end_event = next(
            (e for e in events if e.event_type == EventType.EXECUTION_END),
            None
        )

        if not start_event:
            return None

        tool_calls = len([e for e in events if e.event_type == EventType.TOOL_CALL])
        tool_errors = len([
            e for e in events
            if e.event_type == EventType.TOOL_RESULT and not e.success
        ])
        retries = len([e for e in events if e.event_type == EventType.RETRY])

        duration_ms = 0.0
        if end_event:
            duration_ms = (end_event.timestamp - start_event.timestamp).total_seconds() * 1000

        tokens_used = sum(
            e.data.get("tokens", 0) for e in events
            if "tokens" in e.data
        )
        cost_usd = sum(
            e.data.get("cost_usd", 0) for e in events
            if "cost_usd" in e.data
        )

        return ExecutionSummary(
            execution_id=execution_id,
            agent_id=start_event.agent_id,
            start_time=start_event.timestamp,
            end_time=end_event.timestamp if end_event else None,
            duration_ms=duration_ms,
            status="completed" if end_event else "running",
            tool_calls=tool_calls,
            tool_errors=tool_errors,
            retries=retries,
            tokens_used=tokens_used,
            cost_usd=cost_usd,
            tags=start_event.tags
        )

    def get_agent_statistics(
        self,
        agent_id: str,
        start_time: datetime,
        end_time: datetime
    ) -> Dict[str, Any]:
        """Get statistics for an agent."""
        events = self.query_events(
            agent_id=agent_id,
            start_time=start_time,
            end_time=end_time
        )

        executions = set(e.execution_id for e in events if e.execution_id)
        tool_calls = [e for e in events if e.event_type == EventType.TOOL_CALL]
        errors = [e for e in events if e.event_type == EventType.ERROR]
        durations = [e.duration_ms for e in events if e.duration_ms]

        return {
            "agent_id": agent_id,
            "period": {
                "start": start_time.isoformat(),
                "end": end_time.isoformat()
            },
            "total_executions": len(executions),
            "total_events": len(events),
            "tool_calls": len(tool_calls),
            "errors": len(errors),
            "error_rate": len(errors) / len(events) * 100 if events else 0,
            "latency": {
                "avg_ms": statistics.mean(durations) if durations else 0,
                "p50_ms": self._percentile(durations, 50) if durations else 0,
                "p95_ms": self._percentile(durations, 95) if durations else 0,
                "p99_ms": self._percentile(durations, 99) if durations else 0
            }
        }


class TrendAnalyzer:
    """Analyze trends in metrics."""

    def __init__(self, analytics: ExecutionAnalytics):
        self.analytics = analytics

    def detect_trend(
        self,
        metric_name: str,
        granularity: TimeGranularity,
        lookback_periods: int = 14
    ) -> Dict[str, Any]:
        """Detect trend in metric."""
        end_time = datetime.now()

        if granularity == TimeGranularity.HOUR:
            start_time = end_time - timedelta(hours=lookback_periods)
        elif granularity == TimeGranularity.DAY:
            start_time = end_time - timedelta(days=lookback_periods)
        elif granularity == TimeGranularity.WEEK:
            start_time = end_time - timedelta(weeks=lookback_periods)
        else:
            start_time = end_time - timedelta(days=lookback_periods)

        aggregations = self.analytics.aggregate_metric(
            metric_name,
            AggregationType.AVG,
            granularity,
            start_time,
            end_time
        )

        if len(aggregations) < 3:
            return {"trend": "insufficient_data"}

        values = [a.value for a in aggregations]

        # Calculate trend using linear regression
        slope = self._calculate_slope(values)
        trend_direction = "increasing" if slope > 0.1 else "decreasing" if slope < -0.1 else "stable"

        # Calculate change percentage
        if values[0] != 0:
            change_percent = ((values[-1] - values[0]) / values[0]) * 100
        else:
            change_percent = 0

        return {
            "metric": metric_name,
            "trend": trend_direction,
            "slope": slope,
            "change_percent": change_percent,
            "current_value": values[-1],
            "previous_value": values[0],
            "data_points": len(values)
        }

    def _calculate_slope(self, values: List[float]) -> float:
        """Calculate slope using linear regression."""
        n = len(values)
        if n < 2:
            return 0.0

        x_mean = (n - 1) / 2
        y_mean = sum(values) / n

        numerator = sum((i - x_mean) * (values[i] - y_mean) for i in range(n))
        denominator = sum((i - x_mean) ** 2 for i in range(n))

        if denominator == 0:
            return 0.0

        return numerator / denominator

    def compare_periods(
        self,
        metric_name: str,
        current_start: datetime,
        current_end: datetime,
        comparison_start: datetime,
        comparison_end: datetime
    ) -> Dict[str, Any]:
        """Compare metric between two periods."""
        current_aggs = self.analytics.aggregate_metric(
            metric_name,
            AggregationType.AVG,
            TimeGranularity.DAY,
            current_start,
            current_end
        )

        comparison_aggs = self.analytics.aggregate_metric(
            metric_name,
            AggregationType.AVG,
            TimeGranularity.DAY,
            comparison_start,
            comparison_end
        )

        current_avg = statistics.mean([a.value for a in current_aggs]) if current_aggs else 0
        comparison_avg = statistics.mean([a.value for a in comparison_aggs]) if comparison_aggs else 0

        change = current_avg - comparison_avg
        change_percent = (change / comparison_avg * 100) if comparison_avg != 0 else 0

        return {
            "metric": metric_name,
            "current_period": {
                "start": current_start.isoformat(),
                "end": current_end.isoformat(),
                "average": current_avg
            },
            "comparison_period": {
                "start": comparison_start.isoformat(),
                "end": comparison_end.isoformat(),
                "average": comparison_avg
            },
            "change": change,
            "change_percent": change_percent,
            "improved": change < 0 if "error" in metric_name.lower() or "latency" in metric_name.lower() else change > 0
        }

    def identify_anomalies(
        self,
        metric_name: str,
        granularity: TimeGranularity,
        lookback_periods: int = 30,
        std_threshold: float = 2.0
    ) -> List[Dict[str, Any]]:
        """Identify anomalies in metric."""
        end_time = datetime.now()

        if granularity == TimeGranularity.HOUR:
            start_time = end_time - timedelta(hours=lookback_periods)
        elif granularity == TimeGranularity.DAY:
            start_time = end_time - timedelta(days=lookback_periods)
        else:
            start_time = end_time - timedelta(days=lookback_periods)

        aggregations = self.analytics.aggregate_metric(
            metric_name,
            AggregationType.AVG,
            granularity,
            start_time,
            end_time
        )

        if len(aggregations) < 10:
            return []

        values = [a.value for a in aggregations]
        mean = statistics.mean(values)
        std = statistics.stdev(values) if len(values) > 1 else 0

        anomalies = []
        for agg in aggregations:
            if std > 0:
                z_score = abs(agg.value - mean) / std
                if z_score > std_threshold:
                    anomalies.append({
                        "timestamp": agg.timestamp.isoformat(),
                        "value": agg.value,
                        "z_score": z_score,
                        "mean": mean,
                        "std": std,
                        "type": "high" if agg.value > mean else "low"
                    })

        return anomalies


class AnalyticsDashboard:
    """Analytics dashboard for visualization."""

    def __init__(self, analytics: ExecutionAnalytics):
        self.analytics = analytics
        self.trend_analyzer = TrendAnalyzer(analytics)

    def get_overview(
        self,
        hours: int = 24
    ) -> Dict[str, Any]:
        """Get overview dashboard data."""
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=hours)

        events = self.analytics.query_events(
            start_time=start_time,
            end_time=end_time
        )

        executions = set(e.execution_id for e in events if e.execution_id)
        agents = set(e.agent_id for e in events)

        # Calculate rates
        errors = [e for e in events if e.event_type == EventType.ERROR]
        error_rate = len(errors) / len(events) * 100 if events else 0

        return {
            "period_hours": hours,
            "total_events": len(events),
            "total_executions": len(executions),
            "active_agents": len(agents),
            "error_rate": error_rate,
            "by_event_type": self._group_by_event_type(events),
            "by_agent": self._group_by_agent(events),
            "timeline": self._get_timeline(events, TimeGranularity.HOUR)
        }

    def _group_by_event_type(
        self,
        events: List[AnalyticsEvent]
    ) -> Dict[str, int]:
        """Group events by type."""
        counts: Dict[str, int] = defaultdict(int)
        for event in events:
            counts[event.event_type.value] += 1
        return dict(counts)

    def _group_by_agent(
        self,
        events: List[AnalyticsEvent]
    ) -> Dict[str, int]:
        """Group events by agent."""
        counts: Dict[str, int] = defaultdict(int)
        for event in events:
            counts[event.agent_id] += 1
        return dict(counts)

    def _get_timeline(
        self,
        events: List[AnalyticsEvent],
        granularity: TimeGranularity
    ) -> List[Dict[str, Any]]:
        """Get event timeline."""
        buckets: Dict[datetime, int] = defaultdict(int)

        for event in events:
            bucket = self.analytics._get_time_bucket(event.timestamp, granularity)
            buckets[bucket] += 1

        return [
            {"timestamp": ts.isoformat(), "count": count}
            for ts, count in sorted(buckets.items())
        ]

    def get_agent_dashboard(
        self,
        agent_id: str,
        hours: int = 24
    ) -> Dict[str, Any]:
        """Get agent-specific dashboard."""
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=hours)

        stats = self.analytics.get_agent_statistics(agent_id, start_time, end_time)

        # Get trends
        latency_trend = self.trend_analyzer.detect_trend(
            "duration",
            TimeGranularity.HOUR,
            hours
        )
        error_trend = self.trend_analyzer.detect_trend(
            "error_count",
            TimeGranularity.HOUR,
            hours
        )

        return {
            "agent_id": agent_id,
            "statistics": stats,
            "trends": {
                "latency": latency_trend,
                "errors": error_trend
            },
            "health": self._calculate_health_score(stats)
        }

    def _calculate_health_score(self, stats: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate agent health score."""
        error_rate = stats.get("error_rate", 0)
        p95_latency = stats.get("latency", {}).get("p95_ms", 0)

        # Score calculation (0-100)
        error_score = max(0, 100 - error_rate * 10)  # -10 for each % of errors
        latency_score = max(0, 100 - (p95_latency / 100))  # -1 for each 100ms

        overall = (error_score + latency_score) / 2

        status = "healthy"
        if overall < 70:
            status = "degraded"
        if overall < 50:
            status = "unhealthy"

        return {
            "overall_score": overall,
            "error_score": error_score,
            "latency_score": latency_score,
            "status": status
        }

    def export_report(
        self,
        start_time: datetime,
        end_time: datetime,
        format_type: str = "json"
    ) -> str:
        """Export analytics report."""
        events = self.analytics.query_events(
            start_time=start_time,
            end_time=end_time,
            limit=10000
        )

        report = {
            "period": {
                "start": start_time.isoformat(),
                "end": end_time.isoformat()
            },
            "summary": {
                "total_events": len(events),
                "executions": len(set(e.execution_id for e in events if e.execution_id)),
                "agents": len(set(e.agent_id for e in events))
            },
            "by_event_type": self._group_by_event_type(events),
            "by_agent": self._group_by_agent(events),
            "generated_at": datetime.now().isoformat()
        }

        if format_type == "json":
            return json.dumps(report, indent=2)
        else:
            return str(report)
