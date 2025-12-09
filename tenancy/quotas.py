"""
Resource Quotas

Per-tenant resource limits and usage tracking.
"""

from dataclasses import dataclass, field
from typing import Dict, Optional, Any
from datetime import datetime, timedelta
from enum import Enum
import asyncio

from .tenant import Tenant, TenantTier
from .isolation import get_current_tenant


class ResourceType(Enum):
    """Types of resources that can be quota-limited."""
    API_REQUESTS = "api_requests"
    LLM_TOKENS = "llm_tokens"
    STORAGE_BYTES = "storage_bytes"
    ACTIVE_AGENTS = "active_agents"
    ACTIVE_WORKFLOWS = "active_workflows"
    PROJECTS = "projects"
    USERS = "users"


@dataclass
class ResourceQuota:
    """Quota limits for a resource."""
    resource_type: ResourceType
    limit: int
    period: Optional[timedelta] = None  # None means lifetime limit
    current_usage: int = 0
    last_reset: datetime = field(default_factory=datetime.now)

    def is_exceeded(self) -> bool:
        """Check if quota is exceeded."""
        return self.current_usage >= self.limit

    def remaining(self) -> int:
        """Get remaining quota."""
        return max(0, self.limit - self.current_usage)

    def usage_percent(self) -> float:
        """Get usage as percentage."""
        if self.limit == 0:
            return 100.0
        return (self.current_usage / self.limit) * 100

    def should_reset(self) -> bool:
        """Check if quota period has elapsed and should reset."""
        if not self.period:
            return False
        return datetime.now() - self.last_reset >= self.period

    def reset(self) -> None:
        """Reset quota usage."""
        self.current_usage = 0
        self.last_reset = datetime.now()

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "resource_type": self.resource_type.value,
            "limit": self.limit,
            "period_seconds": self.period.total_seconds() if self.period else None,
            "current_usage": self.current_usage,
            "remaining": self.remaining(),
            "usage_percent": self.usage_percent(),
            "last_reset": self.last_reset.isoformat(),
        }


class QuotaExceededError(Exception):
    """Raised when a resource quota is exceeded."""

    def __init__(self, resource_type: ResourceType, limit: int, current: int):
        self.resource_type = resource_type
        self.limit = limit
        self.current = current
        super().__init__(
            f"Quota exceeded for {resource_type.value}: "
            f"{current}/{limit}"
        )


# Default quotas per tier
DEFAULT_QUOTAS = {
    TenantTier.FREE: {
        ResourceType.API_REQUESTS: (1000, timedelta(days=1)),      # 1000/day
        ResourceType.LLM_TOKENS: (100000, timedelta(days=30)),     # 100k/month
        ResourceType.STORAGE_BYTES: (100 * 1024 * 1024, None),     # 100MB total
        ResourceType.ACTIVE_AGENTS: (2, None),                      # 2 concurrent
        ResourceType.ACTIVE_WORKFLOWS: (1, None),                   # 1 concurrent
        ResourceType.PROJECTS: (3, None),                           # 3 total
        ResourceType.USERS: (1, None),                              # 1 user
    },
    TenantTier.STARTER: {
        ResourceType.API_REQUESTS: (10000, timedelta(days=1)),     # 10k/day
        ResourceType.LLM_TOKENS: (1000000, timedelta(days=30)),    # 1M/month
        ResourceType.STORAGE_BYTES: (1024 * 1024 * 1024, None),    # 1GB
        ResourceType.ACTIVE_AGENTS: (5, None),
        ResourceType.ACTIVE_WORKFLOWS: (3, None),
        ResourceType.PROJECTS: (10, None),
        ResourceType.USERS: (5, None),
    },
    TenantTier.PROFESSIONAL: {
        ResourceType.API_REQUESTS: (100000, timedelta(days=1)),    # 100k/day
        ResourceType.LLM_TOKENS: (10000000, timedelta(days=30)),   # 10M/month
        ResourceType.STORAGE_BYTES: (10 * 1024 * 1024 * 1024, None),  # 10GB
        ResourceType.ACTIVE_AGENTS: (15, None),
        ResourceType.ACTIVE_WORKFLOWS: (10, None),
        ResourceType.PROJECTS: (50, None),
        ResourceType.USERS: (25, None),
    },
    TenantTier.ENTERPRISE: {
        ResourceType.API_REQUESTS: (1000000, timedelta(days=1)),   # 1M/day
        ResourceType.LLM_TOKENS: (100000000, timedelta(days=30)),  # 100M/month
        ResourceType.STORAGE_BYTES: (100 * 1024 * 1024 * 1024, None),  # 100GB
        ResourceType.ACTIVE_AGENTS: (50, None),
        ResourceType.ACTIVE_WORKFLOWS: (50, None),
        ResourceType.PROJECTS: (500, None),
        ResourceType.USERS: (100, None),
    },
}


class QuotaManager:
    """Manage resource quotas for tenants."""

    def __init__(self, redis_client=None):
        self.redis = redis_client
        self._local_cache: Dict[str, Dict[ResourceType, ResourceQuota]] = {}
        self._lock = asyncio.Lock()

    async def get_quotas(self, tenant: Optional[Tenant] = None) -> Dict[ResourceType, ResourceQuota]:
        """Get all quotas for a tenant."""
        tenant = tenant or get_current_tenant()
        if not tenant:
            raise ValueError("No tenant context")

        cache_key = tenant.id

        if cache_key in self._local_cache:
            quotas = self._local_cache[cache_key]
            # Check for resets
            for quota in quotas.values():
                if quota.should_reset():
                    quota.reset()
            return quotas

        # Load from storage or create defaults
        quotas = await self._load_quotas(tenant)

        if not quotas:
            quotas = self._create_default_quotas(tenant)
            await self._save_quotas(tenant, quotas)

        self._local_cache[cache_key] = quotas
        return quotas

    async def get_quota(
        self,
        resource_type: ResourceType,
        tenant: Optional[Tenant] = None
    ) -> ResourceQuota:
        """Get quota for a specific resource."""
        quotas = await self.get_quotas(tenant)
        return quotas.get(resource_type)

    async def check_quota(
        self,
        resource_type: ResourceType,
        amount: int = 1,
        tenant: Optional[Tenant] = None
    ) -> bool:
        """Check if quota allows the requested amount."""
        quota = await self.get_quota(resource_type, tenant)
        if not quota:
            return True  # No quota = unlimited

        if quota.should_reset():
            quota.reset()

        return quota.current_usage + amount <= quota.limit

    async def consume(
        self,
        resource_type: ResourceType,
        amount: int = 1,
        tenant: Optional[Tenant] = None
    ) -> ResourceQuota:
        """Consume quota for a resource."""
        tenant = tenant or get_current_tenant()
        if not tenant:
            raise ValueError("No tenant context")

        async with self._lock:
            quota = await self.get_quota(resource_type, tenant)
            if not quota:
                return None

            if quota.should_reset():
                quota.reset()

            if quota.current_usage + amount > quota.limit:
                raise QuotaExceededError(
                    resource_type,
                    quota.limit,
                    quota.current_usage + amount
                )

            quota.current_usage += amount
            await self._save_quota(tenant, quota)

            return quota

    async def release(
        self,
        resource_type: ResourceType,
        amount: int = 1,
        tenant: Optional[Tenant] = None
    ) -> ResourceQuota:
        """Release consumed quota (for concurrent resources)."""
        tenant = tenant or get_current_tenant()
        if not tenant:
            raise ValueError("No tenant context")

        async with self._lock:
            quota = await self.get_quota(resource_type, tenant)
            if not quota:
                return None

            quota.current_usage = max(0, quota.current_usage - amount)
            await self._save_quota(tenant, quota)

            return quota

    async def set_usage(
        self,
        resource_type: ResourceType,
        amount: int,
        tenant: Optional[Tenant] = None
    ) -> ResourceQuota:
        """Set quota usage to a specific amount."""
        tenant = tenant or get_current_tenant()
        if not tenant:
            raise ValueError("No tenant context")

        async with self._lock:
            quota = await self.get_quota(resource_type, tenant)
            if not quota:
                return None

            quota.current_usage = amount
            await self._save_quota(tenant, quota)

            return quota

    async def get_usage_summary(
        self,
        tenant: Optional[Tenant] = None
    ) -> Dict[str, Any]:
        """Get usage summary for all resources."""
        quotas = await self.get_quotas(tenant)

        return {
            resource_type.value: quota.to_dict()
            for resource_type, quota in quotas.items()
        }

    def _create_default_quotas(self, tenant: Tenant) -> Dict[ResourceType, ResourceQuota]:
        """Create default quotas based on tenant tier."""
        tier_quotas = DEFAULT_QUOTAS.get(tenant.tier, DEFAULT_QUOTAS[TenantTier.FREE])

        quotas = {}
        for resource_type, (limit, period) in tier_quotas.items():
            quotas[resource_type] = ResourceQuota(
                resource_type=resource_type,
                limit=limit,
                period=period
            )

        return quotas

    async def _load_quotas(self, tenant: Tenant) -> Optional[Dict[ResourceType, ResourceQuota]]:
        """Load quotas from storage."""
        if self.redis:
            try:
                import json
                data = await self.redis.get(f"quotas:{tenant.id}")
                if data:
                    quotas_data = json.loads(data)
                    quotas = {}
                    for rt_value, q_data in quotas_data.items():
                        rt = ResourceType(rt_value)
                        quotas[rt] = ResourceQuota(
                            resource_type=rt,
                            limit=q_data["limit"],
                            period=timedelta(seconds=q_data["period_seconds"]) if q_data.get("period_seconds") else None,
                            current_usage=q_data["current_usage"],
                            last_reset=datetime.fromisoformat(q_data["last_reset"])
                        )
                    return quotas
            except Exception:
                pass
        return None

    async def _save_quotas(self, tenant: Tenant, quotas: Dict[ResourceType, ResourceQuota]) -> None:
        """Save all quotas to storage."""
        if self.redis:
            try:
                import json
                data = {
                    rt.value: q.to_dict()
                    for rt, q in quotas.items()
                }
                await self.redis.set(
                    f"quotas:{tenant.id}",
                    json.dumps(data),
                    ex=86400  # 24 hour expiry
                )
            except Exception:
                pass

    async def _save_quota(self, tenant: Tenant, quota: ResourceQuota) -> None:
        """Save single quota to storage."""
        quotas = self._local_cache.get(tenant.id, {})
        quotas[quota.resource_type] = quota
        self._local_cache[tenant.id] = quotas
        await self._save_quotas(tenant, quotas)


# Decorator for quota enforcement
def require_quota(resource_type: ResourceType, amount: int = 1):
    """Decorator to enforce quota before executing function."""
    def decorator(func):
        async def async_wrapper(*args, **kwargs):
            await quota_manager.consume(resource_type, amount)
            try:
                return await func(*args, **kwargs)
            except Exception:
                # Release on failure for concurrent resources
                if resource_type in (ResourceType.ACTIVE_AGENTS, ResourceType.ACTIVE_WORKFLOWS):
                    await quota_manager.release(resource_type, amount)
                raise

        def sync_wrapper(*args, **kwargs):
            import asyncio
            asyncio.get_event_loop().run_until_complete(
                quota_manager.consume(resource_type, amount)
            )
            try:
                return func(*args, **kwargs)
            except Exception:
                if resource_type in (ResourceType.ACTIVE_AGENTS, ResourceType.ACTIVE_WORKFLOWS):
                    asyncio.get_event_loop().run_until_complete(
                        quota_manager.release(resource_type, amount)
                    )
                raise

        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


# Global quota manager
quota_manager = QuotaManager()
