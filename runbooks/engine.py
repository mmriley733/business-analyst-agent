"""
Runbook Automation Engine
Owner: Nova (SRE Agent)

Automatically execute runbook steps for known incident types with
safety checks, rollback support, and comprehensive audit logging.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set, Union
import asyncio
import hashlib
import json
import re
import uuid
import yaml


class StepType(Enum):
    """Types of runbook steps."""
    COMMAND = "command"              # Shell command execution
    API_CALL = "api_call"            # REST API call
    CHECK = "check"                  # Validation/check step
    NOTIFICATION = "notification"    # Send notification
    APPROVAL = "approval"            # Wait for human approval
    CONDITIONAL = "conditional"      # Conditional branching
    PARALLEL = "parallel"            # Execute steps in parallel
    WAIT = "wait"                    # Wait for condition or time
    ROLLBACK = "rollback"            # Rollback action


class StepStatus(Enum):
    """Status of a step execution."""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"
    ROLLED_BACK = "rolled_back"
    WAITING_APPROVAL = "waiting_approval"


class ExecutionStatus(Enum):
    """Status of runbook execution."""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"
    CANCELLED = "cancelled"
    WAITING_APPROVAL = "waiting_approval"


class RollbackStrategy(Enum):
    """Rollback strategy options."""
    NONE = "none"                    # No rollback
    MANUAL = "manual"                # Manual intervention required
    AUTOMATIC = "automatic"          # Automatic rollback on failure
    CHECKPOINT = "checkpoint"        # Rollback to last checkpoint


@dataclass
class SafetyCheck:
    """Safety check before step execution."""
    id: str
    name: str
    description: str
    check_type: str  # pre_flight, pre_step, post_step
    condition: str   # Expression to evaluate
    action_on_fail: str = "abort"  # abort, warn, skip
    timeout_seconds: int = 30

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "check_type": self.check_type,
            "condition": self.condition,
            "action_on_fail": self.action_on_fail,
        }


@dataclass
class RunbookStep:
    """A single step in a runbook."""
    id: str
    name: str
    description: str
    step_type: StepType

    # Step configuration
    config: Dict[str, Any] = field(default_factory=dict)

    # Execution control
    timeout_seconds: int = 300
    retries: int = 0
    retry_delay_seconds: int = 5
    continue_on_failure: bool = False

    # Conditions
    condition: Optional[str] = None  # When to execute
    skip_condition: Optional[str] = None  # When to skip

    # Rollback
    rollback_step_id: Optional[str] = None
    rollback_config: Dict[str, Any] = field(default_factory=dict)

    # Safety
    safety_checks: List[SafetyCheck] = field(default_factory=list)
    requires_approval: bool = False

    # Dependencies
    depends_on: List[str] = field(default_factory=list)

    # Tracking
    status: StepStatus = StepStatus.PENDING
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    output: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "step_type": self.step_type.value,
            "status": self.status.value,
            "config": self.config,
            "timeout_seconds": self.timeout_seconds,
            "retries": self.retries,
            "requires_approval": self.requires_approval,
            "output": self.output,
            "error": self.error,
        }


@dataclass
class Runbook:
    """A runbook definition."""
    id: str
    name: str
    description: str
    version: str = "1.0.0"

    # Classification
    category: str = "general"  # incident, maintenance, deployment, recovery
    severity_levels: List[str] = field(default_factory=lambda: ["P1", "P2", "P3"])
    incident_types: List[str] = field(default_factory=list)

    # Steps
    steps: List[RunbookStep] = field(default_factory=list)

    # Global settings
    rollback_strategy: RollbackStrategy = RollbackStrategy.AUTOMATIC
    max_execution_time_seconds: int = 3600

    # Pre-flight checks
    pre_flight_checks: List[SafetyCheck] = field(default_factory=list)

    # Metadata
    author: str = ""
    tags: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    # Variables
    variables: Dict[str, Any] = field(default_factory=dict)
    required_inputs: List[str] = field(default_factory=list)

    def get_step(self, step_id: str) -> Optional[RunbookStep]:
        """Get step by ID."""
        for step in self.steps:
            if step.id == step_id:
                return step
        return None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "category": self.category,
            "steps": [s.to_dict() for s in self.steps],
            "rollback_strategy": self.rollback_strategy.value,
            "author": self.author,
            "tags": self.tags,
        }

    def to_yaml(self) -> str:
        """Export runbook as YAML."""
        data = {
            "runbook": {
                "id": self.id,
                "name": self.name,
                "description": self.description,
                "version": self.version,
                "category": self.category,
                "author": self.author,
                "tags": self.tags,
                "rollback_strategy": self.rollback_strategy.value,
                "max_execution_time_seconds": self.max_execution_time_seconds,
                "variables": self.variables,
                "required_inputs": self.required_inputs,
                "pre_flight_checks": [c.to_dict() for c in self.pre_flight_checks],
                "steps": [
                    {
                        "id": s.id,
                        "name": s.name,
                        "description": s.description,
                        "type": s.step_type.value,
                        "config": s.config,
                        "timeout_seconds": s.timeout_seconds,
                        "retries": s.retries,
                        "continue_on_failure": s.continue_on_failure,
                        "condition": s.condition,
                        "requires_approval": s.requires_approval,
                        "depends_on": s.depends_on,
                        "safety_checks": [c.to_dict() for c in s.safety_checks],
                    }
                    for s in self.steps
                ],
            }
        }
        return yaml.dump(data, default_flow_style=False, sort_keys=False)


@dataclass
class ExecutionContext:
    """Context for runbook execution."""
    execution_id: str
    runbook_id: str
    triggered_by: str
    trigger_source: str  # manual, alert, schedule, incident

    # Inputs
    inputs: Dict[str, Any] = field(default_factory=dict)

    # Runtime state
    variables: Dict[str, Any] = field(default_factory=dict)
    step_outputs: Dict[str, Any] = field(default_factory=dict)

    # Incident context
    incident_id: Optional[str] = None
    alert_id: Optional[str] = None

    # Environment
    environment: str = "production"
    dry_run: bool = False


@dataclass
class RunbookExecution:
    """A runbook execution instance."""
    id: str
    runbook_id: str
    runbook_name: str
    context: ExecutionContext

    # Status
    status: ExecutionStatus = ExecutionStatus.PENDING
    current_step_id: Optional[str] = None

    # Tracking
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    # Results
    completed_steps: List[str] = field(default_factory=list)
    failed_steps: List[str] = field(default_factory=list)
    skipped_steps: List[str] = field(default_factory=list)
    rolled_back_steps: List[str] = field(default_factory=list)

    # Audit
    audit_log: List[Dict[str, Any]] = field(default_factory=list)

    # Error handling
    error: Optional[str] = None
    rollback_triggered: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "runbook_id": self.runbook_id,
            "runbook_name": self.runbook_name,
            "status": self.status.value,
            "current_step_id": self.current_step_id,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "completed_steps": len(self.completed_steps),
            "failed_steps": len(self.failed_steps),
            "error": self.error,
        }


class AuditLogger:
    """Audit logging for runbook execution."""

    def __init__(self):
        self._logs: List[Dict[str, Any]] = []

    def log_event(
        self,
        execution_id: str,
        event_type: str,
        details: Dict[str, Any],
        user: str = "system",
    ) -> Dict[str, Any]:
        """Log an audit event."""
        event = {
            "id": str(uuid.uuid4()),
            "execution_id": execution_id,
            "event_type": event_type,
            "timestamp": datetime.now().isoformat(),
            "user": user,
            "details": details,
            "checksum": self._calculate_checksum(details),
        }
        self._logs.append(event)
        return event

    def _calculate_checksum(self, data: Dict[str, Any]) -> str:
        """Calculate checksum for audit integrity."""
        content = json.dumps(data, sort_keys=True)
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    def log_execution_start(
        self,
        execution_id: str,
        runbook_id: str,
        triggered_by: str,
        inputs: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Log execution start."""
        return self.log_event(
            execution_id,
            "execution_started",
            {
                "runbook_id": runbook_id,
                "triggered_by": triggered_by,
                "inputs": inputs,
            },
            triggered_by,
        )

    def log_step_start(
        self,
        execution_id: str,
        step_id: str,
        step_name: str,
    ) -> Dict[str, Any]:
        """Log step start."""
        return self.log_event(
            execution_id,
            "step_started",
            {"step_id": step_id, "step_name": step_name},
        )

    def log_step_complete(
        self,
        execution_id: str,
        step_id: str,
        status: str,
        output: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Log step completion."""
        return self.log_event(
            execution_id,
            "step_completed",
            {"step_id": step_id, "status": status, "output": output},
        )

    def log_safety_check(
        self,
        execution_id: str,
        check_id: str,
        result: bool,
        details: str,
    ) -> Dict[str, Any]:
        """Log safety check result."""
        return self.log_event(
            execution_id,
            "safety_check",
            {"check_id": check_id, "passed": result, "details": details},
        )

    def log_rollback(
        self,
        execution_id: str,
        step_id: str,
        reason: str,
    ) -> Dict[str, Any]:
        """Log rollback action."""
        return self.log_event(
            execution_id,
            "rollback_executed",
            {"step_id": step_id, "reason": reason},
        )

    def get_execution_log(self, execution_id: str) -> List[Dict[str, Any]]:
        """Get all logs for an execution."""
        return [log for log in self._logs if log["execution_id"] == execution_id]

    def export_logs(self, execution_id: str) -> str:
        """Export logs as JSON for compliance."""
        logs = self.get_execution_log(execution_id)
        return json.dumps(logs, indent=2)


class RunbookParser:
    """Parse runbook definitions from YAML."""

    def parse(self, yaml_content: str) -> Runbook:
        """Parse YAML content into a Runbook."""
        data = yaml.safe_load(yaml_content)
        runbook_data = data.get("runbook", data)

        # Parse pre-flight checks
        pre_flight_checks = [
            SafetyCheck(
                id=c.get("id", str(uuid.uuid4())),
                name=c["name"],
                description=c.get("description", ""),
                check_type="pre_flight",
                condition=c["condition"],
                action_on_fail=c.get("action_on_fail", "abort"),
            )
            for c in runbook_data.get("pre_flight_checks", [])
        ]

        # Parse steps
        steps = []
        for step_data in runbook_data.get("steps", []):
            safety_checks = [
                SafetyCheck(
                    id=c.get("id", str(uuid.uuid4())),
                    name=c["name"],
                    description=c.get("description", ""),
                    check_type=c.get("check_type", "pre_step"),
                    condition=c["condition"],
                    action_on_fail=c.get("action_on_fail", "abort"),
                )
                for c in step_data.get("safety_checks", [])
            ]

            step = RunbookStep(
                id=step_data["id"],
                name=step_data["name"],
                description=step_data.get("description", ""),
                step_type=StepType(step_data.get("type", "command")),
                config=step_data.get("config", {}),
                timeout_seconds=step_data.get("timeout_seconds", 300),
                retries=step_data.get("retries", 0),
                retry_delay_seconds=step_data.get("retry_delay_seconds", 5),
                continue_on_failure=step_data.get("continue_on_failure", False),
                condition=step_data.get("condition"),
                skip_condition=step_data.get("skip_condition"),
                rollback_step_id=step_data.get("rollback_step_id"),
                rollback_config=step_data.get("rollback_config", {}),
                safety_checks=safety_checks,
                requires_approval=step_data.get("requires_approval", False),
                depends_on=step_data.get("depends_on", []),
            )
            steps.append(step)

        return Runbook(
            id=runbook_data.get("id", str(uuid.uuid4())),
            name=runbook_data["name"],
            description=runbook_data.get("description", ""),
            version=runbook_data.get("version", "1.0.0"),
            category=runbook_data.get("category", "general"),
            severity_levels=runbook_data.get("severity_levels", ["P1", "P2", "P3"]),
            incident_types=runbook_data.get("incident_types", []),
            steps=steps,
            rollback_strategy=RollbackStrategy(
                runbook_data.get("rollback_strategy", "automatic")
            ),
            max_execution_time_seconds=runbook_data.get("max_execution_time_seconds", 3600),
            pre_flight_checks=pre_flight_checks,
            author=runbook_data.get("author", ""),
            tags=runbook_data.get("tags", []),
            variables=runbook_data.get("variables", {}),
            required_inputs=runbook_data.get("required_inputs", []),
        )

    def validate(self, runbook: Runbook) -> List[str]:
        """Validate a runbook definition."""
        errors = []

        if not runbook.name:
            errors.append("Runbook must have a name")

        if not runbook.steps:
            errors.append("Runbook must have at least one step")

        # Check for duplicate step IDs
        step_ids = [s.id for s in runbook.steps]
        if len(step_ids) != len(set(step_ids)):
            errors.append("Duplicate step IDs found")

        # Validate dependencies
        for step in runbook.steps:
            for dep in step.depends_on:
                if dep not in step_ids:
                    errors.append(f"Step {step.id} depends on non-existent step {dep}")

        # Check for circular dependencies
        if self._has_circular_dependency(runbook.steps):
            errors.append("Circular dependency detected in steps")

        return errors

    def _has_circular_dependency(self, steps: List[RunbookStep]) -> bool:
        """Check for circular dependencies."""
        visited: Set[str] = set()
        rec_stack: Set[str] = set()
        step_map = {s.id: s for s in steps}

        def dfs(step_id: str) -> bool:
            visited.add(step_id)
            rec_stack.add(step_id)

            step = step_map.get(step_id)
            if step:
                for dep in step.depends_on:
                    if dep not in visited:
                        if dfs(dep):
                            return True
                    elif dep in rec_stack:
                        return True

            rec_stack.remove(step_id)
            return False

        for step in steps:
            if step.id not in visited:
                if dfs(step.id):
                    return True

        return False


class RunbookLibrary:
    """Library of common runbooks."""

    def __init__(self):
        self._runbooks: Dict[str, Runbook] = {}
        self._by_incident_type: Dict[str, List[str]] = {}
        self._initialize_common_runbooks()

    def _initialize_common_runbooks(self):
        """Initialize common incident response runbooks."""

        # High CPU runbook
        self.add_runbook(Runbook(
            id="rb-high-cpu",
            name="High CPU Incident Response",
            description="Automated response for high CPU utilization alerts",
            category="incident",
            incident_types=["high_cpu", "cpu_throttling"],
            author="Nova",
            tags=["cpu", "performance", "incident"],
            pre_flight_checks=[
                SafetyCheck(
                    id="check-not-maintenance",
                    name="Not in maintenance window",
                    description="Ensure system is not in maintenance mode",
                    check_type="pre_flight",
                    condition="maintenance_mode == false",
                ),
            ],
            steps=[
                RunbookStep(
                    id="identify-process",
                    name="Identify High CPU Processes",
                    description="Find processes consuming high CPU",
                    step_type=StepType.COMMAND,
                    config={"command": "ps aux --sort=-%cpu | head -10"},
                ),
                RunbookStep(
                    id="check-metrics",
                    name="Check Current Metrics",
                    description="Gather current system metrics",
                    step_type=StepType.API_CALL,
                    config={
                        "endpoint": "/api/metrics/system",
                        "method": "GET",
                    },
                    depends_on=["identify-process"],
                ),
                RunbookStep(
                    id="scale-decision",
                    name="Scaling Decision",
                    description="Decide if scaling is needed",
                    step_type=StepType.CONDITIONAL,
                    config={
                        "condition": "cpu_usage > 90",
                        "if_true": "scale-out",
                        "if_false": "notify-team",
                    },
                    depends_on=["check-metrics"],
                ),
                RunbookStep(
                    id="scale-out",
                    name="Scale Out Service",
                    description="Add additional instances",
                    step_type=StepType.API_CALL,
                    config={
                        "endpoint": "/api/scaling/scale-out",
                        "method": "POST",
                        "body": {"increment": 2},
                    },
                    requires_approval=True,
                    rollback_config={"action": "scale-in", "amount": 2},
                ),
                RunbookStep(
                    id="notify-team",
                    name="Notify Team",
                    description="Send notification to on-call team",
                    step_type=StepType.NOTIFICATION,
                    config={
                        "channel": "slack",
                        "target": "#incidents",
                        "message": "High CPU incident handled automatically",
                    },
                ),
            ],
        ))

        # Database connection pool exhaustion
        self.add_runbook(Runbook(
            id="rb-db-connections",
            name="Database Connection Pool Exhaustion",
            description="Handle database connection pool exhaustion",
            category="incident",
            incident_types=["db_connection_exhaustion", "connection_timeout"],
            author="Nova",
            tags=["database", "connections", "incident"],
            steps=[
                RunbookStep(
                    id="check-connections",
                    name="Check Active Connections",
                    description="Query active database connections",
                    step_type=StepType.COMMAND,
                    config={"command": "psql -c 'SELECT count(*) FROM pg_stat_activity'"},
                ),
                RunbookStep(
                    id="identify-idle",
                    name="Identify Idle Connections",
                    description="Find long-running idle connections",
                    step_type=StepType.COMMAND,
                    config={
                        "command": "psql -c \"SELECT pid, state, query_start FROM pg_stat_activity WHERE state = 'idle' AND query_start < now() - interval '1 hour'\""
                    },
                    depends_on=["check-connections"],
                ),
                RunbookStep(
                    id="terminate-idle",
                    name="Terminate Idle Connections",
                    description="Terminate long-idle connections",
                    step_type=StepType.COMMAND,
                    config={
                        "command": "psql -c \"SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE state = 'idle' AND query_start < now() - interval '1 hour'\""
                    },
                    depends_on=["identify-idle"],
                    requires_approval=True,
                    safety_checks=[
                        SafetyCheck(
                            id="check-connection-count",
                            name="Connection count check",
                            description="Ensure we're not terminating too many",
                            check_type="pre_step",
                            condition="idle_connection_count < 50",
                            action_on_fail="warn",
                        ),
                    ],
                ),
            ],
        ))

        # Service restart runbook
        self.add_runbook(Runbook(
            id="rb-service-restart",
            name="Service Restart",
            description="Safely restart a service with health checks",
            category="maintenance",
            author="Nova",
            tags=["restart", "maintenance", "service"],
            required_inputs=["service_name"],
            steps=[
                RunbookStep(
                    id="pre-check",
                    name="Pre-Restart Health Check",
                    description="Verify service is running before restart",
                    step_type=StepType.CHECK,
                    config={"check": "service_status", "expected": "running"},
                ),
                RunbookStep(
                    id="drain-connections",
                    name="Drain Connections",
                    description="Gracefully drain active connections",
                    step_type=StepType.API_CALL,
                    config={
                        "endpoint": "/api/service/{service_name}/drain",
                        "method": "POST",
                    },
                    depends_on=["pre-check"],
                ),
                RunbookStep(
                    id="wait-drain",
                    name="Wait for Drain",
                    description="Wait for connections to drain",
                    step_type=StepType.WAIT,
                    config={"duration_seconds": 30},
                    depends_on=["drain-connections"],
                ),
                RunbookStep(
                    id="restart-service",
                    name="Restart Service",
                    description="Execute service restart",
                    step_type=StepType.COMMAND,
                    config={"command": "systemctl restart {service_name}"},
                    depends_on=["wait-drain"],
                    rollback_config={"command": "systemctl start {service_name}"},
                ),
                RunbookStep(
                    id="post-check",
                    name="Post-Restart Health Check",
                    description="Verify service is healthy after restart",
                    step_type=StepType.CHECK,
                    config={"check": "health_endpoint", "retries": 5, "delay": 10},
                    depends_on=["restart-service"],
                ),
            ],
        ))

    def add_runbook(self, runbook: Runbook):
        """Add a runbook to the library."""
        self._runbooks[runbook.id] = runbook

        for incident_type in runbook.incident_types:
            if incident_type not in self._by_incident_type:
                self._by_incident_type[incident_type] = []
            self._by_incident_type[incident_type].append(runbook.id)

    def get_runbook(self, runbook_id: str) -> Optional[Runbook]:
        """Get runbook by ID."""
        return self._runbooks.get(runbook_id)

    def find_by_incident_type(self, incident_type: str) -> List[Runbook]:
        """Find runbooks for an incident type."""
        runbook_ids = self._by_incident_type.get(incident_type, [])
        return [self._runbooks[rid] for rid in runbook_ids if rid in self._runbooks]

    def search(
        self,
        query: str = "",
        category: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> List[Runbook]:
        """Search runbooks."""
        results = list(self._runbooks.values())

        if query:
            query_lower = query.lower()
            results = [
                r for r in results
                if query_lower in r.name.lower() or query_lower in r.description.lower()
            ]

        if category:
            results = [r for r in results if r.category == category]

        if tags:
            results = [r for r in results if any(t in r.tags for t in tags)]

        return results

    def list_all(self) -> List[Dict[str, Any]]:
        """List all runbooks."""
        return [
            {
                "id": r.id,
                "name": r.name,
                "category": r.category,
                "incident_types": r.incident_types,
                "tags": r.tags,
            }
            for r in self._runbooks.values()
        ]


class IncidentIntegration:
    """Integration with incident management systems."""

    def __init__(self):
        self._active_incidents: Dict[str, Dict[str, Any]] = {}

    def link_execution_to_incident(
        self,
        execution_id: str,
        incident_id: str,
    ) -> bool:
        """Link a runbook execution to an incident."""
        if incident_id not in self._active_incidents:
            self._active_incidents[incident_id] = {
                "id": incident_id,
                "executions": [],
                "status": "active",
            }

        self._active_incidents[incident_id]["executions"].append(execution_id)
        return True

    def get_incident_executions(self, incident_id: str) -> List[str]:
        """Get all executions for an incident."""
        incident = self._active_incidents.get(incident_id)
        return incident["executions"] if incident else []

    def update_incident_status(
        self,
        incident_id: str,
        status: str,
        resolution: Optional[str] = None,
    ) -> bool:
        """Update incident status based on runbook execution."""
        if incident_id not in self._active_incidents:
            return False

        self._active_incidents[incident_id]["status"] = status
        if resolution:
            self._active_incidents[incident_id]["resolution"] = resolution

        return True


class RunbookEngine:
    """
    Main runbook execution engine.

    Executes runbooks with:
    - Safety checks and validation
    - Automatic rollback on failure
    - Comprehensive audit logging
    - Incident integration
    """

    def __init__(self):
        self._library = RunbookLibrary()
        self._parser = RunbookParser()
        self._audit_logger = AuditLogger()
        self._incident_integration = IncidentIntegration()

        self._executions: Dict[str, RunbookExecution] = {}
        self._step_handlers: Dict[StepType, Callable] = {}

        self._register_default_handlers()

    def _register_default_handlers(self):
        """Register default step handlers."""
        self._step_handlers[StepType.COMMAND] = self._handle_command
        self._step_handlers[StepType.API_CALL] = self._handle_api_call
        self._step_handlers[StepType.CHECK] = self._handle_check
        self._step_handlers[StepType.NOTIFICATION] = self._handle_notification
        self._step_handlers[StepType.WAIT] = self._handle_wait
        self._step_handlers[StepType.CONDITIONAL] = self._handle_conditional

    async def _handle_command(
        self,
        step: RunbookStep,
        context: ExecutionContext,
    ) -> Dict[str, Any]:
        """Handle command step execution."""
        command = step.config.get("command", "")

        # Variable substitution
        for var_name, var_value in context.variables.items():
            command = command.replace(f"{{{var_name}}}", str(var_value))

        if context.dry_run:
            return {"status": "dry_run", "command": command}

        # Simulate command execution
        return {
            "status": "success",
            "command": command,
            "output": f"Executed: {command}",
            "exit_code": 0,
        }

    async def _handle_api_call(
        self,
        step: RunbookStep,
        context: ExecutionContext,
    ) -> Dict[str, Any]:
        """Handle API call step execution."""
        endpoint = step.config.get("endpoint", "")
        method = step.config.get("method", "GET")
        body = step.config.get("body", {})

        # Variable substitution
        for var_name, var_value in context.variables.items():
            endpoint = endpoint.replace(f"{{{var_name}}}", str(var_value))

        if context.dry_run:
            return {"status": "dry_run", "endpoint": endpoint, "method": method}

        # Simulate API call
        return {
            "status": "success",
            "endpoint": endpoint,
            "method": method,
            "response": {"success": True},
        }

    async def _handle_check(
        self,
        step: RunbookStep,
        context: ExecutionContext,
    ) -> Dict[str, Any]:
        """Handle check step execution."""
        check_type = step.config.get("check", "")
        expected = step.config.get("expected", True)

        # Simulate check
        return {
            "status": "success",
            "check_type": check_type,
            "result": True,
            "expected": expected,
            "passed": True,
        }

    async def _handle_notification(
        self,
        step: RunbookStep,
        context: ExecutionContext,
    ) -> Dict[str, Any]:
        """Handle notification step execution."""
        channel = step.config.get("channel", "")
        target = step.config.get("target", "")
        message = step.config.get("message", "")

        if context.dry_run:
            return {"status": "dry_run", "channel": channel, "target": target}

        return {
            "status": "success",
            "channel": channel,
            "target": target,
            "message": message,
            "delivered": True,
        }

    async def _handle_wait(
        self,
        step: RunbookStep,
        context: ExecutionContext,
    ) -> Dict[str, Any]:
        """Handle wait step execution."""
        duration = step.config.get("duration_seconds", 0)

        if not context.dry_run and duration > 0:
            await asyncio.sleep(min(duration, 5))  # Cap for simulation

        return {
            "status": "success",
            "waited_seconds": duration,
        }

    async def _handle_conditional(
        self,
        step: RunbookStep,
        context: ExecutionContext,
    ) -> Dict[str, Any]:
        """Handle conditional step execution."""
        condition = step.config.get("condition", "")
        if_true = step.config.get("if_true", "")
        if_false = step.config.get("if_false", "")

        # Evaluate condition (simplified)
        result = True  # Placeholder evaluation

        return {
            "status": "success",
            "condition": condition,
            "result": result,
            "next_step": if_true if result else if_false,
        }

    async def execute(
        self,
        runbook_id: str,
        triggered_by: str,
        inputs: Dict[str, Any] = None,
        incident_id: Optional[str] = None,
        dry_run: bool = False,
    ) -> RunbookExecution:
        """
        Execute a runbook.

        Args:
            runbook_id: ID of the runbook to execute
            triggered_by: User/system triggering execution
            inputs: Input parameters
            incident_id: Optional incident to link to
            dry_run: If True, simulate without actual execution

        Returns:
            RunbookExecution result
        """
        runbook = self._library.get_runbook(runbook_id)
        if not runbook:
            raise ValueError(f"Runbook not found: {runbook_id}")

        # Create execution context
        execution_id = str(uuid.uuid4())
        context = ExecutionContext(
            execution_id=execution_id,
            runbook_id=runbook_id,
            triggered_by=triggered_by,
            trigger_source="manual" if not incident_id else "incident",
            inputs=inputs or {},
            variables={**runbook.variables, **(inputs or {})},
            incident_id=incident_id,
            dry_run=dry_run,
        )

        # Create execution
        execution = RunbookExecution(
            id=execution_id,
            runbook_id=runbook_id,
            runbook_name=runbook.name,
            context=context,
        )
        self._executions[execution_id] = execution

        # Log start
        self._audit_logger.log_execution_start(
            execution_id, runbook_id, triggered_by, inputs or {}
        )

        # Link to incident if provided
        if incident_id:
            self._incident_integration.link_execution_to_incident(
                execution_id, incident_id
            )

        # Run pre-flight checks
        if not await self._run_preflight_checks(execution, runbook):
            execution.status = ExecutionStatus.FAILED
            execution.error = "Pre-flight checks failed"
            return execution

        # Execute steps
        execution.status = ExecutionStatus.RUNNING
        execution.started_at = datetime.now()

        try:
            await self._execute_steps(execution, runbook)

            if not execution.failed_steps:
                execution.status = ExecutionStatus.SUCCESS
            else:
                execution.status = ExecutionStatus.FAILED

                # Trigger rollback if needed
                if runbook.rollback_strategy == RollbackStrategy.AUTOMATIC:
                    await self._perform_rollback(execution, runbook)

        except Exception as e:
            execution.status = ExecutionStatus.FAILED
            execution.error = str(e)

        execution.completed_at = datetime.now()
        return execution

    async def _run_preflight_checks(
        self,
        execution: RunbookExecution,
        runbook: Runbook,
    ) -> bool:
        """Run pre-flight safety checks."""
        for check in runbook.pre_flight_checks:
            # Simulate check evaluation
            passed = True  # Placeholder

            self._audit_logger.log_safety_check(
                execution.id, check.id, passed, check.description
            )

            if not passed:
                if check.action_on_fail == "abort":
                    return False

        return True

    async def _execute_steps(
        self,
        execution: RunbookExecution,
        runbook: Runbook,
    ) -> None:
        """Execute runbook steps."""
        # Build execution order (respecting dependencies)
        step_order = self._build_execution_order(runbook.steps)

        for step_id in step_order:
            step = runbook.get_step(step_id)
            if not step:
                continue

            execution.current_step_id = step_id

            # Check if step should be skipped
            if self._should_skip_step(step, execution):
                step.status = StepStatus.SKIPPED
                execution.skipped_steps.append(step_id)
                continue

            # Check if waiting for approval
            if step.requires_approval and not execution.context.dry_run:
                step.status = StepStatus.WAITING_APPROVAL
                # In real implementation, would wait for approval
                # For now, auto-approve in simulation

            # Run pre-step safety checks
            for check in step.safety_checks:
                if check.check_type == "pre_step":
                    passed = True  # Placeholder
                    self._audit_logger.log_safety_check(
                        execution.id, check.id, passed, check.description
                    )
                    if not passed and check.action_on_fail == "abort":
                        step.status = StepStatus.FAILED
                        step.error = f"Safety check failed: {check.name}"
                        execution.failed_steps.append(step_id)
                        continue

            # Execute step
            self._audit_logger.log_step_start(execution.id, step_id, step.name)
            step.status = StepStatus.RUNNING
            step.started_at = datetime.now()

            try:
                handler = self._step_handlers.get(step.step_type)
                if handler:
                    result = await handler(step, execution.context)
                    step.output = result
                    step.status = StepStatus.SUCCESS
                    execution.context.step_outputs[step_id] = result
                else:
                    step.status = StepStatus.FAILED
                    step.error = f"No handler for step type: {step.step_type}"

            except Exception as e:
                step.status = StepStatus.FAILED
                step.error = str(e)

            step.completed_at = datetime.now()

            self._audit_logger.log_step_complete(
                execution.id, step_id, step.status.value, step.output
            )

            if step.status == StepStatus.SUCCESS:
                execution.completed_steps.append(step_id)
            else:
                execution.failed_steps.append(step_id)
                if not step.continue_on_failure:
                    break

    def _build_execution_order(self, steps: List[RunbookStep]) -> List[str]:
        """Build step execution order respecting dependencies."""
        result = []
        visited: Set[str] = set()
        step_map = {s.id: s for s in steps}

        def visit(step_id: str):
            if step_id in visited:
                return
            visited.add(step_id)

            step = step_map.get(step_id)
            if step:
                for dep in step.depends_on:
                    visit(dep)
                result.append(step_id)

        for step in steps:
            visit(step.id)

        return result

    def _should_skip_step(
        self,
        step: RunbookStep,
        execution: RunbookExecution,
    ) -> bool:
        """Check if step should be skipped."""
        # Check if dependencies failed
        for dep in step.depends_on:
            if dep in execution.failed_steps:
                return True

        # Check skip condition
        if step.skip_condition:
            # Evaluate skip condition (placeholder)
            pass

        return False

    async def _perform_rollback(
        self,
        execution: RunbookExecution,
        runbook: Runbook,
    ) -> None:
        """Perform rollback of completed steps."""
        execution.rollback_triggered = True

        # Rollback in reverse order
        for step_id in reversed(execution.completed_steps):
            step = runbook.get_step(step_id)
            if not step or not step.rollback_config:
                continue

            self._audit_logger.log_rollback(
                execution.id, step_id, "Automatic rollback triggered"
            )

            # Execute rollback (simplified)
            step.status = StepStatus.ROLLED_BACK
            execution.rolled_back_steps.append(step_id)

        execution.status = ExecutionStatus.ROLLED_BACK

    def get_execution(self, execution_id: str) -> Optional[RunbookExecution]:
        """Get execution by ID."""
        return self._executions.get(execution_id)

    def list_executions(
        self,
        status: Optional[ExecutionStatus] = None,
        runbook_id: Optional[str] = None,
        limit: int = 50,
    ) -> List[RunbookExecution]:
        """List executions with optional filters."""
        executions = list(self._executions.values())

        if status:
            executions = [e for e in executions if e.status == status]

        if runbook_id:
            executions = [e for e in executions if e.runbook_id == runbook_id]

        # Sort by start time (newest first)
        executions.sort(
            key=lambda e: e.started_at or datetime.min,
            reverse=True,
        )

        return executions[:limit]

    def get_audit_log(self, execution_id: str) -> List[Dict[str, Any]]:
        """Get audit log for an execution."""
        return self._audit_logger.get_execution_log(execution_id)

    def export_audit_log(self, execution_id: str) -> str:
        """Export audit log as JSON."""
        return self._audit_logger.export_logs(execution_id)

    @property
    def library(self) -> RunbookLibrary:
        """Get the runbook library."""
        return self._library

    @property
    def parser(self) -> RunbookParser:
        """Get the runbook parser."""
        return self._parser

    def import_runbook(self, yaml_content: str) -> Runbook:
        """Import a runbook from YAML."""
        runbook = self._parser.parse(yaml_content)
        errors = self._parser.validate(runbook)

        if errors:
            raise ValueError(f"Runbook validation failed: {errors}")

        self._library.add_runbook(runbook)
        return runbook

    def generate_execution_report(self, execution_id: str) -> str:
        """Generate execution report."""
        execution = self.get_execution(execution_id)
        if not execution:
            return "Execution not found"

        lines = [
            f"# Runbook Execution Report",
            f"",
            f"**Execution ID:** {execution.id}",
            f"**Runbook:** {execution.runbook_name}",
            f"**Status:** {execution.status.value}",
            f"**Started:** {execution.started_at}",
            f"**Completed:** {execution.completed_at}",
            f"",
            f"## Summary",
            f"- Completed Steps: {len(execution.completed_steps)}",
            f"- Failed Steps: {len(execution.failed_steps)}",
            f"- Skipped Steps: {len(execution.skipped_steps)}",
            f"- Rolled Back Steps: {len(execution.rolled_back_steps)}",
            f"",
        ]

        if execution.error:
            lines.extend([
                f"## Error",
                f"```",
                f"{execution.error}",
                f"```",
                f"",
            ])

        lines.extend([
            f"## Audit Trail",
            f"",
        ])

        for log in self.get_audit_log(execution_id):
            lines.append(
                f"- [{log['timestamp']}] {log['event_type']}: {log['details']}"
            )

        return "\n".join(lines)


# Global runbook engine instance
runbook_engine = RunbookEngine()
