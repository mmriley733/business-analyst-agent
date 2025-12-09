#!/usr/bin/env python3
"""
REST API Server - Phase 6.1

FastAPI server for the AI Agent Suite orchestration system.

Features:
- Agent registry endpoints (list, get, capabilities)
- Task queue endpoints (create, status, cancel)
- Workflow endpoints (create, start, status, graph)
- Execution endpoints (status, progress, results, cancel)

Usage:
    from api_server import create_app
    import uvicorn

    app = create_app()
    uvicorn.run(app, host="0.0.0.0", port=8000)
"""

from typing import Optional, List, Dict, Any
from enum import Enum
from datetime import datetime
from pydantic import BaseModel, Field

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse

from agent_registry import AgentRegistry, AgentInfo, AgentStatus
from task_queue import TaskQueue, Task, TaskPriority, TaskStatus
from agent_runner import AgentRunner
from workflow_engine import (
    WorkflowEngine, Workflow, WorkflowStep,
    WorkflowStatus, WorkflowExecution
)


# =============================================================================
# PYDANTIC MODELS
# =============================================================================

class PriorityEnum(str, Enum):
    """Task priority levels."""
    low = "low"
    normal = "normal"
    high = "high"
    critical = "critical"


class TaskCreate(BaseModel):
    """Request model for creating a task."""
    name: str
    required_capabilities: List[str] = Field(default_factory=list)
    priority: PriorityEnum = PriorityEnum.normal
    payload: Dict[str, Any] = Field(default_factory=dict)


class TaskResponse(BaseModel):
    """Response model for a task."""
    task_id: str
    name: str
    status: str
    priority: str
    required_capabilities: List[str]


class WorkflowStepCreate(BaseModel):
    """Request model for a workflow step."""
    name: str
    agent: str
    task: str
    required_capabilities: List[str] = Field(default_factory=list)
    depends_on: List[str] = Field(default_factory=list)
    timeout: float = 300.0


class WorkflowCreate(BaseModel):
    """Request model for creating a workflow."""
    name: str
    description: str = ""
    steps: List[WorkflowStepCreate]


class WorkflowStartRequest(BaseModel):
    """Request model for starting a workflow."""
    context: Dict[str, Any] = Field(default_factory=dict)


class AgentResponse(BaseModel):
    """Response model for an agent."""
    agent_id: str
    name: str
    role: str
    status: str
    capabilities: List[str]


class AgentCreate(BaseModel):
    """Request model for creating an agent."""
    agent_id: Optional[str] = None
    name: str
    role: str
    capabilities: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class AgentUpdate(BaseModel):
    """Request model for updating an agent."""
    name: Optional[str] = None
    role: Optional[str] = None
    capabilities: Optional[List[str]] = None
    status: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class SystemSettings(BaseModel):
    """System configuration settings."""
    api_rate_limit: int = 100
    max_concurrent_executions: int = 10
    task_timeout: int = 300
    retry_attempts: int = 3
    log_level: str = "info"


class ExecutionRetryRequest(BaseModel):
    """Request model for retrying an execution."""
    from_step: Optional[str] = None


# =============================================================================
# APPLICATION STATE
# =============================================================================

class AppState:
    """Shared application state."""

    def __init__(self):
        self.registry = AgentRegistry()
        self.registry.load_default_agents()

        self.queue = TaskQueue()
        self.runner = AgentRunner(self.registry, self.queue)
        self.engine = WorkflowEngine(self.runner)

        # Track all executions (active and completed)
        self._all_executions: Dict[str, WorkflowExecution] = {}

        # System settings
        self._settings = SystemSettings()

        # Agent metrics tracking
        self._agent_metrics: Dict[str, Dict[str, Any]] = {}

        # System start time for uptime calculation
        self._start_time = datetime.now()


# Global state instance
_app_state: Optional[AppState] = None


def get_state() -> AppState:
    """Get or create application state."""
    global _app_state
    if _app_state is None:
        _app_state = AppState()
    return _app_state


def reset_state() -> None:
    """Reset application state (for testing)."""
    global _app_state
    _app_state = None


# =============================================================================
# APP FACTORY
# =============================================================================

def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.

    Returns:
        Configured FastAPI app
    """
    # Reset state for clean testing
    reset_state()

    app = FastAPI(
        title="AI Agent Suite API",
        description="REST API for the AI Agent Suite orchestration system",
        version="1.0.0",
    )

    # -------------------------------------------------------------------------
    # Health Endpoints
    # -------------------------------------------------------------------------

    @app.get("/health")
    async def health_check():
        """Check system health."""
        state = get_state()

        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "components": {
                "registry": {
                    "status": "healthy",
                    "agent_count": len(state.registry.list_all())
                },
                "queue": {
                    "status": "healthy",
                    "size": state.queue.size()
                },
                "engine": {
                    "status": "healthy",
                    "workflow_count": len(state.engine.workflows)
                }
            }
        }

    # -------------------------------------------------------------------------
    # Agent Endpoints
    # -------------------------------------------------------------------------

    @app.get("/agents")
    async def list_agents(capability: Optional[str] = Query(None)):
        """List all agents, optionally filtered by capability."""
        state = get_state()

        if capability:
            agents = state.registry.find_by_capabilities([capability])
        else:
            agents = state.registry.list_all()

        return {
            "agents": [
                {
                    "agent_id": a.agent_id,
                    "name": a.name,
                    "role": a.role,
                    "status": state.registry.check_health(a.agent_id).value,
                    "capabilities": a.capabilities
                }
                for a in agents
            ]
        }

    @app.get("/agents/{agent_id}")
    async def get_agent(agent_id: str):
        """Get agent details."""
        state = get_state()
        agent = state.registry.get(agent_id)

        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")

        return {
            "agent_id": agent.agent_id,
            "name": agent.name,
            "role": agent.role,
            "status": state.registry.check_health(agent_id).value,
            "capabilities": agent.capabilities,
            "metadata": agent.metadata
        }

    @app.get("/agents/{agent_id}/capabilities")
    async def get_agent_capabilities(agent_id: str):
        """Get agent capabilities."""
        state = get_state()
        agent = state.registry.get(agent_id)

        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")

        return {
            "agent_id": agent_id,
            "capabilities": agent.capabilities
        }

    @app.post("/agents", status_code=201)
    async def create_agent(agent_data: AgentCreate):
        """Create a new agent."""
        state = get_state()

        # Generate agent_id if not provided
        agent_id = agent_data.agent_id or f"agent-{datetime.now().strftime('%Y%m%d%H%M%S%f')}"

        # Check if agent already exists
        if state.registry.get(agent_id):
            raise HTTPException(status_code=409, detail="Agent with this ID already exists")

        agent = AgentInfo(
            agent_id=agent_id,
            name=agent_data.name,
            role=agent_data.role,
            capabilities=agent_data.capabilities,
            metadata=agent_data.metadata
        )

        state.registry.register(agent)

        # Initialize metrics for new agent
        state._agent_metrics[agent_id] = {
            "tasks_completed": 0,
            "tasks_failed": 0,
            "total_duration_ms": 0,
            "created_at": datetime.now().isoformat()
        }

        return {
            "agent_id": agent_id,
            "name": agent.name,
            "role": agent.role,
            "status": state.registry.check_health(agent_id).value,
            "capabilities": agent.capabilities
        }

    @app.put("/agents/{agent_id}")
    async def update_agent(agent_id: str, agent_data: AgentUpdate):
        """Update an existing agent."""
        state = get_state()
        agent = state.registry.get(agent_id)

        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")

        # Update fields if provided
        if agent_data.name is not None:
            agent.name = agent_data.name
        if agent_data.role is not None:
            agent.role = agent_data.role
        if agent_data.capabilities is not None:
            agent.capabilities = agent_data.capabilities
        if agent_data.metadata is not None:
            agent.metadata = agent_data.metadata
        if agent_data.status is not None:
            status_map = {
                "available": AgentStatus.AVAILABLE,
                "busy": AgentStatus.BUSY,
                "unavailable": AgentStatus.UNAVAILABLE,
                "offline": AgentStatus.OFFLINE,
            }
            if agent_data.status in status_map:
                agent.status = status_map[agent_data.status]

        return {
            "agent_id": agent_id,
            "name": agent.name,
            "role": agent.role,
            "status": agent.status.value,
            "capabilities": agent.capabilities,
            "metadata": agent.metadata
        }

    @app.delete("/agents/{agent_id}")
    async def delete_agent(agent_id: str):
        """Delete an agent."""
        state = get_state()
        agent = state.registry.get(agent_id)

        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")

        state.registry.unregister(agent_id)

        # Clean up metrics
        if agent_id in state._agent_metrics:
            del state._agent_metrics[agent_id]

        return {"status": "deleted", "agent_id": agent_id}

    @app.put("/agents/{agent_id}/status")
    async def update_agent_status(agent_id: str, status: str = Query(...)):
        """Update agent status (available, busy, offline, paused)."""
        state = get_state()
        agent = state.registry.get(agent_id)

        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")

        status_map = {
            "available": AgentStatus.AVAILABLE,
            "busy": AgentStatus.BUSY,
            "unavailable": AgentStatus.UNAVAILABLE,
            "offline": AgentStatus.OFFLINE,
            "paused": AgentStatus.OFFLINE,  # Map paused to offline
        }

        if status not in status_map:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid status. Must be one of: {list(status_map.keys())}"
            )

        agent.status = status_map[status]

        return {
            "agent_id": agent_id,
            "status": agent.status.value
        }

    @app.get("/agents/{agent_id}/metrics")
    async def get_agent_metrics(agent_id: str):
        """Get metrics for a specific agent."""
        state = get_state()
        agent = state.registry.get(agent_id)

        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")

        metrics = state._agent_metrics.get(agent_id, {
            "tasks_completed": 0,
            "tasks_failed": 0,
            "total_duration_ms": 0
        })

        total_tasks = metrics.get("tasks_completed", 0) + metrics.get("tasks_failed", 0)
        success_rate = (
            (metrics.get("tasks_completed", 0) / total_tasks * 100)
            if total_tasks > 0 else 100.0
        )
        avg_duration = (
            metrics.get("total_duration_ms", 0) / metrics.get("tasks_completed", 1)
            if metrics.get("tasks_completed", 0) > 0 else 0
        )

        return {
            "agent_id": agent_id,
            "name": agent.name,
            "tasks_completed": metrics.get("tasks_completed", 0),
            "tasks_failed": metrics.get("tasks_failed", 0),
            "success_rate": round(success_rate, 2),
            "avg_duration_ms": round(avg_duration, 2),
            "status": state.registry.check_health(agent_id).value
        }

    # -------------------------------------------------------------------------
    # Task Endpoints
    # -------------------------------------------------------------------------

    @app.post("/tasks", status_code=201)
    async def create_task(task_data: TaskCreate):
        """Create a new task."""
        state = get_state()

        # Map priority string to enum
        priority_map = {
            "low": TaskPriority.LOW,
            "normal": TaskPriority.NORMAL,
            "high": TaskPriority.HIGH,
            "critical": TaskPriority.CRITICAL
        }
        priority = priority_map.get(task_data.priority.value, TaskPriority.NORMAL)

        task = Task(
            task_id=f"task-{datetime.now().strftime('%Y%m%d%H%M%S%f')}",
            name=task_data.name,
            required_capabilities=task_data.required_capabilities,
            priority=priority,
            payload=task_data.payload
        )

        state.queue.enqueue(task)

        return {
            "task_id": task.task_id,
            "name": task.name,
            "status": task.status.value,
            "priority": task.priority.value
        }

    @app.get("/tasks")
    async def list_tasks():
        """List all tasks."""
        state = get_state()

        # Get all tasks from queue
        tasks = []
        for task_id in list(state.queue._tasks.keys()):
            task = state.queue.get(task_id)
            if task:
                tasks.append({
                    "task_id": task.task_id,
                    "name": task.name,
                    "status": task.status.value,
                    "priority": task.priority.value
                })

        return {"tasks": tasks}

    @app.get("/tasks/stats")
    async def get_task_stats():
        """Get task queue statistics."""
        state = get_state()
        stats = state.queue.get_stats()

        return {
            "pending": stats.get("pending", 0),
            "in_progress": stats.get("in_progress", 0),
            "completed": stats.get("completed", 0),
            "failed": stats.get("failed", 0),
            "total": stats.get("total", 0)
        }

    @app.get("/tasks/{task_id}")
    async def get_task(task_id: str):
        """Get task details."""
        state = get_state()
        task = state.queue.get(task_id)

        if not task:
            raise HTTPException(status_code=404, detail="Task not found")

        return {
            "task_id": task.task_id,
            "name": task.name,
            "status": task.status.value,
            "priority": task.priority.value,
            "required_capabilities": task.required_capabilities,
            "created_at": task.created_at.isoformat() if task.created_at else None
        }

    @app.delete("/tasks/{task_id}")
    async def cancel_task(task_id: str):
        """Cancel a task."""
        state = get_state()
        task = state.queue.get(task_id)

        if not task:
            raise HTTPException(status_code=404, detail="Task not found")

        state.queue.cancel(task_id)

        return {"status": "cancelled", "task_id": task_id}

    # -------------------------------------------------------------------------
    # Workflow Endpoints
    # -------------------------------------------------------------------------

    @app.post("/workflows", status_code=201)
    async def create_workflow(workflow_data: WorkflowCreate):
        """Create a workflow definition."""
        state = get_state()

        steps = [
            WorkflowStep(
                name=s.name,
                agent=s.agent,
                task=s.task,
                required_capabilities=s.required_capabilities,
                depends_on=s.depends_on,
                timeout=s.timeout
            )
            for s in workflow_data.steps
        ]

        workflow = Workflow(
            name=workflow_data.name,
            description=workflow_data.description,
            steps=steps
        )

        state.engine.register_workflow(workflow)

        return {
            "name": workflow.name,
            "description": workflow.description,
            "step_count": len(workflow.steps)
        }

    @app.get("/workflows/{name}")
    async def get_workflow(name: str):
        """Get workflow definition."""
        state = get_state()
        workflow = state.engine.get_workflow(name)

        if not workflow:
            raise HTTPException(status_code=404, detail="Workflow not found")

        return {
            "name": workflow.name,
            "description": workflow.description,
            "steps": [
                {
                    "name": s.name,
                    "agent": s.agent,
                    "task": s.task,
                    "depends_on": s.depends_on
                }
                for s in workflow.steps
            ]
        }

    @app.get("/workflows")
    async def list_workflows():
        """List all workflows."""
        state = get_state()

        return {
            "workflows": [
                {
                    "name": w.name,
                    "description": w.description,
                    "step_count": len(w.steps)
                }
                for w in state.engine.workflows.values()
            ]
        }

    @app.post("/workflows/{name}/start")
    async def start_workflow(name: str, request: Optional[WorkflowStartRequest] = None):
        """Start a workflow execution."""
        state = get_state()
        workflow = state.engine.get_workflow(name)

        if not workflow:
            raise HTTPException(status_code=404, detail="Workflow not found")

        context = request.context if request else {}
        exec_id = state.engine.start(name, context=context)

        # Track execution
        execution = state.engine.get_execution_status(exec_id)
        if execution:
            state._all_executions[exec_id] = execution

        return {
            "execution_id": exec_id,
            "workflow_name": name,
            "status": "started"
        }

    @app.get("/workflows/{name}/graph")
    async def get_workflow_graph(name: str):
        """Get workflow as graph structure."""
        state = get_state()
        workflow = state.engine.get_workflow(name)

        if not workflow:
            raise HTTPException(status_code=404, detail="Workflow not found")

        return state.engine.get_workflow_graph(name)

    # -------------------------------------------------------------------------
    # Execution Endpoints
    # -------------------------------------------------------------------------

    @app.get("/executions/{exec_id}")
    async def get_execution_status(exec_id: str):
        """Get execution status."""
        state = get_state()

        # Check in engine first
        execution = state.engine.get_execution_status(exec_id)

        # Fall back to tracked executions
        if not execution:
            execution = state._all_executions.get(exec_id)

        if not execution:
            raise HTTPException(status_code=404, detail="Execution not found")

        return {
            "execution_id": execution.execution_id,
            "workflow_name": execution.workflow_name,
            "status": execution.status.value,
            "started_at": execution.started_at.isoformat() if execution.started_at else None,
            "completed_at": execution.completed_at.isoformat() if execution.completed_at else None,
            "steps": {
                name: {
                    "status": step.status.value,
                    "error": step.error
                }
                for name, step in execution.step_executions.items()
            }
        }

    @app.get("/executions")
    async def list_executions():
        """List all executions."""
        state = get_state()

        # Get active from engine
        active = state.engine.list_active_executions()

        # Combine with tracked
        all_execs = list(state._all_executions.values())

        # Deduplicate
        seen = set()
        executions = []
        for e in active + all_execs:
            if e.execution_id not in seen:
                seen.add(e.execution_id)
                executions.append({
                    "execution_id": e.execution_id,
                    "workflow_name": e.workflow_name,
                    "status": e.status.value
                })

        return {"executions": executions}

    @app.get("/executions/{exec_id}/progress")
    async def get_execution_progress(exec_id: str):
        """Get execution progress."""
        state = get_state()

        execution = state.engine.get_execution_status(exec_id)
        if not execution:
            execution = state._all_executions.get(exec_id)

        if not execution:
            raise HTTPException(status_code=404, detail="Execution not found")

        progress = state.engine.get_progress(exec_id)

        if not progress:
            # Calculate manually
            total = len(execution.step_executions)
            completed = sum(
                1 for s in execution.step_executions.values()
                if s.status.value == "completed"
            )
            progress = {
                "total_steps": total,
                "completed_steps": completed,
                "percent_complete": (completed / total * 100) if total > 0 else 0
            }

        return progress

    @app.get("/executions/{exec_id}/results")
    async def get_execution_results(exec_id: str):
        """Get execution step results."""
        state = get_state()

        execution = state.engine.get_execution_status(exec_id)
        if not execution:
            execution = state._all_executions.get(exec_id)

        if not execution:
            raise HTTPException(status_code=404, detail="Execution not found")

        results = state.engine.get_step_results(exec_id)

        return {"results": results}

    @app.post("/executions/{exec_id}/cancel")
    async def cancel_execution(exec_id: str):
        """Cancel an execution."""
        state = get_state()

        execution = state.engine.get_execution_status(exec_id)
        if not execution:
            execution = state._all_executions.get(exec_id)

        if not execution:
            raise HTTPException(status_code=404, detail="Execution not found")

        # Update status to cancelled
        execution.status = WorkflowStatus.CANCELLED

        return {"status": "cancelled", "execution_id": exec_id}

    @app.post("/executions/{exec_id}/retry")
    async def retry_execution(exec_id: str, request: Optional[ExecutionRetryRequest] = None):
        """Retry a failed execution."""
        state = get_state()

        execution = state.engine.get_execution_status(exec_id)
        if not execution:
            execution = state._all_executions.get(exec_id)

        if not execution:
            raise HTTPException(status_code=404, detail="Execution not found")

        if execution.status not in [WorkflowStatus.FAILED, WorkflowStatus.CANCELLED]:
            raise HTTPException(
                status_code=400,
                detail="Can only retry failed or cancelled executions"
            )

        # Get the workflow
        workflow = state.engine.get_workflow(execution.workflow_name)
        if not workflow:
            raise HTTPException(status_code=404, detail="Workflow not found")

        # Start a new execution with the same context
        new_exec_id = state.engine.start(execution.workflow_name, context=execution.context)

        # Track new execution
        new_execution = state.engine.get_execution_status(new_exec_id)
        if new_execution:
            state._all_executions[new_exec_id] = new_execution

        return {
            "status": "retrying",
            "original_execution_id": exec_id,
            "new_execution_id": new_exec_id,
            "workflow_name": execution.workflow_name
        }

    # -------------------------------------------------------------------------
    # System Endpoints
    # -------------------------------------------------------------------------

    @app.get("/system/metrics")
    async def get_system_metrics():
        """Get system-wide metrics for observability dashboard."""
        state = get_state()
        import random

        # Calculate uptime
        uptime_seconds = (datetime.now() - state._start_time).total_seconds()

        # Get system metrics
        try:
            import psutil
            cpu_percent = psutil.cpu_percent(interval=0.1)
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
        except ImportError:
            # psutil not available, use simulated values
            cpu_percent = random.uniform(10, 30)
            memory_percent = random.uniform(40, 60)
        except Exception:
            cpu_percent = random.uniform(10, 30)
            memory_percent = random.uniform(40, 60)

        # Get agent metrics
        agents = state.registry.list_all()
        agent_metrics = []
        for agent in agents:
            metrics = state._agent_metrics.get(agent.agent_id, {})
            total = metrics.get("tasks_completed", 0) + metrics.get("tasks_failed", 0)
            success_rate = (
                metrics.get("tasks_completed", 0) / total * 100
                if total > 0 else 100.0
            )
            avg_duration = (
                metrics.get("total_duration_ms", 0) / metrics.get("tasks_completed", 1)
                if metrics.get("tasks_completed", 0) > 0 else 0
            )
            agent_metrics.append({
                "agent_id": agent.agent_id,
                "name": agent.name,
                "tasks_completed": metrics.get("tasks_completed", 0),
                "avg_duration": round(avg_duration, 2),
                "success_rate": round(success_rate, 2),
                "status": state.registry.check_health(agent.agent_id).value
            })

        # Generate time series data (simulated for now)
        now = datetime.now()
        request_rate = []
        response_time = []
        error_rate = []
        task_throughput = []

        for i in range(30):
            timestamp = (now.timestamp() - (29 - i) * 60) * 1000
            request_rate.append({
                "timestamp": datetime.fromtimestamp(timestamp / 1000).isoformat(),
                "value": random.uniform(10, 50)
            })
            response_time.append({
                "timestamp": datetime.fromtimestamp(timestamp / 1000).isoformat(),
                "value": random.uniform(50, 200)
            })
            error_rate.append({
                "timestamp": datetime.fromtimestamp(timestamp / 1000).isoformat(),
                "value": random.uniform(0, 5)
            })
            task_throughput.append({
                "timestamp": datetime.fromtimestamp(timestamp / 1000).isoformat(),
                "value": random.uniform(5, 20)
            })

        return {
            "cpu": round(cpu_percent, 1),
            "memory": round(memory_percent, 1),
            "connections": len(agents),
            "uptime": int(uptime_seconds),
            "request_rate": request_rate,
            "response_time": response_time,
            "error_rate": error_rate,
            "task_throughput": task_throughput,
            "agent_metrics": agent_metrics,
            "alerts": []  # No active alerts
        }

    @app.get("/system/settings")
    async def get_system_settings():
        """Get system settings."""
        state = get_state()
        return {
            "api_rate_limit": state._settings.api_rate_limit,
            "max_concurrent_executions": state._settings.max_concurrent_executions,
            "task_timeout": state._settings.task_timeout,
            "retry_attempts": state._settings.retry_attempts,
            "log_level": state._settings.log_level
        }

    @app.put("/system/settings")
    async def update_system_settings(settings: SystemSettings):
        """Update system settings."""
        state = get_state()
        state._settings = settings
        return {
            "api_rate_limit": state._settings.api_rate_limit,
            "max_concurrent_executions": state._settings.max_concurrent_executions,
            "task_timeout": state._settings.task_timeout,
            "retry_attempts": state._settings.retry_attempts,
            "log_level": state._settings.log_level
        }

    @app.delete("/system/data")
    async def clear_all_data():
        """Clear all data (danger zone)."""
        state = get_state()

        # Clear executions
        state._all_executions.clear()

        # Clear tasks
        state.queue._tasks.clear()

        # Clear workflows
        state.engine.workflows.clear()

        # Clear agent metrics (but keep agents)
        state._agent_metrics.clear()

        return {"status": "cleared", "timestamp": datetime.now().isoformat()}

    @app.post("/system/reset")
    async def reset_system():
        """Reset system to defaults."""
        reset_state()
        return {"status": "reset", "timestamp": datetime.now().isoformat()}

    # -------------------------------------------------------------------------
    # Metrics Endpoints
    # -------------------------------------------------------------------------

    @app.get("/metrics")
    async def get_prometheus_metrics():
        """Get Prometheus-format metrics."""
        state = get_state()

        metrics_lines = []

        # Agent count
        metrics_lines.append(f"# HELP agents_total Total number of registered agents")
        metrics_lines.append(f"# TYPE agents_total gauge")
        metrics_lines.append(f"agents_total {len(state.registry.list_all())}")

        # Agent status counts
        agents = state.registry.list_all()
        status_counts = {}
        for agent in agents:
            status = state.registry.check_health(agent.agent_id).value
            status_counts[status] = status_counts.get(status, 0) + 1

        metrics_lines.append(f"# HELP agents_by_status Agents by status")
        metrics_lines.append(f"# TYPE agents_by_status gauge")
        for status, count in status_counts.items():
            metrics_lines.append(f'agents_by_status{{status="{status}"}} {count}')

        # Task queue size
        metrics_lines.append(f"# HELP task_queue_size Current task queue size")
        metrics_lines.append(f"# TYPE task_queue_size gauge")
        metrics_lines.append(f"task_queue_size {state.queue.size()}")

        # Execution counts
        exec_counts = {"running": 0, "completed": 0, "failed": 0, "cancelled": 0}
        for exec in state._all_executions.values():
            exec_counts[exec.status.value] = exec_counts.get(exec.status.value, 0) + 1

        metrics_lines.append(f"# HELP executions_by_status Executions by status")
        metrics_lines.append(f"# TYPE executions_by_status gauge")
        for status, count in exec_counts.items():
            metrics_lines.append(f'executions_by_status{{status="{status}"}} {count}')

        # Workflow count
        metrics_lines.append(f"# HELP workflows_total Total registered workflows")
        metrics_lines.append(f"# TYPE workflows_total gauge")
        metrics_lines.append(f"workflows_total {len(state.engine.workflows)}")

        return JSONResponse(
            content="\n".join(metrics_lines),
            media_type="text/plain"
        )

    @app.get("/metrics/summary")
    async def get_metrics_summary():
        """Get dashboard metrics summary."""
        state = get_state()

        agents = state.registry.list_all()
        active_agents = sum(
            1 for a in agents
            if state.registry.check_health(a.agent_id) == AgentStatus.AVAILABLE
        )

        task_stats = state.queue.get_stats()

        active_executions = sum(
            1 for e in state._all_executions.values()
            if e.status == WorkflowStatus.RUNNING
        )

        return {
            "total_agents": len(agents),
            "active_agents": active_agents,
            "total_tasks": task_stats.get("total", 0),
            "pending_tasks": task_stats.get("pending", 0),
            "completed_tasks": task_stats.get("completed", 0),
            "failed_tasks": task_stats.get("failed", 0),
            "total_workflows": len(state.engine.workflows),
            "active_executions": active_executions
        }

    # -------------------------------------------------------------------------
    # Auth Info Endpoint (for frontend)
    # -------------------------------------------------------------------------

    @app.get("/auth/validate")
    async def validate_auth():
        """Validate current API key (placeholder - always valid in dev mode)."""
        return {"valid": True, "owner": "developer"}

    @app.get("/auth/me")
    async def get_current_user():
        """Get current user info (placeholder)."""
        return {
            "key_id": "dev-key-001",
            "name": "Development Key",
            "roles": ["admin", "developer"],
            "created_at": "2024-01-01T00:00:00Z",
            "expires_at": None
        }

    return app


# =============================================================================
# CLI
# =============================================================================

def main():
    """Run the API server."""
    import argparse

    parser = argparse.ArgumentParser(description="AI Agent Suite API Server")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8000, help="Port to bind to")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload")

    args = parser.parse_args()

    try:
        import uvicorn
        print(f"\n🚀 Starting AI Agent Suite API Server")
        print(f"   URL: http://{args.host}:{args.port}")
        print(f"   Docs: http://{args.host}:{args.port}/docs")
        print()
        uvicorn.run(
            "api_server:create_app",
            host=args.host,
            port=args.port,
            reload=args.reload,
            factory=True
        )
    except ImportError:
        print("Error: uvicorn not installed. Run: pip install uvicorn")


if __name__ == "__main__":
    main()
