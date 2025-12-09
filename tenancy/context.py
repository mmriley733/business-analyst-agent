"""
Tenant Context Management
Owner: Dev (Coder Agent)

Thread-safe tenant context for request handling.
"""

from contextvars import ContextVar
from contextlib import contextmanager
from typing import Optional

from .models import Tenant

# Context variable for current tenant
_current_tenant: ContextVar[Optional[Tenant]] = ContextVar(
    "current_tenant",
    default=None,
)


def get_current_tenant() -> Optional[Tenant]:
    """Get the current tenant from context."""
    return _current_tenant.get()


def set_current_tenant(tenant: Optional[Tenant]) -> None:
    """Set the current tenant in context."""
    _current_tenant.set(tenant)


def clear_current_tenant() -> None:
    """Clear the current tenant from context."""
    _current_tenant.set(None)


@contextmanager
def tenant_context(tenant: Tenant):
    """
    Context manager for tenant operations.

    Usage:
        with tenant_context(tenant):
            # All operations here use this tenant
            do_something()
    """
    previous = get_current_tenant()
    set_current_tenant(tenant)
    try:
        yield tenant
    finally:
        set_current_tenant(previous)


def require_current_tenant() -> Tenant:
    """
    Get current tenant or raise error if not set.

    Raises:
        RuntimeError: If no tenant in context
    """
    tenant = get_current_tenant()
    if tenant is None:
        raise RuntimeError("No tenant in current context")
    return tenant


class TenantAware:
    """
    Mixin for tenant-aware classes.

    Usage:
        class MyService(TenantAware):
            def get_data(self):
                tenant = self.get_tenant()
                # Use tenant...
    """

    def get_tenant(self) -> Optional[Tenant]:
        """Get current tenant."""
        return get_current_tenant()

    def require_tenant(self) -> Tenant:
        """Get current tenant or raise error."""
        return require_current_tenant()

    @property
    def tenant_id(self) -> Optional[str]:
        """Get current tenant ID."""
        tenant = self.get_tenant()
        return tenant.id if tenant else None


def tenant_scoped(func):
    """
    Decorator to ensure function runs with tenant context.

    Automatically passes tenant_id to functions that expect it.

    Usage:
        @tenant_scoped
        def get_workflows(tenant_id: str):
            return db.query(Workflow).filter_by(tenant_id=tenant_id)
    """
    import functools
    import inspect

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        # Check if tenant_id already provided
        if "tenant_id" in kwargs:
            return func(*args, **kwargs)

        # Get from context
        tenant = get_current_tenant()
        if not tenant:
            raise RuntimeError("No tenant in context for tenant_scoped function")

        # Check if function expects tenant_id
        sig = inspect.signature(func)
        if "tenant_id" in sig.parameters:
            kwargs["tenant_id"] = tenant.id

        return func(*args, **kwargs)

    @functools.wraps(func)
    async def async_wrapper(*args, **kwargs):
        if "tenant_id" in kwargs:
            return await func(*args, **kwargs)

        tenant = get_current_tenant()
        if not tenant:
            raise RuntimeError("No tenant in context for tenant_scoped function")

        sig = inspect.signature(func)
        if "tenant_id" in sig.parameters:
            kwargs["tenant_id"] = tenant.id

        return await func(*args, **kwargs)

    if inspect.iscoroutinefunction(func):
        return async_wrapper
    return wrapper
