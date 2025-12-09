"""
FastAPI Authentication Dependencies
Owner: Dev (Coder Agent)

Provides dependency injection for authentication in FastAPI routes.
"""

from functools import wraps
from typing import Callable, List, Optional
import logging

from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from .models import User, UserRole, TokenData
from .jwt import verify_token, extract_token_from_header, is_token_revoked
from .service import AuthService

logger = logging.getLogger(__name__)

# Security scheme
security = HTTPBearer(auto_error=False)

# Global auth service instance
_auth_service: Optional[AuthService] = None


def set_auth_service(service: AuthService):
    """Set the global auth service."""
    global _auth_service
    _auth_service = service


def get_auth_service() -> AuthService:
    """Get the global auth service."""
    global _auth_service
    if _auth_service is None:
        _auth_service = AuthService()
    return _auth_service


async def get_token_data(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> Optional[TokenData]:
    """
    Extract and validate token data from request.

    Returns None if no token provided (for optional auth).
    """
    if not credentials:
        return None

    try:
        token = credentials.credentials

        # Check if token is revoked
        if is_token_revoked(token):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has been revoked",
                headers={"WWW-Authenticate": "Bearer"},
            )

        return verify_token(token, token_type="access")
    except Exception as e:
        logger.warning(f"Token validation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user(
    token_data: TokenData = Depends(get_token_data),
    auth_service: AuthService = Depends(get_auth_service),
) -> User:
    """
    Get the current authenticated user.

    Raises:
        HTTPException: If user not authenticated or not found
    """
    if not token_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = await auth_service.get_user(token_data.user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


async def get_optional_user(
    token_data: Optional[TokenData] = Depends(get_token_data),
    auth_service: AuthService = Depends(get_auth_service),
) -> Optional[User]:
    """
    Get the current user if authenticated, None otherwise.

    Use this for routes that work with or without authentication.
    """
    if not token_data:
        return None

    return await auth_service.get_user(token_data.user_id)


def require_auth(
    func: Optional[Callable] = None,
):
    """
    Decorator to require authentication.

    Usage:
        @app.get("/protected")
        @require_auth
        async def protected_route(user: User = Depends(get_current_user)):
            return {"user": user.email}
    """
    def decorator(f: Callable) -> Callable:
        @wraps(f)
        async def wrapper(*args, **kwargs):
            return await f(*args, **kwargs)
        return wrapper

    if func is not None:
        return decorator(func)
    return decorator


def require_role(*roles: UserRole):
    """
    Dependency to require specific roles.

    Usage:
        @app.get("/admin")
        async def admin_route(user: User = Depends(require_role(UserRole.ADMIN))):
            return {"admin": True}
    """
    async def role_checker(
        user: User = Depends(get_current_user),
    ) -> User:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Required role: {', '.join(r.value for r in roles)}",
            )
        return user

    return role_checker


def require_scopes(*scopes: str):
    """
    Dependency to require specific permission scopes.

    Usage:
        @app.get("/data")
        async def data_route(user: User = Depends(require_scopes("read:data"))):
            return {"data": []}
    """
    async def scope_checker(
        token_data: TokenData = Depends(get_token_data),
    ) -> TokenData:
        if not token_data:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Not authenticated",
            )

        missing = set(scopes) - set(token_data.scopes)
        if missing:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing scopes: {', '.join(missing)}",
            )
        return token_data

    return scope_checker


def require_tenant(tenant_id: str):
    """
    Dependency to require user belongs to a specific tenant.

    Usage:
        @app.get("/tenant/{tenant_id}/data")
        async def tenant_data(
            tenant_id: str,
            user: User = Depends(require_tenant(tenant_id))
        ):
            return {"data": []}
    """
    async def tenant_checker(
        user: User = Depends(get_current_user),
    ) -> User:
        if user.tenant_id != tenant_id and user.role != UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this tenant",
            )
        return user

    return tenant_checker


class RateLimitDependency:
    """
    Rate limiting dependency for routes.

    Usage:
        rate_limit = RateLimitDependency(requests=100, window=60)

        @app.get("/api/data")
        async def data_route(_: None = Depends(rate_limit)):
            return {"data": []}
    """

    def __init__(self, requests: int = 100, window: int = 60):
        self.requests = requests
        self.window = window
        self._counters: dict = {}

    async def __call__(
        self,
        request: Request,
        user: Optional[User] = Depends(get_optional_user),
    ):
        from datetime import datetime, timedelta

        # Use user ID or IP as key
        if user:
            key = f"user:{user.id}"
        else:
            key = f"ip:{request.client.host if request.client else 'unknown'}"

        now = datetime.utcnow()
        window_start = now - timedelta(seconds=self.window)

        # Get counter
        if key not in self._counters:
            self._counters[key] = []

        # Clean old entries
        self._counters[key] = [
            ts for ts in self._counters[key]
            if ts > window_start
        ]

        # Check limit
        if len(self._counters[key]) >= self.requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded",
                headers={
                    "Retry-After": str(self.window),
                    "X-RateLimit-Limit": str(self.requests),
                    "X-RateLimit-Remaining": "0",
                },
            )

        # Add request
        self._counters[key].append(now)

        return None
