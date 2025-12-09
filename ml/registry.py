"""
Model Registry

Centralized model management, versioning, and deployment tracking.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime
from enum import Enum
import uuid
import hashlib


class ModelStatus(Enum):
    """Status of a model version."""
    DRAFT = "draft"
    STAGING = "staging"
    PRODUCTION = "production"
    ARCHIVED = "archived"
    FAILED = "failed"


class ModelType(Enum):
    """Type of ML model."""
    CLASSIFICATION = "classification"
    REGRESSION = "regression"
    CLUSTERING = "clustering"
    NLP = "nlp"
    EMBEDDING = "embedding"
    GENERATIVE = "generative"
    CUSTOM = "custom"


@dataclass
class ModelMetadata:
    """Metadata for a model."""
    name: str
    description: str = ""
    model_type: ModelType = ModelType.CUSTOM
    framework: str = ""  # pytorch, tensorflow, sklearn, etc.
    tags: List[str] = field(default_factory=list)

    # Input/output schema
    input_schema: Dict[str, Any] = field(default_factory=dict)
    output_schema: Dict[str, Any] = field(default_factory=dict)

    # Performance metrics
    metrics: Dict[str, float] = field(default_factory=dict)

    # Resource requirements
    min_memory_mb: int = 512
    min_cpu_cores: float = 0.5
    gpu_required: bool = False

    # Custom properties
    properties: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "model_type": self.model_type.value,
            "framework": self.framework,
            "tags": self.tags,
            "input_schema": self.input_schema,
            "output_schema": self.output_schema,
            "metrics": self.metrics,
            "min_memory_mb": self.min_memory_mb,
            "min_cpu_cores": self.min_cpu_cores,
            "gpu_required": self.gpu_required,
            "properties": self.properties,
        }


@dataclass
class ModelVersion:
    """A specific version of a model."""
    id: str
    model_id: str
    version: str
    status: ModelStatus = ModelStatus.DRAFT

    # Storage
    artifact_path: str = ""
    artifact_hash: str = ""
    artifact_size_bytes: int = 0

    # Metadata
    metadata: ModelMetadata = field(default_factory=lambda: ModelMetadata(name=""))

    # Timestamps
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    deployed_at: Optional[datetime] = None

    # Training info
    training_job_id: Optional[str] = None
    training_params: Dict[str, Any] = field(default_factory=dict)
    training_metrics: Dict[str, float] = field(default_factory=dict)

    # Lineage
    parent_version: Optional[str] = None
    dataset_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "model_id": self.model_id,
            "version": self.version,
            "status": self.status.value,
            "artifact_path": self.artifact_path,
            "artifact_hash": self.artifact_hash,
            "artifact_size_bytes": self.artifact_size_bytes,
            "metadata": self.metadata.to_dict(),
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "deployed_at": self.deployed_at.isoformat() if self.deployed_at else None,
            "training_job_id": self.training_job_id,
            "training_params": self.training_params,
            "training_metrics": self.training_metrics,
            "parent_version": self.parent_version,
            "dataset_id": self.dataset_id,
        }


@dataclass
class Model:
    """A registered model with multiple versions."""
    id: str
    name: str
    description: str = ""
    owner: Optional[str] = None

    # Versions
    versions: Dict[str, ModelVersion] = field(default_factory=dict)
    latest_version: Optional[str] = None
    production_version: Optional[str] = None

    # Metadata
    tags: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "owner": self.owner,
            "versions": {v: ver.to_dict() for v, ver in self.versions.items()},
            "latest_version": self.latest_version,
            "production_version": self.production_version,
            "tags": self.tags,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }


class ModelRegistry:
    """
    Central registry for ML models.

    Features:
    - Model versioning
    - Artifact storage
    - Deployment tracking
    - Model lineage
    """

    def __init__(self, storage_backend=None, db_pool=None):
        self.storage = storage_backend
        self.db = db_pool
        self._models: Dict[str, Model] = {}

    async def register_model(
        self,
        name: str,
        description: str = "",
        owner: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> Model:
        """Register a new model."""
        model_id = str(uuid.uuid4())

        model = Model(
            id=model_id,
            name=name,
            description=description,
            owner=owner,
            tags=tags or []
        )

        self._models[model_id] = model
        await self._save_model(model)

        return model

    async def get_model(self, model_id: str) -> Optional[Model]:
        """Get a model by ID."""
        return self._models.get(model_id)

    async def get_model_by_name(self, name: str) -> Optional[Model]:
        """Get a model by name."""
        for model in self._models.values():
            if model.name == name:
                return model
        return None

    async def list_models(
        self,
        tags: Optional[List[str]] = None,
        owner: Optional[str] = None,
        limit: int = 100
    ) -> List[Model]:
        """List models with optional filters."""
        results = []

        for model in self._models.values():
            if tags and not any(t in model.tags for t in tags):
                continue
            if owner and model.owner != owner:
                continue

            results.append(model)

            if len(results) >= limit:
                break

        return results

    async def create_version(
        self,
        model_id: str,
        version: str,
        artifact_data: bytes,
        metadata: ModelMetadata,
        training_params: Optional[Dict[str, Any]] = None,
        training_metrics: Optional[Dict[str, float]] = None,
        parent_version: Optional[str] = None
    ) -> ModelVersion:
        """Create a new model version."""
        model = self._models.get(model_id)
        if not model:
            raise ValueError(f"Model not found: {model_id}")

        if version in model.versions:
            raise ValueError(f"Version already exists: {version}")

        version_id = str(uuid.uuid4())

        # Store artifact
        artifact_hash = hashlib.sha256(artifact_data).hexdigest()
        artifact_path = f"models/{model_id}/{version}/{artifact_hash}"

        if self.storage:
            await self.storage.upload(artifact_path, artifact_data)

        model_version = ModelVersion(
            id=version_id,
            model_id=model_id,
            version=version,
            artifact_path=artifact_path,
            artifact_hash=artifact_hash,
            artifact_size_bytes=len(artifact_data),
            metadata=metadata,
            training_params=training_params or {},
            training_metrics=training_metrics or {},
            parent_version=parent_version
        )

        model.versions[version] = model_version
        model.latest_version = version
        model.updated_at = datetime.now()

        await self._save_model(model)

        return model_version

    async def get_version(
        self,
        model_id: str,
        version: str
    ) -> Optional[ModelVersion]:
        """Get a specific model version."""
        model = self._models.get(model_id)
        if not model:
            return None
        return model.versions.get(version)

    async def promote_version(
        self,
        model_id: str,
        version: str,
        target_status: ModelStatus
    ) -> ModelVersion:
        """Promote a version to a new status."""
        model = self._models.get(model_id)
        if not model:
            raise ValueError(f"Model not found: {model_id}")

        model_version = model.versions.get(version)
        if not model_version:
            raise ValueError(f"Version not found: {version}")

        # Update status
        old_status = model_version.status
        model_version.status = target_status
        model_version.updated_at = datetime.now()

        if target_status == ModelStatus.PRODUCTION:
            # Demote current production version
            if model.production_version and model.production_version != version:
                old_prod = model.versions.get(model.production_version)
                if old_prod:
                    old_prod.status = ModelStatus.ARCHIVED

            model.production_version = version
            model_version.deployed_at = datetime.now()

        model.updated_at = datetime.now()
        await self._save_model(model)

        return model_version

    async def load_artifact(
        self,
        model_id: str,
        version: str
    ) -> bytes:
        """Load model artifact."""
        model_version = await self.get_version(model_id, version)
        if not model_version:
            raise ValueError(f"Version not found: {model_id}/{version}")

        if self.storage:
            return await self.storage.download(model_version.artifact_path)

        raise ValueError("No storage backend configured")

    async def delete_version(
        self,
        model_id: str,
        version: str
    ) -> bool:
        """Delete a model version."""
        model = self._models.get(model_id)
        if not model:
            return False

        model_version = model.versions.get(version)
        if not model_version:
            return False

        # Don't allow deleting production version
        if model_version.status == ModelStatus.PRODUCTION:
            raise ValueError("Cannot delete production version")

        # Delete artifact
        if self.storage:
            await self.storage.delete(model_version.artifact_path)

        del model.versions[version]

        # Update latest version
        if model.latest_version == version:
            versions = sorted(model.versions.keys(), reverse=True)
            model.latest_version = versions[0] if versions else None

        model.updated_at = datetime.now()
        await self._save_model(model)

        return True

    async def compare_versions(
        self,
        model_id: str,
        version_a: str,
        version_b: str
    ) -> Dict[str, Any]:
        """Compare two model versions."""
        model = self._models.get(model_id)
        if not model:
            raise ValueError(f"Model not found: {model_id}")

        va = model.versions.get(version_a)
        vb = model.versions.get(version_b)

        if not va or not vb:
            raise ValueError("Version not found")

        # Compare metrics
        metric_diff = {}
        all_metrics = set(va.training_metrics.keys()) | set(vb.training_metrics.keys())

        for metric in all_metrics:
            val_a = va.training_metrics.get(metric, 0)
            val_b = vb.training_metrics.get(metric, 0)
            metric_diff[metric] = {
                "version_a": val_a,
                "version_b": val_b,
                "difference": val_b - val_a,
                "percent_change": ((val_b - val_a) / val_a * 100) if val_a != 0 else 0
            }

        return {
            "version_a": version_a,
            "version_b": version_b,
            "metric_comparison": metric_diff,
            "size_difference": vb.artifact_size_bytes - va.artifact_size_bytes,
            "created_difference_hours": (vb.created_at - va.created_at).total_seconds() / 3600,
        }

    async def _save_model(self, model: Model) -> None:
        """Save model to database."""
        if self.db:
            import json
            async with self.db.acquire() as conn:
                await conn.execute('''
                    INSERT INTO ml_models (id, name, data, updated_at)
                    VALUES ($1, $2, $3, $4)
                    ON CONFLICT (id) DO UPDATE SET
                        name = EXCLUDED.name,
                        data = EXCLUDED.data,
                        updated_at = EXCLUDED.updated_at
                ''', model.id, model.name, json.dumps(model.to_dict()), datetime.now())


# Global registry
model_registry = ModelRegistry()
