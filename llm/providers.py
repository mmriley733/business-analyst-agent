"""
LLM Provider Implementations
Owner: Dev (Coder Agent)

Implements provider-specific integrations for Claude, OpenAI, and mock providers.
"""

import asyncio
import json
import logging
import os
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, AsyncGenerator, Dict, List, Optional, Type

from .models import (
    LLMMessage,
    LLMResponse,
    LLMStreamChunk,
    TokenUsage,
    ModelConfig,
    CLAUDE_MODELS,
    OPENAI_MODELS,
    get_model_config,
)

logger = logging.getLogger(__name__)


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    def __init__(self, api_key: Optional[str] = None, **kwargs):
        self.api_key = api_key
        self.config = kwargs

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name."""
        pass

    @property
    @abstractmethod
    def available_models(self) -> Dict[str, ModelConfig]:
        """Available models for this provider."""
        pass

    @abstractmethod
    async def complete(
        self,
        messages: List[LLMMessage],
        model: str,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        tools: Optional[List[Dict[str, Any]]] = None,
        **kwargs,
    ) -> LLMResponse:
        """Generate a completion."""
        pass

    @abstractmethod
    async def stream(
        self,
        messages: List[LLMMessage],
        model: str,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        tools: Optional[List[Dict[str, Any]]] = None,
        **kwargs,
    ) -> AsyncGenerator[LLMStreamChunk, None]:
        """Generate a streaming completion."""
        pass

    def validate_api_key(self) -> bool:
        """Check if API key is configured."""
        return bool(self.api_key)


class ClaudeProvider(LLMProvider):
    """Anthropic Claude API provider."""

    def __init__(self, api_key: Optional[str] = None, **kwargs):
        api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        super().__init__(api_key, **kwargs)
        self._client = None

    @property
    def name(self) -> str:
        return "anthropic"

    @property
    def available_models(self) -> Dict[str, ModelConfig]:
        return CLAUDE_MODELS

    def _get_client(self):
        """Lazy-load the Anthropic client."""
        if self._client is None:
            try:
                import anthropic
                self._client = anthropic.AsyncAnthropic(api_key=self.api_key)
            except ImportError:
                raise ImportError(
                    "anthropic package not installed. Run: pip install anthropic"
                )
        return self._client

    def _convert_messages(
        self, messages: List[LLMMessage]
    ) -> tuple[Optional[str], List[Dict[str, Any]]]:
        """Convert messages to Anthropic format."""
        system_prompt = None
        converted = []

        for msg in messages:
            if msg.role.value == "system":
                system_prompt = msg.content
            else:
                converted.append({
                    "role": msg.role.value,
                    "content": msg.content,
                })

        return system_prompt, converted

    def _convert_tools(
        self, tools: Optional[List[Dict[str, Any]]]
    ) -> Optional[List[Dict[str, Any]]]:
        """Convert tools to Anthropic format."""
        if not tools:
            return None

        converted = []
        for tool in tools:
            converted.append({
                "name": tool["name"],
                "description": tool.get("description", ""),
                "input_schema": tool.get("parameters", {}),
            })
        return converted

    async def complete(
        self,
        messages: List[LLMMessage],
        model: str,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        tools: Optional[List[Dict[str, Any]]] = None,
        **kwargs,
    ) -> LLMResponse:
        """Generate a completion using Claude."""
        client = self._get_client()
        system_prompt, converted_messages = self._convert_messages(messages)
        model_config = get_model_config(model)
        max_tokens = max_tokens or (model_config.max_tokens if model_config else 4096)

        request_kwargs = {
            "model": model,
            "messages": converted_messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }

        if system_prompt:
            request_kwargs["system"] = system_prompt

        if tools:
            request_kwargs["tools"] = self._convert_tools(tools)

        response = await client.messages.create(**request_kwargs)

        # Extract content
        content = ""
        tool_calls = []
        for block in response.content:
            if block.type == "text":
                content += block.text
            elif block.type == "tool_use":
                tool_calls.append({
                    "id": block.id,
                    "type": "function",
                    "function": {
                        "name": block.name,
                        "arguments": json.dumps(block.input),
                    },
                })

        return LLMResponse(
            content=content,
            model=response.model,
            usage=TokenUsage(
                prompt_tokens=response.usage.input_tokens,
                completion_tokens=response.usage.output_tokens,
                total_tokens=response.usage.input_tokens + response.usage.output_tokens,
            ),
            finish_reason=response.stop_reason or "end_turn",
            tool_calls=tool_calls if tool_calls else None,
            raw_response=response.model_dump(),
        )

    async def stream(
        self,
        messages: List[LLMMessage],
        model: str,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        tools: Optional[List[Dict[str, Any]]] = None,
        **kwargs,
    ) -> AsyncGenerator[LLMStreamChunk, None]:
        """Generate a streaming completion using Claude."""
        client = self._get_client()
        system_prompt, converted_messages = self._convert_messages(messages)
        model_config = get_model_config(model)
        max_tokens = max_tokens or (model_config.max_tokens if model_config else 4096)

        request_kwargs = {
            "model": model,
            "messages": converted_messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }

        if system_prompt:
            request_kwargs["system"] = system_prompt

        if tools:
            request_kwargs["tools"] = self._convert_tools(tools)

        accumulated_content = ""

        async with client.messages.stream(**request_kwargs) as stream:
            async for event in stream:
                if event.type == "content_block_delta":
                    if hasattr(event.delta, "text"):
                        delta = event.delta.text
                        accumulated_content += delta
                        yield LLMStreamChunk(
                            content=accumulated_content,
                            delta=delta,
                            model=model,
                        )
                elif event.type == "message_stop":
                    yield LLMStreamChunk(
                        content=accumulated_content,
                        delta="",
                        model=model,
                        finish_reason="end_turn",
                    )


class OpenAIProvider(LLMProvider):
    """OpenAI API provider."""

    def __init__(self, api_key: Optional[str] = None, **kwargs):
        api_key = api_key or os.getenv("OPENAI_API_KEY")
        super().__init__(api_key, **kwargs)
        self._client = None

    @property
    def name(self) -> str:
        return "openai"

    @property
    def available_models(self) -> Dict[str, ModelConfig]:
        return OPENAI_MODELS

    def _get_client(self):
        """Lazy-load the OpenAI client."""
        if self._client is None:
            try:
                import openai
                self._client = openai.AsyncOpenAI(api_key=self.api_key)
            except ImportError:
                raise ImportError(
                    "openai package not installed. Run: pip install openai"
                )
        return self._client

    def _convert_messages(
        self, messages: List[LLMMessage]
    ) -> List[Dict[str, Any]]:
        """Convert messages to OpenAI format."""
        return [msg.to_dict() for msg in messages]

    def _convert_tools(
        self, tools: Optional[List[Dict[str, Any]]]
    ) -> Optional[List[Dict[str, Any]]]:
        """Convert tools to OpenAI format."""
        if not tools:
            return None

        converted = []
        for tool in tools:
            converted.append({
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool.get("description", ""),
                    "parameters": tool.get("parameters", {}),
                },
            })
        return converted

    async def complete(
        self,
        messages: List[LLMMessage],
        model: str,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        tools: Optional[List[Dict[str, Any]]] = None,
        **kwargs,
    ) -> LLMResponse:
        """Generate a completion using OpenAI."""
        client = self._get_client()
        converted_messages = self._convert_messages(messages)
        model_config = get_model_config(model)
        max_tokens = max_tokens or (model_config.max_tokens if model_config else 4096)

        request_kwargs = {
            "model": model,
            "messages": converted_messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }

        if tools:
            request_kwargs["tools"] = self._convert_tools(tools)

        response = await client.chat.completions.create(**request_kwargs)

        choice = response.choices[0]
        tool_calls = None
        if choice.message.tool_calls:
            tool_calls = [
                {
                    "id": tc.id,
                    "type": tc.type,
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in choice.message.tool_calls
            ]

        return LLMResponse(
            content=choice.message.content or "",
            model=response.model,
            usage=TokenUsage(
                prompt_tokens=response.usage.prompt_tokens,
                completion_tokens=response.usage.completion_tokens,
                total_tokens=response.usage.total_tokens,
            ),
            finish_reason=choice.finish_reason,
            tool_calls=tool_calls,
            raw_response=response.model_dump(),
        )

    async def stream(
        self,
        messages: List[LLMMessage],
        model: str,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        tools: Optional[List[Dict[str, Any]]] = None,
        **kwargs,
    ) -> AsyncGenerator[LLMStreamChunk, None]:
        """Generate a streaming completion using OpenAI."""
        client = self._get_client()
        converted_messages = self._convert_messages(messages)
        model_config = get_model_config(model)
        max_tokens = max_tokens or (model_config.max_tokens if model_config else 4096)

        request_kwargs = {
            "model": model,
            "messages": converted_messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": True,
        }

        if tools:
            request_kwargs["tools"] = self._convert_tools(tools)

        accumulated_content = ""

        async for chunk in await client.chat.completions.create(**request_kwargs):
            if chunk.choices:
                choice = chunk.choices[0]
                delta = choice.delta.content or ""
                accumulated_content += delta

                yield LLMStreamChunk(
                    content=accumulated_content,
                    delta=delta,
                    model=model,
                    finish_reason=choice.finish_reason,
                )


class MockProvider(LLMProvider):
    """Mock provider for testing and local development."""

    def __init__(self, api_key: Optional[str] = None, **kwargs):
        super().__init__(api_key or "mock-key", **kwargs)
        self.responses = kwargs.get("responses", [])
        self.response_index = 0

    @property
    def name(self) -> str:
        return "mock"

    @property
    def available_models(self) -> Dict[str, ModelConfig]:
        return {
            "mock-model": ModelConfig(
                provider="mock",
                model_id="mock-model",
                display_name="Mock Model",
                max_tokens=4096,
                context_window=32000,
                supports_streaming=True,
                supports_tools=True,
                input_cost_per_1k=0.0,
                output_cost_per_1k=0.0,
            ),
        }

    def add_response(self, response: str):
        """Add a canned response."""
        self.responses.append(response)

    async def complete(
        self,
        messages: List[LLMMessage],
        model: str,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        tools: Optional[List[Dict[str, Any]]] = None,
        **kwargs,
    ) -> LLMResponse:
        """Generate a mock completion."""
        # Use canned response if available
        if self.responses:
            content = self.responses[self.response_index % len(self.responses)]
            self.response_index += 1
        else:
            # Generate a simple response based on the last message
            last_msg = messages[-1] if messages else None
            if last_msg:
                content = f"Mock response to: {last_msg.content[:50]}..."
            else:
                content = "Mock response"

        # Simulate token usage
        prompt_tokens = sum(len(m.content.split()) * 1.3 for m in messages)
        completion_tokens = len(content.split()) * 1.3

        return LLMResponse(
            content=content,
            model=model,
            usage=TokenUsage(
                prompt_tokens=int(prompt_tokens),
                completion_tokens=int(completion_tokens),
                total_tokens=int(prompt_tokens + completion_tokens),
            ),
            finish_reason="stop",
        )

    async def stream(
        self,
        messages: List[LLMMessage],
        model: str,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        tools: Optional[List[Dict[str, Any]]] = None,
        **kwargs,
    ) -> AsyncGenerator[LLMStreamChunk, None]:
        """Generate a mock streaming completion."""
        response = await self.complete(messages, model, max_tokens, temperature)
        words = response.content.split()
        accumulated = ""

        for i, word in enumerate(words):
            delta = word + " "
            accumulated += delta
            is_final = i == len(words) - 1

            yield LLMStreamChunk(
                content=accumulated.strip(),
                delta=delta,
                model=model,
                finish_reason="stop" if is_final else None,
            )

            # Simulate streaming delay
            await asyncio.sleep(0.05)


# Provider registry
_PROVIDERS: Dict[str, Type[LLMProvider]] = {
    "anthropic": ClaudeProvider,
    "openai": OpenAIProvider,
    "mock": MockProvider,
}


def get_provider(
    name: str, api_key: Optional[str] = None, **kwargs
) -> LLMProvider:
    """Get a provider instance by name."""
    if name not in _PROVIDERS:
        raise ValueError(f"Unknown provider: {name}. Available: {list(_PROVIDERS.keys())}")
    return _PROVIDERS[name](api_key=api_key, **kwargs)


def list_providers() -> List[str]:
    """List available provider names."""
    return list(_PROVIDERS.keys())


def register_provider(name: str, provider_class: Type[LLMProvider]):
    """Register a custom provider."""
    _PROVIDERS[name] = provider_class
