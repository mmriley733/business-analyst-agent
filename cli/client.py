"""
CLI API Client
Owner: Dev (Coder Agent)

HTTP client for CLI to communicate with API.
"""

import asyncio
from datetime import datetime
from typing import Any, AsyncIterator, Dict, List, Optional
import json
import logging

from .config import CLIConfig

logger = logging.getLogger(__name__)


class APIError(Exception):
    """API error."""

    def __init__(self, status_code: int, message: str, details: Any = None):
        self.status_code = status_code
        self.message = message
        self.details = details
        super().__init__(f"API Error {status_code}: {message}")


class APIClient:
    """
    HTTP client for Agent Suite API.

    Supports both aiohttp and httpx backends.
    """

    def __init__(self, config: CLIConfig):
        self.config = config
        self.base_url = config.api_url.rstrip("/")
        self._session = None
        self._backend = None

    async def __aenter__(self):
        await self._init_session()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self._close_session()

    async def _init_session(self):
        """Initialize HTTP session."""
        # Try aiohttp first, then httpx
        try:
            import aiohttp
            self._backend = "aiohttp"
            self._session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=self.config.timeout),
            )
        except ImportError:
            try:
                import httpx
                self._backend = "httpx"
                self._session = httpx.AsyncClient(
                    timeout=self.config.timeout,
                    verify=self.config.verify_ssl,
                )
            except ImportError:
                raise ImportError(
                    "Either aiohttp or httpx is required. "
                    "Install with: pip install aiohttp"
                )

    async def _close_session(self):
        """Close HTTP session."""
        if self._session:
            await self._session.close()
            self._session = None

    def _get_headers(self) -> Dict[str, str]:
        """Get request headers."""
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if self.config.api_key:
            headers["Authorization"] = f"Bearer {self.config.api_key}"
        return headers

    async def _request(
        self,
        method: str,
        path: str,
        **kwargs,
    ) -> Any:
        """Make HTTP request."""
        url = f"{self.base_url}{path}"
        headers = self._get_headers()

        logger.debug(f"{method} {url}")

        if self._backend == "aiohttp":
            async with self._session.request(
                method,
                url,
                headers=headers,
                **kwargs,
            ) as response:
                return await self._handle_response(response)
        else:
            response = await self._session.request(
                method,
                url,
                headers=headers,
                **kwargs,
            )
            return await self._handle_response_httpx(response)

    async def _handle_response(self, response) -> Any:
        """Handle aiohttp response."""
        content_type = response.headers.get("Content-Type", "")

        if response.status >= 400:
            try:
                error_data = await response.json()
            except Exception:
                error_data = await response.text()

            raise APIError(
                status_code=response.status,
                message=error_data.get("detail", str(error_data))
                if isinstance(error_data, dict)
                else str(error_data),
                details=error_data,
            )

        if "application/json" in content_type:
            return await response.json()
        return await response.text()

    async def _handle_response_httpx(self, response) -> Any:
        """Handle httpx response."""
        if response.status_code >= 400:
            try:
                error_data = response.json()
            except Exception:
                error_data = response.text

            raise APIError(
                status_code=response.status_code,
                message=error_data.get("detail", str(error_data))
                if isinstance(error_data, dict)
                else str(error_data),
                details=error_data,
            )

        content_type = response.headers.get("content-type", "")
        if "application/json" in content_type:
            return response.json()
        return response.text

    # Workflow methods

    async def list_workflows(
        self,
        status: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        """List workflows."""
        params = {"limit": limit, "offset": offset}
        if status:
            params["status"] = status

        result = await self._request("GET", "/api/workflows", params=params)
        return result.get("items", result) if isinstance(result, dict) else result

    async def get_workflow(self, workflow_id: str) -> Dict[str, Any]:
        """Get workflow by ID."""
        return await self._request("GET", f"/api/workflows/{workflow_id}")

    async def create_workflow(self, definition: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new workflow."""
        return await self._request("POST", "/api/workflows", json=definition)

    async def update_workflow(
        self,
        workflow_id: str,
        updates: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Update a workflow."""
        return await self._request(
            "PATCH",
            f"/api/workflows/{workflow_id}",
            json=updates,
        )

    async def delete_workflow(self, workflow_id: str) -> None:
        """Delete a workflow."""
        await self._request("DELETE", f"/api/workflows/{workflow_id}")

    async def run_workflow(
        self,
        workflow_id: str,
        inputs: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Run a workflow."""
        return await self._request(
            "POST",
            f"/api/workflows/{workflow_id}/run",
            json={"inputs": inputs or {}},
        )

    # Execution methods

    async def list_executions(
        self,
        workflow_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        """List executions."""
        params = {"limit": limit, "offset": offset}
        if workflow_id:
            params["workflow_id"] = workflow_id
        if status:
            params["status"] = status

        result = await self._request("GET", "/api/executions", params=params)
        return result.get("items", result) if isinstance(result, dict) else result

    async def get_execution(self, execution_id: str) -> Dict[str, Any]:
        """Get execution by ID."""
        return await self._request("GET", f"/api/executions/{execution_id}")

    async def cancel_execution(self, execution_id: str) -> None:
        """Cancel an execution."""
        await self._request("POST", f"/api/executions/{execution_id}/cancel")

    async def wait_for_execution(
        self,
        execution_id: str,
        timeout: int = 300,
        poll_interval: float = 2.0,
    ) -> Dict[str, Any]:
        """Wait for execution to complete."""
        start_time = asyncio.get_event_loop().time()

        while True:
            execution = await self.get_execution(execution_id)
            status = execution.get("status")

            if status in ("completed", "failed", "cancelled"):
                return execution

            elapsed = asyncio.get_event_loop().time() - start_time
            if elapsed >= timeout:
                raise TimeoutError(
                    f"Execution {execution_id} did not complete within {timeout}s"
                )

            await asyncio.sleep(poll_interval)

    async def get_logs(
        self,
        execution_id: str,
        tail: int = 100,
    ) -> List[str]:
        """Get execution logs."""
        result = await self._request(
            "GET",
            f"/api/executions/{execution_id}/logs",
            params={"tail": tail},
        )
        return result.get("logs", []) if isinstance(result, dict) else result

    async def stream_logs(
        self,
        execution_id: str,
    ) -> AsyncIterator[str]:
        """Stream execution logs."""
        url = f"{self.base_url}/api/executions/{execution_id}/logs/stream"
        headers = self._get_headers()

        if self._backend == "aiohttp":
            async with self._session.get(url, headers=headers) as response:
                async for line in response.content:
                    if line:
                        yield line.decode().strip()
        else:
            async with self._session.stream("GET", url, headers=headers) as response:
                async for line in response.aiter_lines():
                    if line:
                        yield line

    # Agent methods

    async def list_agents(
        self,
        agent_type: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """List agents."""
        params = {}
        if agent_type:
            params["type"] = agent_type
        if status:
            params["status"] = status

        result = await self._request("GET", "/api/agents", params=params)
        return result.get("items", result) if isinstance(result, dict) else result

    async def get_agent_status(self, agent_id: str) -> Dict[str, Any]:
        """Get agent status."""
        return await self._request("GET", f"/api/agents/{agent_id}/status")

    # Health check

    async def health_check(self) -> Dict[str, Any]:
        """Check API health."""
        return await self._request("GET", "/health")
