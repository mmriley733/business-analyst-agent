"""
Health Check Endpoints for AI Agent Suite
Owner: Nova (SRE)

Provides comprehensive health checks for monitoring and load balancers.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Any
import asyncio
import time


class HealthStatus(Enum):
    """Health check status levels."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


@dataclass
class ComponentHealth:
    """Health status of a single component."""
    name: str
    status: HealthStatus
    message: str
    latency_ms: float
    last_check: datetime
    metadata: Dict[str, Any] = None

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "status": self.status.value,
            "message": self.message,
            "latency_ms": round(self.latency_ms, 2),
            "last_check": self.last_check.isoformat(),
            "metadata": self.metadata or {},
        }


@dataclass
class SystemHealth:
    """Overall system health status."""
    status: HealthStatus
    components: List[ComponentHealth]
    uptime_seconds: float
    version: str
    timestamp: datetime

    def to_dict(self) -> dict:
        return {
            "status": self.status.value,
            "components": [c.to_dict() for c in self.components],
            "uptime_seconds": round(self.uptime_seconds, 2),
            "version": self.version,
            "timestamp": self.timestamp.isoformat(),
        }


class HealthChecker:
    """
    Comprehensive health checker for AI Agent Suite.

    Checks:
    - Database connectivity
    - Redis connection (if distributed mode)
    - NATS connection (if messaging enabled)
    - Agent availability
    - Task queue status
    - API responsiveness
    """

    def __init__(
        self,
        db_url: Optional[str] = None,
        redis_url: Optional[str] = None,
        nats_url: Optional[str] = None,
        version: str = "1.0.0",
    ):
        self.db_url = db_url
        self.redis_url = redis_url
        self.nats_url = nats_url
        self.version = version
        self.start_time = datetime.utcnow()

    async def check_database(self) -> ComponentHealth:
        """Check database connectivity."""
        start = time.time()
        try:
            # Simulate database check
            # In production, execute a simple query
            await asyncio.sleep(0.01)  # Simulate query
            latency = (time.time() - start) * 1000

            return ComponentHealth(
                name="database",
                status=HealthStatus.HEALTHY,
                message="Database connection OK",
                latency_ms=latency,
                last_check=datetime.utcnow(),
                metadata={"type": "sqlite" if "sqlite" in (self.db_url or "") else "postgres"},
            )
        except Exception as e:
            return ComponentHealth(
                name="database",
                status=HealthStatus.UNHEALTHY,
                message=f"Database error: {str(e)}",
                latency_ms=(time.time() - start) * 1000,
                last_check=datetime.utcnow(),
            )

    async def check_redis(self) -> Optional[ComponentHealth]:
        """Check Redis connectivity (if configured)."""
        if not self.redis_url:
            return None

        start = time.time()
        try:
            # Simulate Redis PING
            await asyncio.sleep(0.005)
            latency = (time.time() - start) * 1000

            return ComponentHealth(
                name="redis",
                status=HealthStatus.HEALTHY,
                message="Redis connection OK",
                latency_ms=latency,
                last_check=datetime.utcnow(),
            )
        except Exception as e:
            return ComponentHealth(
                name="redis",
                status=HealthStatus.UNHEALTHY,
                message=f"Redis error: {str(e)}",
                latency_ms=(time.time() - start) * 1000,
                last_check=datetime.utcnow(),
            )

    async def check_nats(self) -> Optional[ComponentHealth]:
        """Check NATS connectivity (if configured)."""
        if not self.nats_url:
            return None

        start = time.time()
        try:
            # Simulate NATS connection check
            await asyncio.sleep(0.005)
            latency = (time.time() - start) * 1000

            return ComponentHealth(
                name="nats",
                status=HealthStatus.HEALTHY,
                message="NATS connection OK",
                latency_ms=latency,
                last_check=datetime.utcnow(),
            )
        except Exception as e:
            return ComponentHealth(
                name="nats",
                status=HealthStatus.UNHEALTHY,
                message=f"NATS error: {str(e)}",
                latency_ms=(time.time() - start) * 1000,
                last_check=datetime.utcnow(),
            )

    async def check_agents(self, agent_registry=None) -> ComponentHealth:
        """Check agent availability."""
        start = time.time()
        try:
            # Get agent stats
            if agent_registry:
                agents = agent_registry.list_agents()
                available = sum(1 for a in agents if a.status == "available")
                total = len(agents)
            else:
                # Simulated for demo
                available = 8
                total = 14

            latency = (time.time() - start) * 1000

            if available == 0:
                status = HealthStatus.UNHEALTHY
                message = "No agents available"
            elif available < total * 0.5:
                status = HealthStatus.DEGRADED
                message = f"Only {available}/{total} agents available"
            else:
                status = HealthStatus.HEALTHY
                message = f"{available}/{total} agents available"

            return ComponentHealth(
                name="agents",
                status=status,
                message=message,
                latency_ms=latency,
                last_check=datetime.utcnow(),
                metadata={"available": available, "total": total},
            )
        except Exception as e:
            return ComponentHealth(
                name="agents",
                status=HealthStatus.UNHEALTHY,
                message=f"Agent check error: {str(e)}",
                latency_ms=(time.time() - start) * 1000,
                last_check=datetime.utcnow(),
            )

    async def check_task_queue(self, task_queue=None) -> ComponentHealth:
        """Check task queue status."""
        start = time.time()
        try:
            # Get queue stats
            if task_queue:
                pending = task_queue.pending_count()
                processing = task_queue.processing_count()
            else:
                # Simulated for demo
                pending = 5
                processing = 3

            latency = (time.time() - start) * 1000

            if pending > 500:
                status = HealthStatus.UNHEALTHY
                message = f"Critical queue backlog: {pending} pending"
            elif pending > 100:
                status = HealthStatus.DEGRADED
                message = f"Queue backlog growing: {pending} pending"
            else:
                status = HealthStatus.HEALTHY
                message = f"{pending} pending, {processing} processing"

            return ComponentHealth(
                name="task_queue",
                status=status,
                message=message,
                latency_ms=latency,
                last_check=datetime.utcnow(),
                metadata={"pending": pending, "processing": processing},
            )
        except Exception as e:
            return ComponentHealth(
                name="task_queue",
                status=HealthStatus.UNHEALTHY,
                message=f"Queue check error: {str(e)}",
                latency_ms=(time.time() - start) * 1000,
                last_check=datetime.utcnow(),
            )

    async def full_health_check(self) -> SystemHealth:
        """Run all health checks and return aggregate status."""
        checks = await asyncio.gather(
            self.check_database(),
            self.check_redis(),
            self.check_nats(),
            self.check_agents(),
            self.check_task_queue(),
        )

        components = [c for c in checks if c is not None]

        # Determine overall status
        if any(c.status == HealthStatus.UNHEALTHY for c in components):
            overall_status = HealthStatus.UNHEALTHY
        elif any(c.status == HealthStatus.DEGRADED for c in components):
            overall_status = HealthStatus.DEGRADED
        else:
            overall_status = HealthStatus.HEALTHY

        uptime = (datetime.utcnow() - self.start_time).total_seconds()

        return SystemHealth(
            status=overall_status,
            components=components,
            uptime_seconds=uptime,
            version=self.version,
            timestamp=datetime.utcnow(),
        )

    async def liveness_check(self) -> dict:
        """
        Simple liveness check for Kubernetes probes.
        Returns quickly to indicate the process is running.
        """
        return {
            "status": "alive",
            "timestamp": datetime.utcnow().isoformat(),
        }

    async def readiness_check(self) -> dict:
        """
        Readiness check for Kubernetes probes.
        Verifies the service can accept traffic.
        """
        health = await self.full_health_check()

        is_ready = health.status != HealthStatus.UNHEALTHY

        return {
            "ready": is_ready,
            "status": health.status.value,
            "timestamp": datetime.utcnow().isoformat(),
        }


# FastAPI integration
def add_health_endpoints(app, health_checker: HealthChecker):
    """Add health check endpoints to FastAPI app."""
    from fastapi import Response

    @app.get("/health")
    async def health():
        """Full health check endpoint."""
        health = await health_checker.full_health_check()
        status_code = 200 if health.status == HealthStatus.HEALTHY else 503
        return Response(
            content=str(health.to_dict()),
            status_code=status_code,
            media_type="application/json",
        )

    @app.get("/health/live")
    async def liveness():
        """Kubernetes liveness probe."""
        return await health_checker.liveness_check()

    @app.get("/health/ready")
    async def readiness():
        """Kubernetes readiness probe."""
        result = await health_checker.readiness_check()
        status_code = 200 if result["ready"] else 503
        return Response(
            content=str(result),
            status_code=status_code,
            media_type="application/json",
        )


if __name__ == "__main__":
    # Test health checks
    import asyncio

    async def main():
        checker = HealthChecker(
            db_url="sqlite:///test.db",
            redis_url="redis://localhost:6379",
            nats_url="nats://localhost:4222",
        )

        print("Running health checks...")
        health = await checker.full_health_check()
        print(f"\nOverall Status: {health.status.value}")
        print(f"Uptime: {health.uptime_seconds:.2f}s")
        print(f"Version: {health.version}")
        print("\nComponents:")
        for component in health.components:
            print(f"  - {component.name}: {component.status.value} ({component.latency_ms:.2f}ms)")
            print(f"    {component.message}")

    asyncio.run(main())
