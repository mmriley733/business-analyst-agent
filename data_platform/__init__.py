"""
Data Platform

Data lake, ETL pipelines, analytics, and data governance.
"""

from .lake import (
    DataLake,
    DataLakeConfig,
    DataPartition,
    DataFormat,
)

from .etl import (
    ETLPipeline,
    ETLStep,
    Transform,
    DataSource,
    DataSink,
)

from .analytics import (
    AnalyticsEngine,
    Query,
    Aggregation,
    TimeSeriesAnalyzer,
)

from .governance import (
    DataCatalog,
    DataLineage,
    DataQuality,
    DataClassification,
)

__all__ = [
    # Lake
    "DataLake",
    "DataLakeConfig",
    "DataPartition",
    "DataFormat",
    # ETL
    "ETLPipeline",
    "ETLStep",
    "Transform",
    "DataSource",
    "DataSink",
    # Analytics
    "AnalyticsEngine",
    "Query",
    "Aggregation",
    "TimeSeriesAnalyzer",
    # Governance
    "DataCatalog",
    "DataLineage",
    "DataQuality",
    "DataClassification",
]
