"""
API Gateway Module
Owner: Mercury (NATS Integration Agent)

Unified API gateway for external integrations with rate limiting,
caching, transformation, and circuit breaker support.
"""

from .gateway import (
    APIGateway,
    Route,
    RouteConfig,
    RateLimiter,
    RateLimitConfig,
    ResponseCache,
    CacheConfig,
    RequestTransformer,
    ResponseTransformer,
    CircuitBreaker,
    CircuitState,
    APIClient,
    ClientConfig,
    DeveloperPortal,
    APIKey,
    UsageAnalytics,
    APIVersion,
    api_gateway,
)

__all__ = [
    "APIGateway",
    "Route",
    "RouteConfig",
    "RateLimiter",
    "RateLimitConfig",
    "ResponseCache",
    "CacheConfig",
    "RequestTransformer",
    "ResponseTransformer",
    "CircuitBreaker",
    "CircuitState",
    "APIClient",
    "ClientConfig",
    "DeveloperPortal",
    "APIKey",
    "UsageAnalytics",
    "APIVersion",
    "api_gateway",
]
