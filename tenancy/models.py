"""
Multi-Tenancy Models
Owner: Dev (Coder Agent)

Data models for tenants, members, and settings.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid


class TenantStatus(Enum):
    """Tenant status."""
    ACTIVE = "active"
    SUSPENDED = "suspended"
    TRIAL = "trial"
    EXPIRED = "expired"


class TenantPlan(Enum):
    """Tenant subscription plan."""
    FREE = "free"
    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"


class MemberRole(Enum):
    """Tenant member role."""
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    VIEWER = "viewer"


@dataclass
class TenantSettings:
    """Tenant-specific settings."""
    # Feature flags
    workflows_enabled: bool = True
    max_workflows: int = 10
    max_agents: int = 5
    max_executions_per_day: int = 100

    # LLM settings
    default_llm_provider: str = "anthropic"
    default_llm_model: str = "claude-3-5-sonnet-20241022"
    llm_budget_limit: Optional[float] = None

    # Security settings
    require_mfa: bool = False
    session_timeout_minutes: int = 60
    allowed_ip_ranges: List[str] = field(default_factory=list)

    # Integration settings
    webhook_url: Optional[str] = None
    slack_webhook: Optional[str] = None

    # Custom branding
    logo_url: Optional[str] = None
    primary_color: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "workflows_enabled": self.workflows_enabled,
            "max_workflows": self.max_workflows,
            "max_agents": self.max_agents,
            "max_executions_per_day": self.max_executions_per_day,
            "default_llm_provider": self.default_llm_provider,
            "default_llm_model": self.default_llm_model,
            "llm_budget_limit": self.llm_budget_limit,
            "require_mfa": self.require_mfa,
            "session_timeout_minutes": self.session_timeout_minutes,
            "allowed_ip_ranges": self.allowed_ip_ranges,
            "webhook_url": self.webhook_url,
            "slack_webhook": self.slack_webhook,
            "logo_url": self.logo_url,
            "primary_color": self.primary_color,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TenantSettings":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})

    @classmethod
    def for_plan(cls, plan: TenantPlan) -> "TenantSettings":
        """Get default settings for a plan."""
        if plan == TenantPlan.FREE:
            return cls(
                max_workflows=3,
                max_agents=2,
                max_executions_per_day=50,
            )
        elif plan == TenantPlan.STARTER:
            return cls(
                max_workflows=10,
                max_agents=5,
                max_executions_per_day=200,
            )
        elif plan == TenantPlan.PROFESSIONAL:
            return cls(
                max_workflows=50,
                max_agents=20,
                max_executions_per_day=1000,
            )
        else:  # Enterprise
            return cls(
                max_workflows=999999,
                max_agents=999999,
                max_executions_per_day=999999,
            )


@dataclass
class Tenant:
    """Tenant/Organization model."""
    id: str
    name: str
    slug: str
    status: TenantStatus
    plan: TenantPlan
    settings: TenantSettings
    owner_id: str
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    trial_ends_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self, include_settings: bool = True) -> Dict[str, Any]:
        result = {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "status": self.status.value,
            "plan": self.plan.value,
            "owner_id": self.owner_id,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "trial_ends_at": self.trial_ends_at.isoformat() if self.trial_ends_at else None,
            "metadata": self.metadata,
        }
        if include_settings:
            result["settings"] = self.settings.to_dict()
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Tenant":
        settings = data.get("settings", {})
        if isinstance(settings, dict):
            settings = TenantSettings.from_dict(settings)

        return cls(
            id=data["id"],
            name=data["name"],
            slug=data["slug"],
            status=TenantStatus(data.get("status", "active")),
            plan=TenantPlan(data.get("plan", "free")),
            settings=settings,
            owner_id=data["owner_id"],
            created_at=datetime.fromisoformat(data["created_at"]) if isinstance(data.get("created_at"), str) else data.get("created_at", datetime.utcnow()),
            updated_at=datetime.fromisoformat(data["updated_at"]) if isinstance(data.get("updated_at"), str) else data.get("updated_at", datetime.utcnow()),
            trial_ends_at=datetime.fromisoformat(data["trial_ends_at"]) if data.get("trial_ends_at") else None,
            metadata=data.get("metadata", {}),
        )


@dataclass
class TenantCreate:
    """Tenant creation request."""
    name: str
    slug: str
    owner_id: str
    plan: TenantPlan = TenantPlan.FREE

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "slug": self.slug,
            "owner_id": self.owner_id,
            "plan": self.plan.value,
        }


@dataclass
class TenantUpdate:
    """Tenant update request."""
    name: Optional[str] = None
    status: Optional[TenantStatus] = None
    plan: Optional[TenantPlan] = None
    settings: Optional[TenantSettings] = None
    metadata: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        result = {}
        if self.name is not None:
            result["name"] = self.name
        if self.status is not None:
            result["status"] = self.status.value
        if self.plan is not None:
            result["plan"] = self.plan.value
        if self.settings is not None:
            result["settings"] = self.settings.to_dict()
        if self.metadata is not None:
            result["metadata"] = self.metadata
        return result


@dataclass
class TenantMember:
    """Tenant member."""
    id: str
    tenant_id: str
    user_id: str
    role: MemberRole
    joined_at: datetime = field(default_factory=datetime.utcnow)
    invited_by: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "tenant_id": self.tenant_id,
            "user_id": self.user_id,
            "role": self.role.value,
            "joined_at": self.joined_at.isoformat(),
            "invited_by": self.invited_by,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TenantMember":
        return cls(
            id=data["id"],
            tenant_id=data["tenant_id"],
            user_id=data["user_id"],
            role=MemberRole(data.get("role", "member")),
            joined_at=datetime.fromisoformat(data["joined_at"]) if isinstance(data.get("joined_at"), str) else data.get("joined_at", datetime.utcnow()),
            invited_by=data.get("invited_by"),
        )


@dataclass
class TenantInvitation:
    """Tenant invitation."""
    id: str
    tenant_id: str
    email: str
    role: MemberRole
    token: str
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None
    accepted: bool = False

    @classmethod
    def create(
        cls,
        tenant_id: str,
        email: str,
        role: MemberRole = MemberRole.MEMBER,
        days_valid: int = 7,
    ) -> "TenantInvitation":
        from datetime import timedelta
        import secrets

        return cls(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            email=email,
            role=role,
            token=secrets.token_urlsafe(32),
            expires_at=datetime.utcnow() + timedelta(days=days_valid),
        )

    @property
    def is_expired(self) -> bool:
        if not self.expires_at:
            return False
        return datetime.utcnow() > self.expires_at

    @property
    def is_valid(self) -> bool:
        return not self.accepted and not self.is_expired


@dataclass
class TenantAPIKey:
    """Tenant-scoped API key."""
    id: str
    tenant_id: str
    name: str
    key_hash: str
    prefix: str  # First 8 chars for identification
    scopes: List[str]
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None
    last_used_at: Optional[datetime] = None
    created_by: Optional[str] = None

    def to_dict(self, include_sensitive: bool = False) -> Dict[str, Any]:
        result = {
            "id": self.id,
            "tenant_id": self.tenant_id,
            "name": self.name,
            "prefix": self.prefix,
            "scopes": self.scopes,
            "created_at": self.created_at.isoformat(),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "last_used_at": self.last_used_at.isoformat() if self.last_used_at else None,
            "created_by": self.created_by,
        }
        if include_sensitive:
            result["key_hash"] = self.key_hash
        return result

    @property
    def is_expired(self) -> bool:
        if not self.expires_at:
            return False
        return datetime.utcnow() > self.expires_at
