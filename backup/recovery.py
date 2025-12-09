"""
Disaster Recovery
Owner: Dev (Coder Agent)

Disaster recovery planning and failover.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from .models import (
    RecoveryPlan,
    DisasterScenario,
    Backup,
    BackupStatus,
)
from .manager import BackupManager

logger = logging.getLogger(__name__)


class SystemHealth(str, Enum):
    """System health states."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


class FailoverState(str, Enum):
    """Failover states."""
    NORMAL = "normal"
    FAILING_OVER = "failing_over"
    FAILED_OVER = "failed_over"
    FAILING_BACK = "failing_back"


@dataclass
class HealthCheck:
    """Health check result."""
    service_name: str = ""
    is_healthy: bool = True
    status: SystemHealth = SystemHealth.HEALTHY
    latency_ms: float = 0.0
    last_checked: datetime = field(default_factory=datetime.utcnow)
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class FailoverConfig:
    """Failover configuration."""
    id: str = ""
    name: str = ""

    # Endpoints
    primary_endpoint: str = ""
    secondary_endpoint: str = ""

    # Health checks
    health_check_interval_seconds: int = 30
    unhealthy_threshold: int = 3
    healthy_threshold: int = 2

    # Failover settings
    auto_failover: bool = True
    failover_timeout_seconds: int = 60
    cooldown_seconds: int = 300  # Prevent flapping

    # State
    current_state: FailoverState = FailoverState.NORMAL
    last_failover_at: Optional[datetime] = None


class HealthChecker:
    """
    Monitors system health.
    """

    def __init__(self):
        self._checks: Dict[str, Callable[[], HealthCheck]] = {}
        self._results: Dict[str, List[HealthCheck]] = {}
        self._thresholds: Dict[str, int] = {}

    def register_check(
        self,
        name: str,
        check_fn: Callable[[], HealthCheck],
        unhealthy_threshold: int = 3,
    ):
        """Register a health check."""
        self._checks[name] = check_fn
        self._results[name] = []
        self._thresholds[name] = unhealthy_threshold

    async def run_check(self, name: str) -> HealthCheck:
        """Run a health check."""
        if name not in self._checks:
            return HealthCheck(
                service_name=name,
                is_healthy=False,
                status=SystemHealth.UNKNOWN,
                error="Check not registered",
            )

        try:
            start = datetime.utcnow()
            check_fn = self._checks[name]

            # Run check
            if asyncio.iscoroutinefunction(check_fn):
                result = await check_fn()
            else:
                result = check_fn()

            result.latency_ms = (datetime.utcnow() - start).total_seconds() * 1000
            result.service_name = name

        except Exception as e:
            result = HealthCheck(
                service_name=name,
                is_healthy=False,
                status=SystemHealth.UNHEALTHY,
                error=str(e),
            )

        # Store result
        self._results[name].append(result)
        self._results[name] = self._results[name][-10:]  # Keep last 10

        return result

    async def run_all_checks(self) -> Dict[str, HealthCheck]:
        """Run all registered health checks."""
        results = {}

        for name in self._checks:
            results[name] = await self.run_check(name)

        return results

    def get_overall_health(self) -> SystemHealth:
        """Get overall system health."""
        if not self._results:
            return SystemHealth.UNKNOWN

        statuses = []
        for name, checks in self._results.items():
            if checks:
                latest = checks[-1]
                statuses.append(latest.status)

        if not statuses:
            return SystemHealth.UNKNOWN

        if all(s == SystemHealth.HEALTHY for s in statuses):
            return SystemHealth.HEALTHY
        elif any(s == SystemHealth.CRITICAL for s in statuses):
            return SystemHealth.CRITICAL
        elif any(s == SystemHealth.UNHEALTHY for s in statuses):
            return SystemHealth.UNHEALTHY
        else:
            return SystemHealth.DEGRADED

    def is_service_healthy(self, name: str) -> bool:
        """Check if specific service is healthy."""
        if name not in self._results or not self._results[name]:
            return False

        threshold = self._thresholds.get(name, 3)
        recent = self._results[name][-threshold:]

        # Service is healthy if majority of recent checks passed
        healthy_count = sum(1 for r in recent if r.is_healthy)
        return healthy_count > len(recent) // 2

    def get_health_summary(self) -> Dict[str, Any]:
        """Get health summary."""
        summary = {
            "overall": self.get_overall_health().value,
            "services": {},
        }

        for name, checks in self._results.items():
            if checks:
                latest = checks[-1]
                summary["services"][name] = {
                    "healthy": latest.is_healthy,
                    "status": latest.status.value,
                    "latency_ms": latest.latency_ms,
                    "last_checked": latest.last_checked.isoformat(),
                }

        return summary


class FailoverHandler:
    """
    Handles failover between primary and secondary systems.
    """

    def __init__(
        self,
        health_checker: HealthChecker,
        backup_manager: BackupManager = None,
    ):
        self.health_checker = health_checker
        self.backup_manager = backup_manager

        self._configs: Dict[str, FailoverConfig] = {}
        self._failure_counts: Dict[str, int] = {}
        self._on_failover: Optional[Callable[[FailoverConfig], None]] = None
        self._on_failback: Optional[Callable[[FailoverConfig], None]] = None

    def add_config(self, config: FailoverConfig):
        """Add failover configuration."""
        self._configs[config.id] = config
        self._failure_counts[config.id] = 0

    def get_config(self, config_id: str) -> Optional[FailoverConfig]:
        """Get failover config."""
        return self._configs.get(config_id)

    async def check_and_failover(
        self,
        config_id: str,
    ) -> Dict[str, Any]:
        """Check health and failover if needed."""
        config = self._configs.get(config_id)
        if not config:
            return {"error": "Config not found"}

        # Check primary health
        primary_healthy = self.health_checker.is_service_healthy(config.primary_endpoint)

        result = {
            "config_id": config_id,
            "primary_healthy": primary_healthy,
            "current_state": config.current_state.value,
            "action": None,
        }

        if config.current_state == FailoverState.NORMAL:
            if not primary_healthy:
                self._failure_counts[config_id] += 1

                if self._failure_counts[config_id] >= config.unhealthy_threshold:
                    if config.auto_failover:
                        await self._execute_failover(config)
                        result["action"] = "failover_started"
                    else:
                        result["action"] = "failover_recommended"
            else:
                self._failure_counts[config_id] = 0

        elif config.current_state == FailoverState.FAILED_OVER:
            if primary_healthy:
                # Could failback
                result["action"] = "failback_available"

        return result

    async def _execute_failover(self, config: FailoverConfig):
        """Execute failover."""
        logger.warning(f"Executing failover for {config.name}")

        config.current_state = FailoverState.FAILING_OVER

        try:
            # Would implement actual failover logic here
            # - Update DNS/load balancer
            # - Switch connections
            # - Verify secondary is ready

            await asyncio.sleep(1)  # Simulate failover time

            config.current_state = FailoverState.FAILED_OVER
            config.last_failover_at = datetime.utcnow()

            if self._on_failover:
                self._on_failover(config)

            logger.info(f"Failover completed for {config.name}")

        except Exception as e:
            logger.error(f"Failover failed: {e}")
            config.current_state = FailoverState.NORMAL

    async def failback(self, config_id: str) -> Dict[str, Any]:
        """Failback to primary."""
        config = self._configs.get(config_id)
        if not config:
            return {"error": "Config not found"}

        if config.current_state != FailoverState.FAILED_OVER:
            return {"error": "Not in failed over state"}

        # Check cooldown
        if config.last_failover_at:
            elapsed = (datetime.utcnow() - config.last_failover_at).total_seconds()
            if elapsed < config.cooldown_seconds:
                return {
                    "error": "Cooldown period active",
                    "seconds_remaining": config.cooldown_seconds - elapsed,
                }

        # Verify primary is healthy
        primary_healthy = self.health_checker.is_service_healthy(config.primary_endpoint)
        if not primary_healthy:
            return {"error": "Primary not healthy"}

        config.current_state = FailoverState.FAILING_BACK

        try:
            # Execute failback
            await asyncio.sleep(1)  # Simulate failback time

            config.current_state = FailoverState.NORMAL
            self._failure_counts[config_id] = 0

            if self._on_failback:
                self._on_failback(config)

            logger.info(f"Failback completed for {config.name}")

            return {"success": True}

        except Exception as e:
            logger.error(f"Failback failed: {e}")
            config.current_state = FailoverState.FAILED_OVER
            return {"error": str(e)}

    def get_failover_status(self) -> Dict[str, Any]:
        """Get status of all failover configs."""
        return {
            config_id: {
                "name": config.name,
                "state": config.current_state.value,
                "primary": config.primary_endpoint,
                "secondary": config.secondary_endpoint,
                "failure_count": self._failure_counts.get(config_id, 0),
                "last_failover": config.last_failover_at.isoformat() if config.last_failover_at else None,
            }
            for config_id, config in self._configs.items()
        }


class RecoveryManager:
    """
    Manages disaster recovery plans.
    """

    def __init__(
        self,
        backup_manager: BackupManager,
        health_checker: HealthChecker,
        failover_handler: FailoverHandler,
    ):
        self.backup_manager = backup_manager
        self.health_checker = health_checker
        self.failover_handler = failover_handler

        self._plans: Dict[str, RecoveryPlan] = {}
        self._active_recoveries: Dict[str, Dict[str, Any]] = {}

    def create_plan(
        self,
        name: str,
        description: str = "",
        rto_minutes: int = 60,
        rpo_minutes: int = 15,
    ) -> RecoveryPlan:
        """Create a recovery plan."""
        import uuid

        plan = RecoveryPlan(
            id=str(uuid.uuid4()),
            name=name,
            description=description,
            rto_minutes=rto_minutes,
            rpo_minutes=rpo_minutes,
        )

        self._plans[plan.id] = plan
        logger.info(f"Created recovery plan: {name}")

        return plan

    def get_plan(self, plan_id: str) -> Optional[RecoveryPlan]:
        """Get recovery plan."""
        return self._plans.get(plan_id)

    def list_plans(self) -> List[RecoveryPlan]:
        """List all recovery plans."""
        return list(self._plans.values())

    def add_scenario(
        self,
        plan_id: str,
        scenario: DisasterScenario,
    ):
        """Add scenario to plan."""
        plan = self._plans.get(plan_id)
        if plan:
            plan.scenarios.append(scenario)

    async def execute_plan(
        self,
        plan_id: str,
        scenario_id: str = None,
    ) -> Dict[str, Any]:
        """Execute a recovery plan."""
        plan = self._plans.get(plan_id)
        if not plan:
            return {"error": "Plan not found"}

        import uuid
        execution_id = str(uuid.uuid4())

        self._active_recoveries[execution_id] = {
            "plan_id": plan_id,
            "started_at": datetime.utcnow(),
            "status": "in_progress",
            "steps_completed": [],
        }

        try:
            # Execute detection steps
            for step in plan.detection_steps:
                logger.info(f"Detection: {step}")
                self._active_recoveries[execution_id]["steps_completed"].append({
                    "phase": "detection",
                    "step": step,
                    "completed_at": datetime.utcnow().isoformat(),
                })

            # Execute response steps
            for step in plan.response_steps:
                logger.info(f"Response: {step}")
                self._active_recoveries[execution_id]["steps_completed"].append({
                    "phase": "response",
                    "step": step,
                    "completed_at": datetime.utcnow().isoformat(),
                })

            # Execute recovery steps
            for step in plan.recovery_steps:
                logger.info(f"Recovery: {step}")
                self._active_recoveries[execution_id]["steps_completed"].append({
                    "phase": "recovery",
                    "step": step,
                    "completed_at": datetime.utcnow().isoformat(),
                })

            # Execute validation steps
            for step in plan.validation_steps:
                logger.info(f"Validation: {step}")
                self._active_recoveries[execution_id]["steps_completed"].append({
                    "phase": "validation",
                    "step": step,
                    "completed_at": datetime.utcnow().isoformat(),
                })

            self._active_recoveries[execution_id]["status"] = "completed"
            self._active_recoveries[execution_id]["completed_at"] = datetime.utcnow()

            return {
                "execution_id": execution_id,
                "status": "completed",
                "steps_completed": len(self._active_recoveries[execution_id]["steps_completed"]),
            }

        except Exception as e:
            self._active_recoveries[execution_id]["status"] = "failed"
            self._active_recoveries[execution_id]["error"] = str(e)
            return {"error": str(e)}

    async def test_plan(
        self,
        plan_id: str,
        dry_run: bool = True,
    ) -> Dict[str, Any]:
        """Test a recovery plan."""
        plan = self._plans.get(plan_id)
        if not plan:
            return {"error": "Plan not found"}

        test_result = {
            "plan_id": plan_id,
            "tested_at": datetime.utcnow().isoformat(),
            "dry_run": dry_run,
            "results": [],
        }

        # Test backup availability
        for target in self.backup_manager.list_targets():
            backups = self.backup_manager.list_backups(
                target_id=target.id,
                status=BackupStatus.COMPLETED,
                limit=1,
            )

            backup_available = len(backups) > 0
            backup_age = None

            if backup_available and backups[0].completed_at:
                backup_age = (datetime.utcnow() - backups[0].completed_at).total_seconds() / 60

            test_result["results"].append({
                "check": f"backup_available_{target.id}",
                "passed": backup_available,
                "details": {
                    "target": target.name,
                    "backup_age_minutes": backup_age,
                    "within_rpo": backup_age <= plan.rpo_minutes if backup_age else False,
                },
            })

        # Test health checks
        health = await self.health_checker.run_all_checks()
        for name, check in health.items():
            test_result["results"].append({
                "check": f"health_{name}",
                "passed": check.is_healthy,
                "details": {
                    "status": check.status.value,
                    "latency_ms": check.latency_ms,
                },
            })

        # Update plan
        plan.last_tested_at = datetime.utcnow()
        plan.test_results = test_result

        passed = all(r["passed"] for r in test_result["results"])
        test_result["overall_passed"] = passed

        return test_result

    def get_recovery_status(self) -> Dict[str, Any]:
        """Get recovery status."""
        return {
            "plans": [p.to_dict() for p in self._plans.values()],
            "active_recoveries": len([
                r for r in self._active_recoveries.values()
                if r["status"] == "in_progress"
            ]),
            "health": self.health_checker.get_health_summary(),
            "failover": self.failover_handler.get_failover_status(),
        }

    def get_rto_rpo_status(self) -> Dict[str, Any]:
        """Get RTO/RPO compliance status."""
        status = {
            "plans": [],
            "backup_coverage": {},
        }

        for plan in self._plans.values():
            plan_status = {
                "plan_name": plan.name,
                "rto_minutes": plan.rto_minutes,
                "rpo_minutes": plan.rpo_minutes,
                "rpo_compliant": True,
                "backup_ages": {},
            }

            # Check backup ages against RPO
            for target in self.backup_manager.list_targets():
                backups = self.backup_manager.list_backups(
                    target_id=target.id,
                    status=BackupStatus.COMPLETED,
                    limit=1,
                )

                if backups and backups[0].completed_at:
                    age_minutes = (datetime.utcnow() - backups[0].completed_at).total_seconds() / 60
                    plan_status["backup_ages"][target.id] = age_minutes

                    if age_minutes > plan.rpo_minutes:
                        plan_status["rpo_compliant"] = False

            status["plans"].append(plan_status)

        return status
