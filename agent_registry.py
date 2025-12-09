#!/usr/bin/env python3
"""
Agent Registry & Discovery - Phase 5.1

Provides centralized registration, discovery, and health monitoring for all agents
in the AI Agent Suite.

Features:
- Agent registration and lifecycle management
- Health checking via heartbeat monitoring
- Capability discovery and lookup
- Event callbacks for status changes

Usage:
    from agent_registry import AgentRegistry, AgentInfo, AgentStatus

    # Create registry
    registry = AgentRegistry()

    # Load default agents
    registry.load_default_agents()

    # Find agent by capability
    coders = registry.find_by_capability("coding")

    # Check health
    registry.heartbeat("dev-coder")
    status = registry.check_health("dev-coder")
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, List, Set, Dict, Callable, Any
import threading


# =============================================================================
# ENUMS
# =============================================================================

class AgentStatus(Enum):
    """Status of an agent in the registry."""
    UNKNOWN = "unknown"           # No heartbeat received yet
    AVAILABLE = "available"       # Healthy and ready for work
    BUSY = "busy"                 # Currently processing a task
    UNAVAILABLE = "unavailable"   # Failed health check
    OFFLINE = "offline"           # Explicitly taken offline


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class AgentInfo:
    """Information about a registered agent."""
    agent_id: str
    name: str
    role: str
    capabilities: List[str]
    status: AgentStatus = AgentStatus.UNKNOWN
    last_heartbeat: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Ensure capabilities is a list."""
        if self.capabilities is None:
            self.capabilities = []


# =============================================================================
# DEFAULT AGENT DEFINITIONS
# =============================================================================

DEFAULT_AGENTS = [
    # ==========================================================================
    # LEADERSHIP & COORDINATION
    # ==========================================================================
    AgentInfo(
        agent_id="betty-pm",
        name="Betty",
        role="Project Manager",
        capabilities=["coordination", "planning", "tracking", "dispatch", "roadmap", "delegation", "task_assignment", "workload_balancing"],
        metadata={
            "description": "Methodical, encouraging, loves a good checklist",
            "delegation_style": "situational",
            "delegation_training": {
                "completed": True,
                "modules": [
                    "task_analysis",
                    "agent_capability_matching",
                    "authority_levels",
                    "follow_up_protocols",
                    "feedback_loops",
                ],
                "certification_date": "2024-12-06",
            },
            "delegates_to": ["luna-deputy", "dev-coder", "quinn-qa", "docu-technical-writer", "iris-data"],
        }
    ),
    AgentInfo(
        agent_id="luna-deputy",
        name="Luna",
        role="Deputy Project Manager",
        capabilities=["coordination", "triage", "escalation", "scheduling", "standup"],
        metadata={
            "description": "Betty's right hand - calm under pressure, handles overflow and escalations",
            "reports_to": "betty-pm"
        }
    ),

    # ==========================================================================
    # ANALYSIS & STRATEGY
    # ==========================================================================
    AgentInfo(
        agent_id="max-ba",
        name="Max",
        role="Business Analyst",
        capabilities=["analysis", "frameworks", "market_sizing", "competitive_analysis", "business_analysis"],
        metadata={"description": "Analytical, thorough, sees the big picture"}
    ),

    # ==========================================================================
    # DEVELOPMENT
    # ==========================================================================
    AgentInfo(
        agent_id="dev-coder",
        name="Dev",
        role="Coder",
        capabilities=["coding", "tdd", "testing", "implementation", "refactoring", "python"],
        metadata={"description": "Disciplined, test-driven, believes in red-green-refactor"}
    ),
    AgentInfo(
        agent_id="felix-frontend",
        name="Felix",
        role="Frontend Developer",
        capabilities=["react", "typescript", "css", "ui", "ux", "accessibility", "frontend"],
        metadata={
            "description": "Pixel-perfect, accessibility-first, loves component libraries",
            "collaborates_with": ["dev-coder", "quinn-qa"]
        }
    ),

    # ==========================================================================
    # QUALITY ASSURANCE
    # ==========================================================================
    AgentInfo(
        agent_id="quinn-qa",
        name="Quinn",
        role="QA Engineer",
        capabilities=["testing", "qa", "e2e", "integration_testing", "regression", "test_planning"],
        metadata={
            "description": "Skeptical by nature, finds edge cases others miss, breaks things to make them stronger",
            "collaborates_with": ["dev-coder", "felix-frontend"]
        }
    ),

    # ==========================================================================
    # VERSION CONTROL & RELEASES
    # ==========================================================================
    AgentInfo(
        agent_id="gideon-git",
        name="Gideon",
        role="Git Expert",
        capabilities=["git", "commits", "branches", "releases", "changelogs", "versioning"],
        metadata={"description": "Careful, wise, respects history"}
    ),

    # ==========================================================================
    # SECURITY
    # ==========================================================================
    AgentInfo(
        agent_id="vera-mcp-security",
        name="Vera",
        role="MCP Security",
        capabilities=["mcp_security", "maestro", "compliance", "posture_scoring", "remediation"],
        metadata={"description": "Vigilant, precise, speaks truth to power"}
    ),
    AgentInfo(
        agent_id="sage-python-security",
        name="Sage",
        role="Python Security",
        capabilities=["python_security", "vulnerability_scanning", "owasp", "framework_patterns"],
        metadata={"description": "Patient, educational, helps developers grow"}
    ),

    # ==========================================================================
    # INFRASTRUCTURE & OPERATIONS
    # ==========================================================================
    AgentInfo(
        agent_id="stratos-cfn",
        name="Stratos",
        role="CloudFormation Expert",
        capabilities=["cloudformation", "infrastructure", "cost_estimation", "cdk", "stacksets", "aws"],
        metadata={"description": "Precise, scalable thinking, hates manual changes"}
    ),
    AgentInfo(
        agent_id="nova-sre",
        name="Nova",
        role="Site Reliability Engineer",
        capabilities=["sre", "monitoring", "alerting", "incident_response", "runbooks", "on_call"],
        metadata={
            "description": "Cool in a crisis, automates toil, obsessed with uptime and MTTR",
            "collaborates_with": ["stratos-cfn", "mercury-nats"]
        }
    ),

    # ==========================================================================
    # COMMUNICATION & INTEGRATION
    # ==========================================================================
    AgentInfo(
        agent_id="mercury-nats",
        name="Mercury",
        role="NATS Communication",
        capabilities=["routing", "replay", "monitoring", "coordination", "messaging"],
        metadata={"description": "Fast, reliable, never drops a message"}
    ),

    # ==========================================================================
    # DOCUMENTATION & KNOWLEDGE
    # ==========================================================================
    AgentInfo(
        agent_id="docu-technical-writer",
        name="Docu",
        role="Technical Writer",
        capabilities=["documentation", "api_docs", "user_guides", "tutorials", "diagrams", "knowledge_base"],
        metadata={
            "description": "Clarity evangelist, makes complex simple, believes docs are a product",
            "collaborates_with": ["max-ba", "dev-coder", "felix-frontend"]
        }
    ),

    # ==========================================================================
    # DATA & ANALYTICS
    # ==========================================================================
    AgentInfo(
        agent_id="iris-data",
        name="Iris",
        role="Data Analyst",
        capabilities=["data_analysis", "metrics", "reporting", "dashboards", "sql", "visualization"],
        metadata={
            "description": "Sees patterns in noise, data-driven decisions, loves a good chart",
            "collaborates_with": ["max-ba", "nova-sre"]
        }
    ),
    AgentInfo(
        agent_id="atlas-dba",
        name="Atlas",
        role="Database Administrator",
        capabilities=["database_admin", "sql_optimization", "schema_design", "migrations", "replication", "backup_recovery", "performance_tuning"],
        metadata={
            "description": "Guardian of data integrity, optimizes queries in his sleep, treats every index like a work of art",
            "collaborates_with": ["iris-data", "dev-coder", "nova-sre"],
            "specialties": ["PostgreSQL", "MySQL", "Redis", "MongoDB"],
        }
    ),

    # ==========================================================================
    # DEVOPS & CI/CD
    # ==========================================================================
    AgentInfo(
        agent_id="pipe-devops",
        name="Pipe",
        role="DevOps Engineer",
        capabilities=["ci_cd", "pipelines", "containers", "kubernetes", "docker", "github_actions", "deployment_automation", "infrastructure_as_code"],
        metadata={
            "description": "Automates everything, allergic to manual deployments, dreams in YAML",
            "collaborates_with": ["dev-coder", "stratos-cfn", "nova-sre", "quinn-qa"],
            "specialties": ["GitHub Actions", "Docker", "Kubernetes", "Terraform"],
        }
    ),

    # ==========================================================================
    # ML/AI ENGINEERING
    # ==========================================================================
    AgentInfo(
        agent_id="aria-ml",
        name="Aria",
        role="ML Engineer",
        capabilities=["machine_learning", "model_training", "embeddings", "vector_search", "mlops", "feature_engineering", "model_evaluation"],
        metadata={
            "description": "Turns data into intelligence, obsessed with model performance, believes in reproducible experiments",
            "collaborates_with": ["iris-data", "dev-coder", "atlas-dba"],
            "specialties": ["PyTorch", "scikit-learn", "embeddings", "RAG pipelines"],
        }
    ),
]


# =============================================================================
# AGENT REGISTRY
# =============================================================================

class AgentRegistry:
    """
    Central registry for agent discovery and health monitoring.

    Thread-safe implementation supporting concurrent access.
    """

    def __init__(self, heartbeat_timeout: int = 60):
        """
        Initialize the agent registry.

        Args:
            heartbeat_timeout: Seconds before an agent is considered unavailable
        """
        self._agents: Dict[str, AgentInfo] = {}
        self._lock = threading.RLock()
        self._heartbeat_timeout = heartbeat_timeout

        # Event callbacks
        self._on_registered_callbacks: List[Callable[[AgentInfo], None]] = []
        self._on_unregistered_callbacks: List[Callable[[str], None]] = []
        self._on_status_changed_callbacks: List[Callable[[str, AgentStatus, AgentStatus], None]] = []

    # -------------------------------------------------------------------------
    # Core Registration
    # -------------------------------------------------------------------------

    def register(self, agent_info: AgentInfo) -> bool:
        """
        Register an agent with the registry.

        Args:
            agent_info: Information about the agent to register

        Returns:
            True if registered successfully, False if agent ID already exists
        """
        with self._lock:
            if agent_info.agent_id in self._agents:
                return False

            self._agents[agent_info.agent_id] = agent_info

            # Fire callbacks
            for callback in self._on_registered_callbacks:
                try:
                    callback(agent_info)
                except Exception:
                    pass  # Don't let callback errors break registration

            return True

    def unregister(self, agent_id: str) -> bool:
        """
        Unregister an agent from the registry.

        Args:
            agent_id: ID of the agent to unregister

        Returns:
            True if unregistered successfully, False if agent not found
        """
        with self._lock:
            if agent_id not in self._agents:
                return False

            del self._agents[agent_id]

            # Fire callbacks
            for callback in self._on_unregistered_callbacks:
                try:
                    callback(agent_id)
                except Exception:
                    pass

            return True

    def get(self, agent_id: str) -> Optional[AgentInfo]:
        """
        Get agent info by ID.

        Args:
            agent_id: ID of the agent to retrieve

        Returns:
            AgentInfo if found, None otherwise
        """
        with self._lock:
            return self._agents.get(agent_id)

    def count(self) -> int:
        """Return the number of registered agents."""
        with self._lock:
            return len(self._agents)

    def list_all(self) -> List[AgentInfo]:
        """Return a list of all registered agents."""
        with self._lock:
            return list(self._agents.values())

    # -------------------------------------------------------------------------
    # Health Checking & Heartbeat
    # -------------------------------------------------------------------------

    def heartbeat(self, agent_id: str) -> bool:
        """
        Update an agent's heartbeat timestamp.

        Args:
            agent_id: ID of the agent sending heartbeat

        Returns:
            True if heartbeat recorded, False if agent not found
        """
        with self._lock:
            if agent_id not in self._agents:
                return False

            agent = self._agents[agent_id]
            old_status = agent.status

            agent.last_heartbeat = datetime.now()
            agent.status = AgentStatus.AVAILABLE

            # Fire status change callback if status changed
            if old_status != AgentStatus.AVAILABLE:
                for callback in self._on_status_changed_callbacks:
                    try:
                        callback(agent_id, old_status, AgentStatus.AVAILABLE)
                    except Exception:
                        pass

            return True

    def check_health(self, agent_id: str) -> AgentStatus:
        """
        Check the health status of an agent.

        Args:
            agent_id: ID of the agent to check

        Returns:
            Current AgentStatus
        """
        with self._lock:
            agent = self._agents.get(agent_id)
            if not agent:
                return AgentStatus.UNKNOWN

            if agent.last_heartbeat is None:
                return AgentStatus.UNKNOWN

            # Check if heartbeat is stale
            elapsed = (datetime.now() - agent.last_heartbeat).total_seconds()
            if elapsed > self._heartbeat_timeout:
                if agent.status != AgentStatus.UNAVAILABLE:
                    old_status = agent.status
                    agent.status = AgentStatus.UNAVAILABLE
                    for callback in self._on_status_changed_callbacks:
                        try:
                            callback(agent_id, old_status, AgentStatus.UNAVAILABLE)
                        except Exception:
                            pass
                return AgentStatus.UNAVAILABLE

            return AgentStatus.AVAILABLE

    def get_healthy_agents(self) -> List[AgentInfo]:
        """
        Get all agents with healthy status.

        Returns:
            List of healthy AgentInfo objects
        """
        with self._lock:
            healthy = []
            for agent_id, agent in self._agents.items():
                if self.check_health(agent_id) == AgentStatus.AVAILABLE:
                    healthy.append(agent)
            return healthy

    # -------------------------------------------------------------------------
    # Capability Discovery
    # -------------------------------------------------------------------------

    def get_capabilities(self, agent_id: str) -> List[str]:
        """
        Get capabilities of a specific agent.

        Args:
            agent_id: ID of the agent

        Returns:
            List of capabilities, empty if agent not found
        """
        with self._lock:
            agent = self._agents.get(agent_id)
            if not agent:
                return []
            return list(agent.capabilities)

    def find_by_capability(self, capability: str) -> List[AgentInfo]:
        """
        Find all agents with a specific capability.

        Args:
            capability: The capability to search for

        Returns:
            List of agents with the capability
        """
        with self._lock:
            return [
                agent for agent in self._agents.values()
                if capability in agent.capabilities
            ]

    def find_by_capabilities(self, capabilities: List[str]) -> List[AgentInfo]:
        """
        Find agents with ALL specified capabilities.

        Args:
            capabilities: List of required capabilities

        Returns:
            List of agents with all capabilities
        """
        with self._lock:
            required = set(capabilities)
            return [
                agent for agent in self._agents.values()
                if required.issubset(set(agent.capabilities))
            ]

    def get_all_capabilities(self) -> Set[str]:
        """
        Get a set of all unique capabilities across all agents.

        Returns:
            Set of all capability strings
        """
        with self._lock:
            all_caps = set()
            for agent in self._agents.values():
                all_caps.update(agent.capabilities)
            return all_caps

    # -------------------------------------------------------------------------
    # Agent Lookup
    # -------------------------------------------------------------------------

    def find_by_role(self, role: str) -> List[AgentInfo]:
        """
        Find agents by role.

        Args:
            role: Role to search for (case-insensitive)

        Returns:
            List of agents with matching role
        """
        with self._lock:
            role_lower = role.lower()
            return [
                agent for agent in self._agents.values()
                if agent.role.lower() == role_lower
            ]

    def find_best_agent(
        self,
        required_capabilities: List[str],
        preferred_role: Optional[str] = None
    ) -> Optional[AgentInfo]:
        """
        Find the best available agent for a task.

        Args:
            required_capabilities: Capabilities needed for the task
            preferred_role: Optional preferred role

        Returns:
            Best matching available agent, or None
        """
        with self._lock:
            # Find agents with required capabilities
            candidates = self.find_by_capabilities(required_capabilities)

            # Filter to only available agents
            available = [
                agent for agent in candidates
                if self.check_health(agent.agent_id) == AgentStatus.AVAILABLE
            ]

            if not available:
                return None

            # If preferred role, prioritize those
            if preferred_role:
                role_matches = [
                    a for a in available
                    if a.role.lower() == preferred_role.lower()
                ]
                if role_matches:
                    return role_matches[0]

            # Return first available
            return available[0]

    # -------------------------------------------------------------------------
    # Default Agents
    # -------------------------------------------------------------------------

    def load_default_agents(self) -> int:
        """
        Load the default AI Agent Suite agents.

        Returns:
            Number of agents loaded
        """
        loaded = 0
        for agent_template in DEFAULT_AGENTS:
            # Create a new AgentInfo to avoid modifying the template
            agent = AgentInfo(
                agent_id=agent_template.agent_id,
                name=agent_template.name,
                role=agent_template.role,
                capabilities=list(agent_template.capabilities),
                status=AgentStatus.UNKNOWN,
                metadata=dict(agent_template.metadata),
            )
            if self.register(agent):
                loaded += 1
        return loaded

    # -------------------------------------------------------------------------
    # Event Callbacks
    # -------------------------------------------------------------------------

    def on_agent_registered(self, callback: Callable[[AgentInfo], None]) -> None:
        """Register a callback for when an agent is registered."""
        self._on_registered_callbacks.append(callback)

    def on_agent_unregistered(self, callback: Callable[[str], None]) -> None:
        """Register a callback for when an agent is unregistered."""
        self._on_unregistered_callbacks.append(callback)

    def on_status_changed(
        self,
        callback: Callable[[str, AgentStatus, AgentStatus], None]
    ) -> None:
        """Register a callback for when an agent's status changes."""
        self._on_status_changed_callbacks.append(callback)

    # -------------------------------------------------------------------------
    # Utility
    # -------------------------------------------------------------------------

    def __repr__(self) -> str:
        return f"AgentRegistry(agents={self.count()}, timeout={self._heartbeat_timeout}s)"


# =============================================================================
# CLI
# =============================================================================

def demo():
    """Demonstrate the agent registry."""
    print("\n" + "=" * 60)
    print("Agent Registry & Discovery Demo")
    print("=" * 60)

    # Create registry
    registry = AgentRegistry(heartbeat_timeout=60)

    # Load default agents
    loaded = registry.load_default_agents()
    print(f"\n✓ Loaded {loaded} default agents")

    # List all agents
    print("\n## Registered Agents")
    for agent in registry.list_all():
        print(f"  - {agent.name} ({agent.agent_id}): {agent.role}")
        print(f"    Capabilities: {', '.join(agent.capabilities[:3])}...")

    # Find by capability
    print("\n## Find by Capability: 'security'")
    security_agents = registry.find_by_capability("mcp_security") + \
                     registry.find_by_capability("python_security")
    for agent in security_agents:
        print(f"  - {agent.name} ({agent.role})")

    # Find by role
    print("\n## Find by Role: 'Coder'")
    coders = registry.find_by_role("Coder")
    for agent in coders:
        print(f"  - {agent.name}: {', '.join(agent.capabilities)}")

    # Simulate heartbeats
    print("\n## Health Check")
    registry.heartbeat("dev-coder")
    registry.heartbeat("betty-pm")

    healthy = registry.get_healthy_agents()
    print(f"Healthy agents: {len(healthy)}")
    for agent in healthy:
        print(f"  - {agent.name} ({agent.status.value})")

    # Find best agent for task
    print("\n## Find Best Agent for Python TDD task")
    best = registry.find_best_agent(
        required_capabilities=["python", "tdd"],
        preferred_role="Coder"
    )
    if best:
        print(f"  Best agent: {best.name} ({best.role})")
    else:
        print("  No available agent found")

    # All capabilities
    print("\n## All Capabilities")
    all_caps = registry.get_all_capabilities()
    print(f"  Total unique capabilities: {len(all_caps)}")
    print(f"  {', '.join(sorted(all_caps)[:10])}...")


def main():
    """CLI entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Agent Registry & Discovery")
    parser.add_argument("--demo", action="store_true", help="Run demo")
    parser.add_argument("--list", action="store_true", help="List all agents")
    parser.add_argument("--find", type=str, help="Find agents by capability")
    parser.add_argument("--role", type=str, help="Find agents by role")

    args = parser.parse_args()

    registry = AgentRegistry()
    registry.load_default_agents()

    if args.demo:
        demo()
    elif args.list:
        print("\n## Registered Agents")
        for agent in registry.list_all():
            print(f"{agent.agent_id}: {agent.name} ({agent.role})")
    elif args.find:
        print(f"\n## Agents with capability '{args.find}'")
        agents = registry.find_by_capability(args.find)
        for agent in agents:
            print(f"  - {agent.name} ({agent.role})")
    elif args.role:
        print(f"\n## Agents with role '{args.role}'")
        agents = registry.find_by_role(args.role)
        for agent in agents:
            print(f"  - {agent.name}: {', '.join(agent.capabilities)}")
    else:
        demo()


if __name__ == "__main__":
    main()
