"""
LLM Provider Abstraction Layer
Owner: Dev (Coder Agent)

Provides a unified interface for multiple LLM providers with
streaming support, token tracking, and cost estimation.
"""

from .providers import (
    LLMProvider,
    ClaudeProvider,
    OpenAIProvider,
    MockProvider,
    get_provider,
    list_providers,
)
from .models import (
    LLMMessage,
    LLMResponse,
    LLMStreamChunk,
    TokenUsage,
    ModelConfig,
)
from .manager import LLMManager
from .cost import CostTracker, CostEstimate

__all__ = [
    # Providers
    "LLMProvider",
    "ClaudeProvider",
    "OpenAIProvider",
    "MockProvider",
    "get_provider",
    "list_providers",
    # Models
    "LLMMessage",
    "LLMResponse",
    "LLMStreamChunk",
    "TokenUsage",
    "ModelConfig",
    # Manager
    "LLMManager",
    # Cost
    "CostTracker",
    "CostEstimate",
]
