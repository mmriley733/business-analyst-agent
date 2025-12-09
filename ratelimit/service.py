"""
Rate Limit Service
Owner: Nova (SRE)

High-level rate limiting and quota management service.
"""

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
import logging

from .models import (
    RateLimitConfig,
    RateLimitRule,
    RateLimitResult,
    RateLimitStrategy,
    QuotaConfig,
    QuotaPeriod,
    QuotaResult,
)
from .limiter import RateLimiter, create_limiter, CompositeRateLimiter
from .quota import QuotaManager

logger = logging.getLogger(__name__)


class RateLimitService:
    """
    Unified rate limiting and quota service.

    Features:
    - Dynamic rate limit configuration
    - Multi-tier rate limiting
    - Quota management
    - Usage analytics
    """

    def __init__(
        self,
        config: Optional[RateLimitConfig] = None,
    ):
        self.config = config or RateLimitConfig()
        self.quota_manager = QuotaManager()

        # Limiters by tenant/user
        self._limiters: Dict[str, RateLimiter] = {}
        self._rules: Dict[str, RateLimitRule] = {}

        # Analytics
        self._request_counts: Dict[str, int] = {}
        self._rate_limited_counts: Dict[str, int] = {}

    # Rate Limiting

    async def check_rate_limit(
        self,
        key: str,
        cost: int = 1,
        tier: Optional[str] = None,
    ) -> RateLimitResult:
        """
        Check rate limit for a key.

        Args:
            key: Rate limit key (user_id, IP, etc.)
            cost: Cost of request
            tier: Optional tier for tiered limits

        Returns:
            Rate limit result
        """
        limiter = self._get_or_create_limiter(key, tier)
        result = await limiter.check(key, cost)

        # Track analytics
        self._request_counts[key] = self._request_counts.get(key, 0) + 1
        if not result.allowed:
            self._rate_limited_counts[key] = self._rate_limited_counts.get(key, 0) + 1

        return result

    def _get_or_create_limiter(
        self,
        key: str,
        tier: Optional[str] = None,
    ) -> RateLimiter:
        """Get or create limiter for key."""
        limiter_key = f"{tier or 'default'}:{key}"

        if limiter_key not in self._limiters:
            # Get limits for tier
            if tier and tier in self.config.tier_limits:
                limits = self.config.tier_limits[tier]
                rate = limits["rps"]
                burst = limits["burst"]
            else:
                rate = self.config.default_rps
                burst = self.config.default_burst

            self._limiters[limiter_key] = create_limiter(
                strategy=self.config.strategy,
                rate=rate,
                burst=burst,
            )

        return self._limiters[limiter_key]

    async def add_rule(
        self,
        name: str,
        requests_per_second: float,
        burst_size: int = 10,
        applies_to: str = "*",
        methods: Optional[List[str]] = None,
        priority: int = 100,
    ) -> RateLimitRule:
        """Add a rate limiting rule."""
        rule = RateLimitRule.create(
            name=name,
            requests_per_second=requests_per_second,
            burst_size=burst_size,
            applies_to=applies_to,
            methods=methods or ["*"],
            priority=priority,
        )

        self._rules[rule.id] = rule
        logger.info(f"Added rate limit rule: {name}")

        return rule

    async def remove_rule(self, rule_id: str) -> bool:
        """Remove a rate limiting rule."""
        if rule_id in self._rules:
            del self._rules[rule_id]
            return True
        return False

    async def list_rules(self) -> List[RateLimitRule]:
        """List all rate limiting rules."""
        return list(self._rules.values())

    async def reset_rate_limit(self, key: str) -> None:
        """Reset rate limit for a key."""
        to_delete = [k for k in self._limiters.keys() if k.endswith(f":{key}")]
        for k in to_delete:
            if k in self._limiters:
                await self._limiters[k].reset(key)
                del self._limiters[k]

    # Quota Management

    async def configure_tenant_quota(
        self,
        tenant_id: str,
        plan: str = "free",
    ) -> List[QuotaConfig]:
        """Configure quotas for a tenant based on plan."""
        return await self.quota_manager.configure_plan(tenant_id, plan)

    async def check_quota(
        self,
        tenant_id: str,
        resource_type: str,
        amount: int = 1,
    ) -> QuotaResult:
        """Check quota for a tenant."""
        return await self.quota_manager.check_quota(
            tenant_id, resource_type, amount
        )

    async def consume_quota(
        self,
        tenant_id: str,
        resource_type: str,
        amount: int = 1,
    ) -> QuotaResult:
        """Consume quota for a tenant."""
        return await self.quota_manager.consume(
            tenant_id, resource_type, amount
        )

    async def get_quota_usage(
        self,
        tenant_id: str,
        resource_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Get quota usage for a tenant."""
        return await self.quota_manager.get_usage(
            tenant_id, resource_type
        )

    async def reset_quota(
        self,
        tenant_id: str,
        resource_type: Optional[str] = None,
    ) -> None:
        """Reset quota usage for a tenant."""
        await self.quota_manager.reset_usage(tenant_id, resource_type)

    # Combined Check

    async def check(
        self,
        tenant_id: str,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        resource_type: str = "api_calls",
        tier: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Combined rate limit and quota check.

        Args:
            tenant_id: Tenant identifier
            user_id: Optional user identifier
            ip_address: Optional IP address
            resource_type: Resource type for quota
            tier: Rate limit tier

        Returns:
            Combined check result
        """
        # Build rate limit key
        if user_id:
            rate_key = f"user:{user_id}"
        elif ip_address:
            rate_key = f"ip:{ip_address}"
        else:
            rate_key = f"tenant:{tenant_id}"

        # Check rate limit
        rate_result = await self.check_rate_limit(rate_key, 1, tier)

        # Check quota
        quota_result = await self.check_quota(tenant_id, resource_type, 1)

        # Determine overall result
        allowed = rate_result.allowed and quota_result.allowed

        return {
            "allowed": allowed,
            "rate_limit": {
                "allowed": rate_result.allowed,
                "remaining": rate_result.remaining,
                "limit": rate_result.limit,
                "reset_at": rate_result.reset_at.isoformat(),
                "retry_after": rate_result.retry_after,
            },
            "quota": {
                "allowed": quota_result.allowed,
                "used": quota_result.used,
                "limit": quota_result.limit,
                "remaining": quota_result.remaining,
                "period": quota_result.period.value,
                "reset_at": quota_result.reset_at.isoformat(),
                "soft_limit_exceeded": quota_result.soft_limit_exceeded,
            },
        }

    async def consume(
        self,
        tenant_id: str,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        resource_type: str = "api_calls",
        tier: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Check and consume rate limit and quota.

        Returns:
            Consumption result
        """
        result = await self.check(
            tenant_id, user_id, ip_address, resource_type, tier
        )

        if result["allowed"]:
            # Consume quota
            await self.quota_manager.consume(tenant_id, resource_type, 1)

        return result

    # Analytics

    async def get_analytics(
        self,
        key: Optional[str] = None,
        tenant_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Get rate limiting analytics."""
        if key:
            return {
                "key": key,
                "total_requests": self._request_counts.get(key, 0),
                "rate_limited": self._rate_limited_counts.get(key, 0),
                "rate_limited_percentage": (
                    self._rate_limited_counts.get(key, 0) /
                    max(1, self._request_counts.get(key, 1)) * 100
                ),
            }

        # Aggregate stats
        total_requests = sum(self._request_counts.values())
        total_rate_limited = sum(self._rate_limited_counts.values())

        # Filter by tenant if specified
        if tenant_id:
            tenant_keys = [
                k for k in self._request_counts.keys()
                if k.startswith(f"tenant:{tenant_id}") or
                k.startswith(f"user:{tenant_id}")
            ]
            total_requests = sum(
                self._request_counts.get(k, 0) for k in tenant_keys
            )
            total_rate_limited = sum(
                self._rate_limited_counts.get(k, 0) for k in tenant_keys
            )

        return {
            "total_requests": total_requests,
            "total_rate_limited": total_rate_limited,
            "rate_limited_percentage": (
                total_rate_limited / max(1, total_requests) * 100
            ),
            "unique_keys": len(self._request_counts),
            "active_limiters": len(self._limiters),
            "rules_count": len(self._rules),
        }

    async def get_top_rate_limited(
        self,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Get top rate-limited keys."""
        sorted_keys = sorted(
            self._rate_limited_counts.items(),
            key=lambda x: x[1],
            reverse=True,
        )[:limit]

        return [
            {
                "key": key,
                "rate_limited_count": count,
                "total_requests": self._request_counts.get(key, 0),
            }
            for key, count in sorted_keys
        ]

    # Configuration

    async def update_tier_limits(
        self,
        tier: str,
        rps: float,
        burst: int,
    ) -> None:
        """Update tier rate limits."""
        self.config.tier_limits[tier] = {"rps": rps, "burst": burst}

        # Clear cached limiters for this tier
        to_delete = [k for k in self._limiters.keys() if k.startswith(f"{tier}:")]
        for k in to_delete:
            del self._limiters[k]

        logger.info(f"Updated tier limits: {tier} -> {rps} rps, {burst} burst")

    async def get_config(self) -> Dict[str, Any]:
        """Get current configuration."""
        return {
            "default_rps": self.config.default_rps,
            "default_burst": self.config.default_burst,
            "strategy": self.config.strategy.value,
            "tier_limits": self.config.tier_limits,
            "rules": [
                {
                    "id": r.id,
                    "name": r.name,
                    "rps": r.requests_per_second,
                    "burst": r.burst_size,
                    "applies_to": r.applies_to,
                    "priority": r.priority,
                    "is_enabled": r.is_enabled,
                }
                for r in self._rules.values()
            ],
        }
