"""
Cost Optimization
Owner: Dev (Coder Agent)

Cost tracking and optimization for AI model usage.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from .registry import ModelRegistry, ModelInfo

logger = logging.getLogger(__name__)


@dataclass
class UsageMetrics:
    """Usage metrics for cost tracking."""
    model_id: str = ""
    period_start: datetime = field(default_factory=datetime.utcnow)
    period_end: Optional[datetime] = None

    # Token usage
    input_tokens: int = 0
    output_tokens: int = 0
    cached_tokens: int = 0

    # Request counts
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0

    # Cost
    total_cost: float = 0.0

    # Performance
    avg_latency_ms: float = 0.0
    total_latency_ms: float = 0.0

    def add_request(
        self,
        input_tokens: int,
        output_tokens: int,
        cost: float,
        latency_ms: float,
        success: bool = True,
    ):
        """Record a request."""
        self.input_tokens += input_tokens
        self.output_tokens += output_tokens
        self.total_cost += cost
        self.total_requests += 1
        self.total_latency_ms += latency_ms

        if success:
            self.successful_requests += 1
        else:
            self.failed_requests += 1

        self.avg_latency_ms = self.total_latency_ms / self.total_requests

    def to_dict(self) -> Dict[str, Any]:
        return {
            "model_id": self.model_id,
            "period_start": self.period_start.isoformat(),
            "period_end": self.period_end.isoformat() if self.period_end else None,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_tokens": self.input_tokens + self.output_tokens,
            "total_requests": self.total_requests,
            "successful_requests": self.successful_requests,
            "failed_requests": self.failed_requests,
            "total_cost": self.total_cost,
            "avg_latency_ms": self.avg_latency_ms,
            "cost_per_request": self.total_cost / self.total_requests if self.total_requests else 0,
        }


@dataclass
class CostEstimate:
    """Cost estimate for a request."""
    model_id: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    input_cost: float = 0.0
    output_cost: float = 0.0
    total_cost: float = 0.0

    # Comparison
    alternatives: List[Dict[str, Any]] = field(default_factory=list)
    potential_savings: float = 0.0
    recommended_model: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "model_id": self.model_id,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "input_cost": self.input_cost,
            "output_cost": self.output_cost,
            "total_cost": self.total_cost,
            "potential_savings": self.potential_savings,
            "recommended_model": self.recommended_model,
        }


class CostOptimizer:
    """
    Optimizes AI model costs.

    Features:
    - Track usage and costs
    - Estimate request costs
    - Recommend cost savings
    - Budget management
    """

    def __init__(self, registry: ModelRegistry = None):
        self.registry = registry or ModelRegistry()
        self._usage: Dict[str, UsageMetrics] = {}  # model_id -> metrics
        self._daily_usage: Dict[str, Dict[str, UsageMetrics]] = {}  # date -> model_id -> metrics
        self._budgets: Dict[str, float] = {}  # scope -> budget
        self._alerts: List[Dict[str, Any]] = []

    def record_usage(
        self,
        model_id: str,
        input_tokens: int,
        output_tokens: int,
        latency_ms: float,
        success: bool = True,
    ):
        """Record model usage."""
        model = self.registry.get(model_id)
        if not model:
            logger.warning(f"Unknown model: {model_id}")
            return

        cost = model.pricing.estimate_cost(input_tokens, output_tokens)

        # Global usage
        if model_id not in self._usage:
            self._usage[model_id] = UsageMetrics(model_id=model_id)

        self._usage[model_id].add_request(
            input_tokens, output_tokens, cost, latency_ms, success
        )

        # Daily usage
        today = datetime.utcnow().strftime("%Y-%m-%d")
        if today not in self._daily_usage:
            self._daily_usage[today] = {}
        if model_id not in self._daily_usage[today]:
            self._daily_usage[today][model_id] = UsageMetrics(model_id=model_id)

        self._daily_usage[today][model_id].add_request(
            input_tokens, output_tokens, cost, latency_ms, success
        )

        # Check budgets
        self._check_budgets()

    def estimate_cost(
        self,
        model_id: str,
        input_tokens: int,
        output_tokens: int,
        include_alternatives: bool = True,
    ) -> CostEstimate:
        """Estimate cost for a request."""
        model = self.registry.get(model_id)
        if not model:
            return CostEstimate(model_id=model_id)

        input_cost = (input_tokens / 1000) * model.pricing.input_cost_per_1k
        output_cost = (output_tokens / 1000) * model.pricing.output_cost_per_1k
        total_cost = input_cost + output_cost

        estimate = CostEstimate(
            model_id=model_id,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            input_cost=input_cost,
            output_cost=output_cost,
            total_cost=total_cost,
        )

        if include_alternatives:
            estimate = self._add_alternatives(estimate)

        return estimate

    def _add_alternatives(self, estimate: CostEstimate) -> CostEstimate:
        """Add alternative models with cost comparison."""
        alternatives = []
        lowest_cost = estimate.total_cost
        recommended = None

        for model in self.registry.list(available_only=True):
            if model.id == estimate.model_id:
                continue

            alt_cost = model.pricing.estimate_cost(
                estimate.input_tokens,
                estimate.output_tokens
            )

            alternatives.append({
                "model_id": model.id,
                "model_name": model.name,
                "cost": alt_cost,
                "savings": estimate.total_cost - alt_cost,
                "quality_score": model.quality_score,
            })

            if alt_cost < lowest_cost:
                lowest_cost = alt_cost
                recommended = model.id

        # Sort by cost
        alternatives.sort(key=lambda x: x["cost"])
        estimate.alternatives = alternatives[:5]

        if recommended and lowest_cost < estimate.total_cost:
            estimate.potential_savings = estimate.total_cost - lowest_cost
            estimate.recommended_model = recommended

        return estimate

    def get_usage_summary(
        self,
        model_id: str = None,
        days: int = 30,
    ) -> Dict[str, Any]:
        """Get usage summary."""
        if model_id:
            metrics = self._usage.get(model_id)
            if not metrics:
                return {"model_id": model_id, "no_data": True}
            return metrics.to_dict()

        # Aggregate all models
        total_cost = sum(m.total_cost for m in self._usage.values())
        total_tokens = sum(m.input_tokens + m.output_tokens for m in self._usage.values())
        total_requests = sum(m.total_requests for m in self._usage.values())

        by_model = {
            model_id: {
                "cost": metrics.total_cost,
                "tokens": metrics.input_tokens + metrics.output_tokens,
                "requests": metrics.total_requests,
                "cost_percent": (metrics.total_cost / total_cost * 100) if total_cost else 0,
            }
            for model_id, metrics in self._usage.items()
        }

        return {
            "total_cost": total_cost,
            "total_tokens": total_tokens,
            "total_requests": total_requests,
            "avg_cost_per_request": total_cost / total_requests if total_requests else 0,
            "by_model": by_model,
        }

    def get_cost_trend(self, days: int = 7) -> List[Dict[str, Any]]:
        """Get cost trend over time."""
        trend = []

        for i in range(days):
            date = (datetime.utcnow() - timedelta(days=i)).strftime("%Y-%m-%d")
            day_usage = self._daily_usage.get(date, {})

            day_cost = sum(m.total_cost for m in day_usage.values())
            day_requests = sum(m.total_requests for m in day_usage.values())

            trend.append({
                "date": date,
                "cost": day_cost,
                "requests": day_requests,
            })

        return list(reversed(trend))

    def set_budget(
        self,
        scope: str,  # "daily", "weekly", "monthly", or custom
        amount: float,
    ):
        """Set a budget limit."""
        self._budgets[scope] = amount
        logger.info(f"Budget set: {scope} = ${amount}")

    def _check_budgets(self):
        """Check if any budgets are exceeded."""
        today = datetime.utcnow().strftime("%Y-%m-%d")
        today_usage = self._daily_usage.get(today, {})
        today_cost = sum(m.total_cost for m in today_usage.values())

        if "daily" in self._budgets:
            budget = self._budgets["daily"]
            if today_cost > budget:
                self._create_alert("budget_exceeded", f"Daily budget exceeded: ${today_cost:.2f} > ${budget:.2f}")
            elif today_cost > budget * 0.8:
                self._create_alert("budget_warning", f"Daily budget at 80%: ${today_cost:.2f} of ${budget:.2f}")

    def _create_alert(self, alert_type: str, message: str):
        """Create a budget alert."""
        alert = {
            "type": alert_type,
            "message": message,
            "timestamp": datetime.utcnow().isoformat(),
        }
        self._alerts.append(alert)
        logger.warning(f"Cost alert: {message}")

    def get_alerts(self, unread_only: bool = True) -> List[Dict[str, Any]]:
        """Get cost alerts."""
        return self._alerts

    def get_optimization_recommendations(self) -> List[Dict[str, Any]]:
        """Get cost optimization recommendations."""
        recommendations = []

        # Analyze usage patterns
        for model_id, metrics in self._usage.items():
            model = self.registry.get(model_id)
            if not model:
                continue

            # Check for cheaper alternatives with similar quality
            for alt_model in self.registry.list(available_only=True):
                if alt_model.id == model_id:
                    continue

                # Similar quality (within 10%)
                if alt_model.quality_score >= model.quality_score * 0.9:
                    alt_cost = alt_model.pricing.estimate_cost(
                        metrics.input_tokens,
                        metrics.output_tokens
                    )

                    if alt_cost < metrics.total_cost * 0.8:  # At least 20% savings
                        savings = metrics.total_cost - alt_cost

                        recommendations.append({
                            "type": "model_switch",
                            "current_model": model_id,
                            "recommended_model": alt_model.id,
                            "current_cost": metrics.total_cost,
                            "estimated_cost": alt_cost,
                            "savings": savings,
                            "savings_percent": (savings / metrics.total_cost * 100),
                            "quality_difference": model.quality_score - alt_model.quality_score,
                            "priority": "high" if savings > 100 else "medium",
                        })

        # Check for unused capacity
        total_requests = sum(m.total_requests for m in self._usage.values())
        if total_requests > 0:
            avg_tokens = sum(m.input_tokens + m.output_tokens for m in self._usage.values()) / total_requests
            if avg_tokens < 500:
                recommendations.append({
                    "type": "prompt_optimization",
                    "message": "Average token usage is low - consider batching requests",
                    "avg_tokens_per_request": avg_tokens,
                    "priority": "low",
                })

        # Sort by priority
        priority_order = {"high": 0, "medium": 1, "low": 2}
        recommendations.sort(key=lambda r: priority_order.get(r.get("priority", "low"), 3))

        return recommendations

    def get_cost_breakdown(self, model_id: str = None) -> Dict[str, Any]:
        """Get detailed cost breakdown."""
        if model_id:
            metrics = self._usage.get(model_id)
            model = self.registry.get(model_id)
            if not metrics or not model:
                return {}

            return {
                "model_id": model_id,
                "input_cost": (metrics.input_tokens / 1000) * model.pricing.input_cost_per_1k,
                "output_cost": (metrics.output_tokens / 1000) * model.pricing.output_cost_per_1k,
                "total_cost": metrics.total_cost,
                "input_tokens": metrics.input_tokens,
                "output_tokens": metrics.output_tokens,
                "cost_per_1k_input": model.pricing.input_cost_per_1k,
                "cost_per_1k_output": model.pricing.output_cost_per_1k,
            }

        # All models breakdown
        breakdowns = {}
        for mid, metrics in self._usage.items():
            model = self.registry.get(mid)
            if model:
                breakdowns[mid] = {
                    "input_cost": (metrics.input_tokens / 1000) * model.pricing.input_cost_per_1k,
                    "output_cost": (metrics.output_tokens / 1000) * model.pricing.output_cost_per_1k,
                    "total_cost": metrics.total_cost,
                }

        return breakdowns
