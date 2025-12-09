"""
Skill Matching
Owner: Harper (HR Director Agent)

Skill management and matching for agent assignments.
"""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from .models import (
    AgentProfile,
    Skill,
    SkillLevel,
    SkillMatrix,
)

logger = logging.getLogger(__name__)


class SkillMatcher:
    """
    Manages skills and matches agents to tasks.

    Features:
    - Skill inventory management
    - Task-to-agent matching based on skills
    - Skill gap analysis
    - Training recommendations
    """

    # Skill level weights for matching
    LEVEL_WEIGHTS = {
        SkillLevel.NOVICE: 1,
        SkillLevel.BEGINNER: 2,
        SkillLevel.INTERMEDIATE: 3,
        SkillLevel.ADVANCED: 4,
        SkillLevel.EXPERT: 5,
    }

    # Skill categories
    CATEGORIES = {
        "technical": ["python", "javascript", "sql", "api", "testing", "devops"],
        "analysis": ["data_analysis", "research", "reporting", "visualization"],
        "communication": ["writing", "documentation", "presentation"],
        "management": ["planning", "coordination", "leadership"],
        "security": ["security_audit", "compliance", "risk_assessment"],
    }

    def __init__(self):
        self._agents: Dict[str, AgentProfile] = {}
        self._skill_index: Dict[str, List[str]] = {}  # skill -> agent_ids
        self._skill_matrices: Dict[str, SkillMatrix] = {}

    def register_agent(self, agent: AgentProfile):
        """Register an agent and index their skills."""
        self._agents[agent.id] = agent

        for skill in agent.skills:
            if skill.name not in self._skill_index:
                self._skill_index[skill.name] = []
            if agent.id not in self._skill_index[skill.name]:
                self._skill_index[skill.name].append(agent.id)

    def update_skill(
        self,
        agent_id: str,
        skill_name: str,
        level: SkillLevel,
        endorsed_by: str = None,
    ):
        """Update an agent's skill level."""
        agent = self._agents.get(agent_id)
        if not agent:
            raise ValueError(f"Agent not found: {agent_id}")

        # Find or create skill
        skill = next((s for s in agent.skills if s.name == skill_name), None)
        if skill:
            skill.level = level
            skill.last_used = datetime.utcnow()
            if endorsed_by and endorsed_by not in skill.endorsed_by:
                skill.endorsed_by.append(endorsed_by)
        else:
            skill = Skill(
                name=skill_name,
                category=self._get_skill_category(skill_name),
                level=level,
                endorsed_by=[endorsed_by] if endorsed_by else [],
                last_used=datetime.utcnow(),
            )
            agent.skills.append(skill)

            # Update index
            if skill_name not in self._skill_index:
                self._skill_index[skill_name] = []
            if agent_id not in self._skill_index[skill_name]:
                self._skill_index[skill_name].append(agent_id)

    def _get_skill_category(self, skill_name: str) -> str:
        """Get category for a skill."""
        skill_lower = skill_name.lower()
        for category, skills in self.CATEGORIES.items():
            if skill_lower in skills:
                return category
        return "general"

    def find_agents_with_skill(
        self,
        skill_name: str,
        min_level: SkillLevel = None,
    ) -> List[Tuple[str, SkillLevel]]:
        """Find all agents with a specific skill."""
        agent_ids = self._skill_index.get(skill_name, [])
        results = []

        for agent_id in agent_ids:
            agent = self._agents.get(agent_id)
            if agent:
                skill = next((s for s in agent.skills if s.name == skill_name), None)
                if skill:
                    if min_level is None or self._level_gte(skill.level, min_level):
                        results.append((agent_id, skill.level))

        # Sort by skill level (highest first)
        results.sort(key=lambda x: self.LEVEL_WEIGHTS[x[1]], reverse=True)
        return results

    def _level_gte(self, level: SkillLevel, min_level: SkillLevel) -> bool:
        """Check if level is greater than or equal to min_level."""
        return self.LEVEL_WEIGHTS[level] >= self.LEVEL_WEIGHTS[min_level]

    def match_task_to_agents(
        self,
        required_skills: List[str],
        preferred_skills: List[str] = None,
        min_level: SkillLevel = SkillLevel.INTERMEDIATE,
        max_results: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Match a task to the best agents based on skills.

        Args:
            required_skills: Skills that must be present
            preferred_skills: Skills that are nice to have
            min_level: Minimum skill level for required skills
            max_results: Maximum number of agents to return

        Returns:
            List of matched agents with scores
        """
        preferred_skills = preferred_skills or []
        candidates = {}

        # Find candidates with required skills
        for skill in required_skills:
            agents_with_skill = self.find_agents_with_skill(skill, min_level)
            for agent_id, level in agents_with_skill:
                if agent_id not in candidates:
                    candidates[agent_id] = {
                        "agent_id": agent_id,
                        "required_matches": 0,
                        "preferred_matches": 0,
                        "skill_score": 0,
                        "matched_skills": [],
                    }
                candidates[agent_id]["required_matches"] += 1
                candidates[agent_id]["skill_score"] += self.LEVEL_WEIGHTS[level]
                candidates[agent_id]["matched_skills"].append({
                    "skill": skill,
                    "level": level.value,
                    "required": True,
                })

        # Filter to only agents with ALL required skills
        valid_candidates = {
            aid: data for aid, data in candidates.items()
            if data["required_matches"] == len(required_skills)
        }

        # Add preferred skill scores
        for skill in preferred_skills:
            agents_with_skill = self.find_agents_with_skill(skill)
            for agent_id, level in agents_with_skill:
                if agent_id in valid_candidates:
                    valid_candidates[agent_id]["preferred_matches"] += 1
                    valid_candidates[agent_id]["skill_score"] += self.LEVEL_WEIGHTS[level] * 0.5
                    valid_candidates[agent_id]["matched_skills"].append({
                        "skill": skill,
                        "level": level.value,
                        "required": False,
                    })

        # Calculate final match score
        for data in valid_candidates.values():
            # Normalize score
            max_possible = (
                len(required_skills) * 5 +  # Max for required
                len(preferred_skills) * 2.5  # Max for preferred (weighted)
            )
            data["match_score"] = (data["skill_score"] / max_possible * 100) if max_possible > 0 else 0

        # Sort by match score
        results = sorted(
            valid_candidates.values(),
            key=lambda x: x["match_score"],
            reverse=True
        )

        return results[:max_results]

    def generate_skill_matrix(
        self,
        team_id: str,
        agent_ids: List[str],
    ) -> SkillMatrix:
        """Generate a skill matrix for a team."""
        matrix = SkillMatrix(team_id=team_id)

        # Collect all skills
        for agent_id in agent_ids:
            agent = self._agents.get(agent_id)
            if not agent:
                continue

            for skill in agent.skills:
                # Add to skills mapping
                if skill.name not in matrix.skills:
                    matrix.skills[skill.name] = []
                    matrix.skill_levels[skill.name] = {}

                matrix.skills[skill.name].append(agent_id)
                matrix.skill_levels[skill.name][agent_id] = skill.level

        # Analyze gaps and strengths
        all_skills = set()
        for category_skills in self.CATEGORIES.values():
            all_skills.update(category_skills)

        covered_skills = set(matrix.skills.keys())
        matrix.skill_gaps = list(all_skills - covered_skills)

        # Find strengths (skills with multiple experts)
        for skill, agents in matrix.skills.items():
            experts = [
                a for a in agents
                if matrix.skill_levels[skill].get(a) in [SkillLevel.ADVANCED, SkillLevel.EXPERT]
            ]
            if len(experts) >= 2:
                matrix.skill_strengths.append(skill)

        # Generate training recommendations
        for gap in matrix.skill_gaps[:5]:  # Top 5 gaps
            category = self._get_skill_category(gap)
            matrix.training_needs.append({
                "skill": gap,
                "category": category,
                "priority": "high" if gap in self.CATEGORIES.get("technical", []) else "medium",
                "recommended_agents": self._recommend_training_candidates(agent_ids, gap),
            })

        # Hiring recommendations if critical gaps
        critical_gaps = [g for g in matrix.skill_gaps if g in self.CATEGORIES.get("technical", [])]
        if len(critical_gaps) > 3:
            matrix.hiring_recommendations.append({
                "role": "Technical Specialist",
                "required_skills": critical_gaps[:3],
                "priority": "high",
                "reason": "Multiple critical skill gaps in team",
            })

        self._skill_matrices[team_id] = matrix
        return matrix

    def _recommend_training_candidates(
        self,
        agent_ids: List[str],
        target_skill: str,
    ) -> List[str]:
        """Recommend agents for training in a skill."""
        candidates = []
        category = self._get_skill_category(target_skill)

        for agent_id in agent_ids:
            agent = self._agents.get(agent_id)
            if not agent:
                continue

            # Check if agent has related skills
            related_skills = [
                s for s in agent.skills
                if s.category == category and s.level in [SkillLevel.INTERMEDIATE, SkillLevel.ADVANCED]
            ]
            if related_skills:
                candidates.append(agent_id)

        return candidates[:3]  # Top 3 candidates

    def get_agent_skill_summary(self, agent_id: str) -> Dict[str, Any]:
        """Get skill summary for an agent."""
        agent = self._agents.get(agent_id)
        if not agent:
            return {"error": "Agent not found"}

        skills_by_category = {}
        for skill in agent.skills:
            if skill.category not in skills_by_category:
                skills_by_category[skill.category] = []
            skills_by_category[skill.category].append({
                "name": skill.name,
                "level": skill.level.value,
                "endorsed_by": skill.endorsed_by,
            })

        total_score = sum(self.LEVEL_WEIGHTS[s.level] for s in agent.skills)
        expert_skills = [s.name for s in agent.skills if s.level == SkillLevel.EXPERT]
        advanced_skills = [s.name for s in agent.skills if s.level == SkillLevel.ADVANCED]

        return {
            "agent_id": agent_id,
            "agent_name": agent.name,
            "total_skills": len(agent.skills),
            "skill_score": total_score,
            "expert_skills": expert_skills,
            "advanced_skills": advanced_skills,
            "skills_by_category": skills_by_category,
            "primary_category": max(
                skills_by_category.keys(),
                key=lambda c: len(skills_by_category[c]),
                default="none"
            ) if skills_by_category else "none",
        }

    def recommend_skill_development(
        self,
        agent_id: str,
        career_path: str = None,
    ) -> List[Dict[str, Any]]:
        """Recommend skills for an agent to develop."""
        agent = self._agents.get(agent_id)
        if not agent:
            return []

        current_skills = {s.name for s in agent.skills}
        recommendations = []

        # Based on current skills, recommend related skills
        for skill in agent.skills:
            category_skills = self.CATEGORIES.get(skill.category, [])
            missing = [s for s in category_skills if s not in current_skills]
            for missing_skill in missing[:2]:
                recommendations.append({
                    "skill": missing_skill,
                    "reason": f"Complements your {skill.name} skill",
                    "category": skill.category,
                    "priority": "medium",
                })

        # Based on career path
        if career_path:
            path_skills = {
                "senior_developer": ["architecture", "code_review", "mentoring"],
                "tech_lead": ["leadership", "planning", "communication"],
                "architect": ["system_design", "documentation", "security"],
                "data_scientist": ["machine_learning", "statistics", "visualization"],
            }
            target_skills = path_skills.get(career_path, [])
            for target in target_skills:
                if target not in current_skills:
                    recommendations.append({
                        "skill": target,
                        "reason": f"Required for {career_path} career path",
                        "category": "career",
                        "priority": "high",
                    })

        # Upgrade existing skills
        for skill in agent.skills:
            if skill.level in [SkillLevel.NOVICE, SkillLevel.BEGINNER]:
                recommendations.append({
                    "skill": skill.name,
                    "reason": f"Upgrade from {skill.level.value} to intermediate",
                    "category": "improvement",
                    "priority": "medium",
                })

        return recommendations[:10]  # Top 10 recommendations


class RoleAssigner:
    """
    Assigns agents to roles based on skills and capabilities.
    """

    # Role requirements
    ROLE_REQUIREMENTS = {
        "developer": {
            "required": ["python", "testing"],
            "preferred": ["api", "devops"],
            "min_level": SkillLevel.INTERMEDIATE,
        },
        "analyst": {
            "required": ["data_analysis", "reporting"],
            "preferred": ["visualization", "sql"],
            "min_level": SkillLevel.INTERMEDIATE,
        },
        "security": {
            "required": ["security_audit", "compliance"],
            "preferred": ["risk_assessment"],
            "min_level": SkillLevel.ADVANCED,
        },
        "manager": {
            "required": ["planning", "coordination"],
            "preferred": ["leadership", "communication"],
            "min_level": SkillLevel.INTERMEDIATE,
        },
        "operations": {
            "required": ["devops"],
            "preferred": ["monitoring", "automation"],
            "min_level": SkillLevel.INTERMEDIATE,
        },
    }

    def __init__(self, skill_matcher: SkillMatcher):
        self.skill_matcher = skill_matcher

    def find_candidates_for_role(
        self,
        role: str,
        max_candidates: int = 5,
    ) -> List[Dict[str, Any]]:
        """Find best candidates for a role."""
        requirements = self.ROLE_REQUIREMENTS.get(role)
        if not requirements:
            return []

        return self.skill_matcher.match_task_to_agents(
            required_skills=requirements["required"],
            preferred_skills=requirements["preferred"],
            min_level=requirements["min_level"],
            max_results=max_candidates,
        )

    def assess_role_fit(
        self,
        agent_id: str,
        role: str,
    ) -> Dict[str, Any]:
        """Assess how well an agent fits a role."""
        requirements = self.ROLE_REQUIREMENTS.get(role)
        if not requirements:
            return {"error": f"Unknown role: {role}"}

        agent = self.skill_matcher._agents.get(agent_id)
        if not agent:
            return {"error": f"Agent not found: {agent_id}"}

        agent_skills = {s.name: s.level for s in agent.skills}

        # Check required skills
        required_met = []
        required_missing = []
        for skill in requirements["required"]:
            if skill in agent_skills:
                if self.skill_matcher._level_gte(
                    agent_skills[skill],
                    requirements["min_level"]
                ):
                    required_met.append(skill)
                else:
                    required_missing.append(f"{skill} (needs upgrade)")
            else:
                required_missing.append(skill)

        # Check preferred skills
        preferred_met = [s for s in requirements["preferred"] if s in agent_skills]

        # Calculate fit score
        required_score = len(required_met) / len(requirements["required"]) * 70
        preferred_score = len(preferred_met) / len(requirements["preferred"]) * 30 if requirements["preferred"] else 30

        fit_score = required_score + preferred_score

        return {
            "agent_id": agent_id,
            "role": role,
            "fit_score": fit_score,
            "is_qualified": len(required_missing) == 0,
            "required_skills_met": required_met,
            "required_skills_missing": required_missing,
            "preferred_skills_met": preferred_met,
            "recommendation": self._get_recommendation(fit_score, required_missing),
        }

    def _get_recommendation(
        self,
        fit_score: float,
        missing_skills: List[str],
    ) -> str:
        """Get recommendation based on fit score."""
        if fit_score >= 90:
            return "Excellent fit - highly recommended for this role"
        elif fit_score >= 70 and not missing_skills:
            return "Good fit - suitable for this role"
        elif fit_score >= 50:
            return f"Partial fit - develop these skills: {', '.join(missing_skills)}"
        else:
            return "Not recommended - significant skill gaps exist"
