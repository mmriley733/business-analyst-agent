"""
Plan Management
Owner: Dev (Coder Agent)

Billing plans, quotas, and enforcement.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from .models import (
    BillingPlan,
    PlanTier,
    PlanPricing,
    UsageLimit,
    Subscription,
    UsageType,
)
from .metering import UsageMeter

logger = logging.getLogger(__name__)


# Default plans
DEFAULT_PLANS = [
    BillingPlan(
        id="free",
        name="Free",
        tier=PlanTier.FREE,
        base_price=0.0,
        description="Get started with AI agents",
        features=[
            "1 agent",
            "100 API calls/month",
            "10,000 tokens/month",
            "Community support",
        ],
        limits=[
            UsageLimit(UsageType.API_CALL, 100, "month"),
            UsageLimit(UsageType.TOKEN_INPUT, 10000, "month"),
            UsageLimit(UsageType.TOKEN_OUTPUT, 10000, "month"),
            UsageLimit(UsageType.AGENT_EXECUTION, 10, "month"),
        ],
    ),
    BillingPlan(
        id="starter",
        name="Starter",
        tier=PlanTier.STARTER,
        base_price=29.0,
        description="For individuals and small teams",
        features=[
            "5 agents",
            "10,000 API calls/month",
            "1M tokens/month",
            "Email support",
            "Basic analytics",
        ],
        limits=[
            UsageLimit(UsageType.API_CALL, 10000, "month"),
            UsageLimit(UsageType.TOKEN_INPUT, 1000000, "month"),
            UsageLimit(UsageType.TOKEN_OUTPUT, 500000, "month"),
            UsageLimit(UsageType.AGENT_EXECUTION, 1000, "month"),
        ],
        pricing=[
            PlanPricing(UsageType.API_CALL, 0.001, 10000, 0.002),
            PlanPricing(UsageType.TOKEN_INPUT, 0.00001, 1000000, 0.00002),
            PlanPricing(UsageType.TOKEN_OUTPUT, 0.00003, 500000, 0.00005),
        ],
        trial_days=14,
    ),
    BillingPlan(
        id="professional",
        name="Professional",
        tier=PlanTier.PROFESSIONAL,
        base_price=99.0,
        description="For growing businesses",
        features=[
            "Unlimited agents",
            "100,000 API calls/month",
            "10M tokens/month",
            "Priority support",
            "Advanced analytics",
            "Custom workflows",
            "Team management",
        ],
        limits=[
            UsageLimit(UsageType.API_CALL, 100000, "month"),
            UsageLimit(UsageType.TOKEN_INPUT, 10000000, "month"),
            UsageLimit(UsageType.TOKEN_OUTPUT, 5000000, "month"),
            UsageLimit(UsageType.AGENT_EXECUTION, 10000, "month"),
        ],
        pricing=[
            PlanPricing(UsageType.API_CALL, 0.0008, 100000, 0.001),
            PlanPricing(UsageType.TOKEN_INPUT, 0.000008, 10000000, 0.00001),
            PlanPricing(UsageType.TOKEN_OUTPUT, 0.000025, 5000000, 0.00003),
        ],
        trial_days=14,
    ),
    BillingPlan(
        id="enterprise",
        name="Enterprise",
        tier=PlanTier.ENTERPRISE,
        base_price=499.0,
        description="For large organizations",
        features=[
            "Unlimited everything",
            "Dedicated support",
            "Custom integrations",
            "SLA guarantees",
            "SOC 2 compliance",
            "SSO/SAML",
            "Audit logs",
        ],
        limits=[],  # No limits
        is_public=False,
    ),
]


@dataclass
class QuotaUsage:
    """Current quota usage."""
    usage_type: UsageType
    used: float = 0.0
    limit: float = 0.0
    remaining: float = 0.0
    percentage: float = 0.0
    is_exceeded: bool = False
    soft_limit_reached: bool = False


class PlanManager:
    """
    Manages billing plans and subscriptions.
    """

    def __init__(self):
        self._plans: Dict[str, BillingPlan] = {}
        self._subscriptions: Dict[str, Subscription] = {}  # org_id -> subscription

        # Load default plans
        for plan in DEFAULT_PLANS:
            self._plans[plan.id] = plan

    def get_plan(self, plan_id: str) -> Optional[BillingPlan]:
        """Get a plan by ID."""
        return self._plans.get(plan_id)

    def list_plans(self, public_only: bool = True) -> List[BillingPlan]:
        """List available plans."""
        plans = list(self._plans.values())
        if public_only:
            plans = [p for p in plans if p.is_public and p.is_active]
        return sorted(plans, key=lambda p: p.base_price)

    def add_plan(self, plan: BillingPlan):
        """Add a custom plan."""
        self._plans[plan.id] = plan
        logger.info(f"Added plan: {plan.name}")

    def create_subscription(
        self,
        organization_id: str,
        plan_id: str,
        billing_email: str = "",
        trial: bool = True,
    ) -> Subscription:
        """Create a new subscription."""
        plan = self._plans.get(plan_id)
        if not plan:
            raise ValueError(f"Plan not found: {plan_id}")

        now = datetime.utcnow()

        subscription = Subscription(
            organization_id=organization_id,
            plan_id=plan_id,
            billing_email=billing_email,
            current_period_start=now,
        )

        # Calculate period end
        if plan.billing_period == "month":
            subscription.current_period_end = now + timedelta(days=30)
        else:
            subscription.current_period_end = now + timedelta(days=365)

        # Set trial
        if trial and plan.trial_days > 0:
            subscription.status = "trialing"
            subscription.trial_end = now + timedelta(days=plan.trial_days)

        self._subscriptions[organization_id] = subscription
        logger.info(f"Created subscription for {organization_id} on plan {plan_id}")

        return subscription

    def get_subscription(self, organization_id: str) -> Optional[Subscription]:
        """Get subscription for organization."""
        return self._subscriptions.get(organization_id)

    def update_subscription(
        self,
        organization_id: str,
        plan_id: str = None,
        status: str = None,
    ) -> Optional[Subscription]:
        """Update subscription."""
        subscription = self._subscriptions.get(organization_id)
        if not subscription:
            return None

        if plan_id:
            subscription.plan_id = plan_id

        if status:
            subscription.status = status
            if status == "cancelled":
                subscription.cancelled_at = datetime.utcnow()

        return subscription

    def cancel_subscription(
        self,
        organization_id: str,
        immediate: bool = False,
    ) -> Optional[Subscription]:
        """Cancel a subscription."""
        subscription = self._subscriptions.get(organization_id)
        if not subscription:
            return None

        subscription.cancelled_at = datetime.utcnow()

        if immediate:
            subscription.status = "cancelled"
        else:
            # Cancel at end of period
            subscription.status = "active"  # Still active until period end

        logger.info(f"Cancelled subscription for {organization_id}")
        return subscription

    def get_current_plan(self, organization_id: str) -> Optional[BillingPlan]:
        """Get current plan for organization."""
        subscription = self._subscriptions.get(organization_id)
        if not subscription:
            return self._plans.get("free")

        return self._plans.get(subscription.plan_id)


class QuotaEnforcer:
    """
    Enforces usage quotas.
    """

    def __init__(
        self,
        plan_manager: PlanManager,
        meter: UsageMeter,
    ):
        self.plan_manager = plan_manager
        self.meter = meter
        self._blocked_orgs: Dict[str, datetime] = {}

    def check_quota(
        self,
        organization_id: str,
        usage_type: UsageType,
        quantity: float = 1.0,
    ) -> QuotaUsage:
        """Check quota for usage type."""
        plan = self.plan_manager.get_current_plan(organization_id)
        if not plan:
            return QuotaUsage(usage_type=usage_type)

        limit_config = plan.get_limit(usage_type)
        if not limit_config:
            # No limit
            return QuotaUsage(
                usage_type=usage_type,
                limit=float("inf"),
                remaining=float("inf"),
            )

        # Get current usage
        current = self.meter.get_aggregate(organization_id)
        used = current.get(usage_type.value, 0.0)

        remaining = max(0, limit_config.limit - used)
        percentage = (used / limit_config.limit * 100) if limit_config.limit > 0 else 0

        quota = QuotaUsage(
            usage_type=usage_type,
            used=used,
            limit=limit_config.limit,
            remaining=remaining,
            percentage=percentage,
            is_exceeded=used + quantity > limit_config.limit,
        )

        if limit_config.soft_limit:
            quota.soft_limit_reached = used >= limit_config.soft_limit

        return quota

    def can_use(
        self,
        organization_id: str,
        usage_type: UsageType,
        quantity: float = 1.0,
    ) -> bool:
        """Check if usage is allowed."""
        # Check if blocked
        if organization_id in self._blocked_orgs:
            return False

        quota = self.check_quota(organization_id, usage_type, quantity)
        return not quota.is_exceeded

    def enforce(
        self,
        organization_id: str,
        usage_type: UsageType,
        quantity: float = 1.0,
    ) -> Dict[str, Any]:
        """Enforce quota, returning status."""
        quota = self.check_quota(organization_id, usage_type, quantity)

        result = {
            "allowed": not quota.is_exceeded,
            "usage_type": usage_type.value,
            "used": quota.used,
            "limit": quota.limit,
            "remaining": quota.remaining,
            "percentage": quota.percentage,
        }

        if quota.is_exceeded:
            result["error"] = f"Quota exceeded for {usage_type.value}"
            result["upgrade_available"] = True

        if quota.soft_limit_reached:
            result["warning"] = f"Approaching limit for {usage_type.value}"

        return result

    def block_organization(self, organization_id: str, reason: str = ""):
        """Block organization from using services."""
        self._blocked_orgs[organization_id] = datetime.utcnow()
        logger.warning(f"Blocked organization {organization_id}: {reason}")

    def unblock_organization(self, organization_id: str):
        """Unblock organization."""
        if organization_id in self._blocked_orgs:
            del self._blocked_orgs[organization_id]

    def get_all_quotas(self, organization_id: str) -> List[QuotaUsage]:
        """Get all quota statuses for organization."""
        plan = self.plan_manager.get_current_plan(organization_id)
        if not plan:
            return []

        quotas = []
        for limit in plan.limits:
            quota = self.check_quota(organization_id, limit.usage_type)
            quotas.append(quota)

        return quotas


class OverageHandler:
    """
    Handles usage overages.
    """

    def __init__(
        self,
        plan_manager: PlanManager,
        meter: UsageMeter,
    ):
        self.plan_manager = plan_manager
        self.meter = meter
        self._overage_records: Dict[str, List[Dict[str, Any]]] = {}

    def calculate_overage(
        self,
        organization_id: str,
        start_time: datetime,
        end_time: datetime,
    ) -> Dict[str, Any]:
        """Calculate overage charges for period."""
        plan = self.plan_manager.get_current_plan(organization_id)
        if not plan:
            return {"total": 0.0, "by_type": {}}

        records = self.meter.get_records(
            organization_id=organization_id,
            start_time=start_time,
            end_time=end_time,
        )

        # Aggregate by type
        by_type: Dict[str, float] = {}
        for record in records:
            type_key = record.usage_type.value
            by_type[type_key] = by_type.get(type_key, 0.0) + record.quantity

        # Calculate overages
        overages = {}
        total_overage = 0.0

        for usage_type, quantity in by_type.items():
            pricing = None
            for p in plan.pricing:
                if p.usage_type.value == usage_type:
                    pricing = p
                    break

            if not pricing:
                continue

            if quantity > pricing.included_quantity:
                overage_quantity = quantity - pricing.included_quantity
                overage_cost = overage_quantity * pricing.overage_price

                overages[usage_type] = {
                    "total_used": quantity,
                    "included": pricing.included_quantity,
                    "overage_quantity": overage_quantity,
                    "overage_rate": pricing.overage_price,
                    "overage_cost": overage_cost,
                }
                total_overage += overage_cost

        return {
            "total": total_overage,
            "by_type": overages,
            "period_start": start_time.isoformat(),
            "period_end": end_time.isoformat(),
        }

    def should_warn(
        self,
        organization_id: str,
        threshold: float = 0.8,
    ) -> List[Dict[str, Any]]:
        """Check if should warn about approaching limits."""
        plan = self.plan_manager.get_current_plan(organization_id)
        if not plan:
            return []

        current = self.meter.get_aggregate(organization_id)
        warnings = []

        for limit in plan.limits:
            used = current.get(limit.usage_type.value, 0.0)
            percentage = (used / limit.limit) if limit.limit > 0 else 0

            if percentage >= threshold:
                warnings.append({
                    "usage_type": limit.usage_type.value,
                    "used": used,
                    "limit": limit.limit,
                    "percentage": percentage * 100,
                    "remaining": max(0, limit.limit - used),
                })

        return warnings

    def estimate_monthly_cost(
        self,
        organization_id: str,
    ) -> Dict[str, Any]:
        """Estimate monthly cost based on current usage."""
        plan = self.plan_manager.get_current_plan(organization_id)
        if not plan:
            return {"estimated_total": 0.0}

        subscription = self.plan_manager.get_subscription(organization_id)
        if not subscription or not subscription.current_period_start:
            return {"estimated_total": plan.base_price}

        # Calculate days elapsed and remaining
        now = datetime.utcnow()
        period_start = subscription.current_period_start
        days_elapsed = (now - period_start).days or 1

        if subscription.current_period_end:
            total_days = (subscription.current_period_end - period_start).days
        else:
            total_days = 30

        # Get current usage
        current = self.meter.get_aggregate(organization_id)

        # Project usage for full month
        projected = {}
        for usage_type, value in current.items():
            daily_rate = value / days_elapsed
            projected[usage_type] = daily_rate * total_days

        # Calculate projected overage
        projected_overage = 0.0

        for usage_type, quantity in projected.items():
            pricing = None
            for p in plan.pricing:
                if p.usage_type.value == usage_type:
                    pricing = p
                    break

            if pricing and quantity > pricing.included_quantity:
                overage = quantity - pricing.included_quantity
                projected_overage += overage * pricing.overage_price

        return {
            "base_price": plan.base_price,
            "projected_overage": projected_overage,
            "estimated_total": plan.base_price + projected_overage,
            "current_usage": current,
            "projected_usage": projected,
            "days_elapsed": days_elapsed,
            "days_remaining": total_days - days_elapsed,
        }
