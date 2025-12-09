"""
Health Checks & Readiness Probes
Owner: Nova (SRE Agent)

Comprehensive health check system for agents and services.
Supports Kubernetes-style liveness and readiness probes.
"""

import asyncio
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
import threading


class HealthStatus(Enum):
    """Health status levels."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


@dataclass
class HealthCheckResult:
    """Result of a health check."""
    name: str
    status: HealthStatus
    message: str = ""
    details: Dict[str, Any] = field(default_factory=dict)
    duration_ms: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "status": self.status.value,
            "message": self.message,
            "details": self.details,
            "duration_ms": round(self.duration_ms, 2),
            "timestamp": self.timestamp.isoformat(),
        }


class HealthCheck(ABC):
    """
    Base class for health checks.

    Implement check() to create custom health checks.
    """

    def __init__(self, name: str, timeout_seconds: float = 5.0, critical: bool = True):
        """
        Initialize health check.

        Args:
            name: Name of the health check
            timeout_seconds: Timeout for the check
            critical: If True, failure makes overall health UNHEALTHY
        """
        self.name = name
        self.timeout_seconds = timeout_seconds
        self.critical = critical
        self._last_result: Optional[HealthCheckResult] = None

    @abstractmethod
    def check(self) -> HealthCheckResult:
        """
        Perform the health check.

        Returns:
            HealthCheckResult with status and details
        """
        pass

    def execute(self) -> HealthCheckResult:
        """Execute the health check with timing and error handling."""
        start_time = time.time()
        try:
            result = self.check()
            result.duration_ms = (time.time() - start_time) * 1000
            self._last_result = result
            return result
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            result = HealthCheckResult(
                name=self.name,
                status=HealthStatus.UNHEALTHY,
                message=f"Health check failed: {str(e)}",
                details={"error": str(e), "error_type": type(e).__name__},
                duration_ms=duration_ms,
            )
            self._last_result = result
            return result

    @property
    def last_result(self) -> Optional[HealthCheckResult]:
        """Get the last health check result."""
        return self._last_result


class LivenessProbe(HealthCheck):
    """
    Liveness probe - answers "Is the process running?"

    If liveness fails, the service should be restarted.
    Keep these checks simple and fast.
    """

    def __init__(
        self,
        name: str = "liveness",
        check_func: Optional[Callable[[], bool]] = None,
    ):
        super().__init__(name, timeout_seconds=1.0, critical=True)
        self._check_func = check_func

    def check(self) -> HealthCheckResult:
        """Check if the process is alive."""
        if self._check_func:
            try:
                is_alive = self._check_func()
                if is_alive:
                    return HealthCheckResult(
                        name=self.name,
                        status=HealthStatus.HEALTHY,
                        message="Process is alive",
                    )
                else:
                    return HealthCheckResult(
                        name=self.name,
                        status=HealthStatus.UNHEALTHY,
                        message="Process liveness check failed",
                    )
            except Exception as e:
                return HealthCheckResult(
                    name=self.name,
                    status=HealthStatus.UNHEALTHY,
                    message=f"Liveness check error: {str(e)}",
                )

        # Default: if we can execute this code, we're alive
        return HealthCheckResult(
            name=self.name,
            status=HealthStatus.HEALTHY,
            message="Process is alive",
            details={"pid": threading.current_thread().ident},
        )


class ReadinessProbe(HealthCheck):
    """
    Readiness probe - answers "Can the service handle traffic?"

    If readiness fails, traffic should be diverted away.
    Can include dependency checks.
    """

    def __init__(
        self,
        name: str = "readiness",
        dependencies: List['HealthCheck'] = None,
        ready_check: Optional[Callable[[], bool]] = None,
    ):
        super().__init__(name, timeout_seconds=5.0, critical=True)
        self._dependencies = dependencies or []
        self._ready_check = ready_check
        self._is_ready = True

    def add_dependency(self, check: 'HealthCheck'):
        """Add a dependency health check."""
        self._dependencies.append(check)

    def set_ready(self, ready: bool):
        """Manually set readiness state."""
        self._is_ready = ready

    def check(self) -> HealthCheckResult:
        """Check if the service is ready to handle traffic."""
        details = {"dependencies": {}}
        all_healthy = True
        messages = []

        # Check manual ready flag
        if not self._is_ready:
            return HealthCheckResult(
                name=self.name,
                status=HealthStatus.UNHEALTHY,
                message="Service manually marked as not ready",
            )

        # Check custom ready function
        if self._ready_check:
            try:
                if not self._ready_check():
                    return HealthCheckResult(
                        name=self.name,
                        status=HealthStatus.UNHEALTHY,
                        message="Readiness check returned false",
                    )
            except Exception as e:
                return HealthCheckResult(
                    name=self.name,
                    status=HealthStatus.UNHEALTHY,
                    message=f"Readiness check error: {str(e)}",
                )

        # Check dependencies
        for dep in self._dependencies:
            result = dep.execute()
            details["dependencies"][dep.name] = result.status.value

            if result.status == HealthStatus.UNHEALTHY:
                if dep.critical:
                    all_healthy = False
                messages.append(f"{dep.name}: {result.message}")
            elif result.status == HealthStatus.DEGRADED:
                messages.append(f"{dep.name}: degraded")

        if all_healthy:
            return HealthCheckResult(
                name=self.name,
                status=HealthStatus.HEALTHY,
                message="Service is ready",
                details=details,
            )
        else:
            return HealthCheckResult(
                name=self.name,
                status=HealthStatus.UNHEALTHY,
                message="; ".join(messages) if messages else "Dependencies unhealthy",
                details=details,
            )


class DependencyHealthCheck(HealthCheck):
    """
    Health check for external dependencies (DB, NATS, APIs, etc.)
    """

    def __init__(
        self,
        name: str,
        check_func: Callable[[], bool],
        timeout_seconds: float = 5.0,
        critical: bool = True,
    ):
        """
        Initialize dependency health check.

        Args:
            name: Name of the dependency
            check_func: Function that returns True if healthy
            timeout_seconds: Timeout for the check
            critical: If True, failure affects overall health
        """
        super().__init__(name, timeout_seconds, critical)
        self._check_func = check_func

    def check(self) -> HealthCheckResult:
        """Check dependency health."""
        try:
            is_healthy = self._check_func()
            if is_healthy:
                return HealthCheckResult(
                    name=self.name,
                    status=HealthStatus.HEALTHY,
                    message=f"{self.name} is healthy",
                )
            else:
                return HealthCheckResult(
                    name=self.name,
                    status=HealthStatus.UNHEALTHY,
                    message=f"{self.name} check returned false",
                )
        except Exception as e:
            return HealthCheckResult(
                name=self.name,
                status=HealthStatus.UNHEALTHY,
                message=f"{self.name} error: {str(e)}",
                details={"error": str(e)},
            )


class MemoryHealthCheck(HealthCheck):
    """Check memory usage."""

    def __init__(self, threshold_percent: float = 90.0):
        super().__init__("memory", timeout_seconds=1.0, critical=False)
        self.threshold_percent = threshold_percent

    def check(self) -> HealthCheckResult:
        """Check memory usage."""
        try:
            import psutil
            memory = psutil.virtual_memory()
            percent_used = memory.percent

            details = {
                "total_gb": round(memory.total / (1024**3), 2),
                "available_gb": round(memory.available / (1024**3), 2),
                "percent_used": percent_used,
                "threshold": self.threshold_percent,
            }

            if percent_used > self.threshold_percent:
                return HealthCheckResult(
                    name=self.name,
                    status=HealthStatus.DEGRADED,
                    message=f"Memory usage high: {percent_used:.1f}%",
                    details=details,
                )

            return HealthCheckResult(
                name=self.name,
                status=HealthStatus.HEALTHY,
                message=f"Memory OK: {percent_used:.1f}%",
                details=details,
            )
        except ImportError:
            return HealthCheckResult(
                name=self.name,
                status=HealthStatus.UNKNOWN,
                message="psutil not available",
            )


class DiskHealthCheck(HealthCheck):
    """Check disk usage."""

    def __init__(self, path: str = "/", threshold_percent: float = 90.0):
        super().__init__("disk", timeout_seconds=1.0, critical=False)
        self.path = path
        self.threshold_percent = threshold_percent

    def check(self) -> HealthCheckResult:
        """Check disk usage."""
        try:
            import psutil
            disk = psutil.disk_usage(self.path)
            percent_used = disk.percent

            details = {
                "path": self.path,
                "total_gb": round(disk.total / (1024**3), 2),
                "free_gb": round(disk.free / (1024**3), 2),
                "percent_used": percent_used,
                "threshold": self.threshold_percent,
            }

            if percent_used > self.threshold_percent:
                return HealthCheckResult(
                    name=self.name,
                    status=HealthStatus.DEGRADED,
                    message=f"Disk usage high: {percent_used:.1f}%",
                    details=details,
                )

            return HealthCheckResult(
                name=self.name,
                status=HealthStatus.HEALTHY,
                message=f"Disk OK: {percent_used:.1f}%",
                details=details,
            )
        except ImportError:
            return HealthCheckResult(
                name=self.name,
                status=HealthStatus.UNKNOWN,
                message="psutil not available",
            )


class HealthAggregator:
    """
    Aggregates multiple health checks and provides overall health status.

    Supports Kubernetes-style health endpoints.
    """

    def __init__(self, service_name: str = "agent-service"):
        self.service_name = service_name
        self._checks: Dict[str, HealthCheck] = {}
        self._liveness: Optional[LivenessProbe] = None
        self._readiness: Optional[ReadinessProbe] = None
        self._lock = threading.RLock()

    def set_liveness_probe(self, probe: LivenessProbe):
        """Set the liveness probe."""
        self._liveness = probe

    def set_readiness_probe(self, probe: ReadinessProbe):
        """Set the readiness probe."""
        self._readiness = probe

    def add_check(self, check: HealthCheck):
        """Add a health check."""
        with self._lock:
            self._checks[check.name] = check

    def remove_check(self, name: str):
        """Remove a health check."""
        with self._lock:
            self._checks.pop(name, None)

    def check_liveness(self) -> HealthCheckResult:
        """
        Check liveness (Kubernetes /healthz).

        Returns HEALTHY if the process is running.
        """
        if self._liveness:
            return self._liveness.execute()

        # Default liveness
        return HealthCheckResult(
            name="liveness",
            status=HealthStatus.HEALTHY,
            message="Process is alive",
        )

    def check_readiness(self) -> HealthCheckResult:
        """
        Check readiness (Kubernetes /ready).

        Returns HEALTHY if the service can handle traffic.
        """
        if self._readiness:
            return self._readiness.execute()

        # Default: check all registered checks
        return self.check_all()

    def check_all(self) -> HealthCheckResult:
        """
        Run all health checks and aggregate results.

        Returns:
            Aggregated HealthCheckResult
        """
        results = {}
        overall_status = HealthStatus.HEALTHY
        messages = []

        with self._lock:
            checks = list(self._checks.values())

        for check in checks:
            result = check.execute()
            results[check.name] = result.to_dict()

            if result.status == HealthStatus.UNHEALTHY:
                if check.critical:
                    overall_status = HealthStatus.UNHEALTHY
                messages.append(f"{check.name}: {result.message}")

            elif result.status == HealthStatus.DEGRADED:
                if overall_status == HealthStatus.HEALTHY:
                    overall_status = HealthStatus.DEGRADED
                messages.append(f"{check.name}: degraded")

        return HealthCheckResult(
            name=self.service_name,
            status=overall_status,
            message="; ".join(messages) if messages else "All checks passed",
            details={"checks": results},
        )

    def get_health_endpoint(self) -> Dict[str, Any]:
        """
        Get comprehensive health status (for /health endpoint).

        Returns:
            Complete health status as dictionary
        """
        liveness = self.check_liveness()
        readiness = self.check_readiness()
        all_checks = self.check_all()

        return {
            "service": self.service_name,
            "status": all_checks.status.value,
            "timestamp": datetime.now().isoformat(),
            "checks": {
                "liveness": liveness.to_dict(),
                "readiness": readiness.to_dict(),
                "detailed": all_checks.details.get("checks", {}),
            },
        }

    def get_kubernetes_probes(self) -> Dict[str, Callable]:
        """
        Get probe functions for Kubernetes integration.

        Returns:
            Dictionary with 'liveness', 'readiness', 'startup' probe functions
        """
        return {
            "liveness": lambda: self.check_liveness().status == HealthStatus.HEALTHY,
            "readiness": lambda: self.check_readiness().status == HealthStatus.HEALTHY,
            "startup": lambda: self.check_liveness().status == HealthStatus.HEALTHY,
        }


# Global health aggregator instance
health_aggregator = HealthAggregator()


# Convenience function to register common checks
def setup_default_health_checks(aggregator: HealthAggregator = None):
    """Set up default health checks."""
    aggregator = aggregator or health_aggregator

    # Liveness probe
    liveness = LivenessProbe()
    aggregator.set_liveness_probe(liveness)

    # Readiness probe with dependencies
    readiness = ReadinessProbe()
    aggregator.set_readiness_probe(readiness)

    # System checks (non-critical)
    aggregator.add_check(MemoryHealthCheck(threshold_percent=90.0))
    aggregator.add_check(DiskHealthCheck(threshold_percent=90.0))

    return aggregator
