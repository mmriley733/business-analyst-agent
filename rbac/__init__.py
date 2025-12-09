"""
Role-Based Access Control (RBAC)
Owner: Dev (Coder Agent)

Fine-grained permissions with role hierarchy.
"""

from .models import (
    Permission,
    Role,
    RoleAssignment,
    PolicyRule,
    AccessPolicy,
)
from .service import RBACService
from .policy import PolicyEngine
from .decorators import require_permission, check_access

__all__ = [
    # Models
    "Permission",
    "Role",
    "RoleAssignment",
    "PolicyRule",
    "AccessPolicy",
    # Service
    "RBACService",
    # Policy
    "PolicyEngine",
    # Decorators
    "require_permission",
    "check_access",
]
