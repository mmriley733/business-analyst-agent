"""
SDK Client
Owner: Dev (Coder Agent)

Main client for the Python SDK.
"""

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, AsyncIterator, Callable, Dict, List, Optional, Union
import logging

from .models import (
    Workflow,
    WorkflowBuilder,
    Execution,
    ExecutionStatus,
    Agent,
    AgentConfig,
    Task,
    TaskResult,
)
from .exceptions import (
    AgentSuiteError,
    APIError,
    AuthenticationError,
    AuthorizationError,
    ExecutionError,
    ExecutionNotFoundError,
    ExecutionTimeoutError,
    RateLimitError,
    WorkflowError,
    WorkflowNotFoundError,
)

logger = logging.getLogger(__name__)


class AgentSuiteClient:
    """
    Python SDK client for Agent Suite.

    Usage:
        # Async context manager
        async with AgentSuiteClient(api_key="...") as client:
            workflow = await client.get_workflow("workflow-id")

        # Sync usage
        client = AgentSuiteClient(api_key="...")
        client.connect()
        workflow = client.sync_get_workflow("workflow-id")
        client.close()
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_url: str = "http://localhost:8000",
        timeout: int = 30,
        max_retries: int = 3,
        retry_delay: float = 1.0,
    ):
        self.api_key = api_key
        self.api_url = api_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay

        self._session = None
        self._backend = None

    async def __aenter__(self):
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

    async def connect(self):
        """Initialize connection."""
        try:
            import aiohttp
            self._backend = "aiohttp"
            self._session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=self.timeout),
            )
        except ImportError:
            try:
                import httpx
                self._backend = "httpx"
                self._session = httpx.AsyncClient(timeout=self.timeout)
            except ImportError:
                raise ImportError(
                    "Either aiohttp or httpx required. "
                    "Install with: pip install aiohttp"
                )

    async def close(self):
        """Close connection."""
        if self._session:
            await self._session.close()
            self._session = None

    def _headers(self) -> Dict[str, str]:
        """Get request headers."""
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    async def _request(
        self,
        method: str,
        path: str,
        **kwargs,
    ) -> Any:
        """Make HTTP request with retry logic."""
        url = f"{self.api_url}{path}"
        headers = self._headers()

        last_error = None
        for attempt in range(self.max_retries):
            try:
                if self._backend == "aiohttp":
                    async with self._session.request(
                        method, url, headers=headers, **kwargs
                    ) as response:
                        return await self._handle_response(response)
                else:
                    response = await self._session.request(
                        method, url, headers=headers, **kwargs
                    )
                    return self._handle_response_httpx(response)

            except RateLimitError as e:
                if e.retry_after and attempt < self.max_retries - 1:
                    await asyncio.sleep(e.retry_after)
                    continue
                raise

            except Exception as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(self.retry_delay * (attempt + 1))
                    continue
                raise

        raise last_error

    async def _handle_response(self, response) -> Any:
        """Handle aiohttp response."""
        status = response.status

        if status == 401:
            raise AuthenticationError()
        if status == 403:
            raise AuthorizationError()
        if status == 404:
            raise APIError(404, "Not found")
        if status == 429:
            retry_after = response.headers.get("Retry-After")
            raise RateLimitError(
                retry_after=float(retry_after) if retry_after else None
            )
        if status >= 400:
            try:
                error_data = await response.json()
                message = error_data.get("detail", str(error_data))
            except Exception:
                message = await response.text()
            raise APIError(status, message)

        content_type = response.headers.get("Content-Type", "")
        if "application/json" in content_type:
            return await response.json()
        return await response.text()

    def _handle_response_httpx(self, response) -> Any:
        """Handle httpx response."""
        status = response.status_code

        if status == 401:
            raise AuthenticationError()
        if status == 403:
            raise AuthorizationError()
        if status == 404:
            raise APIError(404, "Not found")
        if status == 429:
            retry_after = response.headers.get("Retry-After")
            raise RateLimitError(
                retry_after=float(retry_after) if retry_after else None
            )
        if status >= 400:
            try:
                error_data = response.json()
                message = error_data.get("detail", str(error_data))
            except Exception:
                message = response.text
            raise APIError(status, message)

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
    ) -> List[Workflow]:
        """List workflows."""
        params = {"limit": limit, "offset": offset}
        if status:
            params["status"] = status

        result = await self._request("GET", "/api/workflows", params=params)
        items = result.get("items", result) if isinstance(result, dict) else result
        return [Workflow.from_dict(w) for w in items]

    async def get_workflow(self, workflow_id: str) -> Workflow:
        """Get workflow by ID."""
        try:
            result = await self._request("GET", f"/api/workflows/{workflow_id}")
            return Workflow.from_dict(result)
        except APIError as e:
            if e.status_code == 404:
                raise WorkflowNotFoundError(workflow_id)
            raise

    async def create_workflow(
        self,
        workflow: Union[Workflow, Dict[str, Any]],
    ) -> Workflow:
        """Create a new workflow."""
        data = workflow.to_dict() if isinstance(workflow, Workflow) else workflow
        result = await self._request("POST", "/api/workflows", json=data)
        return Workflow.from_dict(result)

    async def update_workflow(
        self,
        workflow_id: str,
        updates: Dict[str, Any],
    ) -> Workflow:
        """Update a workflow."""
        result = await self._request(
            "PATCH",
            f"/api/workflows/{workflow_id}",
            json=updates,
        )
        return Workflow.from_dict(result)

    async def delete_workflow(self, workflow_id: str) -> None:
        """Delete a workflow."""
        await self._request("DELETE", f"/api/workflows/{workflow_id}")

    def workflow(self, name: str) -> WorkflowBuilder:
        """Start building a new workflow."""
        return WorkflowBuilder(name)

    # Execution methods

    async def run_workflow(
        self,
        workflow_id: str,
        inputs: Optional[Dict[str, Any]] = None,
        wait: bool = False,
        timeout: int = 300,
    ) -> Execution:
        """
        Run a workflow.

        Args:
            workflow_id: Workflow ID
            inputs: Input parameters
            wait: Wait for completion
            timeout: Wait timeout in seconds

        Returns:
            Execution object
        """
        result = await self._request(
            "POST",
            f"/api/workflows/{workflow_id}/run",
            json={"inputs": inputs or {}},
        )
        execution = Execution.from_dict(result)

        if wait:
            execution = await self.wait_for_execution(execution.id, timeout)

        return execution

    async def get_execution(self, execution_id: str) -> Execution:
        """Get execution by ID."""
        try:
            result = await self._request("GET", f"/api/executions/{execution_id}")
            return Execution.from_dict(result)
        except APIError as e:
            if e.status_code == 404:
                raise ExecutionNotFoundError(execution_id)
            raise

    async def list_executions(
        self,
        workflow_id: Optional[str] = None,
        status: Optional[ExecutionStatus] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> List[Execution]:
        """List executions."""
        params = {"limit": limit, "offset": offset}
        if workflow_id:
            params["workflow_id"] = workflow_id
        if status:
            params["status"] = status.value

        result = await self._request("GET", "/api/executions", params=params)
        items = result.get("items", result) if isinstance(result, dict) else result
        return [Execution.from_dict(e) for e in items]

    async def cancel_execution(self, execution_id: str) -> Execution:
        """Cancel an execution."""
        await self._request("POST", f"/api/executions/{execution_id}/cancel")
        return await self.get_execution(execution_id)

    async def wait_for_execution(
        self,
        execution_id: str,
        timeout: int = 300,
        poll_interval: float = 2.0,
        on_status_change: Optional[Callable[[Execution], None]] = None,
    ) -> Execution:
        """Wait for execution to complete."""
        start_time = asyncio.get_event_loop().time()
        last_status = None

        while True:
            execution = await self.get_execution(execution_id)

            if on_status_change and execution.status != last_status:
                on_status_change(execution)
                last_status = execution.status

            if execution.is_complete:
                return execution

            elapsed = asyncio.get_event_loop().time() - start_time
            if elapsed >= timeout:
                raise ExecutionTimeoutError(execution_id, timeout)

            await asyncio.sleep(poll_interval)

    async def get_execution_logs(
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

    @asynccontextmanager
    async def stream_execution_logs(
        self,
        execution_id: str,
    ) -> AsyncIterator[str]:
        """Stream execution logs."""
        url = f"{self.api_url}/api/executions/{execution_id}/logs/stream"
        headers = self._headers()

        if self._backend == "aiohttp":
            async with self._session.get(url, headers=headers) as response:
                async def generator():
                    async for line in response.content:
                        if line:
                            yield line.decode().strip()
                yield generator()
        else:
            async with self._session.stream("GET", url, headers=headers) as response:
                async def generator():
                    async for line in response.aiter_lines():
                        if line:
                            yield line
                yield generator()

    # Agent methods

    async def list_agents(
        self,
        agent_type: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Agent]:
        """List agents."""
        params = {}
        if agent_type:
            params["type"] = agent_type
        if status:
            params["status"] = status

        result = await self._request("GET", "/api/agents", params=params)
        items = result.get("items", result) if isinstance(result, dict) else result
        return [Agent.from_dict(a) for a in items]

    async def get_agent(self, agent_id: str) -> Agent:
        """Get agent by ID."""
        result = await self._request("GET", f"/api/agents/{agent_id}")
        return Agent.from_dict(result)

    async def create_agent(
        self,
        name: str,
        agent_type: str,
        config: Optional[AgentConfig] = None,
    ) -> Agent:
        """Create a new agent."""
        data = {
            "name": name,
            "type": agent_type,
            "config": (config or AgentConfig()).to_dict(),
        }
        result = await self._request("POST", "/api/agents", json=data)
        return Agent.from_dict(result)

    async def submit_task(
        self,
        agent_id: str,
        task_type: str,
        input_data: Dict[str, Any],
        priority: int = 0,
    ) -> Task:
        """Submit a task to an agent."""
        data = {
            "type": task_type,
            "input": input_data,
            "priority": priority,
        }
        result = await self._request(
            "POST",
            f"/api/agents/{agent_id}/tasks",
            json=data,
        )
        return Task(**result)

    # Health check

    async def health_check(self) -> Dict[str, Any]:
        """Check API health."""
        return await self._request("GET", "/health")

    # Sync wrappers

    def sync_connect(self):
        """Sync connect."""
        asyncio.run(self.connect())

    def sync_close(self):
        """Sync close."""
        asyncio.run(self.close())

    def sync_get_workflow(self, workflow_id: str) -> Workflow:
        """Sync get workflow."""
        return asyncio.run(self.get_workflow(workflow_id))

    def sync_run_workflow(
        self,
        workflow_id: str,
        inputs: Optional[Dict[str, Any]] = None,
        wait: bool = False,
        timeout: int = 300,
    ) -> Execution:
        """Sync run workflow."""
        return asyncio.run(
            self.run_workflow(workflow_id, inputs, wait, timeout)
        )
