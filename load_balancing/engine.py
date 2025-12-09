"""
Global Load Balancing Engine
Owner: Nova (Infrastructure Agent)

Intelligent global load balancing with geo-routing, health checks,
traffic management, failover automation, and performance optimization.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Optional, Callable
import statistics
import json
import hashlib
import random


class LoadBalancerType(Enum):
    """Types of load balancers."""
    GLOBAL = "global"
    REGIONAL = "regional"
    APPLICATION = "application"
    NETWORK = "network"
    DNS = "dns"


class RoutingAlgorithm(Enum):
    """Load balancing routing algorithms."""
    ROUND_ROBIN = "round_robin"
    WEIGHTED_ROUND_ROBIN = "weighted_round_robin"
    LEAST_CONNECTIONS = "least_connections"
    WEIGHTED_LEAST_CONNECTIONS = "weighted_least_connections"
    IP_HASH = "ip_hash"
    GEOGRAPHIC = "geographic"
    LATENCY_BASED = "latency_based"
    RANDOM = "random"
    RESOURCE_BASED = "resource_based"


class HealthStatus(Enum):
    """Backend health status."""
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    DEGRADED = "degraded"
    UNKNOWN = "unknown"
    DRAINING = "draining"


class Protocol(Enum):
    """Supported protocols."""
    HTTP = "http"
    HTTPS = "https"
    TCP = "tcp"
    UDP = "udp"
    GRPC = "grpc"
    WEBSOCKET = "websocket"


class Region(Enum):
    """Geographic regions."""
    US_EAST = "us-east"
    US_WEST = "us-west"
    EU_WEST = "eu-west"
    EU_CENTRAL = "eu-central"
    APAC_EAST = "apac-east"
    APAC_SOUTH = "apac-south"
    LATAM = "latam"
    AFRICA = "africa"
    MIDDLE_EAST = "middle-east"


class FailoverMode(Enum):
    """Failover behavior modes."""
    AUTOMATIC = "automatic"
    MANUAL = "manual"
    DNS_FAILOVER = "dns_failover"
    ACTIVE_PASSIVE = "active_passive"
    ACTIVE_ACTIVE = "active_active"


@dataclass
class HealthCheck:
    """Health check configuration."""
    check_id: str
    protocol: Protocol
    path: str = "/"
    port: int = 80
    interval_seconds: int = 30
    timeout_seconds: int = 10
    healthy_threshold: int = 2
    unhealthy_threshold: int = 3
    expected_codes: list[int] = field(default_factory=lambda: [200])
    expected_body: Optional[str] = None
    headers: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "check_id": self.check_id,
            "protocol": self.protocol.value,
            "path": self.path,
            "port": self.port,
            "interval_seconds": self.interval_seconds,
            "timeout_seconds": self.timeout_seconds,
            "healthy_threshold": self.healthy_threshold,
            "unhealthy_threshold": self.unhealthy_threshold,
            "expected_codes": self.expected_codes,
            "expected_body": self.expected_body,
            "headers": self.headers,
        }


@dataclass
class Backend:
    """Backend server/endpoint."""
    backend_id: str
    address: str
    port: int
    weight: int = 1
    region: Optional[Region] = None
    health_status: HealthStatus = HealthStatus.UNKNOWN
    active_connections: int = 0
    max_connections: int = 1000
    enabled: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)
    last_health_check: Optional[datetime] = None
    consecutive_failures: int = 0
    consecutive_successes: int = 0
    response_times: list[float] = field(default_factory=list)

    def average_response_time(self) -> float:
        """Calculate average response time."""
        if not self.response_times:
            return 0.0
        return statistics.mean(self.response_times[-100:])  # Last 100

    def is_available(self) -> bool:
        """Check if backend is available for routing."""
        return (
            self.enabled and
            self.health_status == HealthStatus.HEALTHY and
            self.active_connections < self.max_connections
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "backend_id": self.backend_id,
            "address": self.address,
            "port": self.port,
            "weight": self.weight,
            "region": self.region.value if self.region else None,
            "health_status": self.health_status.value,
            "active_connections": self.active_connections,
            "max_connections": self.max_connections,
            "enabled": self.enabled,
            "last_health_check": self.last_health_check.isoformat() if self.last_health_check else None,
            "average_response_time": self.average_response_time(),
            "is_available": self.is_available(),
        }


@dataclass
class BackendPool:
    """Pool of backend servers."""
    pool_id: str
    name: str
    backends: list[Backend] = field(default_factory=list)
    health_check: Optional[HealthCheck] = None
    algorithm: RoutingAlgorithm = RoutingAlgorithm.ROUND_ROBIN
    session_persistence: bool = False
    persistence_timeout: int = 3600
    drain_timeout: int = 30
    min_healthy_backends: int = 1

    def get_available_backends(self) -> list[Backend]:
        """Get all available backends."""
        return [b for b in self.backends if b.is_available()]

    def get_healthy_count(self) -> int:
        """Get count of healthy backends."""
        return len([b for b in self.backends if b.health_status == HealthStatus.HEALTHY])

    def is_healthy(self) -> bool:
        """Check if pool has minimum healthy backends."""
        return self.get_healthy_count() >= self.min_healthy_backends

    def to_dict(self) -> dict[str, Any]:
        return {
            "pool_id": self.pool_id,
            "name": self.name,
            "backends": [b.to_dict() for b in self.backends],
            "health_check": self.health_check.to_dict() if self.health_check else None,
            "algorithm": self.algorithm.value,
            "session_persistence": self.session_persistence,
            "healthy_backends": self.get_healthy_count(),
            "total_backends": len(self.backends),
            "is_healthy": self.is_healthy(),
        }


@dataclass
class RoutingRule:
    """Traffic routing rule."""
    rule_id: str
    priority: int
    conditions: dict[str, Any]  # Match conditions
    target_pool_id: str
    weight: int = 100
    enabled: bool = True
    rate_limit: Optional[int] = None  # Requests per second
    retry_policy: Optional[dict[str, Any]] = None
    timeout_ms: int = 30000

    def matches(self, request: dict[str, Any]) -> bool:
        """Check if request matches rule conditions."""
        for key, expected in self.conditions.items():
            actual = request.get(key)
            if isinstance(expected, list):
                if actual not in expected:
                    return False
            elif isinstance(expected, str) and expected.startswith("*"):
                if not str(actual).endswith(expected[1:]):
                    return False
            elif actual != expected:
                return False
        return True

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "priority": self.priority,
            "conditions": self.conditions,
            "target_pool_id": self.target_pool_id,
            "weight": self.weight,
            "enabled": self.enabled,
            "rate_limit": self.rate_limit,
            "timeout_ms": self.timeout_ms,
        }


@dataclass
class GeoLocation:
    """Geographic location data."""
    country: str
    region: str
    city: Optional[str] = None
    latitude: float = 0.0
    longitude: float = 0.0
    continent: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "country": self.country,
            "region": self.region,
            "city": self.city,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "continent": self.continent,
        }


@dataclass
class TrafficStats:
    """Traffic statistics."""
    pool_id: str
    timestamp: datetime = field(default_factory=datetime.now)
    requests_total: int = 0
    requests_success: int = 0
    requests_failed: int = 0
    bytes_in: int = 0
    bytes_out: int = 0
    avg_latency_ms: float = 0.0
    p99_latency_ms: float = 0.0
    active_connections: int = 0

    def success_rate(self) -> float:
        """Calculate success rate."""
        if self.requests_total == 0:
            return 0.0
        return self.requests_success / self.requests_total * 100

    def to_dict(self) -> dict[str, Any]:
        return {
            "pool_id": self.pool_id,
            "timestamp": self.timestamp.isoformat(),
            "requests_total": self.requests_total,
            "requests_success": self.requests_success,
            "requests_failed": self.requests_failed,
            "bytes_in": self.bytes_in,
            "bytes_out": self.bytes_out,
            "avg_latency_ms": self.avg_latency_ms,
            "p99_latency_ms": self.p99_latency_ms,
            "success_rate": self.success_rate(),
        }


@dataclass
class FailoverEvent:
    """Record of a failover event."""
    event_id: str
    source_pool_id: str
    target_pool_id: str
    trigger: str
    timestamp: datetime = field(default_factory=datetime.now)
    duration_seconds: float = 0.0
    automatic: bool = True
    success: bool = True
    details: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "source_pool_id": self.source_pool_id,
            "target_pool_id": self.target_pool_id,
            "trigger": self.trigger,
            "timestamp": self.timestamp.isoformat(),
            "duration_seconds": self.duration_seconds,
            "automatic": self.automatic,
            "success": self.success,
            "details": self.details,
        }


class HealthChecker:
    """Perform health checks on backends."""

    def __init__(self):
        self.check_results: dict[str, list[bool]] = {}

    def check_backend(
        self,
        backend: Backend,
        health_check: HealthCheck,
    ) -> HealthStatus:
        """Perform health check on a backend."""
        # Simulate health check (in production, would make actual request)
        success = self._simulate_check(backend, health_check)

        backend.last_health_check = datetime.now()

        if success:
            backend.consecutive_failures = 0
            backend.consecutive_successes += 1
            if backend.consecutive_successes >= health_check.healthy_threshold:
                return HealthStatus.HEALTHY
            return backend.health_status  # Keep current status
        else:
            backend.consecutive_successes = 0
            backend.consecutive_failures += 1
            if backend.consecutive_failures >= health_check.unhealthy_threshold:
                return HealthStatus.UNHEALTHY
            return HealthStatus.DEGRADED

    def _simulate_check(
        self,
        backend: Backend,
        health_check: HealthCheck,
    ) -> bool:
        """Simulate a health check result."""
        # In production, this would make an actual HTTP/TCP request
        # For simulation, use backend's current status with some randomness
        if backend.health_status == HealthStatus.HEALTHY:
            return random.random() > 0.05  # 95% success rate
        elif backend.health_status == HealthStatus.DEGRADED:
            return random.random() > 0.30  # 70% success rate
        else:
            return random.random() > 0.80  # 20% success rate

    def run_pool_health_checks(self, pool: BackendPool) -> dict[str, HealthStatus]:
        """Run health checks for all backends in a pool."""
        results = {}
        if not pool.health_check:
            return results

        for backend in pool.backends:
            new_status = self.check_backend(backend, pool.health_check)
            backend.health_status = new_status
            results[backend.backend_id] = new_status

        return results


class LoadBalancer:
    """Route traffic to backends."""

    def __init__(self, algorithm: RoutingAlgorithm = RoutingAlgorithm.ROUND_ROBIN):
        self.algorithm = algorithm
        self.round_robin_index: dict[str, int] = {}
        self.session_map: dict[str, str] = {}  # session_id -> backend_id

    def select_backend(
        self,
        pool: BackendPool,
        request: Optional[dict[str, Any]] = None,
        client_ip: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> Optional[Backend]:
        """Select a backend based on the routing algorithm."""
        available = pool.get_available_backends()
        if not available:
            return None

        # Check session persistence
        if pool.session_persistence and session_id:
            cached = self.session_map.get(session_id)
            if cached:
                for backend in available:
                    if backend.backend_id == cached:
                        return backend

        # Route based on algorithm
        algorithm = pool.algorithm
        selected = None

        if algorithm == RoutingAlgorithm.ROUND_ROBIN:
            selected = self._round_robin(pool.pool_id, available)
        elif algorithm == RoutingAlgorithm.WEIGHTED_ROUND_ROBIN:
            selected = self._weighted_round_robin(available)
        elif algorithm == RoutingAlgorithm.LEAST_CONNECTIONS:
            selected = self._least_connections(available)
        elif algorithm == RoutingAlgorithm.IP_HASH:
            selected = self._ip_hash(available, client_ip or "0.0.0.0")
        elif algorithm == RoutingAlgorithm.LATENCY_BASED:
            selected = self._latency_based(available)
        elif algorithm == RoutingAlgorithm.RANDOM:
            selected = random.choice(available)
        elif algorithm == RoutingAlgorithm.GEOGRAPHIC:
            selected = self._geographic(available, request)
        else:
            selected = available[0]

        # Store session mapping
        if pool.session_persistence and session_id and selected:
            self.session_map[session_id] = selected.backend_id

        return selected

    def _round_robin(self, pool_id: str, backends: list[Backend]) -> Backend:
        """Round robin selection."""
        if pool_id not in self.round_robin_index:
            self.round_robin_index[pool_id] = 0

        index = self.round_robin_index[pool_id] % len(backends)
        self.round_robin_index[pool_id] = index + 1

        return backends[index]

    def _weighted_round_robin(self, backends: list[Backend]) -> Backend:
        """Weighted round robin selection."""
        total_weight = sum(b.weight for b in backends)
        rand = random.randint(1, total_weight)

        cumulative = 0
        for backend in backends:
            cumulative += backend.weight
            if rand <= cumulative:
                return backend

        return backends[-1]

    def _least_connections(self, backends: list[Backend]) -> Backend:
        """Select backend with fewest connections."""
        return min(backends, key=lambda b: b.active_connections)

    def _ip_hash(self, backends: list[Backend], client_ip: str) -> Backend:
        """Hash-based selection from client IP."""
        hash_val = int(hashlib.md5(client_ip.encode()).hexdigest(), 16)
        index = hash_val % len(backends)
        return backends[index]

    def _latency_based(self, backends: list[Backend]) -> Backend:
        """Select backend with lowest latency."""
        return min(backends, key=lambda b: b.average_response_time())

    def _geographic(
        self,
        backends: list[Backend],
        request: Optional[dict[str, Any]],
    ) -> Backend:
        """Select backend based on geographic proximity."""
        if not request:
            return backends[0]

        client_region = request.get("region")
        if client_region:
            # Find backend in same region
            for backend in backends:
                if backend.region and backend.region.value == client_region:
                    return backend

        # Fall back to least connections
        return self._least_connections(backends)


class GeoRouter:
    """Route traffic based on geographic location."""

    def __init__(self):
        # Region to preferred pool mapping
        self.region_mappings: dict[str, str] = {}
        # Latency estimates between regions (ms)
        self.latency_matrix: dict[tuple[str, str], float] = {
            (Region.US_EAST.value, Region.US_WEST.value): 60,
            (Region.US_EAST.value, Region.EU_WEST.value): 80,
            (Region.US_WEST.value, Region.APAC_EAST.value): 120,
            (Region.EU_WEST.value, Region.EU_CENTRAL.value): 20,
            (Region.EU_CENTRAL.value, Region.APAC_EAST.value): 200,
        }

    def set_region_mapping(self, region: Region, pool_id: str) -> None:
        """Set preferred pool for a region."""
        self.region_mappings[region.value] = pool_id

    def get_preferred_pool(
        self,
        client_location: GeoLocation,
        available_pools: list[str],
    ) -> Optional[str]:
        """Get preferred pool for client location."""
        # Try direct region mapping first
        region_key = client_location.region
        if region_key in self.region_mappings:
            pool_id = self.region_mappings[region_key]
            if pool_id in available_pools:
                return pool_id

        # Fall back to continent-based routing
        continent_regions = self._get_continent_regions(client_location.continent)
        for region in continent_regions:
            if region in self.region_mappings:
                pool_id = self.region_mappings[region]
                if pool_id in available_pools:
                    return pool_id

        # Return first available
        return available_pools[0] if available_pools else None

    def _get_continent_regions(self, continent: str) -> list[str]:
        """Get regions for a continent."""
        continent_map = {
            "NA": [Region.US_EAST.value, Region.US_WEST.value],
            "EU": [Region.EU_WEST.value, Region.EU_CENTRAL.value],
            "AS": [Region.APAC_EAST.value, Region.APAC_SOUTH.value],
            "SA": [Region.LATAM.value],
            "AF": [Region.AFRICA.value],
        }
        return continent_map.get(continent, [])

    def estimate_latency(
        self,
        source_region: Region,
        target_region: Region,
    ) -> float:
        """Estimate latency between regions."""
        key = (source_region.value, target_region.value)
        if key in self.latency_matrix:
            return self.latency_matrix[key]

        # Try reverse
        reverse_key = (target_region.value, source_region.value)
        if reverse_key in self.latency_matrix:
            return self.latency_matrix[reverse_key]

        # Default estimate
        return 100.0


class FailoverManager:
    """Manage failover between pools."""

    def __init__(self):
        self.primary_pools: dict[str, str] = {}  # service -> primary pool
        self.failover_pools: dict[str, list[str]] = {}  # service -> failover pools
        self.failover_events: list[FailoverEvent] = []
        self.mode = FailoverMode.AUTOMATIC

    def configure_failover(
        self,
        service_id: str,
        primary_pool_id: str,
        failover_pool_ids: list[str],
    ) -> None:
        """Configure failover for a service."""
        self.primary_pools[service_id] = primary_pool_id
        self.failover_pools[service_id] = failover_pool_ids

    def check_failover_needed(
        self,
        service_id: str,
        pools: dict[str, BackendPool],
    ) -> Optional[str]:
        """Check if failover is needed and return target pool."""
        primary_id = self.primary_pools.get(service_id)
        if not primary_id:
            return None

        primary = pools.get(primary_id)
        if not primary or primary.is_healthy():
            return None  # Primary is fine

        # Find healthy failover pool
        failover_ids = self.failover_pools.get(service_id, [])
        for failover_id in failover_ids:
            failover = pools.get(failover_id)
            if failover and failover.is_healthy():
                return failover_id

        return None

    def execute_failover(
        self,
        service_id: str,
        source_pool_id: str,
        target_pool_id: str,
        trigger: str,
    ) -> FailoverEvent:
        """Execute failover from source to target pool."""
        event = FailoverEvent(
            event_id=f"fo-{datetime.now().timestamp():.0f}",
            source_pool_id=source_pool_id,
            target_pool_id=target_pool_id,
            trigger=trigger,
            automatic=self.mode == FailoverMode.AUTOMATIC,
            success=True,
        )

        # Update primary pool reference
        self.primary_pools[service_id] = target_pool_id

        self.failover_events.append(event)
        return event

    def get_failover_history(self, limit: int = 100) -> list[FailoverEvent]:
        """Get recent failover events."""
        return self.failover_events[-limit:]


class TrafficManager:
    """Manage overall traffic routing."""

    def __init__(self):
        self.pools: dict[str, BackendPool] = {}
        self.rules: list[RoutingRule] = []
        self.health_checker = HealthChecker()
        self.load_balancer = LoadBalancer()
        self.geo_router = GeoRouter()
        self.failover_manager = FailoverManager()
        self.stats: dict[str, TrafficStats] = {}

    def register_pool(self, pool: BackendPool) -> None:
        """Register a backend pool."""
        self.pools[pool.pool_id] = pool

    def add_rule(self, rule: RoutingRule) -> None:
        """Add a routing rule."""
        self.rules.append(rule)
        self.rules.sort(key=lambda r: r.priority)

    def route_request(
        self,
        request: dict[str, Any],
        client_ip: Optional[str] = None,
        session_id: Optional[str] = None,
        location: Optional[GeoLocation] = None,
    ) -> Optional[Backend]:
        """Route a request to an appropriate backend."""
        # Find matching rule
        target_pool_id = None
        for rule in self.rules:
            if rule.enabled and rule.matches(request):
                target_pool_id = rule.target_pool_id
                break

        if not target_pool_id:
            # Use geo routing if location provided
            if location:
                available = [p for p in self.pools.keys() if self.pools[p].is_healthy()]
                target_pool_id = self.geo_router.get_preferred_pool(location, available)

        if not target_pool_id:
            return None

        pool = self.pools.get(target_pool_id)
        if not pool:
            return None

        # Select backend
        return self.load_balancer.select_backend(
            pool,
            request=request,
            client_ip=client_ip,
            session_id=session_id,
        )

    def run_health_checks(self) -> dict[str, dict[str, HealthStatus]]:
        """Run health checks on all pools."""
        results = {}
        for pool_id, pool in self.pools.items():
            results[pool_id] = self.health_checker.run_pool_health_checks(pool)
        return results

    def check_failovers(self) -> list[FailoverEvent]:
        """Check and execute needed failovers."""
        events = []
        for service_id in self.failover_manager.primary_pools:
            target = self.failover_manager.check_failover_needed(service_id, self.pools)
            if target:
                primary = self.failover_manager.primary_pools[service_id]
                event = self.failover_manager.execute_failover(
                    service_id, primary, target, "health_check_failure"
                )
                events.append(event)
        return events

    def get_traffic_stats(self, pool_id: str) -> Optional[TrafficStats]:
        """Get traffic statistics for a pool."""
        return self.stats.get(pool_id)

    def update_stats(
        self,
        pool_id: str,
        success: bool,
        latency_ms: float,
        bytes_in: int = 0,
        bytes_out: int = 0,
    ) -> None:
        """Update traffic statistics."""
        if pool_id not in self.stats:
            self.stats[pool_id] = TrafficStats(pool_id=pool_id)

        stats = self.stats[pool_id]
        stats.requests_total += 1
        if success:
            stats.requests_success += 1
        else:
            stats.requests_failed += 1
        stats.bytes_in += bytes_in
        stats.bytes_out += bytes_out

        # Update latency (simple moving average)
        stats.avg_latency_ms = (stats.avg_latency_ms * 0.9) + (latency_ms * 0.1)


class GlobalLoadBalancingEngine:
    """Main global load balancing engine."""

    def __init__(self):
        self.traffic_manager = TrafficManager()
        self.services: dict[str, dict[str, Any]] = {}

    def create_pool(
        self,
        pool_id: str,
        name: str,
        algorithm: RoutingAlgorithm = RoutingAlgorithm.ROUND_ROBIN,
        health_check: Optional[HealthCheck] = None,
    ) -> BackendPool:
        """Create a new backend pool."""
        pool = BackendPool(
            pool_id=pool_id,
            name=name,
            algorithm=algorithm,
            health_check=health_check,
        )
        self.traffic_manager.register_pool(pool)
        return pool

    def add_backend(
        self,
        pool_id: str,
        backend_id: str,
        address: str,
        port: int,
        weight: int = 1,
        region: Optional[Region] = None,
    ) -> Optional[Backend]:
        """Add a backend to a pool."""
        pool = self.traffic_manager.pools.get(pool_id)
        if not pool:
            return None

        backend = Backend(
            backend_id=backend_id,
            address=address,
            port=port,
            weight=weight,
            region=region,
            health_status=HealthStatus.UNKNOWN,
        )
        pool.backends.append(backend)
        return backend

    def add_routing_rule(
        self,
        rule_id: str,
        conditions: dict[str, Any],
        target_pool_id: str,
        priority: int = 100,
    ) -> RoutingRule:
        """Add a routing rule."""
        rule = RoutingRule(
            rule_id=rule_id,
            priority=priority,
            conditions=conditions,
            target_pool_id=target_pool_id,
        )
        self.traffic_manager.add_rule(rule)
        return rule

    def configure_failover(
        self,
        service_id: str,
        primary_pool_id: str,
        failover_pool_ids: list[str],
    ) -> None:
        """Configure failover for a service."""
        self.traffic_manager.failover_manager.configure_failover(
            service_id, primary_pool_id, failover_pool_ids
        )
        self.services[service_id] = {
            "primary": primary_pool_id,
            "failovers": failover_pool_ids,
        }

    def configure_geo_routing(
        self,
        region: Region,
        pool_id: str,
    ) -> None:
        """Configure geographic routing."""
        self.traffic_manager.geo_router.set_region_mapping(region, pool_id)

    def route(
        self,
        request: dict[str, Any],
        client_ip: Optional[str] = None,
        session_id: Optional[str] = None,
        location: Optional[GeoLocation] = None,
    ) -> Optional[Backend]:
        """Route a request to an appropriate backend."""
        return self.traffic_manager.route_request(
            request, client_ip, session_id, location
        )

    def run_health_checks(self) -> dict[str, Any]:
        """Run health checks and handle failovers."""
        health_results = self.traffic_manager.run_health_checks()
        failover_events = self.traffic_manager.check_failovers()

        return {
            "health_results": {
                pool_id: {bid: status.value for bid, status in results.items()}
                for pool_id, results in health_results.items()
            },
            "failover_events": [e.to_dict() for e in failover_events],
            "checked_at": datetime.now().isoformat(),
        }

    def get_status(self) -> dict[str, Any]:
        """Get overall load balancer status."""
        pools_status = {}
        for pool_id, pool in self.traffic_manager.pools.items():
            pools_status[pool_id] = {
                "name": pool.name,
                "algorithm": pool.algorithm.value,
                "healthy": pool.is_healthy(),
                "healthy_backends": pool.get_healthy_count(),
                "total_backends": len(pool.backends),
                "backends": [b.to_dict() for b in pool.backends],
            }

        return {
            "pools": pools_status,
            "rules_count": len(self.traffic_manager.rules),
            "services": self.services,
            "generated_at": datetime.now().isoformat(),
        }

    def export_config(self) -> str:
        """Export load balancer configuration."""
        config = {
            "pools": [p.to_dict() for p in self.traffic_manager.pools.values()],
            "rules": [r.to_dict() for r in self.traffic_manager.rules],
            "geo_mappings": self.traffic_manager.geo_router.region_mappings,
            "failover_config": {
                "primary_pools": self.traffic_manager.failover_manager.primary_pools,
                "failover_pools": self.traffic_manager.failover_manager.failover_pools,
            },
            "exported_at": datetime.now().isoformat(),
        }
        return json.dumps(config, indent=2)


# Global instance
global_load_balancing_engine = GlobalLoadBalancingEngine()
