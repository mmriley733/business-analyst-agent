"""
Datadog Integration

Comprehensive Datadog integration for metrics, monitoring,
APM, logs, and dashboards.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Union
from enum import Enum
from datetime import datetime, timedelta
import asyncio
import json


class MetricType(Enum):
    """Datadog metric types."""
    GAUGE = "gauge"
    COUNT = "count"
    RATE = "rate"
    HISTOGRAM = "histogram"
    DISTRIBUTION = "distribution"


class MonitorType(Enum):
    """Monitor types."""
    METRIC = "metric alert"
    SERVICE_CHECK = "service check"
    EVENT = "event alert"
    QUERY = "query alert"
    COMPOSITE = "composite"
    LOG = "log alert"
    APM = "apm"
    SYNTHETICS = "synthetics alert"


class MonitorState(Enum):
    """Monitor states."""
    OK = "OK"
    ALERT = "Alert"
    WARN = "Warn"
    NO_DATA = "No Data"
    UNKNOWN = "Unknown"


class LogLevel(Enum):
    """Log levels."""
    DEBUG = "debug"
    INFO = "info"
    WARN = "warn"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class DatadogMetric:
    """Datadog metric."""
    name: str
    value: float
    metric_type: MetricType
    timestamp: datetime
    tags: List[str] = field(default_factory=list)
    host: Optional[str] = None
    interval: Optional[int] = None

    def to_api_format(self) -> Dict[str, Any]:
        """Convert to API format."""
        point = {
            "metric": self.name,
            "points": [[int(self.timestamp.timestamp()), self.value]],
            "type": self.metric_type.value,
            "tags": self.tags
        }
        if self.host:
            point["host"] = self.host
        if self.interval:
            point["interval"] = self.interval
        return point


@dataclass
class DatadogMonitor:
    """Datadog monitor."""
    id: Optional[int]
    name: str
    monitor_type: MonitorType
    query: str
    message: str
    tags: List[str] = field(default_factory=list)
    options: Dict[str, Any] = field(default_factory=dict)
    priority: int = 3
    state: MonitorState = MonitorState.UNKNOWN
    created: Optional[datetime] = None
    modified: Optional[datetime] = None

    def to_api_format(self) -> Dict[str, Any]:
        """Convert to API format."""
        return {
            "name": self.name,
            "type": self.monitor_type.value,
            "query": self.query,
            "message": self.message,
            "tags": self.tags,
            "options": self.options,
            "priority": self.priority
        }


@dataclass
class DashboardWidget:
    """Dashboard widget."""
    title: str
    widget_type: str
    requests: List[Dict[str, Any]]
    layout: Dict[str, int] = field(default_factory=dict)
    options: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DatadogDashboard:
    """Datadog dashboard."""
    id: Optional[str]
    title: str
    description: str
    widgets: List[DashboardWidget] = field(default_factory=list)
    template_variables: List[Dict[str, Any]] = field(default_factory=list)
    layout_type: str = "ordered"  # ordered, free
    is_read_only: bool = False
    notify_list: List[str] = field(default_factory=list)

    def to_api_format(self) -> Dict[str, Any]:
        """Convert to API format."""
        return {
            "title": self.title,
            "description": self.description,
            "widgets": [
                {
                    "definition": {
                        "title": w.title,
                        "type": w.widget_type,
                        "requests": w.requests,
                        **w.options
                    },
                    "layout": w.layout
                }
                for w in self.widgets
            ],
            "template_variables": self.template_variables,
            "layout_type": self.layout_type,
            "is_read_only": self.is_read_only,
            "notify_list": self.notify_list
        }


@dataclass
class APMSpan:
    """APM trace span."""
    trace_id: str
    span_id: str
    name: str
    service: str
    resource: str
    start_time: datetime
    duration_ns: int
    error: bool = False
    parent_id: Optional[str] = None
    meta: Dict[str, str] = field(default_factory=dict)
    metrics: Dict[str, float] = field(default_factory=dict)


@dataclass
class LogEntry:
    """Log entry."""
    message: str
    level: LogLevel
    timestamp: datetime
    service: str
    source: str
    tags: List[str] = field(default_factory=list)
    attributes: Dict[str, Any] = field(default_factory=dict)
    host: Optional[str] = None


class DatadogClient:
    """
    Datadog API client.

    Provides comprehensive Datadog integration for metrics,
    monitors, dashboards, APM, and logs.
    """

    def __init__(
        self,
        api_key: str,
        app_key: str,
        site: str = "datadoghq.com"
    ):
        self.api_key = api_key
        self.app_key = app_key
        self.site = site
        self.base_url = f"https://api.{site}"
        self._session = None

    async def _request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict] = None,
        params: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Make API request."""
        # In real implementation, use aiohttp
        url = f"{self.base_url}/api/v1/{endpoint}"
        return {"status": "ok"}

    # Metrics
    async def submit_metrics(
        self,
        metrics: List[DatadogMetric]
    ) -> Dict[str, Any]:
        """Submit metrics to Datadog."""
        payload = {
            "series": [m.to_api_format() for m in metrics]
        }
        return await self._request("POST", "series", data=payload)

    async def query_metrics(
        self,
        query: str,
        start: datetime,
        end: datetime
    ) -> Dict[str, Any]:
        """Query metrics."""
        params = {
            "query": query,
            "from": int(start.timestamp()),
            "to": int(end.timestamp())
        }
        return await self._request("GET", "query", params=params)

    async def get_metric_metadata(self, metric_name: str) -> Dict[str, Any]:
        """Get metric metadata."""
        return await self._request("GET", f"metrics/{metric_name}")

    async def list_active_metrics(
        self,
        start: datetime,
        host: Optional[str] = None
    ) -> List[str]:
        """List active metrics."""
        params = {"from": int(start.timestamp())}
        if host:
            params["host"] = host
        result = await self._request("GET", "metrics", params=params)
        return result.get("metrics", [])


class DatadogMonitors:
    """Monitor management."""

    def __init__(self, client: DatadogClient):
        self.client = client

    async def create_monitor(self, monitor: DatadogMonitor) -> DatadogMonitor:
        """Create a new monitor."""
        result = await self.client._request(
            "POST",
            "monitor",
            data=monitor.to_api_format()
        )
        monitor.id = result.get("id")
        return monitor

    async def get_monitor(self, monitor_id: int) -> DatadogMonitor:
        """Get monitor by ID."""
        result = await self.client._request("GET", f"monitor/{monitor_id}")
        return DatadogMonitor(
            id=result.get("id"),
            name=result.get("name", ""),
            monitor_type=MonitorType(result.get("type", "metric alert")),
            query=result.get("query", ""),
            message=result.get("message", ""),
            tags=result.get("tags", []),
            options=result.get("options", {}),
            state=MonitorState(result.get("overall_state", "Unknown"))
        )

    async def update_monitor(
        self,
        monitor_id: int,
        updates: Dict[str, Any]
    ) -> DatadogMonitor:
        """Update a monitor."""
        await self.client._request("PUT", f"monitor/{monitor_id}", data=updates)
        return await self.get_monitor(monitor_id)

    async def delete_monitor(self, monitor_id: int) -> None:
        """Delete a monitor."""
        await self.client._request("DELETE", f"monitor/{monitor_id}")

    async def list_monitors(
        self,
        tags: Optional[List[str]] = None,
        monitor_type: Optional[MonitorType] = None
    ) -> List[DatadogMonitor]:
        """List monitors."""
        params = {}
        if tags:
            params["monitor_tags"] = ",".join(tags)
        if monitor_type:
            params["type"] = monitor_type.value

        result = await self.client._request("GET", "monitor", params=params)

        monitors = []
        for m in result:
            monitors.append(DatadogMonitor(
                id=m.get("id"),
                name=m.get("name", ""),
                monitor_type=MonitorType(m.get("type", "metric alert")),
                query=m.get("query", ""),
                message=m.get("message", ""),
                tags=m.get("tags", []),
                state=MonitorState(m.get("overall_state", "Unknown"))
            ))
        return monitors

    async def mute_monitor(
        self,
        monitor_id: int,
        end: Optional[datetime] = None,
        scope: Optional[str] = None
    ) -> None:
        """Mute a monitor."""
        payload = {}
        if end:
            payload["end"] = int(end.timestamp())
        if scope:
            payload["scope"] = scope
        await self.client._request("POST", f"monitor/{monitor_id}/mute", data=payload)

    async def unmute_monitor(
        self,
        monitor_id: int,
        scope: Optional[str] = None
    ) -> None:
        """Unmute a monitor."""
        params = {}
        if scope:
            params["scope"] = scope
        await self.client._request("POST", f"monitor/{monitor_id}/unmute", params=params)

    def build_metric_query(
        self,
        metric: str,
        aggregation: str = "avg",
        by: Optional[List[str]] = None,
        filter_tags: Optional[List[str]] = None,
        timeshift: Optional[str] = None
    ) -> str:
        """Build metric query string."""
        query = f"{aggregation}:{metric}"

        if filter_tags:
            query += "{" + ",".join(filter_tags) + "}"
        else:
            query += "{*}"

        if by:
            query += " by {" + ",".join(by) + "}"

        if timeshift:
            query = f"timeshift({query}, {timeshift})"

        return query

    async def create_anomaly_monitor(
        self,
        name: str,
        metric: str,
        algorithm: str = "agile",
        deviations: int = 2,
        tags: Optional[List[str]] = None,
        message: str = ""
    ) -> DatadogMonitor:
        """Create anomaly detection monitor."""
        query = f"avg(last_4h):anomalies(avg:{metric}{{*}}, '{algorithm}', {deviations}) >= 1"

        monitor = DatadogMonitor(
            id=None,
            name=name,
            monitor_type=MonitorType.METRIC,
            query=query,
            message=message or f"Anomaly detected in {metric}",
            tags=tags or [],
            options={
                "threshold_windows": {
                    "trigger_window": "last_15m",
                    "recovery_window": "last_15m"
                }
            }
        )

        return await self.create_monitor(monitor)


class DatadogDashboards:
    """Dashboard management."""

    def __init__(self, client: DatadogClient):
        self.client = client

    async def create_dashboard(
        self,
        dashboard: DatadogDashboard
    ) -> DatadogDashboard:
        """Create a new dashboard."""
        result = await self.client._request(
            "POST",
            "dashboard",
            data=dashboard.to_api_format()
        )
        dashboard.id = result.get("id")
        return dashboard

    async def get_dashboard(self, dashboard_id: str) -> DatadogDashboard:
        """Get dashboard by ID."""
        result = await self.client._request("GET", f"dashboard/{dashboard_id}")
        return DatadogDashboard(
            id=result.get("id"),
            title=result.get("title", ""),
            description=result.get("description", ""),
            layout_type=result.get("layout_type", "ordered")
        )

    async def list_dashboards(self) -> List[Dict[str, Any]]:
        """List all dashboards."""
        result = await self.client._request("GET", "dashboard")
        return result.get("dashboards", [])

    async def delete_dashboard(self, dashboard_id: str) -> None:
        """Delete a dashboard."""
        await self.client._request("DELETE", f"dashboard/{dashboard_id}")

    def create_timeseries_widget(
        self,
        title: str,
        queries: List[Dict[str, str]],
        display_type: str = "line"
    ) -> DashboardWidget:
        """Create timeseries widget."""
        return DashboardWidget(
            title=title,
            widget_type="timeseries",
            requests=[
                {
                    "q": q.get("query", ""),
                    "display_type": display_type,
                    "style": {
                        "palette": q.get("palette", "dog_classic"),
                        "line_type": "solid",
                        "line_width": "normal"
                    }
                }
                for q in queries
            ]
        )

    def create_toplist_widget(
        self,
        title: str,
        query: str,
        limit: int = 10
    ) -> DashboardWidget:
        """Create top list widget."""
        return DashboardWidget(
            title=title,
            widget_type="toplist",
            requests=[{"q": query}],
            options={"limit": limit}
        )

    def create_slo_widget(
        self,
        title: str,
        slo_id: str,
        view_type: str = "detail"
    ) -> DashboardWidget:
        """Create SLO widget."""
        return DashboardWidget(
            title=title,
            widget_type="slo",
            requests=[],
            options={
                "slo_id": slo_id,
                "view_type": view_type,
                "show_error_budget": True
            }
        )


class DatadogAPM:
    """APM tracing and analysis."""

    def __init__(self, client: DatadogClient):
        self.client = client

    async def search_traces(
        self,
        query: str,
        start: datetime,
        end: datetime,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Search traces."""
        params = {
            "query": query,
            "from": int(start.timestamp() * 1000),
            "to": int(end.timestamp() * 1000),
            "limit": limit
        }
        result = await self.client._request("GET", "trace/search", params=params)
        return result.get("traces", [])

    async def get_trace(self, trace_id: str) -> Dict[str, Any]:
        """Get trace by ID."""
        return await self.client._request("GET", f"trace/{trace_id}")

    async def list_services(self) -> List[Dict[str, Any]]:
        """List APM services."""
        result = await self.client._request("GET", "services")
        return result.get("services", [])

    async def get_service_summary(
        self,
        service: str,
        env: str,
        start: datetime,
        end: datetime
    ) -> Dict[str, Any]:
        """Get service summary statistics."""
        params = {
            "service": service,
            "env": env,
            "start": int(start.timestamp()),
            "end": int(end.timestamp())
        }
        return await self.client._request("GET", "service_summary", params=params)

    async def get_error_tracking(
        self,
        service: str,
        env: str = "production"
    ) -> Dict[str, Any]:
        """Get error tracking data for service."""
        query = f"service:{service} env:{env} status:error"
        now = datetime.now()
        return await self.search_traces(query, now - timedelta(hours=24), now)

    async def analyze_latency(
        self,
        service: str,
        resource: str,
        env: str = "production",
        hours: int = 24
    ) -> Dict[str, Any]:
        """Analyze latency for a service resource."""
        end = datetime.now()
        start = end - timedelta(hours=hours)

        # Query latency metrics
        query = f"avg:trace.{service}.request.duration{{env:{env},resource_name:{resource}}}"
        result = await self.client.query_metrics(query, start, end)

        # Calculate percentiles
        points = result.get("series", [{}])[0].get("pointlist", [])
        values = [p[1] for p in points if p[1] is not None]

        if not values:
            return {"error": "No data"}

        values.sort()
        return {
            "service": service,
            "resource": resource,
            "period_hours": hours,
            "p50": values[len(values) // 2],
            "p95": values[int(len(values) * 0.95)],
            "p99": values[int(len(values) * 0.99)],
            "avg": sum(values) / len(values),
            "min": min(values),
            "max": max(values)
        }


class DatadogLogs:
    """Log management and analysis."""

    def __init__(self, client: DatadogClient):
        self.client = client

    async def submit_logs(self, logs: List[LogEntry]) -> Dict[str, Any]:
        """Submit logs to Datadog."""
        payload = [
            {
                "message": log.message,
                "ddsource": log.source,
                "ddtags": ",".join(log.tags),
                "hostname": log.host,
                "service": log.service,
                "status": log.level.value,
                **log.attributes
            }
            for log in logs
        ]
        return await self.client._request("POST", "logs", data=payload)

    async def search_logs(
        self,
        query: str,
        start: datetime,
        end: datetime,
        limit: int = 100,
        sort: str = "desc"
    ) -> List[Dict[str, Any]]:
        """Search logs."""
        payload = {
            "query": query,
            "time": {
                "from": start.isoformat(),
                "to": end.isoformat()
            },
            "limit": limit,
            "sort": sort
        }
        result = await self.client._request("POST", "logs-queries/list", data=payload)
        return result.get("logs", [])

    async def get_log_analytics(
        self,
        query: str,
        start: datetime,
        end: datetime,
        group_by: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Get log analytics."""
        payload = {
            "query": query,
            "time": {
                "from": start.isoformat(),
                "to": end.isoformat()
            }
        }
        if group_by:
            payload["group_by"] = group_by

        return await self.client._request("POST", "logs-queries/analytics", data=payload)

    async def create_log_pipeline(
        self,
        name: str,
        filter_query: str,
        processors: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Create log processing pipeline."""
        payload = {
            "name": name,
            "is_enabled": True,
            "filter": {"query": filter_query},
            "processors": processors
        }
        return await self.client._request("POST", "logs/config/pipelines", data=payload)

    async def get_log_metrics(
        self,
        service: str,
        level: Optional[LogLevel] = None,
        hours: int = 24
    ) -> Dict[str, Any]:
        """Get log metrics for a service."""
        end = datetime.now()
        start = end - timedelta(hours=hours)

        query = f"service:{service}"
        if level:
            query += f" status:{level.value}"

        logs = await self.search_logs(query, start, end, limit=1000)

        # Aggregate by level
        by_level = {}
        for log in logs:
            log_level = log.get("status", "unknown")
            by_level[log_level] = by_level.get(log_level, 0) + 1

        return {
            "service": service,
            "period_hours": hours,
            "total_logs": len(logs),
            "by_level": by_level,
            "error_rate": by_level.get("error", 0) / len(logs) * 100 if logs else 0
        }

    def build_log_parser(
        self,
        name: str,
        sources: List[str],
        grok_rules: List[str]
    ) -> Dict[str, Any]:
        """Build log parser processor."""
        return {
            "type": "grok-parser",
            "name": name,
            "is_enabled": True,
            "source": "message",
            "samples": [],
            "grok": {
                "support_rules": "",
                "match_rules": "\n".join(grok_rules)
            }
        }
