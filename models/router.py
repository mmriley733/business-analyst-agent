"""
Model Router
Owner: Dev (Coder Agent)

Intelligent model routing and selection.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
import uuid

from .registry import ModelRegistry, ModelInfo, ModelCapability

logger = logging.getLogger(__name__)


class RoutingStrategy(str, Enum):
    """Model routing strategies."""
    QUALITY_FIRST = "quality_first"  # Best quality model
    COST_FIRST = "cost_first"  # Cheapest model
    LATENCY_FIRST = "latency_first"  # Fastest model
    BALANCED = "balanced"  # Balance of all factors
    CAPABILITY_MATCH = "capability_match"  # Best for specific capability
    CUSTOM = "custom"  # Custom routing function


@dataclass
class RoutingContext:
    """Context for routing decisions."""
    task_type: str = ""
    capabilities_required: List[ModelCapability] = field(default_factory=list)
    max_latency_ms: Optional[float] = None
    max_cost_per_request: Optional[float] = None
    estimated_input_tokens: int = 1000
    estimated_output_tokens: int = 1000
    quality_threshold: float = 0.0
    priority: str = "normal"  # low, normal, high
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RoutingDecision:
    """Result of a routing decision."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    model_id: str = ""
    model_name: str = ""

    # Decision factors
    strategy: RoutingStrategy = RoutingStrategy.BALANCED
    score: float = 0.0
    factors: Dict[str, float] = field(default_factory=dict)

    # Alternatives
    alternatives: List[str] = field(default_factory=list)

    # Reasoning
    reason: str = ""

    # Timestamp
    decided_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "model_id": self.model_id,
            "model_name": self.model_name,
            "strategy": self.strategy.value,
            "score": self.score,
            "factors": self.factors,
            "alternatives": self.alternatives,
            "reason": self.reason,
            "decided_at": self.decided_at.isoformat(),
        }


class ModelRouter:
    """
    Routes requests to the optimal model.

    Features:
    - Multiple routing strategies
    - Capability-based selection
    - Cost and latency constraints
    - Custom routing functions
    - A/B testing support
    """

    def __init__(self, registry: ModelRegistry = None):
        self.registry = registry or ModelRegistry()
        self._custom_routers: Dict[str, Callable] = {}
        self._routing_history: List[RoutingDecision] = []
        self._weights = {
            "quality": 0.4,
            "cost": 0.3,
            "latency": 0.2,
            "reliability": 0.1,
        }

    def set_weights(
        self,
        quality: float = 0.4,
        cost: float = 0.3,
        latency: float = 0.2,
        reliability: float = 0.1,
    ):
        """Set scoring weights for balanced routing."""
        total = quality + cost + latency + reliability
        self._weights = {
            "quality": quality / total,
            "cost": cost / total,
            "latency": latency / total,
            "reliability": reliability / total,
        }

    def register_custom_router(self, name: str, router_fn: Callable):
        """Register a custom routing function."""
        self._custom_routers[name] = router_fn

    def route(
        self,
        context: RoutingContext,
        strategy: RoutingStrategy = RoutingStrategy.BALANCED,
        custom_router_name: str = None,
    ) -> RoutingDecision:
        """
        Route a request to the optimal model.

        Args:
            context: Routing context with requirements
            strategy: Routing strategy to use
            custom_router_name: Name of custom router if strategy is CUSTOM

        Returns:
            Routing decision with selected model
        """
        # Get candidate models
        candidates = self._get_candidates(context)

        if not candidates:
            return RoutingDecision(
                strategy=strategy,
                reason="No suitable models found",
            )

        # Apply routing strategy
        if strategy == RoutingStrategy.CUSTOM and custom_router_name:
            router = self._custom_routers.get(custom_router_name)
            if router:
                decision = router(context, candidates)
            else:
                decision = self._route_balanced(context, candidates)
        elif strategy == RoutingStrategy.QUALITY_FIRST:
            decision = self._route_quality_first(context, candidates)
        elif strategy == RoutingStrategy.COST_FIRST:
            decision = self._route_cost_first(context, candidates)
        elif strategy == RoutingStrategy.LATENCY_FIRST:
            decision = self._route_latency_first(context, candidates)
        elif strategy == RoutingStrategy.CAPABILITY_MATCH:
            decision = self._route_capability_match(context, candidates)
        else:
            decision = self._route_balanced(context, candidates)

        decision.strategy = strategy

        # Record history
        self._routing_history.append(decision)

        logger.info(f"Routed to {decision.model_id}: {decision.reason}")
        return decision

    def _get_candidates(self, context: RoutingContext) -> List[ModelInfo]:
        """Get candidate models based on context requirements."""
        # Start with all available models
        candidates = self.registry.list(available_only=True)

        # Filter by required capabilities
        if context.capabilities_required:
            candidates = [
                m for m in candidates
                if all(m.supports(cap) for cap in context.capabilities_required)
            ]

        # Filter by latency constraint
        if context.max_latency_ms:
            candidates = [
                m for m in candidates
                if m.avg_latency_ms <= context.max_latency_ms
            ]

        # Filter by cost constraint
        if context.max_cost_per_request:
            candidates = [
                m for m in candidates
                if m.pricing.estimate_cost(
                    context.estimated_input_tokens,
                    context.estimated_output_tokens
                ) <= context.max_cost_per_request
            ]

        # Filter by quality threshold
        if context.quality_threshold > 0:
            candidates = [
                m for m in candidates
                if m.quality_score >= context.quality_threshold
            ]

        return candidates

    def _route_quality_first(
        self,
        context: RoutingContext,
        candidates: List[ModelInfo],
    ) -> RoutingDecision:
        """Route to highest quality model."""
        sorted_candidates = sorted(
            candidates,
            key=lambda m: m.quality_score,
            reverse=True
        )

        best = sorted_candidates[0]

        return RoutingDecision(
            model_id=best.id,
            model_name=best.name,
            score=best.quality_score,
            factors={"quality": best.quality_score},
            alternatives=[m.id for m in sorted_candidates[1:3]],
            reason=f"Highest quality score: {best.quality_score}",
        )

    def _route_cost_first(
        self,
        context: RoutingContext,
        candidates: List[ModelInfo],
    ) -> RoutingDecision:
        """Route to cheapest model."""
        def estimate_cost(m: ModelInfo) -> float:
            return m.pricing.estimate_cost(
                context.estimated_input_tokens,
                context.estimated_output_tokens
            )

        sorted_candidates = sorted(candidates, key=estimate_cost)
        best = sorted_candidates[0]
        cost = estimate_cost(best)

        return RoutingDecision(
            model_id=best.id,
            model_name=best.name,
            score=100 - cost * 100,  # Invert cost for score
            factors={"cost": cost},
            alternatives=[m.id for m in sorted_candidates[1:3]],
            reason=f"Lowest cost: ${cost:.4f} per request",
        )

    def _route_latency_first(
        self,
        context: RoutingContext,
        candidates: List[ModelInfo],
    ) -> RoutingDecision:
        """Route to fastest model."""
        sorted_candidates = sorted(
            candidates,
            key=lambda m: m.avg_latency_ms
        )

        best = sorted_candidates[0]

        return RoutingDecision(
            model_id=best.id,
            model_name=best.name,
            score=100 - best.avg_latency_ms / 100,  # Lower is better
            factors={"latency": best.avg_latency_ms},
            alternatives=[m.id for m in sorted_candidates[1:3]],
            reason=f"Lowest latency: {best.avg_latency_ms}ms",
        )

    def _route_capability_match(
        self,
        context: RoutingContext,
        candidates: List[ModelInfo],
    ) -> RoutingDecision:
        """Route to model with best capability match."""
        def capability_score(m: ModelInfo) -> float:
            scores = [
                m.get_capability_score(cap)
                for cap in context.capabilities_required
            ]
            return sum(scores) / len(scores) if scores else m.quality_score

        sorted_candidates = sorted(
            candidates,
            key=capability_score,
            reverse=True
        )

        best = sorted_candidates[0]
        score = capability_score(best)

        return RoutingDecision(
            model_id=best.id,
            model_name=best.name,
            score=score,
            factors={cap.value: best.get_capability_score(cap) for cap in context.capabilities_required},
            alternatives=[m.id for m in sorted_candidates[1:3]],
            reason=f"Best capability match: {score:.1f} avg score",
        )

    def _route_balanced(
        self,
        context: RoutingContext,
        candidates: List[ModelInfo],
    ) -> RoutingDecision:
        """Route using balanced scoring across all factors."""

        def calculate_score(m: ModelInfo) -> tuple:
            # Normalize quality (0-100)
            quality = m.quality_score

            # Normalize cost (invert, 0-100)
            cost = m.pricing.estimate_cost(
                context.estimated_input_tokens,
                context.estimated_output_tokens
            )
            cost_score = max(0, 100 - cost * 1000)  # Lower cost = higher score

            # Normalize latency (invert, 0-100)
            latency_score = max(0, 100 - m.avg_latency_ms / 50)  # Lower latency = higher score

            # Reliability (0-100)
            reliability = m.reliability_score

            # Weighted score
            total_score = (
                quality * self._weights["quality"] +
                cost_score * self._weights["cost"] +
                latency_score * self._weights["latency"] +
                reliability * self._weights["reliability"]
            )

            factors = {
                "quality": quality,
                "cost_score": cost_score,
                "latency_score": latency_score,
                "reliability": reliability,
            }

            return total_score, factors

        scored_candidates = [
            (m, *calculate_score(m))
            for m in candidates
        ]

        sorted_candidates = sorted(
            scored_candidates,
            key=lambda x: x[1],
            reverse=True
        )

        best_model, best_score, best_factors = sorted_candidates[0]

        return RoutingDecision(
            model_id=best_model.id,
            model_name=best_model.name,
            score=best_score,
            factors=best_factors,
            alternatives=[m[0].id for m in sorted_candidates[1:3]],
            reason=f"Balanced score: {best_score:.1f}",
        )

    def get_routing_stats(self) -> Dict[str, Any]:
        """Get routing statistics."""
        if not self._routing_history:
            return {"total_decisions": 0}

        by_model = {}
        by_strategy = {}

        for decision in self._routing_history:
            model = decision.model_id
            strategy = decision.strategy.value

            by_model[model] = by_model.get(model, 0) + 1
            by_strategy[strategy] = by_strategy.get(strategy, 0) + 1

        return {
            "total_decisions": len(self._routing_history),
            "by_model": by_model,
            "by_strategy": by_strategy,
            "most_selected": max(by_model.keys(), key=lambda k: by_model[k]) if by_model else None,
        }


class ABTestRouter:
    """
    A/B testing for model routing.

    Splits traffic between models for comparison.
    """

    def __init__(self, router: ModelRouter):
        self.router = router
        self._experiments: Dict[str, Dict[str, Any]] = {}
        self._assignments: Dict[str, str] = {}  # request_id -> variant

    def create_experiment(
        self,
        name: str,
        variants: Dict[str, float],  # model_id -> traffic percentage
        description: str = "",
    ):
        """Create an A/B test experiment."""
        total = sum(variants.values())
        if abs(total - 1.0) > 0.01:
            raise ValueError("Variant percentages must sum to 1.0")

        self._experiments[name] = {
            "name": name,
            "variants": variants,
            "description": description,
            "created_at": datetime.utcnow().isoformat(),
            "results": {v: {"requests": 0, "success": 0} for v in variants},
        }

        logger.info(f"Created A/B experiment: {name}")

    def get_variant(self, experiment_name: str, request_id: str) -> str:
        """Get variant assignment for a request."""
        import random

        experiment = self._experiments.get(experiment_name)
        if not experiment:
            raise ValueError(f"Experiment not found: {experiment_name}")

        # Check for existing assignment
        if request_id in self._assignments:
            return self._assignments[request_id]

        # Assign variant based on weights
        variants = experiment["variants"]
        rand = random.random()
        cumulative = 0.0

        for variant, weight in variants.items():
            cumulative += weight
            if rand < cumulative:
                self._assignments[request_id] = variant
                return variant

        # Fallback to last variant
        variant = list(variants.keys())[-1]
        self._assignments[request_id] = variant
        return variant

    def record_result(
        self,
        experiment_name: str,
        request_id: str,
        success: bool,
    ):
        """Record result for experiment analysis."""
        experiment = self._experiments.get(experiment_name)
        if not experiment:
            return

        variant = self._assignments.get(request_id)
        if variant and variant in experiment["results"]:
            experiment["results"][variant]["requests"] += 1
            if success:
                experiment["results"][variant]["success"] += 1

    def get_experiment_results(self, experiment_name: str) -> Dict[str, Any]:
        """Get experiment results."""
        experiment = self._experiments.get(experiment_name)
        if not experiment:
            return {}

        results = {}
        for variant, data in experiment["results"].items():
            requests = data["requests"]
            success = data["success"]
            results[variant] = {
                "requests": requests,
                "success": success,
                "success_rate": success / requests if requests > 0 else 0,
            }

        return {
            "name": experiment_name,
            "variants": results,
            "created_at": experiment["created_at"],
        }
