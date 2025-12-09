"""
LLM Manager
Owner: Dev (Coder Agent)

Central manager for LLM operations with provider routing,
cost tracking, and unified interface.
"""

import asyncio
import logging
from typing import Any, AsyncGenerator, Dict, List, Optional

from .models import (
    LLMMessage,
    LLMResponse,
    LLMStreamChunk,
    TokenUsage,
    ModelConfig,
    ALL_MODELS,
)
from .providers import LLMProvider, get_provider, list_providers
from .cost import CostTracker, CostEstimate

logger = logging.getLogger(__name__)


class LLMManager:
    """
    Central manager for all LLM operations.

    Features:
    - Multi-provider support with automatic routing
    - Unified API for completions and streaming
    - Cost tracking and budget management
    - Retry logic and error handling
    - Agent and workflow context tracking
    """

    def __init__(
        self,
        default_provider: str = "anthropic",
        default_model: Optional[str] = None,
        budget_limit: Optional[float] = None,
        api_keys: Optional[Dict[str, str]] = None,
    ):
        self.default_provider = default_provider
        self.default_model = default_model
        self.api_keys = api_keys or {}
        self._providers: Dict[str, LLMProvider] = {}
        self.cost_tracker = CostTracker(budget_limit=budget_limit)

    def _get_provider(self, name: str) -> LLMProvider:
        """Get or create a provider instance."""
        if name not in self._providers:
            api_key = self.api_keys.get(name)
            self._providers[name] = get_provider(name, api_key=api_key)
        return self._providers[name]

    def _resolve_provider_and_model(
        self,
        model: Optional[str] = None,
        provider: Optional[str] = None,
    ) -> tuple[str, str]:
        """Resolve provider and model from inputs."""
        # If model specified, infer provider
        if model:
            config = ALL_MODELS.get(model)
            if config:
                provider = provider or config.provider
            else:
                provider = provider or self.default_provider

        # Use defaults if not specified
        provider = provider or self.default_provider
        model = model or self.default_model

        # If still no model, use first model from provider
        if not model:
            prov = self._get_provider(provider)
            models = list(prov.available_models.keys())
            if models:
                model = models[0]
            else:
                raise ValueError(f"No models available for provider {provider}")

        return provider, model

    async def complete(
        self,
        messages: List[LLMMessage],
        model: Optional[str] = None,
        provider: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        tools: Optional[List[Dict[str, Any]]] = None,
        agent_id: Optional[str] = None,
        workflow_id: Optional[str] = None,
        **kwargs,
    ) -> LLMResponse:
        """
        Generate a completion using the appropriate provider.

        Args:
            messages: Conversation messages
            model: Model ID to use (optional, uses default)
            provider: Provider name (optional, inferred from model)
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            tools: Tool definitions for function calling
            agent_id: Agent ID for cost attribution
            workflow_id: Workflow ID for cost attribution
            **kwargs: Additional provider-specific options

        Returns:
            LLMResponse with content and usage stats
        """
        provider_name, model_name = self._resolve_provider_and_model(model, provider)
        prov = self._get_provider(provider_name)

        logger.info(f"LLM request: provider={provider_name}, model={model_name}")

        response = await prov.complete(
            messages=messages,
            model=model_name,
            max_tokens=max_tokens,
            temperature=temperature,
            tools=tools,
            **kwargs,
        )

        # Track usage
        self.cost_tracker.record_usage(
            model=model_name,
            usage=response.usage,
            provider=provider_name,
            agent_id=agent_id,
            workflow_id=workflow_id,
        )

        logger.info(
            f"LLM response: tokens={response.usage.total_tokens}, "
            f"finish={response.finish_reason}"
        )

        return response

    async def stream(
        self,
        messages: List[LLMMessage],
        model: Optional[str] = None,
        provider: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        tools: Optional[List[Dict[str, Any]]] = None,
        agent_id: Optional[str] = None,
        workflow_id: Optional[str] = None,
        **kwargs,
    ) -> AsyncGenerator[LLMStreamChunk, None]:
        """
        Generate a streaming completion.

        Yields:
            LLMStreamChunk objects as content is generated
        """
        provider_name, model_name = self._resolve_provider_and_model(model, provider)
        prov = self._get_provider(provider_name)

        logger.info(f"LLM stream request: provider={provider_name}, model={model_name}")

        total_content = ""
        async for chunk in prov.stream(
            messages=messages,
            model=model_name,
            max_tokens=max_tokens,
            temperature=temperature,
            tools=tools,
            **kwargs,
        ):
            total_content = chunk.content
            yield chunk

        # Estimate token usage for streaming (not exact)
        prompt_tokens = sum(len(m.content.split()) * 1.3 for m in messages)
        completion_tokens = len(total_content.split()) * 1.3
        estimated_usage = TokenUsage(
            prompt_tokens=int(prompt_tokens),
            completion_tokens=int(completion_tokens),
            total_tokens=int(prompt_tokens + completion_tokens),
        )

        self.cost_tracker.record_usage(
            model=model_name,
            usage=estimated_usage,
            provider=provider_name,
            agent_id=agent_id,
            workflow_id=workflow_id,
            metadata={"streaming": True, "estimated": True},
        )

    async def chat(
        self,
        user_message: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        provider: Optional[str] = None,
        **kwargs,
    ) -> str:
        """
        Simple chat interface for single-turn conversations.

        Args:
            user_message: The user's message
            system_prompt: Optional system prompt
            model: Model to use
            provider: Provider to use
            **kwargs: Additional options

        Returns:
            The assistant's response text
        """
        messages = []
        if system_prompt:
            messages.append(LLMMessage.system(system_prompt))
        messages.append(LLMMessage.user(user_message))

        response = await self.complete(
            messages=messages,
            model=model,
            provider=provider,
            **kwargs,
        )

        return response.content

    async def multi_turn_chat(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        provider: Optional[str] = None,
        **kwargs,
    ) -> str:
        """
        Multi-turn chat with history.

        Args:
            messages: List of {"role": "user|assistant", "content": "..."}
            system_prompt: Optional system prompt
            model: Model to use
            provider: Provider to use
            **kwargs: Additional options

        Returns:
            The assistant's response text
        """
        llm_messages = []
        if system_prompt:
            llm_messages.append(LLMMessage.system(system_prompt))

        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if role == "user":
                llm_messages.append(LLMMessage.user(content))
            elif role == "assistant":
                llm_messages.append(LLMMessage.assistant(content))

        response = await self.complete(
            messages=llm_messages,
            model=model,
            provider=provider,
            **kwargs,
        )

        return response.content

    def estimate_cost(
        self,
        model: str,
        input_tokens: int,
        output_tokens: int,
    ) -> CostEstimate:
        """Estimate cost for a given number of tokens."""
        return self.cost_tracker.estimate_cost(model, input_tokens, output_tokens)

    def get_available_models(self) -> Dict[str, ModelConfig]:
        """Get all available models across providers."""
        return ALL_MODELS

    def get_provider_models(self, provider: str) -> Dict[str, ModelConfig]:
        """Get available models for a specific provider."""
        prov = self._get_provider(provider)
        return prov.available_models

    def get_usage_stats(self) -> Dict[str, Any]:
        """Get current usage statistics."""
        return {
            "total_cost": self.cost_tracker.get_total_cost(),
            "total_tokens": self.cost_tracker.get_total_tokens().to_dict(),
            "budget_status": self.cost_tracker.get_budget_status(),
            "by_model": self.cost_tracker.get_usage_by_model(),
            "by_agent": self.cost_tracker.get_usage_by_agent(),
            "by_workflow": self.cost_tracker.get_usage_by_workflow(),
            "daily_summary": self.cost_tracker.get_daily_summary(),
        }

    def set_budget(self, limit: float):
        """Set or update the budget limit."""
        self.cost_tracker.budget_limit = limit

    def on_budget_alert(self, callback: callable):
        """Register a callback for budget alerts."""
        self.cost_tracker.on_alert(callback)


# Global instance for convenience
_default_manager: Optional[LLMManager] = None


def get_llm_manager() -> LLMManager:
    """Get the default LLM manager instance."""
    global _default_manager
    if _default_manager is None:
        _default_manager = LLMManager()
    return _default_manager


def configure_llm(
    default_provider: str = "anthropic",
    default_model: Optional[str] = None,
    budget_limit: Optional[float] = None,
    api_keys: Optional[Dict[str, str]] = None,
) -> LLMManager:
    """Configure and return the default LLM manager."""
    global _default_manager
    _default_manager = LLMManager(
        default_provider=default_provider,
        default_model=default_model,
        budget_limit=budget_limit,
        api_keys=api_keys,
    )
    return _default_manager
