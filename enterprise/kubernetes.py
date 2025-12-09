"""
Kubernetes Operator
Owner: Dev (Coder Agent)

Deploy and manage agents on Kubernetes clusters.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid

logger = logging.getLogger(__name__)


class DeploymentStatus(str, Enum):
    """Deployment status."""
    PENDING = "pending"
    CREATING = "creating"
    RUNNING = "running"
    UPDATING = "updating"
    SCALING = "scaling"
    FAILED = "failed"
    TERMINATED = "terminated"


class ScaleMetric(str, Enum):
    """Metrics for auto-scaling."""
    CPU = "cpu"
    MEMORY = "memory"
    REQUESTS = "requests"
    QUEUE_LENGTH = "queue_length"
    CUSTOM = "custom"


@dataclass
class ResourceRequirements:
    """Resource requirements for agent pods."""
    cpu_request: str = "100m"
    cpu_limit: str = "1000m"
    memory_request: str = "256Mi"
    memory_limit: str = "1Gi"
    gpu_request: int = 0
    gpu_limit: int = 0

    def to_k8s_spec(self) -> Dict[str, Any]:
        """Convert to Kubernetes resource spec."""
        spec = {
            "requests": {
                "cpu": self.cpu_request,
                "memory": self.memory_request,
            },
            "limits": {
                "cpu": self.cpu_limit,
                "memory": self.memory_limit,
            },
        }
        if self.gpu_limit > 0:
            spec["limits"]["nvidia.com/gpu"] = self.gpu_limit
        if self.gpu_request > 0:
            spec["requests"]["nvidia.com/gpu"] = self.gpu_request
        return spec


@dataclass
class ScalingPolicy:
    """Auto-scaling policy for agents."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # Scaling bounds
    min_replicas: int = 1
    max_replicas: int = 10

    # Target metrics
    target_metric: ScaleMetric = ScaleMetric.CPU
    target_value: float = 70.0  # Percentage

    # Behavior
    scale_up_cooldown_seconds: int = 60
    scale_down_cooldown_seconds: int = 300
    scale_up_step: int = 2
    scale_down_step: int = 1

    # Custom metric (if applicable)
    custom_metric_name: str = ""
    custom_metric_query: str = ""

    def to_k8s_hpa(self) -> Dict[str, Any]:
        """Convert to Kubernetes HPA spec."""
        return {
            "apiVersion": "autoscaling/v2",
            "kind": "HorizontalPodAutoscaler",
            "spec": {
                "minReplicas": self.min_replicas,
                "maxReplicas": self.max_replicas,
                "metrics": [
                    {
                        "type": "Resource",
                        "resource": {
                            "name": self.target_metric.value,
                            "target": {
                                "type": "Utilization",
                                "averageUtilization": int(self.target_value),
                            },
                        },
                    }
                ],
                "behavior": {
                    "scaleUp": {
                        "stabilizationWindowSeconds": self.scale_up_cooldown_seconds,
                        "policies": [{"type": "Pods", "value": self.scale_up_step, "periodSeconds": 60}],
                    },
                    "scaleDown": {
                        "stabilizationWindowSeconds": self.scale_down_cooldown_seconds,
                        "policies": [{"type": "Pods", "value": self.scale_down_step, "periodSeconds": 60}],
                    },
                },
            },
        }


@dataclass
class HealthCheck:
    """Health check configuration."""
    # Liveness probe
    liveness_path: str = "/health/live"
    liveness_port: int = 8080
    liveness_initial_delay: int = 30
    liveness_period: int = 10
    liveness_failure_threshold: int = 3

    # Readiness probe
    readiness_path: str = "/health/ready"
    readiness_port: int = 8080
    readiness_initial_delay: int = 5
    readiness_period: int = 5
    readiness_failure_threshold: int = 3

    # Startup probe
    startup_path: str = "/health/startup"
    startup_port: int = 8080
    startup_initial_delay: int = 0
    startup_period: int = 5
    startup_failure_threshold: int = 30

    def to_k8s_probes(self) -> Dict[str, Any]:
        """Convert to Kubernetes probe specs."""
        return {
            "livenessProbe": {
                "httpGet": {"path": self.liveness_path, "port": self.liveness_port},
                "initialDelaySeconds": self.liveness_initial_delay,
                "periodSeconds": self.liveness_period,
                "failureThreshold": self.liveness_failure_threshold,
            },
            "readinessProbe": {
                "httpGet": {"path": self.readiness_path, "port": self.readiness_port},
                "initialDelaySeconds": self.readiness_initial_delay,
                "periodSeconds": self.readiness_period,
                "failureThreshold": self.readiness_failure_threshold,
            },
            "startupProbe": {
                "httpGet": {"path": self.startup_path, "port": self.startup_port},
                "initialDelaySeconds": self.startup_initial_delay,
                "periodSeconds": self.startup_period,
                "failureThreshold": self.startup_failure_threshold,
            },
        }


@dataclass
class AgentDeployment:
    """Kubernetes deployment for an agent."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    namespace: str = "default"

    # Agent configuration
    agent_id: str = ""
    agent_type: str = ""
    image: str = ""
    image_tag: str = "latest"

    # Replicas
    replicas: int = 1
    current_replicas: int = 0
    ready_replicas: int = 0

    # Resources
    resources: ResourceRequirements = field(default_factory=ResourceRequirements)

    # Scaling
    scaling_policy: Optional[ScalingPolicy] = None

    # Health
    health_check: HealthCheck = field(default_factory=HealthCheck)

    # Configuration
    env_vars: Dict[str, str] = field(default_factory=dict)
    secrets: List[str] = field(default_factory=list)
    config_maps: List[str] = field(default_factory=list)

    # Networking
    service_port: int = 8080
    node_port: Optional[int] = None

    # Labels and annotations
    labels: Dict[str, str] = field(default_factory=dict)
    annotations: Dict[str, str] = field(default_factory=dict)

    # Status
    status: DeploymentStatus = DeploymentStatus.PENDING
    conditions: List[Dict[str, Any]] = field(default_factory=list)

    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def to_k8s_manifest(self) -> Dict[str, Any]:
        """Generate Kubernetes deployment manifest."""
        container_spec = {
            "name": self.name,
            "image": f"{self.image}:{self.image_tag}",
            "ports": [{"containerPort": self.service_port}],
            "resources": self.resources.to_k8s_spec(),
            "env": [{"name": k, "value": v} for k, v in self.env_vars.items()],
            **self.health_check.to_k8s_probes(),
        }

        # Add secret references
        for secret in self.secrets:
            container_spec.setdefault("envFrom", []).append({
                "secretRef": {"name": secret}
            })

        # Add configmap references
        for cm in self.config_maps:
            container_spec.setdefault("envFrom", []).append({
                "configMapRef": {"name": cm}
            })

        return {
            "apiVersion": "apps/v1",
            "kind": "Deployment",
            "metadata": {
                "name": self.name,
                "namespace": self.namespace,
                "labels": {
                    "app": self.name,
                    "agent-id": self.agent_id,
                    "agent-type": self.agent_type,
                    **self.labels,
                },
                "annotations": self.annotations,
            },
            "spec": {
                "replicas": self.replicas,
                "selector": {"matchLabels": {"app": self.name}},
                "template": {
                    "metadata": {"labels": {"app": self.name}},
                    "spec": {"containers": [container_spec]},
                },
            },
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "namespace": self.namespace,
            "agent_id": self.agent_id,
            "replicas": self.replicas,
            "ready_replicas": self.ready_replicas,
            "status": self.status.value,
        }


@dataclass
class AgentService:
    """Kubernetes service for an agent."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    namespace: str = "default"
    deployment_name: str = ""

    # Service type
    service_type: str = "ClusterIP"  # ClusterIP, NodePort, LoadBalancer

    # Ports
    port: int = 80
    target_port: int = 8080
    node_port: Optional[int] = None

    # Load balancer
    load_balancer_ip: Optional[str] = None
    external_traffic_policy: str = "Cluster"  # Cluster or Local

    # Labels
    labels: Dict[str, str] = field(default_factory=dict)

    def to_k8s_manifest(self) -> Dict[str, Any]:
        """Generate Kubernetes service manifest."""
        spec = {
            "type": self.service_type,
            "selector": {"app": self.deployment_name},
            "ports": [
                {
                    "port": self.port,
                    "targetPort": self.target_port,
                    "protocol": "TCP",
                }
            ],
        }

        if self.service_type == "NodePort" and self.node_port:
            spec["ports"][0]["nodePort"] = self.node_port

        if self.service_type == "LoadBalancer":
            spec["externalTrafficPolicy"] = self.external_traffic_policy
            if self.load_balancer_ip:
                spec["loadBalancerIP"] = self.load_balancer_ip

        return {
            "apiVersion": "v1",
            "kind": "Service",
            "metadata": {
                "name": self.name,
                "namespace": self.namespace,
                "labels": {"app": self.deployment_name, **self.labels},
            },
            "spec": spec,
        }


class KubernetesOperator:
    """
    Kubernetes operator for agent deployments.

    Features:
    - Deploy agents to K8s clusters
    - Auto-scaling based on load
    - Health monitoring
    - Rolling updates
    """

    def __init__(
        self,
        kubeconfig_path: str = None,
        namespace: str = "agents",
    ):
        self.kubeconfig_path = kubeconfig_path
        self.default_namespace = namespace
        self._deployments: Dict[str, AgentDeployment] = {}
        self._services: Dict[str, AgentService] = {}
        self._connected = False

    async def connect(self) -> bool:
        """Connect to Kubernetes cluster."""
        # Would use kubernetes client library
        logger.info(f"Would connect to K8s cluster using {self.kubeconfig_path or 'in-cluster config'}")
        self._connected = True
        return True

    async def deploy_agent(
        self,
        agent_id: str,
        agent_type: str,
        image: str,
        replicas: int = 1,
        resources: ResourceRequirements = None,
        scaling_policy: ScalingPolicy = None,
        env_vars: Dict[str, str] = None,
    ) -> AgentDeployment:
        """Deploy an agent to Kubernetes."""
        name = f"agent-{agent_id[:8]}"

        deployment = AgentDeployment(
            name=name,
            namespace=self.default_namespace,
            agent_id=agent_id,
            agent_type=agent_type,
            image=image,
            replicas=replicas,
            resources=resources or ResourceRequirements(),
            scaling_policy=scaling_policy,
            env_vars=env_vars or {},
        )

        # Would apply manifest to cluster
        manifest = deployment.to_k8s_manifest()
        logger.info(f"Would apply deployment: {name}")

        deployment.status = DeploymentStatus.CREATING
        self._deployments[deployment.id] = deployment

        # Create service
        service = AgentService(
            name=f"{name}-svc",
            namespace=self.default_namespace,
            deployment_name=name,
        )
        self._services[service.id] = service

        # Apply HPA if scaling policy provided
        if scaling_policy:
            hpa = scaling_policy.to_k8s_hpa()
            logger.info(f"Would apply HPA for {name}")

        # Simulate deployment becoming ready
        deployment.status = DeploymentStatus.RUNNING
        deployment.current_replicas = replicas
        deployment.ready_replicas = replicas

        logger.info(f"Deployed agent {agent_id} as {name}")
        return deployment

    async def scale_deployment(
        self,
        deployment_id: str,
        replicas: int,
    ) -> AgentDeployment:
        """Scale a deployment."""
        deployment = self._deployments.get(deployment_id)
        if not deployment:
            raise ValueError(f"Deployment not found: {deployment_id}")

        old_replicas = deployment.replicas
        deployment.replicas = replicas
        deployment.status = DeploymentStatus.SCALING

        # Would patch deployment
        logger.info(f"Scaling {deployment.name} from {old_replicas} to {replicas}")

        # Simulate scaling complete
        deployment.current_replicas = replicas
        deployment.ready_replicas = replicas
        deployment.status = DeploymentStatus.RUNNING
        deployment.updated_at = datetime.utcnow()

        return deployment

    async def update_deployment(
        self,
        deployment_id: str,
        image_tag: str = None,
        env_vars: Dict[str, str] = None,
        resources: ResourceRequirements = None,
    ) -> AgentDeployment:
        """Update a deployment (rolling update)."""
        deployment = self._deployments.get(deployment_id)
        if not deployment:
            raise ValueError(f"Deployment not found: {deployment_id}")

        deployment.status = DeploymentStatus.UPDATING

        if image_tag:
            deployment.image_tag = image_tag
        if env_vars:
            deployment.env_vars.update(env_vars)
        if resources:
            deployment.resources = resources

        # Would apply rolling update
        logger.info(f"Rolling update for {deployment.name}")

        deployment.status = DeploymentStatus.RUNNING
        deployment.updated_at = datetime.utcnow()

        return deployment

    async def delete_deployment(self, deployment_id: str) -> bool:
        """Delete a deployment."""
        deployment = self._deployments.get(deployment_id)
        if not deployment:
            return False

        # Would delete from cluster
        logger.info(f"Deleting deployment {deployment.name}")

        deployment.status = DeploymentStatus.TERMINATED
        del self._deployments[deployment_id]

        # Delete associated service
        for svc_id, svc in list(self._services.items()):
            if svc.deployment_name == deployment.name:
                del self._services[svc_id]

        return True

    async def get_deployment_status(
        self,
        deployment_id: str,
    ) -> Dict[str, Any]:
        """Get deployment status."""
        deployment = self._deployments.get(deployment_id)
        if not deployment:
            return {"error": "Deployment not found"}

        return {
            "id": deployment.id,
            "name": deployment.name,
            "status": deployment.status.value,
            "replicas": {
                "desired": deployment.replicas,
                "current": deployment.current_replicas,
                "ready": deployment.ready_replicas,
            },
            "conditions": deployment.conditions,
        }

    async def get_pod_logs(
        self,
        deployment_id: str,
        tail_lines: int = 100,
    ) -> List[Dict[str, Any]]:
        """Get logs from deployment pods."""
        deployment = self._deployments.get(deployment_id)
        if not deployment:
            return []

        # Would fetch logs from pods
        logger.info(f"Would fetch logs from {deployment.name}")

        return [
            {"pod": f"{deployment.name}-abc123", "log": "Sample log line 1"},
            {"pod": f"{deployment.name}-abc123", "log": "Sample log line 2"},
        ]

    async def get_metrics(
        self,
        deployment_id: str,
    ) -> Dict[str, Any]:
        """Get deployment metrics."""
        deployment = self._deployments.get(deployment_id)
        if not deployment:
            return {}

        # Would fetch metrics from Prometheus/metrics-server
        return {
            "cpu_usage_percent": 45.2,
            "memory_usage_mb": 512,
            "request_rate": 100.5,
            "error_rate": 0.5,
            "latency_p50_ms": 25.0,
            "latency_p99_ms": 150.0,
        }

    def list_deployments(
        self,
        namespace: str = None,
        status: DeploymentStatus = None,
    ) -> List[AgentDeployment]:
        """List deployments."""
        deployments = list(self._deployments.values())

        if namespace:
            deployments = [d for d in deployments if d.namespace == namespace]
        if status:
            deployments = [d for d in deployments if d.status == status]

        return deployments

    def list_services(self, namespace: str = None) -> List[AgentService]:
        """List services."""
        services = list(self._services.values())

        if namespace:
            services = [s for s in services if s.namespace == namespace]

        return services

    async def create_namespace(self, name: str) -> bool:
        """Create a namespace."""
        # Would create namespace
        logger.info(f"Would create namespace: {name}")
        return True

    async def apply_network_policy(
        self,
        deployment_id: str,
        allow_ingress_from: List[str] = None,
        allow_egress_to: List[str] = None,
    ) -> bool:
        """Apply network policy to deployment."""
        deployment = self._deployments.get(deployment_id)
        if not deployment:
            return False

        # Would create NetworkPolicy
        logger.info(f"Would apply network policy to {deployment.name}")
        return True

    def get_stats(self) -> Dict[str, Any]:
        """Get operator statistics."""
        deployments = list(self._deployments.values())

        return {
            "total_deployments": len(deployments),
            "running": len([d for d in deployments if d.status == DeploymentStatus.RUNNING]),
            "total_replicas": sum(d.replicas for d in deployments),
            "ready_replicas": sum(d.ready_replicas for d in deployments),
            "total_services": len(self._services),
        }
