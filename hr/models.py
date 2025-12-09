"""
HR Data Models
Owner: Harper (HR Director Agent)

Data models for agent team management.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid


class AgentStatus(str, Enum):
    """Agent employment status."""
    ONBOARDING = "onboarding"
    ACTIVE = "active"
    ON_LEAVE = "on_leave"
    SUSPENDED = "suspended"
    OFFBOARDED = "offboarded"


class WorkloadLevel(str, Enum):
    """Workload intensity levels."""
    IDLE = "idle"
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    OVERLOADED = "overloaded"


class HealthStatus(str, Enum):
    """Team health status indicators."""
    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"
    CRITICAL = "critical"


class SkillLevel(str, Enum):
    """Skill proficiency levels."""
    NOVICE = "novice"
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


@dataclass
class Skill:
    """Agent skill definition."""
    name: str
    category: str
    level: SkillLevel = SkillLevel.INTERMEDIATE
    endorsed_by: List[str] = field(default_factory=list)
    last_used: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "category": self.category,
            "level": self.level.value,
            "endorsed_by": self.endorsed_by,
            "last_used": self.last_used.isoformat() if self.last_used else None,
        }


@dataclass
class AgentProfile:
    """Complete agent profile for HR management."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    role: str = ""
    status: AgentStatus = AgentStatus.ONBOARDING

    # Personality traits (for team dynamics)
    traits: List[str] = field(default_factory=list)

    # Skills and capabilities
    skills: List[Skill] = field(default_factory=list)
    capabilities: List[str] = field(default_factory=list)

    # Team information
    team: Optional[str] = None
    manager: Optional[str] = None
    direct_reports: List[str] = field(default_factory=list)

    # Dates
    hire_date: datetime = field(default_factory=datetime.utcnow)
    last_active: Optional[datetime] = None

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "role": self.role,
            "status": self.status.value,
            "traits": self.traits,
            "skills": [s.to_dict() for s in self.skills],
            "capabilities": self.capabilities,
            "team": self.team,
            "manager": self.manager,
            "direct_reports": self.direct_reports,
            "hire_date": self.hire_date.isoformat(),
            "last_active": self.last_active.isoformat() if self.last_active else None,
            "metadata": self.metadata,
        }


@dataclass
class PerformanceMetrics:
    """Agent performance metrics."""
    agent_id: str
    period_start: datetime
    period_end: datetime

    # Task metrics
    tasks_completed: int = 0
    tasks_failed: int = 0
    tasks_in_progress: int = 0

    # Quality metrics
    success_rate: float = 0.0
    average_task_duration_ms: float = 0.0
    error_rate: float = 0.0

    # Collaboration metrics
    collaborations: int = 0
    delegations_made: int = 0
    delegations_received: int = 0

    # Resource metrics
    cpu_usage_avg: float = 0.0
    memory_usage_avg: float = 0.0
    api_calls: int = 0
    tokens_used: int = 0

    # Ratings
    quality_score: float = 0.0  # 0-100
    efficiency_score: float = 0.0  # 0-100
    reliability_score: float = 0.0  # 0-100
    overall_score: float = 0.0  # 0-100

    def calculate_overall_score(self) -> float:
        """Calculate weighted overall performance score."""
        weights = {
            "quality": 0.35,
            "efficiency": 0.35,
            "reliability": 0.30,
        }
        self.overall_score = (
            self.quality_score * weights["quality"] +
            self.efficiency_score * weights["efficiency"] +
            self.reliability_score * weights["reliability"]
        )
        return self.overall_score

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "period_start": self.period_start.isoformat(),
            "period_end": self.period_end.isoformat(),
            "tasks_completed": self.tasks_completed,
            "tasks_failed": self.tasks_failed,
            "tasks_in_progress": self.tasks_in_progress,
            "success_rate": self.success_rate,
            "average_task_duration_ms": self.average_task_duration_ms,
            "error_rate": self.error_rate,
            "collaborations": self.collaborations,
            "delegations_made": self.delegations_made,
            "delegations_received": self.delegations_received,
            "cpu_usage_avg": self.cpu_usage_avg,
            "memory_usage_avg": self.memory_usage_avg,
            "api_calls": self.api_calls,
            "tokens_used": self.tokens_used,
            "quality_score": self.quality_score,
            "efficiency_score": self.efficiency_score,
            "reliability_score": self.reliability_score,
            "overall_score": self.overall_score,
        }


@dataclass
class WorkloadAssignment:
    """Workload assignment for an agent."""
    agent_id: str
    current_tasks: int = 0
    max_tasks: int = 10
    task_ids: List[str] = field(default_factory=list)

    # Workload metrics
    workload_level: WorkloadLevel = WorkloadLevel.IDLE
    utilization_percent: float = 0.0

    # Time tracking
    hours_available: float = 24.0  # Agents work 24/7
    hours_allocated: float = 0.0

    # Priority breakdown
    high_priority_tasks: int = 0
    medium_priority_tasks: int = 0
    low_priority_tasks: int = 0

    def calculate_utilization(self) -> float:
        """Calculate current utilization percentage."""
        if self.max_tasks == 0:
            return 0.0
        self.utilization_percent = (self.current_tasks / self.max_tasks) * 100
        self._update_workload_level()
        return self.utilization_percent

    def _update_workload_level(self):
        """Update workload level based on utilization."""
        if self.utilization_percent == 0:
            self.workload_level = WorkloadLevel.IDLE
        elif self.utilization_percent < 30:
            self.workload_level = WorkloadLevel.LOW
        elif self.utilization_percent < 60:
            self.workload_level = WorkloadLevel.MODERATE
        elif self.utilization_percent < 90:
            self.workload_level = WorkloadLevel.HIGH
        else:
            self.workload_level = WorkloadLevel.OVERLOADED

    def can_accept_task(self, priority: str = "medium") -> bool:
        """Check if agent can accept another task."""
        if self.current_tasks >= self.max_tasks:
            return False
        if self.workload_level == WorkloadLevel.OVERLOADED:
            return priority == "high"
        return True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "current_tasks": self.current_tasks,
            "max_tasks": self.max_tasks,
            "task_ids": self.task_ids,
            "workload_level": self.workload_level.value,
            "utilization_percent": self.utilization_percent,
            "hours_available": self.hours_available,
            "hours_allocated": self.hours_allocated,
            "high_priority_tasks": self.high_priority_tasks,
            "medium_priority_tasks": self.medium_priority_tasks,
            "low_priority_tasks": self.low_priority_tasks,
        }


@dataclass
class TeamHealth:
    """Team health assessment."""
    team_id: str
    assessed_at: datetime = field(default_factory=datetime.utcnow)

    # Health indicators
    overall_status: HealthStatus = HealthStatus.GOOD
    health_score: float = 80.0  # 0-100

    # Team composition
    total_agents: int = 0
    active_agents: int = 0
    onboarding_agents: int = 0

    # Workload distribution
    average_utilization: float = 0.0
    overloaded_count: int = 0
    idle_count: int = 0

    # Performance indicators
    team_success_rate: float = 0.0
    average_response_time_ms: float = 0.0

    # Collaboration health
    collaboration_score: float = 0.0
    conflict_count: int = 0

    # Issues and risks
    issues: List[Dict[str, Any]] = field(default_factory=list)
    risks: List[Dict[str, Any]] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)

    def add_issue(self, severity: str, description: str, affected_agents: List[str] = None):
        """Add a team issue."""
        self.issues.append({
            "id": str(uuid.uuid4()),
            "severity": severity,
            "description": description,
            "affected_agents": affected_agents or [],
            "created_at": datetime.utcnow().isoformat(),
        })

    def add_risk(self, probability: str, impact: str, description: str):
        """Add a team risk."""
        self.risks.append({
            "id": str(uuid.uuid4()),
            "probability": probability,
            "impact": impact,
            "description": description,
            "created_at": datetime.utcnow().isoformat(),
        })

    def to_dict(self) -> Dict[str, Any]:
        return {
            "team_id": self.team_id,
            "assessed_at": self.assessed_at.isoformat(),
            "overall_status": self.overall_status.value,
            "health_score": self.health_score,
            "total_agents": self.total_agents,
            "active_agents": self.active_agents,
            "onboarding_agents": self.onboarding_agents,
            "average_utilization": self.average_utilization,
            "overloaded_count": self.overloaded_count,
            "idle_count": self.idle_count,
            "team_success_rate": self.team_success_rate,
            "average_response_time_ms": self.average_response_time_ms,
            "collaboration_score": self.collaboration_score,
            "conflict_count": self.conflict_count,
            "issues": self.issues,
            "risks": self.risks,
            "recommendations": self.recommendations,
        }


@dataclass
class OnboardingTask:
    """Task in onboarding workflow."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    category: str = "general"  # general, technical, team, compliance

    # Status
    completed: bool = False
    completed_at: Optional[datetime] = None
    completed_by: Optional[str] = None

    # Requirements
    required: bool = True
    prerequisites: List[str] = field(default_factory=list)

    # Verification
    verification_type: str = "manual"  # manual, automatic, test
    verification_result: Optional[bool] = None

    def complete(self, completed_by: str = None):
        """Mark task as completed."""
        self.completed = True
        self.completed_at = datetime.utcnow()
        self.completed_by = completed_by

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category,
            "completed": self.completed,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "completed_by": self.completed_by,
            "required": self.required,
            "prerequisites": self.prerequisites,
            "verification_type": self.verification_type,
            "verification_result": self.verification_result,
        }


@dataclass
class SkillMatrix:
    """Team skill matrix for matching and planning."""
    team_id: str
    generated_at: datetime = field(default_factory=datetime.utcnow)

    # Skill coverage
    skills: Dict[str, List[str]] = field(default_factory=dict)  # skill -> agent_ids
    skill_levels: Dict[str, Dict[str, SkillLevel]] = field(default_factory=dict)  # skill -> agent -> level

    # Gaps and strengths
    skill_gaps: List[str] = field(default_factory=list)
    skill_strengths: List[str] = field(default_factory=list)

    # Recommendations
    training_needs: List[Dict[str, Any]] = field(default_factory=list)
    hiring_recommendations: List[Dict[str, Any]] = field(default_factory=list)

    def get_agents_with_skill(self, skill: str, min_level: SkillLevel = None) -> List[str]:
        """Get agents with a specific skill."""
        agents = self.skills.get(skill, [])
        if min_level and skill in self.skill_levels:
            level_order = list(SkillLevel)
            min_index = level_order.index(min_level)
            agents = [
                a for a in agents
                if level_order.index(self.skill_levels[skill].get(a, SkillLevel.NOVICE)) >= min_index
            ]
        return agents

    def to_dict(self) -> Dict[str, Any]:
        return {
            "team_id": self.team_id,
            "generated_at": self.generated_at.isoformat(),
            "skills": self.skills,
            "skill_levels": {
                skill: {agent: level.value for agent, level in agents.items()}
                for skill, agents in self.skill_levels.items()
            },
            "skill_gaps": self.skill_gaps,
            "skill_strengths": self.skill_strengths,
            "training_needs": self.training_needs,
            "hiring_recommendations": self.hiring_recommendations,
        }


@dataclass
class CapacityPlan:
    """Capacity planning for agent team."""
    team_id: str
    plan_period: str  # "weekly", "monthly", "quarterly"
    start_date: datetime
    end_date: datetime

    # Current capacity
    current_agents: int = 0
    current_capacity_hours: float = 0.0

    # Projected demand
    projected_tasks: int = 0
    projected_hours_needed: float = 0.0

    # Gap analysis
    capacity_gap: float = 0.0  # positive = surplus, negative = deficit
    gap_percentage: float = 0.0

    # Recommendations
    recommended_hires: int = 0
    recommended_skill_areas: List[str] = field(default_factory=list)

    # Risk factors
    risk_level: str = "low"  # low, medium, high
    risk_factors: List[str] = field(default_factory=list)

    def calculate_gap(self):
        """Calculate capacity gap."""
        self.capacity_gap = self.current_capacity_hours - self.projected_hours_needed
        if self.current_capacity_hours > 0:
            self.gap_percentage = (self.capacity_gap / self.current_capacity_hours) * 100

        # Determine risk level
        if self.gap_percentage < -20:
            self.risk_level = "high"
        elif self.gap_percentage < 0:
            self.risk_level = "medium"
        else:
            self.risk_level = "low"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "team_id": self.team_id,
            "plan_period": self.plan_period,
            "start_date": self.start_date.isoformat(),
            "end_date": self.end_date.isoformat(),
            "current_agents": self.current_agents,
            "current_capacity_hours": self.current_capacity_hours,
            "projected_tasks": self.projected_tasks,
            "projected_hours_needed": self.projected_hours_needed,
            "capacity_gap": self.capacity_gap,
            "gap_percentage": self.gap_percentage,
            "recommended_hires": self.recommended_hires,
            "recommended_skill_areas": self.recommended_skill_areas,
            "risk_level": self.risk_level,
            "risk_factors": self.risk_factors,
        }
