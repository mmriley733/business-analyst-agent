"""
Agent Performance Analytics Engine
Owner: Harper (HR Director Agent)

Comprehensive analytics system for tracking agent productivity,
collaboration patterns, skill development, and team dynamics.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Optional
import statistics
import json


class MetricType(Enum):
    """Types of performance metrics."""
    TASK_COMPLETION = "task_completion"
    RESPONSE_TIME = "response_time"
    QUALITY_SCORE = "quality_score"
    COLLABORATION_INDEX = "collaboration_index"
    SKILL_UTILIZATION = "skill_utilization"
    AVAILABILITY = "availability"
    ERROR_RATE = "error_rate"
    THROUGHPUT = "throughput"
    INNOVATION_INDEX = "innovation_index"
    MENTORSHIP_SCORE = "mentorship_score"


class TimeGranularity(Enum):
    """Time granularity for analytics."""
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"


class TrendDirection(Enum):
    """Direction of metric trends."""
    IMPROVING = "improving"
    STABLE = "stable"
    DECLINING = "declining"
    VOLATILE = "volatile"


class SkillLevel(Enum):
    """Agent skill proficiency levels."""
    NOVICE = "novice"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"
    MASTER = "master"


class CollaborationType(Enum):
    """Types of agent collaboration."""
    DIRECT_ASSISTANCE = "direct_assistance"
    KNOWLEDGE_SHARING = "knowledge_sharing"
    JOINT_TASK = "joint_task"
    MENTORSHIP = "mentorship"
    REVIEW = "review"
    HANDOFF = "handoff"


@dataclass
class PerformanceMetric:
    """Individual performance metric data point."""
    metric_type: MetricType
    agent_id: str
    value: float
    timestamp: datetime = field(default_factory=datetime.now)
    context: dict[str, Any] = field(default_factory=dict)
    tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "metric_type": self.metric_type.value,
            "agent_id": self.agent_id,
            "value": self.value,
            "timestamp": self.timestamp.isoformat(),
            "context": self.context,
            "tags": self.tags,
        }


@dataclass
class AgentProfile:
    """Comprehensive agent profile with skills and history."""
    agent_id: str
    name: str
    role: str
    department: str
    skills: dict[str, SkillLevel] = field(default_factory=dict)
    certifications: list[str] = field(default_factory=list)
    join_date: datetime = field(default_factory=datetime.now)
    manager_id: Optional[str] = None
    team_members: list[str] = field(default_factory=list)
    specializations: list[str] = field(default_factory=list)

    def skill_score(self) -> float:
        """Calculate overall skill score."""
        level_scores = {
            SkillLevel.NOVICE: 1,
            SkillLevel.INTERMEDIATE: 2,
            SkillLevel.ADVANCED: 3,
            SkillLevel.EXPERT: 4,
            SkillLevel.MASTER: 5,
        }
        if not self.skills:
            return 0.0
        total = sum(level_scores[level] for level in self.skills.values())
        return total / len(self.skills)

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "role": self.role,
            "department": self.department,
            "skills": {k: v.value for k, v in self.skills.items()},
            "certifications": self.certifications,
            "join_date": self.join_date.isoformat(),
            "manager_id": self.manager_id,
            "team_members": self.team_members,
            "specializations": self.specializations,
            "skill_score": self.skill_score(),
        }


@dataclass
class CollaborationEvent:
    """Record of collaboration between agents."""
    event_id: str
    collaboration_type: CollaborationType
    initiator_id: str
    participant_ids: list[str]
    task_id: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)
    duration_minutes: float = 0.0
    outcome: str = ""
    effectiveness_score: float = 0.0
    knowledge_transferred: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "collaboration_type": self.collaboration_type.value,
            "initiator_id": self.initiator_id,
            "participant_ids": self.participant_ids,
            "task_id": self.task_id,
            "timestamp": self.timestamp.isoformat(),
            "duration_minutes": self.duration_minutes,
            "outcome": self.outcome,
            "effectiveness_score": self.effectiveness_score,
            "knowledge_transferred": self.knowledge_transferred,
        }


@dataclass
class SkillDevelopment:
    """Track skill development over time."""
    agent_id: str
    skill_name: str
    previous_level: SkillLevel
    current_level: SkillLevel
    transition_date: datetime = field(default_factory=datetime.now)
    evidence: list[str] = field(default_factory=list)
    mentor_id: Optional[str] = None
    training_completed: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "skill_name": self.skill_name,
            "previous_level": self.previous_level.value,
            "current_level": self.current_level.value,
            "transition_date": self.transition_date.isoformat(),
            "evidence": self.evidence,
            "mentor_id": self.mentor_id,
            "training_completed": self.training_completed,
        }


@dataclass
class PerformanceTrend:
    """Trend analysis for performance metrics."""
    metric_type: MetricType
    agent_id: str
    direction: TrendDirection
    change_percentage: float
    period_start: datetime
    period_end: datetime
    data_points: int
    confidence: float
    forecast_next_value: Optional[float] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "metric_type": self.metric_type.value,
            "agent_id": self.agent_id,
            "direction": self.direction.value,
            "change_percentage": self.change_percentage,
            "period_start": self.period_start.isoformat(),
            "period_end": self.period_end.isoformat(),
            "data_points": self.data_points,
            "confidence": self.confidence,
            "forecast_next_value": self.forecast_next_value,
        }


@dataclass
class TeamDynamics:
    """Analysis of team collaboration dynamics."""
    team_id: str
    team_name: str
    member_ids: list[str]
    collaboration_density: float = 0.0  # 0-1 scale
    knowledge_flow_score: float = 0.0
    response_time_avg: float = 0.0
    cross_functional_index: float = 0.0
    bottleneck_agents: list[str] = field(default_factory=list)
    isolated_agents: list[str] = field(default_factory=list)
    top_collaborators: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "team_id": self.team_id,
            "team_name": self.team_name,
            "member_ids": self.member_ids,
            "collaboration_density": self.collaboration_density,
            "knowledge_flow_score": self.knowledge_flow_score,
            "response_time_avg": self.response_time_avg,
            "cross_functional_index": self.cross_functional_index,
            "bottleneck_agents": self.bottleneck_agents,
            "isolated_agents": self.isolated_agents,
            "top_collaborators": self.top_collaborators,
        }


@dataclass
class PerformanceReport:
    """Comprehensive performance report for an agent."""
    agent_id: str
    report_period: tuple[datetime, datetime]
    generated_at: datetime = field(default_factory=datetime.now)
    overall_score: float = 0.0
    metric_scores: dict[MetricType, float] = field(default_factory=dict)
    trends: list[PerformanceTrend] = field(default_factory=list)
    achievements: list[str] = field(default_factory=list)
    improvement_areas: list[str] = field(default_factory=list)
    skill_developments: list[SkillDevelopment] = field(default_factory=list)
    collaboration_summary: dict[str, Any] = field(default_factory=dict)
    recommendations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "report_period": {
                "start": self.report_period[0].isoformat(),
                "end": self.report_period[1].isoformat(),
            },
            "generated_at": self.generated_at.isoformat(),
            "overall_score": self.overall_score,
            "metric_scores": {k.value: v for k, v in self.metric_scores.items()},
            "trends": [t.to_dict() for t in self.trends],
            "achievements": self.achievements,
            "improvement_areas": self.improvement_areas,
            "skill_developments": [s.to_dict() for s in self.skill_developments],
            "collaboration_summary": self.collaboration_summary,
            "recommendations": self.recommendations,
        }


class MetricCalculator:
    """Calculate various performance metrics."""

    def __init__(self):
        self.metric_weights: dict[MetricType, float] = {
            MetricType.TASK_COMPLETION: 0.20,
            MetricType.QUALITY_SCORE: 0.20,
            MetricType.RESPONSE_TIME: 0.15,
            MetricType.COLLABORATION_INDEX: 0.15,
            MetricType.THROUGHPUT: 0.10,
            MetricType.ERROR_RATE: 0.10,
            MetricType.SKILL_UTILIZATION: 0.05,
            MetricType.INNOVATION_INDEX: 0.05,
        }

    def calculate_task_completion_rate(
        self,
        completed_tasks: int,
        total_tasks: int,
        on_time_tasks: int,
    ) -> float:
        """Calculate task completion rate with on-time bonus."""
        if total_tasks == 0:
            return 0.0
        base_rate = completed_tasks / total_tasks
        on_time_bonus = (on_time_tasks / total_tasks) * 0.1 if completed_tasks > 0 else 0
        return min(1.0, base_rate + on_time_bonus)

    def calculate_response_time_score(
        self,
        avg_response_ms: float,
        target_response_ms: float,
    ) -> float:
        """Calculate response time score (lower is better, normalized to 0-1)."""
        if avg_response_ms <= 0:
            return 1.0
        ratio = target_response_ms / avg_response_ms
        return min(1.0, ratio)

    def calculate_quality_score(
        self,
        success_rate: float,
        defect_rate: float,
        rework_rate: float,
    ) -> float:
        """Calculate quality score from multiple factors."""
        # Success rate contributes 50%, low defects 30%, low rework 20%
        defect_score = 1.0 - min(1.0, defect_rate)
        rework_score = 1.0 - min(1.0, rework_rate)
        return (success_rate * 0.5) + (defect_score * 0.3) + (rework_score * 0.2)

    def calculate_collaboration_index(
        self,
        collaboration_events: list[CollaborationEvent],
        agent_id: str,
    ) -> float:
        """Calculate collaboration index based on events."""
        if not collaboration_events:
            return 0.0

        relevant_events = [
            e for e in collaboration_events
            if e.initiator_id == agent_id or agent_id in e.participant_ids
        ]

        if not relevant_events:
            return 0.0

        # Calculate based on quantity, quality, and diversity
        quantity_score = min(1.0, len(relevant_events) / 20)
        quality_score = statistics.mean([e.effectiveness_score for e in relevant_events])

        unique_collaborators = set()
        for event in relevant_events:
            if event.initiator_id != agent_id:
                unique_collaborators.add(event.initiator_id)
            unique_collaborators.update(
                p for p in event.participant_ids if p != agent_id
            )
        diversity_score = min(1.0, len(unique_collaborators) / 10)

        return (quantity_score * 0.3) + (quality_score * 0.5) + (diversity_score * 0.2)

    def calculate_overall_score(
        self,
        metric_scores: dict[MetricType, float],
    ) -> float:
        """Calculate weighted overall performance score."""
        total_weight = 0.0
        weighted_sum = 0.0

        for metric_type, score in metric_scores.items():
            weight = self.metric_weights.get(metric_type, 0.1)
            weighted_sum += score * weight
            total_weight += weight

        return weighted_sum / total_weight if total_weight > 0 else 0.0


class TrendAnalyzer:
    """Analyze performance trends over time."""

    def __init__(self, min_data_points: int = 5):
        self.min_data_points = min_data_points

    def analyze_trend(
        self,
        metrics: list[PerformanceMetric],
    ) -> Optional[PerformanceTrend]:
        """Analyze trend from a series of metrics."""
        if len(metrics) < self.min_data_points:
            return None

        # Sort by timestamp
        sorted_metrics = sorted(metrics, key=lambda m: m.timestamp)
        values = [m.value for m in sorted_metrics]

        # Calculate trend direction
        direction, change_pct = self._calculate_direction(values)

        # Calculate confidence based on consistency
        confidence = self._calculate_confidence(values, direction)

        # Simple linear forecast
        forecast = self._forecast_next(values) if confidence > 0.5 else None

        return PerformanceTrend(
            metric_type=sorted_metrics[0].metric_type,
            agent_id=sorted_metrics[0].agent_id,
            direction=direction,
            change_percentage=change_pct,
            period_start=sorted_metrics[0].timestamp,
            period_end=sorted_metrics[-1].timestamp,
            data_points=len(metrics),
            confidence=confidence,
            forecast_next_value=forecast,
        )

    def _calculate_direction(
        self,
        values: list[float],
    ) -> tuple[TrendDirection, float]:
        """Calculate trend direction and change percentage."""
        if len(values) < 2:
            return TrendDirection.STABLE, 0.0

        first_half_avg = statistics.mean(values[:len(values)//2])
        second_half_avg = statistics.mean(values[len(values)//2:])

        if first_half_avg == 0:
            change_pct = 100.0 if second_half_avg > 0 else 0.0
        else:
            change_pct = ((second_half_avg - first_half_avg) / first_half_avg) * 100

        # Check volatility
        if len(values) >= 3:
            try:
                stdev = statistics.stdev(values)
                mean = statistics.mean(values)
                cv = stdev / mean if mean != 0 else 0
                if cv > 0.3:  # High coefficient of variation
                    return TrendDirection.VOLATILE, change_pct
            except statistics.StatisticsError:
                pass

        if change_pct > 5:
            return TrendDirection.IMPROVING, change_pct
        elif change_pct < -5:
            return TrendDirection.DECLINING, change_pct
        else:
            return TrendDirection.STABLE, change_pct

    def _calculate_confidence(
        self,
        values: list[float],
        direction: TrendDirection,
    ) -> float:
        """Calculate confidence in the trend analysis."""
        if len(values) < 3:
            return 0.3

        # More data points = higher confidence
        data_confidence = min(1.0, len(values) / 20)

        # Lower volatility = higher confidence
        try:
            stdev = statistics.stdev(values)
            mean = statistics.mean(values)
            cv = stdev / mean if mean != 0 else 0
            volatility_confidence = max(0.0, 1.0 - cv)
        except statistics.StatisticsError:
            volatility_confidence = 0.5

        return (data_confidence * 0.4) + (volatility_confidence * 0.6)

    def _forecast_next(self, values: list[float]) -> float:
        """Simple linear extrapolation forecast."""
        if len(values) < 2:
            return values[-1] if values else 0.0

        # Calculate average change
        changes = [values[i+1] - values[i] for i in range(len(values)-1)]
        avg_change = statistics.mean(changes)

        return values[-1] + avg_change


class CollaborationAnalyzer:
    """Analyze collaboration patterns between agents."""

    def analyze_team_dynamics(
        self,
        team_id: str,
        team_name: str,
        member_ids: list[str],
        collaboration_events: list[CollaborationEvent],
    ) -> TeamDynamics:
        """Analyze team collaboration dynamics."""
        # Filter events for this team
        team_events = [
            e for e in collaboration_events
            if e.initiator_id in member_ids or
            any(p in member_ids for p in e.participant_ids)
        ]

        # Calculate collaboration density (actual / possible connections)
        possible_connections = len(member_ids) * (len(member_ids) - 1) / 2
        actual_connections = self._count_unique_connections(team_events, member_ids)
        density = actual_connections / possible_connections if possible_connections > 0 else 0.0

        # Calculate knowledge flow score
        knowledge_events = [
            e for e in team_events
            if e.collaboration_type in [
                CollaborationType.KNOWLEDGE_SHARING,
                CollaborationType.MENTORSHIP,
            ]
        ]
        knowledge_flow = len(knowledge_events) / len(team_events) if team_events else 0.0

        # Calculate average response time
        response_times = [e.duration_minutes for e in team_events if e.duration_minutes > 0]
        avg_response = statistics.mean(response_times) if response_times else 0.0

        # Identify bottlenecks (agents involved in too many events)
        event_counts = self._count_agent_events(team_events, member_ids)
        avg_events = statistics.mean(event_counts.values()) if event_counts else 0
        bottlenecks = [
            agent for agent, count in event_counts.items()
            if count > avg_events * 2
        ]

        # Identify isolated agents
        isolated = [
            agent for agent in member_ids
            if event_counts.get(agent, 0) < avg_events * 0.25
        ]

        # Top collaborators
        sorted_agents = sorted(
            event_counts.items(),
            key=lambda x: x[1],
            reverse=True,
        )
        top_collaborators = [agent for agent, _ in sorted_agents[:3]]

        return TeamDynamics(
            team_id=team_id,
            team_name=team_name,
            member_ids=member_ids,
            collaboration_density=density,
            knowledge_flow_score=knowledge_flow,
            response_time_avg=avg_response,
            cross_functional_index=0.0,  # Would need department data
            bottleneck_agents=bottlenecks,
            isolated_agents=isolated,
            top_collaborators=top_collaborators,
        )

    def _count_unique_connections(
        self,
        events: list[CollaborationEvent],
        member_ids: list[str],
    ) -> int:
        """Count unique agent-to-agent connections."""
        connections = set()
        for event in events:
            if event.initiator_id in member_ids:
                for participant in event.participant_ids:
                    if participant in member_ids and participant != event.initiator_id:
                        pair = tuple(sorted([event.initiator_id, participant]))
                        connections.add(pair)
        return len(connections)

    def _count_agent_events(
        self,
        events: list[CollaborationEvent],
        member_ids: list[str],
    ) -> dict[str, int]:
        """Count events per agent."""
        counts: dict[str, int] = {agent: 0 for agent in member_ids}
        for event in events:
            if event.initiator_id in counts:
                counts[event.initiator_id] += 1
            for participant in event.participant_ids:
                if participant in counts:
                    counts[participant] += 1
        return counts


class SkillTracker:
    """Track and analyze skill development."""

    def __init__(self):
        self.level_progression = [
            SkillLevel.NOVICE,
            SkillLevel.INTERMEDIATE,
            SkillLevel.ADVANCED,
            SkillLevel.EXPERT,
            SkillLevel.MASTER,
        ]

    def record_skill_progression(
        self,
        agent: AgentProfile,
        skill_name: str,
        new_level: SkillLevel,
        evidence: list[str],
        mentor_id: Optional[str] = None,
        training: Optional[list[str]] = None,
    ) -> Optional[SkillDevelopment]:
        """Record a skill level progression."""
        current_level = agent.skills.get(skill_name, SkillLevel.NOVICE)

        # Validate progression (can't skip levels)
        current_idx = self.level_progression.index(current_level)
        new_idx = self.level_progression.index(new_level)

        if new_idx <= current_idx:
            return None  # Not a progression

        if new_idx > current_idx + 1:
            return None  # Can't skip levels

        development = SkillDevelopment(
            agent_id=agent.agent_id,
            skill_name=skill_name,
            previous_level=current_level,
            current_level=new_level,
            evidence=evidence,
            mentor_id=mentor_id,
            training_completed=training or [],
        )

        # Update agent profile
        agent.skills[skill_name] = new_level

        return development

    def identify_skill_gaps(
        self,
        agent: AgentProfile,
        required_skills: dict[str, SkillLevel],
    ) -> dict[str, tuple[SkillLevel, SkillLevel]]:
        """Identify gaps between current and required skill levels."""
        gaps: dict[str, tuple[SkillLevel, SkillLevel]] = {}

        for skill, required_level in required_skills.items():
            current_level = agent.skills.get(skill, SkillLevel.NOVICE)
            current_idx = self.level_progression.index(current_level)
            required_idx = self.level_progression.index(required_level)

            if current_idx < required_idx:
                gaps[skill] = (current_level, required_level)

        return gaps

    def recommend_training(
        self,
        skill_gaps: dict[str, tuple[SkillLevel, SkillLevel]],
    ) -> list[str]:
        """Recommend training based on skill gaps."""
        recommendations = []

        for skill, (current, required) in skill_gaps.items():
            gap_size = (
                self.level_progression.index(required) -
                self.level_progression.index(current)
            )

            if gap_size == 1:
                recommendations.append(
                    f"Take intermediate course on {skill} to advance from "
                    f"{current.value} to {required.value}"
                )
            elif gap_size >= 2:
                recommendations.append(
                    f"Enroll in comprehensive {skill} training program "
                    f"({gap_size} levels to advance)"
                )
                recommendations.append(
                    f"Consider mentorship from {skill} expert"
                )

        return recommendations


class AgentAnalyticsEngine:
    """Main engine for agent performance analytics."""

    def __init__(self):
        self.profiles: dict[str, AgentProfile] = {}
        self.metrics: list[PerformanceMetric] = []
        self.collaboration_events: list[CollaborationEvent] = []
        self.skill_developments: list[SkillDevelopment] = []

        self.metric_calculator = MetricCalculator()
        self.trend_analyzer = TrendAnalyzer()
        self.collaboration_analyzer = CollaborationAnalyzer()
        self.skill_tracker = SkillTracker()

    def register_agent(self, profile: AgentProfile) -> None:
        """Register an agent profile."""
        self.profiles[profile.agent_id] = profile

    def record_metric(self, metric: PerformanceMetric) -> None:
        """Record a performance metric."""
        self.metrics.append(metric)

    def record_collaboration(self, event: CollaborationEvent) -> None:
        """Record a collaboration event."""
        self.collaboration_events.append(event)

    def get_agent_metrics(
        self,
        agent_id: str,
        metric_type: Optional[MetricType] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> list[PerformanceMetric]:
        """Get metrics for an agent with optional filtering."""
        filtered = [m for m in self.metrics if m.agent_id == agent_id]

        if metric_type:
            filtered = [m for m in filtered if m.metric_type == metric_type]

        if start_date:
            filtered = [m for m in filtered if m.timestamp >= start_date]

        if end_date:
            filtered = [m for m in filtered if m.timestamp <= end_date]

        return filtered

    def generate_performance_report(
        self,
        agent_id: str,
        period_days: int = 30,
    ) -> Optional[PerformanceReport]:
        """Generate comprehensive performance report for an agent."""
        if agent_id not in self.profiles:
            return None

        profile = self.profiles[agent_id]
        end_date = datetime.now()
        start_date = end_date - timedelta(days=period_days)

        # Get metrics for the period
        period_metrics = self.get_agent_metrics(
            agent_id,
            start_date=start_date,
            end_date=end_date,
        )

        # Calculate scores per metric type
        metric_scores: dict[MetricType, float] = {}
        for metric_type in MetricType:
            type_metrics = [m for m in period_metrics if m.metric_type == metric_type]
            if type_metrics:
                metric_scores[metric_type] = statistics.mean([m.value for m in type_metrics])

        # Calculate overall score
        overall_score = self.metric_calculator.calculate_overall_score(metric_scores)

        # Analyze trends
        trends = []
        for metric_type in MetricType:
            type_metrics = [m for m in period_metrics if m.metric_type == metric_type]
            trend = self.trend_analyzer.analyze_trend(type_metrics)
            if trend:
                trends.append(trend)

        # Get collaboration summary
        agent_collaborations = [
            e for e in self.collaboration_events
            if e.initiator_id == agent_id or agent_id in e.participant_ids
        ]
        collab_summary = {
            "total_events": len(agent_collaborations),
            "as_initiator": len([e for e in agent_collaborations if e.initiator_id == agent_id]),
            "avg_effectiveness": statistics.mean(
                [e.effectiveness_score for e in agent_collaborations]
            ) if agent_collaborations else 0.0,
        }

        # Get skill developments
        skill_devs = [
            s for s in self.skill_developments
            if s.agent_id == agent_id and s.transition_date >= start_date
        ]

        # Generate achievements and improvement areas
        achievements = self._identify_achievements(metric_scores, trends)
        improvement_areas = self._identify_improvements(metric_scores, trends)

        # Generate recommendations
        recommendations = self._generate_recommendations(
            profile, metric_scores, trends, improvement_areas
        )

        return PerformanceReport(
            agent_id=agent_id,
            report_period=(start_date, end_date),
            overall_score=overall_score,
            metric_scores=metric_scores,
            trends=trends,
            achievements=achievements,
            improvement_areas=improvement_areas,
            skill_developments=skill_devs,
            collaboration_summary=collab_summary,
            recommendations=recommendations,
        )

    def _identify_achievements(
        self,
        metric_scores: dict[MetricType, float],
        trends: list[PerformanceTrend],
    ) -> list[str]:
        """Identify notable achievements."""
        achievements = []

        # High scores
        for metric_type, score in metric_scores.items():
            if score >= 0.9:
                achievements.append(f"Outstanding {metric_type.value}: {score:.0%}")
            elif score >= 0.8:
                achievements.append(f"Excellent {metric_type.value}: {score:.0%}")

        # Improving trends
        for trend in trends:
            if trend.direction == TrendDirection.IMPROVING and trend.change_percentage > 10:
                achievements.append(
                    f"Significant improvement in {trend.metric_type.value}: "
                    f"+{trend.change_percentage:.1f}%"
                )

        return achievements

    def _identify_improvements(
        self,
        metric_scores: dict[MetricType, float],
        trends: list[PerformanceTrend],
    ) -> list[str]:
        """Identify areas needing improvement."""
        improvements = []

        # Low scores
        for metric_type, score in metric_scores.items():
            if score < 0.5:
                improvements.append(f"Needs attention: {metric_type.value} ({score:.0%})")
            elif score < 0.7:
                improvements.append(f"Room for growth: {metric_type.value} ({score:.0%})")

        # Declining trends
        for trend in trends:
            if trend.direction == TrendDirection.DECLINING and trend.change_percentage < -10:
                improvements.append(
                    f"Declining {trend.metric_type.value}: {trend.change_percentage:.1f}%"
                )

        return improvements

    def _generate_recommendations(
        self,
        profile: AgentProfile,
        metric_scores: dict[MetricType, float],
        trends: list[PerformanceTrend],
        improvement_areas: list[str],
    ) -> list[str]:
        """Generate actionable recommendations."""
        recommendations = []

        # Based on low collaboration
        collab_score = metric_scores.get(MetricType.COLLABORATION_INDEX, 0)
        if collab_score < 0.5:
            recommendations.append(
                "Increase participation in cross-team initiatives"
            )
            recommendations.append(
                "Consider mentoring junior agents to improve collaboration index"
            )

        # Based on declining quality
        quality_score = metric_scores.get(MetricType.QUALITY_SCORE, 0)
        if quality_score < 0.7:
            recommendations.append(
                "Focus on code review participation to improve quality awareness"
            )
            recommendations.append(
                "Consider pair programming sessions for complex tasks"
            )

        # Based on response time
        response_score = metric_scores.get(MetricType.RESPONSE_TIME, 0)
        if response_score < 0.6:
            recommendations.append(
                "Optimize task prioritization to improve response times"
            )

        # General skill development
        if profile.skill_score() < 3.0:
            recommendations.append(
                "Pursue advanced certifications in primary skill areas"
            )

        return recommendations

    def get_team_analytics(
        self,
        team_id: str,
        team_name: str,
        member_ids: list[str],
    ) -> TeamDynamics:
        """Get team-level analytics."""
        return self.collaboration_analyzer.analyze_team_dynamics(
            team_id=team_id,
            team_name=team_name,
            member_ids=member_ids,
            collaboration_events=self.collaboration_events,
        )

    def get_leaderboard(
        self,
        metric_type: MetricType,
        top_n: int = 10,
        period_days: int = 30,
    ) -> list[tuple[str, float]]:
        """Get top performers for a specific metric."""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=period_days)

        agent_scores: dict[str, list[float]] = {}

        for metric in self.metrics:
            if (
                metric.metric_type == metric_type and
                metric.timestamp >= start_date and
                metric.timestamp <= end_date
            ):
                if metric.agent_id not in agent_scores:
                    agent_scores[metric.agent_id] = []
                agent_scores[metric.agent_id].append(metric.value)

        # Calculate averages
        averages = [
            (agent_id, statistics.mean(scores))
            for agent_id, scores in agent_scores.items()
            if scores
        ]

        # Sort and return top N
        averages.sort(key=lambda x: x[1], reverse=True)
        return averages[:top_n]

    def export_analytics(self, format: str = "json") -> str:
        """Export all analytics data."""
        data = {
            "profiles": [p.to_dict() for p in self.profiles.values()],
            "metrics": [m.to_dict() for m in self.metrics],
            "collaboration_events": [e.to_dict() for e in self.collaboration_events],
            "skill_developments": [s.to_dict() for s in self.skill_developments],
            "generated_at": datetime.now().isoformat(),
        }

        if format == "json":
            return json.dumps(data, indent=2)
        else:
            return json.dumps(data)


# Global instance
agent_analytics_engine = AgentAnalyticsEngine()
