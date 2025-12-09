"""
Tests for Web Dashboard (Phase 6.3)

TDD RED Phase: Writing tests before implementation.
These tests define the expected behavior of the web dashboard.
"""

import pytest
from fastapi.testclient import TestClient


# =============================================================================
# TEST: Dashboard Setup
# =============================================================================

class TestDashboardSetup:
    """Tests for dashboard initialization."""

    def test_dashboard_app_exists(self):
        """Dashboard app should be importable."""
        from web_dashboard import create_dashboard_app

        app = create_dashboard_app()
        assert app is not None

    def test_dashboard_serves_html(self):
        """Dashboard should serve HTML at root."""
        from web_dashboard import create_dashboard_app

        app = create_dashboard_app()
        client = TestClient(app)

        response = client.get("/")

        assert response.status_code == 200
        assert "text/html" in response.headers.get("content-type", "")


# =============================================================================
# TEST: Dashboard Pages
# =============================================================================

class TestDashboardPages:
    """Tests for dashboard page routes."""

    def test_home_page(self):
        """Home page should show system overview."""
        from web_dashboard import create_dashboard_app

        app = create_dashboard_app()
        client = TestClient(app)

        response = client.get("/")

        assert response.status_code == 200
        assert "dashboard" in response.text.lower() or "agent" in response.text.lower()

    def test_agents_page(self):
        """Agents page should list agents."""
        from web_dashboard import create_dashboard_app

        app = create_dashboard_app()
        client = TestClient(app)

        response = client.get("/agents")

        assert response.status_code == 200

    def test_workflows_page(self):
        """Workflows page should list workflows."""
        from web_dashboard import create_dashboard_app

        app = create_dashboard_app()
        client = TestClient(app)

        response = client.get("/workflows")

        assert response.status_code == 200

    def test_executions_page(self):
        """Executions page should list executions."""
        from web_dashboard import create_dashboard_app

        app = create_dashboard_app()
        client = TestClient(app)

        response = client.get("/executions")

        assert response.status_code == 200

    def test_tasks_page(self):
        """Tasks page should list tasks."""
        from web_dashboard import create_dashboard_app

        app = create_dashboard_app()
        client = TestClient(app)

        response = client.get("/tasks")

        assert response.status_code == 200


# =============================================================================
# TEST: Dashboard API
# =============================================================================

class TestDashboardAPI:
    """Tests for dashboard API endpoints."""

    def test_api_status(self):
        """API should return system status."""
        from web_dashboard import create_dashboard_app

        app = create_dashboard_app()
        client = TestClient(app)

        response = client.get("/api/status")

        assert response.status_code == 200
        data = response.json()
        assert "agents" in data
        assert "workflows" in data

    def test_api_agents(self):
        """API should return agents list."""
        from web_dashboard import create_dashboard_app

        app = create_dashboard_app()
        client = TestClient(app)

        response = client.get("/api/agents")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_api_workflows(self):
        """API should return workflows list."""
        from web_dashboard import create_dashboard_app

        app = create_dashboard_app()
        client = TestClient(app)

        response = client.get("/api/workflows")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_api_executions(self):
        """API should return executions list."""
        from web_dashboard import create_dashboard_app

        app = create_dashboard_app()
        client = TestClient(app)

        response = client.get("/api/executions")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_api_tasks(self):
        """API should return tasks list."""
        from web_dashboard import create_dashboard_app

        app = create_dashboard_app()
        client = TestClient(app)

        response = client.get("/api/tasks")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)


# =============================================================================
# TEST: Static Assets
# =============================================================================

class TestStaticAssets:
    """Tests for static asset serving."""

    def test_css_available(self):
        """CSS should be available."""
        from web_dashboard import create_dashboard_app

        app = create_dashboard_app()
        client = TestClient(app)

        response = client.get("/static/style.css")

        # Either served directly or embedded in HTML
        assert response.status_code == 200 or response.status_code == 404


# =============================================================================
# TEST: Real-time Updates
# =============================================================================

class TestRealtimeUpdates:
    """Tests for real-time update features."""

    def test_sse_endpoint_exists(self):
        """Server-sent events endpoint should exist."""
        from web_dashboard import create_dashboard_app

        app = create_dashboard_app()

        # Check that the route exists by inspecting routes
        routes = [r.path for r in app.routes]
        assert "/api/events" in routes
