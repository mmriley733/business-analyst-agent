"""
HR Director Agent (Harper)
Owner: Harper (HR Director Agent)

The central HR management agent for the AI team.
"""

import asyncio
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from .models import (
    AgentProfile,
    AgentStatus,
    PerformanceMetrics,
    TeamHealth,
    SkillMatrix,
    CapacityPlan,
    Skill,
    SkillLevel,
)
from .onboarding import OnboardingWorkflow
from .performance import PerformanceTracker
from .capacity import CapacityPlanner, WorkloadBalancer
from .health import TeamHealthMonitor
from .skills import SkillMatcher, RoleAssigner

logger = logging.getLogger(__name__)


class HRDirector:
    """
    Harper - The HR Director Agent.

    Manages all aspects of the AI agent team:
    - Agent onboarding and offboarding
    - Performance tracking and reviews
    - Capacity planning and workload management
    - Team health monitoring
    - Skill matching and role assignments

    Personality Traits:
    - Fair: Treats all agents equally
    - Organized: Keeps meticulous records
    - Diplomatic: Handles conflicts gracefully
    - Good Listener: Understands agent needs
    """

    NAME = "Harper"
    ROLE = "HR Director"
    TRAITS = ["fair", "organized", "diplomatic", "good_listener"]

    def __init__(self):
        # Core services
        self.onboarding = OnboardingWorkflow()
        self.performance = PerformanceTracker()
        self.capacity = CapacityPlanner()
        self.health_monitor = TeamHealthMonitor(
            performance_tracker=self.performance,
            capacity_planner=self.capacity,
        )
        self.skill_matcher = SkillMatcher()
        self.role_assigner = RoleAssigner(self.skill_matcher)
        self.workload_balancer = WorkloadBalancer(self.capacity)

        # Agent registry
        self._agents: Dict[str, AgentProfile] = {}
        self._teams: Dict[str, List[str]] = {}  # team_id -> agent_ids

        # Event log
        self._events: List[Dict[str, Any]] = []

        # Initialize with Harper's own profile
        self._init_self()

    def _init_self(self):
        """Initialize Harper's own agent profile."""
        harper = AgentProfile(
            id="harper-hr-001",
            name=self.NAME,
            role=self.ROLE,
            status=AgentStatus.ACTIVE,
            traits=self.TRAITS,
            skills=[
                Skill("team_management", "management", SkillLevel.EXPERT),
                Skill("conflict_resolution", "management", SkillLevel.EXPERT),
                Skill("capacity_planning", "management", SkillLevel.ADVANCED),
                Skill("performance_analysis", "analysis", SkillLevel.ADVANCED),
                Skill("onboarding", "management", SkillLevel.EXPERT),
            ],
            capabilities=[
                "agent_onboarding",
                "performance_tracking",
                "capacity_planning",
                "team_health_monitoring",
                "skill_matching",
                "workload_balancing",
            ],
            team="leadership",
            hire_date=datetime.utcnow(),
        )
        self._register_agent_internal(harper)

    def _register_agent_internal(self, agent: AgentProfile):
        """Internal agent registration."""
        self._agents[agent.id] = agent
        self.capacity.register_agent(agent)
        self.skill_matcher.register_agent(agent)
        self.performance.start_period(agent.id)

        if agent.team:
            if agent.team not in self._teams:
                self._teams[agent.team] = []
            self._teams[agent.team].append(agent.id)

    def _log_event(self, event_type: str, data: Dict[str, Any]):
        """Log an HR event."""
        event = {
            "id": f"evt-{len(self._events) + 1}",
            "type": event_type,
            "data": data,
            "timestamp": datetime.utcnow().isoformat(),
            "recorded_by": self.NAME,
        }
        self._events.append(event)
        logger.info(f"HR Event: {event_type} - {data}")

    # ==================== Agent Management ====================

    async def hire_agent(
        self,
        name: str,
        role: str,
        traits: List[str] = None,
        skills: List[Dict[str, Any]] = None,
        team: str = None,
        manager: str = None,
    ) -> Dict[str, Any]:
        """
        Hire a new agent and start onboarding.

        Args:
            name: Agent name
            role: Agent role
            traits: Personality traits
            skills: Initial skills
            team: Team assignment
            manager: Reporting manager

        Returns:
            Hiring result with agent profile and onboarding workflow ID
        """
        # Create agent profile
        agent = AgentProfile(
            name=name,
            role=role,
            status=AgentStatus.ONBOARDING,
            traits=traits or [],
            team=team or "default",
            manager=manager,
        )

        # Add skills
        if skills:
            for skill_data in skills:
                skill = Skill(
                    name=skill_data["name"],
                    category=skill_data.get("category", "general"),
                    level=SkillLevel(skill_data.get("level", "intermediate")),
                )
                agent.skills.append(skill)

        # Register agent
        self._register_agent_internal(agent)

        # Start onboarding
        template = self._select_onboarding_template(role)
        workflow_id = await self.onboarding.start_onboarding(agent, template)

        self._log_event("agent_hired", {
            "agent_id": agent.id,
            "name": name,
            "role": role,
            "team": team,
            "workflow_id": workflow_id,
        })

        return {
            "success": True,
            "agent": agent.to_dict(),
            "onboarding_workflow_id": workflow_id,
            "message": f"Welcome {name}! Starting onboarding process...",
        }

    def _select_onboarding_template(self, role: str) -> str:
        """Select appropriate onboarding template for role."""
        role_templates = {
            "developer": "developer",
            "coder": "developer",
            "analyst": "analyst",
            "operations": "operations",
            "sre": "operations",
        }
        return role_templates.get(role.lower(), "default")

    async def complete_onboarding(self, workflow_id: str) -> Dict[str, Any]:
        """Complete an agent's onboarding workflow."""
        result = await self.onboarding.execute_workflow(workflow_id)

        self._log_event("onboarding_completed", {
            "workflow_id": workflow_id,
            "agent_id": result.get("agent_id"),
        })

        return result

    async def offboard_agent(
        self,
        agent_id: str,
        reason: str = None,
    ) -> Dict[str, Any]:
        """Offboard an agent from the team."""
        agent = self._agents.get(agent_id)
        if not agent:
            return {"success": False, "error": "Agent not found"}

        # Update status
        agent.status = AgentStatus.OFFBOARDED

        # End performance tracking
        try:
            final_metrics = self.performance.end_period(agent_id)
        except ValueError:
            final_metrics = None

        # Remove from team
        if agent.team and agent.team in self._teams:
            if agent_id in self._teams[agent.team]:
                self._teams[agent.team].remove(agent_id)

        self._log_event("agent_offboarded", {
            "agent_id": agent_id,
            "name": agent.name,
            "reason": reason,
            "final_metrics": final_metrics.to_dict() if final_metrics else None,
        })

        return {
            "success": True,
            "agent_id": agent_id,
            "message": f"Agent {agent.name} has been offboarded",
            "final_performance": final_metrics.to_dict() if final_metrics else None,
        }

    def get_agent(self, agent_id: str) -> Optional[AgentProfile]:
        """Get an agent's profile."""
        return self._agents.get(agent_id)

    def list_agents(
        self,
        status: AgentStatus = None,
        team: str = None,
        role: str = None,
    ) -> List[AgentProfile]:
        """List agents with optional filters."""
        agents = list(self._agents.values())

        if status:
            agents = [a for a in agents if a.status == status]
        if team:
            agents = [a for a in agents if a.team == team]
        if role:
            agents = [a for a in agents if a.role.lower() == role.lower()]

        return agents

    # ==================== Performance Management ====================

    def get_performance_report(
        self,
        agent_id: str,
        include_history: bool = False,
    ) -> Dict[str, Any]:
        """Get performance report for an agent."""
        return self.performance.get_performance_report(agent_id, include_history)

    def compare_agent_performance(
        self,
        agent_ids: List[str] = None,
    ) -> Dict[str, Any]:
        """Compare performance across agents."""
        if agent_ids is None:
            agent_ids = [a.id for a in self._agents.values() if a.status == AgentStatus.ACTIVE]
        return self.performance.compare_agents(agent_ids)

    def record_task_completion(
        self,
        agent_id: str,
        success: bool,
        duration_ms: float,
        task_id: str = None,
    ):
        """Record a task completion for performance tracking."""
        self.performance.record_task_completion(agent_id, success, duration_ms)

        # Also update capacity
        if task_id:
            self.capacity.complete_task(agent_id, task_id)

    # ==================== Capacity Management ====================

    def get_team_capacity(self, team: str = None) -> Dict[str, Any]:
        """Get capacity information for a team."""
        if team:
            agent_ids = self._teams.get(team, [])
        else:
            agent_ids = [a.id for a in self._agents.values() if a.status == AgentStatus.ACTIVE]

        return self.capacity.get_team_workload(agent_ids)

    def create_capacity_plan(
        self,
        team: str,
        period: str = "weekly",
        projected_tasks: int = None,
    ) -> CapacityPlan:
        """Create a capacity plan for a team."""
        agent_ids = self._teams.get(team, [])
        return self.capacity.create_capacity_plan(team, agent_ids, period, projected_tasks)

    def assign_task(
        self,
        task_id: str,
        agent_id: str = None,
        required_skills: List[str] = None,
        priority: str = "medium",
    ) -> Dict[str, Any]:
        """Assign a task to an agent, optionally auto-selecting based on skills."""
        if agent_id is None and required_skills:
            # Auto-select based on skills
            matches = self.skill_matcher.match_task_to_agents(
                required_skills=required_skills,
                min_level=SkillLevel.INTERMEDIATE,
                max_results=1,
            )
            if matches:
                agent_id = matches[0]["agent_id"]

        if agent_id is None:
            # Fallback to workload-based selection
            active_agents = [a.id for a in self._agents.values() if a.status == AgentStatus.ACTIVE]
            agent_id = self.workload_balancer.select_agent(active_agents, priority)

        if agent_id is None:
            return {"success": False, "error": "No available agents for task"}

        success = self.capacity.assign_task(agent_id, task_id, priority)

        if success:
            self._log_event("task_assigned", {
                "task_id": task_id,
                "agent_id": agent_id,
                "priority": priority,
            })

        return {
            "success": success,
            "agent_id": agent_id,
            "agent_name": self._agents.get(agent_id, {}).name if agent_id else None,
        }

    def get_workload_recommendations(self, team: str = None) -> List[Dict[str, Any]]:
        """Get workload balancing recommendations."""
        if team:
            agent_ids = self._teams.get(team, [])
        else:
            agent_ids = [a.id for a in self._agents.values() if a.status == AgentStatus.ACTIVE]

        return self.capacity.rebalance_workload(agent_ids)

    # ==================== Team Health ====================

    def assess_team_health(self, team: str = None) -> TeamHealth:
        """Assess health of a team."""
        if team:
            agent_ids = self._teams.get(team, [])
            team_id = team
        else:
            agent_ids = list(self._agents.keys())
            team_id = "all"

        agents = [self._agents[aid] for aid in agent_ids if aid in self._agents]
        return self.health_monitor.assess_team_health(team_id, agents)

    def get_health_trend(self, team: str, periods: int = 5) -> Dict[str, Any]:
        """Get health trend for a team."""
        return self.health_monitor.get_health_trend(team, periods)

    def record_incident(
        self,
        incident_type: str,
        description: str,
        team: str = None,
        affected_agents: List[str] = None,
        severity: str = "medium",
    ) -> Dict[str, Any]:
        """Record a team incident."""
        incident = self.health_monitor.record_incident(
            team_id=team or "all",
            incident_type=incident_type,
            description=description,
            severity=severity,
            affected_agents=affected_agents,
        )

        self._log_event("incident_recorded", incident)
        return incident

    # ==================== Skills Management ====================

    def get_skill_matrix(self, team: str = None) -> SkillMatrix:
        """Generate skill matrix for a team."""
        if team:
            agent_ids = self._teams.get(team, [])
            team_id = team
        else:
            agent_ids = list(self._agents.keys())
            team_id = "all"

        return self.skill_matcher.generate_skill_matrix(team_id, agent_ids)

    def find_agents_for_task(
        self,
        required_skills: List[str],
        preferred_skills: List[str] = None,
    ) -> List[Dict[str, Any]]:
        """Find best agents for a task based on skills."""
        return self.skill_matcher.match_task_to_agents(
            required_skills=required_skills,
            preferred_skills=preferred_skills,
        )

    def update_agent_skill(
        self,
        agent_id: str,
        skill_name: str,
        level: str,
        endorsed_by: str = None,
    ):
        """Update an agent's skill level."""
        self.skill_matcher.update_skill(
            agent_id=agent_id,
            skill_name=skill_name,
            level=SkillLevel(level),
            endorsed_by=endorsed_by or self.NAME,
        )

        self._log_event("skill_updated", {
            "agent_id": agent_id,
            "skill": skill_name,
            "level": level,
            "endorsed_by": endorsed_by or self.NAME,
        })

    def get_role_candidates(self, role: str) -> List[Dict[str, Any]]:
        """Find candidates for a specific role."""
        return self.role_assigner.find_candidates_for_role(role)

    # ==================== Reporting ====================

    def get_team_summary(self, team: str = None) -> Dict[str, Any]:
        """Get comprehensive team summary."""
        if team:
            agents = [self._agents[aid] for aid in self._teams.get(team, []) if aid in self._agents]
            team_id = team
        else:
            agents = list(self._agents.values())
            team_id = "all"

        active = [a for a in agents if a.status == AgentStatus.ACTIVE]
        onboarding = [a for a in agents if a.status == AgentStatus.ONBOARDING]

        # Get health
        health = self.assess_team_health(team)

        # Get capacity
        capacity = self.get_team_capacity(team)

        return {
            "team_id": team_id,
            "generated_at": datetime.utcnow().isoformat(),
            "generated_by": self.NAME,

            "composition": {
                "total_agents": len(agents),
                "active": len(active),
                "onboarding": len(onboarding),
                "roles": self._count_by_role(agents),
            },

            "health": {
                "status": health.overall_status.value,
                "score": health.health_score,
                "issues": len(health.issues),
                "risks": len(health.risks),
            },

            "capacity": {
                "utilization": capacity.get("average_utilization", 0),
                "available_slots": capacity.get("available_capacity", 0),
                "overloaded_count": capacity.get("overloaded_count", 0),
            },

            "recommendations": health.recommendations[:5],

            "agent_roster": [
                {
                    "id": a.id,
                    "name": a.name,
                    "role": a.role,
                    "status": a.status.value,
                }
                for a in agents
            ],
        }

    def _count_by_role(self, agents: List[AgentProfile]) -> Dict[str, int]:
        """Count agents by role."""
        counts = {}
        for agent in agents:
            role = agent.role.lower()
            counts[role] = counts.get(role, 0) + 1
        return counts

    def get_hr_dashboard(self) -> Dict[str, Any]:
        """Get HR dashboard data."""
        all_agents = list(self._agents.values())
        active_agents = [a for a in all_agents if a.status == AgentStatus.ACTIVE]

        return {
            "director": self.NAME,
            "generated_at": datetime.utcnow().isoformat(),

            "overview": {
                "total_agents": len(all_agents),
                "active_agents": len(active_agents),
                "teams": len(self._teams),
            },

            "by_status": {
                status.value: len([a for a in all_agents if a.status == status])
                for status in AgentStatus
            },

            "teams": {
                team: {
                    "size": len(agents),
                    "agent_names": [
                        self._agents[aid].name
                        for aid in agents
                        if aid in self._agents
                    ],
                }
                for team, agents in self._teams.items()
            },

            "recent_events": self._events[-10:],

            "active_incidents": self.health_monitor.get_active_incidents(),
        }

    def introduce(self) -> str:
        """Harper introduces herself."""
        return (
            f"Hello! I'm {self.NAME}, the HR Director for our AI agent team. "
            f"I manage agent onboarding, track performance, plan capacity, "
            f"monitor team health, and ensure everyone has the skills they need. "
            f"My approach is {', '.join(self.TRAITS)}. "
            f"How can I help you today?"
        )
