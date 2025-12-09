"""
Performance Tracking
Owner: Harper (HR Director Agent)

Tracks and analyzes agent performance metrics.
"""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from dataclasses import dataclass

from .models import PerformanceMetrics, AgentProfile

logger = logging.getLogger(__name__)


@dataclass
class PerformanceThresholds:
    """Thresholds for performance evaluation."""
    excellent_score: float = 90.0
    good_score: float = 75.0
    fair_score: float = 60.0
    poor_score: float = 40.0

    max_error_rate: float = 0.05  # 5%
    min_success_rate: float = 0.95  # 95%

    max_avg_duration_ms: float = 30000  # 30 seconds


class PerformanceTracker:
    """
    Tracks and analyzes agent performance.

    Features:
    - Collect performance metrics over time
    - Calculate performance scores
    - Generate performance reports
    - Identify trends and issues
    """

    def __init__(self, thresholds: PerformanceThresholds = None):
        self.thresholds = thresholds or PerformanceThresholds()
        self._metrics_history: Dict[str, List[PerformanceMetrics]] = {}
        self._current_metrics: Dict[str, PerformanceMetrics] = {}

    def start_period(
        self,
        agent_id: str,
        period_start: datetime = None,
        period_end: datetime = None,
    ) -> PerformanceMetrics:
        """Start a new performance tracking period for an agent."""
        now = datetime.utcnow()
        metrics = PerformanceMetrics(
            agent_id=agent_id,
            period_start=period_start or now,
            period_end=period_end or (now + timedelta(days=7)),
        )
        self._current_metrics[agent_id] = metrics
        return metrics

    def record_task_completion(
        self,
        agent_id: str,
        success: bool,
        duration_ms: float,
        task_metadata: Dict[str, Any] = None,
    ):
        """Record a task completion event."""
        metrics = self._current_metrics.get(agent_id)
        if not metrics:
            metrics = self.start_period(agent_id)

        if success:
            metrics.tasks_completed += 1
        else:
            metrics.tasks_failed += 1

        # Update averages
        total_tasks = metrics.tasks_completed + metrics.tasks_failed
        if total_tasks > 0:
            # Rolling average
            metrics.average_task_duration_ms = (
                (metrics.average_task_duration_ms * (total_tasks - 1) + duration_ms)
                / total_tasks
            )
            metrics.success_rate = metrics.tasks_completed / total_tasks
            metrics.error_rate = metrics.tasks_failed / total_tasks

    def record_collaboration(
        self,
        agent_id: str,
        partner_agent_id: str,
        collaboration_type: str = "task",
    ):
        """Record a collaboration event."""
        metrics = self._current_metrics.get(agent_id)
        if metrics:
            metrics.collaborations += 1

    def record_delegation(
        self,
        from_agent_id: str,
        to_agent_id: str,
        task_id: str,
    ):
        """Record a task delegation."""
        from_metrics = self._current_metrics.get(from_agent_id)
        to_metrics = self._current_metrics.get(to_agent_id)

        if from_metrics:
            from_metrics.delegations_made += 1
        if to_metrics:
            to_metrics.delegations_received += 1

    def record_resource_usage(
        self,
        agent_id: str,
        cpu_percent: float,
        memory_percent: float,
        api_calls: int = 0,
        tokens: int = 0,
    ):
        """Record resource usage metrics."""
        metrics = self._current_metrics.get(agent_id)
        if metrics:
            # Running average for resource usage
            sample_count = max(1, metrics.api_calls // 100)  # Approximate sample count
            metrics.cpu_usage_avg = (
                (metrics.cpu_usage_avg * sample_count + cpu_percent)
                / (sample_count + 1)
            )
            metrics.memory_usage_avg = (
                (metrics.memory_usage_avg * sample_count + memory_percent)
                / (sample_count + 1)
            )
            metrics.api_calls += api_calls
            metrics.tokens_used += tokens

    def calculate_scores(self, agent_id: str) -> PerformanceMetrics:
        """Calculate performance scores for an agent."""
        metrics = self._current_metrics.get(agent_id)
        if not metrics:
            raise ValueError(f"No metrics found for agent: {agent_id}")

        # Quality Score (based on success rate and error rate)
        if metrics.success_rate >= self.thresholds.min_success_rate:
            quality_base = 90
        elif metrics.success_rate >= 0.9:
            quality_base = 80
        elif metrics.success_rate >= 0.8:
            quality_base = 70
        else:
            quality_base = 50

        error_penalty = min(30, metrics.error_rate * 100 * 3)
        metrics.quality_score = max(0, quality_base - error_penalty)

        # Efficiency Score (based on task duration)
        if metrics.average_task_duration_ms <= self.thresholds.max_avg_duration_ms * 0.5:
            efficiency_base = 95
        elif metrics.average_task_duration_ms <= self.thresholds.max_avg_duration_ms:
            efficiency_base = 80
        elif metrics.average_task_duration_ms <= self.thresholds.max_avg_duration_ms * 1.5:
            efficiency_base = 65
        else:
            efficiency_base = 50

        # Bonus for high task volume
        volume_bonus = min(10, metrics.tasks_completed / 10)
        metrics.efficiency_score = min(100, efficiency_base + volume_bonus)

        # Reliability Score (based on consistency and collaboration)
        reliability_base = 80
        collaboration_bonus = min(10, metrics.collaborations / 5)
        delegation_balance = abs(metrics.delegations_made - metrics.delegations_received)
        delegation_penalty = min(10, delegation_balance / 5)

        metrics.reliability_score = max(0, min(100,
            reliability_base + collaboration_bonus - delegation_penalty
        ))

        # Calculate overall score
        metrics.calculate_overall_score()

        return metrics

    def end_period(self, agent_id: str) -> PerformanceMetrics:
        """End the current performance period and archive metrics."""
        metrics = self._current_metrics.get(agent_id)
        if not metrics:
            raise ValueError(f"No active period for agent: {agent_id}")

        # Calculate final scores
        self.calculate_scores(agent_id)

        # Archive
        if agent_id not in self._metrics_history:
            self._metrics_history[agent_id] = []
        self._metrics_history[agent_id].append(metrics)

        # Clear current
        del self._current_metrics[agent_id]

        return metrics

    def get_performance_report(
        self,
        agent_id: str,
        include_history: bool = False,
    ) -> Dict[str, Any]:
        """Generate a performance report for an agent."""
        current = self._current_metrics.get(agent_id)
        history = self._metrics_history.get(agent_id, [])

        if current:
            self.calculate_scores(agent_id)

        report = {
            "agent_id": agent_id,
            "generated_at": datetime.utcnow().isoformat(),
            "current_period": current.to_dict() if current else None,
            "summary": self._generate_summary(current, history),
            "rating": self._get_rating(current),
            "trends": self._analyze_trends(history) if history else None,
            "recommendations": self._generate_recommendations(current, history),
        }

        if include_history:
            report["history"] = [m.to_dict() for m in history]

        return report

    def _generate_summary(
        self,
        current: Optional[PerformanceMetrics],
        history: List[PerformanceMetrics],
    ) -> Dict[str, Any]:
        """Generate performance summary."""
        if not current:
            return {"status": "no_data"}

        return {
            "tasks_completed": current.tasks_completed,
            "success_rate": f"{current.success_rate * 100:.1f}%",
            "avg_duration": f"{current.average_task_duration_ms:.0f}ms",
            "overall_score": f"{current.overall_score:.1f}",
            "quality_score": f"{current.quality_score:.1f}",
            "efficiency_score": f"{current.efficiency_score:.1f}",
            "reliability_score": f"{current.reliability_score:.1f}",
            "collaborations": current.collaborations,
            "tokens_used": current.tokens_used,
        }

    def _get_rating(self, metrics: Optional[PerformanceMetrics]) -> str:
        """Get performance rating based on overall score."""
        if not metrics:
            return "unrated"

        score = metrics.overall_score
        if score >= self.thresholds.excellent_score:
            return "excellent"
        elif score >= self.thresholds.good_score:
            return "good"
        elif score >= self.thresholds.fair_score:
            return "fair"
        elif score >= self.thresholds.poor_score:
            return "poor"
        else:
            return "needs_improvement"

    def _analyze_trends(
        self,
        history: List[PerformanceMetrics],
    ) -> Dict[str, Any]:
        """Analyze performance trends over time."""
        if len(history) < 2:
            return {"status": "insufficient_data"}

        # Compare last two periods
        recent = history[-1]
        previous = history[-2]

        def trend_direction(current: float, prev: float) -> str:
            if current > prev * 1.05:
                return "improving"
            elif current < prev * 0.95:
                return "declining"
            return "stable"

        return {
            "overall_trend": trend_direction(recent.overall_score, previous.overall_score),
            "quality_trend": trend_direction(recent.quality_score, previous.quality_score),
            "efficiency_trend": trend_direction(recent.efficiency_score, previous.efficiency_score),
            "task_volume_trend": trend_direction(recent.tasks_completed, previous.tasks_completed),
            "periods_analyzed": len(history),
        }

    def _generate_recommendations(
        self,
        current: Optional[PerformanceMetrics],
        history: List[PerformanceMetrics],
    ) -> List[str]:
        """Generate performance improvement recommendations."""
        recommendations = []

        if not current:
            return ["Start tracking performance to get recommendations"]

        # Quality recommendations
        if current.quality_score < self.thresholds.good_score:
            if current.error_rate > self.thresholds.max_error_rate:
                recommendations.append("High error rate detected - review task handling and add validation")
            if current.success_rate < self.thresholds.min_success_rate:
                recommendations.append("Success rate below threshold - analyze failure patterns")

        # Efficiency recommendations
        if current.efficiency_score < self.thresholds.good_score:
            if current.average_task_duration_ms > self.thresholds.max_avg_duration_ms:
                recommendations.append("Task duration above threshold - optimize processing or delegate complex tasks")

        # Collaboration recommendations
        if current.collaborations < 5:
            recommendations.append("Low collaboration count - encourage more team interactions")

        if current.delegations_made > current.delegations_received * 3:
            recommendations.append("High delegation ratio - consider skill development to handle more tasks directly")

        # Resource recommendations
        if current.cpu_usage_avg > 80:
            recommendations.append("High CPU usage - consider optimizing algorithms or increasing resources")

        if not recommendations:
            recommendations.append("Performance is on track - maintain current practices")

        return recommendations

    def compare_agents(
        self,
        agent_ids: List[str],
    ) -> Dict[str, Any]:
        """Compare performance across multiple agents."""
        comparisons = []

        for agent_id in agent_ids:
            metrics = self._current_metrics.get(agent_id)
            if metrics:
                self.calculate_scores(agent_id)
                comparisons.append({
                    "agent_id": agent_id,
                    "overall_score": metrics.overall_score,
                    "quality_score": metrics.quality_score,
                    "efficiency_score": metrics.efficiency_score,
                    "reliability_score": metrics.reliability_score,
                    "tasks_completed": metrics.tasks_completed,
                    "success_rate": metrics.success_rate,
                })

        # Sort by overall score
        comparisons.sort(key=lambda x: x["overall_score"], reverse=True)

        # Calculate team averages
        if comparisons:
            avg_overall = sum(c["overall_score"] for c in comparisons) / len(comparisons)
            avg_quality = sum(c["quality_score"] for c in comparisons) / len(comparisons)
            avg_efficiency = sum(c["efficiency_score"] for c in comparisons) / len(comparisons)
        else:
            avg_overall = avg_quality = avg_efficiency = 0

        return {
            "compared_at": datetime.utcnow().isoformat(),
            "agent_count": len(comparisons),
            "rankings": comparisons,
            "team_averages": {
                "overall": avg_overall,
                "quality": avg_quality,
                "efficiency": avg_efficiency,
            },
            "top_performer": comparisons[0]["agent_id"] if comparisons else None,
        }

    def get_team_metrics(self, agent_ids: List[str]) -> Dict[str, Any]:
        """Get aggregated metrics for a team."""
        metrics_list = [
            self._current_metrics[aid]
            for aid in agent_ids
            if aid in self._current_metrics
        ]

        if not metrics_list:
            return {"status": "no_data", "agent_count": 0}

        # Aggregate metrics
        total_tasks = sum(m.tasks_completed for m in metrics_list)
        total_failed = sum(m.tasks_failed for m in metrics_list)
        total_collaborations = sum(m.collaborations for m in metrics_list)
        total_tokens = sum(m.tokens_used for m in metrics_list)

        avg_success_rate = sum(m.success_rate for m in metrics_list) / len(metrics_list)
        avg_duration = sum(m.average_task_duration_ms for m in metrics_list) / len(metrics_list)

        return {
            "agent_count": len(metrics_list),
            "total_tasks_completed": total_tasks,
            "total_tasks_failed": total_failed,
            "total_collaborations": total_collaborations,
            "total_tokens_used": total_tokens,
            "average_success_rate": avg_success_rate,
            "average_task_duration_ms": avg_duration,
            "team_success_rate": total_tasks / (total_tasks + total_failed) if (total_tasks + total_failed) > 0 else 0,
        }
