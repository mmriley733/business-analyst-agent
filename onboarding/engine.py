"""
Developer Onboarding Automation Engine
Owner: Harper (HR Director Agent)

Streamlined onboarding with automated environment setup,
interactive codebase tours, and personalized learning paths.
"""

import hashlib
import json
import os
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple


class OnboardingStatus(Enum):
    """Status of onboarding."""
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"


class StepType(Enum):
    """Types of onboarding steps."""
    DOCUMENTATION = "documentation"
    ENVIRONMENT_SETUP = "environment_setup"
    CODEBASE_TOUR = "codebase_tour"
    HANDS_ON_TASK = "hands_on_task"
    MEETING = "meeting"
    QUIZ = "quiz"
    CHECKPOINT = "checkpoint"


class SkillLevel(Enum):
    """Developer skill levels."""
    JUNIOR = "junior"
    MID = "mid"
    SENIOR = "senior"
    LEAD = "lead"


class TechStack(Enum):
    """Technology stacks."""
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
    REACT = "react"
    NODE = "node"
    DOCKER = "docker"
    AWS = "aws"
    KUBERNETES = "kubernetes"


@dataclass
class OnboardingStep:
    """A single onboarding step."""
    id: str
    name: str
    description: str
    step_type: StepType
    duration_minutes: int = 30
    required: bool = True
    dependencies: List[str] = field(default_factory=list)
    resources: List[str] = field(default_factory=list)
    validation_criteria: str = ""
    mentor_required: bool = False

    # Completion tracking
    status: OnboardingStatus = OnboardingStatus.NOT_STARTED
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "type": self.step_type.value,
            "duration_minutes": self.duration_minutes,
            "status": self.status.value,
            "required": self.required,
            "mentor_required": self.mentor_required,
        }


@dataclass
class CodebaseTourStop:
    """A stop in the codebase tour."""
    name: str
    file_path: str
    description: str
    key_concepts: List[str] = field(default_factory=list)
    related_files: List[str] = field(default_factory=list)
    questions: List[str] = field(default_factory=list)
    line_start: Optional[int] = None
    line_end: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "file_path": self.file_path,
            "description": self.description,
            "key_concepts": self.key_concepts,
        }


@dataclass
class LearningPath:
    """A personalized learning path."""
    id: str
    name: str
    description: str
    skill_level: SkillLevel
    tech_stack: List[TechStack]
    steps: List[OnboardingStep] = field(default_factory=list)
    estimated_hours: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "skill_level": self.skill_level.value,
            "tech_stack": [t.value for t in self.tech_stack],
            "total_steps": len(self.steps),
            "estimated_hours": self.estimated_hours,
        }


@dataclass
class Mentor:
    """A mentor assignment."""
    id: str
    name: str
    expertise: List[str]
    availability: Dict[str, List[str]] = field(default_factory=dict)  # day -> time slots
    current_mentees: int = 0
    max_mentees: int = 3
    rating: float = 5.0

    def is_available(self) -> bool:
        return self.current_mentees < self.max_mentees

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "expertise": self.expertise,
            "available": self.is_available(),
            "rating": self.rating,
        }


@dataclass
class NewDeveloper:
    """A new developer going through onboarding."""
    id: str
    name: str
    email: str
    role: str
    skill_level: SkillLevel
    tech_background: List[TechStack]
    start_date: datetime
    mentor_id: Optional[str] = None
    learning_path_id: Optional[str] = None
    completed_steps: List[str] = field(default_factory=list)
    current_step_id: Optional[str] = None
    onboarding_status: OnboardingStatus = OnboardingStatus.NOT_STARTED
    notes: Dict[str, str] = field(default_factory=dict)

    def get_progress(self, total_steps: int) -> float:
        if total_steps == 0:
            return 0.0
        return (len(self.completed_steps) / total_steps) * 100

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "role": self.role,
            "skill_level": self.skill_level.value,
            "start_date": self.start_date.isoformat(),
            "status": self.onboarding_status.value,
            "completed_steps": len(self.completed_steps),
        }


@dataclass
class EnvironmentCheck:
    """Result of an environment check."""
    name: str
    passed: bool
    message: str
    fix_command: Optional[str] = None
    documentation_url: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "passed": self.passed,
            "message": self.message,
            "fix_command": self.fix_command,
        }


class EnvironmentHealthChecker:
    """
    Checks development environment health.
    """

    def __init__(self):
        self._checks: List[Callable[[], EnvironmentCheck]] = [
            self._check_git,
            self._check_python,
            self._check_node,
            self._check_docker,
            self._check_env_vars,
        ]

    def run_all_checks(self) -> List[EnvironmentCheck]:
        """Run all environment checks."""
        results = []
        for check in self._checks:
            try:
                result = check()
                results.append(result)
            except Exception as e:
                results.append(EnvironmentCheck(
                    name=check.__name__,
                    passed=False,
                    message=f"Check failed: {str(e)}",
                ))
        return results

    def _check_git(self) -> EnvironmentCheck:
        """Check Git installation."""
        try:
            result = subprocess.run(
                ["git", "--version"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                version = result.stdout.strip()
                return EnvironmentCheck(
                    name="Git",
                    passed=True,
                    message=f"Git is installed: {version}",
                )
            else:
                return EnvironmentCheck(
                    name="Git",
                    passed=False,
                    message="Git is not properly configured",
                    fix_command="brew install git",
                )
        except FileNotFoundError:
            return EnvironmentCheck(
                name="Git",
                passed=False,
                message="Git is not installed",
                fix_command="brew install git",
                documentation_url="https://git-scm.com/downloads",
            )

    def _check_python(self) -> EnvironmentCheck:
        """Check Python installation."""
        try:
            result = subprocess.run(
                ["python3", "--version"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                version = result.stdout.strip()
                return EnvironmentCheck(
                    name="Python",
                    passed=True,
                    message=f"Python is installed: {version}",
                )
            else:
                return EnvironmentCheck(
                    name="Python",
                    passed=False,
                    message="Python is not properly configured",
                    fix_command="brew install python3",
                )
        except FileNotFoundError:
            return EnvironmentCheck(
                name="Python",
                passed=False,
                message="Python 3 is not installed",
                fix_command="brew install python3",
                documentation_url="https://www.python.org/downloads/",
            )

    def _check_node(self) -> EnvironmentCheck:
        """Check Node.js installation."""
        try:
            result = subprocess.run(
                ["node", "--version"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                version = result.stdout.strip()
                return EnvironmentCheck(
                    name="Node.js",
                    passed=True,
                    message=f"Node.js is installed: {version}",
                )
            else:
                return EnvironmentCheck(
                    name="Node.js",
                    passed=False,
                    message="Node.js is not properly configured",
                    fix_command="brew install node",
                )
        except FileNotFoundError:
            return EnvironmentCheck(
                name="Node.js",
                passed=False,
                message="Node.js is not installed",
                fix_command="brew install node",
                documentation_url="https://nodejs.org/",
            )

    def _check_docker(self) -> EnvironmentCheck:
        """Check Docker installation."""
        try:
            result = subprocess.run(
                ["docker", "--version"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                version = result.stdout.strip()
                return EnvironmentCheck(
                    name="Docker",
                    passed=True,
                    message=f"Docker is installed: {version}",
                )
            else:
                return EnvironmentCheck(
                    name="Docker",
                    passed=False,
                    message="Docker is not properly configured",
                    fix_command="brew install --cask docker",
                )
        except FileNotFoundError:
            return EnvironmentCheck(
                name="Docker",
                passed=False,
                message="Docker is not installed",
                fix_command="brew install --cask docker",
                documentation_url="https://docs.docker.com/get-docker/",
            )

    def _check_env_vars(self) -> EnvironmentCheck:
        """Check required environment variables."""
        required_vars = ["HOME", "PATH"]
        missing = [var for var in required_vars if not os.environ.get(var)]

        if not missing:
            return EnvironmentCheck(
                name="Environment Variables",
                passed=True,
                message="Required environment variables are set",
            )
        else:
            return EnvironmentCheck(
                name="Environment Variables",
                passed=False,
                message=f"Missing environment variables: {', '.join(missing)}",
            )

    def generate_setup_script(self, failed_checks: List[EnvironmentCheck]) -> str:
        """Generate a setup script to fix failed checks."""
        script_lines = [
            "#!/bin/bash",
            "# Auto-generated setup script",
            f"# Generated: {datetime.now().isoformat()}",
            "",
            "set -e",
            "",
        ]

        for check in failed_checks:
            if check.fix_command:
                script_lines.extend([
                    f"# Fix: {check.name}",
                    f"echo 'Installing {check.name}...'",
                    check.fix_command,
                    "",
                ])

        script_lines.append("echo 'Setup complete!'")
        return "\n".join(script_lines)


class CodebaseTourGenerator:
    """
    Generates interactive codebase tours.
    """

    def __init__(self, project_root: str = "."):
        self._project_root = Path(project_root)

    def generate_tour(
        self,
        focus_areas: Optional[List[str]] = None,
    ) -> List[CodebaseTourStop]:
        """Generate a codebase tour."""
        stops = []

        # Define standard tour stops
        standard_stops = [
            CodebaseTourStop(
                name="Project Root & Configuration",
                file_path=".",
                description="Overview of project structure and configuration files",
                key_concepts=["project structure", "configuration", "dependencies"],
                related_files=["package.json", "pyproject.toml", "requirements.txt", ".env.example"],
            ),
            CodebaseTourStop(
                name="Entry Point",
                file_path="src/main.py",
                description="Application entry point and initialization",
                key_concepts=["initialization", "bootstrapping", "configuration loading"],
                questions=["What happens when the application starts?", "How is configuration loaded?"],
            ),
            CodebaseTourStop(
                name="Core Business Logic",
                file_path="src/core/",
                description="Core business logic and domain models",
                key_concepts=["domain models", "business rules", "core services"],
                questions=["What are the main domain entities?", "How do they interact?"],
            ),
            CodebaseTourStop(
                name="API Layer",
                file_path="src/api/",
                description="API endpoints and request handling",
                key_concepts=["REST API", "request handling", "validation"],
                questions=["How are requests validated?", "What's the response format?"],
            ),
            CodebaseTourStop(
                name="Data Layer",
                file_path="src/db/",
                description="Database models and data access",
                key_concepts=["ORM", "migrations", "queries"],
                questions=["What database is used?", "How are migrations managed?"],
            ),
            CodebaseTourStop(
                name="Testing",
                file_path="tests/",
                description="Test suite organization and patterns",
                key_concepts=["unit tests", "integration tests", "fixtures"],
                questions=["How to run tests?", "What's the coverage requirement?"],
            ),
        ]

        # Filter by focus areas if specified
        if focus_areas:
            focus_lower = [f.lower() for f in focus_areas]
            for stop in standard_stops:
                if any(focus in stop.name.lower() or
                       any(focus in kc.lower() for kc in stop.key_concepts)
                       for focus in focus_lower):
                    stops.append(stop)
        else:
            stops = standard_stops

        return stops

    def generate_tour_markdown(self, stops: List[CodebaseTourStop]) -> str:
        """Generate markdown documentation for the tour."""
        lines = [
            "# Codebase Tour",
            "",
            f"*Generated: {datetime.now().strftime('%Y-%m-%d')}*",
            "",
            "Welcome to the codebase! This tour will guide you through the key areas.",
            "",
        ]

        for i, stop in enumerate(stops, 1):
            lines.extend([
                f"## Stop {i}: {stop.name}",
                "",
                f"**Location:** `{stop.file_path}`",
                "",
                stop.description,
                "",
                "**Key Concepts:**",
            ])

            for concept in stop.key_concepts:
                lines.append(f"- {concept}")

            lines.append("")

            if stop.related_files:
                lines.append("**Related Files:**")
                for f in stop.related_files:
                    lines.append(f"- `{f}`")
                lines.append("")

            if stop.questions:
                lines.append("**Questions to Consider:**")
                for q in stop.questions:
                    lines.append(f"- {q}")
                lines.append("")

            lines.append("---")
            lines.append("")

        return "\n".join(lines)


class LearningPathGenerator:
    """
    Generates personalized learning paths.
    """

    def __init__(self):
        self._base_steps = self._create_base_steps()

    def _create_base_steps(self) -> Dict[str, OnboardingStep]:
        """Create base onboarding steps."""
        return {
            "welcome": OnboardingStep(
                id="welcome",
                name="Welcome & Introduction",
                description="Meet the team and learn about company culture",
                step_type=StepType.MEETING,
                duration_minutes=60,
                mentor_required=True,
            ),
            "access_setup": OnboardingStep(
                id="access_setup",
                name="Access & Accounts Setup",
                description="Set up email, Slack, GitHub, and other tools",
                step_type=StepType.ENVIRONMENT_SETUP,
                duration_minutes=30,
            ),
            "env_setup": OnboardingStep(
                id="env_setup",
                name="Development Environment Setup",
                description="Install and configure development tools",
                step_type=StepType.ENVIRONMENT_SETUP,
                duration_minutes=120,
                dependencies=["access_setup"],
            ),
            "codebase_tour": OnboardingStep(
                id="codebase_tour",
                name="Codebase Tour",
                description="Guided tour of the codebase structure",
                step_type=StepType.CODEBASE_TOUR,
                duration_minutes=90,
                dependencies=["env_setup"],
                mentor_required=True,
            ),
            "architecture_overview": OnboardingStep(
                id="architecture_overview",
                name="Architecture Overview",
                description="Learn about system architecture and design decisions",
                step_type=StepType.DOCUMENTATION,
                duration_minutes=60,
                dependencies=["codebase_tour"],
            ),
            "first_task": OnboardingStep(
                id="first_task",
                name="First Task",
                description="Complete a small, well-defined task",
                step_type=StepType.HANDS_ON_TASK,
                duration_minutes=240,
                dependencies=["architecture_overview"],
                validation_criteria="PR merged with approved code review",
            ),
            "code_review_training": OnboardingStep(
                id="code_review_training",
                name="Code Review Process",
                description="Learn the code review guidelines and process",
                step_type=StepType.DOCUMENTATION,
                duration_minutes=30,
                dependencies=["first_task"],
            ),
            "testing_practices": OnboardingStep(
                id="testing_practices",
                name="Testing Practices",
                description="Learn testing conventions and requirements",
                step_type=StepType.DOCUMENTATION,
                duration_minutes=45,
                dependencies=["code_review_training"],
            ),
            "checkpoint_1": OnboardingStep(
                id="checkpoint_1",
                name="Week 1 Checkpoint",
                description="Review progress and gather feedback",
                step_type=StepType.CHECKPOINT,
                duration_minutes=30,
                dependencies=["testing_practices"],
                mentor_required=True,
            ),
            "deeper_dive": OnboardingStep(
                id="deeper_dive",
                name="Deep Dive: Assigned Area",
                description="Deep dive into your assigned area of the codebase",
                step_type=StepType.CODEBASE_TOUR,
                duration_minutes=180,
                dependencies=["checkpoint_1"],
            ),
            "feature_task": OnboardingStep(
                id="feature_task",
                name="Feature Implementation",
                description="Implement a small feature end-to-end",
                step_type=StepType.HANDS_ON_TASK,
                duration_minutes=480,
                dependencies=["deeper_dive"],
                validation_criteria="Feature completed, tested, and deployed",
            ),
            "checkpoint_2": OnboardingStep(
                id="checkpoint_2",
                name="Week 2 Checkpoint",
                description="Final onboarding review",
                step_type=StepType.CHECKPOINT,
                duration_minutes=45,
                dependencies=["feature_task"],
                mentor_required=True,
            ),
        }

    def generate_path(
        self,
        skill_level: SkillLevel,
        tech_background: List[TechStack],
        role: str,
    ) -> LearningPath:
        """Generate a personalized learning path."""
        path_id = hashlib.md5(
            f"{skill_level.value}:{role}:{datetime.now().isoformat()}".encode()
        ).hexdigest()[:12]

        # Select steps based on skill level
        steps = []

        # All levels get basic steps
        basic_steps = ["welcome", "access_setup", "env_setup", "codebase_tour"]
        steps.extend([self._base_steps[s] for s in basic_steps])

        # Adjust based on skill level
        if skill_level == SkillLevel.JUNIOR:
            # Junior developers get more comprehensive onboarding
            additional = [
                "architecture_overview", "first_task", "code_review_training",
                "testing_practices", "checkpoint_1", "deeper_dive",
                "feature_task", "checkpoint_2"
            ]
            steps.extend([self._base_steps[s] for s in additional])

        elif skill_level == SkillLevel.MID:
            # Mid-level can skip some basics
            additional = [
                "architecture_overview", "first_task", "checkpoint_1",
                "deeper_dive", "feature_task", "checkpoint_2"
            ]
            steps.extend([self._base_steps[s] for s in additional])

        elif skill_level in [SkillLevel.SENIOR, SkillLevel.LEAD]:
            # Senior/Lead get streamlined path
            additional = [
                "architecture_overview", "first_task", "checkpoint_1",
                "feature_task", "checkpoint_2"
            ]
            steps.extend([self._base_steps[s] for s in additional])

        # Calculate total hours
        total_minutes = sum(step.duration_minutes for step in steps)
        estimated_hours = total_minutes / 60

        return LearningPath(
            id=path_id,
            name=f"{skill_level.value.title()} {role} Onboarding",
            description=f"Personalized onboarding path for {skill_level.value} {role}",
            skill_level=skill_level,
            tech_stack=tech_background,
            steps=steps,
            estimated_hours=estimated_hours,
        )


class MentorMatcher:
    """
    Matches new developers with mentors.
    """

    def __init__(self):
        self._mentors: Dict[str, Mentor] = {}
        self._initialize_mentors()

    def _initialize_mentors(self):
        """Initialize sample mentors."""
        sample_mentors = [
            Mentor(
                id="mentor-1",
                name="Alex Chen",
                expertise=["python", "backend", "architecture"],
                availability={"monday": ["10:00-12:00"], "wednesday": ["14:00-16:00"]},
            ),
            Mentor(
                id="mentor-2",
                name="Sarah Johnson",
                expertise=["react", "frontend", "testing"],
                availability={"tuesday": ["09:00-11:00"], "thursday": ["13:00-15:00"]},
            ),
            Mentor(
                id="mentor-3",
                name="Mike Williams",
                expertise=["devops", "kubernetes", "aws"],
                availability={"monday": ["14:00-16:00"], "friday": ["10:00-12:00"]},
            ),
        ]

        for mentor in sample_mentors:
            self._mentors[mentor.id] = mentor

    def find_best_match(
        self,
        developer: NewDeveloper,
    ) -> Optional[Mentor]:
        """Find the best mentor match for a developer."""
        available_mentors = [
            m for m in self._mentors.values()
            if m.is_available()
        ]

        if not available_mentors:
            return None

        # Score mentors based on expertise match
        scored = []
        dev_skills = set(t.value for t in developer.tech_background)

        for mentor in available_mentors:
            mentor_skills = set(mentor.expertise)
            overlap = len(dev_skills & mentor_skills)
            score = overlap * 10 + mentor.rating

            scored.append((mentor, score))

        # Sort by score descending
        scored.sort(key=lambda x: x[1], reverse=True)

        return scored[0][0] if scored else None

    def assign_mentor(
        self,
        mentor_id: str,
        developer: NewDeveloper,
    ) -> bool:
        """Assign a mentor to a developer."""
        mentor = self._mentors.get(mentor_id)
        if not mentor or not mentor.is_available():
            return False

        mentor.current_mentees += 1
        developer.mentor_id = mentor_id
        return True

    def get_available_mentors(self) -> List[Mentor]:
        """Get all available mentors."""
        return [m for m in self._mentors.values() if m.is_available()]


class ProgressTracker:
    """
    Tracks onboarding progress.
    """

    def __init__(self, storage_path: str = "./onboarding_progress"):
        self._storage_path = Path(storage_path)
        self._storage_path.mkdir(parents=True, exist_ok=True)

    def record_step_completion(
        self,
        developer_id: str,
        step_id: str,
        notes: str = "",
    ):
        """Record completion of an onboarding step."""
        progress_file = self._storage_path / f"{developer_id}.json"

        progress = self._load_progress(developer_id)
        progress["completed_steps"][step_id] = {
            "completed_at": datetime.now().isoformat(),
            "notes": notes,
        }

        with open(progress_file, "w") as f:
            json.dump(progress, f, indent=2)

    def _load_progress(self, developer_id: str) -> Dict[str, Any]:
        """Load progress for a developer."""
        progress_file = self._storage_path / f"{developer_id}.json"

        if progress_file.exists():
            with open(progress_file, "r") as f:
                return json.load(f)

        return {
            "developer_id": developer_id,
            "completed_steps": {},
            "started_at": datetime.now().isoformat(),
        }

    def get_progress_report(self, developer_id: str, total_steps: int) -> Dict[str, Any]:
        """Get progress report for a developer."""
        progress = self._load_progress(developer_id)
        completed = len(progress["completed_steps"])

        return {
            "developer_id": developer_id,
            "completed_steps": completed,
            "total_steps": total_steps,
            "percentage": (completed / total_steps * 100) if total_steps > 0 else 0,
            "started_at": progress["started_at"],
        }


class OnboardingEngine:
    """
    Main developer onboarding engine.
    """

    def __init__(self, storage_path: str = "./onboarding"):
        self._storage_path = Path(storage_path)
        self._storage_path.mkdir(parents=True, exist_ok=True)

        self._env_checker = EnvironmentHealthChecker()
        self._tour_generator = CodebaseTourGenerator()
        self._path_generator = LearningPathGenerator()
        self._mentor_matcher = MentorMatcher()
        self._progress_tracker = ProgressTracker(str(self._storage_path / "progress"))

        self._developers: Dict[str, NewDeveloper] = {}
        self._learning_paths: Dict[str, LearningPath] = {}

    def register_developer(
        self,
        name: str,
        email: str,
        role: str,
        skill_level: SkillLevel,
        tech_background: List[TechStack],
        start_date: Optional[datetime] = None,
    ) -> NewDeveloper:
        """Register a new developer for onboarding."""
        dev_id = hashlib.md5(f"{email}:{datetime.now().isoformat()}".encode()).hexdigest()[:12]

        developer = NewDeveloper(
            id=dev_id,
            name=name,
            email=email,
            role=role,
            skill_level=skill_level,
            tech_background=tech_background,
            start_date=start_date or datetime.now(),
        )

        self._developers[dev_id] = developer
        return developer

    def start_onboarding(self, developer_id: str) -> Optional[LearningPath]:
        """Start onboarding for a developer."""
        developer = self._developers.get(developer_id)
        if not developer:
            return None

        # Generate learning path
        learning_path = self._path_generator.generate_path(
            developer.skill_level,
            developer.tech_background,
            developer.role,
        )

        # Assign mentor
        mentor = self._mentor_matcher.find_best_match(developer)
        if mentor:
            self._mentor_matcher.assign_mentor(mentor.id, developer)

        # Update developer
        developer.learning_path_id = learning_path.id
        developer.onboarding_status = OnboardingStatus.IN_PROGRESS
        developer.current_step_id = learning_path.steps[0].id if learning_path.steps else None

        self._learning_paths[learning_path.id] = learning_path
        return learning_path

    def check_environment(self) -> List[EnvironmentCheck]:
        """Check development environment health."""
        return self._env_checker.run_all_checks()

    def get_setup_script(self) -> str:
        """Generate environment setup script."""
        checks = self.check_environment()
        failed = [c for c in checks if not c.passed]
        return self._env_checker.generate_setup_script(failed)

    def generate_codebase_tour(
        self,
        focus_areas: Optional[List[str]] = None,
    ) -> Tuple[List[CodebaseTourStop], str]:
        """Generate codebase tour."""
        stops = self._tour_generator.generate_tour(focus_areas)
        markdown = self._tour_generator.generate_tour_markdown(stops)
        return stops, markdown

    def complete_step(
        self,
        developer_id: str,
        step_id: str,
        notes: str = "",
    ) -> bool:
        """Mark a step as completed."""
        developer = self._developers.get(developer_id)
        if not developer or not developer.learning_path_id:
            return False

        learning_path = self._learning_paths.get(developer.learning_path_id)
        if not learning_path:
            return False

        # Find and complete the step
        for step in learning_path.steps:
            if step.id == step_id:
                step.status = OnboardingStatus.COMPLETED
                step.completed_at = datetime.now()
                step.notes = notes
                developer.completed_steps.append(step_id)

                # Track progress
                self._progress_tracker.record_step_completion(developer_id, step_id, notes)

                # Move to next step
                self._advance_to_next_step(developer, learning_path)
                return True

        return False

    def _advance_to_next_step(
        self,
        developer: NewDeveloper,
        learning_path: LearningPath,
    ):
        """Advance developer to next available step."""
        completed = set(developer.completed_steps)

        for step in learning_path.steps:
            if step.id not in completed:
                # Check dependencies
                deps_met = all(d in completed for d in step.dependencies)
                if deps_met:
                    developer.current_step_id = step.id
                    step.status = OnboardingStatus.IN_PROGRESS
                    step.started_at = datetime.now()
                    return

        # All steps completed
        developer.onboarding_status = OnboardingStatus.COMPLETED
        developer.current_step_id = None

    def get_developer_progress(self, developer_id: str) -> Dict[str, Any]:
        """Get developer's onboarding progress."""
        developer = self._developers.get(developer_id)
        if not developer:
            return {}

        learning_path = self._learning_paths.get(developer.learning_path_id or "")
        total_steps = len(learning_path.steps) if learning_path else 0

        return {
            "developer": developer.to_dict(),
            "progress_percentage": developer.get_progress(total_steps),
            "completed_steps": len(developer.completed_steps),
            "total_steps": total_steps,
            "current_step": developer.current_step_id,
            "mentor_id": developer.mentor_id,
        }

    def get_quick_start_guide(self, developer_id: str) -> str:
        """Generate a quick start guide for a developer."""
        developer = self._developers.get(developer_id)
        if not developer:
            return "Developer not found."

        mentor = None
        if developer.mentor_id:
            mentor = self._mentor_matcher._mentors.get(developer.mentor_id)

        guide = f"""# Quick Start Guide for {developer.name}

## Welcome!

Welcome to the team! This guide will help you get started quickly.

## Your Mentor
"""
        if mentor:
            guide += f"""
**{mentor.name}** will be your mentor. They're expert in: {', '.join(mentor.expertise)}.
"""
        else:
            guide += "\nA mentor will be assigned to you soon.\n"

        guide += f"""
## First Steps

1. **Set up your environment** - Run the setup script: `./scripts/setup.sh`
2. **Check environment health** - All checks should pass
3. **Take the codebase tour** - Get familiar with the project structure
4. **Complete your first task** - A small task will be assigned to you

## Key Resources

- Documentation: `/docs`
- API Reference: `/docs/api`
- Architecture: `/docs/architecture.md`
- Coding Guidelines: `/docs/guidelines.md`

## Getting Help

- Ask your mentor
- Post in #dev-help on Slack
- Check the FAQ in `/docs/faq.md`

Good luck!
"""
        return guide

    def get_onboarding_stats(self) -> Dict[str, Any]:
        """Get overall onboarding statistics."""
        developers = list(self._developers.values())

        by_status = {}
        for status in OnboardingStatus:
            by_status[status.value] = len([
                d for d in developers
                if d.onboarding_status == status
            ])

        by_skill = {}
        for skill in SkillLevel:
            by_skill[skill.value] = len([
                d for d in developers
                if d.skill_level == skill
            ])

        return {
            "total_developers": len(developers),
            "by_status": by_status,
            "by_skill_level": by_skill,
            "active_mentors": len(self._mentor_matcher.get_available_mentors()),
        }


# Global onboarding engine instance
onboarding_engine = OnboardingEngine()
