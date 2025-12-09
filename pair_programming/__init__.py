"""
AI Pair Programming Assistant
Owner: Dev (Coder Agent)

Real-time coding assistance with context-aware suggestions,
code completion, refactoring, and inline documentation.
"""

from .engine import (
    PairProgrammingEngine,
    CodeContext,
    CodeSuggestion,
    SuggestionType,
    RefactoringSuggestion,
    CodeExplanation,
    InlineDocumentation,
    BugDetection,
    CodeCompletion,
    ProjectIndexer,
    ContextAnalyzer,
    pair_programming_engine,
)

__all__ = [
    "PairProgrammingEngine",
    "CodeContext",
    "CodeSuggestion",
    "SuggestionType",
    "RefactoringSuggestion",
    "CodeExplanation",
    "InlineDocumentation",
    "BugDetection",
    "CodeCompletion",
    "ProjectIndexer",
    "ContextAnalyzer",
    "pair_programming_engine",
]
