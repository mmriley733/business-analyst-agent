"""
Model Registry
Owner: Dev (Coder Agent)

Registry for AI model metadata and capabilities.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class ModelCapability(str, Enum):
    """Model capability categories."""
    TEXT_GENERATION = "text_generation"
    CODE_GENERATION = "code_generation"
    REASONING = "reasoning"
    ANALYSIS = "analysis"
    SUMMARIZATION = "summarization"
    TRANSLATION = "translation"
    CONVERSATION = "conversation"
    FUNCTION_CALLING = "function_calling"
    VISION = "vision"
    EMBEDDING = "embedding"


class ModelProvider(str, Enum):
    """AI model providers."""
    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    GOOGLE = "google"
    COHERE = "cohere"
    LOCAL = "local"


@dataclass
class PricingInfo:
    """Model pricing information."""
    input_cost_per_1k: float = 0.0  # Cost per 1000 input tokens
    output_cost_per_1k: float = 0.0  # Cost per 1000 output tokens
    cached_input_cost_per_1k: float = 0.0  # Cost for cached inputs
    currency: str = "USD"
    effective_date: datetime = field(default_factory=datetime.utcnow)

    def estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """Estimate cost for token usage."""
        input_cost = (input_tokens / 1000) * self.input_cost_per_1k
        output_cost = (output_tokens / 1000) * self.output_cost_per_1k
        return input_cost + output_cost


@dataclass
class ModelInfo:
    """Complete model information."""
    id: str = ""
    name: str = ""
    provider: ModelProvider = ModelProvider.ANTHROPIC
    version: str = ""

    # Capabilities
    capabilities: List[ModelCapability] = field(default_factory=list)
    capability_scores: Dict[str, float] = field(default_factory=dict)  # 0-100

    # Limits
    context_window: int = 0
    max_output_tokens: int = 0

    # Performance
    avg_latency_ms: float = 0.0
    throughput_tokens_per_sec: float = 0.0

    # Pricing
    pricing: PricingInfo = field(default_factory=PricingInfo)

    # Quality
    quality_score: float = 0.0  # 0-100
    reliability_score: float = 0.0  # 0-100

    # Status
    available: bool = True
    deprecated: bool = False
    deprecation_date: Optional[datetime] = None

    # Metadata
    description: str = ""
    release_date: Optional[datetime] = None
    tags: List[str] = field(default_factory=list)

    def supports(self, capability: ModelCapability) -> bool:
        """Check if model supports a capability."""
        return capability in self.capabilities

    def get_capability_score(self, capability: ModelCapability) -> float:
        """Get score for a specific capability."""
        return self.capability_scores.get(capability.value, 0.0)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "provider": self.provider.value,
            "version": self.version,
            "capabilities": [c.value for c in self.capabilities],
            "capability_scores": self.capability_scores,
            "context_window": self.context_window,
            "max_output_tokens": self.max_output_tokens,
            "avg_latency_ms": self.avg_latency_ms,
            "quality_score": self.quality_score,
            "reliability_score": self.reliability_score,
            "available": self.available,
            "deprecated": self.deprecated,
            "pricing": {
                "input_cost_per_1k": self.pricing.input_cost_per_1k,
                "output_cost_per_1k": self.pricing.output_cost_per_1k,
            },
        }


class ModelRegistry:
    """
    Registry for AI models.

    Features:
    - Model metadata management
    - Capability tracking
    - Availability monitoring
    - Version management
    """

    # Default model catalog
    DEFAULT_MODELS = [
        ModelInfo(
            id="claude-opus-4-5-20251101",
            name="Claude Opus 4.5",
            provider=ModelProvider.ANTHROPIC,
            version="4.5",
            capabilities=[
                ModelCapability.TEXT_GENERATION,
                ModelCapability.CODE_GENERATION,
                ModelCapability.REASONING,
                ModelCapability.ANALYSIS,
                ModelCapability.CONVERSATION,
                ModelCapability.FUNCTION_CALLING,
                ModelCapability.VISION,
            ],
            capability_scores={
                "reasoning": 98,
                "code_generation": 95,
                "analysis": 97,
                "conversation": 96,
            },
            context_window=200000,
            max_output_tokens=32000,
            avg_latency_ms=2000,
            quality_score=98,
            reliability_score=99,
            pricing=PricingInfo(input_cost_per_1k=0.015, output_cost_per_1k=0.075),
            description="Most capable Claude model for complex tasks",
        ),
        ModelInfo(
            id="claude-sonnet-4-20250514",
            name="Claude Sonnet 4",
            provider=ModelProvider.ANTHROPIC,
            version="4.0",
            capabilities=[
                ModelCapability.TEXT_GENERATION,
                ModelCapability.CODE_GENERATION,
                ModelCapability.REASONING,
                ModelCapability.ANALYSIS,
                ModelCapability.CONVERSATION,
                ModelCapability.FUNCTION_CALLING,
                ModelCapability.VISION,
            ],
            capability_scores={
                "reasoning": 92,
                "code_generation": 93,
                "analysis": 90,
                "conversation": 92,
            },
            context_window=200000,
            max_output_tokens=16000,
            avg_latency_ms=1000,
            quality_score=92,
            reliability_score=98,
            pricing=PricingInfo(input_cost_per_1k=0.003, output_cost_per_1k=0.015),
            description="Balanced performance and cost for most tasks",
        ),
        ModelInfo(
            id="claude-haiku-3-5-20241022",
            name="Claude Haiku 3.5",
            provider=ModelProvider.ANTHROPIC,
            version="3.5",
            capabilities=[
                ModelCapability.TEXT_GENERATION,
                ModelCapability.CODE_GENERATION,
                ModelCapability.CONVERSATION,
                ModelCapability.FUNCTION_CALLING,
            ],
            capability_scores={
                "reasoning": 78,
                "code_generation": 80,
                "conversation": 82,
            },
            context_window=200000,
            max_output_tokens=8000,
            avg_latency_ms=500,
            quality_score=80,
            reliability_score=99,
            pricing=PricingInfo(input_cost_per_1k=0.0008, output_cost_per_1k=0.004),
            description="Fast and cost-effective for simpler tasks",
        ),
        ModelInfo(
            id="gpt-4o",
            name="GPT-4o",
            provider=ModelProvider.OPENAI,
            version="4o",
            capabilities=[
                ModelCapability.TEXT_GENERATION,
                ModelCapability.CODE_GENERATION,
                ModelCapability.REASONING,
                ModelCapability.CONVERSATION,
                ModelCapability.FUNCTION_CALLING,
                ModelCapability.VISION,
            ],
            capability_scores={
                "reasoning": 90,
                "code_generation": 88,
                "conversation": 90,
            },
            context_window=128000,
            max_output_tokens=16000,
            avg_latency_ms=800,
            quality_score=90,
            reliability_score=97,
            pricing=PricingInfo(input_cost_per_1k=0.005, output_cost_per_1k=0.015),
            description="OpenAI's latest multimodal model",
        ),
    ]

    def __init__(self):
        self._models: Dict[str, ModelInfo] = {}
        self._by_provider: Dict[ModelProvider, List[str]] = {}
        self._by_capability: Dict[ModelCapability, List[str]] = {}

        # Load default models
        for model in self.DEFAULT_MODELS:
            self.register(model)

    def register(self, model: ModelInfo):
        """Register a model in the registry."""
        self._models[model.id] = model

        # Index by provider
        if model.provider not in self._by_provider:
            self._by_provider[model.provider] = []
        if model.id not in self._by_provider[model.provider]:
            self._by_provider[model.provider].append(model.id)

        # Index by capability
        for capability in model.capabilities:
            if capability not in self._by_capability:
                self._by_capability[capability] = []
            if model.id not in self._by_capability[capability]:
                self._by_capability[capability].append(model.id)

        logger.info(f"Registered model: {model.id}")

    def get(self, model_id: str) -> Optional[ModelInfo]:
        """Get a model by ID."""
        return self._models.get(model_id)

    def list(
        self,
        provider: ModelProvider = None,
        capability: ModelCapability = None,
        available_only: bool = True,
    ) -> List[ModelInfo]:
        """List models with optional filters."""
        if provider:
            model_ids = self._by_provider.get(provider, [])
        elif capability:
            model_ids = self._by_capability.get(capability, [])
        else:
            model_ids = list(self._models.keys())

        models = [self._models[mid] for mid in model_ids if mid in self._models]

        if available_only:
            models = [m for m in models if m.available and not m.deprecated]

        return models

    def find_by_capability(
        self,
        capabilities: List[ModelCapability],
        min_score: float = 0.0,
    ) -> List[ModelInfo]:
        """Find models supporting all specified capabilities."""
        matching = []

        for model in self._models.values():
            if not model.available or model.deprecated:
                continue

            # Check all capabilities
            has_all = all(model.supports(cap) for cap in capabilities)
            if not has_all:
                continue

            # Check minimum score
            if min_score > 0:
                avg_score = sum(
                    model.get_capability_score(cap) for cap in capabilities
                ) / len(capabilities)
                if avg_score < min_score:
                    continue

            matching.append(model)

        # Sort by quality score
        return sorted(matching, key=lambda m: m.quality_score, reverse=True)

    def update_availability(self, model_id: str, available: bool):
        """Update model availability."""
        model = self._models.get(model_id)
        if model:
            model.available = available
            logger.info(f"Model {model_id} availability: {available}")

    def update_metrics(
        self,
        model_id: str,
        latency_ms: float = None,
        quality_score: float = None,
        reliability_score: float = None,
    ):
        """Update model performance metrics."""
        model = self._models.get(model_id)
        if not model:
            return

        if latency_ms is not None:
            # Rolling average
            model.avg_latency_ms = (model.avg_latency_ms + latency_ms) / 2

        if quality_score is not None:
            model.quality_score = quality_score

        if reliability_score is not None:
            model.reliability_score = reliability_score

    def deprecate(self, model_id: str, deprecation_date: datetime = None):
        """Mark a model as deprecated."""
        model = self._models.get(model_id)
        if model:
            model.deprecated = True
            model.deprecation_date = deprecation_date or datetime.utcnow()
            logger.warning(f"Model deprecated: {model_id}")

    def get_stats(self) -> Dict[str, Any]:
        """Get registry statistics."""
        all_models = list(self._models.values())
        available = [m for m in all_models if m.available and not m.deprecated]

        return {
            "total_models": len(all_models),
            "available_models": len(available),
            "by_provider": {
                provider.value: len(models)
                for provider, models in self._by_provider.items()
            },
            "capabilities_covered": len(self._by_capability),
        }
