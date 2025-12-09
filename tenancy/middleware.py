"""
Tenant Middleware
Owner: Dev (Coder Agent)

FastAPI middleware for tenant context handling.
"""

from typing import Callable, Optional
import logging

from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware

from .context import set_current_tenant, clear_current_tenant
from .service import TenantService

logger = logging.getLogger(__name__)


class TenantMiddleware(BaseHTTPMiddleware):
    """
    Middleware to extract and set tenant context.

    Supports multiple tenant identification methods:
    - Subdomain: tenant.example.com
    - Header: X-Tenant-ID
    - Path: /tenant/{tenant_id}/...
    """

    def __init__(
        self,
        app,
        tenant_service: TenantService,
        subdomain_base: Optional[str] = None,
        header_name: str = "X-Tenant-ID",
        path_prefix: str = "/tenant/",
        require_tenant: bool = False,
        exclude_paths: Optional[list] = None,
    ):
        super().__init__(app)
        self.tenant_service = tenant_service
        self.subdomain_base = subdomain_base
        self.header_name = header_name
        self.path_prefix = path_prefix
        self.require_tenant = require_tenant
        self.exclude_paths = exclude_paths or [
            "/health",
            "/docs",
            "/openapi.json",
            "/auth/login",
            "/auth/register",
        ]

    async def dispatch(self, request: Request, call_next: Callable):
        # Check if path is excluded
        path = request.url.path
        if any(path.startswith(p) for p in self.exclude_paths):
            return await call_next(request)

        try:
            # Try to identify tenant
            tenant = await self._identify_tenant(request)

            if tenant:
                set_current_tenant(tenant)
                # Add tenant to request state for easy access
                request.state.tenant = tenant
            elif self.require_tenant:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Tenant identification required",
                )

            response = await call_next(request)
            return response

        finally:
            clear_current_tenant()

    async def _identify_tenant(self, request: Request):
        """Try to identify tenant from request."""
        tenant = None

        # Method 1: Header
        tenant_id = request.headers.get(self.header_name)
        if tenant_id:
            tenant = await self.tenant_service.get_tenant(tenant_id)
            if tenant:
                return tenant

        # Method 2: Subdomain
        if self.subdomain_base:
            host = request.headers.get("host", "")
            if host.endswith(self.subdomain_base):
                subdomain = host.replace(self.subdomain_base, "").rstrip(".")
                if subdomain and subdomain != "www":
                    tenant = await self.tenant_service.get_tenant_by_slug(subdomain)
                    if tenant:
                        return tenant

        # Method 3: Path prefix
        path = request.url.path
        if path.startswith(self.path_prefix):
            parts = path[len(self.path_prefix):].split("/")
            if parts:
                tenant_slug = parts[0]
                tenant = await self.tenant_service.get_tenant_by_slug(tenant_slug)
                if tenant:
                    return tenant

        return None


def get_tenant_from_request(request: Request):
    """
    Get tenant from request state.

    Usage in route handlers:
        @app.get("/data")
        async def get_data(request: Request):
            tenant = get_tenant_from_request(request)
            if not tenant:
                raise HTTPException(400, "No tenant")
            return {"tenant": tenant.name}
    """
    return getattr(request.state, "tenant", None)


def require_tenant_middleware(
    request: Request,
):
    """
    Dependency to require tenant in request.

    Usage:
        @app.get("/data")
        async def get_data(tenant = Depends(require_tenant_middleware)):
            return {"tenant": tenant.name}
    """
    tenant = get_tenant_from_request(request)
    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tenant identification required",
        )
    return tenant
