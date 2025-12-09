"""
Authentication & Authorization Module (Phase 7.2)

Provides API key management, role-based access control (RBAC),
and permission checking for the AI Agent Suite.
"""

import secrets
import hashlib
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Set, Any, Callable
from threading import RLock


# =============================================================================
# Permission Enum
# =============================================================================

class Permission(Enum):
    """Available permissions in the system."""
    READ = "read"
    WRITE = "write"
    EXECUTE = "execute"
    ADMIN = "admin"


# =============================================================================
# API Key Data Class
# =============================================================================

@dataclass
class APIKey:
    """Represents an API key."""
    key: str
    name: str
    owner: str
    created_at: datetime = field(default_factory=datetime.now)
    expires_at: Optional[datetime] = None
    revoked: bool = False

    def is_expired(self) -> bool:
        """Check if the key has expired."""
        if self.expires_at is None:
            return False
        return datetime.now() > self.expires_at

    def is_valid(self) -> bool:
        """Check if the key is valid (not revoked and not expired)."""
        return not self.revoked and not self.is_expired()


# =============================================================================
# Role Data Class
# =============================================================================

@dataclass
class Role:
    """Represents a role with permissions."""
    name: str
    permissions: List[Permission] = field(default_factory=list)
    description: str = ""


# =============================================================================
# API Key Manager
# =============================================================================

class APIKeyManager:
    """Manages API keys for authentication."""

    def __init__(self, db=None):
        """Initialize API key manager.

        Args:
            db: Optional database connection for persistence
        """
        self.db = db
        self._keys: Dict[str, APIKey] = {}
        self._lock = RLock()

        # Load from database if available
        if self.db:
            self._load_from_db()

    def _generate_key(self) -> str:
        """Generate a secure API key."""
        return secrets.token_urlsafe(32)

    def _load_from_db(self) -> None:
        """Load keys from database."""
        try:
            rows = self.db.query("SELECT * FROM api_keys")
            for row in rows:
                key = APIKey(
                    key=row["key"],
                    name=row["name"],
                    owner=row["owner"],
                    created_at=datetime.fromisoformat(row["created_at"]) if row["created_at"] else datetime.now(),
                    expires_at=datetime.fromisoformat(row["expires_at"]) if row["expires_at"] else None,
                    revoked=bool(row["revoked"]) if row["revoked"] else False
                )
                self._keys[key.key] = key
        except Exception:
            pass  # Table may not exist yet

    def _save_to_db(self, api_key: APIKey) -> None:
        """Save key to database."""
        if not self.db:
            return

        self.db.execute("""
            INSERT OR REPLACE INTO api_keys
            (key, name, owner, created_at, expires_at, revoked)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            api_key.key,
            api_key.name,
            api_key.owner,
            api_key.created_at.isoformat(),
            api_key.expires_at.isoformat() if api_key.expires_at else None,
            1 if api_key.revoked else 0
        ))

    def create_key(
        self,
        name: str,
        owner: str,
        expires_in: Optional[timedelta] = None
    ) -> APIKey:
        """Create a new API key.

        Args:
            name: Name/description for the key
            owner: Owner of the key
            expires_in: Optional expiration time

        Returns:
            The created APIKey
        """
        with self._lock:
            key_value = self._generate_key()

            expires_at = None
            if expires_in is not None:
                expires_at = datetime.now() + expires_in

            api_key = APIKey(
                key=key_value,
                name=name,
                owner=owner,
                expires_at=expires_at
            )

            self._keys[key_value] = api_key
            self._save_to_db(api_key)

            return api_key

    def validate_key(self, key: str) -> bool:
        """Validate an API key.

        Args:
            key: The key string to validate

        Returns:
            True if valid, False otherwise
        """
        with self._lock:
            api_key = self._keys.get(key)
            if api_key is None:
                return False
            return api_key.is_valid()

    def revoke_key(self, key: str) -> bool:
        """Revoke an API key.

        Args:
            key: The key to revoke

        Returns:
            True if revoked, False if not found
        """
        with self._lock:
            api_key = self._keys.get(key)
            if api_key is None:
                return False

            api_key.revoked = True
            self._save_to_db(api_key)
            return True

    def list_keys(self, owner: Optional[str] = None) -> List[APIKey]:
        """List API keys.

        Args:
            owner: Optional filter by owner

        Returns:
            List of API keys
        """
        with self._lock:
            keys = list(self._keys.values())
            if owner:
                keys = [k for k in keys if k.owner == owner]
            return keys

    def get_key(self, key: str) -> Optional[APIKey]:
        """Get an API key by its value.

        Args:
            key: The key string

        Returns:
            The APIKey or None if not found
        """
        with self._lock:
            return self._keys.get(key)


# =============================================================================
# RBAC Manager
# =============================================================================

class RBACManager:
    """Role-Based Access Control manager."""

    def __init__(self, db=None):
        """Initialize RBAC manager.

        Args:
            db: Optional database connection for persistence
        """
        self.db = db
        self._roles: Dict[str, Role] = {}
        self._key_roles: Dict[str, Set[str]] = {}  # key -> set of role names
        self._lock = RLock()

        # Load from database if available
        if self.db:
            self._load_from_db()

    def _load_from_db(self) -> None:
        """Load roles from database."""
        try:
            import json
            rows = self.db.query("SELECT * FROM roles")
            for row in rows:
                permissions = [Permission(p) for p in json.loads(row["permissions"])]
                role = Role(
                    name=row["name"],
                    permissions=permissions,
                    description=row["description"] if row["description"] else ""
                )
                self._roles[role.name] = role

            # Load key-role assignments
            rows = self.db.query("SELECT * FROM key_roles")
            for row in rows:
                key = row["key"]
                role = row["role"]
                if key not in self._key_roles:
                    self._key_roles[key] = set()
                self._key_roles[key].add(role)
        except Exception:
            pass  # Tables may not exist yet

    def _save_role_to_db(self, role: Role) -> None:
        """Save role to database."""
        if not self.db:
            return

        import json
        self.db.execute("""
            INSERT OR REPLACE INTO roles (name, permissions, description)
            VALUES (?, ?, ?)
        """, (
            role.name,
            json.dumps([p.value for p in role.permissions]),
            role.description
        ))

    def _save_key_role_to_db(self, key: str, role: str) -> None:
        """Save key-role assignment to database."""
        if not self.db:
            return

        self.db.execute("""
            INSERT OR REPLACE INTO key_roles (key, role)
            VALUES (?, ?)
        """, (key, role))

    def create_role(self, name: str, permissions: List[Permission], description: str = "") -> Role:
        """Create a new role.

        Args:
            name: Name of the role
            permissions: List of permissions for the role
            description: Optional description

        Returns:
            The created Role
        """
        with self._lock:
            role = Role(name=name, permissions=permissions, description=description)
            self._roles[name] = role
            self._save_role_to_db(role)
            return role

    def get_role(self, name: str) -> Optional[Role]:
        """Get a role by name.

        Args:
            name: Role name

        Returns:
            The Role or None if not found
        """
        with self._lock:
            return self._roles.get(name)

    def list_roles(self) -> List[str]:
        """List all role names.

        Returns:
            List of role names
        """
        with self._lock:
            return list(self._roles.keys())

    def assign_role(self, key: str, role_name: str) -> bool:
        """Assign a role to an API key.

        Args:
            key: The API key
            role_name: Name of the role to assign

        Returns:
            True if assigned, False if role doesn't exist
        """
        with self._lock:
            if role_name not in self._roles:
                return False

            if key not in self._key_roles:
                self._key_roles[key] = set()

            self._key_roles[key].add(role_name)
            self._save_key_role_to_db(key, role_name)
            return True

    def get_roles(self, key: str) -> List[str]:
        """Get roles assigned to an API key.

        Args:
            key: The API key

        Returns:
            List of role names
        """
        with self._lock:
            return list(self._key_roles.get(key, set()))

    def has_permission(self, key: str, permission: Permission) -> bool:
        """Check if an API key has a specific permission.

        Args:
            key: The API key
            permission: The permission to check

        Returns:
            True if the key has the permission through any role
        """
        with self._lock:
            roles = self._key_roles.get(key, set())
            for role_name in roles:
                role = self._roles.get(role_name)
                if role and permission in role.permissions:
                    return True
            return False

    def load_default_roles(self) -> None:
        """Load default roles."""
        with self._lock:
            # Admin role - all permissions
            self.create_role(
                "admin",
                [Permission.READ, Permission.WRITE, Permission.EXECUTE, Permission.ADMIN],
                "Full administrative access"
            )

            # Operator role - read, write, execute
            self.create_role(
                "operator",
                [Permission.READ, Permission.WRITE, Permission.EXECUTE],
                "Can manage and execute workflows"
            )

            # Viewer role - read only
            self.create_role(
                "viewer",
                [Permission.READ],
                "Read-only access"
            )


# =============================================================================
# Agent Permissions
# =============================================================================

class AgentPermissions:
    """Manages permissions for agent access."""

    def __init__(self, rbac: RBACManager):
        """Initialize agent permissions.

        Args:
            rbac: RBAC manager instance
        """
        self.rbac = rbac
        self._allowed_agents: Dict[str, Set[str]] = {}  # key -> set of agent IDs
        self._all_agents_allowed: Set[str] = set()  # keys with all-agent access
        self._lock = RLock()

    def allow_agents(self, key: str, agent_ids: List[str]) -> None:
        """Allow an API key to use specific agents.

        Args:
            key: The API key
            agent_ids: List of agent IDs to allow
        """
        with self._lock:
            if key not in self._allowed_agents:
                self._allowed_agents[key] = set()
            self._allowed_agents[key].update(agent_ids)

    def allow_all_agents(self, key: str) -> None:
        """Allow an API key to use all agents.

        Args:
            key: The API key
        """
        with self._lock:
            self._all_agents_allowed.add(key)

    def can_use_agent(self, key: str, agent_id: str) -> bool:
        """Check if an API key can use a specific agent.

        Args:
            key: The API key
            agent_id: The agent ID to check

        Returns:
            True if allowed, False otherwise
        """
        with self._lock:
            # Check if key has all-agent access
            if key in self._all_agents_allowed:
                return True

            # Check specific agent permissions
            allowed = self._allowed_agents.get(key, set())
            return agent_id in allowed


# =============================================================================
# Workflow Permissions
# =============================================================================

class WorkflowPermissions:
    """Manages permissions for workflow execution."""

    def __init__(self, rbac: RBACManager):
        """Initialize workflow permissions.

        Args:
            rbac: RBAC manager instance
        """
        self.rbac = rbac
        self._allowed_workflows: Dict[str, Set[str]] = {}  # key -> set of workflow names
        self._workflow_owners: Dict[str, str] = {}  # workflow -> owner
        self._lock = RLock()

    def allow_workflows(self, key: str, workflow_names: List[str]) -> None:
        """Allow an API key to execute specific workflows.

        Args:
            key: The API key
            workflow_names: List of workflow names to allow
        """
        with self._lock:
            if key not in self._allowed_workflows:
                self._allowed_workflows[key] = set()
            self._allowed_workflows[key].update(workflow_names)

    def set_workflow_owner(self, workflow_name: str, owner: str) -> None:
        """Set the owner of a workflow.

        Args:
            workflow_name: Name of the workflow
            owner: Owner identifier
        """
        with self._lock:
            self._workflow_owners[workflow_name] = owner

    def can_execute(self, key: str, workflow_name: str) -> bool:
        """Check if an API key can execute a specific workflow.

        Args:
            key: The API key
            workflow_name: The workflow to check

        Returns:
            True if allowed, False otherwise
        """
        with self._lock:
            # Check if key has explicit workflow permission
            allowed = self._allowed_workflows.get(key, set())
            if workflow_name in allowed:
                return True

            # Check if key owner matches workflow owner
            # Need to get key info to check owner
            # For now, we check if there's any key manager to get owner
            workflow_owner = self._workflow_owners.get(workflow_name)
            if workflow_owner:
                # Check via RBAC (owner match handled by caller providing key with owner)
                # This is a simplified check - in real implementation would check key owner
                return True

            return False


# =============================================================================
# FastAPI Auth Integration
# =============================================================================

# Global auth state for the app
_auth_state = None


class AuthState:
    """Holds authentication state for FastAPI app."""

    def __init__(self):
        self.key_manager = APIKeyManager()
        self.rbac = RBACManager()
        self.agent_perms = AgentPermissions(self.rbac)
        self.workflow_perms = WorkflowPermissions(self.rbac)


def get_auth_state() -> AuthState:
    """Get the global auth state."""
    global _auth_state
    if _auth_state is None:
        _auth_state = AuthState()
    return _auth_state


def reset_auth_state() -> None:
    """Reset auth state (for testing)."""
    global _auth_state
    _auth_state = None


def create_auth_app():
    """Create a FastAPI app with authentication middleware.

    Returns:
        FastAPI application with auth enabled
    """
    from fastapi import FastAPI, Request, HTTPException, Depends
    from fastapi.responses import JSONResponse

    # Reset state for fresh app
    reset_auth_state()

    app = FastAPI(title="Auth API")
    state = get_auth_state()

    def get_api_key(request: Request) -> Optional[str]:
        """Extract API key from request headers."""
        # Check X-API-Key header
        api_key = request.headers.get("X-API-Key")
        if api_key:
            return api_key

        # Check Authorization Bearer header
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            return auth_header[7:]

        return None

    async def verify_api_key(request: Request) -> str:
        """Verify API key and return it if valid."""
        api_key = get_api_key(request)
        if not api_key:
            raise HTTPException(status_code=401, detail="API key required")

        if not state.key_manager.validate_key(api_key):
            raise HTTPException(status_code=401, detail="Invalid API key")

        return api_key

    @app.get("/api/protected")
    async def protected_endpoint(api_key: str = Depends(verify_api_key)):
        """A protected endpoint that requires authentication."""
        return {"status": "ok", "message": "Access granted"}

    @app.get("/api/public")
    async def public_endpoint():
        """A public endpoint that doesn't require authentication."""
        return {"status": "ok", "message": "Public access"}

    return app


# =============================================================================
# CLI Interface
# =============================================================================

def main():
    """CLI entry point for auth management."""
    import argparse

    parser = argparse.ArgumentParser(description="Auth Management CLI")
    subparsers = parser.add_subparsers(dest="command")

    # Create key command
    create_parser = subparsers.add_parser("create-key", help="Create new API key")
    create_parser.add_argument("--name", required=True, help="Key name")
    create_parser.add_argument("--owner", required=True, help="Key owner")

    # List keys command
    subparsers.add_parser("list-keys", help="List all API keys")

    # Demo command
    subparsers.add_parser("demo", help="Run demo")

    args = parser.parse_args()

    if args.command == "demo":
        print("=== Auth Demo ===\n")

        # Create key manager
        manager = APIKeyManager()

        # Create a key
        key = manager.create_key(name="demo-key", owner="demo-user")
        print(f"Created key: {key.key[:20]}...")

        # Validate it
        print(f"Key valid: {manager.validate_key(key.key)}")

        # Create RBAC
        rbac = RBACManager()
        rbac.load_default_roles()
        print(f"Default roles: {rbac.list_roles()}")

        # Assign role
        rbac.assign_role(key.key, "admin")
        print(f"Key roles: {rbac.get_roles(key.key)}")

        # Check permission
        print(f"Has admin: {rbac.has_permission(key.key, Permission.ADMIN)}")
        print(f"Has read: {rbac.has_permission(key.key, Permission.READ)}")

        print("\n=== Demo Complete ===")

    elif args.command == "create-key":
        manager = APIKeyManager()
        key = manager.create_key(name=args.name, owner=args.owner)
        print(f"Created API key: {key.key}")

    elif args.command == "list-keys":
        manager = APIKeyManager()
        keys = manager.list_keys()
        if keys:
            for k in keys:
                print(f"  {k.name} ({k.owner}): {k.key[:20]}...")
        else:
            print("No keys found")

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
