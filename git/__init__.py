"""
Git Module
Owner: Gideon (Git Expert Agent)

Semantic git analysis, conventional commit validation,
and automated changelog/release notes generation.
"""

from .semantic_analyzer import (
    SemanticCommitAnalyzer,
    CommitType,
    CommitScope,
    CommitIntent,
    CommitValidation,
    CommitAnalysis,
    FileChange,
    ChangelogEntry,
    ReleaseNotes,
    IntentDetector,
    ConventionalCommitValidator,
    ChangelogGenerator,
    ReleaseNotesGenerator,
    BranchNamingEnforcer,
    SeverityLevel,
    semantic_analyzer,
)

__all__ = [
    "SemanticCommitAnalyzer",
    "CommitType",
    "CommitScope",
    "CommitIntent",
    "CommitValidation",
    "CommitAnalysis",
    "FileChange",
    "ChangelogEntry",
    "ReleaseNotes",
    "IntentDetector",
    "ConventionalCommitValidator",
    "ChangelogGenerator",
    "ReleaseNotesGenerator",
    "BranchNamingEnforcer",
    "SeverityLevel",
    "semantic_analyzer",
]
