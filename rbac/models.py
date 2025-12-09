"""
RBAC Models
Owner: Dev (Coder Agent)

Data models for roles, permissions, and policies.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Set
import uuid


class ResourceType(Enum):
    """Types of resources that can be protected."""
    WORKFLOW = "workflow"
    EXECUTION = "execution"
    AGENT = "agent"
    TASK = "task"
    SECRET = "secret"
    WEBHOOK = "webhook"
    TEMPLATE = "template"
    USER = "user"
    TENANT = "tenant"
    API_KEY = "api_key"
    SYSTEM = "system"


class Action(Enum):
    """Actions that can be performed on resources."""
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    EXECUTE = "execute"
    MANAGE = "manage"
    ADMIN = "admin"
    ALL = "*"


@dataclass
class Permission:
    """A permission defines access to a resource action."""
    id: str
    name: str
    resource_type: ResourceType
    action: Action
    description: Optional[str] = None
    conditions: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "resource_type": self.resource_type.value,
            "action": self.action.value,
            "description": self.description,
            "conditions": self.conditions,
        }

    @property
    def key(self) -> str:
        """Permission key for matching."""
        return f"{self.resource_type.value}:{self.action.value}"

    def matches(
        self,
        resource_type: ResourceType,
        action: Action,
    ) -> bool:
        """Check if permission matches a resource/action combination."""
        if self.action == Action.ALL or action == Action.ALL:
            type_match = self.resource_type == resource_type
        else:
            type_match = self.resource_type == resource_type
            action_match = self.action == action or self.action == Action.ADMIN
            return type_match and action_match
        return type_match


@dataclass
class Role:
    """A role groups permissions together."""
    id: str
    name: str
    description: Optional[str] = None
    permissions: List[Permission] = field(default_factory=list)
    parent_roles: List[str] = field(default_factory=list)  # Role inheritance
    is_system: bool = False  # System roles cannot be deleted
    tenant_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self, include_permissions: bool = True) -> Dict[str, Any]:
        result = {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "parent_roles": self.parent_roles,
            "is_system": self.is_system,
            "tenant_id": self.tenant_id,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "metadata": self.metadata,
        }
        if include_permissions:
            result["permissions"] = [p.to_dict() for p in self.permissions]
        return result

    def has_permission(
        self,
        resource_type: ResourceType,
        action: Action,
    ) -> bool:
        """Check if role has a specific permission."""
        return any(
            p.matches(resource_type, action)
            for p in self.permissions
        )


@dataclass
class RoleAssignment:
    """Assignment of a role to a user."""
    id: str
    user_id: str
    role_id: str
    tenant_id: Optional[str] = None
    resource_id: Optional[str] = None  # For resource-scoped assignments
    resource_type: Optional[ResourceType] = None
    assigned_by: Optional[str] = None
    assigned_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "role_id": self.role_id,
            "tenant_id": self.tenant_id,
            "resource_id": self.resource_id,
            "resource_type": self.resource_type.value if self.resource_type else None,
            "assigned_by": self.assigned_by,
            "assigned_at": self.assigned_at.isoformat(),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
        }

    @property
    def is_expired(self) -> bool:
        if not self.expires_at:
            return False
        return datetime.utcnow() > self.expires_at


class PolicyEffect(Enum):
    """Effect of a policy rule."""
    ALLOW = "allow"
    DENY = "deny"


@dataclass
class PolicyRule:
    """A rule within an access policy."""
    effect: PolicyEffect
    actions: List[Action]
    resources: List[ResourceType]
    conditions: Dict[str, Any] = field(default_factory=dict)
    priority: int = 100  # Lower = higher priority

    def to_dict(self) -> Dict[str, Any]:
        return {
            "effect": self.effect.value,
            "actions": [a.value for a in self.actions],
            "resources": [r.value for r in self.resources],
            "conditions": self.conditions,
            "priority": self.priority,
        }

    def matches(
        self,
        resource_type: ResourceType,
        action: Action,
        context: Dict[str, Any] = None,
    ) -> bool:
        """Check if rule matches the request."""
        # Check resource
        if ResourceType.SYSTEM not in self.resources:
            if resource_type not in self.resources:
                return False

        # Check action
        if Action.ALL not in self.actions:
            if action not in self.actions:
                return False

        # Check conditions
        if self.conditions and context:
            return self._evaluate_conditions(context)

        return True

    def _evaluate_conditions(self, context: Dict[str, Any]) -> bool:
        """Evaluate condition expressions."""
        for key, expected in self.conditions.items():
            actual = context.get(key)

            if isinstance(expected, dict):
                # Complex conditions
                if "eq" in expected and actual != expected["eq"]:
                    return False
                if "ne" in expected and actual == expected["ne"]:
                    return False
                if "in" in expected and actual not in expected["in"]:
                    return False
                if "contains" in expected:
                    if not isinstance(actual, (list, set)):
                        return False
                    if expected["contains"] not in actual:
                        return False
            else:
                # Simple equality
                if actual != expected:
                    return False

        return True


@dataclass
class AccessPolicy:
    """An access policy with multiple rules."""
    id: str
    name: str
    description: Optional[str] = None
    rules: List[PolicyRule] = field(default_factory=list)
    is_enabled: bool = True
    tenant_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "rules": [r.to_dict() for r in self.rules],
            "is_enabled": self.is_enabled,
            "tenant_id": self.tenant_id,
            "created_at": self.created_at.isoformat(),
        }

    def evaluate(
        self,
        resource_type: ResourceType,
        action: Action,
        context: Dict[str, Any] = None,
    ) -> Optional[PolicyEffect]:
        """
        Evaluate policy for a request.

        Returns:
            PolicyEffect if a matching rule found, None otherwise
        """
        if not self.is_enabled:
            return None

        # Sort rules by priority
        sorted_rules = sorted(self.rules, key=lambda r: r.priority)

        for rule in sorted_rules:
            if rule.matches(resource_type, action, context):
                return rule.effect

        return None


# Predefined system permissions
SYSTEM_PERMISSIONS = [
    # Workflow permissions
    Permission("wf:create", "Create Workflow", ResourceType.WORKFLOW, Action.CREATE),
    Permission("wf:read", "Read Workflow", ResourceType.WORKFLOW, Action.READ),
    Permission("wf:update", "Update Workflow", ResourceType.WORKFLOW, Action.UPDATE),
    Permission("wf:delete", "Delete Workflow", ResourceType.WORKFLOW, Action.DELETE),
    Permission("wf:execute", "Execute Workflow", ResourceType.WORKFLOW, Action.EXECUTE),

    # Execution permissions
    Permission("exec:read", "Read Execution", ResourceType.EXECUTION, Action.READ),
    Permission("exec:manage", "Manage Execution", ResourceType.EXECUTION, Action.MANAGE),

    # Agent permissions
    Permission("agent:read", "Read Agent", ResourceType.AGENT, Action.READ),
    Permission("agent:manage", "Manage Agent", ResourceType.AGENT, Action.MANAGE),

    # Secret permissions
    Permission("secret:read", "Read Secret", ResourceType.SECRET, Action.READ),
    Permission("secret:manage", "Manage Secret", ResourceType.SECRET, Action.MANAGE),

    # User management
    Permission("user:read", "Read Users", ResourceType.USER, Action.READ),
    Permission("user:manage", "Manage Users", ResourceType.USER, Action.MANAGE),

    # Tenant management
    Permission("tenant:admin", "Tenant Admin", ResourceType.TENANT, Action.ADMIN),

    # System admin
    Permission("system:admin", "System Admin", ResourceType.SYSTEM, Action.ADMIN),
]

# Predefined system roles
SYSTEM_ROLES = [
    Role(
        id="viewer",
        name="Viewer",
        description="Read-only access to resources",
        permissions=[p for p in SYSTEM_PERMISSIONS if p.action == Action.READ],
        is_system=True,
    ),
    Role(
        id="operator",
        name="Operator",
        description="Can execute workflows and manage executions",
        permissions=[
            p for p in SYSTEM_PERMISSIONS
            if p.action in [Action.READ, Action.EXECUTE, Action.MANAGE]
            and p.resource_type in [ResourceType.WORKFLOW, ResourceType.EXECUTION, ResourceType.AGENT]
        ],
        is_system=True,
    ),
    Role(
        id="developer",
        name="Developer",
        description="Can create and manage workflows",
        permissions=[
            p for p in SYSTEM_PERMISSIONS
            if p.resource_type in [
                ResourceType.WORKFLOW, ResourceType.EXECUTION,
                ResourceType.AGENT, ResourceType.TEMPLATE,
            ]
        ],
        parent_roles=["operator"],
        is_system=True,
    ),
    Role(
        id="admin",
        name="Administrator",
        description="Full access to tenant resources",
        permissions=[
            p for p in SYSTEM_PERMISSIONS
            if p.resource_type != ResourceType.SYSTEM
        ],
        parent_roles=["developer"],
        is_system=True,
    ),
    Role(
        id="superadmin",
        name="Super Administrator",
        description="Full system access",
        permissions=SYSTEM_PERMISSIONS,
        parent_roles=["admin"],
        is_system=True,
    ),
]
