"""
Tenant Management

Core tenant entities and management operations.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime
from enum import Enum
import uuid


class TenantStatus(Enum):
    """Tenant account status."""
    ACTIVE = "active"
    SUSPENDED = "suspended"
    PENDING = "pending"
    TRIAL = "trial"
    CANCELLED = "cancelled"


class TenantTier(Enum):
    """Tenant subscription tier."""
    FREE = "free"
    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"


@dataclass
class TenantConfig:
    """Tenant-specific configuration."""
    # Feature flags
    features: Dict[str, bool] = field(default_factory=dict)

    # LLM settings
    default_model: str = "claude-3-sonnet"
    allowed_models: List[str] = field(default_factory=lambda: ["claude-3-sonnet"])
    max_tokens_per_request: int = 4096

    # Agent settings
    max_concurrent_agents: int = 5
    agent_timeout_seconds: int = 300
    custom_agent_types: List[str] = field(default_factory=list)

    # Workflow settings
    max_workflow_steps: int = 50
    max_parallel_workflows: int = 3
    workflow_retention_days: int = 30

    # Integration settings
    allowed_integrations: List[str] = field(default_factory=list)
    webhook_endpoints: List[str] = field(default_factory=list)

    # UI settings
    custom_branding: Dict[str, str] = field(default_factory=dict)
    theme: str = "default"

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "features": self.features,
            "default_model": self.default_model,
            "allowed_models": self.allowed_models,
            "max_tokens_per_request": self.max_tokens_per_request,
            "max_concurrent_agents": self.max_concurrent_agents,
            "agent_timeout_seconds": self.agent_timeout_seconds,
            "custom_agent_types": self.custom_agent_types,
            "max_workflow_steps": self.max_workflow_steps,
            "max_parallel_workflows": self.max_parallel_workflows,
            "workflow_retention_days": self.workflow_retention_days,
            "allowed_integrations": self.allowed_integrations,
            "webhook_endpoints": self.webhook_endpoints,
            "custom_branding": self.custom_branding,
            "theme": self.theme,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TenantConfig":
        """Create from dictionary."""
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class Tenant:
    """A tenant in the multi-tenant system."""
    id: str
    name: str
    slug: str  # URL-safe identifier
    status: TenantStatus = TenantStatus.PENDING
    tier: TenantTier = TenantTier.FREE

    # Contact info
    owner_email: str = ""
    billing_email: str = ""

    # Configuration
    config: TenantConfig = field(default_factory=TenantConfig)

    # Metadata
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    trial_ends_at: Optional[datetime] = None

    # Database isolation
    database_schema: Optional[str] = None  # For schema-based isolation

    def __post_init__(self):
        if not self.database_schema:
            self.database_schema = f"tenant_{self.slug}"

    def is_active(self) -> bool:
        """Check if tenant is active."""
        return self.status in (TenantStatus.ACTIVE, TenantStatus.TRIAL)

    def has_feature(self, feature: str) -> bool:
        """Check if tenant has a specific feature enabled."""
        return self.config.features.get(feature, False)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "status": self.status.value,
            "tier": self.tier.value,
            "owner_email": self.owner_email,
            "billing_email": self.billing_email,
            "config": self.config.to_dict(),
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "trial_ends_at": self.trial_ends_at.isoformat() if self.trial_ends_at else None,
            "database_schema": self.database_schema,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Tenant":
        """Create from dictionary."""
        config = TenantConfig.from_dict(data.get("config", {}))

        return cls(
            id=data["id"],
            name=data["name"],
            slug=data["slug"],
            status=TenantStatus(data.get("status", "pending")),
            tier=TenantTier(data.get("tier", "free")),
            owner_email=data.get("owner_email", ""),
            billing_email=data.get("billing_email", ""),
            config=config,
            created_at=datetime.fromisoformat(data["created_at"]) if "created_at" in data else datetime.now(),
            updated_at=datetime.fromisoformat(data["updated_at"]) if "updated_at" in data else datetime.now(),
            trial_ends_at=datetime.fromisoformat(data["trial_ends_at"]) if data.get("trial_ends_at") else None,
            database_schema=data.get("database_schema"),
        )


# Default tier configurations
TIER_CONFIGS = {
    TenantTier.FREE: TenantConfig(
        features={"basic_agents": True},
        allowed_models=["claude-3-haiku"],
        max_tokens_per_request=2048,
        max_concurrent_agents=2,
        max_workflow_steps=10,
        max_parallel_workflows=1,
        workflow_retention_days=7,
    ),
    TenantTier.STARTER: TenantConfig(
        features={"basic_agents": True, "custom_workflows": True},
        allowed_models=["claude-3-haiku", "claude-3-sonnet"],
        max_tokens_per_request=4096,
        max_concurrent_agents=5,
        max_workflow_steps=25,
        max_parallel_workflows=3,
        workflow_retention_days=30,
    ),
    TenantTier.PROFESSIONAL: TenantConfig(
        features={"basic_agents": True, "custom_workflows": True, "integrations": True, "api_access": True},
        allowed_models=["claude-3-haiku", "claude-3-sonnet", "claude-3-opus"],
        max_tokens_per_request=8192,
        max_concurrent_agents=15,
        max_workflow_steps=100,
        max_parallel_workflows=10,
        workflow_retention_days=90,
    ),
    TenantTier.ENTERPRISE: TenantConfig(
        features={
            "basic_agents": True,
            "custom_workflows": True,
            "integrations": True,
            "api_access": True,
            "custom_agents": True,
            "sso": True,
            "audit_logs": True,
            "custom_branding": True,
        },
        allowed_models=["claude-3-haiku", "claude-3-sonnet", "claude-3-opus"],
        max_tokens_per_request=16384,
        max_concurrent_agents=50,
        max_workflow_steps=500,
        max_parallel_workflows=50,
        workflow_retention_days=365,
    ),
}


class TenantManager:
    """Manage tenant lifecycle and operations."""

    def __init__(self, db_pool=None):
        self.db_pool = db_pool
        self._cache: Dict[str, Tenant] = {}

    async def create_tenant(
        self,
        name: str,
        slug: str,
        owner_email: str,
        tier: TenantTier = TenantTier.FREE,
        trial_days: int = 14
    ) -> Tenant:
        """Create a new tenant."""
        tenant_id = str(uuid.uuid4())

        # Get default config for tier
        config = TIER_CONFIGS.get(tier, TIER_CONFIGS[TenantTier.FREE])

        tenant = Tenant(
            id=tenant_id,
            name=name,
            slug=slug,
            owner_email=owner_email,
            billing_email=owner_email,
            status=TenantStatus.TRIAL if trial_days > 0 else TenantStatus.ACTIVE,
            tier=tier,
            config=config,
            trial_ends_at=datetime.now() if trial_days <= 0 else None,
        )

        # Create database schema for tenant
        await self._create_tenant_schema(tenant)

        # Store tenant
        await self._store_tenant(tenant)

        self._cache[tenant_id] = tenant
        self._cache[slug] = tenant

        return tenant

    async def get_tenant(self, tenant_id: str) -> Optional[Tenant]:
        """Get tenant by ID."""
        if tenant_id in self._cache:
            return self._cache[tenant_id]

        tenant = await self._load_tenant(tenant_id)
        if tenant:
            self._cache[tenant_id] = tenant
            self._cache[tenant.slug] = tenant

        return tenant

    async def get_tenant_by_slug(self, slug: str) -> Optional[Tenant]:
        """Get tenant by slug."""
        if slug in self._cache:
            return self._cache[slug]

        tenant = await self._load_tenant_by_slug(slug)
        if tenant:
            self._cache[tenant.id] = tenant
            self._cache[slug] = tenant

        return tenant

    async def update_tenant(self, tenant: Tenant) -> Tenant:
        """Update tenant."""
        tenant.updated_at = datetime.now()
        await self._store_tenant(tenant)

        self._cache[tenant.id] = tenant
        self._cache[tenant.slug] = tenant

        return tenant

    async def suspend_tenant(self, tenant_id: str, reason: str = "") -> Tenant:
        """Suspend a tenant."""
        tenant = await self.get_tenant(tenant_id)
        if not tenant:
            raise ValueError(f"Tenant not found: {tenant_id}")

        tenant.status = TenantStatus.SUSPENDED
        return await self.update_tenant(tenant)

    async def activate_tenant(self, tenant_id: str) -> Tenant:
        """Activate a tenant."""
        tenant = await self.get_tenant(tenant_id)
        if not tenant:
            raise ValueError(f"Tenant not found: {tenant_id}")

        tenant.status = TenantStatus.ACTIVE
        return await self.update_tenant(tenant)

    async def upgrade_tier(self, tenant_id: str, new_tier: TenantTier) -> Tenant:
        """Upgrade tenant to a new tier."""
        tenant = await self.get_tenant(tenant_id)
        if not tenant:
            raise ValueError(f"Tenant not found: {tenant_id}")

        # Get new tier config but preserve customizations
        new_config = TIER_CONFIGS.get(new_tier, TIER_CONFIGS[TenantTier.FREE])

        # Merge configs - preserve custom settings
        tenant.config.features.update(new_config.features)
        tenant.config.allowed_models = new_config.allowed_models
        tenant.config.max_tokens_per_request = new_config.max_tokens_per_request
        tenant.config.max_concurrent_agents = new_config.max_concurrent_agents
        tenant.config.max_workflow_steps = new_config.max_workflow_steps
        tenant.config.max_parallel_workflows = new_config.max_parallel_workflows
        tenant.config.workflow_retention_days = new_config.workflow_retention_days

        tenant.tier = new_tier

        return await self.update_tenant(tenant)

    async def list_tenants(
        self,
        status: Optional[TenantStatus] = None,
        tier: Optional[TenantTier] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Tenant]:
        """List tenants with optional filters."""
        return await self._list_tenants(status, tier, limit, offset)

    async def delete_tenant(self, tenant_id: str, hard_delete: bool = False) -> None:
        """Delete a tenant."""
        tenant = await self.get_tenant(tenant_id)
        if not tenant:
            raise ValueError(f"Tenant not found: {tenant_id}")

        if hard_delete:
            await self._drop_tenant_schema(tenant)
            await self._delete_tenant(tenant_id)
        else:
            tenant.status = TenantStatus.CANCELLED
            await self.update_tenant(tenant)

        self._cache.pop(tenant_id, None)
        self._cache.pop(tenant.slug, None)

    # Database operations (implement with actual DB)
    async def _create_tenant_schema(self, tenant: Tenant) -> None:
        """Create database schema for tenant."""
        if not self.db_pool:
            return

        async with self.db_pool.acquire() as conn:
            await conn.execute(f'CREATE SCHEMA IF NOT EXISTS "{tenant.database_schema}"')

            # Create tenant-specific tables
            await conn.execute(f'''
                CREATE TABLE IF NOT EXISTS "{tenant.database_schema}".projects (
                    id UUID PRIMARY KEY,
                    name VARCHAR(255) NOT NULL,
                    description TEXT,
                    created_at TIMESTAMP DEFAULT NOW()
                )
            ''')

            await conn.execute(f'''
                CREATE TABLE IF NOT EXISTS "{tenant.database_schema}".workflows (
                    id UUID PRIMARY KEY,
                    project_id UUID REFERENCES "{tenant.database_schema}".projects(id),
                    name VARCHAR(255) NOT NULL,
                    status VARCHAR(50),
                    created_at TIMESTAMP DEFAULT NOW()
                )
            ''')

    async def _drop_tenant_schema(self, tenant: Tenant) -> None:
        """Drop database schema for tenant."""
        if not self.db_pool:
            return

        async with self.db_pool.acquire() as conn:
            await conn.execute(f'DROP SCHEMA IF EXISTS "{tenant.database_schema}" CASCADE')

    async def _store_tenant(self, tenant: Tenant) -> None:
        """Store tenant in database."""
        if not self.db_pool:
            return

        async with self.db_pool.acquire() as conn:
            await conn.execute('''
                INSERT INTO tenants (id, name, slug, status, tier, owner_email, billing_email, config, created_at, updated_at, trial_ends_at, database_schema)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
                ON CONFLICT (id) DO UPDATE SET
                    name = EXCLUDED.name,
                    status = EXCLUDED.status,
                    tier = EXCLUDED.tier,
                    owner_email = EXCLUDED.owner_email,
                    billing_email = EXCLUDED.billing_email,
                    config = EXCLUDED.config,
                    updated_at = EXCLUDED.updated_at,
                    trial_ends_at = EXCLUDED.trial_ends_at
            ''', tenant.id, tenant.name, tenant.slug, tenant.status.value, tenant.tier.value,
                tenant.owner_email, tenant.billing_email, tenant.config.to_dict(),
                tenant.created_at, tenant.updated_at, tenant.trial_ends_at, tenant.database_schema)

    async def _load_tenant(self, tenant_id: str) -> Optional[Tenant]:
        """Load tenant from database."""
        if not self.db_pool:
            return None

        async with self.db_pool.acquire() as conn:
            row = await conn.fetchrow('SELECT * FROM tenants WHERE id = $1', tenant_id)
            if row:
                return Tenant.from_dict(dict(row))
        return None

    async def _load_tenant_by_slug(self, slug: str) -> Optional[Tenant]:
        """Load tenant by slug from database."""
        if not self.db_pool:
            return None

        async with self.db_pool.acquire() as conn:
            row = await conn.fetchrow('SELECT * FROM tenants WHERE slug = $1', slug)
            if row:
                return Tenant.from_dict(dict(row))
        return None

    async def _list_tenants(
        self,
        status: Optional[TenantStatus],
        tier: Optional[TenantTier],
        limit: int,
        offset: int
    ) -> List[Tenant]:
        """List tenants from database."""
        if not self.db_pool:
            return []

        query = "SELECT * FROM tenants WHERE 1=1"
        params = []

        if status:
            query += f" AND status = ${len(params) + 1}"
            params.append(status.value)

        if tier:
            query += f" AND tier = ${len(params) + 1}"
            params.append(tier.value)

        query += f" LIMIT ${len(params) + 1} OFFSET ${len(params) + 2}"
        params.extend([limit, offset])

        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch(query, *params)
            return [Tenant.from_dict(dict(row)) for row in rows]

    async def _delete_tenant(self, tenant_id: str) -> None:
        """Delete tenant from database."""
        if not self.db_pool:
            return

        async with self.db_pool.acquire() as conn:
            await conn.execute('DELETE FROM tenants WHERE id = $1', tenant_id)


# Global tenant manager
tenant_manager = TenantManager()
