"""
Multi-Tenancy Module

Tenant isolation, resource quotas, and per-tenant configuration.
"""

from .tenant import (
    Tenant,
    TenantConfig,
    TenantStatus,
    TenantTier,
    TenantManager,
    tenant_manager,
)

from .isolation import (
    TenantContext,
    TenantMiddleware,
    tenant_required,
    get_current_tenant,
    set_current_tenant,
)

from .quotas import (
    ResourceQuota,
    QuotaManager,
    QuotaExceededError,
    quota_manager,
)

__all__ = [
    # Tenant
    "Tenant",
    "TenantConfig",
    "TenantStatus",
    "TenantTier",
    "TenantManager",
    "tenant_manager",
    # Isolation
    "TenantContext",
    "TenantMiddleware",
    "tenant_required",
    "get_current_tenant",
    "set_current_tenant",
    # Quotas
    "ResourceQuota",
    "QuotaManager",
    "QuotaExceededError",
    "quota_manager",
]
