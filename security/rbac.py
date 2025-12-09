"""
Role-Based Access Control

Permission management, role definitions, and access enforcement.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Set, Optional, Any, Callable
from functools import wraps
from enum import Enum


class Permission(Enum):
    """System permissions."""
    # Project permissions
    PROJECT_CREATE = "project:create"
    PROJECT_READ = "project:read"
    PROJECT_UPDATE = "project:update"
    PROJECT_DELETE = "project:delete"

    # Workflow permissions
    WORKFLOW_CREATE = "workflow:create"
    WORKFLOW_READ = "workflow:read"
    WORKFLOW_UPDATE = "workflow:update"
    WORKFLOW_DELETE = "workflow:delete"
    WORKFLOW_EXECUTE = "workflow:execute"

    # Agent permissions
    AGENT_CREATE = "agent:create"
    AGENT_READ = "agent:read"
    AGENT_UPDATE = "agent:update"
    AGENT_DELETE = "agent:delete"
    AGENT_EXECUTE = "agent:execute"

    # User management
    USER_CREATE = "user:create"
    USER_READ = "user:read"
    USER_UPDATE = "user:update"
    USER_DELETE = "user:delete"
    USER_INVITE = "user:invite"

    # Tenant management
    TENANT_READ = "tenant:read"
    TENANT_UPDATE = "tenant:update"
    TENANT_BILLING = "tenant:billing"

    # Integration permissions
    INTEGRATION_CREATE = "integration:create"
    INTEGRATION_READ = "integration:read"
    INTEGRATION_UPDATE = "integration:update"
    INTEGRATION_DELETE = "integration:delete"

    # Admin permissions
    ADMIN_ACCESS = "admin:access"
    ADMIN_AUDIT = "admin:audit"
    ADMIN_SETTINGS = "admin:settings"

    # API permissions
    API_ACCESS = "api:access"
    API_ADMIN = "api:admin"


@dataclass
class Role:
    """A role with a set of permissions."""
    name: str
    description: str
    permissions: Set[Permission] = field(default_factory=set)
    is_system: bool = False  # System roles cannot be deleted

    def has_permission(self, permission: Permission) -> bool:
        """Check if role has a permission."""
        return permission in self.permissions

    def add_permission(self, permission: Permission) -> None:
        """Add a permission to the role."""
        self.permissions.add(permission)

    def remove_permission(self, permission: Permission) -> None:
        """Remove a permission from the role."""
        self.permissions.discard(permission)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "description": self.description,
            "permissions": [p.value for p in self.permissions],
            "is_system": self.is_system,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Role":
        """Create from dictionary."""
        return cls(
            name=data["name"],
            description=data["description"],
            permissions={Permission(p) for p in data.get("permissions", [])},
            is_system=data.get("is_system", False),
        )


# Pre-defined system roles
SYSTEM_ROLES = {
    "owner": Role(
        name="owner",
        description="Full access to all resources",
        permissions=set(Permission),  # All permissions
        is_system=True
    ),
    "admin": Role(
        name="admin",
        description="Administrative access",
        permissions={
            Permission.PROJECT_CREATE, Permission.PROJECT_READ, Permission.PROJECT_UPDATE, Permission.PROJECT_DELETE,
            Permission.WORKFLOW_CREATE, Permission.WORKFLOW_READ, Permission.WORKFLOW_UPDATE, Permission.WORKFLOW_DELETE, Permission.WORKFLOW_EXECUTE,
            Permission.AGENT_CREATE, Permission.AGENT_READ, Permission.AGENT_UPDATE, Permission.AGENT_DELETE, Permission.AGENT_EXECUTE,
            Permission.USER_CREATE, Permission.USER_READ, Permission.USER_UPDATE, Permission.USER_DELETE, Permission.USER_INVITE,
            Permission.TENANT_READ, Permission.TENANT_UPDATE,
            Permission.INTEGRATION_CREATE, Permission.INTEGRATION_READ, Permission.INTEGRATION_UPDATE, Permission.INTEGRATION_DELETE,
            Permission.ADMIN_ACCESS, Permission.ADMIN_AUDIT,
            Permission.API_ACCESS,
        },
        is_system=True
    ),
    "developer": Role(
        name="developer",
        description="Can create and manage workflows and agents",
        permissions={
            Permission.PROJECT_CREATE, Permission.PROJECT_READ, Permission.PROJECT_UPDATE,
            Permission.WORKFLOW_CREATE, Permission.WORKFLOW_READ, Permission.WORKFLOW_UPDATE, Permission.WORKFLOW_DELETE, Permission.WORKFLOW_EXECUTE,
            Permission.AGENT_CREATE, Permission.AGENT_READ, Permission.AGENT_UPDATE, Permission.AGENT_DELETE, Permission.AGENT_EXECUTE,
            Permission.INTEGRATION_READ,
            Permission.API_ACCESS,
        },
        is_system=True
    ),
    "analyst": Role(
        name="analyst",
        description="Can view and execute workflows",
        permissions={
            Permission.PROJECT_READ,
            Permission.WORKFLOW_READ, Permission.WORKFLOW_EXECUTE,
            Permission.AGENT_READ, Permission.AGENT_EXECUTE,
            Permission.API_ACCESS,
        },
        is_system=True
    ),
    "viewer": Role(
        name="viewer",
        description="Read-only access",
        permissions={
            Permission.PROJECT_READ,
            Permission.WORKFLOW_READ,
            Permission.AGENT_READ,
        },
        is_system=True
    ),
}


class RBACManager:
    """Manage roles and permissions."""

    def __init__(self, db_pool=None):
        self.db_pool = db_pool
        self._roles: Dict[str, Role] = {**SYSTEM_ROLES}
        self._user_roles: Dict[str, List[str]] = {}  # user_id -> role names

    async def get_role(self, role_name: str) -> Optional[Role]:
        """Get a role by name."""
        return self._roles.get(role_name)

    async def create_role(
        self,
        name: str,
        description: str,
        permissions: List[Permission]
    ) -> Role:
        """Create a new custom role."""
        if name in self._roles:
            raise ValueError(f"Role '{name}' already exists")

        role = Role(
            name=name,
            description=description,
            permissions=set(permissions),
            is_system=False
        )

        self._roles[name] = role
        await self._save_role(role)

        return role

    async def update_role(
        self,
        name: str,
        description: Optional[str] = None,
        permissions: Optional[List[Permission]] = None
    ) -> Role:
        """Update a custom role."""
        role = self._roles.get(name)
        if not role:
            raise ValueError(f"Role '{name}' not found")

        if role.is_system:
            raise ValueError("Cannot modify system roles")

        if description:
            role.description = description
        if permissions is not None:
            role.permissions = set(permissions)

        await self._save_role(role)
        return role

    async def delete_role(self, name: str) -> None:
        """Delete a custom role."""
        role = self._roles.get(name)
        if not role:
            raise ValueError(f"Role '{name}' not found")

        if role.is_system:
            raise ValueError("Cannot delete system roles")

        del self._roles[name]
        await self._delete_role(name)

    async def assign_role(self, user_id: str, role_name: str) -> None:
        """Assign a role to a user."""
        if role_name not in self._roles:
            raise ValueError(f"Role '{role_name}' not found")

        if user_id not in self._user_roles:
            self._user_roles[user_id] = []

        if role_name not in self._user_roles[user_id]:
            self._user_roles[user_id].append(role_name)
            await self._save_user_roles(user_id)

    async def revoke_role(self, user_id: str, role_name: str) -> None:
        """Revoke a role from a user."""
        if user_id in self._user_roles and role_name in self._user_roles[user_id]:
            self._user_roles[user_id].remove(role_name)
            await self._save_user_roles(user_id)

    async def get_user_roles(self, user_id: str) -> List[Role]:
        """Get all roles for a user."""
        role_names = self._user_roles.get(user_id, [])
        return [self._roles[name] for name in role_names if name in self._roles]

    async def get_user_permissions(self, user_id: str) -> Set[Permission]:
        """Get all permissions for a user across all roles."""
        roles = await self.get_user_roles(user_id)
        permissions = set()
        for role in roles:
            permissions.update(role.permissions)
        return permissions

    async def has_permission(self, user_id: str, permission: Permission) -> bool:
        """Check if user has a specific permission."""
        permissions = await self.get_user_permissions(user_id)
        return permission in permissions

    async def has_any_permission(self, user_id: str, permissions: List[Permission]) -> bool:
        """Check if user has any of the specified permissions."""
        user_permissions = await self.get_user_permissions(user_id)
        return bool(user_permissions.intersection(permissions))

    async def has_all_permissions(self, user_id: str, permissions: List[Permission]) -> bool:
        """Check if user has all of the specified permissions."""
        user_permissions = await self.get_user_permissions(user_id)
        return all(p in user_permissions for p in permissions)

    async def list_roles(self) -> List[Role]:
        """List all roles."""
        return list(self._roles.values())

    # Database operations
    async def _save_role(self, role: Role) -> None:
        """Save role to database."""
        if self.db_pool:
            async with self.db_pool.acquire() as conn:
                await conn.execute('''
                    INSERT INTO roles (name, description, permissions, is_system)
                    VALUES ($1, $2, $3, $4)
                    ON CONFLICT (name) DO UPDATE SET
                        description = EXCLUDED.description,
                        permissions = EXCLUDED.permissions
                ''', role.name, role.description,
                    [p.value for p in role.permissions], role.is_system)

    async def _delete_role(self, name: str) -> None:
        """Delete role from database."""
        if self.db_pool:
            async with self.db_pool.acquire() as conn:
                await conn.execute('DELETE FROM roles WHERE name = $1', name)

    async def _save_user_roles(self, user_id: str) -> None:
        """Save user roles to database."""
        if self.db_pool:
            async with self.db_pool.acquire() as conn:
                # Clear existing roles
                await conn.execute('DELETE FROM user_roles WHERE user_id = $1', user_id)
                # Insert new roles
                for role_name in self._user_roles.get(user_id, []):
                    await conn.execute('''
                        INSERT INTO user_roles (user_id, role_name)
                        VALUES ($1, $2)
                    ''', user_id, role_name)


# Global RBAC manager
rbac_manager = RBACManager()


# Context for current user permissions
from contextvars import ContextVar
_current_user_permissions: ContextVar[Set[Permission]] = ContextVar(
    "current_user_permissions",
    default=set()
)


def set_current_permissions(permissions: Set[Permission]) -> None:
    """Set permissions for current context."""
    _current_user_permissions.set(permissions)


def get_current_permissions() -> Set[Permission]:
    """Get permissions for current context."""
    return _current_user_permissions.get()


class PermissionDeniedError(Exception):
    """Raised when permission check fails."""
    pass


def require_permission(permission: Permission) -> Callable:
    """Decorator to require a specific permission."""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            permissions = get_current_permissions()
            if permission not in permissions:
                raise PermissionDeniedError(
                    f"Permission denied: {permission.value} required"
                )
            return await func(*args, **kwargs)

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            permissions = get_current_permissions()
            if permission not in permissions:
                raise PermissionDeniedError(
                    f"Permission denied: {permission.value} required"
                )
            return func(*args, **kwargs)

        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


def require_any_permission(*required_permissions: Permission) -> Callable:
    """Decorator to require any of the specified permissions."""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            permissions = get_current_permissions()
            if not any(p in permissions for p in required_permissions):
                raise PermissionDeniedError(
                    f"Permission denied: one of {[p.value for p in required_permissions]} required"
                )
            return await func(*args, **kwargs)

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            permissions = get_current_permissions()
            if not any(p in permissions for p in required_permissions):
                raise PermissionDeniedError(
                    f"Permission denied: one of {[p.value for p in required_permissions]} required"
                )
            return func(*args, **kwargs)

        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


def require_role(role_name: str) -> Callable:
    """Decorator to require a specific role (checks all role permissions)."""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            role = SYSTEM_ROLES.get(role_name)
            if not role:
                raise ValueError(f"Unknown role: {role_name}")

            permissions = get_current_permissions()
            if not role.permissions.issubset(permissions):
                raise PermissionDeniedError(
                    f"Permission denied: {role_name} role required"
                )
            return await func(*args, **kwargs)

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            role = SYSTEM_ROLES.get(role_name)
            if not role:
                raise ValueError(f"Unknown role: {role_name}")

            permissions = get_current_permissions()
            if not role.permissions.issubset(permissions):
                raise PermissionDeniedError(
                    f"Permission denied: {role_name} role required"
                )
            return func(*args, **kwargs)

        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator
