"""
LLM Data Models
Owner: Dev (Coder Agent)

Defines data structures for LLM interactions.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union


class MessageRole(Enum):
    """Role of a message in a conversation."""
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


@dataclass
class LLMMessage:
    """A single message in an LLM conversation."""
    role: MessageRole
    content: str
    name: Optional[str] = None
    tool_call_id: Optional[str] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API calls."""
        result = {
            "role": self.role.value,
            "content": self.content,
        }
        if self.name:
            result["name"] = self.name
        if self.tool_call_id:
            result["tool_call_id"] = self.tool_call_id
        if self.tool_calls:
            result["tool_calls"] = self.tool_calls
        return result

    @classmethod
    def system(cls, content: str) -> "LLMMessage":
        """Create a system message."""
        return cls(role=MessageRole.SYSTEM, content=content)

    @classmethod
    def user(cls, content: str) -> "LLMMessage":
        """Create a user message."""
        return cls(role=MessageRole.USER, content=content)

    @classmethod
    def assistant(cls, content: str) -> "LLMMessage":
        """Create an assistant message."""
        return cls(role=MessageRole.ASSISTANT, content=content)


@dataclass
class TokenUsage:
    """Token usage statistics."""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0

    def __add__(self, other: "TokenUsage") -> "TokenUsage":
        return TokenUsage(
            prompt_tokens=self.prompt_tokens + other.prompt_tokens,
            completion_tokens=self.completion_tokens + other.completion_tokens,
            total_tokens=self.total_tokens + other.total_tokens,
        )

    def to_dict(self) -> Dict[str, int]:
        return {
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
        }


@dataclass
class LLMResponse:
    """Response from an LLM provider."""
    content: str
    model: str
    usage: TokenUsage
    finish_reason: str
    created_at: datetime = field(default_factory=datetime.utcnow)
    tool_calls: Optional[List[Dict[str, Any]]] = None
    raw_response: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "content": self.content,
            "model": self.model,
            "usage": self.usage.to_dict(),
            "finish_reason": self.finish_reason,
            "created_at": self.created_at.isoformat(),
            "tool_calls": self.tool_calls,
        }


@dataclass
class LLMStreamChunk:
    """A chunk from a streaming LLM response."""
    content: str
    delta: str
    model: str
    finish_reason: Optional[str] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None

    @property
    def is_final(self) -> bool:
        """Check if this is the final chunk."""
        return self.finish_reason is not None


@dataclass
class ModelConfig:
    """Configuration for an LLM model."""
    provider: str
    model_id: str
    display_name: str
    max_tokens: int
    context_window: int
    supports_streaming: bool = True
    supports_tools: bool = True
    supports_vision: bool = False
    input_cost_per_1k: float = 0.0  # Cost per 1K input tokens
    output_cost_per_1k: float = 0.0  # Cost per 1K output tokens

    def to_dict(self) -> Dict[str, Any]:
        return {
            "provider": self.provider,
            "model_id": self.model_id,
            "display_name": self.display_name,
            "max_tokens": self.max_tokens,
            "context_window": self.context_window,
            "supports_streaming": self.supports_streaming,
            "supports_tools": self.supports_tools,
            "supports_vision": self.supports_vision,
            "input_cost_per_1k": self.input_cost_per_1k,
            "output_cost_per_1k": self.output_cost_per_1k,
        }


# Pre-defined model configurations
CLAUDE_MODELS = {
    "claude-3-opus-20240229": ModelConfig(
        provider="anthropic",
        model_id="claude-3-opus-20240229",
        display_name="Claude 3 Opus",
        max_tokens=4096,
        context_window=200000,
        supports_vision=True,
        input_cost_per_1k=0.015,
        output_cost_per_1k=0.075,
    ),
    "claude-3-sonnet-20240229": ModelConfig(
        provider="anthropic",
        model_id="claude-3-sonnet-20240229",
        display_name="Claude 3 Sonnet",
        max_tokens=4096,
        context_window=200000,
        supports_vision=True,
        input_cost_per_1k=0.003,
        output_cost_per_1k=0.015,
    ),
    "claude-3-haiku-20240307": ModelConfig(
        provider="anthropic",
        model_id="claude-3-haiku-20240307",
        display_name="Claude 3 Haiku",
        max_tokens=4096,
        context_window=200000,
        supports_vision=True,
        input_cost_per_1k=0.00025,
        output_cost_per_1k=0.00125,
    ),
    "claude-3-5-sonnet-20241022": ModelConfig(
        provider="anthropic",
        model_id="claude-3-5-sonnet-20241022",
        display_name="Claude 3.5 Sonnet",
        max_tokens=8192,
        context_window=200000,
        supports_vision=True,
        input_cost_per_1k=0.003,
        output_cost_per_1k=0.015,
    ),
}

OPENAI_MODELS = {
    "gpt-4-turbo-preview": ModelConfig(
        provider="openai",
        model_id="gpt-4-turbo-preview",
        display_name="GPT-4 Turbo",
        max_tokens=4096,
        context_window=128000,
        supports_vision=True,
        input_cost_per_1k=0.01,
        output_cost_per_1k=0.03,
    ),
    "gpt-4o": ModelConfig(
        provider="openai",
        model_id="gpt-4o",
        display_name="GPT-4o",
        max_tokens=4096,
        context_window=128000,
        supports_vision=True,
        input_cost_per_1k=0.005,
        output_cost_per_1k=0.015,
    ),
    "gpt-4o-mini": ModelConfig(
        provider="openai",
        model_id="gpt-4o-mini",
        display_name="GPT-4o Mini",
        max_tokens=16384,
        context_window=128000,
        supports_vision=True,
        input_cost_per_1k=0.00015,
        output_cost_per_1k=0.0006,
    ),
    "gpt-3.5-turbo": ModelConfig(
        provider="openai",
        model_id="gpt-3.5-turbo",
        display_name="GPT-3.5 Turbo",
        max_tokens=4096,
        context_window=16385,
        supports_vision=False,
        input_cost_per_1k=0.0005,
        output_cost_per_1k=0.0015,
    ),
}

ALL_MODELS = {**CLAUDE_MODELS, **OPENAI_MODELS}


def get_model_config(model_id: str) -> Optional[ModelConfig]:
    """Get configuration for a model by ID."""
    return ALL_MODELS.get(model_id)
