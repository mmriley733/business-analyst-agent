"""
External API Gateway
Owner: Mercury (NATS Integration Agent)

Unified API gateway for external integrations with rate limiting,
caching, transformation, and circuit breaker support.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Tuple
import asyncio
import hashlib
import json
import re
import time
import uuid


class CircuitState(Enum):
    """Circuit breaker states."""
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing if recovered


class HTTPMethod(Enum):
    """HTTP methods."""
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    PATCH = "PATCH"
    DELETE = "DELETE"
    HEAD = "HEAD"
    OPTIONS = "OPTIONS"


@dataclass
class RateLimitConfig:
    """Rate limiting configuration."""
    requests_per_second: int = 10
    requests_per_minute: int = 100
    requests_per_hour: int = 1000
    burst_size: int = 20
    per_client: bool = True
    per_endpoint: bool = False


@dataclass
class CacheConfig:
    """Response caching configuration."""
    enabled: bool = True
    ttl_seconds: int = 300
    max_size_mb: int = 100
    cache_methods: List[str] = field(default_factory=lambda: ["GET"])
    vary_by_headers: List[str] = field(default_factory=list)
    invalidation_patterns: List[str] = field(default_factory=list)


@dataclass
class RouteConfig:
    """Configuration for a route."""
    rate_limit: Optional[RateLimitConfig] = None
    cache: Optional[CacheConfig] = None
    timeout_seconds: int = 30
    retry_count: int = 3
    retry_delay_seconds: float = 1.0
    circuit_breaker_enabled: bool = True
    auth_required: bool = True
    cors_enabled: bool = True


@dataclass
class Route:
    """An API route definition."""
    id: str
    path: str
    methods: List[HTTPMethod]
    upstream_url: str
    config: RouteConfig = field(default_factory=RouteConfig)

    # Version
    api_version: str = "v1"
    deprecated: bool = False
    deprecated_message: Optional[str] = None
    sunset_date: Optional[datetime] = None

    # Metadata
    description: str = ""
    tags: List[str] = field(default_factory=list)

    def matches(self, path: str, method: str) -> bool:
        """Check if route matches path and method."""
        # Simple path matching (would use regex in production)
        pattern = self.path.replace("{", "(?P<").replace("}", ">[^/]+)")
        if re.match(f"^{pattern}$", path):
            return HTTPMethod(method) in self.methods
        return False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "path": self.path,
            "methods": [m.value for m in self.methods],
            "upstream_url": self.upstream_url,
            "api_version": self.api_version,
            "deprecated": self.deprecated,
            "description": self.description,
            "tags": self.tags,
        }


class RateLimiter:
    """Token bucket rate limiter."""

    def __init__(self, config: RateLimitConfig):
        self._config = config
        self._tokens: Dict[str, float] = {}  # key -> tokens
        self._last_update: Dict[str, float] = {}  # key -> timestamp

    def _get_key(self, client_id: str, endpoint: str) -> str:
        """Generate rate limit key."""
        parts = []
        if self._config.per_client:
            parts.append(client_id)
        if self._config.per_endpoint:
            parts.append(endpoint)
        return ":".join(parts) if parts else "global"

    def allow_request(self, client_id: str, endpoint: str) -> Tuple[bool, Dict[str, Any]]:
        """Check if request is allowed under rate limit."""
        key = self._get_key(client_id, endpoint)
        now = time.time()

        # Initialize if new key
        if key not in self._tokens:
            self._tokens[key] = self._config.burst_size
            self._last_update[key] = now

        # Refill tokens based on time elapsed
        elapsed = now - self._last_update[key]
        refill = elapsed * self._config.requests_per_second
        self._tokens[key] = min(
            self._config.burst_size,
            self._tokens[key] + refill
        )
        self._last_update[key] = now

        # Check if request can proceed
        if self._tokens[key] >= 1:
            self._tokens[key] -= 1
            return True, {
                "remaining": int(self._tokens[key]),
                "limit": self._config.requests_per_second,
                "reset": int(now + (self._config.burst_size - self._tokens[key]) / self._config.requests_per_second),
            }
        else:
            return False, {
                "remaining": 0,
                "limit": self._config.requests_per_second,
                "reset": int(now + 1 / self._config.requests_per_second),
                "retry_after": 1 / self._config.requests_per_second,
            }


class ResponseCache:
    """Response cache with TTL."""

    def __init__(self, config: CacheConfig):
        self._config = config
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._access_times: Dict[str, float] = {}

    def _generate_key(
        self,
        path: str,
        method: str,
        headers: Dict[str, str],
    ) -> str:
        """Generate cache key."""
        parts = [method, path]

        for header in self._config.vary_by_headers:
            if header in headers:
                parts.append(f"{header}:{headers[header]}")

        key_str = "|".join(parts)
        return hashlib.sha256(key_str.encode()).hexdigest()

    def get(
        self,
        path: str,
        method: str,
        headers: Dict[str, str],
    ) -> Optional[Dict[str, Any]]:
        """Get cached response."""
        if not self._config.enabled:
            return None

        if method not in self._config.cache_methods:
            return None

        key = self._generate_key(path, method, headers)
        entry = self._cache.get(key)

        if not entry:
            return None

        # Check TTL
        if time.time() > entry["expires_at"]:
            del self._cache[key]
            return None

        self._access_times[key] = time.time()
        return entry["response"]

    def set(
        self,
        path: str,
        method: str,
        headers: Dict[str, str],
        response: Dict[str, Any],
        ttl: Optional[int] = None,
    ):
        """Cache a response."""
        if not self._config.enabled:
            return

        if method not in self._config.cache_methods:
            return

        key = self._generate_key(path, method, headers)
        ttl = ttl or self._config.ttl_seconds

        self._cache[key] = {
            "response": response,
            "expires_at": time.time() + ttl,
            "cached_at": time.time(),
        }
        self._access_times[key] = time.time()

        # Evict if over size limit (simplified)
        self._evict_if_needed()

    def _evict_if_needed(self):
        """Evict old entries if cache is too large."""
        # Simplified: just limit by entry count
        max_entries = 10000
        if len(self._cache) > max_entries:
            # Evict least recently accessed
            sorted_keys = sorted(
                self._access_times.keys(),
                key=lambda k: self._access_times[k]
            )
            for key in sorted_keys[:len(self._cache) - max_entries]:
                if key in self._cache:
                    del self._cache[key]
                if key in self._access_times:
                    del self._access_times[key]

    def invalidate(self, pattern: str):
        """Invalidate cache entries matching pattern."""
        keys_to_delete = [
            key for key in self._cache.keys()
            if re.match(pattern, key)
        ]
        for key in keys_to_delete:
            del self._cache[key]
            if key in self._access_times:
                del self._access_times[key]

    def clear(self):
        """Clear all cache."""
        self._cache.clear()
        self._access_times.clear()

    def stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        return {
            "entries": len(self._cache),
            "enabled": self._config.enabled,
            "ttl_seconds": self._config.ttl_seconds,
        }


class RequestTransformer:
    """Transform requests before forwarding."""

    def __init__(self):
        self._transformers: List[Callable] = []

    def add_transformer(self, transformer: Callable):
        """Add a request transformer."""
        self._transformers.append(transformer)

    def transform(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Apply all transformers to request."""
        result = request.copy()
        for transformer in self._transformers:
            result = transformer(result)
        return result

    def add_header(self, name: str, value: str):
        """Add a header transformer."""
        def transformer(req: Dict[str, Any]) -> Dict[str, Any]:
            if "headers" not in req:
                req["headers"] = {}
            req["headers"][name] = value
            return req
        self._transformers.append(transformer)

    def remove_header(self, name: str):
        """Add a header removal transformer."""
        def transformer(req: Dict[str, Any]) -> Dict[str, Any]:
            if "headers" in req and name in req["headers"]:
                del req["headers"][name]
            return req
        self._transformers.append(transformer)

    def rewrite_path(self, pattern: str, replacement: str):
        """Add a path rewrite transformer."""
        def transformer(req: Dict[str, Any]) -> Dict[str, Any]:
            if "path" in req:
                req["path"] = re.sub(pattern, replacement, req["path"])
            return req
        self._transformers.append(transformer)


class ResponseTransformer:
    """Transform responses before returning."""

    def __init__(self):
        self._transformers: List[Callable] = []

    def add_transformer(self, transformer: Callable):
        """Add a response transformer."""
        self._transformers.append(transformer)

    def transform(self, response: Dict[str, Any]) -> Dict[str, Any]:
        """Apply all transformers to response."""
        result = response.copy()
        for transformer in self._transformers:
            result = transformer(result)
        return result

    def add_header(self, name: str, value: str):
        """Add a header transformer."""
        def transformer(resp: Dict[str, Any]) -> Dict[str, Any]:
            if "headers" not in resp:
                resp["headers"] = {}
            resp["headers"][name] = value
            return resp
        self._transformers.append(transformer)

    def filter_fields(self, fields_to_remove: List[str]):
        """Remove fields from response body."""
        def transformer(resp: Dict[str, Any]) -> Dict[str, Any]:
            if "body" in resp and isinstance(resp["body"], dict):
                for field in fields_to_remove:
                    resp["body"].pop(field, None)
            return resp
        self._transformers.append(transformer)


class CircuitBreaker:
    """Circuit breaker for upstream services."""

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: int = 30,
        half_open_requests: int = 3,
    ):
        self._failure_threshold = failure_threshold
        self._recovery_timeout = recovery_timeout
        self._half_open_requests = half_open_requests

        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._success_count = 0
        self._last_failure_time: Optional[float] = None
        self._half_open_successes = 0

    @property
    def state(self) -> CircuitState:
        """Get current circuit state."""
        if self._state == CircuitState.OPEN:
            # Check if we should try half-open
            if self._last_failure_time:
                elapsed = time.time() - self._last_failure_time
                if elapsed >= self._recovery_timeout:
                    self._state = CircuitState.HALF_OPEN
                    self._half_open_successes = 0
        return self._state

    def allow_request(self) -> bool:
        """Check if request should be allowed."""
        state = self.state
        if state == CircuitState.CLOSED:
            return True
        elif state == CircuitState.HALF_OPEN:
            return True  # Allow test requests
        else:  # OPEN
            return False

    def record_success(self):
        """Record a successful request."""
        if self._state == CircuitState.HALF_OPEN:
            self._half_open_successes += 1
            if self._half_open_successes >= self._half_open_requests:
                self._state = CircuitState.CLOSED
                self._failure_count = 0

        self._success_count += 1

    def record_failure(self):
        """Record a failed request."""
        self._failure_count += 1
        self._last_failure_time = time.time()

        if self._failure_count >= self._failure_threshold:
            self._state = CircuitState.OPEN

        if self._state == CircuitState.HALF_OPEN:
            self._state = CircuitState.OPEN

    def stats(self) -> Dict[str, Any]:
        """Get circuit breaker statistics."""
        return {
            "state": self.state.value,
            "failure_count": self._failure_count,
            "success_count": self._success_count,
            "failure_threshold": self._failure_threshold,
            "recovery_timeout": self._recovery_timeout,
        }


@dataclass
class APIKey:
    """API key for client authentication."""
    id: str
    key: str
    client_id: str
    name: str
    scopes: List[str] = field(default_factory=list)
    rate_limit_override: Optional[RateLimitConfig] = None
    created_at: datetime = field(default_factory=datetime.now)
    expires_at: Optional[datetime] = None
    last_used: Optional[datetime] = None
    is_active: bool = True

    def is_valid(self) -> bool:
        """Check if API key is valid."""
        if not self.is_active:
            return False
        if self.expires_at and datetime.now() > self.expires_at:
            return False
        return True

    def has_scope(self, scope: str) -> bool:
        """Check if key has required scope."""
        return "*" in self.scopes or scope in self.scopes

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "client_id": self.client_id,
            "scopes": self.scopes,
            "created_at": self.created_at.isoformat(),
            "is_active": self.is_active,
        }


@dataclass
class ClientConfig:
    """API client configuration."""
    id: str
    name: str
    description: str = ""
    contact_email: str = ""
    rate_limit: RateLimitConfig = field(default_factory=RateLimitConfig)
    allowed_scopes: List[str] = field(default_factory=lambda: ["*"])
    created_at: datetime = field(default_factory=datetime.now)
    is_active: bool = True


@dataclass
class APIClient:
    """An API client/consumer."""
    config: ClientConfig
    api_keys: List[APIKey] = field(default_factory=list)
    usage_stats: Dict[str, int] = field(default_factory=dict)

    def add_api_key(
        self,
        name: str,
        scopes: List[str] = None,
        expires_in_days: Optional[int] = None,
    ) -> APIKey:
        """Create a new API key."""
        key = APIKey(
            id=str(uuid.uuid4()),
            key=f"sk_{uuid.uuid4().hex}",
            client_id=self.config.id,
            name=name,
            scopes=scopes or self.config.allowed_scopes,
            expires_at=(
                datetime.now() + timedelta(days=expires_in_days)
                if expires_in_days else None
            ),
        )
        self.api_keys.append(key)
        return key

    def revoke_key(self, key_id: str) -> bool:
        """Revoke an API key."""
        for key in self.api_keys:
            if key.id == key_id:
                key.is_active = False
                return True
        return False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.config.id,
            "name": self.config.name,
            "description": self.config.description,
            "api_keys_count": len(self.api_keys),
            "is_active": self.config.is_active,
        }


class UsageAnalytics:
    """API usage analytics."""

    def __init__(self):
        self._requests: List[Dict[str, Any]] = []
        self._by_endpoint: Dict[str, int] = {}
        self._by_client: Dict[str, int] = {}
        self._by_status: Dict[int, int] = {}
        self._response_times: List[float] = []

    def record_request(
        self,
        client_id: str,
        endpoint: str,
        method: str,
        status_code: int,
        response_time_ms: float,
    ):
        """Record an API request."""
        self._requests.append({
            "client_id": client_id,
            "endpoint": endpoint,
            "method": method,
            "status_code": status_code,
            "response_time_ms": response_time_ms,
            "timestamp": datetime.now().isoformat(),
        })

        # Update aggregates
        self._by_endpoint[endpoint] = self._by_endpoint.get(endpoint, 0) + 1
        self._by_client[client_id] = self._by_client.get(client_id, 0) + 1
        self._by_status[status_code] = self._by_status.get(status_code, 0) + 1
        self._response_times.append(response_time_ms)

        # Keep last N requests
        if len(self._requests) > 100000:
            self._requests = self._requests[-50000:]

    def get_summary(self, hours: int = 24) -> Dict[str, Any]:
        """Get usage summary."""
        cutoff = datetime.now() - timedelta(hours=hours)
        recent = [
            r for r in self._requests
            if datetime.fromisoformat(r["timestamp"]) > cutoff
        ]

        avg_response_time = (
            sum(self._response_times[-1000:]) / len(self._response_times[-1000:])
            if self._response_times else 0
        )

        return {
            "total_requests": len(self._requests),
            "requests_last_24h": len(recent),
            "top_endpoints": sorted(
                self._by_endpoint.items(),
                key=lambda x: x[1],
                reverse=True
            )[:10],
            "top_clients": sorted(
                self._by_client.items(),
                key=lambda x: x[1],
                reverse=True
            )[:10],
            "status_codes": self._by_status,
            "avg_response_time_ms": avg_response_time,
        }

    def get_client_usage(self, client_id: str) -> Dict[str, Any]:
        """Get usage for a specific client."""
        client_requests = [
            r for r in self._requests
            if r["client_id"] == client_id
        ]

        return {
            "total_requests": len(client_requests),
            "recent_requests": client_requests[-100:],
        }


@dataclass
class APIVersion:
    """API version information."""
    version: str
    status: str = "stable"  # stable, deprecated, beta
    release_date: datetime = field(default_factory=datetime.now)
    sunset_date: Optional[datetime] = None
    changelog: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "version": self.version,
            "status": self.status,
            "release_date": self.release_date.isoformat(),
            "sunset_date": self.sunset_date.isoformat() if self.sunset_date else None,
        }


class DeveloperPortal:
    """Developer portal for API management."""

    def __init__(self):
        self._clients: Dict[str, APIClient] = {}
        self._api_keys: Dict[str, APIKey] = {}  # key -> APIKey
        self._versions: Dict[str, APIVersion] = {}

    def register_client(self, config: ClientConfig) -> APIClient:
        """Register a new API client."""
        client = APIClient(config=config)
        self._clients[config.id] = client
        return client

    def get_client(self, client_id: str) -> Optional[APIClient]:
        """Get client by ID."""
        return self._clients.get(client_id)

    def get_client_by_key(self, api_key: str) -> Optional[APIClient]:
        """Get client by API key."""
        key_obj = self._api_keys.get(api_key)
        if key_obj:
            return self._clients.get(key_obj.client_id)
        return None

    def create_api_key(
        self,
        client_id: str,
        name: str,
        scopes: List[str] = None,
    ) -> Optional[APIKey]:
        """Create API key for a client."""
        client = self._clients.get(client_id)
        if not client:
            return None

        key = client.add_api_key(name, scopes)
        self._api_keys[key.key] = key
        return key

    def validate_key(self, api_key: str) -> Tuple[bool, Optional[APIKey]]:
        """Validate an API key."""
        key_obj = self._api_keys.get(api_key)
        if not key_obj:
            return False, None
        if not key_obj.is_valid():
            return False, None
        key_obj.last_used = datetime.now()
        return True, key_obj

    def add_version(self, version: APIVersion):
        """Add an API version."""
        self._versions[version.version] = version

    def get_versions(self) -> List[APIVersion]:
        """Get all API versions."""
        return sorted(
            self._versions.values(),
            key=lambda v: v.release_date,
            reverse=True
        )

    def list_clients(self) -> List[APIClient]:
        """List all clients."""
        return list(self._clients.values())


class APIGateway:
    """
    Main API Gateway.

    Features:
    - Request routing
    - Rate limiting
    - Response caching
    - Request/response transformation
    - Circuit breaker
    - API versioning
    - Developer portal
    """

    def __init__(self):
        self._routes: Dict[str, Route] = {}
        self._rate_limiters: Dict[str, RateLimiter] = {}
        self._caches: Dict[str, ResponseCache] = {}
        self._circuit_breakers: Dict[str, CircuitBreaker] = {}
        self._request_transformer = RequestTransformer()
        self._response_transformer = ResponseTransformer()
        self._developer_portal = DeveloperPortal()
        self._analytics = UsageAnalytics()

        self._default_rate_limit = RateLimitConfig()
        self._default_cache = CacheConfig()

        self._initialize_sample_routes()

    def _initialize_sample_routes(self):
        """Initialize with sample routes."""
        # Add sample routes
        self.add_route(Route(
            id="route-users",
            path="/api/v1/users",
            methods=[HTTPMethod.GET, HTTPMethod.POST],
            upstream_url="http://users-service:8080/users",
            config=RouteConfig(
                rate_limit=RateLimitConfig(requests_per_second=100),
                cache=CacheConfig(ttl_seconds=60),
            ),
            description="User management API",
            tags=["users"],
        ))

        self.add_route(Route(
            id="route-users-id",
            path="/api/v1/users/{id}",
            methods=[HTTPMethod.GET, HTTPMethod.PUT, HTTPMethod.DELETE],
            upstream_url="http://users-service:8080/users/{id}",
            description="Single user operations",
            tags=["users"],
        ))

        self.add_route(Route(
            id="route-workflows",
            path="/api/v1/workflows",
            methods=[HTTPMethod.GET, HTTPMethod.POST],
            upstream_url="http://workflow-service:8080/workflows",
            description="Workflow management API",
            tags=["workflows"],
        ))

        # Add sample API version
        self._developer_portal.add_version(APIVersion(
            version="v1",
            status="stable",
            changelog="Initial stable release",
        ))

        # Add sample client
        client_config = ClientConfig(
            id="demo-client",
            name="Demo Client",
            description="Demo API client for testing",
            contact_email="demo@example.com",
        )
        client = self._developer_portal.register_client(client_config)
        key = self._developer_portal.create_api_key(
            "demo-client",
            "Demo Key",
            ["*"],
        )

    def add_route(self, route: Route):
        """Add a route to the gateway."""
        self._routes[route.id] = route

        # Initialize rate limiter if configured
        if route.config.rate_limit:
            self._rate_limiters[route.id] = RateLimiter(route.config.rate_limit)

        # Initialize cache if configured
        if route.config.cache:
            self._caches[route.id] = ResponseCache(route.config.cache)

        # Initialize circuit breaker if enabled
        if route.config.circuit_breaker_enabled:
            self._circuit_breakers[route.id] = CircuitBreaker()

    def remove_route(self, route_id: str):
        """Remove a route."""
        if route_id in self._routes:
            del self._routes[route_id]
        if route_id in self._rate_limiters:
            del self._rate_limiters[route_id]
        if route_id in self._caches:
            del self._caches[route_id]
        if route_id in self._circuit_breakers:
            del self._circuit_breakers[route_id]

    def find_route(self, path: str, method: str) -> Optional[Route]:
        """Find matching route for path and method."""
        for route in self._routes.values():
            if route.matches(path, method):
                return route
        return None

    async def handle_request(
        self,
        path: str,
        method: str,
        headers: Dict[str, str],
        body: Optional[str] = None,
        api_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Handle an incoming API request."""
        start_time = time.time()

        # Validate API key
        client_id = "anonymous"
        if api_key:
            valid, key_obj = self._developer_portal.validate_key(api_key)
            if not valid:
                return self._error_response(401, "Invalid or expired API key")
            client_id = key_obj.client_id

        # Find route
        route = self.find_route(path, method)
        if not route:
            return self._error_response(404, "Route not found")

        # Check deprecation
        if route.deprecated:
            headers_out = {"X-Deprecated": "true"}
            if route.deprecated_message:
                headers_out["X-Deprecation-Notice"] = route.deprecated_message

        # Check rate limit
        if route.id in self._rate_limiters:
            allowed, rate_info = self._rate_limiters[route.id].allow_request(
                client_id, path
            )
            if not allowed:
                self._analytics.record_request(
                    client_id, path, method, 429,
                    (time.time() - start_time) * 1000
                )
                return self._error_response(
                    429,
                    "Rate limit exceeded",
                    headers={
                        "X-RateLimit-Remaining": str(rate_info["remaining"]),
                        "X-RateLimit-Reset": str(rate_info["reset"]),
                        "Retry-After": str(int(rate_info.get("retry_after", 1))),
                    }
                )

        # Check cache
        if route.id in self._caches:
            cached = self._caches[route.id].get(path, method, headers)
            if cached:
                self._analytics.record_request(
                    client_id, path, method, 200,
                    (time.time() - start_time) * 1000
                )
                cached["headers"] = cached.get("headers", {})
                cached["headers"]["X-Cache"] = "HIT"
                return cached

        # Check circuit breaker
        if route.id in self._circuit_breakers:
            cb = self._circuit_breakers[route.id]
            if not cb.allow_request():
                self._analytics.record_request(
                    client_id, path, method, 503,
                    (time.time() - start_time) * 1000
                )
                return self._error_response(
                    503,
                    "Service temporarily unavailable",
                    headers={"Retry-After": "30"}
                )

        # Transform request
        request = {
            "path": path,
            "method": method,
            "headers": headers,
            "body": body,
        }
        request = self._request_transformer.transform(request)

        # Forward to upstream (simulated)
        try:
            response = await self._forward_request(route, request)

            # Record success
            if route.id in self._circuit_breakers:
                self._circuit_breakers[route.id].record_success()

            # Transform response
            response = self._response_transformer.transform(response)

            # Cache response
            if route.id in self._caches and response.get("status_code") == 200:
                self._caches[route.id].set(path, method, headers, response)
                response["headers"] = response.get("headers", {})
                response["headers"]["X-Cache"] = "MISS"

            # Record analytics
            response_time = (time.time() - start_time) * 1000
            self._analytics.record_request(
                client_id, path, method,
                response.get("status_code", 200),
                response_time
            )

            return response

        except Exception as e:
            # Record failure
            if route.id in self._circuit_breakers:
                self._circuit_breakers[route.id].record_failure()

            self._analytics.record_request(
                client_id, path, method, 500,
                (time.time() - start_time) * 1000
            )

            return self._error_response(500, str(e))

    async def _forward_request(
        self,
        route: Route,
        request: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Forward request to upstream service (simulated)."""
        # In production, this would make actual HTTP request
        await asyncio.sleep(0.01)  # Simulate network latency

        return {
            "status_code": 200,
            "body": {
                "success": True,
                "data": {"message": "Request processed"},
                "route": route.id,
            },
            "headers": {
                "Content-Type": "application/json",
                "X-Request-Id": str(uuid.uuid4()),
            },
        }

    def _error_response(
        self,
        status_code: int,
        message: str,
        headers: Dict[str, str] = None,
    ) -> Dict[str, Any]:
        """Generate error response."""
        return {
            "status_code": status_code,
            "body": {
                "error": True,
                "message": message,
                "status_code": status_code,
            },
            "headers": headers or {},
        }

    def list_routes(self) -> List[Route]:
        """List all routes."""
        return list(self._routes.values())

    def get_route(self, route_id: str) -> Optional[Route]:
        """Get route by ID."""
        return self._routes.get(route_id)

    def get_analytics(self) -> Dict[str, Any]:
        """Get gateway analytics."""
        return self._analytics.get_summary()

    def get_health(self) -> Dict[str, Any]:
        """Get gateway health status."""
        circuit_breakers = {
            route_id: cb.stats()
            for route_id, cb in self._circuit_breakers.items()
        }

        caches = {
            route_id: cache.stats()
            for route_id, cache in self._caches.items()
        }

        return {
            "status": "healthy",
            "routes": len(self._routes),
            "circuit_breakers": circuit_breakers,
            "caches": caches,
        }

    @property
    def developer_portal(self) -> DeveloperPortal:
        """Get developer portal."""
        return self._developer_portal

    @property
    def analytics(self) -> UsageAnalytics:
        """Get analytics."""
        return self._analytics


# Global API gateway instance
api_gateway = APIGateway()
