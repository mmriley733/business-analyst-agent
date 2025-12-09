"""
Quota Manager
Owner: Nova (SRE)

Usage quota tracking and enforcement.
"""

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
import asyncio
import logging

from .models import (
    QuotaConfig,
    QuotaPeriod,
    QuotaResult,
    UsageRecord,
    QUOTA_PLANS,
)

logger = logging.getLogger(__name__)


class QuotaManager:
    """
    Usage quota management.

    Features:
    - Multi-resource quota tracking
    - Period-based limits (daily, monthly, etc.)
    - Soft limits for warnings
    - Usage reporting
    """

    def __init__(self):
        self._quotas: Dict[str, QuotaConfig] = {}
        self._usage: Dict[str, UsageRecord] = {}  # key: tenant_id:resource:period
        self._lock = asyncio.Lock()

    def _get_usage_key(
        self,
        tenant_id: str,
        resource_type: str,
        period: QuotaPeriod,
    ) -> str:
        """Generate usage record key."""
        return f"{tenant_id}:{resource_type}:{period.value}"

    async def configure_quota(
        self,
        tenant_id: str,
        resource_type: str,
        limit: int,
        period: QuotaPeriod,
        soft_limit: Optional[int] = None,
        name: Optional[str] = None,
    ) -> QuotaConfig:
        """Configure a quota for a tenant."""
        quota = QuotaConfig.create(
            name=name or f"{resource_type}_{period.value}",
            resource_type=resource_type,
            limit=limit,
            period=period,
            soft_limit=soft_limit,
        )

        key = f"{tenant_id}:{resource_type}:{period.value}"
        self._quotas[key] = quota

        logger.info(
            f"Configured quota: {tenant_id} {resource_type} "
            f"{limit}/{period.value}"
        )

        return quota

    async def configure_plan(
        self,
        tenant_id: str,
        plan_name: str,
    ) -> List[QuotaConfig]:
        """Configure quotas from a predefined plan."""
        plan = QUOTA_PLANS.get(plan_name)
        if not plan:
            raise ValueError(f"Unknown plan: {plan_name}")

        quotas = []
        for resource_type, limits in plan.items():
            for period_name, limit in limits.items():
                if limit == -1:
                    continue  # Unlimited

                period = QuotaPeriod.DAY if period_name == "daily" else QuotaPeriod.MONTH
                quota = await self.configure_quota(
                    tenant_id=tenant_id,
                    resource_type=resource_type,
                    limit=limit,
                    period=period,
                    soft_limit=int(limit * 0.8),  # 80% soft limit
                    name=f"{resource_type}_{period_name}",
                )
                quotas.append(quota)

        return quotas

    async def check_quota(
        self,
        tenant_id: str,
        resource_type: str,
        amount: int = 1,
    ) -> QuotaResult:
        """
        Check if usage is within quota.

        Args:
            tenant_id: Tenant identifier
            resource_type: Type of resource
            amount: Amount to consume

        Returns:
            Quota check result
        """
        # Find applicable quotas
        applicable_quotas = [
            (key, quota) for key, quota in self._quotas.items()
            if key.startswith(f"{tenant_id}:{resource_type}:")
        ]

        if not applicable_quotas:
            # No quota configured - allow
            return QuotaResult(
                allowed=True,
                used=0,
                limit=-1,
                remaining=-1,
                period=QuotaPeriod.MONTH,
                reset_at=datetime.utcnow() + timedelta(days=30),
            )

        # Check each quota period
        results = []
        for key, quota in applicable_quotas:
            if not quota.is_enabled:
                continue

            usage_key = self._get_usage_key(
                tenant_id, resource_type, quota.period
            )

            async with self._lock:
                # Get or create usage record
                usage = self._usage.get(usage_key)
                now = datetime.utcnow()

                if usage is None or (usage.period_end and now >= usage.period_end):
                    # Create new usage record
                    usage = UsageRecord.create(
                        tenant_id=tenant_id,
                        resource_type=resource_type,
                        period=quota.period,
                    )
                    self._usage[usage_key] = usage

                # Check limit
                if usage.count + amount > quota.limit:
                    results.append(QuotaResult(
                        allowed=False,
                        used=usage.count,
                        limit=quota.limit,
                        remaining=quota.limit - usage.count,
                        period=quota.period,
                        reset_at=usage.period_end or now + timedelta(days=1),
                        message=f"Quota exceeded for {resource_type}",
                    ))
                else:
                    soft_exceeded = False
                    if quota.soft_limit and usage.count + amount > quota.soft_limit:
                        soft_exceeded = True

                    results.append(QuotaResult(
                        allowed=True,
                        used=usage.count,
                        limit=quota.limit,
                        remaining=quota.limit - usage.count - amount,
                        period=quota.period,
                        reset_at=usage.period_end or now + timedelta(days=1),
                        soft_limit_exceeded=soft_exceeded,
                        message="Approaching quota limit" if soft_exceeded else None,
                    ))

        # Return most restrictive result
        for result in results:
            if not result.allowed:
                return result

        # All allowed - return the most restrictive
        if results:
            return min(results, key=lambda r: r.remaining)

        return QuotaResult(
            allowed=True,
            used=0,
            limit=-1,
            remaining=-1,
            period=QuotaPeriod.MONTH,
            reset_at=datetime.utcnow() + timedelta(days=30),
        )

    async def consume(
        self,
        tenant_id: str,
        resource_type: str,
        amount: int = 1,
    ) -> QuotaResult:
        """
        Consume quota.

        Args:
            tenant_id: Tenant identifier
            resource_type: Type of resource
            amount: Amount to consume

        Returns:
            Quota result after consumption
        """
        # Check first
        result = await self.check_quota(tenant_id, resource_type, amount)

        if not result.allowed:
            return result

        # Update all applicable usage records
        applicable_quotas = [
            (key, quota) for key, quota in self._quotas.items()
            if key.startswith(f"{tenant_id}:{resource_type}:")
        ]

        async with self._lock:
            for key, quota in applicable_quotas:
                usage_key = self._get_usage_key(
                    tenant_id, resource_type, quota.period
                )

                if usage_key in self._usage:
                    self._usage[usage_key].count += amount

        # Return updated result
        return await self.check_quota(tenant_id, resource_type, 0)

    async def get_usage(
        self,
        tenant_id: str,
        resource_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Get usage statistics.

        Args:
            tenant_id: Tenant identifier
            resource_type: Optional filter by resource type

        Returns:
            Usage statistics
        """
        result = {
            "tenant_id": tenant_id,
            "resources": {},
        }

        for key, usage in self._usage.items():
            if not key.startswith(f"{tenant_id}:"):
                continue

            parts = key.split(":")
            if len(parts) < 3:
                continue

            res_type = parts[1]
            period = parts[2]

            if resource_type and res_type != resource_type:
                continue

            if res_type not in result["resources"]:
                result["resources"][res_type] = {}

            # Get quota for this resource/period
            quota_key = f"{tenant_id}:{res_type}:{period}"
            quota = self._quotas.get(quota_key)

            result["resources"][res_type][period] = {
                "used": usage.count,
                "limit": quota.limit if quota else -1,
                "remaining": (quota.limit - usage.count) if quota else -1,
                "period_start": usage.period_start.isoformat(),
                "period_end": usage.period_end.isoformat() if usage.period_end else None,
            }

        return result

    async def reset_usage(
        self,
        tenant_id: str,
        resource_type: Optional[str] = None,
    ) -> None:
        """Reset usage records."""
        keys_to_delete = []

        for key in self._usage.keys():
            if key.startswith(f"{tenant_id}:"):
                if resource_type is None or f":{resource_type}:" in key:
                    keys_to_delete.append(key)

        async with self._lock:
            for key in keys_to_delete:
                del self._usage[key]

    async def get_quota_summary(
        self,
        tenant_id: str,
    ) -> Dict[str, Any]:
        """Get summary of all quotas for a tenant."""
        summary = {
            "tenant_id": tenant_id,
            "quotas": [],
        }

        for key, quota in self._quotas.items():
            if not key.startswith(f"{tenant_id}:"):
                continue

            usage_key = key
            usage = self._usage.get(usage_key)

            summary["quotas"].append({
                "name": quota.name,
                "resource_type": quota.resource_type,
                "limit": quota.limit,
                "period": quota.period.value,
                "used": usage.count if usage else 0,
                "remaining": (quota.limit - usage.count) if usage else quota.limit,
                "soft_limit": quota.soft_limit,
                "is_enabled": quota.is_enabled,
            })

        return summary

    async def cleanup_expired(self) -> int:
        """Clean up expired usage records."""
        now = datetime.utcnow()
        expired = []

        for key, usage in self._usage.items():
            if usage.period_end and now >= usage.period_end:
                expired.append(key)

        async with self._lock:
            for key in expired:
                del self._usage[key]

        return len(expired)
