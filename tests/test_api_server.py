"""
Tests for REST API Server (Phase 6.1)

TDD RED Phase: Writing tests before implementation.
These tests define the expected behavior of the API server.
"""

import pytest
from unittest.mock import Mock, MagicMock, patch


# =============================================================================
# TEST: API Server Setup
# =============================================================================

class TestAPIServerSetup:
    """Tests for API server initialization."""

    def test_create_app(self):
        """Should create FastAPI application."""
        from api_server import create_app

        app = create_app()

        assert app is not None
        assert app.title == "AI Agent Suite API"

    def test_app_has_version(self):
        """App should have version info."""
        from api_server import create_app

        app = create_app()

        assert app.version is not None

    def test_app_includes_routers(self):
        """App should include all API routers."""
        from api_server import create_app

        app = create_app()

        # Check routes exist
        routes = [r.path for r in app.routes]
        assert "/health" in routes or any("/health" in r for r in routes)


# =============================================================================
# TEST: Health Endpoints
# =============================================================================

class TestHealthEndpoints:
    """Tests for health check endpoints."""

    def test_health_check(self):
        """GET /health should return healthy status."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"

    def test_health_includes_components(self):
        """Health check should include component statuses."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.get("/health")
        data = response.json()

        assert "components" in data
        assert "registry" in data["components"]
        assert "queue" in data["components"]


# =============================================================================
# TEST: Agent Registry Endpoints
# =============================================================================

class TestAgentEndpoints:
    """Tests for agent registry API endpoints."""

    def test_list_agents(self):
        """GET /agents should return list of agents."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.get("/agents")

        assert response.status_code == 200
        data = response.json()
        assert "agents" in data
        assert isinstance(data["agents"], list)

    def test_get_agent(self):
        """GET /agents/{id} should return agent details."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        # First list agents to get a valid ID
        list_response = client.get("/agents")
        agents = list_response.json()["agents"]

        if agents:
            agent_id = agents[0]["agent_id"]
            response = client.get(f"/agents/{agent_id}")

            assert response.status_code == 200
            data = response.json()
            assert data["agent_id"] == agent_id

    def test_get_agent_not_found(self):
        """GET /agents/{id} should return 404 for unknown agent."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.get("/agents/nonexistent-agent")

        assert response.status_code == 404

    def test_get_agent_capabilities(self):
        """GET /agents/{id}/capabilities should return capabilities."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        list_response = client.get("/agents")
        agents = list_response.json()["agents"]

        if agents:
            agent_id = agents[0]["agent_id"]
            response = client.get(f"/agents/{agent_id}/capabilities")

            assert response.status_code == 200
            data = response.json()
            assert "capabilities" in data

    def test_find_agents_by_capability(self):
        """GET /agents?capability=X should filter by capability."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.get("/agents?capability=coding")

        assert response.status_code == 200
        data = response.json()
        assert "agents" in data


# =============================================================================
# TEST: Task Queue Endpoints
# =============================================================================

class TestTaskEndpoints:
    """Tests for task queue API endpoints."""

    def test_enqueue_task(self):
        """POST /tasks should create a new task."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        task_data = {
            "name": "Test task",
            "required_capabilities": ["coding"],
            "priority": "normal"
        }

        response = client.post("/tasks", json=task_data)

        assert response.status_code == 201
        data = response.json()
        assert "task_id" in data

    def test_get_task(self):
        """GET /tasks/{id} should return task details."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        # Create task first
        task_data = {"name": "Test task", "required_capabilities": []}
        create_response = client.post("/tasks", json=task_data)
        task_id = create_response.json()["task_id"]

        response = client.get(f"/tasks/{task_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["task_id"] == task_id

    def test_get_task_not_found(self):
        """GET /tasks/{id} should return 404 for unknown task."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.get("/tasks/nonexistent-task")

        assert response.status_code == 404

    def test_list_tasks(self):
        """GET /tasks should return task list."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.get("/tasks")

        assert response.status_code == 200
        data = response.json()
        assert "tasks" in data

    def test_get_queue_stats(self):
        """GET /tasks/stats should return queue statistics."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.get("/tasks/stats")

        assert response.status_code == 200
        data = response.json()
        assert "pending" in data
        assert "in_progress" in data

    def test_cancel_task(self):
        """DELETE /tasks/{id} should cancel a task."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        # Create task first
        task_data = {"name": "Task to cancel", "required_capabilities": []}
        create_response = client.post("/tasks", json=task_data)
        task_id = create_response.json()["task_id"]

        response = client.delete(f"/tasks/{task_id}")

        assert response.status_code == 200


# =============================================================================
# TEST: Workflow Endpoints
# =============================================================================

class TestWorkflowEndpoints:
    """Tests for workflow API endpoints."""

    def test_create_workflow(self):
        """POST /workflows should create a workflow definition."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        workflow_data = {
            "name": "test-workflow",
            "description": "Test workflow",
            "steps": [
                {"name": "step1", "agent": "dev-coder", "task": "Do something"}
            ]
        }

        response = client.post("/workflows", json=workflow_data)

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "test-workflow"

    def test_get_workflow(self):
        """GET /workflows/{name} should return workflow definition."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        # Create workflow first
        workflow_data = {
            "name": "get-test-workflow",
            "steps": [{"name": "s1", "agent": "dev-coder", "task": "Task"}]
        }
        client.post("/workflows", json=workflow_data)

        response = client.get("/workflows/get-test-workflow")

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "get-test-workflow"

    def test_get_workflow_not_found(self):
        """GET /workflows/{name} should return 404 for unknown workflow."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.get("/workflows/nonexistent")

        assert response.status_code == 404

    def test_list_workflows(self):
        """GET /workflows should return list of workflows."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.get("/workflows")

        assert response.status_code == 200
        data = response.json()
        assert "workflows" in data

    def test_start_workflow(self):
        """POST /workflows/{name}/start should start execution."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        # Create workflow first
        workflow_data = {
            "name": "start-test-workflow",
            "steps": [{"name": "s1", "agent": "dev-coder", "task": "Task"}]
        }
        client.post("/workflows", json=workflow_data)

        response = client.post("/workflows/start-test-workflow/start")

        assert response.status_code == 200
        data = response.json()
        assert "execution_id" in data

    def test_start_workflow_with_context(self):
        """POST /workflows/{name}/start should accept context."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        # Create workflow first
        workflow_data = {
            "name": "context-test-workflow",
            "steps": [{"name": "s1", "agent": "dev-coder", "task": "Task"}]
        }
        client.post("/workflows", json=workflow_data)

        response = client.post(
            "/workflows/context-test-workflow/start",
            json={"context": {"key": "value"}}
        )

        assert response.status_code == 200

    def test_get_workflow_graph(self):
        """GET /workflows/{name}/graph should return graph structure."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        # Create workflow first
        workflow_data = {
            "name": "graph-test-workflow",
            "steps": [
                {"name": "a", "agent": "dev-coder", "task": "A"},
                {"name": "b", "agent": "dev-coder", "task": "B", "depends_on": ["a"]}
            ]
        }
        client.post("/workflows", json=workflow_data)

        response = client.get("/workflows/graph-test-workflow/graph")

        assert response.status_code == 200
        data = response.json()
        assert "nodes" in data
        assert "edges" in data


# =============================================================================
# TEST: Execution Endpoints
# =============================================================================

class TestExecutionEndpoints:
    """Tests for workflow execution API endpoints."""

    def test_get_execution_status(self):
        """GET /executions/{id} should return execution status."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        # Create and start workflow
        workflow_data = {
            "name": "exec-status-workflow",
            "steps": [{"name": "s1", "agent": "dev-coder", "task": "Task"}]
        }
        client.post("/workflows", json=workflow_data)
        start_response = client.post("/workflows/exec-status-workflow/start")
        exec_id = start_response.json()["execution_id"]

        response = client.get(f"/executions/{exec_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["execution_id"] == exec_id

    def test_get_execution_not_found(self):
        """GET /executions/{id} should return 404 for unknown execution."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.get("/executions/nonexistent")

        assert response.status_code == 404

    def test_list_executions(self):
        """GET /executions should return list of executions."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.get("/executions")

        assert response.status_code == 200
        data = response.json()
        assert "executions" in data

    def test_get_execution_progress(self):
        """GET /executions/{id}/progress should return progress."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        # Create and start workflow
        workflow_data = {
            "name": "exec-progress-workflow",
            "steps": [{"name": "s1", "agent": "dev-coder", "task": "Task"}]
        }
        client.post("/workflows", json=workflow_data)
        start_response = client.post("/workflows/exec-progress-workflow/start")
        exec_id = start_response.json()["execution_id"]

        response = client.get(f"/executions/{exec_id}/progress")

        assert response.status_code == 200
        data = response.json()
        assert "total_steps" in data
        assert "completed_steps" in data

    def test_get_execution_results(self):
        """GET /executions/{id}/results should return step results."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        # Create and start workflow
        workflow_data = {
            "name": "exec-results-workflow",
            "steps": [{"name": "s1", "agent": "dev-coder", "task": "Task"}]
        }
        client.post("/workflows", json=workflow_data)
        start_response = client.post("/workflows/exec-results-workflow/start")
        exec_id = start_response.json()["execution_id"]

        response = client.get(f"/executions/{exec_id}/results")

        assert response.status_code == 200
        data = response.json()
        assert "results" in data

    def test_cancel_execution(self):
        """POST /executions/{id}/cancel should cancel execution."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        # Create and start workflow
        workflow_data = {
            "name": "exec-cancel-workflow",
            "steps": [{"name": "s1", "agent": "dev-coder", "task": "Task"}]
        }
        client.post("/workflows", json=workflow_data)
        start_response = client.post("/workflows/exec-cancel-workflow/start")
        exec_id = start_response.json()["execution_id"]

        response = client.post(f"/executions/{exec_id}/cancel")

        assert response.status_code == 200


# =============================================================================
# TEST: Error Handling
# =============================================================================

class TestErrorHandling:
    """Tests for API error handling."""

    def test_invalid_json(self):
        """Should return 422 for invalid JSON body."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.post(
            "/tasks",
            content="not json",
            headers={"Content-Type": "application/json"}
        )

        assert response.status_code == 422

    def test_missing_required_field(self):
        """Should return 422 for missing required fields."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        # Missing 'name' field
        response = client.post("/tasks", json={"priority": "high"})

        assert response.status_code == 422

    def test_invalid_priority(self):
        """Should return 422 for invalid priority value."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.post("/tasks", json={
            "name": "Test",
            "priority": "invalid"
        })

        assert response.status_code == 422


# =============================================================================
# TEST: Agent CRUD Endpoints (New)
# =============================================================================

class TestAgentCRUDEndpoints:
    """Tests for agent CRUD operations."""

    def test_create_agent(self):
        """POST /agents should create a new agent."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.post("/agents", json={
            "name": "Test Agent",
            "role": "Tester",
            "capabilities": ["testing", "debugging"]
        })

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Agent"
        assert data["role"] == "Tester"
        assert "testing" in data["capabilities"]
        assert "agent_id" in data

    def test_create_agent_with_custom_id(self):
        """POST /agents with custom ID."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.post("/agents", json={
            "agent_id": "custom-agent-123",
            "name": "Custom Agent",
            "role": "Custom Role",
            "capabilities": ["custom"]
        })

        assert response.status_code == 201
        data = response.json()
        assert data["agent_id"] == "custom-agent-123"

    def test_create_agent_duplicate_id(self):
        """POST /agents should reject duplicate agent ID."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        # Use an existing default agent ID
        response = client.post("/agents", json={
            "agent_id": "betty-pm",
            "name": "Duplicate",
            "role": "Test"
        })

        assert response.status_code == 409

    def test_update_agent(self):
        """PUT /agents/{agent_id} should update agent."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        # Update an existing agent
        response = client.put("/agents/betty-pm", json={
            "name": "Betty Updated",
            "capabilities": ["coordination", "planning", "new_capability"]
        })

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Betty Updated"
        assert "new_capability" in data["capabilities"]

    def test_update_agent_not_found(self):
        """PUT /agents/{agent_id} should return 404 for non-existent agent."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.put("/agents/non-existent", json={
            "name": "Updated"
        })

        assert response.status_code == 404

    def test_delete_agent(self):
        """DELETE /agents/{agent_id} should delete agent."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        # First create an agent to delete
        client.post("/agents", json={
            "agent_id": "to-delete",
            "name": "Delete Me",
            "role": "Temporary"
        })

        # Delete it
        response = client.delete("/agents/to-delete")

        assert response.status_code == 200
        assert response.json()["status"] == "deleted"

        # Verify it's gone
        response = client.get("/agents/to-delete")
        assert response.status_code == 404

    def test_delete_agent_not_found(self):
        """DELETE /agents/{agent_id} should return 404 for non-existent agent."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.delete("/agents/non-existent")
        assert response.status_code == 404

    def test_update_agent_status(self):
        """PUT /agents/{agent_id}/status should update agent status."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.put("/agents/betty-pm/status?status=busy")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "busy"

    def test_update_agent_status_invalid(self):
        """PUT /agents/{agent_id}/status should reject invalid status."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.put("/agents/betty-pm/status?status=invalid_status")

        assert response.status_code == 400

    def test_get_agent_metrics(self):
        """GET /agents/{agent_id}/metrics should return agent metrics."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.get("/agents/betty-pm/metrics")

        assert response.status_code == 200
        data = response.json()
        assert "agent_id" in data
        assert "tasks_completed" in data
        assert "success_rate" in data
        assert "avg_duration_ms" in data


# =============================================================================
# TEST: System Endpoints (New)
# =============================================================================

class TestSystemEndpoints:
    """Tests for system configuration and metrics endpoints."""

    def test_get_system_metrics(self):
        """GET /system/metrics should return system metrics."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.get("/system/metrics")

        assert response.status_code == 200
        data = response.json()
        assert "cpu" in data
        assert "memory" in data
        assert "uptime" in data
        assert "agent_metrics" in data

    def test_get_system_settings(self):
        """GET /system/settings should return current settings."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.get("/system/settings")

        assert response.status_code == 200
        data = response.json()
        assert "api_rate_limit" in data
        assert "max_concurrent_executions" in data
        assert "task_timeout" in data
        assert "log_level" in data

    def test_update_system_settings(self):
        """PUT /system/settings should update settings."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.put("/system/settings", json={
            "api_rate_limit": 200,
            "max_concurrent_executions": 20,
            "task_timeout": 600,
            "retry_attempts": 5,
            "log_level": "debug"
        })

        assert response.status_code == 200
        data = response.json()
        assert data["api_rate_limit"] == 200
        assert data["log_level"] == "debug"

    def test_clear_all_data(self):
        """DELETE /system/data should clear all data."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        # Create some data first
        client.post("/tasks", json={"name": "Test Task"})

        # Clear all data
        response = client.delete("/system/data")

        assert response.status_code == 200
        assert response.json()["status"] == "cleared"

    def test_reset_system(self):
        """POST /system/reset should reset system to defaults."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.post("/system/reset")

        assert response.status_code == 200
        assert response.json()["status"] == "reset"


# =============================================================================
# TEST: Metrics Endpoints (New)
# =============================================================================

class TestMetricsEndpoints:
    """Tests for metrics endpoints."""

    def test_get_prometheus_metrics(self):
        """GET /metrics should return Prometheus-format metrics."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.get("/metrics")

        assert response.status_code == 200
        assert "agents_total" in response.text
        assert "task_queue_size" in response.text

    def test_get_metrics_summary(self):
        """GET /metrics/summary should return dashboard summary."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.get("/metrics/summary")

        assert response.status_code == 200
        data = response.json()
        assert "total_agents" in data
        assert "active_agents" in data
        assert "total_tasks" in data
        assert "pending_tasks" in data
        assert "total_workflows" in data


# =============================================================================
# TEST: Execution Retry Endpoint (New)
# =============================================================================

class TestExecutionRetryEndpoint:
    """Tests for execution retry functionality."""

    def test_retry_failed_execution(self):
        """POST /executions/{exec_id}/retry should retry failed execution."""
        from api_server import create_app, get_state
        from fastapi.testclient import TestClient
        from workflow_engine import WorkflowStatus

        app = create_app()
        client = TestClient(app)

        # Create and start a workflow
        client.post("/workflows", json={
            "name": "retry-test",
            "description": "Test workflow",
            "steps": [{"name": "step1", "agent": "dev-coder", "task": "test"}]
        })
        start_response = client.post("/workflows/retry-test/start")
        exec_id = start_response.json()["execution_id"]

        # Mark execution as failed
        state = get_state()
        execution = state._all_executions.get(exec_id)
        if execution:
            execution.status = WorkflowStatus.FAILED

        # Retry
        response = client.post(f"/executions/{exec_id}/retry")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "retrying"
        assert "new_execution_id" in data

    def test_retry_non_failed_execution(self):
        """POST /executions/{exec_id}/retry should fail for running execution."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        # Create and start a workflow
        client.post("/workflows", json={
            "name": "retry-test-2",
            "description": "Test workflow",
            "steps": [{"name": "step1", "agent": "dev-coder", "task": "test"}]
        })
        start_response = client.post("/workflows/retry-test-2/start")
        exec_id = start_response.json()["execution_id"]

        # Try to retry while still running
        response = client.post(f"/executions/{exec_id}/retry")

        assert response.status_code == 400

    def test_retry_not_found(self):
        """POST /executions/{exec_id}/retry should return 404 for non-existent."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.post("/executions/non-existent/retry")

        assert response.status_code == 404


# =============================================================================
# TEST: Auth Endpoints (New)
# =============================================================================

class TestAuthEndpoints:
    """Tests for authentication endpoints."""

    def test_validate_auth(self):
        """GET /auth/validate should validate auth."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.get("/auth/validate")

        assert response.status_code == 200
        data = response.json()
        assert data["valid"] == True

    def test_get_current_user(self):
        """GET /auth/me should return current user info."""
        from api_server import create_app
        from fastapi.testclient import TestClient

        app = create_app()
        client = TestClient(app)

        response = client.get("/auth/me")

        assert response.status_code == 200
        data = response.json()
        assert "key_id" in data
        assert "name" in data
        assert "roles" in data
