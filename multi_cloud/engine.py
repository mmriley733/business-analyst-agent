"""
Multi-Cloud Orchestration Engine
Owner: Stratos (CloudFormation Agent)

Unified infrastructure management across AWS, GCP, and Azure
with provider abstraction, resource mapping, and cross-cloud deployments.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional, Protocol
from abc import ABC, abstractmethod
import hashlib
import json


class ProviderType(Enum):
    """Supported cloud providers."""
    AWS = "aws"
    GCP = "gcp"
    AZURE = "azure"
    KUBERNETES = "kubernetes"
    ON_PREMISE = "on_premise"


class ResourceType(Enum):
    """Normalized resource types across providers."""
    COMPUTE = "compute"
    STORAGE = "storage"
    DATABASE = "database"
    NETWORK = "network"
    LOAD_BALANCER = "load_balancer"
    DNS = "dns"
    CDN = "cdn"
    QUEUE = "queue"
    FUNCTION = "function"
    CONTAINER = "container"
    KUBERNETES_CLUSTER = "kubernetes_cluster"
    CACHE = "cache"
    SECRET = "secret"
    IAM = "iam"


class ResourceState(Enum):
    """Resource lifecycle states."""
    PENDING = "pending"
    CREATING = "creating"
    RUNNING = "running"
    UPDATING = "updating"
    DELETING = "deleting"
    DELETED = "deleted"
    FAILED = "failed"
    UNKNOWN = "unknown"


@dataclass
class ProviderConfig:
    """Cloud provider configuration."""
    provider_type: ProviderType
    region: str
    credentials: dict[str, str] = field(default_factory=dict)
    default_tags: dict[str, str] = field(default_factory=dict)
    settings: dict[str, Any] = field(default_factory=dict)

    def get_credential(self, key: str) -> Optional[str]:
        """Get a credential value."""
        return self.credentials.get(key)


@dataclass
class CloudResource:
    """A cloud resource with normalized representation."""
    resource_id: str
    name: str
    resource_type: ResourceType
    provider: ProviderType
    region: str
    state: ResourceState = ResourceState.PENDING
    provider_resource_id: Optional[str] = None
    properties: dict[str, Any] = field(default_factory=dict)
    tags: dict[str, str] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    dependencies: list[str] = field(default_factory=list)
    outputs: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "resource_id": self.resource_id,
            "name": self.name,
            "type": self.resource_type.value,
            "provider": self.provider.value,
            "region": self.region,
            "state": self.state.value,
            "provider_resource_id": self.provider_resource_id,
            "properties": self.properties,
            "tags": self.tags,
        }


@dataclass
class ResourceMapping:
    """Maps normalized resources to provider-specific implementations."""
    resource_type: ResourceType
    aws_type: Optional[str] = None
    gcp_type: Optional[str] = None
    azure_type: Optional[str] = None
    property_mappings: dict[str, dict[str, str]] = field(default_factory=dict)

    def get_provider_type(self, provider: ProviderType) -> Optional[str]:
        """Get provider-specific resource type."""
        mapping = {
            ProviderType.AWS: self.aws_type,
            ProviderType.GCP: self.gcp_type,
            ProviderType.AZURE: self.azure_type,
        }
        return mapping.get(provider)


@dataclass
class DeploymentPlan:
    """A multi-cloud deployment plan."""
    plan_id: str
    name: str
    description: str
    resources: list[CloudResource] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    status: str = "draft"
    execution_order: list[str] = field(default_factory=list)

    def add_resource(self, resource: CloudResource) -> None:
        """Add a resource to the plan."""
        self.resources.append(resource)
        self._calculate_execution_order()

    def _calculate_execution_order(self) -> None:
        """Calculate resource creation order based on dependencies."""
        ordered = []
        remaining = {r.resource_id: r for r in self.resources}

        while remaining:
            # Find resources with no unresolved dependencies
            ready = []
            for rid, resource in remaining.items():
                unresolved = [d for d in resource.dependencies if d in remaining]
                if not unresolved:
                    ready.append(rid)

            if not ready:
                # Circular dependency detected
                ordered.extend(remaining.keys())
                break

            ordered.extend(ready)
            for rid in ready:
                del remaining[rid]

        self.execution_order = ordered

    def get_resources_by_provider(self) -> dict[ProviderType, list[CloudResource]]:
        """Group resources by provider."""
        by_provider: dict[ProviderType, list[CloudResource]] = {}
        for resource in self.resources:
            if resource.provider not in by_provider:
                by_provider[resource.provider] = []
            by_provider[resource.provider].append(resource)
        return by_provider


@dataclass
class CrossCloudDeployment:
    """A cross-cloud deployment execution."""
    deployment_id: str
    plan: DeploymentPlan
    started_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    status: str = "pending"
    resource_states: dict[str, ResourceState] = field(default_factory=dict)
    errors: list[dict[str, Any]] = field(default_factory=list)
    outputs: dict[str, Any] = field(default_factory=dict)

    def update_resource_state(
        self,
        resource_id: str,
        state: ResourceState,
        error: Optional[str] = None
    ) -> None:
        """Update resource state."""
        self.resource_states[resource_id] = state
        if error:
            self.errors.append({
                "resource_id": resource_id,
                "error": error,
                "timestamp": datetime.now().isoformat()
            })

    @property
    def is_complete(self) -> bool:
        """Check if deployment is complete."""
        if not self.resource_states:
            return False
        return all(
            s in [ResourceState.RUNNING, ResourceState.FAILED]
            for s in self.resource_states.values()
        )

    @property
    def success_rate(self) -> float:
        """Calculate deployment success rate."""
        if not self.resource_states:
            return 0.0
        success = sum(1 for s in self.resource_states.values() if s == ResourceState.RUNNING)
        return success / len(self.resource_states) * 100


class CloudProvider(ABC):
    """Abstract base class for cloud providers."""

    def __init__(self, config: ProviderConfig) -> None:
        self.config = config
        self.resources: dict[str, CloudResource] = {}

    @property
    @abstractmethod
    def provider_type(self) -> ProviderType:
        """Get provider type."""
        pass

    @abstractmethod
    def create_resource(self, resource: CloudResource) -> CloudResource:
        """Create a resource."""
        pass

    @abstractmethod
    def update_resource(self, resource: CloudResource) -> CloudResource:
        """Update a resource."""
        pass

    @abstractmethod
    def delete_resource(self, resource_id: str) -> bool:
        """Delete a resource."""
        pass

    @abstractmethod
    def get_resource_state(self, resource_id: str) -> ResourceState:
        """Get current resource state."""
        pass

    @abstractmethod
    def translate_resource(self, resource: CloudResource) -> dict[str, Any]:
        """Translate normalized resource to provider-specific format."""
        pass


class AWSProvider(CloudProvider):
    """AWS cloud provider implementation."""

    @property
    def provider_type(self) -> ProviderType:
        return ProviderType.AWS

    def create_resource(self, resource: CloudResource) -> CloudResource:
        """Create AWS resource."""
        resource.state = ResourceState.CREATING
        translated = self.translate_resource(resource)

        # Simulate AWS API call
        resource.provider_resource_id = f"arn:aws:{resource.resource_type.value}:{self.config.region}:123456789:resource/{resource.name}"
        resource.state = ResourceState.RUNNING
        resource.updated_at = datetime.now()

        self.resources[resource.resource_id] = resource
        return resource

    def update_resource(self, resource: CloudResource) -> CloudResource:
        """Update AWS resource."""
        resource.state = ResourceState.UPDATING
        resource.updated_at = datetime.now()
        resource.state = ResourceState.RUNNING
        self.resources[resource.resource_id] = resource
        return resource

    def delete_resource(self, resource_id: str) -> bool:
        """Delete AWS resource."""
        if resource_id in self.resources:
            self.resources[resource_id].state = ResourceState.DELETED
            return True
        return False

    def get_resource_state(self, resource_id: str) -> ResourceState:
        """Get AWS resource state."""
        resource = self.resources.get(resource_id)
        return resource.state if resource else ResourceState.UNKNOWN

    def translate_resource(self, resource: CloudResource) -> dict[str, Any]:
        """Translate to AWS CloudFormation format."""
        type_mapping = {
            ResourceType.COMPUTE: "AWS::EC2::Instance",
            ResourceType.STORAGE: "AWS::S3::Bucket",
            ResourceType.DATABASE: "AWS::RDS::DBInstance",
            ResourceType.NETWORK: "AWS::EC2::VPC",
            ResourceType.LOAD_BALANCER: "AWS::ElasticLoadBalancingV2::LoadBalancer",
            ResourceType.FUNCTION: "AWS::Lambda::Function",
            ResourceType.QUEUE: "AWS::SQS::Queue",
            ResourceType.CACHE: "AWS::ElastiCache::CacheCluster",
            ResourceType.CONTAINER: "AWS::ECS::Service",
            ResourceType.KUBERNETES_CLUSTER: "AWS::EKS::Cluster",
        }

        return {
            "Type": type_mapping.get(resource.resource_type, "AWS::CloudFormation::CustomResource"),
            "Properties": self._translate_properties(resource),
            "Tags": [{"Key": k, "Value": v} for k, v in resource.tags.items()]
        }

    def _translate_properties(self, resource: CloudResource) -> dict[str, Any]:
        """Translate properties to AWS format."""
        props = resource.properties.copy()

        # AWS-specific property translations
        property_mapping = {
            "instance_type": "InstanceType",
            "storage_size": "AllocatedStorage",
            "vpc_cidr": "CidrBlock",
        }

        translated = {}
        for key, value in props.items():
            aws_key = property_mapping.get(key, key)
            translated[aws_key] = value

        return translated


class GCPProvider(CloudProvider):
    """GCP cloud provider implementation."""

    @property
    def provider_type(self) -> ProviderType:
        return ProviderType.GCP

    def create_resource(self, resource: CloudResource) -> CloudResource:
        """Create GCP resource."""
        resource.state = ResourceState.CREATING
        translated = self.translate_resource(resource)

        project_id = self.config.settings.get("project_id", "project")
        resource.provider_resource_id = f"projects/{project_id}/resources/{resource.name}"
        resource.state = ResourceState.RUNNING
        resource.updated_at = datetime.now()

        self.resources[resource.resource_id] = resource
        return resource

    def update_resource(self, resource: CloudResource) -> CloudResource:
        """Update GCP resource."""
        resource.state = ResourceState.UPDATING
        resource.updated_at = datetime.now()
        resource.state = ResourceState.RUNNING
        self.resources[resource.resource_id] = resource
        return resource

    def delete_resource(self, resource_id: str) -> bool:
        """Delete GCP resource."""
        if resource_id in self.resources:
            self.resources[resource_id].state = ResourceState.DELETED
            return True
        return False

    def get_resource_state(self, resource_id: str) -> ResourceState:
        """Get GCP resource state."""
        resource = self.resources.get(resource_id)
        return resource.state if resource else ResourceState.UNKNOWN

    def translate_resource(self, resource: CloudResource) -> dict[str, Any]:
        """Translate to GCP Deployment Manager format."""
        type_mapping = {
            ResourceType.COMPUTE: "compute.v1.instance",
            ResourceType.STORAGE: "storage.v1.bucket",
            ResourceType.DATABASE: "sqladmin.v1beta4.instance",
            ResourceType.NETWORK: "compute.v1.network",
            ResourceType.LOAD_BALANCER: "compute.v1.urlMap",
            ResourceType.FUNCTION: "cloudfunctions.v1.function",
            ResourceType.QUEUE: "pubsub.v1.topic",
            ResourceType.CONTAINER: "run.v1.service",
            ResourceType.KUBERNETES_CLUSTER: "container.v1.cluster",
        }

        return {
            "type": type_mapping.get(resource.resource_type, "gcp-types/custom"),
            "name": resource.name,
            "properties": self._translate_properties(resource),
            "labels": resource.tags
        }

    def _translate_properties(self, resource: CloudResource) -> dict[str, Any]:
        """Translate properties to GCP format."""
        props = resource.properties.copy()

        property_mapping = {
            "instance_type": "machineType",
            "storage_size": "sizeGb",
            "vpc_cidr": "ipCidrRange",
        }

        translated = {}
        for key, value in props.items():
            gcp_key = property_mapping.get(key, key)
            translated[gcp_key] = value

        return translated


class AzureProvider(CloudProvider):
    """Azure cloud provider implementation."""

    @property
    def provider_type(self) -> ProviderType:
        return ProviderType.AZURE

    def create_resource(self, resource: CloudResource) -> CloudResource:
        """Create Azure resource."""
        resource.state = ResourceState.CREATING
        translated = self.translate_resource(resource)

        subscription_id = self.config.settings.get("subscription_id", "subscription")
        resource_group = self.config.settings.get("resource_group", "rg-default")
        resource.provider_resource_id = f"/subscriptions/{subscription_id}/resourceGroups/{resource_group}/providers/Microsoft.{resource.resource_type.value}/{resource.name}"
        resource.state = ResourceState.RUNNING
        resource.updated_at = datetime.now()

        self.resources[resource.resource_id] = resource
        return resource

    def update_resource(self, resource: CloudResource) -> CloudResource:
        """Update Azure resource."""
        resource.state = ResourceState.UPDATING
        resource.updated_at = datetime.now()
        resource.state = ResourceState.RUNNING
        self.resources[resource.resource_id] = resource
        return resource

    def delete_resource(self, resource_id: str) -> bool:
        """Delete Azure resource."""
        if resource_id in self.resources:
            self.resources[resource_id].state = ResourceState.DELETED
            return True
        return False

    def get_resource_state(self, resource_id: str) -> ResourceState:
        """Get Azure resource state."""
        resource = self.resources.get(resource_id)
        return resource.state if resource else ResourceState.UNKNOWN

    def translate_resource(self, resource: CloudResource) -> dict[str, Any]:
        """Translate to Azure ARM template format."""
        type_mapping = {
            ResourceType.COMPUTE: "Microsoft.Compute/virtualMachines",
            ResourceType.STORAGE: "Microsoft.Storage/storageAccounts",
            ResourceType.DATABASE: "Microsoft.Sql/servers/databases",
            ResourceType.NETWORK: "Microsoft.Network/virtualNetworks",
            ResourceType.LOAD_BALANCER: "Microsoft.Network/loadBalancers",
            ResourceType.FUNCTION: "Microsoft.Web/sites",
            ResourceType.QUEUE: "Microsoft.ServiceBus/namespaces/queues",
            ResourceType.CONTAINER: "Microsoft.ContainerInstance/containerGroups",
            ResourceType.KUBERNETES_CLUSTER: "Microsoft.ContainerService/managedClusters",
        }

        return {
            "type": type_mapping.get(resource.resource_type, "Microsoft.Resources/deployments"),
            "apiVersion": "2023-01-01",
            "name": resource.name,
            "location": self.config.region,
            "properties": self._translate_properties(resource),
            "tags": resource.tags
        }

    def _translate_properties(self, resource: CloudResource) -> dict[str, Any]:
        """Translate properties to Azure format."""
        props = resource.properties.copy()

        property_mapping = {
            "instance_type": "vmSize",
            "storage_size": "diskSizeGB",
            "vpc_cidr": "addressPrefix",
        }

        translated = {}
        for key, value in props.items():
            azure_key = property_mapping.get(key, key)
            translated[azure_key] = value

        return translated


class ResourceNormalizer:
    """Normalizes resources across different cloud providers."""

    def __init__(self) -> None:
        self.mappings: dict[ResourceType, ResourceMapping] = {}
        self._initialize_mappings()

    def _initialize_mappings(self) -> None:
        """Initialize standard resource mappings."""
        self.mappings[ResourceType.COMPUTE] = ResourceMapping(
            resource_type=ResourceType.COMPUTE,
            aws_type="AWS::EC2::Instance",
            gcp_type="compute.v1.instance",
            azure_type="Microsoft.Compute/virtualMachines",
            property_mappings={
                "instance_type": {
                    "aws": "InstanceType",
                    "gcp": "machineType",
                    "azure": "vmSize"
                }
            }
        )

        self.mappings[ResourceType.STORAGE] = ResourceMapping(
            resource_type=ResourceType.STORAGE,
            aws_type="AWS::S3::Bucket",
            gcp_type="storage.v1.bucket",
            azure_type="Microsoft.Storage/storageAccounts"
        )

        self.mappings[ResourceType.DATABASE] = ResourceMapping(
            resource_type=ResourceType.DATABASE,
            aws_type="AWS::RDS::DBInstance",
            gcp_type="sqladmin.v1beta4.instance",
            azure_type="Microsoft.Sql/servers/databases"
        )

        self.mappings[ResourceType.KUBERNETES_CLUSTER] = ResourceMapping(
            resource_type=ResourceType.KUBERNETES_CLUSTER,
            aws_type="AWS::EKS::Cluster",
            gcp_type="container.v1.cluster",
            azure_type="Microsoft.ContainerService/managedClusters"
        )

    def normalize_resource(
        self,
        provider_type: ProviderType,
        provider_resource_type: str,
        properties: dict[str, Any]
    ) -> tuple[ResourceType, dict[str, Any]]:
        """Normalize a provider-specific resource to standard format."""
        # Find matching resource type
        resource_type = ResourceType.COMPUTE  # Default

        for rt, mapping in self.mappings.items():
            if mapping.get_provider_type(provider_type) == provider_resource_type:
                resource_type = rt
                break

        # Normalize properties
        normalized_props = self._normalize_properties(
            provider_type, resource_type, properties
        )

        return resource_type, normalized_props

    def _normalize_properties(
        self,
        provider_type: ProviderType,
        resource_type: ResourceType,
        properties: dict[str, Any]
    ) -> dict[str, Any]:
        """Normalize provider-specific properties."""
        mapping = self.mappings.get(resource_type)
        if not mapping:
            return properties

        normalized = {}
        provider_key = provider_type.value

        for prop_name, prop_mapping in mapping.property_mappings.items():
            provider_prop = prop_mapping.get(provider_key)
            if provider_prop and provider_prop in properties:
                normalized[prop_name] = properties[provider_prop]

        # Copy remaining properties as-is
        for key, value in properties.items():
            if key not in [p.get(provider_key) for p in mapping.property_mappings.values()]:
                normalized[key] = value

        return normalized


class MultiCloudOrchestrator:
    """
    Main engine for multi-cloud orchestration.

    Provides unified infrastructure management across AWS, GCP, and Azure
    with provider abstraction, resource mapping, and cross-cloud deployments.
    """

    def __init__(self) -> None:
        self.providers: dict[ProviderType, CloudProvider] = {}
        self.normalizer = ResourceNormalizer()
        self.plans: dict[str, DeploymentPlan] = {}
        self.deployments: dict[str, CrossCloudDeployment] = {}
        self.resources: dict[str, CloudResource] = {}

    def register_provider(
        self,
        provider_type: ProviderType,
        region: str,
        credentials: Optional[dict[str, str]] = None,
        settings: Optional[dict[str, Any]] = None
    ) -> CloudProvider:
        """Register a cloud provider."""
        config = ProviderConfig(
            provider_type=provider_type,
            region=region,
            credentials=credentials or {},
            settings=settings or {}
        )

        if provider_type == ProviderType.AWS:
            provider = AWSProvider(config)
        elif provider_type == ProviderType.GCP:
            provider = GCPProvider(config)
        elif provider_type == ProviderType.AZURE:
            provider = AzureProvider(config)
        else:
            raise ValueError(f"Unsupported provider type: {provider_type}")

        self.providers[provider_type] = provider
        return provider

    def create_deployment_plan(
        self,
        name: str,
        description: str = ""
    ) -> DeploymentPlan:
        """Create a new deployment plan."""
        plan_id = hashlib.md5(f"{name}_{datetime.now()}".encode()).hexdigest()[:12]

        plan = DeploymentPlan(
            plan_id=plan_id,
            name=name,
            description=description
        )

        self.plans[plan_id] = plan
        return plan

    def add_resource_to_plan(
        self,
        plan_id: str,
        name: str,
        resource_type: ResourceType,
        provider: ProviderType,
        region: str,
        properties: Optional[dict[str, Any]] = None,
        tags: Optional[dict[str, str]] = None,
        dependencies: Optional[list[str]] = None
    ) -> CloudResource:
        """Add a resource to a deployment plan."""
        plan = self.plans.get(plan_id)
        if not plan:
            raise ValueError(f"Plan not found: {plan_id}")

        resource_id = hashlib.md5(f"{name}_{provider.value}_{datetime.now()}".encode()).hexdigest()[:12]

        resource = CloudResource(
            resource_id=resource_id,
            name=name,
            resource_type=resource_type,
            provider=provider,
            region=region,
            properties=properties or {},
            tags=tags or {},
            dependencies=dependencies or []
        )

        plan.add_resource(resource)
        self.resources[resource_id] = resource
        return resource

    def execute_deployment(
        self,
        plan_id: str,
        dry_run: bool = False
    ) -> CrossCloudDeployment:
        """Execute a deployment plan."""
        plan = self.plans.get(plan_id)
        if not plan:
            raise ValueError(f"Plan not found: {plan_id}")

        deployment_id = hashlib.md5(f"deploy_{plan_id}_{datetime.now()}".encode()).hexdigest()[:12]

        deployment = CrossCloudDeployment(
            deployment_id=deployment_id,
            plan=plan,
            status="running"
        )

        self.deployments[deployment_id] = deployment

        # Execute resources in order
        for resource_id in plan.execution_order:
            resource = next(
                (r for r in plan.resources if r.resource_id == resource_id),
                None
            )
            if not resource:
                continue

            provider = self.providers.get(resource.provider)
            if not provider:
                deployment.update_resource_state(
                    resource_id,
                    ResourceState.FAILED,
                    f"Provider not registered: {resource.provider.value}"
                )
                continue

            try:
                if dry_run:
                    deployment.update_resource_state(resource_id, ResourceState.PENDING)
                else:
                    created = provider.create_resource(resource)
                    deployment.update_resource_state(resource_id, created.state)
                    deployment.outputs[resource_id] = created.outputs
            except Exception as e:
                deployment.update_resource_state(
                    resource_id,
                    ResourceState.FAILED,
                    str(e)
                )

        # Update deployment status
        if deployment.is_complete:
            deployment.completed_at = datetime.now()
            if deployment.success_rate == 100:
                deployment.status = "succeeded"
            elif deployment.success_rate > 0:
                deployment.status = "partial"
            else:
                deployment.status = "failed"

        plan.status = deployment.status
        return deployment

    def destroy_deployment(self, deployment_id: str) -> dict[str, Any]:
        """Destroy all resources in a deployment."""
        deployment = self.deployments.get(deployment_id)
        if not deployment:
            return {"error": f"Deployment not found: {deployment_id}"}

        results = {"destroyed": [], "failed": []}

        # Destroy in reverse order
        for resource_id in reversed(deployment.plan.execution_order):
            resource = self.resources.get(resource_id)
            if not resource:
                continue

            provider = self.providers.get(resource.provider)
            if not provider:
                results["failed"].append(resource_id)
                continue

            try:
                if provider.delete_resource(resource_id):
                    results["destroyed"].append(resource_id)
                    deployment.update_resource_state(resource_id, ResourceState.DELETED)
                else:
                    results["failed"].append(resource_id)
            except Exception as e:
                results["failed"].append(resource_id)

        deployment.status = "destroyed" if not results["failed"] else "destroy_failed"
        return results

    def get_resource_status(self, resource_id: str) -> Optional[dict[str, Any]]:
        """Get status of a resource."""
        resource = self.resources.get(resource_id)
        if not resource:
            return None

        provider = self.providers.get(resource.provider)
        current_state = provider.get_resource_state(resource_id) if provider else ResourceState.UNKNOWN

        return {
            "resource_id": resource_id,
            "name": resource.name,
            "type": resource.resource_type.value,
            "provider": resource.provider.value,
            "state": current_state.value,
            "provider_resource_id": resource.provider_resource_id
        }

    def migrate_resource(
        self,
        resource_id: str,
        target_provider: ProviderType,
        target_region: str
    ) -> CloudResource:
        """Migrate a resource to a different provider."""
        source_resource = self.resources.get(resource_id)
        if not source_resource:
            raise ValueError(f"Resource not found: {resource_id}")

        target_provider_instance = self.providers.get(target_provider)
        if not target_provider_instance:
            raise ValueError(f"Target provider not registered: {target_provider.value}")

        # Create new resource with same properties
        new_resource_id = hashlib.md5(
            f"migrate_{resource_id}_{datetime.now()}".encode()
        ).hexdigest()[:12]

        new_resource = CloudResource(
            resource_id=new_resource_id,
            name=f"{source_resource.name}-migrated",
            resource_type=source_resource.resource_type,
            provider=target_provider,
            region=target_region,
            properties=source_resource.properties.copy(),
            tags={**source_resource.tags, "migrated_from": resource_id}
        )

        # Create in target provider
        created = target_provider_instance.create_resource(new_resource)
        self.resources[new_resource_id] = created

        return created

    def get_cross_cloud_summary(self) -> dict[str, Any]:
        """Get summary of resources across all clouds."""
        summary: dict[str, Any] = {
            "providers": {},
            "total_resources": len(self.resources),
            "resources_by_type": {},
            "resources_by_state": {}
        }

        for provider_type in self.providers:
            summary["providers"][provider_type.value] = {
                "registered": True,
                "resources": 0
            }

        for resource in self.resources.values():
            # By provider
            provider_key = resource.provider.value
            if provider_key in summary["providers"]:
                summary["providers"][provider_key]["resources"] += 1

            # By type
            type_key = resource.resource_type.value
            summary["resources_by_type"][type_key] = summary["resources_by_type"].get(type_key, 0) + 1

            # By state
            state_key = resource.state.value
            summary["resources_by_state"][state_key] = summary["resources_by_state"].get(state_key, 0) + 1

        return summary

    def export_plan_to_terraform(self, plan_id: str) -> str:
        """Export a deployment plan to Terraform format."""
        plan = self.plans.get(plan_id)
        if not plan:
            return ""

        tf_blocks = []

        for resource in plan.resources:
            if resource.provider == ProviderType.AWS:
                tf_blocks.append(self._to_terraform_aws(resource))
            elif resource.provider == ProviderType.GCP:
                tf_blocks.append(self._to_terraform_gcp(resource))
            elif resource.provider == ProviderType.AZURE:
                tf_blocks.append(self._to_terraform_azure(resource))

        return "\n\n".join(tf_blocks)

    def _to_terraform_aws(self, resource: CloudResource) -> str:
        """Convert resource to Terraform AWS format."""
        type_mapping = {
            ResourceType.COMPUTE: "aws_instance",
            ResourceType.STORAGE: "aws_s3_bucket",
            ResourceType.DATABASE: "aws_db_instance",
            ResourceType.NETWORK: "aws_vpc",
        }

        tf_type = type_mapping.get(resource.resource_type, "aws_resource")
        props = json.dumps(resource.properties, indent=2)

        return f'''resource "{tf_type}" "{resource.name}" {{
  # Properties
  {props}

  tags = {json.dumps(resource.tags, indent=2)}
}}'''

    def _to_terraform_gcp(self, resource: CloudResource) -> str:
        """Convert resource to Terraform GCP format."""
        type_mapping = {
            ResourceType.COMPUTE: "google_compute_instance",
            ResourceType.STORAGE: "google_storage_bucket",
            ResourceType.DATABASE: "google_sql_database_instance",
            ResourceType.NETWORK: "google_compute_network",
        }

        tf_type = type_mapping.get(resource.resource_type, "google_resource")
        return f'''resource "{tf_type}" "{resource.name}" {{
  name = "{resource.name}"
  # Properties: {json.dumps(resource.properties)}
}}'''

    def _to_terraform_azure(self, resource: CloudResource) -> str:
        """Convert resource to Terraform Azure format."""
        type_mapping = {
            ResourceType.COMPUTE: "azurerm_virtual_machine",
            ResourceType.STORAGE: "azurerm_storage_account",
            ResourceType.DATABASE: "azurerm_sql_database",
            ResourceType.NETWORK: "azurerm_virtual_network",
        }

        tf_type = type_mapping.get(resource.resource_type, "azurerm_resource")
        return f'''resource "{tf_type}" "{resource.name}" {{
  name     = "{resource.name}"
  location = "{resource.region}"
  # Properties: {json.dumps(resource.properties)}
}}'''


# Global instance
multi_cloud_orchestrator = MultiCloudOrchestrator()
