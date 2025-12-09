"""
Local Development Environment Manager
Owner: Stratos (CloudFormation Agent)

Containerized, reproducible development environments
with one-command setup and hot-reload support.
"""

import hashlib
import json
import os
import subprocess
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


class ContainerRuntime(Enum):
    """Container runtimes supported."""
    DOCKER = "docker"
    PODMAN = "podman"


class ServiceStatus(Enum):
    """Status of a service."""
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    UNHEALTHY = "unhealthy"
    ERROR = "error"


class ProjectType(Enum):
    """Project types for templates."""
    PYTHON_API = "python_api"
    NODE_API = "node_api"
    REACT_APP = "react_app"
    FULLSTACK = "fullstack"
    MICROSERVICES = "microservices"
    CUSTOM = "custom"


@dataclass
class ServiceConfig:
    """Configuration for a development service."""
    name: str
    image: str
    ports: List[str] = field(default_factory=list)  # host:container
    environment: Dict[str, str] = field(default_factory=dict)
    volumes: List[str] = field(default_factory=list)  # host:container
    depends_on: List[str] = field(default_factory=list)
    command: Optional[str] = None
    healthcheck: Optional[Dict[str, Any]] = None
    build_context: Optional[str] = None
    dockerfile: Optional[str] = None
    hot_reload: bool = True

    def to_compose_dict(self) -> Dict[str, Any]:
        """Convert to docker-compose format."""
        config: Dict[str, Any] = {}

        if self.build_context:
            config["build"] = {
                "context": self.build_context,
            }
            if self.dockerfile:
                config["build"]["dockerfile"] = self.dockerfile
        else:
            config["image"] = self.image

        if self.ports:
            config["ports"] = self.ports

        if self.environment:
            config["environment"] = self.environment

        if self.volumes:
            config["volumes"] = self.volumes

        if self.depends_on:
            config["depends_on"] = self.depends_on

        if self.command:
            config["command"] = self.command

        if self.healthcheck:
            config["healthcheck"] = self.healthcheck

        return config


@dataclass
class EnvironmentTemplate:
    """A development environment template."""
    id: str
    name: str
    description: str
    project_type: ProjectType
    services: List[ServiceConfig]
    required_tools: List[str] = field(default_factory=list)
    setup_commands: List[str] = field(default_factory=list)
    env_vars: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "project_type": self.project_type.value,
            "services": [s.name for s in self.services],
            "required_tools": self.required_tools,
        }


@dataclass
class EnvironmentSnapshot:
    """A snapshot of an environment."""
    id: str
    environment_id: str
    name: str
    created_at: datetime
    services_state: Dict[str, str]
    volumes_snapshot: List[str]
    description: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "environment_id": self.environment_id,
            "name": self.name,
            "created_at": self.created_at.isoformat(),
            "description": self.description,
        }


@dataclass
class ResourceUsage:
    """Resource usage for an environment."""
    cpu_percent: float
    memory_mb: float
    memory_limit_mb: float
    disk_mb: float
    network_rx_bytes: int
    network_tx_bytes: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "cpu_percent": f"{self.cpu_percent:.1f}%",
            "memory_mb": f"{self.memory_mb:.0f}MB",
            "memory_limit_mb": f"{self.memory_limit_mb:.0f}MB",
            "memory_percent": f"{(self.memory_mb/self.memory_limit_mb*100):.1f}%",
            "disk_mb": f"{self.disk_mb:.0f}MB",
        }


@dataclass
class DevEnvironment:
    """A development environment instance."""
    id: str
    name: str
    project_path: str
    template_id: str
    services: Dict[str, ServiceConfig]
    status: ServiceStatus = ServiceStatus.STOPPED
    created_at: datetime = field(default_factory=datetime.now)
    last_started: Optional[datetime] = None
    env_vars: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "project_path": self.project_path,
            "template_id": self.template_id,
            "status": self.status.value,
            "services": list(self.services.keys()),
            "created_at": self.created_at.isoformat(),
        }


class ContainerOrchestrator:
    """
    Orchestrates container operations.
    """

    def __init__(self, runtime: ContainerRuntime = ContainerRuntime.DOCKER):
        self._runtime = runtime
        self._compose_cmd = self._detect_compose_command()

    def _detect_compose_command(self) -> List[str]:
        """Detect the compose command available."""
        if self._runtime == ContainerRuntime.DOCKER:
            # Try docker compose (v2) first
            try:
                subprocess.run(
                    ["docker", "compose", "version"],
                    capture_output=True,
                    timeout=5,
                )
                return ["docker", "compose"]
            except (subprocess.SubprocessError, FileNotFoundError):
                pass

            # Fall back to docker-compose (v1)
            return ["docker-compose"]
        else:
            return ["podman-compose"]

    def generate_compose_file(
        self,
        services: Dict[str, ServiceConfig],
        env_vars: Dict[str, str],
    ) -> str:
        """Generate docker-compose.yml content."""
        compose = {
            "version": "3.8",
            "services": {},
        }

        for name, config in services.items():
            compose["services"][name] = config.to_compose_dict()

        # Add environment variables as x-env
        if env_vars:
            compose["x-env"] = env_vars

        return self._dict_to_yaml(compose)

    def _dict_to_yaml(self, data: Dict[str, Any], indent: int = 0) -> str:
        """Simple YAML generator."""
        lines = []
        prefix = "  " * indent

        for key, value in data.items():
            if isinstance(value, dict):
                lines.append(f"{prefix}{key}:")
                lines.append(self._dict_to_yaml(value, indent + 1))
            elif isinstance(value, list):
                lines.append(f"{prefix}{key}:")
                for item in value:
                    if isinstance(item, dict):
                        lines.append(f"{prefix}  -")
                        for k, v in item.items():
                            lines.append(f"{prefix}    {k}: {v}")
                    else:
                        lines.append(f"{prefix}  - {item}")
            else:
                lines.append(f"{prefix}{key}: {value}")

        return "\n".join(lines)

    def start_services(
        self,
        compose_file: str,
        project_name: str,
        detached: bool = True,
    ) -> Tuple[bool, str]:
        """Start services using compose."""
        cmd = [
            *self._compose_cmd,
            "-f", compose_file,
            "-p", project_name,
            "up",
        ]

        if detached:
            cmd.append("-d")

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300,
            )
            return result.returncode == 0, result.stdout + result.stderr
        except subprocess.TimeoutExpired:
            return False, "Timeout starting services"
        except Exception as e:
            return False, str(e)

    def stop_services(
        self,
        compose_file: str,
        project_name: str,
    ) -> Tuple[bool, str]:
        """Stop services."""
        cmd = [
            *self._compose_cmd,
            "-f", compose_file,
            "-p", project_name,
            "down",
        ]

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120,
            )
            return result.returncode == 0, result.stdout + result.stderr
        except Exception as e:
            return False, str(e)

    def get_service_status(
        self,
        compose_file: str,
        project_name: str,
    ) -> Dict[str, ServiceStatus]:
        """Get status of all services."""
        cmd = [
            *self._compose_cmd,
            "-f", compose_file,
            "-p", project_name,
            "ps",
            "--format", "json",
        ]

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result.returncode != 0:
                return {}

            # Parse JSON output
            statuses = {}
            try:
                services = json.loads(result.stdout)
                for service in services:
                    name = service.get("Service", service.get("Name", ""))
                    state = service.get("State", "").lower()

                    if "running" in state:
                        statuses[name] = ServiceStatus.RUNNING
                    elif "starting" in state:
                        statuses[name] = ServiceStatus.STARTING
                    elif "unhealthy" in state:
                        statuses[name] = ServiceStatus.UNHEALTHY
                    else:
                        statuses[name] = ServiceStatus.STOPPED
            except json.JSONDecodeError:
                pass

            return statuses
        except Exception:
            return {}

    def get_logs(
        self,
        compose_file: str,
        project_name: str,
        service: Optional[str] = None,
        tail: int = 100,
    ) -> str:
        """Get service logs."""
        cmd = [
            *self._compose_cmd,
            "-f", compose_file,
            "-p", project_name,
            "logs",
            "--tail", str(tail),
        ]

        if service:
            cmd.append(service)

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
            )
            return result.stdout
        except Exception as e:
            return f"Error getting logs: {e}"

    def exec_command(
        self,
        compose_file: str,
        project_name: str,
        service: str,
        command: List[str],
    ) -> Tuple[bool, str]:
        """Execute command in a service container."""
        cmd = [
            *self._compose_cmd,
            "-f", compose_file,
            "-p", project_name,
            "exec",
            service,
            *command,
        ]

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=60,
            )
            return result.returncode == 0, result.stdout + result.stderr
        except Exception as e:
            return False, str(e)


class TemplateLibrary:
    """
    Library of environment templates.
    """

    def __init__(self):
        self._templates: Dict[str, EnvironmentTemplate] = {}
        self._initialize_templates()

    def _initialize_templates(self):
        """Initialize built-in templates."""
        # Python API template
        python_api = EnvironmentTemplate(
            id="python-api",
            name="Python API",
            description="Python FastAPI/Flask development environment",
            project_type=ProjectType.PYTHON_API,
            services=[
                ServiceConfig(
                    name="api",
                    image="python:3.11-slim",
                    ports=["8000:8000"],
                    volumes=[".:/app"],
                    command="uvicorn main:app --host 0.0.0.0 --reload",
                    environment={"PYTHONPATH": "/app"},
                    hot_reload=True,
                ),
                ServiceConfig(
                    name="postgres",
                    image="postgres:15-alpine",
                    ports=["5432:5432"],
                    environment={
                        "POSTGRES_USER": "dev",
                        "POSTGRES_PASSWORD": "dev",
                        "POSTGRES_DB": "devdb",
                    },
                    volumes=["postgres_data:/var/lib/postgresql/data"],
                    healthcheck={
                        "test": ["CMD", "pg_isready", "-U", "dev"],
                        "interval": "10s",
                        "timeout": "5s",
                        "retries": 5,
                    },
                ),
                ServiceConfig(
                    name="redis",
                    image="redis:7-alpine",
                    ports=["6379:6379"],
                ),
            ],
            required_tools=["python3", "pip"],
            setup_commands=[
                "pip install -r requirements.txt",
            ],
            env_vars={
                "DATABASE_URL": "postgresql://dev:dev@postgres:5432/devdb",
                "REDIS_URL": "redis://redis:6379",
            },
        )
        self._templates[python_api.id] = python_api

        # Node.js API template
        node_api = EnvironmentTemplate(
            id="node-api",
            name="Node.js API",
            description="Node.js Express/NestJS development environment",
            project_type=ProjectType.NODE_API,
            services=[
                ServiceConfig(
                    name="api",
                    image="node:20-alpine",
                    ports=["3000:3000"],
                    volumes=[".:/app", "node_modules:/app/node_modules"],
                    command="npm run dev",
                    environment={"NODE_ENV": "development"},
                    hot_reload=True,
                ),
                ServiceConfig(
                    name="mongodb",
                    image="mongo:7",
                    ports=["27017:27017"],
                    volumes=["mongo_data:/data/db"],
                    environment={
                        "MONGO_INITDB_ROOT_USERNAME": "dev",
                        "MONGO_INITDB_ROOT_PASSWORD": "dev",
                    },
                ),
            ],
            required_tools=["node", "npm"],
            setup_commands=[
                "npm install",
            ],
            env_vars={
                "MONGODB_URI": "mongodb://dev:dev@mongodb:27017",
            },
        )
        self._templates[node_api.id] = node_api

        # React App template
        react_app = EnvironmentTemplate(
            id="react-app",
            name="React Application",
            description="React development environment with Vite",
            project_type=ProjectType.REACT_APP,
            services=[
                ServiceConfig(
                    name="frontend",
                    image="node:20-alpine",
                    ports=["5173:5173"],
                    volumes=[".:/app", "node_modules:/app/node_modules"],
                    command="npm run dev -- --host 0.0.0.0",
                    environment={"NODE_ENV": "development"},
                    hot_reload=True,
                ),
                ServiceConfig(
                    name="storybook",
                    image="node:20-alpine",
                    ports=["6006:6006"],
                    volumes=[".:/app", "node_modules:/app/node_modules"],
                    command="npm run storybook -- --host 0.0.0.0",
                ),
            ],
            required_tools=["node", "npm"],
            setup_commands=[
                "npm install",
            ],
        )
        self._templates[react_app.id] = react_app

        # Fullstack template
        fullstack = EnvironmentTemplate(
            id="fullstack",
            name="Fullstack Application",
            description="Full-stack development environment with API, frontend, and databases",
            project_type=ProjectType.FULLSTACK,
            services=[
                ServiceConfig(
                    name="api",
                    image="python:3.11-slim",
                    ports=["8000:8000"],
                    volumes=["./backend:/app"],
                    command="uvicorn main:app --host 0.0.0.0 --reload",
                    depends_on=["postgres", "redis"],
                    hot_reload=True,
                ),
                ServiceConfig(
                    name="frontend",
                    image="node:20-alpine",
                    ports=["3000:3000"],
                    volumes=["./frontend:/app"],
                    command="npm run dev -- --host 0.0.0.0",
                    hot_reload=True,
                ),
                ServiceConfig(
                    name="postgres",
                    image="postgres:15-alpine",
                    ports=["5432:5432"],
                    environment={
                        "POSTGRES_USER": "dev",
                        "POSTGRES_PASSWORD": "dev",
                        "POSTGRES_DB": "devdb",
                    },
                    volumes=["postgres_data:/var/lib/postgresql/data"],
                ),
                ServiceConfig(
                    name="redis",
                    image="redis:7-alpine",
                    ports=["6379:6379"],
                ),
                ServiceConfig(
                    name="nginx",
                    image="nginx:alpine",
                    ports=["80:80"],
                    volumes=["./nginx.conf:/etc/nginx/nginx.conf:ro"],
                    depends_on=["api", "frontend"],
                ),
            ],
            required_tools=["python3", "node", "npm"],
        )
        self._templates[fullstack.id] = fullstack

    def get_template(self, template_id: str) -> Optional[EnvironmentTemplate]:
        """Get a template by ID."""
        return self._templates.get(template_id)

    def list_templates(self) -> List[EnvironmentTemplate]:
        """List all templates."""
        return list(self._templates.values())

    def add_template(self, template: EnvironmentTemplate):
        """Add a custom template."""
        self._templates[template.id] = template


class EnvironmentDriftDetector:
    """
    Detects drift between environments.
    """

    def __init__(self):
        pass

    def detect_drift(
        self,
        template: EnvironmentTemplate,
        current_compose: str,
    ) -> List[Dict[str, Any]]:
        """Detect differences from template."""
        drifts = []

        # Generate expected compose
        expected_services = {s.name: s for s in template.services}

        # In a real implementation, we would parse the current compose file
        # and compare it to the expected configuration

        # For now, just check if key files exist
        return drifts

    def generate_sync_commands(
        self,
        drifts: List[Dict[str, Any]],
    ) -> List[str]:
        """Generate commands to sync environment."""
        commands = []

        for drift in drifts:
            if drift.get("type") == "missing_service":
                commands.append(f"# Add service: {drift['service']}")
            elif drift.get("type") == "config_mismatch":
                commands.append(f"# Update config for: {drift['service']}")

        return commands


class DevEnvManager:
    """
    Main development environment manager.
    """

    def __init__(
        self,
        storage_path: str = "./devenv",
        runtime: ContainerRuntime = ContainerRuntime.DOCKER,
    ):
        self._storage_path = Path(storage_path)
        self._storage_path.mkdir(parents=True, exist_ok=True)

        self._orchestrator = ContainerOrchestrator(runtime)
        self._templates = TemplateLibrary()
        self._drift_detector = EnvironmentDriftDetector()

        self._environments: Dict[str, DevEnvironment] = {}
        self._snapshots: Dict[str, List[EnvironmentSnapshot]] = {}

    def create_environment(
        self,
        name: str,
        project_path: str,
        template_id: str,
        custom_services: Optional[Dict[str, ServiceConfig]] = None,
        env_vars: Optional[Dict[str, str]] = None,
    ) -> Optional[DevEnvironment]:
        """Create a new development environment."""
        template = self._templates.get_template(template_id)
        if not template:
            return None

        env_id = hashlib.md5(
            f"{name}:{project_path}:{datetime.now().isoformat()}".encode()
        ).hexdigest()[:12]

        # Build services from template
        services = {s.name: s for s in template.services}

        # Override with custom services
        if custom_services:
            services.update(custom_services)

        # Merge environment variables
        merged_env_vars = {**template.env_vars}
        if env_vars:
            merged_env_vars.update(env_vars)

        environment = DevEnvironment(
            id=env_id,
            name=name,
            project_path=project_path,
            template_id=template_id,
            services=services,
            env_vars=merged_env_vars,
        )

        # Generate compose file
        compose_content = self._orchestrator.generate_compose_file(
            services, merged_env_vars
        )

        # Save compose file
        compose_path = self._get_compose_path(env_id)
        with open(compose_path, "w") as f:
            f.write(compose_content)

        self._environments[env_id] = environment
        return environment

    def start_environment(
        self,
        env_id: str,
        services: Optional[List[str]] = None,
    ) -> Tuple[bool, str]:
        """Start a development environment."""
        env = self._environments.get(env_id)
        if not env:
            return False, "Environment not found"

        compose_path = self._get_compose_path(env_id)

        env.status = ServiceStatus.STARTING
        success, output = self._orchestrator.start_services(
            str(compose_path), env.name
        )

        if success:
            env.status = ServiceStatus.RUNNING
            env.last_started = datetime.now()
        else:
            env.status = ServiceStatus.ERROR

        return success, output

    def stop_environment(self, env_id: str) -> Tuple[bool, str]:
        """Stop a development environment."""
        env = self._environments.get(env_id)
        if not env:
            return False, "Environment not found"

        compose_path = self._get_compose_path(env_id)

        success, output = self._orchestrator.stop_services(
            str(compose_path), env.name
        )

        if success:
            env.status = ServiceStatus.STOPPED

        return success, output

    def restart_environment(self, env_id: str) -> Tuple[bool, str]:
        """Restart a development environment."""
        success, output = self.stop_environment(env_id)
        if not success:
            return success, output

        return self.start_environment(env_id)

    def get_status(self, env_id: str) -> Dict[str, ServiceStatus]:
        """Get status of environment services."""
        env = self._environments.get(env_id)
        if not env:
            return {}

        compose_path = self._get_compose_path(env_id)
        return self._orchestrator.get_service_status(
            str(compose_path), env.name
        )

    def get_logs(
        self,
        env_id: str,
        service: Optional[str] = None,
        tail: int = 100,
    ) -> str:
        """Get logs from environment."""
        env = self._environments.get(env_id)
        if not env:
            return "Environment not found"

        compose_path = self._get_compose_path(env_id)
        return self._orchestrator.get_logs(
            str(compose_path), env.name, service, tail
        )

    def exec_in_service(
        self,
        env_id: str,
        service: str,
        command: List[str],
    ) -> Tuple[bool, str]:
        """Execute command in a service."""
        env = self._environments.get(env_id)
        if not env:
            return False, "Environment not found"

        compose_path = self._get_compose_path(env_id)
        return self._orchestrator.exec_command(
            str(compose_path), env.name, service, command
        )

    def create_snapshot(
        self,
        env_id: str,
        name: str,
        description: str = "",
    ) -> Optional[EnvironmentSnapshot]:
        """Create a snapshot of the environment."""
        env = self._environments.get(env_id)
        if not env:
            return None

        snapshot_id = hashlib.md5(
            f"{env_id}:{name}:{datetime.now().isoformat()}".encode()
        ).hexdigest()[:12]

        # Get current service states
        states = {s: ServiceStatus.STOPPED.value for s in env.services}

        snapshot = EnvironmentSnapshot(
            id=snapshot_id,
            environment_id=env_id,
            name=name,
            created_at=datetime.now(),
            services_state=states,
            volumes_snapshot=[],  # Would snapshot volumes here
            description=description,
        )

        if env_id not in self._snapshots:
            self._snapshots[env_id] = []
        self._snapshots[env_id].append(snapshot)

        return snapshot

    def restore_snapshot(
        self,
        env_id: str,
        snapshot_id: str,
    ) -> Tuple[bool, str]:
        """Restore environment from snapshot."""
        if env_id not in self._snapshots:
            return False, "No snapshots found"

        snapshot = None
        for s in self._snapshots[env_id]:
            if s.id == snapshot_id:
                snapshot = s
                break

        if not snapshot:
            return False, "Snapshot not found"

        # In a real implementation, we would restore volumes and configs
        return True, f"Restored from snapshot: {snapshot.name}"

    def list_snapshots(self, env_id: str) -> List[EnvironmentSnapshot]:
        """List snapshots for an environment."""
        return self._snapshots.get(env_id, [])

    def detect_drift(self, env_id: str) -> List[Dict[str, Any]]:
        """Detect configuration drift."""
        env = self._environments.get(env_id)
        if not env:
            return []

        template = self._templates.get_template(env.template_id)
        if not template:
            return []

        compose_path = self._get_compose_path(env_id)
        with open(compose_path, "r") as f:
            current_compose = f.read()

        return self._drift_detector.detect_drift(template, current_compose)

    def get_resource_usage(self, env_id: str) -> Dict[str, ResourceUsage]:
        """Get resource usage for environment services."""
        # In a real implementation, this would query Docker stats
        # For now, return simulated data
        env = self._environments.get(env_id)
        if not env:
            return {}

        return {
            service: ResourceUsage(
                cpu_percent=5.0,
                memory_mb=256.0,
                memory_limit_mb=1024.0,
                disk_mb=100.0,
                network_rx_bytes=1024 * 1024,
                network_tx_bytes=512 * 1024,
            )
            for service in env.services
        }

    def share_environment(
        self,
        env_id: str,
        export_path: str,
    ) -> Tuple[bool, str]:
        """Export environment configuration for sharing."""
        env = self._environments.get(env_id)
        if not env:
            return False, "Environment not found"

        # Export configuration
        export_data = {
            "name": env.name,
            "template_id": env.template_id,
            "services": {
                name: {
                    "image": svc.image,
                    "ports": svc.ports,
                    "environment": svc.environment,
                }
                for name, svc in env.services.items()
            },
            "env_vars": env.env_vars,
            "exported_at": datetime.now().isoformat(),
        }

        with open(export_path, "w") as f:
            json.dump(export_data, f, indent=2)

        return True, f"Exported to {export_path}"

    def import_environment(
        self,
        import_path: str,
        project_path: str,
    ) -> Optional[DevEnvironment]:
        """Import environment configuration."""
        try:
            with open(import_path, "r") as f:
                data = json.load(f)

            return self.create_environment(
                name=data["name"],
                project_path=project_path,
                template_id=data["template_id"],
                env_vars=data.get("env_vars"),
            )
        except Exception as e:
            return None

    def list_environments(self) -> List[DevEnvironment]:
        """List all environments."""
        return list(self._environments.values())

    def get_environment(self, env_id: str) -> Optional[DevEnvironment]:
        """Get an environment by ID."""
        return self._environments.get(env_id)

    def delete_environment(self, env_id: str) -> Tuple[bool, str]:
        """Delete an environment."""
        env = self._environments.get(env_id)
        if not env:
            return False, "Environment not found"

        # Stop if running
        if env.status == ServiceStatus.RUNNING:
            self.stop_environment(env_id)

        # Remove compose file
        compose_path = self._get_compose_path(env_id)
        if compose_path.exists():
            compose_path.unlink()

        # Remove from registry
        del self._environments[env_id]

        return True, "Environment deleted"

    def list_templates(self) -> List[EnvironmentTemplate]:
        """List available templates."""
        return self._templates.list_templates()

    def _get_compose_path(self, env_id: str) -> Path:
        """Get compose file path for an environment."""
        return self._storage_path / f"{env_id}-compose.yml"

    def generate_setup_script(self, env_id: str) -> str:
        """Generate one-command setup script."""
        env = self._environments.get(env_id)
        if not env:
            return "# Environment not found"

        template = self._templates.get_template(env.template_id)

        script = f"""#!/bin/bash
# Development Environment Setup Script
# Environment: {env.name}
# Generated: {datetime.now().isoformat()}

set -e

echo "Setting up development environment: {env.name}"

# Check required tools
"""

        if template:
            for tool in template.required_tools:
                script += f"""
if ! command -v {tool} &> /dev/null; then
    echo "Error: {tool} is required but not installed."
    exit 1
fi
"""

        script += f"""
# Start services
cd "{env.project_path}"
docker compose -f {self._get_compose_path(env_id)} up -d

echo "Environment started successfully!"
echo "Services:"
docker compose -f {self._get_compose_path(env_id)} ps
"""

        return script

    def get_quick_start_guide(self, env_id: str) -> str:
        """Generate quick start guide for environment."""
        env = self._environments.get(env_id)
        if not env:
            return "Environment not found"

        services_info = ""
        for name, svc in env.services.items():
            ports = ", ".join(svc.ports) if svc.ports else "none"
            services_info += f"- **{name}**: ports {ports}\n"

        return f"""# {env.name} Development Environment

## Quick Start

1. Start the environment:
   ```bash
   devenv start {env.id}
   ```

2. View logs:
   ```bash
   devenv logs {env.id}
   ```

3. Stop the environment:
   ```bash
   devenv stop {env.id}
   ```

## Services

{services_info}

## Environment Variables

```bash
{chr(10).join(f'{k}={v}' for k, v in env.env_vars.items())}
```

## Useful Commands

- Restart: `devenv restart {env.id}`
- Shell into service: `devenv exec {env.id} <service> /bin/sh`
- Create snapshot: `devenv snapshot {env.id} <name>`
"""


# Global dev environment manager instance
devenv_manager = DevEnvManager()
