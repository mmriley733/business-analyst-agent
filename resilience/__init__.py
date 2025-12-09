"""
Resilience Module
Owner: Nova (SRE Agent)

Production-grade reliability features including circuit breakers,
health checks, and fault tolerance patterns.
"""

from .circuit_breaker import (
    CircuitBreaker,
    CircuitBreakerState,
    CircuitBreakerConfig,
    CircuitBreakerRegistry,
    FallbackStrategy,
    circuit_breaker_registry,
)

from .health_checks import (
    HealthCheck,
    HealthStatus,
    HealthCheckResult,
    LivenessProbe,
    ReadinessProbe,
    DependencyHealthCheck,
    HealthAggregator,
    health_aggregator,
)

__all__ = [
    # Circuit Breaker
    "CircuitBreaker",
    "CircuitBreakerState",
    "CircuitBreakerConfig",
    "CircuitBreakerRegistry",
    "FallbackStrategy",
    "circuit_breaker_registry",
    # Health Checks
    "HealthCheck",
    "HealthStatus",
    "HealthCheckResult",
    "LivenessProbe",
    "ReadinessProbe",
    "DependencyHealthCheck",
    "HealthAggregator",
    "health_aggregator",
]
