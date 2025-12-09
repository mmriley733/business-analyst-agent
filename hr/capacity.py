"""
Capacity Planning
Owner: Harper (HR Director Agent)

Capacity planning and workload management for agent teams.
"""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from dataclasses import dataclass

from .models import (
    AgentProfile,
    AgentStatus,
    WorkloadAssignment,
    WorkloadLevel,
    CapacityPlan,
)

logger = logging.getLogger(__name__)


@dataclass
class DemandForecast:
    """Demand forecast for capacity planning."""
    period_start: datetime
    period_end: datetime
    predicted_tasks: int
    predicted_hours: float
    confidence: float  # 0-1


class CapacityPlanner:
    """
    Manages capacity planning for agent teams.

    Features:
    - Track current workload across agents
    - Forecast demand and capacity needs
    - Generate hiring recommendations
    - Balance workload distribution
    """

    # Default agent capacity (tasks per day)
    DEFAULT_CAPACITY = {
        "developer": 8,
        "analyst": 10,
        "operations": 12,
        "manager": 6,
        "default": 10,
    }

    # Hours per task by complexity
    HOURS_PER_TASK = {
        "simple": 0.5,
        "medium": 2.0,
        "complex": 8.0,
        "default": 2.0,
    }

    def __init__(self):
        self._workloads: Dict[str, WorkloadAssignment] = {}
        self._capacity_plans: Dict[str, List[CapacityPlan]] = {}
        self._demand_history: List[Dict[str, Any]] = []

    def register_agent(
        self,
        agent: AgentProfile,
        max_tasks: int = None,
    ) -> WorkloadAssignment:
        """Register an agent for capacity tracking."""
        if max_tasks is None:
            max_tasks = self.DEFAULT_CAPACITY.get(
                agent.role.lower(),
                self.DEFAULT_CAPACITY["default"]
            )

        workload = WorkloadAssignment(
            agent_id=agent.id,
            max_tasks=max_tasks,
        )
        self._workloads[agent.id] = workload
        return workload

    def assign_task(
        self,
        agent_id: str,
        task_id: str,
        priority: str = "medium",
        estimated_hours: float = None,
    ) -> bool:
        """Assign a task to an agent."""
        workload = self._workloads.get(agent_id)
        if not workload:
            logger.warning(f"Agent not registered for capacity: {agent_id}")
            return False

        if not workload.can_accept_task(priority):
            logger.warning(f"Agent {agent_id} cannot accept task: {workload.workload_level}")
            return False

        workload.task_ids.append(task_id)
        workload.current_tasks += 1

        if priority == "high":
            workload.high_priority_tasks += 1
        elif priority == "low":
            workload.low_priority_tasks += 1
        else:
            workload.medium_priority_tasks += 1

        if estimated_hours:
            workload.hours_allocated += estimated_hours

        workload.calculate_utilization()
        return True

    def complete_task(
        self,
        agent_id: str,
        task_id: str,
        priority: str = "medium",
        actual_hours: float = None,
    ) -> bool:
        """Mark a task as completed."""
        workload = self._workloads.get(agent_id)
        if not workload:
            return False

        if task_id in workload.task_ids:
            workload.task_ids.remove(task_id)
            workload.current_tasks -= 1

            if priority == "high":
                workload.high_priority_tasks = max(0, workload.high_priority_tasks - 1)
            elif priority == "low":
                workload.low_priority_tasks = max(0, workload.low_priority_tasks - 1)
            else:
                workload.medium_priority_tasks = max(0, workload.medium_priority_tasks - 1)

            if actual_hours:
                workload.hours_allocated = max(0, workload.hours_allocated - actual_hours)

            workload.calculate_utilization()
            return True

        return False

    def get_workload(self, agent_id: str) -> Optional[WorkloadAssignment]:
        """Get current workload for an agent."""
        return self._workloads.get(agent_id)

    def get_team_workload(self, agent_ids: List[str]) -> Dict[str, Any]:
        """Get workload summary for a team."""
        workloads = [self._workloads[aid] for aid in agent_ids if aid in self._workloads]

        if not workloads:
            return {"status": "no_data", "agent_count": 0}

        total_current = sum(w.current_tasks for w in workloads)
        total_max = sum(w.max_tasks for w in workloads)
        avg_utilization = sum(w.utilization_percent for w in workloads) / len(workloads)

        overloaded = [w for w in workloads if w.workload_level == WorkloadLevel.OVERLOADED]
        idle = [w for w in workloads if w.workload_level == WorkloadLevel.IDLE]

        return {
            "agent_count": len(workloads),
            "total_current_tasks": total_current,
            "total_max_tasks": total_max,
            "average_utilization": avg_utilization,
            "overloaded_count": len(overloaded),
            "idle_count": len(idle),
            "available_capacity": total_max - total_current,
            "workload_distribution": {
                "idle": len([w for w in workloads if w.workload_level == WorkloadLevel.IDLE]),
                "low": len([w for w in workloads if w.workload_level == WorkloadLevel.LOW]),
                "moderate": len([w for w in workloads if w.workload_level == WorkloadLevel.MODERATE]),
                "high": len([w for w in workloads if w.workload_level == WorkloadLevel.HIGH]),
                "overloaded": len(overloaded),
            },
        }

    def find_available_agents(
        self,
        agent_ids: List[str],
        task_priority: str = "medium",
        required_capacity: int = 1,
    ) -> List[str]:
        """Find agents with available capacity for new tasks."""
        available = []

        for agent_id in agent_ids:
            workload = self._workloads.get(agent_id)
            if not workload:
                continue

            if workload.can_accept_task(task_priority):
                available_slots = workload.max_tasks - workload.current_tasks
                if available_slots >= required_capacity:
                    available.append({
                        "agent_id": agent_id,
                        "available_slots": available_slots,
                        "utilization": workload.utilization_percent,
                        "workload_level": workload.workload_level.value,
                    })

        # Sort by utilization (prefer less utilized agents)
        available.sort(key=lambda x: x["utilization"])

        return [a["agent_id"] for a in available]

    def rebalance_workload(
        self,
        agent_ids: List[str],
    ) -> List[Dict[str, Any]]:
        """
        Suggest workload rebalancing for a team.

        Returns list of suggested task moves.
        """
        workloads = [self._workloads[aid] for aid in agent_ids if aid in self._workloads]

        if len(workloads) < 2:
            return []

        # Calculate target utilization
        total_tasks = sum(w.current_tasks for w in workloads)
        avg_tasks_per_agent = total_tasks / len(workloads)

        suggestions = []

        # Find overloaded and underutilized agents
        overloaded = [w for w in workloads if w.current_tasks > avg_tasks_per_agent * 1.2]
        underloaded = [w for w in workloads if w.current_tasks < avg_tasks_per_agent * 0.8]

        for over in overloaded:
            excess = int(over.current_tasks - avg_tasks_per_agent)
            tasks_to_move = over.task_ids[:excess]  # Move oldest tasks

            for under in underloaded:
                available = int(avg_tasks_per_agent - under.current_tasks)
                if available > 0 and tasks_to_move:
                    move_count = min(available, len(tasks_to_move))
                    tasks = tasks_to_move[:move_count]
                    tasks_to_move = tasks_to_move[move_count:]

                    suggestions.append({
                        "action": "move_tasks",
                        "from_agent": over.agent_id,
                        "to_agent": under.agent_id,
                        "task_ids": tasks,
                        "reason": "workload_balancing",
                    })

        return suggestions

    def create_capacity_plan(
        self,
        team_id: str,
        agent_ids: List[str],
        period: str = "weekly",
        projected_tasks: int = None,
    ) -> CapacityPlan:
        """Create a capacity plan for a team."""
        now = datetime.utcnow()

        if period == "weekly":
            end = now + timedelta(weeks=1)
        elif period == "monthly":
            end = now + timedelta(days=30)
        elif period == "quarterly":
            end = now + timedelta(days=90)
        else:
            end = now + timedelta(weeks=1)

        # Calculate current capacity
        workloads = [self._workloads[aid] for aid in agent_ids if aid in self._workloads]
        current_agents = len(workloads)
        current_capacity_hours = sum(w.hours_available for w in workloads)

        # Estimate projected demand
        if projected_tasks is None:
            projected_tasks = self._forecast_demand(team_id, period)

        projected_hours = projected_tasks * self.HOURS_PER_TASK["default"]

        # Create plan
        plan = CapacityPlan(
            team_id=team_id,
            plan_period=period,
            start_date=now,
            end_date=end,
            current_agents=current_agents,
            current_capacity_hours=current_capacity_hours,
            projected_tasks=projected_tasks,
            projected_hours_needed=projected_hours,
        )

        # Calculate gap and recommendations
        plan.calculate_gap()

        if plan.capacity_gap < 0:
            # Need more capacity
            hours_deficit = abs(plan.capacity_gap)
            plan.recommended_hires = max(1, int(hours_deficit / 24))  # Assume 24h/agent
            plan.risk_factors.append("Capacity deficit may cause delays")

        # Store plan
        if team_id not in self._capacity_plans:
            self._capacity_plans[team_id] = []
        self._capacity_plans[team_id].append(plan)

        return plan

    def _forecast_demand(self, team_id: str, period: str) -> int:
        """Forecast demand based on historical data."""
        # Simple forecast based on recent history
        # In production, would use more sophisticated forecasting
        recent_demand = [
            d["tasks"] for d in self._demand_history[-10:]
            if d.get("team_id") == team_id
        ]

        if not recent_demand:
            # Default estimates
            defaults = {"weekly": 50, "monthly": 200, "quarterly": 600}
            return defaults.get(period, 50)

        avg_demand = sum(recent_demand) / len(recent_demand)

        multipliers = {"weekly": 1, "monthly": 4, "quarterly": 12}
        return int(avg_demand * multipliers.get(period, 1))

    def record_demand(self, team_id: str, tasks: int, date: datetime = None):
        """Record actual demand for forecasting."""
        self._demand_history.append({
            "team_id": team_id,
            "tasks": tasks,
            "date": (date or datetime.utcnow()).isoformat(),
        })

    def get_capacity_summary(self, team_id: str) -> Dict[str, Any]:
        """Get capacity summary for a team."""
        plans = self._capacity_plans.get(team_id, [])
        latest_plan = plans[-1] if plans else None

        return {
            "team_id": team_id,
            "has_plan": latest_plan is not None,
            "latest_plan": latest_plan.to_dict() if latest_plan else None,
            "plan_count": len(plans),
            "recommendations": self._generate_recommendations(team_id),
        }

    def _generate_recommendations(self, team_id: str) -> List[str]:
        """Generate capacity recommendations."""
        recommendations = []
        plans = self._capacity_plans.get(team_id, [])

        if not plans:
            recommendations.append("Create a capacity plan to track resource needs")
            return recommendations

        latest = plans[-1]

        if latest.risk_level == "high":
            recommendations.append(f"High capacity risk: Consider hiring {latest.recommended_hires} agents")

        if latest.gap_percentage < -10:
            recommendations.append("Capacity deficit detected: Prioritize critical tasks or add resources")

        if latest.gap_percentage > 30:
            recommendations.append("Significant surplus capacity: Consider taking on more work or cross-training")

        if not recommendations:
            recommendations.append("Capacity is well-balanced")

        return recommendations


class WorkloadBalancer:
    """
    Balances workload across agents in real-time.

    Uses various strategies to optimize task distribution.
    """

    def __init__(self, capacity_planner: CapacityPlanner):
        self.planner = capacity_planner

    def select_agent(
        self,
        agent_ids: List[str],
        task_priority: str = "medium",
        task_complexity: str = "medium",
        required_skills: List[str] = None,
    ) -> Optional[str]:
        """Select the best agent for a task."""
        available = self.planner.find_available_agents(
            agent_ids,
            task_priority,
            required_capacity=1,
        )

        if not available:
            return None

        # Simple round-robin with utilization preference
        # In production, would consider skills, past performance, etc.
        return available[0]

    def should_delegate(
        self,
        from_agent_id: str,
        task_priority: str = "medium",
    ) -> bool:
        """Check if an agent should delegate work."""
        workload = self.planner.get_workload(from_agent_id)
        if not workload:
            return False

        # Delegate if overloaded and task isn't high priority
        if workload.workload_level == WorkloadLevel.OVERLOADED:
            return task_priority != "high"

        # Delegate if many high-priority tasks already assigned
        if workload.high_priority_tasks >= 3 and task_priority != "high":
            return True

        return False
