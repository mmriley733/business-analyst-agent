"""
Billing Models
Owner: Dev (Coder Agent)

Data models for billing and usage.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid


class UsageType(str, Enum):
    """Types of billable usage."""
    API_CALL = "api_call"
    TOKEN_INPUT = "token_input"
    TOKEN_OUTPUT = "token_output"
    COMPUTE_SECONDS = "compute_seconds"
    STORAGE_GB = "storage_gb"
    AGENT_EXECUTION = "agent_execution"
    WORKFLOW_RUN = "workflow_run"
    KNOWLEDGE_QUERY = "knowledge_query"
    EMBEDDING = "embedding"
    NOTIFICATION = "notification"


class PlanTier(str, Enum):
    """Subscription plan tiers."""
    FREE = "free"
    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"
    CUSTOM = "custom"


class InvoiceStatus(str, Enum):
    """Invoice status."""
    DRAFT = "draft"
    PENDING = "pending"
    PAID = "paid"
    OVERDUE = "overdue"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


class PaymentStatus(str, Enum):
    """Payment status."""
    PENDING = "pending"
    PROCESSING = "processing"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    REFUNDED = "refunded"


@dataclass
class UsageRecord:
    """A single usage record."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # What was used
    usage_type: UsageType = UsageType.API_CALL
    quantity: float = 1.0
    unit: str = "count"

    # Context
    organization_id: str = ""
    user_id: str = ""
    agent_id: str = ""
    workflow_id: str = ""

    # Resource details
    resource_id: str = ""
    resource_type: str = ""

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)

    # Timestamp
    timestamp: datetime = field(default_factory=datetime.utcnow)

    # Billing
    unit_price: float = 0.0
    total_price: float = 0.0
    is_billable: bool = True
    billed_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "usage_type": self.usage_type.value,
            "quantity": self.quantity,
            "unit": self.unit,
            "organization_id": self.organization_id,
            "user_id": self.user_id,
            "agent_id": self.agent_id,
            "resource_id": self.resource_id,
            "timestamp": self.timestamp.isoformat(),
            "total_price": self.total_price,
        }


@dataclass
class UsageLimit:
    """Limit for a usage type."""
    usage_type: UsageType = UsageType.API_CALL
    limit: float = 0.0
    period: str = "month"  # hour, day, month
    soft_limit: Optional[float] = None  # Warning threshold


@dataclass
class PlanPricing:
    """Pricing for a usage type."""
    usage_type: UsageType = UsageType.API_CALL
    unit_price: float = 0.0
    included_quantity: float = 0.0
    overage_price: float = 0.0


@dataclass
class BillingPlan:
    """A billing plan."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    tier: PlanTier = PlanTier.FREE

    # Pricing
    base_price: float = 0.0
    billing_period: str = "month"  # month, year
    currency: str = "USD"

    # Included usage
    pricing: List[PlanPricing] = field(default_factory=list)
    limits: List[UsageLimit] = field(default_factory=list)

    # Features
    features: List[str] = field(default_factory=list)
    feature_flags: Dict[str, bool] = field(default_factory=dict)

    # Settings
    is_active: bool = True
    is_public: bool = True
    trial_days: int = 0

    # Metadata
    description: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)

    def get_limit(self, usage_type: UsageType) -> Optional[UsageLimit]:
        """Get limit for usage type."""
        for limit in self.limits:
            if limit.usage_type == usage_type:
                return limit
        return None

    def get_pricing(self, usage_type: UsageType) -> Optional[PlanPricing]:
        """Get pricing for usage type."""
        for pricing in self.pricing:
            if pricing.usage_type == usage_type:
                return pricing
        return None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "tier": self.tier.value,
            "base_price": self.base_price,
            "billing_period": self.billing_period,
            "currency": self.currency,
            "features": self.features,
            "is_active": self.is_active,
        }


@dataclass
class Subscription:
    """A subscription to a billing plan."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    organization_id: str = ""
    plan_id: str = ""

    # Status
    status: str = "active"  # active, cancelled, past_due, trialing

    # Dates
    started_at: datetime = field(default_factory=datetime.utcnow)
    current_period_start: datetime = field(default_factory=datetime.utcnow)
    current_period_end: Optional[datetime] = None
    trial_end: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None

    # Billing
    billing_email: str = ""
    payment_method_id: Optional[str] = None

    # External
    external_id: Optional[str] = None  # Stripe subscription ID
    external_customer_id: Optional[str] = None

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)

    def is_active(self) -> bool:
        """Check if subscription is active."""
        return self.status in ["active", "trialing"]

    def is_in_trial(self) -> bool:
        """Check if in trial period."""
        if self.trial_end:
            return datetime.utcnow() < self.trial_end
        return False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "organization_id": self.organization_id,
            "plan_id": self.plan_id,
            "status": self.status,
            "started_at": self.started_at.isoformat(),
            "current_period_start": self.current_period_start.isoformat(),
            "current_period_end": self.current_period_end.isoformat() if self.current_period_end else None,
        }


@dataclass
class InvoiceItem:
    """An item on an invoice."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    description: str = ""
    quantity: float = 1.0
    unit_price: float = 0.0
    total: float = 0.0

    # Usage reference
    usage_type: Optional[UsageType] = None
    usage_period_start: Optional[datetime] = None
    usage_period_end: Optional[datetime] = None

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Invoice:
    """An invoice for billing."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    organization_id: str = ""
    subscription_id: str = ""

    # Status
    status: InvoiceStatus = InvoiceStatus.DRAFT
    invoice_number: str = ""

    # Dates
    created_at: datetime = field(default_factory=datetime.utcnow)
    due_date: Optional[datetime] = None
    paid_at: Optional[datetime] = None

    # Amounts
    subtotal: float = 0.0
    tax: float = 0.0
    total: float = 0.0
    amount_paid: float = 0.0
    amount_due: float = 0.0
    currency: str = "USD"

    # Items
    items: List[InvoiceItem] = field(default_factory=list)

    # Period
    period_start: datetime = field(default_factory=datetime.utcnow)
    period_end: datetime = field(default_factory=datetime.utcnow)

    # External
    external_id: Optional[str] = None  # Stripe invoice ID
    payment_intent_id: Optional[str] = None

    # Metadata
    notes: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

    def calculate_totals(self):
        """Recalculate invoice totals."""
        self.subtotal = sum(item.total for item in self.items)
        self.total = self.subtotal + self.tax
        self.amount_due = self.total - self.amount_paid

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "invoice_number": self.invoice_number,
            "organization_id": self.organization_id,
            "status": self.status.value,
            "subtotal": self.subtotal,
            "tax": self.tax,
            "total": self.total,
            "amount_due": self.amount_due,
            "currency": self.currency,
            "created_at": self.created_at.isoformat(),
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "items": [
                {
                    "description": item.description,
                    "quantity": item.quantity,
                    "unit_price": item.unit_price,
                    "total": item.total,
                }
                for item in self.items
            ],
        }


@dataclass
class PaymentMethod:
    """A payment method."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    organization_id: str = ""

    # Type
    type: str = "card"  # card, bank_account, etc.
    is_default: bool = False

    # Card details (masked)
    card_brand: Optional[str] = None
    card_last4: Optional[str] = None
    card_exp_month: Optional[int] = None
    card_exp_year: Optional[int] = None

    # External
    external_id: Optional[str] = None  # Stripe payment method ID

    # Status
    is_active: bool = True
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type,
            "is_default": self.is_default,
            "card_brand": self.card_brand,
            "card_last4": self.card_last4,
            "is_active": self.is_active,
        }


@dataclass
class Credit:
    """Account credit or discount."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    organization_id: str = ""

    # Amount
    amount: float = 0.0
    remaining: float = 0.0
    currency: str = "USD"

    # Type
    credit_type: str = "promotional"  # promotional, refund, adjustment
    description: str = ""

    # Validity
    expires_at: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.utcnow)

    # Status
    is_active: bool = True

    def is_valid(self) -> bool:
        """Check if credit is still valid."""
        if not self.is_active:
            return False
        if self.remaining <= 0:
            return False
        if self.expires_at and datetime.utcnow() > self.expires_at:
            return False
        return True

    def apply(self, amount: float) -> float:
        """Apply credit and return amount applied."""
        if not self.is_valid():
            return 0.0

        applied = min(amount, self.remaining)
        self.remaining -= applied
        return applied
