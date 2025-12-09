"""
Tests for Agent Registry & Discovery (Phase 5.1)

TDD RED Phase: Writing tests before implementation.
These tests define the expected behavior of the AgentRegistry system.
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
import time


# =============================================================================
# TEST: AgentInfo Data Class
# =============================================================================

class TestAgentInfo:
    """Tests for the AgentInfo data class."""

    def test_agent_info_creation(self):
        """AgentInfo should store agent metadata."""
        from agent_registry import AgentInfo, AgentStatus

        info = AgentInfo(
            agent_id="betty-pm",
            name="Betty",
            role="Project Manager",
            capabilities=["coordination", "planning", "tracking"],
            status=AgentStatus.AVAILABLE,
        )

        assert info.agent_id == "betty-pm"
        assert info.name == "Betty"
        assert info.role == "Project Manager"
        assert "coordination" in info.capabilities
        assert info.status == AgentStatus.AVAILABLE

    def test_agent_info_default_status(self):
        """AgentInfo should default to UNKNOWN status."""
        from agent_registry import AgentInfo, AgentStatus

        info = AgentInfo(
            agent_id="test-agent",
            name="Test",
            role="Tester",
            capabilities=[],
        )

        assert info.status == AgentStatus.UNKNOWN

    def test_agent_info_last_heartbeat(self):
        """AgentInfo should track last heartbeat time."""
        from agent_registry import AgentInfo

        info = AgentInfo(
            agent_id="test-agent",
            name="Test",
            role="Tester",
            capabilities=[],
        )

        assert info.last_heartbeat is None

        now = datetime.now()
        info.last_heartbeat = now
        assert info.last_heartbeat == now


# =============================================================================
# TEST: AgentRegistry Core
# =============================================================================

class TestAgentRegistryCore:
    """Tests for core AgentRegistry functionality."""

    def test_registry_creation(self):
        """AgentRegistry should initialize empty."""
        from agent_registry import AgentRegistry

        registry = AgentRegistry()
        assert registry.count() == 0

    def test_register_agent(self):
        """Should register a new agent."""
        from agent_registry import AgentRegistry, AgentInfo, AgentStatus

        registry = AgentRegistry()
        info = AgentInfo(
            agent_id="betty-pm",
            name="Betty",
            role="Project Manager",
            capabilities=["coordination", "planning"],
        )

        result = registry.register(info)

        assert result is True
        assert registry.count() == 1
        assert registry.get("betty-pm") is not None

    def test_register_duplicate_agent(self):
        """Should not register duplicate agent IDs."""
        from agent_registry import AgentRegistry, AgentInfo

        registry = AgentRegistry()
        info = AgentInfo(
            agent_id="betty-pm",
            name="Betty",
            role="Project Manager",
            capabilities=[],
        )

        registry.register(info)
        result = registry.register(info)

        assert result is False
        assert registry.count() == 1

    def test_unregister_agent(self):
        """Should unregister an agent."""
        from agent_registry import AgentRegistry, AgentInfo

        registry = AgentRegistry()
        info = AgentInfo(
            agent_id="betty-pm",
            name="Betty",
            role="Project Manager",
            capabilities=[],
        )

        registry.register(info)
        result = registry.unregister("betty-pm")

        assert result is True
        assert registry.count() == 0
        assert registry.get("betty-pm") is None

    def test_unregister_nonexistent_agent(self):
        """Should return False when unregistering nonexistent agent."""
        from agent_registry import AgentRegistry

        registry = AgentRegistry()
        result = registry.unregister("nonexistent")

        assert result is False

    def test_get_agent(self):
        """Should retrieve agent by ID."""
        from agent_registry import AgentRegistry, AgentInfo

        registry = AgentRegistry()
        info = AgentInfo(
            agent_id="max-ba",
            name="Max",
            role="Business Analyst",
            capabilities=["analysis", "frameworks"],
        )

        registry.register(info)
        retrieved = registry.get("max-ba")

        assert retrieved is not None
        assert retrieved.name == "Max"
        assert retrieved.role == "Business Analyst"

    def test_get_nonexistent_agent(self):
        """Should return None for nonexistent agent."""
        from agent_registry import AgentRegistry

        registry = AgentRegistry()
        result = registry.get("nonexistent")

        assert result is None

    def test_list_all_agents(self):
        """Should list all registered agents."""
        from agent_registry import AgentRegistry, AgentInfo

        registry = AgentRegistry()
        registry.register(AgentInfo("agent-1", "One", "Role1", []))
        registry.register(AgentInfo("agent-2", "Two", "Role2", []))
        registry.register(AgentInfo("agent-3", "Three", "Role3", []))

        agents = registry.list_all()

        assert len(agents) == 3
        agent_ids = [a.agent_id for a in agents]
        assert "agent-1" in agent_ids
        assert "agent-2" in agent_ids
        assert "agent-3" in agent_ids


# =============================================================================
# TEST: Health Checking & Heartbeat
# =============================================================================

class TestHealthChecking:
    """Tests for agent health checking and heartbeat monitoring."""

    def test_update_heartbeat(self):
        """Should update agent's last heartbeat time."""
        from agent_registry import AgentRegistry, AgentInfo, AgentStatus

        registry = AgentRegistry()
        registry.register(AgentInfo("agent-1", "One", "Role", []))

        before = datetime.now()
        registry.heartbeat("agent-1")
        after = datetime.now()

        agent = registry.get("agent-1")
        assert agent.last_heartbeat is not None
        assert before <= agent.last_heartbeat <= after
        assert agent.status == AgentStatus.AVAILABLE

    def test_heartbeat_nonexistent_agent(self):
        """Should return False for heartbeat from unknown agent."""
        from agent_registry import AgentRegistry

        registry = AgentRegistry()
        result = registry.heartbeat("nonexistent")

        assert result is False

    def test_check_agent_health_healthy(self):
        """Should report healthy agent as AVAILABLE."""
        from agent_registry import AgentRegistry, AgentInfo, AgentStatus

        registry = AgentRegistry(heartbeat_timeout=60)
        registry.register(AgentInfo("agent-1", "One", "Role", []))
        registry.heartbeat("agent-1")

        health = registry.check_health("agent-1")

        assert health == AgentStatus.AVAILABLE

    def test_check_agent_health_stale(self):
        """Should report stale agent as UNAVAILABLE."""
        from agent_registry import AgentRegistry, AgentInfo, AgentStatus

        registry = AgentRegistry(heartbeat_timeout=1)  # 1 second timeout
        registry.register(AgentInfo("agent-1", "One", "Role", []))
        registry.heartbeat("agent-1")

        # Wait for timeout
        time.sleep(1.5)

        health = registry.check_health("agent-1")

        assert health == AgentStatus.UNAVAILABLE

    def test_check_agent_health_no_heartbeat(self):
        """Should report agent with no heartbeat as UNKNOWN."""
        from agent_registry import AgentRegistry, AgentInfo, AgentStatus

        registry = AgentRegistry()
        registry.register(AgentInfo("agent-1", "One", "Role", []))

        health = registry.check_health("agent-1")

        assert health == AgentStatus.UNKNOWN

    def test_get_healthy_agents(self):
        """Should return only healthy agents."""
        from agent_registry import AgentRegistry, AgentInfo, AgentStatus

        registry = AgentRegistry(heartbeat_timeout=60)

        registry.register(AgentInfo("healthy-1", "H1", "Role", []))
        registry.register(AgentInfo("healthy-2", "H2", "Role", []))
        registry.register(AgentInfo("no-heartbeat", "NH", "Role", []))

        registry.heartbeat("healthy-1")
        registry.heartbeat("healthy-2")
        # no-heartbeat agent doesn't send heartbeat

        healthy = registry.get_healthy_agents()

        assert len(healthy) == 2
        ids = [a.agent_id for a in healthy]
        assert "healthy-1" in ids
        assert "healthy-2" in ids
        assert "no-heartbeat" not in ids


# =============================================================================
# TEST: Capability Discovery
# =============================================================================

class TestCapabilityDiscovery:
    """Tests for agent capability discovery."""

    def test_get_agent_capabilities(self):
        """Should return agent's capabilities."""
        from agent_registry import AgentRegistry, AgentInfo

        registry = AgentRegistry()
        registry.register(AgentInfo(
            "max-ba", "Max", "Business Analyst",
            ["analysis", "frameworks", "market_sizing"]
        ))

        caps = registry.get_capabilities("max-ba")

        assert "analysis" in caps
        assert "frameworks" in caps
        assert "market_sizing" in caps

    def test_get_capabilities_nonexistent(self):
        """Should return empty list for nonexistent agent."""
        from agent_registry import AgentRegistry

        registry = AgentRegistry()
        caps = registry.get_capabilities("nonexistent")

        assert caps == []

    def test_find_agents_by_capability(self):
        """Should find agents with a specific capability."""
        from agent_registry import AgentRegistry, AgentInfo

        registry = AgentRegistry()
        registry.register(AgentInfo("agent-1", "One", "Role", ["coding", "testing"]))
        registry.register(AgentInfo("agent-2", "Two", "Role", ["coding", "review"]))
        registry.register(AgentInfo("agent-3", "Three", "Role", ["planning"]))

        coders = registry.find_by_capability("coding")

        assert len(coders) == 2
        ids = [a.agent_id for a in coders]
        assert "agent-1" in ids
        assert "agent-2" in ids
        assert "agent-3" not in ids

    def test_find_agents_by_multiple_capabilities(self):
        """Should find agents with all specified capabilities."""
        from agent_registry import AgentRegistry, AgentInfo

        registry = AgentRegistry()
        registry.register(AgentInfo("agent-1", "One", "Role", ["coding", "testing", "review"]))
        registry.register(AgentInfo("agent-2", "Two", "Role", ["coding", "testing"]))
        registry.register(AgentInfo("agent-3", "Three", "Role", ["coding"]))

        # Find agents with BOTH coding AND testing
        matches = registry.find_by_capabilities(["coding", "testing"])

        assert len(matches) == 2
        ids = [a.agent_id for a in matches]
        assert "agent-1" in ids
        assert "agent-2" in ids
        assert "agent-3" not in ids

    def test_get_all_capabilities(self):
        """Should return set of all unique capabilities."""
        from agent_registry import AgentRegistry, AgentInfo

        registry = AgentRegistry()
        registry.register(AgentInfo("agent-1", "One", "Role", ["a", "b"]))
        registry.register(AgentInfo("agent-2", "Two", "Role", ["b", "c"]))
        registry.register(AgentInfo("agent-3", "Three", "Role", ["c", "d"]))

        all_caps = registry.get_all_capabilities()

        assert all_caps == {"a", "b", "c", "d"}


# =============================================================================
# TEST: Agent Lookup by Specialty/Role
# =============================================================================

class TestAgentLookup:
    """Tests for agent lookup by specialty and role."""

    def test_find_by_role(self):
        """Should find agents by role."""
        from agent_registry import AgentRegistry, AgentInfo

        registry = AgentRegistry()
        registry.register(AgentInfo("vera-sec", "Vera", "Security", ["scanning"]))
        registry.register(AgentInfo("sage-sec", "Sage", "Security", ["python_security"]))
        registry.register(AgentInfo("betty-pm", "Betty", "Project Manager", ["planning"]))

        security_agents = registry.find_by_role("Security")

        assert len(security_agents) == 2
        ids = [a.agent_id for a in security_agents]
        assert "vera-sec" in ids
        assert "sage-sec" in ids

    def test_find_by_role_case_insensitive(self):
        """Should find agents by role case-insensitively."""
        from agent_registry import AgentRegistry, AgentInfo

        registry = AgentRegistry()
        registry.register(AgentInfo("agent-1", "One", "Security", []))

        agents = registry.find_by_role("security")

        assert len(agents) == 1
        assert agents[0].agent_id == "agent-1"

    def test_find_best_agent_for_task(self):
        """Should find the best available agent for a task."""
        from agent_registry import AgentRegistry, AgentInfo

        registry = AgentRegistry(heartbeat_timeout=60)

        # Register agents with different capabilities
        registry.register(AgentInfo("dev-1", "Dev1", "Coder", ["python", "testing"]))
        registry.register(AgentInfo("dev-2", "Dev2", "Coder", ["python", "testing", "tdd"]))
        registry.register(AgentInfo("pm", "Betty", "PM", ["planning"]))

        # Only dev-2 has heartbeat (is available)
        registry.heartbeat("dev-2")

        # Find best agent for python + tdd task
        best = registry.find_best_agent(required_capabilities=["python", "tdd"])

        assert best is not None
        assert best.agent_id == "dev-2"

    def test_find_best_agent_none_available(self):
        """Should return None when no suitable agent available."""
        from agent_registry import AgentRegistry, AgentInfo

        registry = AgentRegistry(heartbeat_timeout=60)
        registry.register(AgentInfo("agent-1", "One", "Role", ["a", "b"]))
        # No heartbeat sent, so agent is not available

        best = registry.find_best_agent(required_capabilities=["a"])

        assert best is None


# =============================================================================
# TEST: Registry with Pre-configured Agents
# =============================================================================

class TestPreConfiguredAgents:
    """Tests for loading pre-configured agent suite."""

    def test_load_default_agents(self):
        """Should load all default AI Suite agents."""
        from agent_registry import AgentRegistry

        registry = AgentRegistry()
        registry.load_default_agents()

        # Should have all 8 agents
        assert registry.count() == 8

        # Verify key agents exist
        assert registry.get("betty-pm") is not None
        assert registry.get("max-ba") is not None
        assert registry.get("gideon-git") is not None
        assert registry.get("vera-mcp-security") is not None
        assert registry.get("sage-python-security") is not None
        assert registry.get("stratos-cfn") is not None
        assert registry.get("dev-coder") is not None
        assert registry.get("mercury-nats") is not None

    def test_default_agents_have_capabilities(self):
        """Default agents should have their capabilities defined."""
        from agent_registry import AgentRegistry

        registry = AgentRegistry()
        registry.load_default_agents()

        betty = registry.get("betty-pm")
        assert "coordination" in betty.capabilities
        assert "planning" in betty.capabilities

        dev = registry.get("dev-coder")
        assert "coding" in dev.capabilities
        assert "tdd" in dev.capabilities


# =============================================================================
# TEST: Registry Events/Callbacks
# =============================================================================

class TestRegistryEvents:
    """Tests for registry event callbacks."""

    def test_on_agent_registered_callback(self):
        """Should call callback when agent is registered."""
        from agent_registry import AgentRegistry, AgentInfo

        registry = AgentRegistry()
        callback = Mock()
        registry.on_agent_registered(callback)

        info = AgentInfo("agent-1", "One", "Role", [])
        registry.register(info)

        callback.assert_called_once_with(info)

    def test_on_agent_unregistered_callback(self):
        """Should call callback when agent is unregistered."""
        from agent_registry import AgentRegistry, AgentInfo

        registry = AgentRegistry()
        callback = Mock()
        registry.on_agent_unregistered(callback)

        info = AgentInfo("agent-1", "One", "Role", [])
        registry.register(info)
        registry.unregister("agent-1")

        callback.assert_called_once_with("agent-1")

    def test_on_agent_status_changed_callback(self):
        """Should call callback when agent status changes."""
        from agent_registry import AgentRegistry, AgentInfo, AgentStatus

        registry = AgentRegistry(heartbeat_timeout=1)
        callback = Mock()
        registry.on_status_changed(callback)

        info = AgentInfo("agent-1", "One", "Role", [])
        registry.register(info)

        # Status changes from UNKNOWN to AVAILABLE on heartbeat
        registry.heartbeat("agent-1")

        callback.assert_called_with("agent-1", AgentStatus.UNKNOWN, AgentStatus.AVAILABLE)
