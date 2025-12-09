"""
Tenant Isolation

Request-scoped tenant context and middleware for tenant isolation.
"""

from contextvars import ContextVar
from typing import Optional, Callable, Any
from functools import wraps
from dataclasses import dataclass

from .tenant import Tenant, TenantManager, TenantStatus


# Context variable for current tenant
_current_tenant: ContextVar[Optional[Tenant]] = ContextVar("current_tenant", default=None)


def get_current_tenant() -> Optional[Tenant]:
    """Get the current tenant from context."""
    return _current_tenant.get()


def set_current_tenant(tenant: Optional[Tenant]) -> None:
    """Set the current tenant in context."""
    _current_tenant.set(tenant)


@dataclass
class TenantContext:
    """Context manager for tenant scoped operations."""
    tenant: Tenant
    _token: Any = None

    def __enter__(self) -> "TenantContext":
        self._token = _current_tenant.set(self.tenant)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        _current_tenant.reset(self._token)

    async def __aenter__(self) -> "TenantContext":
        return self.__enter__()

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        self.__exit__(exc_type, exc_val, exc_tb)


def tenant_required(func: Callable) -> Callable:
    """Decorator requiring a valid tenant context."""
    @wraps(func)
    async def async_wrapper(*args, **kwargs):
        tenant = get_current_tenant()
        if not tenant:
            raise TenantRequiredError("No tenant context found")
        if not tenant.is_active():
            raise TenantInactiveError(f"Tenant {tenant.slug} is not active")
        return await func(*args, **kwargs)

    @wraps(func)
    def sync_wrapper(*args, **kwargs):
        tenant = get_current_tenant()
        if not tenant:
            raise TenantRequiredError("No tenant context found")
        if not tenant.is_active():
            raise TenantInactiveError(f"Tenant {tenant.slug} is not active")
        return func(*args, **kwargs)

    import asyncio
    if asyncio.iscoroutinefunction(func):
        return async_wrapper
    return sync_wrapper


def feature_required(feature: str) -> Callable:
    """Decorator requiring a specific feature."""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            tenant = get_current_tenant()
            if not tenant:
                raise TenantRequiredError("No tenant context found")
            if not tenant.has_feature(feature):
                raise FeatureNotEnabledError(f"Feature '{feature}' is not enabled for tenant {tenant.slug}")
            return await func(*args, **kwargs)

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            tenant = get_current_tenant()
            if not tenant:
                raise TenantRequiredError("No tenant context found")
            if not tenant.has_feature(feature):
                raise FeatureNotEnabledError(f"Feature '{feature}' is not enabled for tenant {tenant.slug}")
            return func(*args, **kwargs)

        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


class TenantRequiredError(Exception):
    """Raised when tenant context is required but not found."""
    pass


class TenantInactiveError(Exception):
    """Raised when tenant is not active."""
    pass


class FeatureNotEnabledError(Exception):
    """Raised when a required feature is not enabled."""
    pass


class TenantMiddleware:
    """
    Middleware for extracting and setting tenant context.

    Supports multiple tenant identification strategies:
    - Header: X-Tenant-ID or X-Tenant-Slug
    - Subdomain: tenant.example.com
    - Path prefix: /tenant/{slug}/...
    - JWT claim: tenant_id in token
    """

    def __init__(
        self,
        tenant_manager: TenantManager,
        header_name: str = "X-Tenant-ID",
        slug_header_name: str = "X-Tenant-Slug",
        use_subdomain: bool = False,
        use_path_prefix: bool = False
    ):
        self.tenant_manager = tenant_manager
        self.header_name = header_name
        self.slug_header_name = slug_header_name
        self.use_subdomain = use_subdomain
        self.use_path_prefix = use_path_prefix

    async def __call__(self, request, call_next):
        """Process request and set tenant context."""
        tenant = await self._extract_tenant(request)

        if tenant:
            with TenantContext(tenant):
                response = await call_next(request)
                # Add tenant info to response headers
                response.headers["X-Tenant-ID"] = tenant.id
                return response
        else:
            return await call_next(request)

    async def _extract_tenant(self, request) -> Optional[Tenant]:
        """Extract tenant from request."""
        # Try header first
        tenant_id = request.headers.get(self.header_name)
        if tenant_id:
            return await self.tenant_manager.get_tenant(tenant_id)

        # Try slug header
        tenant_slug = request.headers.get(self.slug_header_name)
        if tenant_slug:
            return await self.tenant_manager.get_tenant_by_slug(tenant_slug)

        # Try subdomain
        if self.use_subdomain:
            tenant = await self._extract_from_subdomain(request)
            if tenant:
                return tenant

        # Try path prefix
        if self.use_path_prefix:
            tenant = await self._extract_from_path(request)
            if tenant:
                return tenant

        # Try JWT claim
        tenant = await self._extract_from_jwt(request)
        if tenant:
            return tenant

        return None

    async def _extract_from_subdomain(self, request) -> Optional[Tenant]:
        """Extract tenant from subdomain."""
        host = request.headers.get("host", "")
        parts = host.split(".")

        if len(parts) >= 3:  # subdomain.domain.tld
            slug = parts[0]
            if slug not in ("www", "api", "app"):
                return await self.tenant_manager.get_tenant_by_slug(slug)

        return None

    async def _extract_from_path(self, request) -> Optional[Tenant]:
        """Extract tenant from path prefix."""
        path = request.url.path
        parts = path.strip("/").split("/")

        if len(parts) >= 2 and parts[0] == "tenant":
            slug = parts[1]
            return await self.tenant_manager.get_tenant_by_slug(slug)

        return None

    async def _extract_from_jwt(self, request) -> Optional[Tenant]:
        """Extract tenant from JWT token."""
        auth_header = request.headers.get("authorization", "")

        if auth_header.startswith("Bearer "):
            token = auth_header[7:]
            # Decode JWT and extract tenant_id claim
            # This would use actual JWT library in production
            try:
                import jwt
                payload = jwt.decode(token, options={"verify_signature": False})
                tenant_id = payload.get("tenant_id")
                if tenant_id:
                    return await self.tenant_manager.get_tenant(tenant_id)
            except Exception:
                pass

        return None


class TenantAwareQuery:
    """Helper for building tenant-aware database queries."""

    def __init__(self, base_query: str):
        self.base_query = base_query
        self._tenant = get_current_tenant()

    @property
    def schema(self) -> str:
        """Get the current tenant's schema."""
        if self._tenant:
            return self._tenant.database_schema
        return "public"

    def with_schema(self) -> str:
        """Return query with tenant schema prefix."""
        return self.base_query.replace("{schema}", f'"{self.schema}"')

    @staticmethod
    def table(table_name: str) -> str:
        """Get fully qualified table name for current tenant."""
        tenant = get_current_tenant()
        if tenant:
            return f'"{tenant.database_schema}".{table_name}'
        return f"public.{table_name}"


class TenantAwareConnection:
    """Database connection wrapper that enforces tenant isolation."""

    def __init__(self, connection, tenant: Optional[Tenant] = None):
        self._conn = connection
        self._tenant = tenant or get_current_tenant()

    async def execute(self, query: str, *args):
        """Execute query in tenant schema."""
        if self._tenant:
            await self._conn.execute(f'SET search_path TO "{self._tenant.database_schema}"')
        return await self._conn.execute(query, *args)

    async def fetch(self, query: str, *args):
        """Fetch results in tenant schema."""
        if self._tenant:
            await self._conn.execute(f'SET search_path TO "{self._tenant.database_schema}"')
        return await self._conn.fetch(query, *args)

    async def fetchrow(self, query: str, *args):
        """Fetch single row in tenant schema."""
        if self._tenant:
            await self._conn.execute(f'SET search_path TO "{self._tenant.database_schema}"')
        return await self._conn.fetchrow(query, *args)

    async def fetchval(self, query: str, *args):
        """Fetch single value in tenant schema."""
        if self._tenant:
            await self._conn.execute(f'SET search_path TO "{self._tenant.database_schema}"')
        return await self._conn.fetchval(query, *args)
