"""
Tests for Authentication & Authorization (Phase 7.2)

TDD RED Phase: Writing tests before implementation.
These tests define the expected behavior of the auth system.
"""

import pytest
from datetime import datetime, timedelta


# =============================================================================
# TEST: API Key Management
# =============================================================================

class TestAPIKeyManagement:
    """Tests for API key creation and management."""

    def test_create_api_key(self):
        """Should create a new API key."""
        from auth import APIKeyManager

        manager = APIKeyManager()
        key = manager.create_key(name="test-key", owner="user1")

        assert key is not None
        assert len(key.key) >= 32
        assert key.name == "test-key"
        assert key.owner == "user1"

    def test_api_key_is_unique(self):
        """Each API key should be unique."""
        from auth import APIKeyManager

        manager = APIKeyManager()
        key1 = manager.create_key(name="key1", owner="user")
        key2 = manager.create_key(name="key2", owner="user")

        assert key1.key != key2.key

    def test_validate_api_key(self):
        """Should validate a valid API key."""
        from auth import APIKeyManager

        manager = APIKeyManager()
        key = manager.create_key(name="valid-key", owner="user")

        is_valid = manager.validate_key(key.key)
        assert is_valid is True

    def test_reject_invalid_api_key(self):
        """Should reject an invalid API key."""
        from auth import APIKeyManager

        manager = APIKeyManager()

        is_valid = manager.validate_key("invalid-key-12345")
        assert is_valid is False

    def test_revoke_api_key(self):
        """Should revoke an API key."""
        from auth import APIKeyManager

        manager = APIKeyManager()
        key = manager.create_key(name="to-revoke", owner="user")

        manager.revoke_key(key.key)

        is_valid = manager.validate_key(key.key)
        assert is_valid is False

    def test_list_api_keys(self):
        """Should list all API keys for an owner."""
        from auth import APIKeyManager

        manager = APIKeyManager()
        manager.create_key(name="key1", owner="user1")
        manager.create_key(name="key2", owner="user1")
        manager.create_key(name="key3", owner="user2")

        user1_keys = manager.list_keys(owner="user1")
        assert len(user1_keys) == 2

    def test_api_key_expiration(self):
        """Should support API key expiration."""
        from auth import APIKeyManager

        manager = APIKeyManager()
        key = manager.create_key(
            name="expiring-key",
            owner="user",
            expires_in=timedelta(hours=-1)  # Already expired
        )

        is_valid = manager.validate_key(key.key)
        assert is_valid is False


# =============================================================================
# TEST: Role-Based Access Control
# =============================================================================

class TestRBAC:
    """Tests for role-based access control."""

    def test_create_role(self):
        """Should create a role with permissions."""
        from auth import RBACManager, Permission

        rbac = RBACManager()
        role = rbac.create_role(
            name="admin",
            permissions=[Permission.READ, Permission.WRITE, Permission.EXECUTE, Permission.ADMIN]
        )

        assert role.name == "admin"
        assert Permission.ADMIN in role.permissions

    def test_assign_role_to_key(self):
        """Should assign role to API key."""
        from auth import APIKeyManager, RBACManager, Permission

        key_manager = APIKeyManager()
        rbac = RBACManager()

        key = key_manager.create_key(name="admin-key", owner="admin")
        rbac.create_role("admin", [Permission.READ, Permission.WRITE, Permission.ADMIN])
        rbac.assign_role(key.key, "admin")

        roles = rbac.get_roles(key.key)
        assert "admin" in roles

    def test_check_permission(self):
        """Should check if key has permission."""
        from auth import APIKeyManager, RBACManager, Permission

        key_manager = APIKeyManager()
        rbac = RBACManager()

        key = key_manager.create_key(name="reader-key", owner="user")
        rbac.create_role("reader", [Permission.READ])
        rbac.assign_role(key.key, "reader")

        has_read = rbac.has_permission(key.key, Permission.READ)
        has_write = rbac.has_permission(key.key, Permission.WRITE)

        assert has_read is True
        assert has_write is False

    def test_default_roles(self):
        """Should have default roles defined."""
        from auth import RBACManager

        rbac = RBACManager()
        rbac.load_default_roles()

        roles = rbac.list_roles()
        assert "admin" in roles
        assert "operator" in roles
        assert "viewer" in roles


# =============================================================================
# TEST: Agent Permissions
# =============================================================================

class TestAgentPermissions:
    """Tests for agent-level permissions."""

    def test_restrict_agent_access(self):
        """Should restrict access to specific agents."""
        from auth import APIKeyManager, RBACManager, AgentPermissions

        key_manager = APIKeyManager()
        rbac = RBACManager()
        agent_perms = AgentPermissions(rbac)

        key = key_manager.create_key(name="limited-key", owner="user")
        agent_perms.allow_agents(key.key, ["dev-coder", "max-ba"])

        can_use_dev = agent_perms.can_use_agent(key.key, "dev-coder")
        can_use_sage = agent_perms.can_use_agent(key.key, "sage-python-security")

        assert can_use_dev is True
        assert can_use_sage is False

    def test_allow_all_agents(self):
        """Should support allowing all agents."""
        from auth import APIKeyManager, RBACManager, AgentPermissions

        key_manager = APIKeyManager()
        rbac = RBACManager()
        agent_perms = AgentPermissions(rbac)

        key = key_manager.create_key(name="full-access", owner="admin")
        agent_perms.allow_all_agents(key.key)

        can_use_any = agent_perms.can_use_agent(key.key, "any-agent")
        assert can_use_any is True


# =============================================================================
# TEST: Workflow Permissions
# =============================================================================

class TestWorkflowPermissions:
    """Tests for workflow execution permissions."""

    def test_restrict_workflow_execution(self):
        """Should restrict workflow execution."""
        from auth import APIKeyManager, RBACManager, WorkflowPermissions

        key_manager = APIKeyManager()
        rbac = RBACManager()
        wf_perms = WorkflowPermissions(rbac)

        key = key_manager.create_key(name="limited", owner="user")
        wf_perms.allow_workflows(key.key, ["security-audit"])

        can_run_security = wf_perms.can_execute(key.key, "security-audit")
        can_run_deploy = wf_perms.can_execute(key.key, "deploy")

        assert can_run_security is True
        assert can_run_deploy is False

    def test_workflow_owner_can_execute(self):
        """Workflow owner should be able to execute."""
        from auth import APIKeyManager, RBACManager, WorkflowPermissions

        key_manager = APIKeyManager()
        rbac = RBACManager()
        wf_perms = WorkflowPermissions(rbac)

        key = key_manager.create_key(name="owner-key", owner="user1")
        wf_perms.set_workflow_owner("my-workflow", "user1")

        can_run = wf_perms.can_execute(key.key, "my-workflow")
        assert can_run is True


# =============================================================================
# TEST: FastAPI Integration
# =============================================================================

class TestFastAPIIntegration:
    """Tests for FastAPI auth integration."""

    def test_auth_middleware_rejects_no_key(self):
        """Should reject requests without API key."""
        from auth import create_auth_app
        from fastapi.testclient import TestClient

        app = create_auth_app()
        client = TestClient(app)

        response = client.get("/api/protected")

        assert response.status_code == 401

    def test_auth_middleware_accepts_valid_key(self):
        """Should accept requests with valid API key."""
        from auth import create_auth_app, get_auth_state
        from fastapi.testclient import TestClient

        app = create_auth_app()
        state = get_auth_state()

        # Create a key
        key = state.key_manager.create_key(name="test", owner="tester")

        client = TestClient(app)
        response = client.get(
            "/api/protected",
            headers={"X-API-Key": key.key}
        )

        assert response.status_code == 200

    def test_auth_header_alternatives(self):
        """Should support Authorization Bearer header."""
        from auth import create_auth_app, get_auth_state
        from fastapi.testclient import TestClient

        app = create_auth_app()
        state = get_auth_state()

        key = state.key_manager.create_key(name="bearer-test", owner="tester")

        client = TestClient(app)
        response = client.get(
            "/api/protected",
            headers={"Authorization": f"Bearer {key.key}"}
        )

        assert response.status_code == 200


# =============================================================================
# TEST: Auth Persistence
# =============================================================================

class TestAuthPersistence:
    """Tests for auth data persistence."""

    def test_persist_api_keys(self):
        """Should persist API keys to database."""
        from auth import APIKeyManager
        from persistence import Database

        db = Database("sqlite:///:memory:")
        db.initialize_schema()

        manager = APIKeyManager(db=db)
        key = manager.create_key(name="persisted", owner="user")

        # Create new manager with same DB
        manager2 = APIKeyManager(db=db)
        is_valid = manager2.validate_key(key.key)

        assert is_valid is True

        db.close()

    def test_persist_roles(self):
        """Should persist roles to database."""
        from auth import RBACManager, Permission
        from persistence import Database

        db = Database("sqlite:///:memory:")
        db.initialize_schema()

        rbac = RBACManager(db=db)
        rbac.create_role("custom", [Permission.READ, Permission.WRITE])

        # Create new manager with same DB
        rbac2 = RBACManager(db=db)
        roles = rbac2.list_roles()

        assert "custom" in roles

        db.close()
