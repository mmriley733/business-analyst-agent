"""
Partner Integration Framework Engine
Owner: Mercury (NATS Agent)

Enable third-party integrations with standardized APIs, partner onboarding,
testing sandbox, and revenue sharing capabilities.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Set
import hashlib
import secrets
import uuid


class PartnerTier(Enum):
    """Partner tiers."""
    STARTER = "starter"
    STANDARD = "standard"
    PREMIUM = "premium"
    ENTERPRISE = "enterprise"


class PartnerStatus(Enum):
    """Partner account status."""
    PENDING = "pending"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    CHURNED = "churned"


class IntegrationStatus(Enum):
    """Integration status."""
    DRAFT = "draft"
    TESTING = "testing"
    REVIEW = "review"
    APPROVED = "approved"
    LIVE = "live"
    DEPRECATED = "deprecated"


class APIScope(Enum):
    """API access scopes."""
    READ_AGENTS = "read:agents"
    WRITE_AGENTS = "write:agents"
    READ_WORKFLOWS = "read:workflows"
    WRITE_WORKFLOWS = "write:workflows"
    READ_ANALYTICS = "read:analytics"
    MANAGE_PLUGINS = "manage:plugins"
    ADMIN = "admin"


@dataclass
class OAuthCredentials:
    """OAuth credentials for a partner."""
    client_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    client_secret: str = field(default_factory=lambda: secrets.token_urlsafe(32))
    scopes: List[APIScope] = field(default_factory=list)
    redirect_uris: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    last_used: Optional[datetime] = None
    is_active: bool = True

    def to_dict(self, include_secret: bool = False) -> Dict[str, Any]:
        result = {
            "client_id": self.client_id,
            "scopes": [s.value for s in self.scopes],
            "redirect_uris": self.redirect_uris,
            "created_at": self.created_at.isoformat(),
            "is_active": self.is_active,
        }
        if include_secret:
            result["client_secret"] = self.client_secret
        return result


@dataclass
class APIKey:
    """API key for partner access."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    key: str = field(default_factory=lambda: f"pk_{secrets.token_urlsafe(32)}")
    name: str = ""
    scopes: List[APIScope] = field(default_factory=list)
    rate_limit: int = 1000  # requests per minute
    created_at: datetime = field(default_factory=datetime.now)
    expires_at: Optional[datetime] = None
    last_used: Optional[datetime] = None
    request_count: int = 0
    is_active: bool = True

    @property
    def is_expired(self) -> bool:
        if self.expires_at is None:
            return False
        return datetime.now() > self.expires_at

    def to_dict(self, include_key: bool = False) -> Dict[str, Any]:
        result = {
            "id": self.id,
            "name": self.name,
            "scopes": [s.value for s in self.scopes],
            "rate_limit": self.rate_limit,
            "created_at": self.created_at.isoformat(),
            "is_active": self.is_active and not self.is_expired,
        }
        if include_key:
            result["key"] = self.key
        return result


@dataclass
class Partner:
    """A partner account."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    display_name: str = ""
    email: str = ""
    website: str = ""
    description: str = ""
    tier: PartnerTier = PartnerTier.STARTER
    status: PartnerStatus = PartnerStatus.PENDING
    created_at: datetime = field(default_factory=datetime.now)
    approved_at: Optional[datetime] = None

    # Credentials
    oauth_credentials: Optional[OAuthCredentials] = None
    api_keys: List[APIKey] = field(default_factory=list)

    # Integrations
    integration_count: int = 0

    # Metrics
    total_api_calls: int = 0
    monthly_active_users: int = 0

    # Revenue sharing
    revenue_share_percent: float = 0.0
    total_revenue: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "display_name": self.display_name,
            "email": self.email,
            "tier": self.tier.value,
            "status": self.status.value,
            "integration_count": self.integration_count,
            "total_api_calls": self.total_api_calls,
        }


@dataclass
class Integration:
    """A partner integration."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    partner_id: str = ""
    name: str = ""
    display_name: str = ""
    description: str = ""
    category: str = ""
    status: IntegrationStatus = IntegrationStatus.DRAFT
    created_at: datetime = field(default_factory=datetime.now)
    published_at: Optional[datetime] = None

    # Configuration
    webhook_url: str = ""
    callback_urls: List[str] = field(default_factory=list)
    required_scopes: List[APIScope] = field(default_factory=list)

    # Documentation
    documentation_url: str = ""
    setup_guide: str = ""

    # Metrics
    install_count: int = 0
    active_connections: int = 0
    average_rating: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "display_name": self.display_name,
            "description": self.description,
            "category": self.category,
            "status": self.status.value,
            "install_count": self.install_count,
            "average_rating": self.average_rating,
        }


@dataclass
class SandboxEnvironment:
    """Testing sandbox for integrations."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    partner_id: str = ""
    integration_id: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    expires_at: datetime = field(default_factory=lambda: datetime.now() + timedelta(days=30))
    api_endpoint: str = ""
    test_data: Dict[str, Any] = field(default_factory=dict)
    request_log: List[Dict[str, Any]] = field(default_factory=list)
    is_active: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "api_endpoint": self.api_endpoint,
            "created_at": self.created_at.isoformat(),
            "expires_at": self.expires_at.isoformat(),
            "request_count": len(self.request_log),
            "is_active": self.is_active,
        }


@dataclass
class RevenueTransaction:
    """A revenue transaction."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    partner_id: str = ""
    integration_id: str = ""
    amount: float = 0.0
    currency: str = "USD"
    transaction_type: str = "subscription"  # subscription, usage, one-time
    created_at: datetime = field(default_factory=datetime.now)
    paid_out: bool = False
    payout_date: Optional[datetime] = None


class PartnerOnboarding:
    """Partner onboarding workflow."""

    def __init__(self):
        self._steps = [
            "account_creation",
            "email_verification",
            "agreement_signed",
            "integration_setup",
            "sandbox_testing",
            "review_approval",
        ]

    def get_onboarding_status(self, partner: Partner) -> Dict[str, Any]:
        """Get onboarding status for a partner."""
        completed = []
        pending = []

        for step in self._steps:
            if self._is_step_complete(partner, step):
                completed.append(step)
            else:
                pending.append(step)

        progress = len(completed) / len(self._steps) * 100

        return {
            "partner_id": partner.id,
            "completed_steps": completed,
            "pending_steps": pending,
            "progress": progress,
            "is_complete": len(pending) == 0,
        }

    def _is_step_complete(self, partner: Partner, step: str) -> bool:
        """Check if an onboarding step is complete."""
        if step == "account_creation":
            return partner.id is not None
        elif step == "email_verification":
            return partner.status != PartnerStatus.PENDING
        elif step == "agreement_signed":
            return partner.approved_at is not None
        elif step == "integration_setup":
            return partner.integration_count > 0
        elif step == "sandbox_testing":
            return partner.total_api_calls > 0
        elif step == "review_approval":
            return partner.status == PartnerStatus.ACTIVE
        return False


class PartnerAPI:
    """Partner API management."""

    def __init__(self):
        self._tier_limits = {
            PartnerTier.STARTER: {"rate_limit": 100, "max_keys": 2, "scopes": 3},
            PartnerTier.STANDARD: {"rate_limit": 1000, "max_keys": 5, "scopes": 5},
            PartnerTier.PREMIUM: {"rate_limit": 5000, "max_keys": 10, "scopes": 8},
            PartnerTier.ENTERPRISE: {"rate_limit": 50000, "max_keys": 50, "scopes": -1},
        }

    def create_api_key(
        self,
        partner: Partner,
        name: str,
        scopes: List[APIScope],
    ) -> Optional[APIKey]:
        """Create an API key for a partner."""
        limits = self._tier_limits.get(partner.tier, {})

        # Check key limit
        if len(partner.api_keys) >= limits.get("max_keys", 2):
            return None

        # Check scope limit
        max_scopes = limits.get("scopes", 3)
        if max_scopes > 0 and len(scopes) > max_scopes:
            scopes = scopes[:max_scopes]

        key = APIKey(
            name=name,
            scopes=scopes,
            rate_limit=limits.get("rate_limit", 100),
        )

        partner.api_keys.append(key)
        return key

    def validate_api_key(self, key: str) -> Optional[Dict[str, Any]]:
        """Validate an API key (returns key info if valid)."""
        # In production, this would look up the key
        return None

    def get_rate_limit(self, partner: Partner) -> int:
        """Get rate limit for a partner."""
        limits = self._tier_limits.get(partner.tier, {})
        return limits.get("rate_limit", 100)


class SandboxManager:
    """Manages testing sandboxes."""

    def __init__(self):
        self._sandboxes: Dict[str, SandboxEnvironment] = {}

    def create_sandbox(
        self,
        partner_id: str,
        integration_id: str,
    ) -> SandboxEnvironment:
        """Create a testing sandbox."""
        sandbox = SandboxEnvironment(
            partner_id=partner_id,
            integration_id=integration_id,
            api_endpoint=f"https://sandbox.api.example.com/{integration_id}",
            test_data={
                "agents": [
                    {"id": "test-1", "name": "Test Agent 1"},
                    {"id": "test-2", "name": "Test Agent 2"},
                ],
                "workflows": [
                    {"id": "wf-1", "name": "Test Workflow 1"},
                ],
            },
        )

        self._sandboxes[sandbox.id] = sandbox
        return sandbox

    def get_sandbox(self, sandbox_id: str) -> Optional[SandboxEnvironment]:
        """Get a sandbox by ID."""
        return self._sandboxes.get(sandbox_id)

    def log_request(
        self,
        sandbox_id: str,
        method: str,
        path: str,
        status: int,
    ) -> None:
        """Log a request to a sandbox."""
        sandbox = self._sandboxes.get(sandbox_id)
        if sandbox:
            sandbox.request_log.append({
                "method": method,
                "path": path,
                "status": status,
                "timestamp": datetime.now().isoformat(),
            })

    def cleanup_expired(self) -> int:
        """Clean up expired sandboxes."""
        expired = [
            sid for sid, s in self._sandboxes.items()
            if datetime.now() > s.expires_at
        ]
        for sid in expired:
            del self._sandboxes[sid]
        return len(expired)


class RevenueManager:
    """Manages partner revenue sharing."""

    def __init__(self):
        self._transactions: List[RevenueTransaction] = []
        self._share_rates = {
            PartnerTier.STARTER: 0.10,  # 10%
            PartnerTier.STANDARD: 0.20,  # 20%
            PartnerTier.PREMIUM: 0.30,  # 30%
            PartnerTier.ENTERPRISE: 0.40,  # 40%
        }

    def record_transaction(
        self,
        partner_id: str,
        integration_id: str,
        amount: float,
        transaction_type: str = "subscription",
    ) -> RevenueTransaction:
        """Record a revenue transaction."""
        transaction = RevenueTransaction(
            partner_id=partner_id,
            integration_id=integration_id,
            amount=amount,
            transaction_type=transaction_type,
        )
        self._transactions.append(transaction)
        return transaction

    def calculate_payout(self, partner: Partner) -> Dict[str, Any]:
        """Calculate payout for a partner."""
        transactions = [
            t for t in self._transactions
            if t.partner_id == partner.id and not t.paid_out
        ]

        total = sum(t.amount for t in transactions)
        share_rate = self._share_rates.get(partner.tier, 0.10)
        payout = total * share_rate

        return {
            "partner_id": partner.id,
            "transactions": len(transactions),
            "gross_revenue": total,
            "share_rate": share_rate,
            "payout_amount": payout,
        }

    def get_revenue_report(self, partner_id: str) -> Dict[str, Any]:
        """Get revenue report for a partner."""
        transactions = [
            t for t in self._transactions
            if t.partner_id == partner_id
        ]

        return {
            "total_transactions": len(transactions),
            "total_revenue": sum(t.amount for t in transactions),
            "by_type": {
                "subscription": sum(t.amount for t in transactions if t.transaction_type == "subscription"),
                "usage": sum(t.amount for t in transactions if t.transaction_type == "usage"),
                "one_time": sum(t.amount for t in transactions if t.transaction_type == "one-time"),
            },
            "paid_out": sum(t.amount for t in transactions if t.paid_out),
            "pending": sum(t.amount for t in transactions if not t.paid_out),
        }


class PartnerIntegrationEngine:
    """
    Main partner integration engine.

    Features:
    - Partner onboarding workflow
    - OAuth and API key management
    - Integration testing sandbox
    - Documentation and examples
    - Revenue sharing and billing
    """

    def __init__(self):
        self._partners: Dict[str, Partner] = {}
        self._integrations: Dict[str, Integration] = {}
        self.onboarding = PartnerOnboarding()
        self.api = PartnerAPI()
        self.sandbox = SandboxManager()
        self.revenue = RevenueManager()

    def register_partner(
        self,
        name: str,
        email: str,
        display_name: str = "",
        website: str = "",
        description: str = "",
    ) -> Dict[str, Any]:
        """Register a new partner."""
        partner = Partner(
            name=name,
            display_name=display_name or name,
            email=email,
            website=website,
            description=description,
            status=PartnerStatus.PENDING,
        )

        # Create OAuth credentials
        partner.oauth_credentials = OAuthCredentials(
            scopes=[APIScope.READ_AGENTS, APIScope.READ_WORKFLOWS],
        )

        self._partners[partner.id] = partner

        return {
            "partner": partner.to_dict(),
            "oauth": partner.oauth_credentials.to_dict(include_secret=True),
            "onboarding": self.onboarding.get_onboarding_status(partner),
        }

    def approve_partner(self, partner_id: str) -> bool:
        """Approve a partner."""
        partner = self._partners.get(partner_id)
        if not partner:
            return False

        partner.status = PartnerStatus.ACTIVE
        partner.approved_at = datetime.now()
        return True

    def create_integration(
        self,
        partner_id: str,
        name: str,
        display_name: str,
        description: str,
        category: str,
        webhook_url: str = "",
    ) -> Optional[Dict[str, Any]]:
        """Create a new integration."""
        partner = self._partners.get(partner_id)
        if not partner:
            return None

        integration = Integration(
            partner_id=partner_id,
            name=name,
            display_name=display_name,
            description=description,
            category=category,
            webhook_url=webhook_url,
        )

        self._integrations[integration.id] = integration
        partner.integration_count += 1

        # Create sandbox
        sandbox = self.sandbox.create_sandbox(partner_id, integration.id)

        return {
            "integration": integration.to_dict(),
            "sandbox": sandbox.to_dict(),
        }

    def publish_integration(self, integration_id: str) -> bool:
        """Publish an integration (after review)."""
        integration = self._integrations.get(integration_id)
        if not integration or integration.status != IntegrationStatus.APPROVED:
            return False

        integration.status = IntegrationStatus.LIVE
        integration.published_at = datetime.now()
        return True

    def create_api_key(
        self,
        partner_id: str,
        name: str,
        scopes: List[str],
    ) -> Optional[Dict[str, Any]]:
        """Create an API key for a partner."""
        partner = self._partners.get(partner_id)
        if not partner:
            return None

        scope_enums = [APIScope(s) for s in scopes if s in [e.value for e in APIScope]]
        key = self.api.create_api_key(partner, name, scope_enums)

        if not key:
            return None

        return key.to_dict(include_key=True)

    def get_partner(self, partner_id: str) -> Optional[Dict[str, Any]]:
        """Get partner details."""
        partner = self._partners.get(partner_id)
        if not partner:
            return None

        return {
            "partner": partner.to_dict(),
            "onboarding": self.onboarding.get_onboarding_status(partner),
            "integrations": [
                i.to_dict() for i in self._integrations.values()
                if i.partner_id == partner_id
            ],
            "api_keys": [k.to_dict() for k in partner.api_keys],
            "revenue": self.revenue.get_revenue_report(partner_id),
        }

    def get_integration_catalog(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get catalog of live integrations."""
        integrations = [
            i for i in self._integrations.values()
            if i.status == IntegrationStatus.LIVE
        ]

        if category:
            integrations = [i for i in integrations if i.category == category]

        return [i.to_dict() for i in integrations]

    def get_partner_analytics(self, partner_id: str) -> Dict[str, Any]:
        """Get analytics for a partner."""
        partner = self._partners.get(partner_id)
        if not partner:
            return {"error": "Partner not found"}

        integrations = [
            i for i in self._integrations.values()
            if i.partner_id == partner_id
        ]

        return {
            "partner_id": partner_id,
            "tier": partner.tier.value,
            "integration_count": len(integrations),
            "total_installs": sum(i.install_count for i in integrations),
            "total_api_calls": partner.total_api_calls,
            "monthly_active_users": partner.monthly_active_users,
            "revenue": self.revenue.get_revenue_report(partner_id),
        }

    def get_platform_stats(self) -> Dict[str, Any]:
        """Get overall platform statistics."""
        partners = list(self._partners.values())
        integrations = list(self._integrations.values())

        return {
            "total_partners": len(partners),
            "active_partners": len([p for p in partners if p.status == PartnerStatus.ACTIVE]),
            "by_tier": {
                tier.value: len([p for p in partners if p.tier == tier])
                for tier in PartnerTier
            },
            "total_integrations": len(integrations),
            "live_integrations": len([i for i in integrations if i.status == IntegrationStatus.LIVE]),
            "total_api_calls": sum(p.total_api_calls for p in partners),
        }


# Global instance
partner_integration_engine = PartnerIntegrationEngine()
