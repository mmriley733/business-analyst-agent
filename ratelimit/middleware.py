"""
Rate Limit Middleware
Owner: Nova (SRE)

FastAPI middleware for rate limiting and quota enforcement.
"""

from datetime import datetime
from typing import Callable, Optional, Set
import logging

from .models import RateLimitConfig, RateLimitResult
from .limiter import RateLimiter, create_limiter, RateLimitStrategy
from .quota import QuotaManager

logger = logging.getLogger(__name__)


class RateLimitMiddleware:
    """
    FastAPI middleware for rate limiting.

    Features:
    - Per-user and per-IP rate limiting
    - Tiered limits based on subscription
    - Quota enforcement
    - Standard rate limit headers
    """

    def __init__(
        self,
        config: RateLimitConfig,
        quota_manager: Optional[QuotaManager] = None,
        get_user_tier: Optional[Callable] = None,
        excluded_paths: Optional[Set[str]] = None,
    ):
        self.config = config
        self.quota_manager = quota_manager
        self.get_user_tier = get_user_tier
        self.excluded_paths = excluded_paths or {
            "/health",
            "/metrics",
            "/docs",
            "/openapi.json",
        }

        # Create default limiter
        self._default_limiter = create_limiter(
            strategy=config.strategy,
            rate=config.default_rps,
            burst=config.default_burst,
        )

        # Create tiered limiters
        self._tier_limiters = {}
        for tier_name, limits in config.tier_limits.items():
            self._tier_limiters[tier_name] = create_limiter(
                strategy=config.strategy,
                rate=limits["rps"],
                burst=limits["burst"],
            )

        # Create rule-based limiters
        self._rule_limiters = {}
        for rule in config.rules:
            if rule.is_enabled:
                self._rule_limiters[rule.id] = (
                    rule,
                    create_limiter(
                        strategy=rule.strategy,
                        rate=rule.requests_per_second,
                        burst=rule.burst_size,
                    ),
                )

    async def __call__(self, request, call_next):
        """Process request with rate limiting."""
        # Check exclusions
        if request.url.path in self.excluded_paths:
            return await call_next(request)

        # Get identifiers
        user_id = getattr(request.state, "user_id", None)
        tenant_id = getattr(request.state, "tenant_id", None)
        ip_address = self._get_client_ip(request)

        # Determine rate limit key
        if user_id:
            rate_key = f"user:{user_id}"
        else:
            rate_key = f"ip:{ip_address}"

        # Get appropriate limiter
        limiter = await self._get_limiter(request, user_id, tenant_id)

        # Check rate limit
        result = await limiter.check(rate_key)

        if not result.allowed:
            return await self._rate_limited_response(result)

        # Check quota if configured
        if self.quota_manager and tenant_id:
            quota_result = await self.quota_manager.check_quota(
                tenant_id=tenant_id,
                resource_type="api_calls",
                amount=1,
            )

            if not quota_result.allowed:
                return await self._quota_exceeded_response(quota_result)

            # Consume quota
            await self.quota_manager.consume(
                tenant_id=tenant_id,
                resource_type="api_calls",
                amount=1,
            )

        # Process request
        response = await call_next(request)

        # Add rate limit headers
        if self.config.include_headers:
            headers = result.to_headers(self.config.header_prefix)
            for key, value in headers.items():
                response.headers[key] = value

        return response

    async def _get_limiter(
        self,
        request,
        user_id: Optional[str],
        tenant_id: Optional[str],
    ) -> RateLimiter:
        """Get appropriate rate limiter for request."""
        # Check rule-based limiters first
        for rule_id, (rule, limiter) in self._rule_limiters.items():
            if self._rule_matches(rule, request):
                return limiter

        # Check tier-based limiter
        if self.get_user_tier and user_id:
            try:
                tier = await self.get_user_tier(user_id, tenant_id)
                if tier in self._tier_limiters:
                    return self._tier_limiters[tier]
            except Exception as e:
                logger.warning(f"Error getting user tier: {e}")

        return self._default_limiter

    def _rule_matches(self, rule, request) -> bool:
        """Check if a rule matches the request."""
        # Check path
        if rule.applies_to != "*":
            import fnmatch
            if not fnmatch.fnmatch(request.url.path, rule.applies_to):
                return False

        # Check method
        if "*" not in rule.methods:
            if request.method not in rule.methods:
                return False

        return True

    def _get_client_ip(self, request) -> str:
        """Extract client IP address."""
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()

        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip

        return request.client.host if request.client else "unknown"

    async def _rate_limited_response(self, result: RateLimitResult):
        """Create rate limited response."""
        from fastapi.responses import JSONResponse

        headers = result.to_headers(self.config.header_prefix)

        return JSONResponse(
            status_code=429,
            content={
                "error": "rate_limit_exceeded",
                "message": "Too many requests",
                "retry_after": result.retry_after,
            },
            headers=headers,
        )

    async def _quota_exceeded_response(self, result):
        """Create quota exceeded response."""
        from fastapi.responses import JSONResponse

        return JSONResponse(
            status_code=429,
            content={
                "error": "quota_exceeded",
                "message": result.message or "Usage quota exceeded",
                "used": result.used,
                "limit": result.limit,
                "reset_at": result.reset_at.isoformat(),
            },
        )


def create_rate_limit_dependency(
    limiter: RateLimiter,
    key_func: Optional[Callable] = None,
):
    """
    Create a FastAPI dependency for rate limiting.

    Usage:
        from fastapi import Depends

        limiter = TokenBucketLimiter(rate=10, burst=20)
        rate_limit = create_rate_limit_dependency(limiter)

        @app.get("/api/resource")
        async def get_resource(_: None = Depends(rate_limit)):
            return {"data": "value"}
    """
    async def dependency(request):
        # Get rate limit key
        if key_func:
            key = await key_func(request)
        else:
            user_id = getattr(request.state, "user_id", None)
            if user_id:
                key = f"user:{user_id}"
            else:
                ip = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
                ip = ip or (request.client.host if request.client else "unknown")
                key = f"ip:{ip}"

        result = await limiter.check(key)

        if not result.allowed:
            from fastapi import HTTPException
            raise HTTPException(
                status_code=429,
                detail={
                    "error": "rate_limit_exceeded",
                    "retry_after": result.retry_after,
                },
                headers=result.to_headers("X-RateLimit"),
            )

        return result

    return dependency


class RateLimitDecorator:
    """
    Decorator for rate limiting specific endpoints.

    Usage:
        rate_limiter = RateLimitDecorator(rate=10, burst=20)

        @app.get("/api/resource")
        @rate_limiter(key="user_id")
        async def get_resource():
            return {"data": "value"}
    """

    def __init__(
        self,
        rate: float,
        burst: int,
        strategy: RateLimitStrategy = RateLimitStrategy.TOKEN_BUCKET,
    ):
        self.limiter = create_limiter(strategy, rate, burst)

    def __call__(self, key: str = "ip"):
        def decorator(func: Callable):
            async def wrapper(*args, **kwargs):
                # Extract key from request
                request = kwargs.get("request")
                if not request:
                    # Try to find request in args
                    for arg in args:
                        if hasattr(arg, "state"):
                            request = arg
                            break

                if request:
                    if key == "user_id":
                        rate_key = f"user:{getattr(request.state, 'user_id', 'anonymous')}"
                    elif key == "tenant_id":
                        rate_key = f"tenant:{getattr(request.state, 'tenant_id', 'default')}"
                    else:
                        ip = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
                        ip = ip or (request.client.host if request.client else "unknown")
                        rate_key = f"ip:{ip}"
                else:
                    rate_key = "default"

                result = await self.limiter.check(rate_key)

                if not result.allowed:
                    from fastapi import HTTPException
                    raise HTTPException(
                        status_code=429,
                        detail="Rate limit exceeded",
                    )

                return await func(*args, **kwargs)

            return wrapper
        return decorator
