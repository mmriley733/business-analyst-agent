"""
Analytics Engine

Query processing, aggregations, and time series analysis.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Union
from datetime import datetime, timedelta
from enum import Enum
import statistics


class AggregationType(Enum):
    """Types of aggregations."""
    COUNT = "count"
    SUM = "sum"
    AVG = "avg"
    MIN = "min"
    MAX = "max"
    MEDIAN = "median"
    STDDEV = "stddev"
    VARIANCE = "variance"
    PERCENTILE = "percentile"
    DISTINCT_COUNT = "distinct_count"


class ComparisonOperator(Enum):
    """Comparison operators for queries."""
    EQ = "eq"
    NE = "ne"
    GT = "gt"
    GTE = "gte"
    LT = "lt"
    LTE = "lte"
    IN = "in"
    NOT_IN = "not_in"
    LIKE = "like"
    IS_NULL = "is_null"
    IS_NOT_NULL = "is_not_null"


@dataclass
class Filter:
    """A query filter condition."""
    field: str
    operator: ComparisonOperator
    value: Any


@dataclass
class Aggregation:
    """An aggregation definition."""
    field: str
    type: AggregationType
    alias: Optional[str] = None
    params: Dict[str, Any] = field(default_factory=dict)  # e.g., percentile value


@dataclass
class Query:
    """A data query."""
    source: str                               # Table/dataset name
    filters: List[Filter] = field(default_factory=list)
    aggregations: List[Aggregation] = field(default_factory=list)
    group_by: List[str] = field(default_factory=list)
    order_by: List[tuple] = field(default_factory=list)  # (field, 'asc'|'desc')
    limit: Optional[int] = None
    offset: int = 0
    select: List[str] = field(default_factory=list)

    def where(self, field: str, operator: str, value: Any) -> "Query":
        """Add a filter condition."""
        self.filters.append(Filter(
            field=field,
            operator=ComparisonOperator(operator),
            value=value
        ))
        return self

    def group(self, *fields: str) -> "Query":
        """Add group by fields."""
        self.group_by.extend(fields)
        return self

    def agg(self, field: str, agg_type: str, alias: Optional[str] = None) -> "Query":
        """Add an aggregation."""
        self.aggregations.append(Aggregation(
            field=field,
            type=AggregationType(agg_type),
            alias=alias
        ))
        return self

    def sort(self, field: str, direction: str = "asc") -> "Query":
        """Add ordering."""
        self.order_by.append((field, direction))
        return self


class AnalyticsEngine:
    """
    Analytics query engine.

    Features:
    - Query parsing and execution
    - Aggregations
    - Windowing functions
    - Caching
    """

    def __init__(self, data_lake=None, cache=None):
        self.data_lake = data_lake
        self.cache = cache

        self._aggregation_funcs: Dict[AggregationType, Callable] = {
            AggregationType.COUNT: lambda values: len(values),
            AggregationType.SUM: lambda values: sum(v for v in values if v is not None),
            AggregationType.AVG: lambda values: statistics.mean(v for v in values if v is not None) if values else None,
            AggregationType.MIN: lambda values: min(v for v in values if v is not None) if values else None,
            AggregationType.MAX: lambda values: max(v for v in values if v is not None) if values else None,
            AggregationType.MEDIAN: lambda values: statistics.median(v for v in values if v is not None) if values else None,
            AggregationType.STDDEV: lambda values: statistics.stdev(v for v in values if v is not None) if len([v for v in values if v is not None]) > 1 else None,
            AggregationType.VARIANCE: lambda values: statistics.variance(v for v in values if v is not None) if len([v for v in values if v is not None]) > 1 else None,
            AggregationType.DISTINCT_COUNT: lambda values: len(set(v for v in values if v is not None)),
        }

    async def execute(self, query: Query) -> List[Dict[str, Any]]:
        """Execute a query."""
        # Check cache
        cache_key = self._get_cache_key(query)
        if self.cache:
            cached = await self.cache.get(cache_key)
            if cached:
                return cached

        # Load data
        data = await self._load_data(query.source, query.filters)

        # Apply filters
        data = self._apply_filters(data, query.filters)

        # Apply aggregations and grouping
        if query.aggregations:
            data = self._apply_aggregations(data, query.aggregations, query.group_by)

        # Select columns
        if query.select:
            data = [{k: row.get(k) for k in query.select} for row in data]

        # Apply ordering
        if query.order_by:
            data = self._apply_ordering(data, query.order_by)

        # Apply offset and limit
        if query.offset:
            data = data[query.offset:]
        if query.limit:
            data = data[:query.limit]

        # Cache result
        if self.cache:
            await self.cache.set(cache_key, data, ttl=300)

        return data

    async def _load_data(
        self,
        source: str,
        filters: List[Filter]
    ) -> List[Dict[str, Any]]:
        """Load data from source."""
        if self.data_lake:
            # Convert filters to partition filter if possible
            partition_filter = {}
            for f in filters:
                if f.operator == ComparisonOperator.EQ:
                    partition_filter[f.field] = f.value

            return await self.data_lake.read(source, partition_filter)
        return []

    def _apply_filters(
        self,
        data: List[Dict[str, Any]],
        filters: List[Filter]
    ) -> List[Dict[str, Any]]:
        """Apply filter conditions."""
        result = data

        for f in filters:
            result = [row for row in result if self._matches_filter(row, f)]

        return result

    def _matches_filter(self, row: Dict[str, Any], f: Filter) -> bool:
        """Check if row matches filter."""
        value = row.get(f.field)

        if f.operator == ComparisonOperator.EQ:
            return value == f.value
        elif f.operator == ComparisonOperator.NE:
            return value != f.value
        elif f.operator == ComparisonOperator.GT:
            return value is not None and value > f.value
        elif f.operator == ComparisonOperator.GTE:
            return value is not None and value >= f.value
        elif f.operator == ComparisonOperator.LT:
            return value is not None and value < f.value
        elif f.operator == ComparisonOperator.LTE:
            return value is not None and value <= f.value
        elif f.operator == ComparisonOperator.IN:
            return value in f.value
        elif f.operator == ComparisonOperator.NOT_IN:
            return value not in f.value
        elif f.operator == ComparisonOperator.LIKE:
            import re
            pattern = f.value.replace("%", ".*").replace("_", ".")
            return bool(re.match(pattern, str(value or "")))
        elif f.operator == ComparisonOperator.IS_NULL:
            return value is None
        elif f.operator == ComparisonOperator.IS_NOT_NULL:
            return value is not None

        return True

    def _apply_aggregations(
        self,
        data: List[Dict[str, Any]],
        aggregations: List[Aggregation],
        group_by: List[str]
    ) -> List[Dict[str, Any]]:
        """Apply aggregations."""
        if not group_by:
            # Single result
            result = {}
            for agg in aggregations:
                values = [row.get(agg.field) for row in data]
                agg_func = self._aggregation_funcs.get(agg.type)
                if agg_func:
                    alias = agg.alias or f"{agg.type.value}_{agg.field}"
                    result[alias] = agg_func(values)
            return [result]

        # Group by
        groups: Dict[tuple, List[Dict]] = {}
        for row in data:
            key = tuple(row.get(col) for col in group_by)
            if key not in groups:
                groups[key] = []
            groups[key].append(row)

        results = []
        for key, rows in groups.items():
            result = dict(zip(group_by, key))

            for agg in aggregations:
                values = [row.get(agg.field) for row in rows]
                agg_func = self._aggregation_funcs.get(agg.type)
                if agg_func:
                    alias = agg.alias or f"{agg.type.value}_{agg.field}"
                    result[alias] = agg_func(values)

            results.append(result)

        return results

    def _apply_ordering(
        self,
        data: List[Dict[str, Any]],
        order_by: List[tuple]
    ) -> List[Dict[str, Any]]:
        """Apply ordering."""
        result = data.copy()

        for field, direction in reversed(order_by):
            reverse = direction.lower() == "desc"
            result.sort(key=lambda x: (x.get(field) is None, x.get(field)), reverse=reverse)

        return result

    def _get_cache_key(self, query: Query) -> str:
        """Generate cache key for query."""
        import hashlib
        import json
        key_data = json.dumps({
            "source": query.source,
            "filters": [(f.field, f.operator.value, str(f.value)) for f in query.filters],
            "aggregations": [(a.field, a.type.value) for a in query.aggregations],
            "group_by": query.group_by,
            "order_by": query.order_by,
            "limit": query.limit,
            "offset": query.offset,
        }, sort_keys=True)
        return f"query:{hashlib.md5(key_data.encode()).hexdigest()}"


class TimeSeriesAnalyzer:
    """
    Time series analysis utilities.

    Features:
    - Resampling
    - Rolling windows
    - Trend detection
    - Anomaly detection
    """

    def __init__(self):
        pass

    def resample(
        self,
        data: List[Dict[str, Any]],
        time_column: str,
        interval: timedelta,
        aggregations: Dict[str, str]
    ) -> List[Dict[str, Any]]:
        """Resample time series to a different interval."""
        if not data:
            return []

        # Parse times and sort
        sorted_data = sorted(data, key=lambda x: x[time_column])

        # Group by interval
        groups: Dict[datetime, List[Dict]] = {}

        for row in sorted_data:
            ts = row[time_column]
            if isinstance(ts, str):
                ts = datetime.fromisoformat(ts)

            # Round to interval
            bucket = self._round_time(ts, interval)

            if bucket not in groups:
                groups[bucket] = []
            groups[bucket].append(row)

        # Aggregate each bucket
        results = []
        for bucket, rows in sorted(groups.items()):
            result = {time_column: bucket}

            for col, agg in aggregations.items():
                values = [r.get(col) for r in rows if r.get(col) is not None]

                if agg == "sum":
                    result[col] = sum(values)
                elif agg == "avg":
                    result[col] = sum(values) / len(values) if values else None
                elif agg == "min":
                    result[col] = min(values) if values else None
                elif agg == "max":
                    result[col] = max(values) if values else None
                elif agg == "count":
                    result[col] = len(values)
                elif agg == "first":
                    result[col] = values[0] if values else None
                elif agg == "last":
                    result[col] = values[-1] if values else None

            results.append(result)

        return results

    def rolling_window(
        self,
        data: List[Dict[str, Any]],
        column: str,
        window_size: int,
        aggregation: str = "avg"
    ) -> List[Dict[str, Any]]:
        """Apply rolling window aggregation."""
        results = []

        for i, row in enumerate(data):
            window_start = max(0, i - window_size + 1)
            window = data[window_start:i + 1]
            values = [r.get(column) for r in window if r.get(column) is not None]

            result = row.copy()

            if values:
                if aggregation == "avg":
                    result[f"{column}_rolling_{aggregation}"] = sum(values) / len(values)
                elif aggregation == "sum":
                    result[f"{column}_rolling_{aggregation}"] = sum(values)
                elif aggregation == "min":
                    result[f"{column}_rolling_{aggregation}"] = min(values)
                elif aggregation == "max":
                    result[f"{column}_rolling_{aggregation}"] = max(values)
                elif aggregation == "std":
                    if len(values) > 1:
                        result[f"{column}_rolling_{aggregation}"] = statistics.stdev(values)

            results.append(result)

        return results

    def detect_trend(
        self,
        data: List[Dict[str, Any]],
        value_column: str,
        time_column: str
    ) -> Dict[str, Any]:
        """Detect trend in time series."""
        if len(data) < 2:
            return {"trend": "insufficient_data"}

        # Sort by time
        sorted_data = sorted(data, key=lambda x: x[time_column])

        # Get values
        values = [r.get(value_column) for r in sorted_data if r.get(value_column) is not None]

        if len(values) < 2:
            return {"trend": "insufficient_data"}

        # Calculate linear regression
        n = len(values)
        x = list(range(n))
        y = values

        x_mean = sum(x) / n
        y_mean = sum(y) / n

        numerator = sum((x[i] - x_mean) * (y[i] - y_mean) for i in range(n))
        denominator = sum((x[i] - x_mean) ** 2 for i in range(n))

        if denominator == 0:
            return {"trend": "flat", "slope": 0}

        slope = numerator / denominator

        # Determine trend
        if abs(slope) < 0.01 * y_mean:
            trend = "flat"
        elif slope > 0:
            trend = "increasing"
        else:
            trend = "decreasing"

        # Calculate percent change
        if values[0] != 0:
            percent_change = ((values[-1] - values[0]) / abs(values[0])) * 100
        else:
            percent_change = 0

        return {
            "trend": trend,
            "slope": slope,
            "start_value": values[0],
            "end_value": values[-1],
            "percent_change": percent_change,
            "data_points": n,
        }

    def detect_anomalies(
        self,
        data: List[Dict[str, Any]],
        value_column: str,
        method: str = "zscore",
        threshold: float = 3.0
    ) -> List[Dict[str, Any]]:
        """Detect anomalies in data."""
        values = [r.get(value_column) for r in data if r.get(value_column) is not None]

        if len(values) < 3:
            return []

        if method == "zscore":
            mean = statistics.mean(values)
            std = statistics.stdev(values)

            anomalies = []
            for row in data:
                value = row.get(value_column)
                if value is not None and std > 0:
                    zscore = abs((value - mean) / std)
                    if zscore > threshold:
                        anomaly = row.copy()
                        anomaly["_anomaly_score"] = zscore
                        anomalies.append(anomaly)

            return anomalies

        elif method == "iqr":
            sorted_values = sorted(values)
            q1 = sorted_values[len(sorted_values) // 4]
            q3 = sorted_values[3 * len(sorted_values) // 4]
            iqr = q3 - q1
            lower_bound = q1 - threshold * iqr
            upper_bound = q3 + threshold * iqr

            anomalies = []
            for row in data:
                value = row.get(value_column)
                if value is not None and (value < lower_bound or value > upper_bound):
                    anomaly = row.copy()
                    anomaly["_anomaly_type"] = "below_lower" if value < lower_bound else "above_upper"
                    anomalies.append(anomaly)

            return anomalies

        return []

    def _round_time(self, dt: datetime, interval: timedelta) -> datetime:
        """Round datetime to interval."""
        seconds = interval.total_seconds()
        timestamp = dt.timestamp()
        rounded = (timestamp // seconds) * seconds
        return datetime.fromtimestamp(rounded)
