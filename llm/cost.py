"""
LLM Cost Tracking and Estimation
Owner: Dev (Coder Agent)

Tracks token usage and provides cost estimates for LLM API calls.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
import logging

from .models import TokenUsage, ModelConfig, get_model_config

logger = logging.getLogger(__name__)


@dataclass
class CostEstimate:
    """Cost estimate for an LLM operation."""
    model: str
    input_tokens: int
    output_tokens: int
    input_cost: float
    output_cost: float
    total_cost: float
    currency: str = "USD"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "model": self.model,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "input_cost": round(self.input_cost, 6),
            "output_cost": round(self.output_cost, 6),
            "total_cost": round(self.total_cost, 6),
            "currency": self.currency,
        }


@dataclass
class UsageRecord:
    """Record of a single LLM API call."""
    model: str
    provider: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cost: float
    timestamp: datetime = field(default_factory=datetime.utcnow)
    agent_id: Optional[str] = None
    workflow_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "model": self.model,
            "provider": self.provider,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
            "cost": round(self.cost, 6),
            "timestamp": self.timestamp.isoformat(),
            "agent_id": self.agent_id,
            "workflow_id": self.workflow_id,
            "metadata": self.metadata,
        }


class CostTracker:
    """
    Tracks LLM usage and costs across the application.

    Features:
    - Real-time cost tracking
    - Per-agent and per-workflow cost attribution
    - Budget alerts and limits
    - Usage analytics
    """

    def __init__(
        self,
        budget_limit: Optional[float] = None,
        alert_threshold: float = 0.8,
    ):
        self.budget_limit = budget_limit
        self.alert_threshold = alert_threshold
        self._records: List[UsageRecord] = []
        self._total_cost = 0.0
        self._total_tokens = TokenUsage()
        self._alert_callbacks: List[callable] = []

    def estimate_cost(
        self,
        model: str,
        input_tokens: int,
        output_tokens: int,
    ) -> CostEstimate:
        """Estimate the cost for a given number of tokens."""
        config = get_model_config(model)
        if not config:
            logger.warning(f"Unknown model {model}, using zero cost estimate")
            return CostEstimate(
                model=model,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                input_cost=0.0,
                output_cost=0.0,
                total_cost=0.0,
            )

        input_cost = (input_tokens / 1000) * config.input_cost_per_1k
        output_cost = (output_tokens / 1000) * config.output_cost_per_1k
        total_cost = input_cost + output_cost

        return CostEstimate(
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            input_cost=input_cost,
            output_cost=output_cost,
            total_cost=total_cost,
        )

    def record_usage(
        self,
        model: str,
        usage: TokenUsage,
        provider: str = "unknown",
        agent_id: Optional[str] = None,
        workflow_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> UsageRecord:
        """Record usage from an LLM call."""
        estimate = self.estimate_cost(
            model=model,
            input_tokens=usage.prompt_tokens,
            output_tokens=usage.completion_tokens,
        )

        record = UsageRecord(
            model=model,
            provider=provider,
            prompt_tokens=usage.prompt_tokens,
            completion_tokens=usage.completion_tokens,
            total_tokens=usage.total_tokens,
            cost=estimate.total_cost,
            agent_id=agent_id,
            workflow_id=workflow_id,
            metadata=metadata or {},
        )

        self._records.append(record)
        self._total_cost += estimate.total_cost
        self._total_tokens += usage

        # Check budget alerts
        self._check_budget_alerts()

        return record

    def _check_budget_alerts(self):
        """Check if budget alerts should be triggered."""
        if not self.budget_limit:
            return

        usage_ratio = self._total_cost / self.budget_limit
        if usage_ratio >= 1.0:
            self._trigger_alert("budget_exceeded", {
                "total_cost": self._total_cost,
                "budget_limit": self.budget_limit,
            })
        elif usage_ratio >= self.alert_threshold:
            self._trigger_alert("budget_warning", {
                "total_cost": self._total_cost,
                "budget_limit": self.budget_limit,
                "usage_ratio": usage_ratio,
            })

    def _trigger_alert(self, alert_type: str, data: Dict[str, Any]):
        """Trigger alert callbacks."""
        for callback in self._alert_callbacks:
            try:
                callback(alert_type, data)
            except Exception as e:
                logger.error(f"Alert callback error: {e}")

    def on_alert(self, callback: callable):
        """Register an alert callback."""
        self._alert_callbacks.append(callback)

    def get_total_cost(self) -> float:
        """Get total cost so far."""
        return self._total_cost

    def get_total_tokens(self) -> TokenUsage:
        """Get total token usage so far."""
        return self._total_tokens

    def get_usage_by_model(self) -> Dict[str, Dict[str, Any]]:
        """Get usage breakdown by model."""
        by_model: Dict[str, Dict[str, Any]] = {}

        for record in self._records:
            if record.model not in by_model:
                by_model[record.model] = {
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0,
                    "cost": 0.0,
                    "calls": 0,
                }
            by_model[record.model]["prompt_tokens"] += record.prompt_tokens
            by_model[record.model]["completion_tokens"] += record.completion_tokens
            by_model[record.model]["total_tokens"] += record.total_tokens
            by_model[record.model]["cost"] += record.cost
            by_model[record.model]["calls"] += 1

        return by_model

    def get_usage_by_agent(self) -> Dict[str, Dict[str, Any]]:
        """Get usage breakdown by agent."""
        by_agent: Dict[str, Dict[str, Any]] = {}

        for record in self._records:
            agent_id = record.agent_id or "unknown"
            if agent_id not in by_agent:
                by_agent[agent_id] = {
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0,
                    "cost": 0.0,
                    "calls": 0,
                }
            by_agent[agent_id]["prompt_tokens"] += record.prompt_tokens
            by_agent[agent_id]["completion_tokens"] += record.completion_tokens
            by_agent[agent_id]["total_tokens"] += record.total_tokens
            by_agent[agent_id]["cost"] += record.cost
            by_agent[agent_id]["calls"] += 1

        return by_agent

    def get_usage_by_workflow(self) -> Dict[str, Dict[str, Any]]:
        """Get usage breakdown by workflow."""
        by_workflow: Dict[str, Dict[str, Any]] = {}

        for record in self._records:
            workflow_id = record.workflow_id or "none"
            if workflow_id not in by_workflow:
                by_workflow[workflow_id] = {
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0,
                    "cost": 0.0,
                    "calls": 0,
                }
            by_workflow[workflow_id]["prompt_tokens"] += record.prompt_tokens
            by_workflow[workflow_id]["completion_tokens"] += record.completion_tokens
            by_workflow[workflow_id]["total_tokens"] += record.total_tokens
            by_workflow[workflow_id]["cost"] += record.cost
            by_workflow[workflow_id]["calls"] += 1

        return by_workflow

    def get_recent_usage(
        self,
        hours: int = 24,
    ) -> List[UsageRecord]:
        """Get usage records from the last N hours."""
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        return [r for r in self._records if r.timestamp >= cutoff]

    def get_daily_summary(self) -> Dict[str, Dict[str, Any]]:
        """Get usage summary grouped by day."""
        by_day: Dict[str, Dict[str, Any]] = {}

        for record in self._records:
            day = record.timestamp.strftime("%Y-%m-%d")
            if day not in by_day:
                by_day[day] = {
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0,
                    "cost": 0.0,
                    "calls": 0,
                }
            by_day[day]["prompt_tokens"] += record.prompt_tokens
            by_day[day]["completion_tokens"] += record.completion_tokens
            by_day[day]["total_tokens"] += record.total_tokens
            by_day[day]["cost"] += record.cost
            by_day[day]["calls"] += 1

        return by_day

    def get_budget_status(self) -> Dict[str, Any]:
        """Get current budget status."""
        if not self.budget_limit:
            return {
                "budget_limit": None,
                "total_cost": self._total_cost,
                "remaining": None,
                "usage_ratio": None,
            }

        remaining = max(0, self.budget_limit - self._total_cost)
        usage_ratio = self._total_cost / self.budget_limit

        return {
            "budget_limit": self.budget_limit,
            "total_cost": round(self._total_cost, 6),
            "remaining": round(remaining, 6),
            "usage_ratio": round(usage_ratio, 4),
            "is_over_budget": usage_ratio >= 1.0,
            "is_warning": usage_ratio >= self.alert_threshold,
        }

    def export_records(self) -> List[Dict[str, Any]]:
        """Export all usage records."""
        return [r.to_dict() for r in self._records]

    def clear_records(self):
        """Clear all usage records (for testing)."""
        self._records = []
        self._total_cost = 0.0
        self._total_tokens = TokenUsage()
