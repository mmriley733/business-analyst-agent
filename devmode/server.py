"""
Development Server
Owner: Dev (Coder Agent)

Local development server for testing workflows.
"""

import asyncio
import json
import logging
import os
import signal
from pathlib import Path
from typing import Any, Dict, List, Optional
import sys

logger = logging.getLogger(__name__)


class DevServer:
    """
    Local development server.

    Features:
    - Hot reloading on file changes
    - Mock LLM responses
    - In-memory storage
    - Debug logging
    - Interactive console
    """

    def __init__(
        self,
        port: int = 8000,
        host: str = "127.0.0.1",
        workflow_dir: str = "./workflows",
        enable_reload: bool = True,
        mock_llm: bool = True,
        debug: bool = True,
    ):
        self.port = port
        self.host = host
        self.workflow_dir = Path(workflow_dir)
        self.enable_reload = enable_reload
        self.mock_llm = mock_llm
        self.debug = debug

        self._app = None
        self._server = None
        self._watcher = None
        self._shutdown_event = asyncio.Event()

    async def start(self):
        """Start the development server."""
        logger.info(f"Starting development server on {self.host}:{self.port}")

        # Create FastAPI app
        self._app = self._create_app()

        # Setup file watcher
        if self.enable_reload:
            from .watcher import FileWatcher
            self._watcher = FileWatcher(
                paths=[str(self.workflow_dir)],
                callback=self._on_file_change,
            )
            await self._watcher.start()

        # Setup signal handlers
        loop = asyncio.get_event_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, self._handle_shutdown)

        # Start server
        try:
            import uvicorn
            config = uvicorn.Config(
                self._app,
                host=self.host,
                port=self.port,
                log_level="debug" if self.debug else "info",
                reload=False,  # We handle our own reloading
            )
            self._server = uvicorn.Server(config)
            await self._server.serve()
        except ImportError:
            # Fallback to basic server
            await self._run_basic_server()

    async def _run_basic_server(self):
        """Run a basic HTTP server without uvicorn."""
        from http.server import HTTPServer, BaseHTTPRequestHandler
        import threading

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"status": "ok"}).encode())

        server = HTTPServer((self.host, self.port), Handler)
        logger.info(f"Basic server running on http://{self.host}:{self.port}")

        # Run in thread
        thread = threading.Thread(target=server.serve_forever)
        thread.start()

        await self._shutdown_event.wait()
        server.shutdown()

    def _create_app(self):
        """Create FastAPI application."""
        try:
            from fastapi import FastAPI, HTTPException
            from fastapi.middleware.cors import CORSMiddleware
        except ImportError:
            logger.warning("FastAPI not installed, using mock app")
            return None

        app = FastAPI(
            title="Agent Suite Dev Server",
            description="Local development server for workflow testing",
            version="0.1.0",
        )

        # Enable CORS for local development
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

        # In-memory storage
        workflows: Dict[str, Any] = {}
        executions: Dict[str, Any] = {}

        @app.get("/health")
        async def health():
            return {"status": "healthy", "mode": "development"}

        @app.get("/api/workflows")
        async def list_workflows():
            return {"items": list(workflows.values())}

        @app.get("/api/workflows/{workflow_id}")
        async def get_workflow(workflow_id: str):
            if workflow_id not in workflows:
                raise HTTPException(status_code=404, detail="Workflow not found")
            return workflows[workflow_id]

        @app.post("/api/workflows")
        async def create_workflow(workflow: Dict[str, Any]):
            import uuid
            workflow_id = str(uuid.uuid4())
            workflow["id"] = workflow_id
            workflows[workflow_id] = workflow
            return workflow

        @app.post("/api/workflows/{workflow_id}/run")
        async def run_workflow(workflow_id: str, request: Dict[str, Any]):
            if workflow_id not in workflows:
                raise HTTPException(status_code=404, detail="Workflow not found")

            import uuid
            execution_id = str(uuid.uuid4())
            execution = {
                "id": execution_id,
                "workflow_id": workflow_id,
                "status": "running",
                "inputs": request.get("inputs", {}),
                "outputs": {},
            }
            executions[execution_id] = execution

            # Run workflow asynchronously
            asyncio.create_task(
                self._execute_workflow(workflow_id, execution_id)
            )

            return execution

        @app.get("/api/executions/{execution_id}")
        async def get_execution(execution_id: str):
            if execution_id not in executions:
                raise HTTPException(status_code=404, detail="Execution not found")
            return executions[execution_id]

        # Store references
        app.state.workflows = workflows
        app.state.executions = executions

        return app

    async def _execute_workflow(self, workflow_id: str, execution_id: str):
        """Execute a workflow."""
        from .runner import LocalRunner

        workflows = self._app.state.workflows
        executions = self._app.state.executions

        workflow = workflows.get(workflow_id)
        execution = executions.get(execution_id)

        if not workflow or not execution:
            return

        try:
            runner = LocalRunner(mock_llm=self.mock_llm)
            result = await runner.run(workflow, execution["inputs"])

            execution["status"] = "completed"
            execution["outputs"] = result

        except Exception as e:
            logger.error(f"Workflow execution failed: {e}")
            execution["status"] = "failed"
            execution["error"] = str(e)

    async def _on_file_change(self, path: str, event_type: str):
        """Handle file change events."""
        logger.info(f"File changed: {path} ({event_type})")

        # Reload workflows
        if path.endswith((".yaml", ".yml", ".json")):
            await self._reload_workflows()

    async def _reload_workflows(self):
        """Reload workflows from disk."""
        logger.info("Reloading workflows...")

        if not self._app:
            return

        workflows = self._app.state.workflows
        workflows.clear()

        # Load workflows from directory
        for file_path in self.workflow_dir.glob("**/*.yaml"):
            try:
                import yaml
                with open(file_path) as f:
                    workflow = yaml.safe_load(f)
                    if workflow:
                        workflow["id"] = file_path.stem
                        workflows[workflow["id"]] = workflow
                        logger.info(f"Loaded workflow: {workflow['id']}")
            except Exception as e:
                logger.error(f"Error loading {file_path}: {e}")

        for file_path in self.workflow_dir.glob("**/*.json"):
            try:
                with open(file_path) as f:
                    workflow = json.load(f)
                    if workflow:
                        workflow["id"] = file_path.stem
                        workflows[workflow["id"]] = workflow
                        logger.info(f"Loaded workflow: {workflow['id']}")
            except Exception as e:
                logger.error(f"Error loading {file_path}: {e}")

    def _handle_shutdown(self):
        """Handle shutdown signal."""
        logger.info("Shutting down...")
        self._shutdown_event.set()

    async def stop(self):
        """Stop the development server."""
        if self._watcher:
            await self._watcher.stop()

        if self._server:
            self._server.should_exit = True

        self._shutdown_event.set()


async def run_dev_server(
    port: int = 8000,
    host: str = "127.0.0.1",
    workflow_dir: str = "./workflows",
    **kwargs,
):
    """
    Run the development server.

    Args:
        port: Server port
        host: Server host
        workflow_dir: Directory containing workflow definitions
    """
    server = DevServer(
        port=port,
        host=host,
        workflow_dir=workflow_dir,
        **kwargs,
    )
    await server.start()


def main():
    """CLI entry point for dev server."""
    import argparse

    parser = argparse.ArgumentParser(description="Agent Suite Development Server")
    parser.add_argument("--port", "-p", type=int, default=8000)
    parser.add_argument("--host", "-H", default="127.0.0.1")
    parser.add_argument("--workflow-dir", "-w", default="./workflows")
    parser.add_argument("--no-reload", action="store_true")
    parser.add_argument("--no-mock", action="store_true")
    parser.add_argument("--debug", "-d", action="store_true")

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.debug else logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    asyncio.run(run_dev_server(
        port=args.port,
        host=args.host,
        workflow_dir=args.workflow_dir,
        enable_reload=not args.no_reload,
        mock_llm=not args.no_mock,
        debug=args.debug,
    ))


if __name__ == "__main__":
    main()
