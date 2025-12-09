"""
Delegation Framework
Owner: Harper (HR Director Agent)

Training and tools for effective delegation in AI agent teams.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
import uuid


class DelegationStyle(Enum):
    """Delegation styles based on situational leadership."""
    DIRECTING = "directing"      # High task, low relationship - new/learning agents
    COACHING = "coaching"        # High task, high relationship - developing agents
    SUPPORTING = "supporting"    # Low task, high relationship - capable but need confidence
    DELEGATING = "delegating"    # Low task, low relationship - fully autonomous agents


class AuthorityLevel(Enum):
    """Levels of authority when delegating."""
    INVESTIGATE = "investigate"          # Research and report back
    RECOMMEND = "recommend"              # Investigate and recommend action
    DECIDE_INFORM = "decide_and_inform"  # Decide but inform before acting
    DECIDE_ACT = "decide_and_act"        # Full authority to decide and act
    OWN = "own"                          # Full ownership including follow-up


class TaskComplexity(Enum):
    """Task complexity levels."""
    TRIVIAL = "trivial"        # Simple, well-defined, low risk
    SIMPLE = "simple"          # Straightforward with some decisions
    MODERATE = "moderate"      # Multiple steps, some ambiguity
    COMPLEX = "complex"        # Many dependencies, high ambiguity
    CRITICAL = "critical"      # High stakes, requires expertise


@dataclass
class DelegationCriteria:
    """Criteria for evaluating delegation decisions."""
    task_complexity: TaskComplexity
    required_skills: List[str]
    time_sensitivity: str = "normal"  # urgent, normal, flexible
    risk_level: str = "low"           # low, medium, high, critical
    learning_opportunity: bool = False
    requires_context: bool = False
    cross_team: bool = False


@dataclass
class DelegatedTask:
    """A task that has been delegated."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # Task details
    title: str = ""
    description: str = ""
    criteria: DelegationCriteria = None

    # Delegation details
    delegator_id: str = ""
    delegate_id: str = ""
    authority_level: AuthorityLevel = AuthorityLevel.RECOMMEND
    delegation_style: DelegationStyle = DelegationStyle.COACHING

    # Timeline
    delegated_at: datetime = field(default_factory=datetime.now)
    due_date: Optional[datetime] = None
    check_in_dates: List[datetime] = field(default_factory=list)

    # Status
    status: str = "delegated"  # delegated, in_progress, blocked, completed, returned
    progress_percent: int = 0

    # Communication
    context_provided: str = ""
    success_criteria: List[str] = field(default_factory=list)
    questions_allowed: bool = True
    escalation_path: str = ""

    # Outcome
    outcome: Optional[str] = None
    feedback: Optional[str] = None
    completed_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "delegator_id": self.delegator_id,
            "delegate_id": self.delegate_id,
            "authority_level": self.authority_level.value,
            "status": self.status,
            "progress_percent": self.progress_percent,
            "delegated_at": self.delegated_at.isoformat(),
            "due_date": self.due_date.isoformat() if self.due_date else None,
        }


@dataclass
class DelegationTrainingModule:
    """A training module for delegation skills."""
    id: str
    name: str
    description: str
    learning_objectives: List[str]
    key_principles: List[str]
    exercises: List[Dict[str, Any]]
    assessment_criteria: List[str]


class DelegationTrainer:
    """
    Trains agents in effective delegation.

    Based on situational leadership and delegation best practices.
    """

    def __init__(self):
        self._modules = self._create_training_modules()
        self._certifications: Dict[str, Dict[str, Any]] = {}

    def _create_training_modules(self) -> Dict[str, DelegationTrainingModule]:
        """Create the delegation training curriculum."""
        return {
            "task_analysis": DelegationTrainingModule(
                id="task_analysis",
                name="Task Analysis for Delegation",
                description="Learn to analyze tasks to determine delegability",
                learning_objectives=[
                    "Identify task complexity and requirements",
                    "Assess risk and time sensitivity",
                    "Determine required skills and context",
                    "Recognize learning opportunities",
                ],
                key_principles=[
                    "Not all tasks should be delegated - some require your unique expertise",
                    "Consider the whole picture: complexity, skills, timeline, and risk",
                    "Delegation is an investment - balance short-term cost with long-term growth",
                    "Break complex tasks into delegable subtasks when possible",
                ],
                exercises=[
                    {
                        "name": "Task Categorization",
                        "description": "Categorize 10 sample tasks by complexity and delegability",
                    },
                    {
                        "name": "Risk Assessment",
                        "description": "Evaluate risks of delegating vs. not delegating",
                    },
                ],
                assessment_criteria=[
                    "Accurately identifies task complexity",
                    "Considers multiple factors in delegation decisions",
                    "Recognizes when NOT to delegate",
                ],
            ),

            "agent_capability_matching": DelegationTrainingModule(
                id="agent_capability_matching",
                name="Matching Tasks to Agent Capabilities",
                description="Learn to match tasks with the right agents",
                learning_objectives=[
                    "Understand team member capabilities and growth areas",
                    "Match task requirements to agent skills",
                    "Consider workload and availability",
                    "Balance efficiency with development opportunities",
                ],
                key_principles=[
                    "Know your team - their strengths, weaknesses, and aspirations",
                    "Don't always delegate to the most capable - develop the team",
                    "Consider current workload before assigning new tasks",
                    "Some tasks are learning opportunities - assign accordingly",
                ],
                exercises=[
                    {
                        "name": "Capability Mapping",
                        "description": "Create a skill matrix for your team",
                    },
                    {
                        "name": "Assignment Scenarios",
                        "description": "Match 5 tasks to team members with justification",
                    },
                ],
                assessment_criteria=[
                    "Demonstrates knowledge of team capabilities",
                    "Balances efficiency with development",
                    "Considers workload in assignments",
                ],
            ),

            "authority_levels": DelegationTrainingModule(
                id="authority_levels",
                name="Setting Appropriate Authority Levels",
                description="Learn to grant the right level of authority",
                learning_objectives=[
                    "Understand the spectrum of authority levels",
                    "Match authority to task and delegate readiness",
                    "Avoid under-delegating (micromanaging) and over-delegating",
                    "Communicate authority clearly",
                ],
                key_principles=[
                    "Authority should match responsibility",
                    "Start with less authority, increase as trust builds",
                    "Be explicit about decision-making boundaries",
                    "Under-delegating demotivates; over-delegating risks failure",
                ],
                exercises=[
                    {
                        "name": "Authority Calibration",
                        "description": "Assign authority levels to 10 scenarios",
                    },
                    {
                        "name": "Boundary Setting",
                        "description": "Write clear authority statements for 3 delegations",
                    },
                ],
                assessment_criteria=[
                    "Selects appropriate authority levels",
                    "Communicates boundaries clearly",
                    "Adjusts based on delegate experience",
                ],
            ),

            "follow_up_protocols": DelegationTrainingModule(
                id="follow_up_protocols",
                name="Effective Follow-Up Without Micromanaging",
                description="Learn to monitor progress appropriately",
                learning_objectives=[
                    "Establish check-in schedules based on task and delegate",
                    "Ask the right questions during check-ins",
                    "Recognize when to intervene vs. let them struggle productively",
                    "Use progress tracking tools effectively",
                ],
                key_principles=[
                    "Follow-up frequency should decrease as trust increases",
                    "Focus on outcomes, not methods",
                    "Create psychological safety for reporting problems early",
                    "Productive struggle builds capability; rescue too early stunts growth",
                ],
                exercises=[
                    {
                        "name": "Check-In Design",
                        "description": "Design check-in schedules for different task types",
                    },
                    {
                        "name": "Question Crafting",
                        "description": "Write non-micromanaging check-in questions",
                    },
                ],
                assessment_criteria=[
                    "Schedules appropriate follow-ups",
                    "Asks outcome-focused questions",
                    "Balances support with autonomy",
                ],
            ),

            "feedback_loops": DelegationTrainingModule(
                id="feedback_loops",
                name="Closing the Loop with Feedback",
                description="Learn to give and receive feedback on delegated work",
                learning_objectives=[
                    "Provide constructive feedback on completed work",
                    "Recognize and celebrate successes",
                    "Learn from delegation failures",
                    "Continuously improve your delegation practice",
                ],
                key_principles=[
                    "Every delegation is a two-way learning opportunity",
                    "Specific feedback is actionable feedback",
                    "Celebrate effort and learning, not just outcomes",
                    "Your delegation style should evolve with the team",
                ],
                exercises=[
                    {
                        "name": "Feedback Scenarios",
                        "description": "Write feedback for 5 delegation outcomes",
                    },
                    {
                        "name": "Self-Assessment",
                        "description": "Reflect on a recent delegation and identify improvements",
                    },
                ],
                assessment_criteria=[
                    "Provides specific, actionable feedback",
                    "Balances positive and constructive feedback",
                    "Demonstrates self-reflection on delegation practice",
                ],
            ),
        }

    def get_training_curriculum(self) -> List[Dict[str, Any]]:
        """Get the full training curriculum."""
        return [
            {
                "id": module.id,
                "name": module.name,
                "description": module.description,
                "objectives": module.learning_objectives,
            }
            for module in self._modules.values()
        ]

    def get_module(self, module_id: str) -> Optional[DelegationTrainingModule]:
        """Get a specific training module."""
        return self._modules.get(module_id)

    def complete_training(
        self,
        agent_id: str,
        module_ids: List[str] = None,
    ) -> Dict[str, Any]:
        """Record training completion for an agent."""
        if module_ids is None:
            module_ids = list(self._modules.keys())

        completed_modules = [
            mid for mid in module_ids if mid in self._modules
        ]

        certification = {
            "agent_id": agent_id,
            "modules_completed": completed_modules,
            "completion_date": datetime.now().isoformat(),
            "certified": len(completed_modules) == len(self._modules),
            "certification_level": self._calculate_certification_level(completed_modules),
        }

        self._certifications[agent_id] = certification
        return certification

    def _calculate_certification_level(self, completed_modules: List[str]) -> str:
        """Calculate certification level based on completed modules."""
        completion_rate = len(completed_modules) / len(self._modules)

        if completion_rate >= 1.0:
            return "certified_delegator"
        elif completion_rate >= 0.8:
            return "advanced"
        elif completion_rate >= 0.6:
            return "intermediate"
        elif completion_rate >= 0.4:
            return "foundational"
        else:
            return "beginner"

    def get_certification(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """Get certification status for an agent."""
        return self._certifications.get(agent_id)


class DelegationFramework:
    """
    Framework for effective delegation.

    Provides tools and guidance for delegating tasks appropriately.
    """

    def __init__(self):
        self._delegated_tasks: Dict[str, DelegatedTask] = {}
        self._agent_history: Dict[str, List[str]] = {}  # agent_id -> task_ids
        self.trainer = DelegationTrainer()

    def analyze_task(self, criteria: DelegationCriteria) -> Dict[str, Any]:
        """Analyze a task for delegation suitability."""

        # Calculate delegability score
        score = 100
        reasons = []
        recommendations = []

        # Complexity factor
        complexity_impact = {
            TaskComplexity.TRIVIAL: 0,
            TaskComplexity.SIMPLE: -5,
            TaskComplexity.MODERATE: -15,
            TaskComplexity.COMPLEX: -30,
            TaskComplexity.CRITICAL: -50,
        }
        score += complexity_impact.get(criteria.task_complexity, 0)

        if criteria.task_complexity == TaskComplexity.CRITICAL:
            reasons.append("Critical tasks require careful delegation with close oversight")
            recommendations.append("Consider delegating with INVESTIGATE or RECOMMEND authority only")

        # Risk factor
        risk_impact = {"low": 0, "medium": -10, "high": -25, "critical": -40}
        score += risk_impact.get(criteria.risk_level, 0)

        if criteria.risk_level in ("high", "critical"):
            reasons.append(f"{criteria.risk_level.title()} risk requires experienced delegate")
            recommendations.append("Select senior team member or maintain close oversight")

        # Time sensitivity
        if criteria.time_sensitivity == "urgent":
            score -= 15
            reasons.append("Urgent timeline limits delegation options")
            recommendations.append("Delegate to proven performer or handle directly")

        # Context requirements
        if criteria.requires_context:
            score -= 10
            reasons.append("Task requires significant context transfer")
            recommendations.append("Invest time in thorough briefing")

        # Learning opportunity bonus
        if criteria.learning_opportunity:
            score += 10
            reasons.append("Good development opportunity for team")
            recommendations.append("Consider delegating to growing team member")

        # Cross-team complexity
        if criteria.cross_team:
            score -= 10
            reasons.append("Cross-team coordination adds complexity")
            recommendations.append("Ensure delegate has relationship with other team")

        # Determine recommendation
        if score >= 70:
            recommendation = "highly_delegable"
            summary = "This task is well-suited for delegation"
        elif score >= 50:
            recommendation = "delegable_with_support"
            summary = "Delegate with appropriate support and check-ins"
        elif score >= 30:
            recommendation = "delegate_cautiously"
            summary = "Consider delegating only to experienced team members"
        else:
            recommendation = "handle_directly"
            summary = "This task may be better handled directly"

        return {
            "delegability_score": max(0, min(100, score)),
            "recommendation": recommendation,
            "summary": summary,
            "factors": reasons,
            "recommendations": recommendations,
            "suggested_authority": self._suggest_authority_level(criteria),
            "suggested_style": self._suggest_delegation_style(criteria),
        }

    def _suggest_authority_level(self, criteria: DelegationCriteria) -> AuthorityLevel:
        """Suggest appropriate authority level."""
        if criteria.risk_level == "critical":
            return AuthorityLevel.INVESTIGATE
        elif criteria.risk_level == "high" or criteria.task_complexity == TaskComplexity.CRITICAL:
            return AuthorityLevel.RECOMMEND
        elif criteria.task_complexity in (TaskComplexity.COMPLEX, TaskComplexity.MODERATE):
            return AuthorityLevel.DECIDE_INFORM
        elif criteria.task_complexity == TaskComplexity.SIMPLE:
            return AuthorityLevel.DECIDE_ACT
        else:
            return AuthorityLevel.OWN

    def _suggest_delegation_style(self, criteria: DelegationCriteria) -> DelegationStyle:
        """Suggest appropriate delegation style."""
        if criteria.task_complexity == TaskComplexity.TRIVIAL:
            return DelegationStyle.DELEGATING
        elif criteria.learning_opportunity:
            return DelegationStyle.COACHING
        elif criteria.task_complexity in (TaskComplexity.COMPLEX, TaskComplexity.CRITICAL):
            return DelegationStyle.DIRECTING
        else:
            return DelegationStyle.SUPPORTING

    def select_delegate(
        self,
        criteria: DelegationCriteria,
        available_agents: List[Dict[str, Any]],  # List of agent info dicts
    ) -> List[Dict[str, Any]]:
        """Rank agents for delegation suitability."""
        rankings = []

        for agent in available_agents:
            score = 50  # Base score
            reasons = []

            agent_skills = set(agent.get("capabilities", []))
            required_skills = set(criteria.required_skills)

            # Skill match
            skill_match = len(agent_skills.intersection(required_skills))
            skill_coverage = skill_match / len(required_skills) if required_skills else 1
            score += skill_coverage * 30

            if skill_coverage >= 0.8:
                reasons.append("Strong skill match")
            elif skill_coverage < 0.5:
                reasons.append("Limited skill match - may need support")

            # Workload consideration (if available)
            workload = agent.get("current_workload", 0.5)
            if workload < 0.5:
                score += 15
                reasons.append("Has capacity available")
            elif workload > 0.8:
                score -= 20
                reasons.append("Currently high workload")

            # Experience level (if available)
            experience = agent.get("experience_level", "intermediate")
            if experience == "senior" and criteria.task_complexity in (TaskComplexity.COMPLEX, TaskComplexity.CRITICAL):
                score += 15
                reasons.append("Senior experience matches task complexity")
            elif experience == "junior" and criteria.learning_opportunity:
                score += 10
                reasons.append("Good learning opportunity for junior")

            rankings.append({
                "agent_id": agent.get("agent_id"),
                "agent_name": agent.get("name"),
                "suitability_score": max(0, min(100, score)),
                "reasons": reasons,
                "skill_coverage": f"{skill_coverage * 100:.0f}%",
            })

        # Sort by score
        rankings.sort(key=lambda x: x["suitability_score"], reverse=True)

        return rankings

    def delegate_task(
        self,
        task: DelegatedTask,
    ) -> DelegatedTask:
        """Record a delegation."""
        self._delegated_tasks[task.id] = task

        # Track in agent history
        if task.delegate_id not in self._agent_history:
            self._agent_history[task.delegate_id] = []
        self._agent_history[task.delegate_id].append(task.id)

        return task

    def update_task_progress(
        self,
        task_id: str,
        progress_percent: int,
        status: str = None,
        notes: str = None,
    ) -> Optional[DelegatedTask]:
        """Update progress on a delegated task."""
        task = self._delegated_tasks.get(task_id)
        if not task:
            return None

        task.progress_percent = progress_percent
        if status:
            task.status = status

        return task

    def complete_task(
        self,
        task_id: str,
        outcome: str,
        feedback: str = None,
    ) -> Optional[DelegatedTask]:
        """Mark a delegated task as complete."""
        task = self._delegated_tasks.get(task_id)
        if not task:
            return None

        task.status = "completed"
        task.progress_percent = 100
        task.outcome = outcome
        task.feedback = feedback
        task.completed_at = datetime.now()

        return task

    def get_delegation_stats(self, delegator_id: str) -> Dict[str, Any]:
        """Get delegation statistics for a delegator."""
        delegator_tasks = [
            t for t in self._delegated_tasks.values()
            if t.delegator_id == delegator_id
        ]

        if not delegator_tasks:
            return {"total_delegations": 0}

        completed = [t for t in delegator_tasks if t.status == "completed"]
        in_progress = [t for t in delegator_tasks if t.status in ("delegated", "in_progress")]

        # Calculate delegation patterns
        delegates = {}
        for task in delegator_tasks:
            delegates[task.delegate_id] = delegates.get(task.delegate_id, 0) + 1

        authority_distribution = {}
        for task in delegator_tasks:
            level = task.authority_level.value
            authority_distribution[level] = authority_distribution.get(level, 0) + 1

        return {
            "total_delegations": len(delegator_tasks),
            "completed": len(completed),
            "in_progress": len(in_progress),
            "completion_rate": len(completed) / len(delegator_tasks) if delegator_tasks else 0,
            "delegates_used": delegates,
            "authority_distribution": authority_distribution,
            "average_delegation_to_completion_days": self._avg_completion_time(completed),
        }

    def _avg_completion_time(self, completed_tasks: List[DelegatedTask]) -> float:
        """Calculate average time to completion."""
        if not completed_tasks:
            return 0

        times = []
        for task in completed_tasks:
            if task.completed_at and task.delegated_at:
                delta = task.completed_at - task.delegated_at
                times.append(delta.days)

        return sum(times) / len(times) if times else 0

    def generate_delegation_checklist(
        self,
        task: DelegatedTask,
    ) -> List[Dict[str, Any]]:
        """Generate a delegation checklist for the delegator."""
        return [
            {
                "step": 1,
                "action": "Define the task clearly",
                "details": f"Task: {task.title}",
                "done": bool(task.title and task.description),
            },
            {
                "step": 2,
                "action": "Select the right person",
                "details": f"Delegate: {task.delegate_id}",
                "done": bool(task.delegate_id),
            },
            {
                "step": 3,
                "action": "Set authority level",
                "details": f"Authority: {task.authority_level.value}",
                "done": True,
            },
            {
                "step": 4,
                "action": "Provide context",
                "details": "Share background, why this matters, and relevant history",
                "done": bool(task.context_provided),
            },
            {
                "step": 5,
                "action": "Define success criteria",
                "details": "What does 'done' look like?",
                "done": bool(task.success_criteria),
            },
            {
                "step": 6,
                "action": "Set timeline",
                "details": f"Due: {task.due_date.isoformat() if task.due_date else 'Not set'}",
                "done": bool(task.due_date),
            },
            {
                "step": 7,
                "action": "Schedule check-ins",
                "details": f"Check-ins: {len(task.check_in_dates)} scheduled",
                "done": bool(task.check_in_dates),
            },
            {
                "step": 8,
                "action": "Clarify escalation path",
                "details": "Who to contact if blocked?",
                "done": bool(task.escalation_path),
            },
            {
                "step": 9,
                "action": "Confirm understanding",
                "details": "Have delegate summarize back",
                "done": False,  # Always remind
            },
            {
                "step": 10,
                "action": "Let go",
                "details": "Trust the delegate to execute",
                "done": False,  # Philosophical reminder
            },
        ]


# Global instances
delegation_trainer = DelegationTrainer()
delegation_framework = DelegationFramework()
