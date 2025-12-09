"""
Code Review Module
Owner: Dev (Coder Agent)

AI-powered code review with pattern detection, security analysis,
and improvement suggestions.
"""

from .engine import (
    CodeReviewEngine,
    ReviewResult,
    ReviewFinding,
    FindingSeverity,
    FindingCategory,
    CodeAnalyzer,
    PatternDetector,
    code_review_engine,
)

__all__ = [
    "CodeReviewEngine",
    "ReviewResult",
    "ReviewFinding",
    "FindingSeverity",
    "FindingCategory",
    "CodeAnalyzer",
    "PatternDetector",
    "code_review_engine",
]
