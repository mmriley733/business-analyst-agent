"""
Rate Limit Models
Owner: Nova (SRE)

Data models for rate limiting and quotas.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid


class QuotaPeriod(Enum):
    """Quota time periods."""
    MINUTE = "minute"
    HOUR = "hour"
    DAY = "day"
    WEEK = "week"
    MONTH = "month"


class RateLimitStrategy(Enum):
    """Rate limiting strategies."""
    TOKEN_BUCKET = "token_bucket"
    SLIDING_WINDOW = "sliding_window"
    FIXED_WINDOW = "fixed_window"
    LEAKY_BUCKET = "leaky_bucket"


@dataclass
class RateLimitRule:
    """A rate limiting rule."""
    id: str
    name: str
    requests_per_second: float
    burst_size: int = 10
    strategy: RateLimitStrategy = RateLimitStrategy.TOKEN_BUCKET
    applies_to: str = "*"  # Path pattern or "*" for all
    methods: List[str] = field(default_factory=lambda: ["*"])
    priority: int = 100
    is_enabled: bool = True

    @classmethod
    def create(
        cls,
        name: str,
        requests_per_second: float,
        burst_size: int = 10,
        **kwargs,
    ) -> "RateLimitRule":
        return cls(
            id=str(uuid.uuid4()),
            name=name,
            requests_per_second=requests_per_second,
            burst_size=burst_size,
            **kwargs,
        )


@dataclass
class RateLimitConfig:
    """Rate limiting configuration."""
    # Default limits
    default_rps: float = 100.0
    default_burst: int = 200
    strategy: RateLimitStrategy = RateLimitStrategy.TOKEN_BUCKET

    # Per-tier limits
    tier_limits: Dict[str, Dict[str, Any]] = field(default_factory=lambda: {
        "free": {"rps": 10, "burst": 20},
        "starter": {"rps": 50, "burst": 100},
        "professional": {"rps": 200, "burst": 500},
        "enterprise": {"rps": 1000, "burst": 2000},
    })

    # Custom rules
    rules: List[RateLimitRule] = field(default_factory=list)

    # Response headers
    include_headers: bool = True
    header_prefix: str = "X-RateLimit"

    # Behavior
    fail_open: bool = False  # Allow requests if limiter fails
    retry_after_header: bool = True


@dataclass
class QuotaConfig:
    """Usage quota configuration."""
    id: str
    name: str
    resource_type: str  # "api_calls", "executions", "storage", etc.
    limit: int
    period: QuotaPeriod
    soft_limit: Optional[int] = None  # Warning threshold
    is_enabled: bool = True

    @classmethod
    def create(
        cls,
        name: str,
        resource_type: str,
        limit: int,
        period: QuotaPeriod,
        **kwargs,
    ) -> "QuotaConfig":
        return cls(
            id=str(uuid.uuid4()),
            name=name,
            resource_type=resource_type,
            limit=limit,
            period=period,
            **kwargs,
        )


@dataclass
class UsageRecord:
    """Usage tracking record."""
    id: str
    tenant_id: str
    user_id: Optional[str]
    resource_type: str
    count: int = 0
    period_start: datetime = field(default_factory=datetime.utcnow)
    period_end: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def create(
        cls,
        tenant_id: str,
        resource_type: str,
        period: QuotaPeriod,
        user_id: Optional[str] = None,
    ) -> "UsageRecord":
        from datetime import timedelta

        now = datetime.utcnow()
        period_start = now

        # Calculate period boundaries
        if period == QuotaPeriod.MINUTE:
            period_start = now.replace(second=0, microsecond=0)
            period_end = period_start + timedelta(minutes=1)
        elif period == QuotaPeriod.HOUR:
            period_start = now.replace(minute=0, second=0, microsecond=0)
            period_end = period_start + timedelta(hours=1)
        elif period == QuotaPeriod.DAY:
            period_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            period_end = period_start + timedelta(days=1)
        elif period == QuotaPeriod.WEEK:
            # Start of week (Monday)
            days_since_monday = now.weekday()
            period_start = (now - timedelta(days=days_since_monday)).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            period_end = period_start + timedelta(weeks=1)
        elif period == QuotaPeriod.MONTH:
            period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            # Next month
            if now.month == 12:
                period_end = period_start.replace(year=now.year + 1, month=1)
            else:
                period_end = period_start.replace(month=now.month + 1)
        else:
            period_end = period_start + timedelta(days=1)

        return cls(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            user_id=user_id,
            resource_type=resource_type,
            period_start=period_start,
            period_end=period_end,
        )


@dataclass
class RateLimitResult:
    """Result of a rate limit check."""
    allowed: bool
    remaining: int
    limit: int
    reset_at: datetime
    retry_after: Optional[float] = None  # Seconds until retry
    rule_name: Optional[str] = None

    def to_headers(self, prefix: str = "X-RateLimit") -> Dict[str, str]:
        """Convert to HTTP headers."""
        headers = {
            f"{prefix}-Limit": str(self.limit),
            f"{prefix}-Remaining": str(max(0, self.remaining)),
            f"{prefix}-Reset": str(int(self.reset_at.timestamp())),
        }

        if self.retry_after is not None:
            headers["Retry-After"] = str(int(self.retry_after))

        return headers


@dataclass
class QuotaResult:
    """Result of a quota check."""
    allowed: bool
    used: int
    limit: int
    remaining: int
    period: QuotaPeriod
    reset_at: datetime
    soft_limit_exceeded: bool = False
    message: Optional[str] = None


# Predefined quota plans
QUOTA_PLANS = {
    "free": {
        "api_calls": {"daily": 1000, "monthly": 10000},
        "executions": {"daily": 100, "monthly": 1000},
        "storage_mb": {"monthly": 100},
        "workflows": {"monthly": 10},
    },
    "starter": {
        "api_calls": {"daily": 10000, "monthly": 100000},
        "executions": {"daily": 1000, "monthly": 10000},
        "storage_mb": {"monthly": 1000},
        "workflows": {"monthly": 100},
    },
    "professional": {
        "api_calls": {"daily": 100000, "monthly": 1000000},
        "executions": {"daily": 10000, "monthly": 100000},
        "storage_mb": {"monthly": 10000},
        "workflows": {"monthly": 1000},
    },
    "enterprise": {
        "api_calls": {"daily": -1, "monthly": -1},  # Unlimited
        "executions": {"daily": -1, "monthly": -1},
        "storage_mb": {"monthly": -1},
        "workflows": {"monthly": -1},
    },
}
