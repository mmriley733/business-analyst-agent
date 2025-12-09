"""
Health Check Endpoints

Kubernetes-compatible health probes for liveness, readiness, and startup checks.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from enum import Enum
import asyncio


class HealthStatus(Enum):
    """Health check status."""
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    DEGRADED = "degraded"
    UNKNOWN = "unknown"


@dataclass
class HealthCheckResult:
    """Result of a health check."""
    name: str
    status: HealthStatus
    message: str = ""
    duration_ms: float = 0.0
    details: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "status": self.status.value,
            "message": self.message,
            "duration_ms": self.duration_ms,
            "details": self.details,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class HealthResponse:
    """Health endpoint response."""
    status: HealthStatus
    checks: List[HealthCheckResult] = field(default_factory=list)
    version: str = "1.0.0"
    uptime_seconds: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "status": self.status.value,
            "checks": [c.to_dict() for c in self.checks],
            "version": self.version,
            "uptime_seconds": self.uptime_seconds,
            "timestamp": datetime.now().isoformat(),
        }


class HealthCheck:
    """Individual health check."""

    def __init__(
        self,
        name: str,
        check_fn: Callable[[], Any],
        timeout_seconds: float = 5.0,
        critical: bool = True
    ):
        self.name = name
        self.check_fn = check_fn
        self.timeout_seconds = timeout_seconds
        self.critical = critical

    async def execute(self) -> HealthCheckResult:
        """Execute the health check."""
        start = datetime.now()

        try:
            if asyncio.iscoroutinefunction(self.check_fn):
                result = await asyncio.wait_for(
                    self.check_fn(),
                    timeout=self.timeout_seconds
                )
            else:
                result = self.check_fn()

            duration = (datetime.now() - start).total_seconds() * 1000

            if isinstance(result, bool):
                status = HealthStatus.HEALTHY if result else HealthStatus.UNHEALTHY
                message = "Check passed" if result else "Check failed"
                details = {}
            elif isinstance(result, dict):
                status = HealthStatus.HEALTHY
                message = result.get("message", "Check passed")
                details = result
            else:
                status = HealthStatus.HEALTHY
                message = str(result) if result else "Check passed"
                details = {}

            return HealthCheckResult(
                name=self.name,
                status=status,
                message=message,
                duration_ms=duration,
                details=details
            )

        except asyncio.TimeoutError:
            duration = (datetime.now() - start).total_seconds() * 1000
            return HealthCheckResult(
                name=self.name,
                status=HealthStatus.UNHEALTHY,
                message=f"Check timed out after {self.timeout_seconds}s",
                duration_ms=duration
            )

        except Exception as e:
            duration = (datetime.now() - start).total_seconds() * 1000
            return HealthCheckResult(
                name=self.name,
                status=HealthStatus.UNHEALTHY,
                message=str(e),
                duration_ms=duration
            )


class HealthManager:
    """
    Manage health checks for the application.

    Provides Kubernetes-compatible endpoints:
    - /health/live - Liveness probe (is the app running?)
    - /health/ready - Readiness probe (can the app handle traffic?)
    - /health/startup - Startup probe (has the app finished initializing?)
    """

    def __init__(self):
        self.start_time = datetime.now()
        self.startup_complete = False
        self.liveness_checks: List[HealthCheck] = []
        self.readiness_checks: List[HealthCheck] = []
        self.startup_checks: List[HealthCheck] = []

    def register_liveness_check(
        self,
        name: str,
        check_fn: Callable,
        timeout_seconds: float = 5.0
    ) -> None:
        """Register a liveness check."""
        self.liveness_checks.append(
            HealthCheck(name, check_fn, timeout_seconds, critical=True)
        )

    def register_readiness_check(
        self,
        name: str,
        check_fn: Callable,
        timeout_seconds: float = 5.0,
        critical: bool = True
    ) -> None:
        """Register a readiness check."""
        self.readiness_checks.append(
            HealthCheck(name, check_fn, timeout_seconds, critical)
        )

    def register_startup_check(
        self,
        name: str,
        check_fn: Callable,
        timeout_seconds: float = 30.0
    ) -> None:
        """Register a startup check."""
        self.startup_checks.append(
            HealthCheck(name, check_fn, timeout_seconds, critical=True)
        )

    def mark_startup_complete(self) -> None:
        """Mark application startup as complete."""
        self.startup_complete = True

    @property
    def uptime_seconds(self) -> float:
        """Get application uptime in seconds."""
        return (datetime.now() - self.start_time).total_seconds()

    async def _run_checks(
        self,
        checks: List[HealthCheck]
    ) -> tuple[HealthStatus, List[HealthCheckResult]]:
        """Run a list of health checks."""
        if not checks:
            return HealthStatus.HEALTHY, []

        results = await asyncio.gather(*[c.execute() for c in checks])
        results = list(results)

        # Determine overall status
        critical_failed = any(
            r.status == HealthStatus.UNHEALTHY
            for r, c in zip(results, checks)
            if c.critical
        )

        if critical_failed:
            overall = HealthStatus.UNHEALTHY
        elif any(r.status == HealthStatus.DEGRADED for r in results):
            overall = HealthStatus.DEGRADED
        elif any(r.status == HealthStatus.UNHEALTHY for r in results):
            overall = HealthStatus.DEGRADED
        else:
            overall = HealthStatus.HEALTHY

        return overall, results

    async def check_liveness(self) -> HealthResponse:
        """
        Liveness probe - Is the application running?

        If this fails, Kubernetes will restart the container.
        Should only check if the app process is alive and responsive.
        """
        status, results = await self._run_checks(self.liveness_checks)

        # Basic liveness - app is responding
        if not results:
            status = HealthStatus.HEALTHY
            results = [HealthCheckResult(
                name="process",
                status=HealthStatus.HEALTHY,
                message="Process is running"
            )]

        return HealthResponse(
            status=status,
            checks=results,
            uptime_seconds=self.uptime_seconds
        )

    async def check_readiness(self) -> HealthResponse:
        """
        Readiness probe - Can the application handle traffic?

        If this fails, Kubernetes will stop sending traffic to this pod.
        Should check dependencies like database, message queue, etc.
        """
        status, results = await self._run_checks(self.readiness_checks)

        return HealthResponse(
            status=status,
            checks=results,
            uptime_seconds=self.uptime_seconds
        )

    async def check_startup(self) -> HealthResponse:
        """
        Startup probe - Has the application finished starting?

        Kubernetes won't run liveness/readiness checks until startup succeeds.
        Should check initialization tasks like migrations, cache warming, etc.
        """
        if self.startup_complete:
            return HealthResponse(
                status=HealthStatus.HEALTHY,
                checks=[HealthCheckResult(
                    name="startup",
                    status=HealthStatus.HEALTHY,
                    message="Startup complete"
                )],
                uptime_seconds=self.uptime_seconds
            )

        status, results = await self._run_checks(self.startup_checks)

        if status == HealthStatus.HEALTHY:
            self.mark_startup_complete()

        return HealthResponse(
            status=status,
            checks=results,
            uptime_seconds=self.uptime_seconds
        )

    async def full_health_check(self) -> HealthResponse:
        """Run all health checks and return comprehensive status."""
        all_checks = (
            self.liveness_checks +
            self.readiness_checks +
            self.startup_checks
        )

        status, results = await self._run_checks(all_checks)

        return HealthResponse(
            status=status,
            checks=results,
            uptime_seconds=self.uptime_seconds
        )


# Common health check functions

async def check_database(pool) -> Dict[str, Any]:
    """Check database connectivity."""
    async with pool.acquire() as conn:
        result = await conn.fetchval("SELECT 1")
        return {
            "connected": result == 1,
            "message": "Database connection successful"
        }


async def check_nats(client) -> Dict[str, Any]:
    """Check NATS connectivity."""
    if client.is_connected:
        return {
            "connected": True,
            "message": "NATS connection active"
        }
    return {
        "connected": False,
        "message": "NATS not connected"
    }


async def check_redis(client) -> Dict[str, Any]:
    """Check Redis connectivity."""
    pong = await client.ping()
    return {
        "connected": pong,
        "message": "Redis connection successful" if pong else "Redis ping failed"
    }


def check_disk_space(path: str = "/", min_free_gb: float = 1.0) -> Dict[str, Any]:
    """Check available disk space."""
    import shutil
    total, used, free = shutil.disk_usage(path)
    free_gb = free / (1024 ** 3)
    return {
        "path": path,
        "free_gb": round(free_gb, 2),
        "total_gb": round(total / (1024 ** 3), 2),
        "healthy": free_gb >= min_free_gb,
        "message": f"{free_gb:.2f}GB free" if free_gb >= min_free_gb else f"Low disk space: {free_gb:.2f}GB"
    }


def check_memory(max_percent: float = 90.0) -> Dict[str, Any]:
    """Check memory usage."""
    import os
    try:
        with open('/proc/meminfo', 'r') as f:
            lines = f.readlines()
            mem_total = int(lines[0].split()[1])
            mem_available = int(lines[2].split()[1])
            used_percent = (1 - mem_available / mem_total) * 100
            return {
                "used_percent": round(used_percent, 2),
                "healthy": used_percent < max_percent,
                "message": f"Memory usage: {used_percent:.1f}%"
            }
    except Exception:
        return {
            "used_percent": 0,
            "healthy": True,
            "message": "Memory check not available"
        }


# Global health manager instance
health_manager = HealthManager()
