"""
Rex - SRE/DevOps Specialist Agent

Infrastructure monitoring, incident response, capacity planning,
and reliability engineering expertise.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from enum import Enum
from datetime import datetime, timedelta
import asyncio
import json
import re


class AlertSeverity(Enum):
    """Alert severity levels."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class IncidentStatus(Enum):
    """Incident lifecycle status."""
    DETECTED = "detected"
    ACKNOWLEDGED = "acknowledged"
    INVESTIGATING = "investigating"
    IDENTIFIED = "identified"
    MITIGATING = "mitigating"
    RESOLVED = "resolved"
    POSTMORTEM = "postmortem"


class ServiceHealth(Enum):
    """Service health states."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


@dataclass
class Metric:
    """Infrastructure metric."""
    name: str
    value: float
    unit: str
    timestamp: datetime
    labels: Dict[str, str] = field(default_factory=dict)

    def to_prometheus(self) -> str:
        """Export as Prometheus format."""
        labels_str = ",".join(f'{k}="{v}"' for k, v in self.labels.items())
        if labels_str:
            return f'{self.name}{{{labels_str}}} {self.value}'
        return f'{self.name} {self.value}'


@dataclass
class Alert:
    """Infrastructure alert."""
    id: str
    name: str
    severity: AlertSeverity
    message: str
    source: str
    timestamp: datetime
    labels: Dict[str, str] = field(default_factory=dict)
    annotations: Dict[str, str] = field(default_factory=dict)
    resolved: bool = False
    resolved_at: Optional[datetime] = None


@dataclass
class Incident:
    """Production incident."""
    id: str
    title: str
    severity: AlertSeverity
    status: IncidentStatus
    started_at: datetime
    description: str
    affected_services: List[str] = field(default_factory=list)
    timeline: List[Dict[str, Any]] = field(default_factory=list)
    responders: List[str] = field(default_factory=list)
    resolved_at: Optional[datetime] = None
    root_cause: Optional[str] = None
    mitigation: Optional[str] = None

    def add_timeline_event(self, event: str, author: str) -> None:
        """Add event to incident timeline."""
        self.timeline.append({
            "timestamp": datetime.now().isoformat(),
            "event": event,
            "author": author
        })

    def calculate_mttr(self) -> Optional[timedelta]:
        """Calculate Mean Time To Resolution."""
        if self.resolved_at:
            return self.resolved_at - self.started_at
        return None


@dataclass
class Service:
    """Monitored service."""
    name: str
    health: ServiceHealth
    endpoints: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    slo_target: float = 99.9
    current_sli: float = 100.0
    error_budget_remaining: float = 100.0


@dataclass
class RunbookStep:
    """Runbook automation step."""
    name: str
    description: str
    command: Optional[str] = None
    validation: Optional[str] = None
    rollback: Optional[str] = None
    requires_approval: bool = False


@dataclass
class Runbook:
    """Automated runbook."""
    id: str
    name: str
    description: str
    trigger_conditions: List[str]
    steps: List[RunbookStep]
    tags: List[str] = field(default_factory=list)
    last_executed: Optional[datetime] = None
    success_count: int = 0
    failure_count: int = 0


class InfrastructureMonitor:
    """Infrastructure monitoring and alerting."""

    def __init__(self):
        self.services: Dict[str, Service] = {}
        self.metrics: List[Metric] = []
        self.alerts: Dict[str, Alert] = {}
        self.alert_rules: List[Dict[str, Any]] = []

    def register_service(self, service: Service) -> None:
        """Register a service for monitoring."""
        self.services[service.name] = service

    def record_metric(self, metric: Metric) -> None:
        """Record infrastructure metric."""
        self.metrics.append(metric)
        self._evaluate_alert_rules(metric)

    def add_alert_rule(
        self,
        name: str,
        condition: str,
        severity: AlertSeverity,
        message_template: str,
        for_duration: Optional[timedelta] = None
    ) -> None:
        """Add alerting rule."""
        self.alert_rules.append({
            "name": name,
            "condition": condition,
            "severity": severity,
            "message_template": message_template,
            "for_duration": for_duration,
            "pending_since": None
        })

    def _evaluate_alert_rules(self, metric: Metric) -> None:
        """Evaluate alert rules against new metric."""
        for rule in self.alert_rules:
            if self._matches_condition(metric, rule["condition"]):
                self._fire_alert(rule, metric)

    def _matches_condition(self, metric: Metric, condition: str) -> bool:
        """Check if metric matches alert condition."""
        # Simple condition parsing: metric_name > threshold
        match = re.match(r'(\w+)\s*(>|<|>=|<=|==)\s*(\d+\.?\d*)', condition)
        if match:
            metric_name, operator, threshold = match.groups()
            if metric.name == metric_name:
                threshold = float(threshold)
                ops = {
                    '>': lambda a, b: a > b,
                    '<': lambda a, b: a < b,
                    '>=': lambda a, b: a >= b,
                    '<=': lambda a, b: a <= b,
                    '==': lambda a, b: a == b
                }
                return ops[operator](metric.value, threshold)
        return False

    def _fire_alert(self, rule: Dict[str, Any], metric: Metric) -> None:
        """Fire an alert."""
        alert_id = f"{rule['name']}_{metric.labels.get('instance', 'default')}"
        if alert_id not in self.alerts or self.alerts[alert_id].resolved:
            self.alerts[alert_id] = Alert(
                id=alert_id,
                name=rule["name"],
                severity=rule["severity"],
                message=rule["message_template"].format(value=metric.value),
                source=metric.labels.get("instance", "unknown"),
                timestamp=datetime.now(),
                labels=metric.labels
            )

    def get_service_health(self, service_name: str) -> ServiceHealth:
        """Get current service health."""
        if service_name in self.services:
            return self.services[service_name].health
        return ServiceHealth.UNKNOWN

    def calculate_error_budget(self, service_name: str, window_days: int = 30) -> Dict[str, float]:
        """Calculate error budget for a service."""
        if service_name not in self.services:
            return {"error": "Service not found"}

        service = self.services[service_name]
        allowed_downtime_minutes = (100 - service.slo_target) / 100 * window_days * 24 * 60
        used_downtime_minutes = (100 - service.current_sli) / 100 * window_days * 24 * 60
        remaining_minutes = allowed_downtime_minutes - used_downtime_minutes

        return {
            "slo_target": service.slo_target,
            "current_sli": service.current_sli,
            "allowed_downtime_minutes": allowed_downtime_minutes,
            "used_downtime_minutes": used_downtime_minutes,
            "remaining_minutes": max(0, remaining_minutes),
            "budget_remaining_percent": max(0, (remaining_minutes / allowed_downtime_minutes) * 100) if allowed_downtime_minutes > 0 else 100
        }

    def generate_slo_report(self) -> Dict[str, Any]:
        """Generate SLO compliance report."""
        report = {
            "generated_at": datetime.now().isoformat(),
            "services": []
        }

        for name, service in self.services.items():
            budget = self.calculate_error_budget(name)
            report["services"].append({
                "name": name,
                "health": service.health.value,
                "slo_target": service.slo_target,
                "current_sli": service.current_sli,
                "error_budget": budget,
                "compliant": service.current_sli >= service.slo_target
            })

        return report


class IncidentManager:
    """Incident management and response."""

    def __init__(self):
        self.incidents: Dict[str, Incident] = {}
        self.on_call_schedule: Dict[str, List[str]] = {}
        self.escalation_policies: Dict[str, List[Dict[str, Any]]] = {}

    def create_incident(
        self,
        title: str,
        severity: AlertSeverity,
        description: str,
        affected_services: List[str]
    ) -> Incident:
        """Create new incident."""
        incident_id = f"INC-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        incident = Incident(
            id=incident_id,
            title=title,
            severity=severity,
            status=IncidentStatus.DETECTED,
            started_at=datetime.now(),
            description=description,
            affected_services=affected_services
        )
        incident.add_timeline_event(f"Incident created: {title}", "system")
        self.incidents[incident_id] = incident

        # Auto-page on-call
        self._page_oncall(incident)

        return incident

    def acknowledge_incident(self, incident_id: str, responder: str) -> None:
        """Acknowledge an incident."""
        if incident_id in self.incidents:
            incident = self.incidents[incident_id]
            incident.status = IncidentStatus.ACKNOWLEDGED
            incident.responders.append(responder)
            incident.add_timeline_event(f"Acknowledged by {responder}", responder)

    def update_incident_status(
        self,
        incident_id: str,
        status: IncidentStatus,
        update: str,
        author: str
    ) -> None:
        """Update incident status."""
        if incident_id in self.incidents:
            incident = self.incidents[incident_id]
            old_status = incident.status
            incident.status = status
            incident.add_timeline_event(f"Status: {old_status.value} -> {status.value}. {update}", author)

            if status == IncidentStatus.RESOLVED:
                incident.resolved_at = datetime.now()

    def resolve_incident(
        self,
        incident_id: str,
        root_cause: str,
        mitigation: str,
        author: str
    ) -> None:
        """Resolve an incident."""
        if incident_id in self.incidents:
            incident = self.incidents[incident_id]
            incident.status = IncidentStatus.RESOLVED
            incident.resolved_at = datetime.now()
            incident.root_cause = root_cause
            incident.mitigation = mitigation
            incident.add_timeline_event(f"Resolved. Root cause: {root_cause}", author)

    def _page_oncall(self, incident: Incident) -> None:
        """Page on-call responders."""
        # Determine which team to page based on affected services
        for service in incident.affected_services:
            if service in self.on_call_schedule:
                responders = self.on_call_schedule[service]
                incident.add_timeline_event(
                    f"Paged on-call for {service}: {', '.join(responders)}",
                    "system"
                )

    def set_on_call(self, service: str, responders: List[str]) -> None:
        """Set on-call schedule for a service."""
        self.on_call_schedule[service] = responders

    def generate_postmortem(self, incident_id: str) -> Dict[str, Any]:
        """Generate incident postmortem template."""
        if incident_id not in self.incidents:
            return {"error": "Incident not found"}

        incident = self.incidents[incident_id]
        mttr = incident.calculate_mttr()

        return {
            "incident_id": incident.id,
            "title": incident.title,
            "severity": incident.severity.value,
            "duration": str(mttr) if mttr else "Ongoing",
            "affected_services": incident.affected_services,
            "timeline": incident.timeline,
            "root_cause": incident.root_cause or "TBD",
            "mitigation": incident.mitigation or "TBD",
            "action_items": [],
            "lessons_learned": [],
            "metrics": {
                "time_to_detect": "TBD",
                "time_to_acknowledge": "TBD",
                "time_to_mitigate": "TBD",
                "time_to_resolve": str(mttr) if mttr else "TBD"
            }
        }

    def calculate_incident_metrics(self, days: int = 30) -> Dict[str, Any]:
        """Calculate incident metrics over time period."""
        cutoff = datetime.now() - timedelta(days=days)
        recent_incidents = [
            inc for inc in self.incidents.values()
            if inc.started_at >= cutoff
        ]

        resolved = [inc for inc in recent_incidents if inc.resolved_at]
        mttr_values = [inc.calculate_mttr().total_seconds() / 60 for inc in resolved if inc.calculate_mttr()]

        by_severity = {}
        for sev in AlertSeverity:
            by_severity[sev.value] = len([inc for inc in recent_incidents if inc.severity == sev])

        return {
            "period_days": days,
            "total_incidents": len(recent_incidents),
            "by_severity": by_severity,
            "resolved": len(resolved),
            "ongoing": len(recent_incidents) - len(resolved),
            "average_mttr_minutes": sum(mttr_values) / len(mttr_values) if mttr_values else None,
            "p50_mttr_minutes": sorted(mttr_values)[len(mttr_values) // 2] if mttr_values else None,
            "p95_mttr_minutes": sorted(mttr_values)[int(len(mttr_values) * 0.95)] if len(mttr_values) > 1 else None
        }


class CapacityPlanner:
    """Capacity planning and forecasting."""

    def __init__(self):
        self.resource_usage: Dict[str, List[Dict[str, Any]]] = {}
        self.capacity_limits: Dict[str, float] = {}
        self.growth_projections: Dict[str, float] = {}

    def record_usage(self, resource: str, usage: float, timestamp: datetime) -> None:
        """Record resource usage datapoint."""
        if resource not in self.resource_usage:
            self.resource_usage[resource] = []
        self.resource_usage[resource].append({
            "timestamp": timestamp,
            "usage": usage
        })

    def set_capacity_limit(self, resource: str, limit: float) -> None:
        """Set capacity limit for resource."""
        self.capacity_limits[resource] = limit

    def set_growth_projection(self, resource: str, monthly_growth_percent: float) -> None:
        """Set expected growth rate."""
        self.growth_projections[resource] = monthly_growth_percent

    def forecast_usage(self, resource: str, months_ahead: int = 6) -> List[Dict[str, Any]]:
        """Forecast future resource usage."""
        if resource not in self.resource_usage or not self.resource_usage[resource]:
            return []

        # Get current average usage
        recent = self.resource_usage[resource][-30:]  # Last 30 datapoints
        current_avg = sum(d["usage"] for d in recent) / len(recent)

        # Apply growth projection
        growth_rate = self.growth_projections.get(resource, 5.0) / 100  # Default 5% monthly
        limit = self.capacity_limits.get(resource, float('inf'))

        forecast = []
        projected = current_avg
        for month in range(1, months_ahead + 1):
            projected *= (1 + growth_rate)
            forecast.append({
                "month": month,
                "projected_usage": projected,
                "capacity_limit": limit,
                "utilization_percent": (projected / limit) * 100 if limit != float('inf') else None,
                "needs_scaling": projected > limit * 0.8
            })

        return forecast

    def generate_capacity_report(self) -> Dict[str, Any]:
        """Generate capacity planning report."""
        report = {
            "generated_at": datetime.now().isoformat(),
            "resources": []
        }

        for resource in self.resource_usage.keys():
            recent = self.resource_usage[resource][-30:]
            current_avg = sum(d["usage"] for d in recent) / len(recent) if recent else 0
            limit = self.capacity_limits.get(resource, None)
            forecast = self.forecast_usage(resource, 6)

            resource_report = {
                "name": resource,
                "current_usage": current_avg,
                "capacity_limit": limit,
                "current_utilization": (current_avg / limit) * 100 if limit else None,
                "forecast": forecast,
                "recommendations": []
            }

            # Add recommendations
            if limit and current_avg / limit > 0.8:
                resource_report["recommendations"].append(
                    f"URGENT: {resource} at {(current_avg/limit)*100:.1f}% capacity. Scale immediately."
                )

            for f in forecast:
                if f.get("needs_scaling"):
                    resource_report["recommendations"].append(
                        f"Plan scaling for month {f['month']}: projected {f['utilization_percent']:.1f}% utilization"
                    )
                    break

            report["resources"].append(resource_report)

        return report


class RunbookAutomation:
    """Automated runbook execution."""

    def __init__(self):
        self.runbooks: Dict[str, Runbook] = {}
        self.execution_history: List[Dict[str, Any]] = []

    def register_runbook(self, runbook: Runbook) -> None:
        """Register a runbook."""
        self.runbooks[runbook.id] = runbook

    async def execute_runbook(
        self,
        runbook_id: str,
        context: Dict[str, Any],
        executor: Callable[[str], str]
    ) -> Dict[str, Any]:
        """Execute a runbook."""
        if runbook_id not in self.runbooks:
            return {"error": "Runbook not found"}

        runbook = self.runbooks[runbook_id]
        execution = {
            "runbook_id": runbook_id,
            "started_at": datetime.now().isoformat(),
            "context": context,
            "steps": [],
            "success": True
        }

        for step in runbook.steps:
            step_result = {
                "name": step.name,
                "started_at": datetime.now().isoformat()
            }

            try:
                if step.command:
                    # Execute command (in real implementation, this would run actual commands)
                    output = executor(step.command)
                    step_result["output"] = output
                    step_result["success"] = True
                else:
                    step_result["skipped"] = True
                    step_result["reason"] = "No command specified"
            except Exception as e:
                step_result["success"] = False
                step_result["error"] = str(e)
                execution["success"] = False

                # Execute rollback if available
                if step.rollback:
                    try:
                        executor(step.rollback)
                        step_result["rollback_executed"] = True
                    except Exception as re:
                        step_result["rollback_error"] = str(re)

                execution["steps"].append(step_result)
                break

            step_result["completed_at"] = datetime.now().isoformat()
            execution["steps"].append(step_result)

        execution["completed_at"] = datetime.now().isoformat()
        self.execution_history.append(execution)

        # Update runbook stats
        if execution["success"]:
            runbook.success_count += 1
        else:
            runbook.failure_count += 1
        runbook.last_executed = datetime.now()

        return execution

    def create_runbook_from_template(
        self,
        template_type: str,
        params: Dict[str, Any]
    ) -> Runbook:
        """Create runbook from template."""
        templates = {
            "service_restart": self._service_restart_template,
            "database_failover": self._database_failover_template,
            "cache_clear": self._cache_clear_template,
            "scale_out": self._scale_out_template
        }

        if template_type in templates:
            return templates[template_type](params)
        raise ValueError(f"Unknown template: {template_type}")

    def _service_restart_template(self, params: Dict[str, Any]) -> Runbook:
        """Service restart runbook template."""
        service_name = params.get("service_name", "unknown")
        return Runbook(
            id=f"runbook-restart-{service_name}",
            name=f"Restart {service_name}",
            description=f"Safely restart the {service_name} service",
            trigger_conditions=[f"{service_name}_unhealthy", f"{service_name}_high_memory"],
            steps=[
                RunbookStep(
                    name="Check service status",
                    description="Verify current service state",
                    command=f"systemctl status {service_name}"
                ),
                RunbookStep(
                    name="Drain connections",
                    description="Gracefully drain active connections",
                    command=f"kubectl drain {service_name} --grace-period=30",
                    requires_approval=True
                ),
                RunbookStep(
                    name="Restart service",
                    description="Perform rolling restart",
                    command=f"kubectl rollout restart deployment/{service_name}",
                    rollback=f"kubectl rollout undo deployment/{service_name}"
                ),
                RunbookStep(
                    name="Verify health",
                    description="Confirm service is healthy",
                    command=f"kubectl wait --for=condition=available deployment/{service_name}",
                    validation=f"curl -f http://{service_name}/health"
                )
            ],
            tags=["restart", "service", service_name]
        )

    def _database_failover_template(self, params: Dict[str, Any]) -> Runbook:
        """Database failover runbook template."""
        db_name = params.get("db_name", "primary")
        return Runbook(
            id=f"runbook-failover-{db_name}",
            name=f"Database Failover: {db_name}",
            description=f"Failover {db_name} database to replica",
            trigger_conditions=[f"{db_name}_primary_down", f"{db_name}_replication_lag_critical"],
            steps=[
                RunbookStep(
                    name="Verify replica status",
                    description="Check replica is in sync",
                    command=f"pg_isready -h {db_name}-replica"
                ),
                RunbookStep(
                    name="Promote replica",
                    description="Promote replica to primary",
                    command=f"pg_ctl promote -D /var/lib/postgresql/data",
                    requires_approval=True
                ),
                RunbookStep(
                    name="Update DNS",
                    description="Point traffic to new primary",
                    command=f"aws route53 change-resource-record-sets --hosted-zone-id XXX"
                ),
                RunbookStep(
                    name="Verify connections",
                    description="Confirm applications reconnected",
                    command=f"psql -h {db_name} -c 'SELECT 1'"
                )
            ],
            tags=["database", "failover", db_name]
        )

    def _cache_clear_template(self, params: Dict[str, Any]) -> Runbook:
        """Cache clear runbook template."""
        cache_name = params.get("cache_name", "redis")
        return Runbook(
            id=f"runbook-cache-clear-{cache_name}",
            name=f"Clear Cache: {cache_name}",
            description=f"Clear {cache_name} cache",
            trigger_conditions=["cache_memory_critical", "cache_corruption_detected"],
            steps=[
                RunbookStep(
                    name="Check cache status",
                    description="Verify cache state",
                    command=f"redis-cli -h {cache_name} INFO"
                ),
                RunbookStep(
                    name="Flush cache",
                    description="Clear all keys",
                    command=f"redis-cli -h {cache_name} FLUSHALL",
                    requires_approval=True
                ),
                RunbookStep(
                    name="Warm cache",
                    description="Pre-populate critical keys",
                    command="./scripts/warm-cache.sh"
                )
            ],
            tags=["cache", "clear", cache_name]
        )

    def _scale_out_template(self, params: Dict[str, Any]) -> Runbook:
        """Scale out runbook template."""
        service_name = params.get("service_name", "api")
        replicas = params.get("replicas", 5)
        return Runbook(
            id=f"runbook-scale-{service_name}",
            name=f"Scale Out: {service_name}",
            description=f"Scale {service_name} to {replicas} replicas",
            trigger_conditions=[f"{service_name}_high_cpu", f"{service_name}_high_latency"],
            steps=[
                RunbookStep(
                    name="Check current replicas",
                    description="Get current replica count",
                    command=f"kubectl get deployment {service_name} -o jsonpath='{{.spec.replicas}}'"
                ),
                RunbookStep(
                    name="Scale deployment",
                    description=f"Scale to {replicas} replicas",
                    command=f"kubectl scale deployment {service_name} --replicas={replicas}",
                    rollback=f"kubectl scale deployment {service_name} --replicas=3"
                ),
                RunbookStep(
                    name="Wait for rollout",
                    description="Wait for pods to be ready",
                    command=f"kubectl rollout status deployment/{service_name}"
                ),
                RunbookStep(
                    name="Verify load distribution",
                    description="Check traffic is balanced",
                    command=f"kubectl top pods -l app={service_name}"
                )
            ],
            tags=["scale", "kubernetes", service_name]
        )


class SREAgent:
    """
    Rex - SRE/DevOps Specialist Agent

    Provides infrastructure monitoring, incident response,
    capacity planning, and reliability engineering capabilities.
    """

    def __init__(self):
        self.monitor = InfrastructureMonitor()
        self.incident_manager = IncidentManager()
        self.capacity_planner = CapacityPlanner()
        self.runbook_automation = RunbookAutomation()

    async def analyze_infrastructure_request(
        self,
        request: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze and respond to infrastructure request."""
        request_lower = request.lower()

        if any(word in request_lower for word in ["alert", "monitor", "slo", "sli"]):
            return await self._handle_monitoring_request(request, context)
        elif any(word in request_lower for word in ["incident", "outage", "down"]):
            return await self._handle_incident_request(request, context)
        elif any(word in request_lower for word in ["capacity", "scale", "forecast"]):
            return await self._handle_capacity_request(request, context)
        elif any(word in request_lower for word in ["runbook", "automate", "playbook"]):
            return await self._handle_runbook_request(request, context)
        else:
            return await self._provide_sre_guidance(request, context)

    async def _handle_monitoring_request(
        self,
        request: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle monitoring-related requests."""
        return {
            "type": "monitoring",
            "slo_report": self.monitor.generate_slo_report(),
            "active_alerts": [
                {
                    "id": a.id,
                    "name": a.name,
                    "severity": a.severity.value,
                    "message": a.message
                }
                for a in self.monitor.alerts.values()
                if not a.resolved
            ],
            "recommendations": self._generate_monitoring_recommendations()
        }

    async def _handle_incident_request(
        self,
        request: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle incident-related requests."""
        return {
            "type": "incident_management",
            "metrics": self.incident_manager.calculate_incident_metrics(30),
            "active_incidents": [
                {
                    "id": inc.id,
                    "title": inc.title,
                    "severity": inc.severity.value,
                    "status": inc.status.value,
                    "duration": str(datetime.now() - inc.started_at)
                }
                for inc in self.incident_manager.incidents.values()
                if inc.status != IncidentStatus.RESOLVED
            ],
            "recommendations": self._generate_incident_recommendations()
        }

    async def _handle_capacity_request(
        self,
        request: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle capacity planning requests."""
        return {
            "type": "capacity_planning",
            "report": self.capacity_planner.generate_capacity_report(),
            "recommendations": self._generate_capacity_recommendations()
        }

    async def _handle_runbook_request(
        self,
        request: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle runbook automation requests."""
        return {
            "type": "runbook_automation",
            "available_runbooks": [
                {
                    "id": rb.id,
                    "name": rb.name,
                    "steps": len(rb.steps),
                    "success_rate": rb.success_count / (rb.success_count + rb.failure_count) * 100
                    if (rb.success_count + rb.failure_count) > 0 else None
                }
                for rb in self.runbook_automation.runbooks.values()
            ],
            "templates": ["service_restart", "database_failover", "cache_clear", "scale_out"]
        }

    async def _provide_sre_guidance(
        self,
        request: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Provide general SRE guidance."""
        return {
            "type": "sre_guidance",
            "capabilities": [
                "Infrastructure monitoring and alerting",
                "SLO/SLI management and error budgets",
                "Incident management and response",
                "Capacity planning and forecasting",
                "Runbook automation",
                "Postmortem generation"
            ],
            "best_practices": [
                "Define SLOs based on user-facing metrics",
                "Use error budgets to balance reliability and velocity",
                "Automate incident response with runbooks",
                "Conduct blameless postmortems",
                "Plan capacity 6+ months ahead"
            ]
        }

    def _generate_monitoring_recommendations(self) -> List[str]:
        """Generate monitoring recommendations."""
        recommendations = []

        for service in self.monitor.services.values():
            if service.health == ServiceHealth.DEGRADED:
                recommendations.append(f"Investigate degraded service: {service.name}")
            if service.current_sli < service.slo_target:
                recommendations.append(f"SLO breach for {service.name}: {service.current_sli}% < {service.slo_target}%")

        return recommendations or ["All services healthy"]

    def _generate_incident_recommendations(self) -> List[str]:
        """Generate incident management recommendations."""
        metrics = self.incident_manager.calculate_incident_metrics(30)
        recommendations = []

        if metrics.get("average_mttr_minutes") and metrics["average_mttr_minutes"] > 60:
            recommendations.append("MTTR exceeds 1 hour. Consider improving runbooks and tooling.")

        if metrics.get("by_severity", {}).get("critical", 0) > 5:
            recommendations.append("High critical incident count. Review architecture for reliability improvements.")

        return recommendations or ["Incident metrics within acceptable ranges"]

    def _generate_capacity_recommendations(self) -> List[str]:
        """Generate capacity planning recommendations."""
        recommendations = []
        report = self.capacity_planner.generate_capacity_report()

        for resource in report.get("resources", []):
            util = resource.get("current_utilization")
            if util and util > 80:
                recommendations.append(f"URGENT: {resource['name']} at {util:.1f}% capacity")
            elif util and util > 60:
                recommendations.append(f"Plan scaling for {resource['name']} ({util:.1f}% utilized)")

        return recommendations or ["Capacity levels healthy"]
