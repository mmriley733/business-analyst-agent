"""
Snippets Module
Owner: Dev (Coder Agent)

Code snippet management with semantic search, versioning,
and context-aware suggestions.
"""

from .manager import (
    SnippetManager,
    Snippet,
    SnippetVersion,
    SnippetLanguage,
    SnippetCategory,
    SnippetUsage,
    SnippetSuggestion,
    SnippetSearchEngine,
    SnippetTagger,
    SnippetRepository,
    ContextAwareSuggester,
    snippet_manager,
)

__all__ = [
    "SnippetManager",
    "Snippet",
    "SnippetVersion",
    "SnippetLanguage",
    "SnippetCategory",
    "SnippetUsage",
    "SnippetSuggestion",
    "SnippetSearchEngine",
    "SnippetTagger",
    "SnippetRepository",
    "ContextAwareSuggester",
    "snippet_manager",
]
