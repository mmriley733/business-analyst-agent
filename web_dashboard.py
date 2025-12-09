#!/usr/bin/env python3
"""
Web Dashboard - Phase 6.3

Simple web UI for monitoring and controlling the AI Agent Suite.

Features:
- Dashboard overview with system status
- Agent listing and details
- Workflow management and visualization
- Execution monitoring
- Real-time updates via SSE

Usage:
    from web_dashboard import create_dashboard_app
    import uvicorn

    app = create_dashboard_app()
    uvicorn.run(app, host="0.0.0.0", port=8080)
"""

from typing import Optional, List, Dict, Any
from datetime import datetime

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
import asyncio

from agent_registry import AgentRegistry
from task_queue import TaskQueue, Task
from agent_runner import AgentRunner
from workflow_engine import WorkflowEngine


# =============================================================================
# APPLICATION STATE
# =============================================================================

class DashboardState:
    """Shared dashboard state."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self.registry = AgentRegistry()
        self.registry.load_default_agents()

        self.queue = TaskQueue()
        self.runner = AgentRunner(self.registry, self.queue)
        self.engine = WorkflowEngine(self.runner)

        self._initialized = True

    @classmethod
    def reset(cls):
        """Reset state for testing."""
        cls._instance = None


def get_state() -> DashboardState:
    """Get dashboard state singleton."""
    return DashboardState()


# =============================================================================
# HTML TEMPLATES
# =============================================================================

BASE_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title} - AI Agent Suite</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f5f5f5; color: #333; }}
        .container {{ max-width: 1200px; margin: 0 auto; padding: 20px; }}
        header {{ background: #2c3e50; color: white; padding: 15px 20px; margin-bottom: 20px; }}
        header h1 {{ font-size: 1.5rem; }}
        nav {{ margin-top: 10px; }}
        nav a {{ color: #ecf0f1; text-decoration: none; margin-right: 20px; }}
        nav a:hover {{ text-decoration: underline; }}
        .card {{ background: white; border-radius: 8px; padding: 20px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .card h2 {{ margin-bottom: 15px; color: #2c3e50; font-size: 1.2rem; }}
        .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; }}
        .stat {{ text-align: center; padding: 20px; background: #ecf0f1; border-radius: 8px; }}
        .stat-value {{ font-size: 2rem; font-weight: bold; color: #2c3e50; }}
        .stat-label {{ color: #7f8c8d; margin-top: 5px; }}
        table {{ width: 100%; border-collapse: collapse; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #ecf0f1; }}
        th {{ background: #f8f9fa; font-weight: 600; }}
        .status {{ display: inline-block; padding: 4px 8px; border-radius: 4px; font-size: 0.85rem; }}
        .status-available {{ background: #d4edda; color: #155724; }}
        .status-running {{ background: #cce5ff; color: #004085; }}
        .status-pending {{ background: #fff3cd; color: #856404; }}
        .status-completed {{ background: #d4edda; color: #155724; }}
        .status-failed {{ background: #f8d7da; color: #721c24; }}
        .empty {{ color: #7f8c8d; font-style: italic; padding: 20px; text-align: center; }}
    </style>
</head>
<body>
    <header>
        <h1>AI Agent Suite Dashboard</h1>
        <nav>
            <a href="/">Dashboard</a>
            <a href="/agents">Agents</a>
            <a href="/workflows">Workflows</a>
            <a href="/executions">Executions</a>
            <a href="/tasks">Tasks</a>
        </nav>
    </header>
    <div class="container">
        {content}
    </div>
</body>
</html>
"""


def render_page(title: str, content: str) -> str:
    """Render a page with the base template."""
    return BASE_TEMPLATE.format(title=title, content=content)


# =============================================================================
# APP FACTORY
# =============================================================================

def create_dashboard_app() -> FastAPI:
    """
    Create and configure the dashboard application.

    Returns:
        Configured FastAPI app
    """
    # Reset state for clean testing
    DashboardState.reset()

    app = FastAPI(
        title="AI Agent Suite Dashboard",
        description="Web dashboard for the AI Agent Suite",
        version="1.0.0",
    )

    # -------------------------------------------------------------------------
    # Dashboard Pages
    # -------------------------------------------------------------------------

    @app.get("/", response_class=HTMLResponse)
    async def home_page():
        """Dashboard home page."""
        state = get_state()

        agents = state.registry.list_all()
        available = sum(1 for a in agents if state.registry.check_health(a.agent_id).value == "available")
        stats = state.queue.get_stats()
        workflows = len(state.engine.workflows)
        executions = len(state.engine._executions)

        content = f"""
        <div class="stats">
            <div class="stat">
                <div class="stat-value">{len(agents)}</div>
                <div class="stat-label">Total Agents</div>
            </div>
            <div class="stat">
                <div class="stat-value">{available}</div>
                <div class="stat-label">Available</div>
            </div>
            <div class="stat">
                <div class="stat-value">{workflows}</div>
                <div class="stat-label">Workflows</div>
            </div>
            <div class="stat">
                <div class="stat-value">{executions}</div>
                <div class="stat-label">Executions</div>
            </div>
            <div class="stat">
                <div class="stat-value">{stats.get('pending', 0)}</div>
                <div class="stat-label">Pending Tasks</div>
            </div>
        </div>

        <div class="card">
            <h2>Recent Activity</h2>
            <p class="empty">No recent activity</p>
        </div>
        """

        return render_page("Dashboard", content)

    @app.get("/agents", response_class=HTMLResponse)
    async def agents_page():
        """Agents listing page."""
        state = get_state()
        agents = state.registry.list_all()

        rows = ""
        for agent in agents:
            status = state.registry.check_health(agent.agent_id)
            status_class = f"status-{status.value}"
            rows += f"""
            <tr>
                <td>{agent.agent_id}</td>
                <td>{agent.name}</td>
                <td>{agent.role}</td>
                <td><span class="status {status_class}">{status.value}</span></td>
                <td>{', '.join(agent.capabilities[:3])}{'...' if len(agent.capabilities) > 3 else ''}</td>
            </tr>
            """

        content = f"""
        <div class="card">
            <h2>Agents ({len(agents)})</h2>
            <table>
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Name</th>
                        <th>Role</th>
                        <th>Status</th>
                        <th>Capabilities</th>
                    </tr>
                </thead>
                <tbody>
                    {rows if rows else '<tr><td colspan="5" class="empty">No agents registered</td></tr>'}
                </tbody>
            </table>
        </div>
        """

        return render_page("Agents", content)

    @app.get("/workflows", response_class=HTMLResponse)
    async def workflows_page():
        """Workflows listing page."""
        state = get_state()
        workflows = state.engine.workflows

        rows = ""
        for name, workflow in workflows.items():
            rows += f"""
            <tr>
                <td>{workflow.name}</td>
                <td>{workflow.description or '-'}</td>
                <td>{len(workflow.steps)}</td>
            </tr>
            """

        content = f"""
        <div class="card">
            <h2>Workflows ({len(workflows)})</h2>
            <table>
                <thead>
                    <tr>
                        <th>Name</th>
                        <th>Description</th>
                        <th>Steps</th>
                    </tr>
                </thead>
                <tbody>
                    {rows if rows else '<tr><td colspan="3" class="empty">No workflows defined</td></tr>'}
                </tbody>
            </table>
        </div>
        """

        return render_page("Workflows", content)

    @app.get("/executions", response_class=HTMLResponse)
    async def executions_page():
        """Executions listing page."""
        state = get_state()
        executions = state.engine._executions

        rows = ""
        for exec_id, execution in executions.items():
            status_class = f"status-{execution.status.value}"
            rows += f"""
            <tr>
                <td>{execution.execution_id}</td>
                <td>{execution.workflow_name}</td>
                <td><span class="status {status_class}">{execution.status.value}</span></td>
                <td>{execution.started_at.strftime('%H:%M:%S') if execution.started_at else '-'}</td>
            </tr>
            """

        content = f"""
        <div class="card">
            <h2>Executions ({len(executions)})</h2>
            <table>
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Workflow</th>
                        <th>Status</th>
                        <th>Started</th>
                    </tr>
                </thead>
                <tbody>
                    {rows if rows else '<tr><td colspan="4" class="empty">No executions</td></tr>'}
                </tbody>
            </table>
        </div>
        """

        return render_page("Executions", content)

    @app.get("/tasks", response_class=HTMLResponse)
    async def tasks_page():
        """Tasks listing page."""
        state = get_state()

        rows = ""
        for task_id in list(state.queue._tasks.keys()):
            task = state.queue.get(task_id)
            if task:
                status_class = f"status-{task.status.value}"
                rows += f"""
                <tr>
                    <td>{task.task_id}</td>
                    <td>{task.name}</td>
                    <td><span class="status {status_class}">{task.status.value}</span></td>
                    <td>{task.priority.value}</td>
                </tr>
                """

        task_count = len(state.queue._tasks)

        content = f"""
        <div class="card">
            <h2>Tasks ({task_count})</h2>
            <table>
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Name</th>
                        <th>Status</th>
                        <th>Priority</th>
                    </tr>
                </thead>
                <tbody>
                    {rows if rows else '<tr><td colspan="4" class="empty">No tasks in queue</td></tr>'}
                </tbody>
            </table>
        </div>
        """

        return render_page("Tasks", content)

    # -------------------------------------------------------------------------
    # Dashboard API
    # -------------------------------------------------------------------------

    @app.get("/api/status")
    async def api_status():
        """Get system status."""
        state = get_state()

        agents = state.registry.list_all()
        available = sum(1 for a in agents if state.registry.check_health(a.agent_id).value == "available")
        stats = state.queue.get_stats()

        return {
            "agents": {
                "total": len(agents),
                "available": available
            },
            "workflows": len(state.engine.workflows),
            "executions": len(state.engine._executions),
            "tasks": stats
        }

    @app.get("/api/agents")
    async def api_agents():
        """Get agents list."""
        state = get_state()
        agents = state.registry.list_all()

        return [
            {
                "agent_id": a.agent_id,
                "name": a.name,
                "role": a.role,
                "status": state.registry.check_health(a.agent_id).value,
                "capabilities": a.capabilities
            }
            for a in agents
        ]

    @app.get("/api/workflows")
    async def api_workflows():
        """Get workflows list."""
        state = get_state()

        return [
            {
                "name": w.name,
                "description": w.description,
                "steps": len(w.steps)
            }
            for w in state.engine.workflows.values()
        ]

    @app.get("/api/executions")
    async def api_executions():
        """Get executions list."""
        state = get_state()

        return [
            {
                "execution_id": e.execution_id,
                "workflow_name": e.workflow_name,
                "status": e.status.value
            }
            for e in state.engine._executions.values()
        ]

    @app.get("/api/tasks")
    async def api_tasks():
        """Get tasks list."""
        state = get_state()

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

        return tasks

    # -------------------------------------------------------------------------
    # Static Assets
    # -------------------------------------------------------------------------

    @app.get("/static/style.css")
    async def static_css():
        """Serve CSS (inline in templates, but endpoint exists)."""
        css = """
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: sans-serif; background: #f5f5f5; }
        """
        return HTMLResponse(content=css, media_type="text/css")

    # -------------------------------------------------------------------------
    # Real-time Updates
    # -------------------------------------------------------------------------

    @app.get("/api/events")
    async def sse_events():
        """Server-sent events for real-time updates."""

        async def event_generator():
            while True:
                state = get_state()
                stats = state.queue.get_stats()

                data = {
                    "type": "status",
                    "tasks": stats.get("total", 0),
                    "executions": len(state.engine._executions)
                }

                yield f"data: {data}\n\n"
                await asyncio.sleep(5)

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream"
        )

    return app


# =============================================================================
# CLI
# =============================================================================

def main():
    """Run the dashboard server."""
    import argparse

    parser = argparse.ArgumentParser(description="AI Agent Suite Dashboard")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8080, help="Port to bind to")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload")

    args = parser.parse_args()

    try:
        import uvicorn
        print(f"\n🖥️  Starting AI Agent Suite Dashboard")
        print(f"   URL: http://{args.host}:{args.port}")
        print()
        uvicorn.run(
            "web_dashboard:create_dashboard_app",
            host=args.host,
            port=args.port,
            reload=args.reload,
            factory=True
        )
    except ImportError:
        print("Error: uvicorn not installed. Run: pip install uvicorn")


if __name__ == "__main__":
    main()
