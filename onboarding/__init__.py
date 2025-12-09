"""
Onboarding Module
Owner: Harper (HR Director Agent)

Developer onboarding automation with environment setup,
codebase tours, and personalized learning paths.
"""

from .engine import (
    OnboardingEngine,
    OnboardingStatus,
    StepType,
    SkillLevel,
    TechStack,
    OnboardingStep,
    CodebaseTourStop,
    LearningPath,
    Mentor,
    NewDeveloper,
    EnvironmentCheck,
    EnvironmentHealthChecker,
    CodebaseTourGenerator,
    LearningPathGenerator,
    MentorMatcher,
    ProgressTracker,
    onboarding_engine,
)

__all__ = [
    "OnboardingEngine",
    "OnboardingStatus",
    "StepType",
    "SkillLevel",
    "TechStack",
    "OnboardingStep",
    "CodebaseTourStop",
    "LearningPath",
    "Mentor",
    "NewDeveloper",
    "EnvironmentCheck",
    "EnvironmentHealthChecker",
    "CodebaseTourGenerator",
    "LearningPathGenerator",
    "MentorMatcher",
    "ProgressTracker",
    "onboarding_engine",
]
