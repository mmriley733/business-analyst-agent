"""
Automated Skill Gap Analysis Engine
Owner: Harper (HR Director Agent)

Identify skill gaps in the team and recommend training or new agent capabilities
with competency frameworks, gap detection, and development roadmaps.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple
import uuid


class SkillCategory(Enum):
    """Categories of skills."""
    TECHNICAL = "technical"
    DOMAIN = "domain"
    SOFT = "soft"
    LEADERSHIP = "leadership"
    TOOL = "tool"
    PROCESS = "process"


class ProficiencyLevel(Enum):
    """Proficiency levels for skills."""
    NONE = 0
    BEGINNER = 1
    INTERMEDIATE = 2
    ADVANCED = 3
    EXPERT = 4


class GapSeverity(Enum):
    """Severity of skill gaps."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class TrainingType(Enum):
    """Types of training recommendations."""
    COURSE = "course"
    WORKSHOP = "workshop"
    MENTORSHIP = "mentorship"
    CERTIFICATION = "certification"
    DOCUMENTATION = "documentation"
    PRACTICE = "practice"
    SHADOWING = "shadowing"


@dataclass
class Skill:
    """A skill in the competency framework."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    category: SkillCategory = SkillCategory.TECHNICAL
    related_skills: List[str] = field(default_factory=list)
    prerequisites: List[str] = field(default_factory=list)
    resources: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category.value,
            "related_skills": self.related_skills,
        }


@dataclass
class SkillAssessment:
    """An assessment of an agent's skill level."""
    skill_id: str = ""
    skill_name: str = ""
    current_level: ProficiencyLevel = ProficiencyLevel.NONE
    target_level: ProficiencyLevel = ProficiencyLevel.INTERMEDIATE
    assessed_at: datetime = field(default_factory=datetime.now)
    evidence: List[str] = field(default_factory=list)
    notes: str = ""

    @property
    def gap(self) -> int:
        """Calculate the proficiency gap."""
        return max(0, self.target_level.value - self.current_level.value)

    @property
    def has_gap(self) -> bool:
        return self.gap > 0


@dataclass
class AgentProfile:
    """A profile of an agent's skills."""
    agent_id: str = ""
    agent_name: str = ""
    role: str = ""
    assessments: Dict[str, SkillAssessment] = field(default_factory=dict)
    strengths: List[str] = field(default_factory=list)
    development_areas: List[str] = field(default_factory=list)
    updated_at: datetime = field(default_factory=datetime.now)

    def add_assessment(self, assessment: SkillAssessment) -> None:
        """Add or update a skill assessment."""
        self.assessments[assessment.skill_id] = assessment
        self.updated_at = datetime.now()

    def get_gaps(self) -> List[SkillAssessment]:
        """Get all skills with gaps."""
        return [a for a in self.assessments.values() if a.has_gap]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "role": self.role,
            "skill_count": len(self.assessments),
            "gap_count": len(self.get_gaps()),
            "strengths": self.strengths,
            "development_areas": self.development_areas,
        }


@dataclass
class SkillGap:
    """An identified skill gap."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    skill_id: str = ""
    skill_name: str = ""
    agent_ids: List[str] = field(default_factory=list)
    severity: GapSeverity = GapSeverity.MEDIUM
    current_coverage: float = 0.0
    target_coverage: float = 1.0
    business_impact: str = ""
    identified_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "skill_name": self.skill_name,
            "severity": self.severity.value,
            "affected_agents": len(self.agent_ids),
            "current_coverage": self.current_coverage,
            "target_coverage": self.target_coverage,
            "business_impact": self.business_impact,
        }


@dataclass
class TrainingRecommendation:
    """A training recommendation for a skill gap."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    skill_id: str = ""
    skill_name: str = ""
    training_type: TrainingType = TrainingType.COURSE
    title: str = ""
    description: str = ""
    provider: str = ""
    duration_hours: float = 0.0
    cost: float = 0.0
    effectiveness_score: float = 0.0
    recommended_for: List[str] = field(default_factory=list)
    url: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "skill_name": self.skill_name,
            "training_type": self.training_type.value,
            "title": self.title,
            "description": self.description,
            "duration_hours": self.duration_hours,
            "effectiveness_score": self.effectiveness_score,
        }


@dataclass
class DevelopmentRoadmap:
    """A skill development roadmap for an agent."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    agent_id: str = ""
    agent_name: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    milestones: List[Dict[str, Any]] = field(default_factory=list)
    target_date: Optional[datetime] = None
    progress: float = 0.0

    def add_milestone(
        self,
        skill_name: str,
        target_level: ProficiencyLevel,
        training: TrainingRecommendation,
        target_date: datetime,
    ) -> None:
        """Add a milestone to the roadmap."""
        self.milestones.append({
            "skill_name": skill_name,
            "target_level": target_level.value,
            "training": training.to_dict(),
            "target_date": target_date.isoformat(),
            "completed": False,
        })

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "agent_name": self.agent_name,
            "milestone_count": len(self.milestones),
            "progress": self.progress,
            "target_date": self.target_date.isoformat() if self.target_date else None,
        }


class CompetencyFramework:
    """Manages the competency framework."""

    def __init__(self):
        self._skills: Dict[str, Skill] = {}
        self._by_category: Dict[SkillCategory, Set[str]] = {
            cat: set() for cat in SkillCategory
        }
        self._role_requirements: Dict[str, Dict[str, ProficiencyLevel]] = {}

    def add_skill(self, skill: Skill) -> Skill:
        """Add a skill to the framework."""
        self._skills[skill.id] = skill
        self._by_category[skill.category].add(skill.id)
        return skill

    def get_skill(self, skill_id: str) -> Optional[Skill]:
        """Get a skill by ID."""
        return self._skills.get(skill_id)

    def get_by_category(self, category: SkillCategory) -> List[Skill]:
        """Get skills by category."""
        return [
            self._skills[sid]
            for sid in self._by_category.get(category, set())
        ]

    def set_role_requirements(
        self,
        role: str,
        requirements: Dict[str, ProficiencyLevel]
    ) -> None:
        """Set skill requirements for a role."""
        self._role_requirements[role] = requirements

    def get_role_requirements(self, role: str) -> Dict[str, ProficiencyLevel]:
        """Get skill requirements for a role."""
        return self._role_requirements.get(role, {})

    def get_all_skills(self) -> List[Skill]:
        """Get all skills."""
        return list(self._skills.values())


class SkillInventory:
    """Manages agent skill inventories."""

    def __init__(self):
        self._profiles: Dict[str, AgentProfile] = {}

    def get_profile(self, agent_id: str) -> Optional[AgentProfile]:
        """Get an agent's profile."""
        return self._profiles.get(agent_id)

    def create_profile(
        self,
        agent_id: str,
        agent_name: str,
        role: str
    ) -> AgentProfile:
        """Create a new agent profile."""
        profile = AgentProfile(
            agent_id=agent_id,
            agent_name=agent_name,
            role=role,
        )
        self._profiles[agent_id] = profile
        return profile

    def assess_skill(
        self,
        agent_id: str,
        skill_id: str,
        skill_name: str,
        current_level: ProficiencyLevel,
        target_level: ProficiencyLevel,
        evidence: Optional[List[str]] = None,
    ) -> Optional[SkillAssessment]:
        """Assess an agent's skill level."""
        profile = self._profiles.get(agent_id)
        if not profile:
            return None

        assessment = SkillAssessment(
            skill_id=skill_id,
            skill_name=skill_name,
            current_level=current_level,
            target_level=target_level,
            evidence=evidence or [],
        )

        profile.add_assessment(assessment)
        return assessment

    def get_team_coverage(self, skill_id: str) -> Tuple[int, int]:
        """Get team coverage for a skill (agents with skill, total agents)."""
        total = len(self._profiles)
        with_skill = sum(
            1 for p in self._profiles.values()
            if skill_id in p.assessments and
               p.assessments[skill_id].current_level.value >= ProficiencyLevel.INTERMEDIATE.value
        )
        return with_skill, total


class GapDetector:
    """Detects skill gaps in the team."""

    def __init__(self, framework: CompetencyFramework, inventory: SkillInventory):
        self._framework = framework
        self._inventory = inventory

    def detect_individual_gaps(self, agent_id: str) -> List[SkillGap]:
        """Detect gaps for an individual agent."""
        profile = self._inventory.get_profile(agent_id)
        if not profile:
            return []

        gaps = []
        role_requirements = self._framework.get_role_requirements(profile.role)

        for skill_id, required_level in role_requirements.items():
            assessment = profile.assessments.get(skill_id)
            current_level = assessment.current_level if assessment else ProficiencyLevel.NONE
            skill = self._framework.get_skill(skill_id)

            if current_level.value < required_level.value:
                gap_size = required_level.value - current_level.value
                severity = self._calculate_severity(gap_size)

                gaps.append(SkillGap(
                    skill_id=skill_id,
                    skill_name=skill.name if skill else skill_id,
                    agent_ids=[agent_id],
                    severity=severity,
                    current_coverage=current_level.value / 4,
                    target_coverage=required_level.value / 4,
                ))

        return gaps

    def detect_team_gaps(self) -> List[SkillGap]:
        """Detect gaps across the entire team."""
        gaps = []
        all_skills = self._framework.get_all_skills()

        for skill in all_skills:
            with_skill, total = self._inventory.get_team_coverage(skill.id)

            if total == 0:
                continue

            coverage = with_skill / total
            if coverage < 0.5:  # Less than 50% coverage
                affected = [
                    p.agent_id for p in self._inventory._profiles.values()
                    if skill.id not in p.assessments or
                       p.assessments[skill.id].current_level.value < ProficiencyLevel.INTERMEDIATE.value
                ]

                severity = GapSeverity.CRITICAL if coverage < 0.2 else \
                          GapSeverity.HIGH if coverage < 0.3 else \
                          GapSeverity.MEDIUM

                gaps.append(SkillGap(
                    skill_id=skill.id,
                    skill_name=skill.name,
                    agent_ids=affected,
                    severity=severity,
                    current_coverage=coverage,
                    target_coverage=0.7,
                    business_impact=f"Only {int(coverage * 100)}% of team has {skill.name} skills",
                ))

        return sorted(gaps, key=lambda g: g.severity.value)

    def _calculate_severity(self, gap_size: int) -> GapSeverity:
        """Calculate gap severity based on size."""
        if gap_size >= 3:
            return GapSeverity.CRITICAL
        elif gap_size >= 2:
            return GapSeverity.HIGH
        elif gap_size >= 1:
            return GapSeverity.MEDIUM
        else:
            return GapSeverity.LOW


class TrainingRecommender:
    """Recommends training for skill gaps."""

    def __init__(self):
        self._training_catalog: List[TrainingRecommendation] = []
        self._initialize_catalog()

    def _initialize_catalog(self):
        """Initialize training catalog with sample data."""
        self._training_catalog = [
            TrainingRecommendation(
                skill_id="python",
                skill_name="Python Programming",
                training_type=TrainingType.COURSE,
                title="Advanced Python Development",
                description="Comprehensive Python course covering advanced topics",
                provider="Internal",
                duration_hours=40,
                effectiveness_score=0.85,
            ),
            TrainingRecommendation(
                skill_id="security",
                skill_name="Security",
                training_type=TrainingType.CERTIFICATION,
                title="Security Fundamentals Certification",
                description="Industry-recognized security certification",
                provider="External",
                duration_hours=80,
                effectiveness_score=0.9,
            ),
            TrainingRecommendation(
                skill_id="cloud",
                skill_name="Cloud Infrastructure",
                training_type=TrainingType.WORKSHOP,
                title="Cloud Architecture Workshop",
                description="Hands-on cloud infrastructure workshop",
                provider="Internal",
                duration_hours=16,
                effectiveness_score=0.8,
            ),
        ]

    def recommend(self, gap: SkillGap) -> List[TrainingRecommendation]:
        """Recommend training for a skill gap."""
        recommendations = []

        for training in self._training_catalog:
            if training.skill_id == gap.skill_id or \
               training.skill_name.lower() in gap.skill_name.lower():
                training.recommended_for = gap.agent_ids
                recommendations.append(training)

        # Sort by effectiveness
        recommendations.sort(key=lambda t: t.effectiveness_score, reverse=True)
        return recommendations

    def get_new_capability_suggestions(self, gaps: List[SkillGap]) -> List[Dict[str, Any]]:
        """Suggest new agent capabilities based on gaps."""
        suggestions = []

        critical_gaps = [g for g in gaps if g.severity == GapSeverity.CRITICAL]

        for gap in critical_gaps:
            suggestions.append({
                "type": "new_agent",
                "skill": gap.skill_name,
                "reason": f"Critical skill gap with only {int(gap.current_coverage * 100)}% coverage",
                "recommendation": f"Consider adding a specialized {gap.skill_name} agent",
            })

        return suggestions


class RoadmapGenerator:
    """Generates skill development roadmaps."""

    def __init__(self, recommender: TrainingRecommender):
        self._recommender = recommender

    def generate(
        self,
        profile: AgentProfile,
        gaps: List[SkillGap],
    ) -> DevelopmentRoadmap:
        """Generate a development roadmap for an agent."""
        roadmap = DevelopmentRoadmap(
            agent_id=profile.agent_id,
            agent_name=profile.agent_name,
        )

        # Sort gaps by severity
        sorted_gaps = sorted(gaps, key=lambda g: g.severity.value)

        for gap in sorted_gaps:
            recommendations = self._recommender.recommend(gap)
            if recommendations:
                best_training = recommendations[0]

                # Calculate target date based on training duration
                from datetime import timedelta
                target_date = datetime.now() + timedelta(hours=best_training.duration_hours * 2)

                roadmap.add_milestone(
                    skill_name=gap.skill_name,
                    target_level=ProficiencyLevel.INTERMEDIATE,
                    training=best_training,
                    target_date=target_date,
                )

        return roadmap


class SkillGapAnalyzer:
    """
    Main skill gap analysis engine.

    Features:
    - Competency framework management
    - Skill inventory tracking
    - Gap detection (individual and team)
    - Training recommendations
    - Development roadmap generation
    """

    def __init__(self):
        self.framework = CompetencyFramework()
        self.inventory = SkillInventory()
        self.detector = GapDetector(self.framework, self.inventory)
        self.recommender = TrainingRecommender()
        self.roadmap_generator = RoadmapGenerator(self.recommender)
        self._initialize_framework()

    def _initialize_framework(self):
        """Initialize with sample competency data."""
        skills = [
            Skill(name="Python Programming", category=SkillCategory.TECHNICAL),
            Skill(name="Security Analysis", category=SkillCategory.TECHNICAL),
            Skill(name="Cloud Infrastructure", category=SkillCategory.TECHNICAL),
            Skill(name="Code Review", category=SkillCategory.PROCESS),
            Skill(name="Testing", category=SkillCategory.TECHNICAL),
            Skill(name="Documentation", category=SkillCategory.PROCESS),
            Skill(name="Communication", category=SkillCategory.SOFT),
            Skill(name="Problem Solving", category=SkillCategory.SOFT),
        ]

        for skill in skills:
            self.framework.add_skill(skill)

        # Set role requirements
        self.framework.set_role_requirements("developer", {
            skills[0].id: ProficiencyLevel.ADVANCED,
            skills[3].id: ProficiencyLevel.INTERMEDIATE,
            skills[4].id: ProficiencyLevel.INTERMEDIATE,
        })

    def analyze_agent(self, agent_id: str) -> Dict[str, Any]:
        """Perform full gap analysis for an agent."""
        profile = self.inventory.get_profile(agent_id)
        if not profile:
            return {"error": "Agent profile not found"}

        gaps = self.detector.detect_individual_gaps(agent_id)

        recommendations = []
        for gap in gaps:
            recs = self.recommender.recommend(gap)
            recommendations.extend([r.to_dict() for r in recs])

        roadmap = self.roadmap_generator.generate(profile, gaps)

        return {
            "agent": profile.to_dict(),
            "gaps": [g.to_dict() for g in gaps],
            "recommendations": recommendations,
            "roadmap": roadmap.to_dict(),
        }

    def analyze_team(self) -> Dict[str, Any]:
        """Perform full gap analysis for the team."""
        gaps = self.detector.detect_team_gaps()
        capability_suggestions = self.recommender.get_new_capability_suggestions(gaps)

        return {
            "team_size": len(self.inventory._profiles),
            "gaps": [g.to_dict() for g in gaps],
            "critical_gaps": len([g for g in gaps if g.severity == GapSeverity.CRITICAL]),
            "capability_suggestions": capability_suggestions,
        }

    def create_agent_profile(
        self,
        agent_id: str,
        agent_name: str,
        role: str,
    ) -> Dict[str, Any]:
        """Create an agent profile."""
        profile = self.inventory.create_profile(agent_id, agent_name, role)
        return profile.to_dict()

    def assess_agent_skill(
        self,
        agent_id: str,
        skill_name: str,
        current_level: int,
        target_level: int,
    ) -> Dict[str, Any]:
        """Assess an agent's skill."""
        # Find skill by name
        skill = next(
            (s for s in self.framework.get_all_skills()
             if s.name.lower() == skill_name.lower()),
            None
        )

        if not skill:
            return {"error": f"Skill '{skill_name}' not found"}

        assessment = self.inventory.assess_skill(
            agent_id=agent_id,
            skill_id=skill.id,
            skill_name=skill.name,
            current_level=ProficiencyLevel(current_level),
            target_level=ProficiencyLevel(target_level),
        )

        if not assessment:
            return {"error": "Agent profile not found"}

        return {
            "skill": skill.name,
            "current_level": assessment.current_level.name,
            "target_level": assessment.target_level.name,
            "gap": assessment.gap,
        }


# Global instance
skill_gap_analyzer = SkillGapAnalyzer()
