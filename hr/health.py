"""
Team Health Monitoring
Owner: Harper (HR Director Agent)

Monitors and assesses team health and dynamics.
"""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from .models import (
    AgentProfile,
    AgentStatus,
    TeamHealth,
    HealthStatus,
    WorkloadLevel,
)
from .performance import PerformanceTracker
from .capacity import CapacityPlanner

logger = logging.getLogger(__name__)


class TeamHealthMonitor:
    """
    Monitors team health and dynamics.

    Features:
    - Real-time health scoring
    - Issue detection and alerting
    - Risk assessment
    - Improvement recommendations
    """

    # Health thresholds
    THRESHOLDS = {
        "excellent": 90,
        "good": 75,
        "fair": 60,
        "poor": 40,
    }

    def __init__(
        self,
        performance_tracker: PerformanceTracker = None,
        capacity_planner: CapacityPlanner = None,
    ):
        self.performance_tracker = performance_tracker
        self.capacity_planner = capacity_planner
        self._health_history: Dict[str, List[TeamHealth]] = {}
        self._incidents: List[Dict[str, Any]] = []

    def assess_team_health(
        self,
        team_id: str,
        agents: List[AgentProfile],
    ) -> TeamHealth:
        """Perform comprehensive team health assessment."""
        health = TeamHealth(team_id=team_id)

        # Team composition
        health.total_agents = len(agents)
        health.active_agents = len([a for a in agents if a.status == AgentStatus.ACTIVE])
        health.onboarding_agents = len([a for a in agents if a.status == AgentStatus.ONBOARDING])

        # Calculate component scores
        composition_score = self._assess_composition(agents)
        workload_score = self._assess_workload(agents)
        performance_score = self._assess_performance(agents)
        collaboration_score = self._assess_collaboration(agents)

        # Calculate overall health score
        weights = {
            "composition": 0.20,
            "workload": 0.30,
            "performance": 0.35,
            "collaboration": 0.15,
        }

        health.health_score = (
            composition_score * weights["composition"] +
            workload_score * weights["workload"] +
            performance_score * weights["performance"] +
            collaboration_score * weights["collaboration"]
        )

        health.collaboration_score = collaboration_score
        health.team_success_rate = self._get_team_success_rate(agents)

        # Determine health status
        health.overall_status = self._score_to_status(health.health_score)

        # Detect issues and risks
        self._detect_issues(health, agents)
        self._assess_risks(health, agents)

        # Generate recommendations
        health.recommendations = self._generate_recommendations(health, agents)

        # Store in history
        if team_id not in self._health_history:
            self._health_history[team_id] = []
        self._health_history[team_id].append(health)

        return health

    def _assess_composition(self, agents: List[AgentProfile]) -> float:
        """Assess team composition health."""
        if not agents:
            return 0.0

        score = 100.0

        # Penalize for inactive agents
        active_ratio = len([a for a in agents if a.status == AgentStatus.ACTIVE]) / len(agents)
        if active_ratio < 0.8:
            score -= (1 - active_ratio) * 30

        # Penalize for too many onboarding agents (capacity drain)
        onboarding_ratio = len([a for a in agents if a.status == AgentStatus.ONBOARDING]) / len(agents)
        if onboarding_ratio > 0.3:
            score -= (onboarding_ratio - 0.3) * 20

        # Check role diversity
        roles = set(a.role for a in agents)
        if len(roles) < 3 and len(agents) > 5:
            score -= 10  # Lack of diversity

        return max(0, score)

    def _assess_workload(self, agents: List[AgentProfile]) -> float:
        """Assess workload distribution health."""
        if not agents or not self.capacity_planner:
            return 80.0  # Default if no capacity data

        score = 100.0

        agent_ids = [a.id for a in agents]
        workload_data = self.capacity_planner.get_team_workload(agent_ids)

        if workload_data.get("status") == "no_data":
            return 80.0

        # Penalize for overloaded agents
        overloaded_ratio = workload_data["overloaded_count"] / workload_data["agent_count"]
        if overloaded_ratio > 0:
            score -= overloaded_ratio * 40

        # Penalize for idle agents (wasted capacity)
        idle_ratio = workload_data["idle_count"] / workload_data["agent_count"]
        if idle_ratio > 0.3:
            score -= (idle_ratio - 0.3) * 20

        # Check utilization balance
        avg_utilization = workload_data["average_utilization"]
        if avg_utilization < 30:
            score -= 15  # Underutilized
        elif avg_utilization > 90:
            score -= 25  # Overutilized

        return max(0, score)

    def _assess_performance(self, agents: List[AgentProfile]) -> float:
        """Assess team performance health."""
        if not agents or not self.performance_tracker:
            return 80.0  # Default if no performance data

        agent_ids = [a.id for a in agents]
        team_metrics = self.performance_tracker.get_team_metrics(agent_ids)

        if team_metrics.get("status") == "no_data":
            return 80.0

        score = 100.0

        # Base score on success rate
        success_rate = team_metrics.get("team_success_rate", 0.95)
        if success_rate < 0.95:
            score -= (0.95 - success_rate) * 200  # Heavy penalty for failures

        # Consider task volume
        tasks_completed = team_metrics.get("total_tasks_completed", 0)
        if tasks_completed == 0:
            score -= 20  # No productivity

        return max(0, score)

    def _assess_collaboration(self, agents: List[AgentProfile]) -> float:
        """Assess collaboration health."""
        if not agents or not self.performance_tracker:
            return 80.0

        agent_ids = [a.id for a in agents]
        team_metrics = self.performance_tracker.get_team_metrics(agent_ids)

        if team_metrics.get("status") == "no_data":
            return 80.0

        score = 80.0  # Start at good baseline

        # Bonus for collaborations
        collaborations = team_metrics.get("total_collaborations", 0)
        if collaborations > len(agents) * 2:
            score += 10
        elif collaborations > len(agents):
            score += 5

        return min(100, score)

    def _get_team_success_rate(self, agents: List[AgentProfile]) -> float:
        """Get overall team success rate."""
        if not self.performance_tracker:
            return 0.95

        agent_ids = [a.id for a in agents]
        metrics = self.performance_tracker.get_team_metrics(agent_ids)
        return metrics.get("team_success_rate", 0.95)

    def _score_to_status(self, score: float) -> HealthStatus:
        """Convert health score to status."""
        if score >= self.THRESHOLDS["excellent"]:
            return HealthStatus.EXCELLENT
        elif score >= self.THRESHOLDS["good"]:
            return HealthStatus.GOOD
        elif score >= self.THRESHOLDS["fair"]:
            return HealthStatus.FAIR
        elif score >= self.THRESHOLDS["poor"]:
            return HealthStatus.POOR
        else:
            return HealthStatus.CRITICAL

    def _detect_issues(self, health: TeamHealth, agents: List[AgentProfile]):
        """Detect team issues."""
        # Understaffing
        if health.active_agents < 3:
            health.add_issue(
                severity="high",
                description="Team is understaffed - minimum 3 active agents recommended",
                affected_agents=[a.id for a in agents if a.status == AgentStatus.ACTIVE],
            )

        # Too many onboarding
        if health.onboarding_agents > health.active_agents * 0.5:
            health.add_issue(
                severity="medium",
                description="High onboarding ratio - active agents may be stretched thin mentoring",
                affected_agents=[a.id for a in agents if a.status == AgentStatus.ONBOARDING],
            )

        # Performance issues
        if health.team_success_rate < 0.9:
            health.add_issue(
                severity="high",
                description=f"Team success rate below threshold: {health.team_success_rate:.1%}",
            )

        # Overloaded agents
        if health.overloaded_count > 0:
            health.add_issue(
                severity="high" if health.overloaded_count > health.total_agents * 0.3 else "medium",
                description=f"{health.overloaded_count} agents are overloaded",
            )

        # Idle agents
        if health.idle_count > health.total_agents * 0.3:
            health.add_issue(
                severity="low",
                description=f"{health.idle_count} agents are idle - consider workload redistribution",
            )

    def _assess_risks(self, health: TeamHealth, agents: List[AgentProfile]):
        """Assess team risks."""
        # Single point of failure
        roles = {}
        for agent in agents:
            if agent.status == AgentStatus.ACTIVE:
                roles[agent.role] = roles.get(agent.role, 0) + 1

        for role, count in roles.items():
            if count == 1:
                health.add_risk(
                    probability="medium",
                    impact="high",
                    description=f"Single point of failure: Only 1 {role} on team",
                )

        # Burnout risk
        if health.overloaded_count > 0 and health.average_utilization > 80:
            health.add_risk(
                probability="high",
                impact="medium",
                description="Burnout risk due to sustained high workload",
            )

        # Skill concentration
        all_skills = []
        for agent in agents:
            all_skills.extend([s.name for s in agent.skills])
        unique_skills = set(all_skills)
        if len(unique_skills) < 5 and len(agents) > 3:
            health.add_risk(
                probability="low",
                impact="medium",
                description="Limited skill diversity may reduce team flexibility",
            )

    def _generate_recommendations(
        self,
        health: TeamHealth,
        agents: List[AgentProfile],
    ) -> List[str]:
        """Generate health improvement recommendations."""
        recommendations = []

        # Based on health status
        if health.overall_status == HealthStatus.CRITICAL:
            recommendations.append("URGENT: Immediate intervention required - review all issues")

        if health.overall_status in [HealthStatus.POOR, HealthStatus.CRITICAL]:
            recommendations.append("Schedule team health review meeting")

        # Based on specific issues
        if health.overloaded_count > 0:
            recommendations.append("Redistribute workload from overloaded agents")

        if health.idle_count > 2:
            recommendations.append("Assign more tasks to idle agents or consider cross-training")

        # Based on metrics
        if health.team_success_rate < 0.95:
            recommendations.append("Investigate task failures and implement corrective actions")

        if health.collaboration_score < 70:
            recommendations.append("Encourage more collaboration between team members")

        # Staffing recommendations
        if health.total_agents < 5:
            recommendations.append("Consider hiring additional team members for resilience")

        if not recommendations:
            recommendations.append("Team health is good - maintain current practices")

        return recommendations

    def get_health_trend(
        self,
        team_id: str,
        periods: int = 5,
    ) -> Dict[str, Any]:
        """Get health trend over time."""
        history = self._health_history.get(team_id, [])
        recent = history[-periods:] if len(history) >= periods else history

        if not recent:
            return {"status": "no_data"}

        scores = [h.health_score for h in recent]
        statuses = [h.overall_status.value for h in recent]

        # Calculate trend
        if len(scores) >= 2:
            avg_change = (scores[-1] - scores[0]) / len(scores)
            if avg_change > 2:
                trend = "improving"
            elif avg_change < -2:
                trend = "declining"
            else:
                trend = "stable"
        else:
            trend = "insufficient_data"

        return {
            "team_id": team_id,
            "periods_analyzed": len(recent),
            "current_score": scores[-1] if scores else None,
            "current_status": statuses[-1] if statuses else None,
            "score_history": scores,
            "status_history": statuses,
            "trend": trend,
            "average_score": sum(scores) / len(scores) if scores else None,
        }

    def record_incident(
        self,
        team_id: str,
        incident_type: str,
        description: str,
        severity: str = "medium",
        affected_agents: List[str] = None,
    ):
        """Record a team incident."""
        incident = {
            "id": f"inc-{len(self._incidents) + 1}",
            "team_id": team_id,
            "type": incident_type,
            "description": description,
            "severity": severity,
            "affected_agents": affected_agents or [],
            "created_at": datetime.utcnow().isoformat(),
            "resolved": False,
            "resolved_at": None,
        }
        self._incidents.append(incident)
        logger.warning(f"Team incident recorded: {incident_type} - {description}")
        return incident

    def resolve_incident(self, incident_id: str, resolution: str = None):
        """Mark an incident as resolved."""
        for incident in self._incidents:
            if incident["id"] == incident_id:
                incident["resolved"] = True
                incident["resolved_at"] = datetime.utcnow().isoformat()
                incident["resolution"] = resolution
                return incident
        return None

    def get_active_incidents(self, team_id: str = None) -> List[Dict[str, Any]]:
        """Get active (unresolved) incidents."""
        incidents = [i for i in self._incidents if not i["resolved"]]
        if team_id:
            incidents = [i for i in incidents if i["team_id"] == team_id]
        return incidents
