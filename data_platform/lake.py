"""
Data Lake

Scalable data storage with partitioning and format support.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Iterator
from datetime import datetime, date
from enum import Enum
import json
import os


class DataFormat(Enum):
    """Supported data formats."""
    JSON = "json"
    PARQUET = "parquet"
    CSV = "csv"
    AVRO = "avro"
    ORC = "orc"


class CompressionType(Enum):
    """Compression types."""
    NONE = "none"
    GZIP = "gzip"
    SNAPPY = "snappy"
    LZ4 = "lz4"
    ZSTD = "zstd"


@dataclass
class DataPartition:
    """A partition in the data lake."""
    keys: Dict[str, Any]      # Partition key values
    path: str                 # Storage path
    size_bytes: int = 0
    record_count: int = 0
    created_at: datetime = field(default_factory=datetime.now)
    last_modified: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "keys": self.keys,
            "path": self.path,
            "size_bytes": self.size_bytes,
            "record_count": self.record_count,
            "created_at": self.created_at.isoformat(),
            "last_modified": self.last_modified.isoformat(),
        }


@dataclass
class DataLakeConfig:
    """Configuration for data lake."""
    base_path: str
    default_format: DataFormat = DataFormat.PARQUET
    compression: CompressionType = CompressionType.SNAPPY
    partition_columns: List[str] = field(default_factory=list)
    max_partition_size_mb: int = 256
    enable_versioning: bool = True
    retention_days: int = 365


@dataclass
class TableSchema:
    """Schema for a data lake table."""
    name: str
    columns: Dict[str, str]           # column_name -> type
    partition_columns: List[str] = field(default_factory=list)
    description: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


class DataLake:
    """
    Data lake storage system.

    Features:
    - Partitioned storage
    - Multiple formats
    - Schema management
    - Data versioning
    """

    def __init__(
        self,
        config: DataLakeConfig,
        storage_backend=None  # S3, GCS, Azure Blob, or local
    ):
        self.config = config
        self.storage = storage_backend

        self._tables: Dict[str, TableSchema] = {}
        self._partitions: Dict[str, List[DataPartition]] = {}

    async def create_table(
        self,
        name: str,
        schema: Dict[str, str],
        partition_columns: Optional[List[str]] = None,
        description: str = ""
    ) -> TableSchema:
        """Create a new table in the data lake."""
        table = TableSchema(
            name=name,
            columns=schema,
            partition_columns=partition_columns or self.config.partition_columns,
            description=description
        )

        self._tables[name] = table
        self._partitions[name] = []

        # Create table directory
        table_path = os.path.join(self.config.base_path, name)
        await self._ensure_path(table_path)

        return table

    async def drop_table(self, name: str) -> bool:
        """Drop a table from the data lake."""
        if name not in self._tables:
            return False

        # Remove data
        table_path = os.path.join(self.config.base_path, name)
        await self._remove_path(table_path)

        del self._tables[name]
        del self._partitions[name]

        return True

    async def write(
        self,
        table_name: str,
        data: List[Dict[str, Any]],
        partition_values: Optional[Dict[str, Any]] = None
    ) -> DataPartition:
        """Write data to a table."""
        table = self._tables.get(table_name)
        if not table:
            raise ValueError(f"Table not found: {table_name}")

        # Determine partition
        if partition_values is None:
            partition_values = self._extract_partition_values(data, table.partition_columns)

        partition_path = self._build_partition_path(table_name, partition_values)

        # Serialize data
        content = self._serialize(data, self.config.default_format)

        # Write to storage
        file_name = f"data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{self.config.default_format.value}"
        full_path = os.path.join(partition_path, file_name)

        await self._write_file(full_path, content)

        # Create partition record
        partition = DataPartition(
            keys=partition_values,
            path=full_path,
            size_bytes=len(content),
            record_count=len(data)
        )

        self._partitions[table_name].append(partition)

        return partition

    async def read(
        self,
        table_name: str,
        partition_filter: Optional[Dict[str, Any]] = None,
        columns: Optional[List[str]] = None,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Read data from a table."""
        table = self._tables.get(table_name)
        if not table:
            raise ValueError(f"Table not found: {table_name}")

        # Find matching partitions
        partitions = self._filter_partitions(table_name, partition_filter)

        results = []
        for partition in partitions:
            content = await self._read_file(partition.path)
            data = self._deserialize(content, self.config.default_format)

            # Filter columns
            if columns:
                data = [{k: v for k, v in row.items() if k in columns} for row in data]

            results.extend(data)

            if limit and len(results) >= limit:
                results = results[:limit]
                break

        return results

    async def query(
        self,
        table_name: str,
        filters: Optional[Dict[str, Any]] = None,
        aggregations: Optional[Dict[str, str]] = None,
        group_by: Optional[List[str]] = None,
        order_by: Optional[List[str]] = None,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Query data with filtering and aggregation."""
        # Read base data
        data = await self.read(table_name, limit=limit * 10 if limit else None)

        # Apply filters
        if filters:
            data = [row for row in data if self._matches_filters(row, filters)]

        # Apply aggregations
        if aggregations and group_by:
            data = self._aggregate(data, group_by, aggregations)

        # Apply ordering
        if order_by:
            for col in reversed(order_by):
                reverse = col.startswith("-")
                col_name = col[1:] if reverse else col
                data.sort(key=lambda x: x.get(col_name, ""), reverse=reverse)

        # Apply limit
        if limit:
            data = data[:limit]

        return data

    async def get_partitions(
        self,
        table_name: str,
        partition_filter: Optional[Dict[str, Any]] = None
    ) -> List[DataPartition]:
        """Get partitions for a table."""
        return self._filter_partitions(table_name, partition_filter)

    async def compact(self, table_name: str, partition_values: Dict[str, Any]) -> DataPartition:
        """Compact multiple partition files into one."""
        partitions = self._filter_partitions(table_name, partition_values)

        # Read all data
        all_data = []
        for partition in partitions:
            content = await self._read_file(partition.path)
            data = self._deserialize(content, self.config.default_format)
            all_data.extend(data)

        # Write compacted file
        new_partition = await self.write(table_name, all_data, partition_values)

        # Remove old partitions
        for partition in partitions:
            await self._remove_path(partition.path)
            self._partitions[table_name].remove(partition)

        return new_partition

    async def get_stats(self, table_name: str) -> Dict[str, Any]:
        """Get statistics for a table."""
        if table_name not in self._tables:
            return {}

        partitions = self._partitions.get(table_name, [])

        return {
            "table_name": table_name,
            "partition_count": len(partitions),
            "total_size_bytes": sum(p.size_bytes for p in partitions),
            "total_records": sum(p.record_count for p in partitions),
            "partition_columns": self._tables[table_name].partition_columns,
            "oldest_partition": min((p.created_at for p in partitions), default=None),
            "newest_partition": max((p.last_modified for p in partitions), default=None),
        }

    def _extract_partition_values(
        self,
        data: List[Dict[str, Any]],
        partition_columns: List[str]
    ) -> Dict[str, Any]:
        """Extract partition values from first row."""
        if not data or not partition_columns:
            return {}

        return {col: data[0].get(col) for col in partition_columns}

    def _build_partition_path(
        self,
        table_name: str,
        partition_values: Dict[str, Any]
    ) -> str:
        """Build partition path."""
        parts = [self.config.base_path, table_name]

        for key, value in sorted(partition_values.items()):
            parts.append(f"{key}={value}")

        return os.path.join(*parts)

    def _filter_partitions(
        self,
        table_name: str,
        partition_filter: Optional[Dict[str, Any]]
    ) -> List[DataPartition]:
        """Filter partitions by key values."""
        partitions = self._partitions.get(table_name, [])

        if not partition_filter:
            return partitions

        return [
            p for p in partitions
            if all(p.keys.get(k) == v for k, v in partition_filter.items())
        ]

    def _matches_filters(self, row: Dict[str, Any], filters: Dict[str, Any]) -> bool:
        """Check if row matches filters."""
        for key, value in filters.items():
            row_value = row.get(key)

            if isinstance(value, dict):
                # Complex filter
                if "$gt" in value and not row_value > value["$gt"]:
                    return False
                if "$gte" in value and not row_value >= value["$gte"]:
                    return False
                if "$lt" in value and not row_value < value["$lt"]:
                    return False
                if "$lte" in value and not row_value <= value["$lte"]:
                    return False
                if "$ne" in value and row_value == value["$ne"]:
                    return False
                if "$in" in value and row_value not in value["$in"]:
                    return False
            elif row_value != value:
                return False

        return True

    def _aggregate(
        self,
        data: List[Dict[str, Any]],
        group_by: List[str],
        aggregations: Dict[str, str]
    ) -> List[Dict[str, Any]]:
        """Apply aggregations."""
        groups: Dict[tuple, List[Dict]] = {}

        # Group data
        for row in data:
            key = tuple(row.get(col) for col in group_by)
            if key not in groups:
                groups[key] = []
            groups[key].append(row)

        # Apply aggregations
        results = []
        for key, rows in groups.items():
            result = dict(zip(group_by, key))

            for col, agg_func in aggregations.items():
                values = [r.get(col) for r in rows if r.get(col) is not None]

                if agg_func == "count":
                    result[f"{col}_count"] = len(values)
                elif agg_func == "sum":
                    result[f"{col}_sum"] = sum(values)
                elif agg_func == "avg":
                    result[f"{col}_avg"] = sum(values) / len(values) if values else 0
                elif agg_func == "min":
                    result[f"{col}_min"] = min(values) if values else None
                elif agg_func == "max":
                    result[f"{col}_max"] = max(values) if values else None

            results.append(result)

        return results

    def _serialize(self, data: List[Dict[str, Any]], format: DataFormat) -> bytes:
        """Serialize data to bytes."""
        if format == DataFormat.JSON:
            return json.dumps(data).encode()
        elif format == DataFormat.CSV:
            import csv
            import io
            output = io.StringIO()
            if data:
                writer = csv.DictWriter(output, fieldnames=data[0].keys())
                writer.writeheader()
                writer.writerows(data)
            return output.getvalue().encode()
        else:
            # For production, use proper parquet/avro/orc libraries
            return json.dumps(data).encode()

    def _deserialize(self, content: bytes, format: DataFormat) -> List[Dict[str, Any]]:
        """Deserialize bytes to data."""
        if format == DataFormat.JSON:
            return json.loads(content)
        elif format == DataFormat.CSV:
            import csv
            import io
            reader = csv.DictReader(io.StringIO(content.decode()))
            return list(reader)
        else:
            return json.loads(content)

    async def _ensure_path(self, path: str) -> None:
        """Ensure directory exists."""
        os.makedirs(path, exist_ok=True)

    async def _remove_path(self, path: str) -> None:
        """Remove file or directory."""
        import shutil
        if os.path.isdir(path):
            shutil.rmtree(path)
        elif os.path.exists(path):
            os.remove(path)

    async def _write_file(self, path: str, content: bytes) -> None:
        """Write content to file."""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(content)

    async def _read_file(self, path: str) -> bytes:
        """Read content from file."""
        with open(path, "rb") as f:
            return f.read()
