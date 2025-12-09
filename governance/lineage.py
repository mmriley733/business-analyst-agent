"""
Data Lineage Tracking

Track data flow, transformations, and quality
across the data pipeline.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Set, Tuple
from enum import Enum
from datetime import datetime
import uuid


class AssetType(Enum):
    """Data asset types."""
    DATABASE = "database"
    TABLE = "table"
    VIEW = "view"
    COLUMN = "column"
    FILE = "file"
    API = "api"
    STREAM = "stream"
    DASHBOARD = "dashboard"
    REPORT = "report"
    MODEL = "model"
    DATASET = "dataset"


class TransformationType(Enum):
    """Data transformation types."""
    ETL = "etl"
    AGGREGATION = "aggregation"
    FILTERING = "filtering"
    JOINING = "joining"
    MAPPING = "mapping"
    ENRICHMENT = "enrichment"
    CLEANING = "cleaning"
    MASKING = "masking"
    ANONYMIZATION = "anonymization"
    ENCRYPTION = "encryption"
    CUSTOM = "custom"


class QualityDimension(Enum):
    """Data quality dimensions."""
    COMPLETENESS = "completeness"
    ACCURACY = "accuracy"
    CONSISTENCY = "consistency"
    TIMELINESS = "timeliness"
    UNIQUENESS = "uniqueness"
    VALIDITY = "validity"


@dataclass
class DataAsset:
    """Data asset in the lineage graph."""
    id: str
    name: str
    asset_type: AssetType
    description: Optional[str] = None
    location: Optional[str] = None  # URI, path, or connection string
    schema: Optional[Dict[str, Any]] = None
    owner: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    classification: Optional[str] = None  # PII, confidential, public, etc.
    quality_score: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "asset_type": self.asset_type.value,
            "description": self.description,
            "location": self.location,
            "owner": self.owner,
            "tags": self.tags,
            "classification": self.classification,
            "quality_score": self.quality_score,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }


@dataclass
class DataTransformation:
    """Data transformation between assets."""
    id: str
    name: str
    transformation_type: TransformationType
    source_assets: List[str]  # Asset IDs
    target_assets: List[str]  # Asset IDs
    description: Optional[str] = None
    logic: Optional[str] = None  # SQL, code, or description
    schedule: Optional[str] = None  # Cron expression
    owner: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    last_run: Optional[datetime] = None
    last_status: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "transformation_type": self.transformation_type.value,
            "source_assets": self.source_assets,
            "target_assets": self.target_assets,
            "description": self.description,
            "owner": self.owner,
            "last_run": self.last_run.isoformat() if self.last_run else None,
            "last_status": self.last_status
        }


@dataclass
class DataFlow:
    """Record of data flowing between assets."""
    id: str
    source_asset: str
    target_asset: str
    transformation_id: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)
    record_count: Optional[int] = None
    byte_count: Optional[int] = None
    duration_seconds: Optional[float] = None
    status: str = "success"
    error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "source_asset": self.source_asset,
            "target_asset": self.target_asset,
            "transformation_id": self.transformation_id,
            "timestamp": self.timestamp.isoformat(),
            "record_count": self.record_count,
            "byte_count": self.byte_count,
            "status": self.status
        }


@dataclass
class DataQualityMetric:
    """Data quality measurement."""
    id: str
    asset_id: str
    dimension: QualityDimension
    value: float  # 0-100
    timestamp: datetime = field(default_factory=datetime.now)
    details: Dict[str, Any] = field(default_factory=dict)
    threshold: float = 95.0
    passed: bool = True

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "asset_id": self.asset_id,
            "dimension": self.dimension.value,
            "value": self.value,
            "timestamp": self.timestamp.isoformat(),
            "threshold": self.threshold,
            "passed": self.passed
        }


class LineageGraph:
    """Graph representation of data lineage."""

    def __init__(self):
        self.assets: Dict[str, DataAsset] = {}
        self.transformations: Dict[str, DataTransformation] = {}
        self.edges: List[Tuple[str, str, Optional[str]]] = []  # (source, target, transform_id)

    def add_asset(self, asset: DataAsset) -> None:
        """Add asset to graph."""
        self.assets[asset.id] = asset

    def add_transformation(self, transformation: DataTransformation) -> None:
        """Add transformation and create edges."""
        self.transformations[transformation.id] = transformation

        for source in transformation.source_assets:
            for target in transformation.target_assets:
                self.edges.append((source, target, transformation.id))

    def add_edge(
        self,
        source_id: str,
        target_id: str,
        transformation_id: Optional[str] = None
    ) -> None:
        """Add direct edge between assets."""
        self.edges.append((source_id, target_id, transformation_id))

    def get_upstream(
        self,
        asset_id: str,
        depth: int = -1
    ) -> Set[str]:
        """Get upstream assets (data sources)."""
        result = set()
        to_visit = [(asset_id, 0)]
        visited = set()

        while to_visit:
            current, current_depth = to_visit.pop(0)
            if current in visited:
                continue
            if depth >= 0 and current_depth > depth:
                continue

            visited.add(current)

            for source, target, _ in self.edges:
                if target == current and source not in visited:
                    result.add(source)
                    to_visit.append((source, current_depth + 1))

        return result

    def get_downstream(
        self,
        asset_id: str,
        depth: int = -1
    ) -> Set[str]:
        """Get downstream assets (data consumers)."""
        result = set()
        to_visit = [(asset_id, 0)]
        visited = set()

        while to_visit:
            current, current_depth = to_visit.pop(0)
            if current in visited:
                continue
            if depth >= 0 and current_depth > depth:
                continue

            visited.add(current)

            for source, target, _ in self.edges:
                if source == current and target not in visited:
                    result.add(target)
                    to_visit.append((target, current_depth + 1))

        return result

    def get_path(
        self,
        source_id: str,
        target_id: str
    ) -> List[List[str]]:
        """Find all paths between two assets."""
        all_paths = []

        def dfs(current: str, target: str, path: List[str]) -> None:
            if current == target:
                all_paths.append(path.copy())
                return

            for src, tgt, _ in self.edges:
                if src == current and tgt not in path:
                    path.append(tgt)
                    dfs(tgt, target, path)
                    path.pop()

        dfs(source_id, target_id, [source_id])
        return all_paths

    def get_statistics(self) -> Dict[str, Any]:
        """Get graph statistics."""
        return {
            "total_assets": len(self.assets),
            "total_transformations": len(self.transformations),
            "total_edges": len(self.edges),
            "assets_by_type": self._count_by_asset_type(),
            "transformations_by_type": self._count_by_transformation_type()
        }

    def _count_by_asset_type(self) -> Dict[str, int]:
        """Count assets by type."""
        counts = {}
        for asset in self.assets.values():
            type_name = asset.asset_type.value
            counts[type_name] = counts.get(type_name, 0) + 1
        return counts

    def _count_by_transformation_type(self) -> Dict[str, int]:
        """Count transformations by type."""
        counts = {}
        for trans in self.transformations.values():
            type_name = trans.transformation_type.value
            counts[type_name] = counts.get(type_name, 0) + 1
        return counts

    def to_dict(self) -> Dict[str, Any]:
        """Export graph as dictionary."""
        return {
            "assets": {id: a.to_dict() for id, a in self.assets.items()},
            "transformations": {id: t.to_dict() for id, t in self.transformations.items()},
            "edges": [
                {"source": s, "target": t, "transformation": tr}
                for s, t, tr in self.edges
            ]
        }


class DataLineageTracker:
    """
    Data lineage tracking system.

    Tracks data assets, transformations, flows,
    and quality metrics.
    """

    def __init__(self):
        self.graph = LineageGraph()
        self.flows: List[DataFlow] = []
        self.quality_metrics: Dict[str, List[DataQualityMetric]] = {}

    # Asset Management
    def register_asset(
        self,
        name: str,
        asset_type: AssetType,
        **kwargs
    ) -> DataAsset:
        """Register a data asset."""
        asset = DataAsset(
            id=f"asset-{uuid.uuid4().hex[:8]}",
            name=name,
            asset_type=asset_type,
            **kwargs
        )
        self.graph.add_asset(asset)
        return asset

    def update_asset(
        self,
        asset_id: str,
        **updates
    ) -> Optional[DataAsset]:
        """Update asset properties."""
        if asset_id not in self.graph.assets:
            return None

        asset = self.graph.assets[asset_id]
        for key, value in updates.items():
            if hasattr(asset, key):
                setattr(asset, key, value)
        asset.updated_at = datetime.now()

        return asset

    def get_asset(self, asset_id: str) -> Optional[DataAsset]:
        """Get asset by ID."""
        return self.graph.assets.get(asset_id)

    def search_assets(
        self,
        name: Optional[str] = None,
        asset_type: Optional[AssetType] = None,
        tags: Optional[List[str]] = None,
        classification: Optional[str] = None
    ) -> List[DataAsset]:
        """Search for assets."""
        results = list(self.graph.assets.values())

        if name:
            results = [a for a in results if name.lower() in a.name.lower()]
        if asset_type:
            results = [a for a in results if a.asset_type == asset_type]
        if tags:
            results = [a for a in results if any(t in a.tags for t in tags)]
        if classification:
            results = [a for a in results if a.classification == classification]

        return results

    # Transformation Management
    def register_transformation(
        self,
        name: str,
        transformation_type: TransformationType,
        source_assets: List[str],
        target_assets: List[str],
        **kwargs
    ) -> DataTransformation:
        """Register a data transformation."""
        transformation = DataTransformation(
            id=f"trans-{uuid.uuid4().hex[:8]}",
            name=name,
            transformation_type=transformation_type,
            source_assets=source_assets,
            target_assets=target_assets,
            **kwargs
        )
        self.graph.add_transformation(transformation)
        return transformation

    def record_transformation_run(
        self,
        transformation_id: str,
        status: str,
        record_count: Optional[int] = None,
        duration_seconds: Optional[float] = None
    ) -> None:
        """Record a transformation run."""
        if transformation_id not in self.graph.transformations:
            return

        trans = self.graph.transformations[transformation_id]
        trans.last_run = datetime.now()
        trans.last_status = status

        # Create data flow records
        for source in trans.source_assets:
            for target in trans.target_assets:
                flow = DataFlow(
                    id=f"flow-{uuid.uuid4().hex[:8]}",
                    source_asset=source,
                    target_asset=target,
                    transformation_id=transformation_id,
                    record_count=record_count,
                    duration_seconds=duration_seconds,
                    status=status
                )
                self.flows.append(flow)

    # Data Flow Tracking
    def record_flow(
        self,
        source_asset: str,
        target_asset: str,
        record_count: Optional[int] = None,
        byte_count: Optional[int] = None,
        transformation_id: Optional[str] = None,
        status: str = "success"
    ) -> DataFlow:
        """Record data flow between assets."""
        flow = DataFlow(
            id=f"flow-{uuid.uuid4().hex[:8]}",
            source_asset=source_asset,
            target_asset=target_asset,
            transformation_id=transformation_id,
            record_count=record_count,
            byte_count=byte_count,
            status=status
        )
        self.flows.append(flow)

        # Ensure edge exists
        edge_exists = any(
            s == source_asset and t == target_asset
            for s, t, _ in self.graph.edges
        )
        if not edge_exists:
            self.graph.add_edge(source_asset, target_asset, transformation_id)

        return flow

    def get_recent_flows(
        self,
        asset_id: Optional[str] = None,
        limit: int = 100
    ) -> List[DataFlow]:
        """Get recent data flows."""
        flows = self.flows

        if asset_id:
            flows = [
                f for f in flows
                if f.source_asset == asset_id or f.target_asset == asset_id
            ]

        return sorted(flows, key=lambda f: f.timestamp, reverse=True)[:limit]

    # Data Quality
    def record_quality_metric(
        self,
        asset_id: str,
        dimension: QualityDimension,
        value: float,
        threshold: float = 95.0,
        details: Optional[Dict[str, Any]] = None
    ) -> DataQualityMetric:
        """Record quality metric for an asset."""
        metric = DataQualityMetric(
            id=f"metric-{uuid.uuid4().hex[:8]}",
            asset_id=asset_id,
            dimension=dimension,
            value=value,
            threshold=threshold,
            passed=value >= threshold,
            details=details or {}
        )

        if asset_id not in self.quality_metrics:
            self.quality_metrics[asset_id] = []
        self.quality_metrics[asset_id].append(metric)

        # Update asset quality score
        if asset_id in self.graph.assets:
            recent_metrics = self.quality_metrics[asset_id][-10:]
            avg_score = sum(m.value for m in recent_metrics) / len(recent_metrics)
            self.graph.assets[asset_id].quality_score = avg_score

        return metric

    def get_quality_metrics(
        self,
        asset_id: str,
        dimension: Optional[QualityDimension] = None,
        limit: int = 100
    ) -> List[DataQualityMetric]:
        """Get quality metrics for an asset."""
        if asset_id not in self.quality_metrics:
            return []

        metrics = self.quality_metrics[asset_id]

        if dimension:
            metrics = [m for m in metrics if m.dimension == dimension]

        return sorted(metrics, key=lambda m: m.timestamp, reverse=True)[:limit]

    def get_quality_summary(
        self,
        asset_id: str
    ) -> Dict[str, Any]:
        """Get quality summary for an asset."""
        if asset_id not in self.quality_metrics:
            return {"error": "No metrics found"}

        metrics = self.quality_metrics[asset_id]

        # Latest value per dimension
        latest = {}
        for metric in reversed(metrics):
            if metric.dimension.value not in latest:
                latest[metric.dimension.value] = metric.to_dict()

        # Calculate overall score
        scores = [m["value"] for m in latest.values()]
        overall = sum(scores) / len(scores) if scores else 0

        return {
            "asset_id": asset_id,
            "overall_score": overall,
            "dimensions": latest,
            "total_metrics": len(metrics)
        }

    # Lineage Analysis
    def get_lineage(
        self,
        asset_id: str,
        direction: str = "both",
        depth: int = -1
    ) -> Dict[str, Any]:
        """Get lineage for an asset."""
        result = {
            "asset_id": asset_id,
            "asset": self.graph.assets.get(asset_id),
            "upstream": [],
            "downstream": []
        }

        if direction in ["upstream", "both"]:
            upstream_ids = self.graph.get_upstream(asset_id, depth)
            result["upstream"] = [
                self.graph.assets[id].to_dict()
                for id in upstream_ids
                if id in self.graph.assets
            ]

        if direction in ["downstream", "both"]:
            downstream_ids = self.graph.get_downstream(asset_id, depth)
            result["downstream"] = [
                self.graph.assets[id].to_dict()
                for id in downstream_ids
                if id in self.graph.assets
            ]

        return result

    def get_impact_analysis(
        self,
        asset_id: str
    ) -> Dict[str, Any]:
        """Analyze impact of changes to an asset."""
        downstream = self.graph.get_downstream(asset_id)

        impacted_assets = []
        impacted_transformations = set()

        for asset_id in downstream:
            if asset_id in self.graph.assets:
                impacted_assets.append(self.graph.assets[asset_id].to_dict())

        # Find affected transformations
        for trans in self.graph.transformations.values():
            if asset_id in trans.source_assets:
                impacted_transformations.add(trans.id)

        return {
            "source_asset": asset_id,
            "impacted_assets_count": len(impacted_assets),
            "impacted_assets": impacted_assets,
            "impacted_transformations": list(impacted_transformations)
        }

    def find_data_path(
        self,
        source_id: str,
        target_id: str
    ) -> Dict[str, Any]:
        """Find data path between two assets."""
        paths = self.graph.get_path(source_id, target_id)

        detailed_paths = []
        for path in paths:
            detailed_path = []
            for i, asset_id in enumerate(path):
                asset = self.graph.assets.get(asset_id)
                if asset:
                    step = {
                        "asset": asset.to_dict(),
                        "transformation": None
                    }

                    # Find transformation to next asset
                    if i < len(path) - 1:
                        next_id = path[i + 1]
                        for src, tgt, trans_id in self.graph.edges:
                            if src == asset_id and tgt == next_id and trans_id:
                                step["transformation"] = self.graph.transformations.get(trans_id)
                                break

                    detailed_path.append(step)

            detailed_paths.append(detailed_path)

        return {
            "source": source_id,
            "target": target_id,
            "paths_found": len(paths),
            "paths": detailed_paths
        }

    # Reporting
    def generate_lineage_report(self) -> Dict[str, Any]:
        """Generate comprehensive lineage report."""
        stats = self.graph.get_statistics()

        # Quality overview
        quality_overview = {}
        for asset_id in self.graph.assets:
            summary = self.get_quality_summary(asset_id)
            if "overall_score" in summary:
                quality_overview[asset_id] = summary["overall_score"]

        # Data flow volume
        recent_flows = self.get_recent_flows(limit=1000)
        total_records = sum(f.record_count or 0 for f in recent_flows)
        total_bytes = sum(f.byte_count or 0 for f in recent_flows)

        return {
            "generated_at": datetime.now().isoformat(),
            "statistics": stats,
            "quality": {
                "assets_with_metrics": len(quality_overview),
                "average_quality_score": sum(quality_overview.values()) / len(quality_overview) if quality_overview else 0,
                "assets_below_threshold": len([s for s in quality_overview.values() if s < 95])
            },
            "data_flow": {
                "recent_flows": len(recent_flows),
                "total_records_processed": total_records,
                "total_bytes_processed": total_bytes,
                "failed_flows": len([f for f in recent_flows if f.status != "success"])
            }
        }
