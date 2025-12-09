"""
RBAC Service
Owner: Dev (Coder Agent)

Core service for role and permission management.
"""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Set
import logging

from .models import (
    Permission,
    Role,
    RoleAssignment,
    AccessPolicy,
    ResourceType,
    Action,
    SYSTEM_ROLES,
    SYSTEM_PERMISSIONS,
)

logger = logging.getLogger(__name__)


class RBACError(Exception):
    """RBAC-related error."""
    pass


class RBACService:
    """
    Role-Based Access Control service.

    Features:
    - Role management with inheritance
    - Permission management
    - Role assignment
    - Access checking
    """

    def __init__(self, store: Optional[Any] = None):
        """
        Initialize RBAC service.

        Args:
            store: Storage backend
        """
        self.store = store or InMemoryRBACStore()
        self._init_system_data()

    def _init_system_data(self):
        """Initialize system roles and permissions."""
        # Add system roles
        for role in SYSTEM_ROLES:
            if not self.store.get_role(role.id):
                self.store.create_role(role)

    # Role management

    async def create_role(
        self,
        name: str,
        description: Optional[str] = None,
        permission_ids: Optional[List[str]] = None,
        parent_role_ids: Optional[List[str]] = None,
        tenant_id: Optional[str] = None,
    ) -> Role:
        """Create a new role."""
        role = Role(
            id=str(uuid.uuid4()),
            name=name,
            description=description,
            parent_roles=parent_role_ids or [],
            tenant_id=tenant_id,
        )

        # Add permissions
        if permission_ids:
            for perm_id in permission_ids:
                perm = self._get_permission_by_id(perm_id)
                if perm:
                    role.permissions.append(perm)

        await self.store.create_role(role)
        logger.info(f"Role created: {role.name}")
        return role

    async def get_role(self, role_id: str) -> Optional[Role]:
        """Get a role by ID."""
        return await self.store.get_role(role_id)

    async def update_role(
        self,
        role_id: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
        permission_ids: Optional[List[str]] = None,
        parent_role_ids: Optional[List[str]] = None,
    ) -> Role:
        """Update a role."""
        role = await self.store.get_role(role_id)
        if not role:
            raise RBACError("Role not found")

        if role.is_system:
            raise RBACError("Cannot modify system role")

        if name:
            role.name = name
        if description:
            role.description = description
        if permission_ids is not None:
            role.permissions = [
                p for p in SYSTEM_PERMISSIONS
                if p.id in permission_ids
            ]
        if parent_role_ids is not None:
            role.parent_roles = parent_role_ids

        role.updated_at = datetime.utcnow()
        await self.store.update_role(role)
        return role

    async def delete_role(self, role_id: str) -> bool:
        """Delete a role."""
        role = await self.store.get_role(role_id)
        if not role:
            raise RBACError("Role not found")

        if role.is_system:
            raise RBACError("Cannot delete system role")

        await self.store.delete_role(role_id)
        return True

    async def list_roles(
        self,
        tenant_id: Optional[str] = None,
        include_system: bool = True,
    ) -> List[Role]:
        """List all roles."""
        return await self.store.list_roles(
            tenant_id=tenant_id,
            include_system=include_system,
        )

    # Role assignment

    async def assign_role(
        self,
        user_id: str,
        role_id: str,
        tenant_id: Optional[str] = None,
        resource_id: Optional[str] = None,
        resource_type: Optional[ResourceType] = None,
        assigned_by: Optional[str] = None,
        expires_at: Optional[datetime] = None,
    ) -> RoleAssignment:
        """Assign a role to a user."""
        role = await self.store.get_role(role_id)
        if not role:
            raise RBACError("Role not found")

        # Check for existing assignment
        existing = await self.store.get_assignment(
            user_id=user_id,
            role_id=role_id,
            tenant_id=tenant_id,
            resource_id=resource_id,
        )
        if existing:
            raise RBACError("Role already assigned")

        assignment = RoleAssignment(
            id=str(uuid.uuid4()),
            user_id=user_id,
            role_id=role_id,
            tenant_id=tenant_id,
            resource_id=resource_id,
            resource_type=resource_type,
            assigned_by=assigned_by,
            expires_at=expires_at,
        )

        await self.store.create_assignment(assignment)
        logger.info(f"Role {role.name} assigned to user {user_id}")
        return assignment

    async def revoke_role(
        self,
        user_id: str,
        role_id: str,
        tenant_id: Optional[str] = None,
        resource_id: Optional[str] = None,
    ) -> bool:
        """Revoke a role from a user."""
        assignment = await self.store.get_assignment(
            user_id=user_id,
            role_id=role_id,
            tenant_id=tenant_id,
            resource_id=resource_id,
        )

        if not assignment:
            raise RBACError("Role assignment not found")

        await self.store.delete_assignment(assignment.id)
        logger.info(f"Role {role_id} revoked from user {user_id}")
        return True

    async def get_user_roles(
        self,
        user_id: str,
        tenant_id: Optional[str] = None,
        resource_id: Optional[str] = None,
    ) -> List[Role]:
        """Get all roles assigned to a user."""
        assignments = await self.store.get_user_assignments(
            user_id=user_id,
            tenant_id=tenant_id,
            resource_id=resource_id,
        )

        roles = []
        for assignment in assignments:
            if not assignment.is_expired:
                role = await self.store.get_role(assignment.role_id)
                if role:
                    roles.append(role)

        return roles

    async def get_user_permissions(
        self,
        user_id: str,
        tenant_id: Optional[str] = None,
        resource_id: Optional[str] = None,
    ) -> Set[Permission]:
        """Get all effective permissions for a user."""
        roles = await self.get_user_roles(user_id, tenant_id, resource_id)
        permissions = set()

        # Collect permissions from all roles including inherited
        visited_roles = set()
        roles_to_process = list(roles)

        while roles_to_process:
            role = roles_to_process.pop()
            if role.id in visited_roles:
                continue

            visited_roles.add(role.id)
            permissions.update(role.permissions)

            # Add parent roles
            for parent_id in role.parent_roles:
                parent = await self.store.get_role(parent_id)
                if parent and parent.id not in visited_roles:
                    roles_to_process.append(parent)

        return permissions

    # Access checking

    async def check_access(
        self,
        user_id: str,
        resource_type: ResourceType,
        action: Action,
        tenant_id: Optional[str] = None,
        resource_id: Optional[str] = None,
    ) -> bool:
        """
        Check if user has access to perform action on resource.

        Args:
            user_id: User ID
            resource_type: Type of resource
            action: Action to perform
            tenant_id: Tenant context
            resource_id: Specific resource ID

        Returns:
            True if access is granted
        """
        permissions = await self.get_user_permissions(
            user_id=user_id,
            tenant_id=tenant_id,
            resource_id=resource_id,
        )

        for perm in permissions:
            if perm.matches(resource_type, action):
                return True

        return False

    async def get_accessible_resources(
        self,
        user_id: str,
        resource_type: ResourceType,
        action: Action,
        tenant_id: Optional[str] = None,
    ) -> List[str]:
        """Get list of resource IDs user can access."""
        assignments = await self.store.get_user_assignments(
            user_id=user_id,
            tenant_id=tenant_id,
        )

        resource_ids = []
        for assignment in assignments:
            if assignment.is_expired:
                continue
            if assignment.resource_type == resource_type and assignment.resource_id:
                role = await self.store.get_role(assignment.role_id)
                if role and role.has_permission(resource_type, action):
                    resource_ids.append(assignment.resource_id)

        return resource_ids

    def _get_permission_by_id(self, perm_id: str) -> Optional[Permission]:
        """Get a system permission by ID."""
        for perm in SYSTEM_PERMISSIONS:
            if perm.id == perm_id:
                return perm
        return None


class InMemoryRBACStore:
    """In-memory RBAC storage."""

    def __init__(self):
        self._roles: Dict[str, Role] = {}
        self._assignments: Dict[str, RoleAssignment] = {}

    async def create_role(self, role: Role):
        self._roles[role.id] = role

    async def get_role(self, role_id: str) -> Optional[Role]:
        return self._roles.get(role_id)

    async def update_role(self, role: Role):
        self._roles[role.id] = role

    async def delete_role(self, role_id: str):
        if role_id in self._roles:
            del self._roles[role_id]

    async def list_roles(
        self,
        tenant_id: Optional[str] = None,
        include_system: bool = True,
    ) -> List[Role]:
        result = []
        for role in self._roles.values():
            if not include_system and role.is_system:
                continue
            if tenant_id and role.tenant_id and role.tenant_id != tenant_id:
                continue
            result.append(role)
        return result

    async def create_assignment(self, assignment: RoleAssignment):
        self._assignments[assignment.id] = assignment

    async def get_assignment(
        self,
        user_id: str,
        role_id: str,
        tenant_id: Optional[str] = None,
        resource_id: Optional[str] = None,
    ) -> Optional[RoleAssignment]:
        for assignment in self._assignments.values():
            if (
                assignment.user_id == user_id
                and assignment.role_id == role_id
                and assignment.tenant_id == tenant_id
                and assignment.resource_id == resource_id
            ):
                return assignment
        return None

    async def delete_assignment(self, assignment_id: str):
        if assignment_id in self._assignments:
            del self._assignments[assignment_id]

    async def get_user_assignments(
        self,
        user_id: str,
        tenant_id: Optional[str] = None,
        resource_id: Optional[str] = None,
    ) -> List[RoleAssignment]:
        result = []
        for assignment in self._assignments.values():
            if assignment.user_id != user_id:
                continue
            if tenant_id and assignment.tenant_id != tenant_id:
                continue
            if resource_id and assignment.resource_id != resource_id:
                continue
            result.append(assignment)
        return result
