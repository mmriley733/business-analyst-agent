"""
ETL Pipelines

Extract, Transform, Load pipelines for data processing.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Iterator
from datetime import datetime
from enum import Enum
import asyncio


class SourceType(Enum):
    """Types of data sources."""
    DATABASE = "database"
    FILE = "file"
    API = "api"
    STREAM = "stream"
    DATA_LAKE = "data_lake"


class SinkType(Enum):
    """Types of data sinks."""
    DATABASE = "database"
    FILE = "file"
    DATA_LAKE = "data_lake"
    MESSAGE_QUEUE = "message_queue"
    WEBHOOK = "webhook"


@dataclass
class DataSource:
    """A data source for ETL."""
    name: str
    type: SourceType
    config: Dict[str, Any]

    # Optional extraction settings
    batch_size: int = 1000
    incremental_column: Optional[str] = None
    last_value: Optional[Any] = None

    async def extract(self) -> Iterator[List[Dict[str, Any]]]:
        """Extract data from source in batches."""
        raise NotImplementedError


@dataclass
class DataSink:
    """A data sink for ETL."""
    name: str
    type: SinkType
    config: Dict[str, Any]

    # Write settings
    batch_size: int = 1000
    upsert_key: Optional[str] = None
    mode: str = "append"  # append, overwrite, upsert

    async def load(self, data: List[Dict[str, Any]]) -> int:
        """Load data to sink. Returns records written."""
        raise NotImplementedError


class Transform:
    """Base class for data transformations."""

    def __init__(self, name: str):
        self.name = name

    async def transform(
        self,
        data: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Transform data."""
        raise NotImplementedError


class MapTransform(Transform):
    """Apply a function to each row."""

    def __init__(self, name: str, func: Callable[[Dict], Dict]):
        super().__init__(name)
        self.func = func

    async def transform(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return [self.func(row) for row in data]


class FilterTransform(Transform):
    """Filter rows based on condition."""

    def __init__(self, name: str, condition: Callable[[Dict], bool]):
        super().__init__(name)
        self.condition = condition

    async def transform(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return [row for row in data if self.condition(row)]


class SelectTransform(Transform):
    """Select specific columns."""

    def __init__(self, name: str, columns: List[str]):
        super().__init__(name)
        self.columns = columns

    async def transform(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return [{k: row.get(k) for k in self.columns} for row in data]


class RenameTransform(Transform):
    """Rename columns."""

    def __init__(self, name: str, mapping: Dict[str, str]):
        super().__init__(name)
        self.mapping = mapping

    async def transform(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return [
            {self.mapping.get(k, k): v for k, v in row.items()}
            for row in data
        ]


class TypeTransform(Transform):
    """Cast column types."""

    def __init__(self, name: str, type_mapping: Dict[str, str]):
        super().__init__(name)
        self.type_mapping = type_mapping
        self._type_funcs = {
            "int": int,
            "float": float,
            "str": str,
            "bool": bool,
            "datetime": lambda x: datetime.fromisoformat(x) if isinstance(x, str) else x,
        }

    async def transform(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        result = []
        for row in data:
            new_row = row.copy()
            for col, type_name in self.type_mapping.items():
                if col in new_row and new_row[col] is not None:
                    type_func = self._type_funcs.get(type_name, str)
                    try:
                        new_row[col] = type_func(new_row[col])
                    except (ValueError, TypeError):
                        pass
            result.append(new_row)
        return result


class AggregateTransform(Transform):
    """Aggregate data by groups."""

    def __init__(
        self,
        name: str,
        group_by: List[str],
        aggregations: Dict[str, str]  # column -> agg_func
    ):
        super().__init__(name)
        self.group_by = group_by
        self.aggregations = aggregations

    async def transform(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        groups: Dict[tuple, List[Dict]] = {}

        for row in data:
            key = tuple(row.get(col) for col in self.group_by)
            if key not in groups:
                groups[key] = []
            groups[key].append(row)

        results = []
        for key, rows in groups.items():
            result = dict(zip(self.group_by, key))

            for col, agg_func in self.aggregations.items():
                values = [r.get(col) for r in rows if r.get(col) is not None]

                if agg_func == "count":
                    result[f"{col}"] = len(values)
                elif agg_func == "sum":
                    result[f"{col}"] = sum(values)
                elif agg_func == "avg":
                    result[f"{col}"] = sum(values) / len(values) if values else None
                elif agg_func == "min":
                    result[f"{col}"] = min(values) if values else None
                elif agg_func == "max":
                    result[f"{col}"] = max(values) if values else None
                elif agg_func == "first":
                    result[f"{col}"] = values[0] if values else None
                elif agg_func == "last":
                    result[f"{col}"] = values[-1] if values else None

            results.append(result)

        return results


class JoinTransform(Transform):
    """Join with another dataset."""

    def __init__(
        self,
        name: str,
        right_data: List[Dict[str, Any]],
        left_key: str,
        right_key: str,
        join_type: str = "inner"  # inner, left, right, outer
    ):
        super().__init__(name)
        self.right_data = right_data
        self.left_key = left_key
        self.right_key = right_key
        self.join_type = join_type

        # Index right data
        self._right_index = {}
        for row in right_data:
            key = row.get(right_key)
            if key not in self._right_index:
                self._right_index[key] = []
            self._right_index[key].append(row)

    async def transform(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        results = []

        for left_row in data:
            left_key_value = left_row.get(self.left_key)
            right_matches = self._right_index.get(left_key_value, [])

            if right_matches:
                for right_row in right_matches:
                    merged = {**left_row, **right_row}
                    results.append(merged)
            elif self.join_type in ("left", "outer"):
                results.append(left_row)

        return results


@dataclass
class ETLStep:
    """A step in an ETL pipeline."""
    name: str
    transform: Transform
    error_handling: str = "fail"  # fail, skip, log
    checkpoint: bool = False


@dataclass
class ETLPipelineConfig:
    """Configuration for ETL pipeline."""
    name: str
    description: str = ""
    schedule: Optional[str] = None  # Cron expression
    batch_size: int = 1000
    max_retries: int = 3
    timeout_seconds: int = 3600
    checkpoint_enabled: bool = True


class ETLPipeline:
    """
    ETL Pipeline for data processing.

    Features:
    - Multiple sources and sinks
    - Chained transformations
    - Error handling
    - Checkpointing
    - Incremental processing
    """

    def __init__(
        self,
        config: ETLPipelineConfig,
        source: DataSource,
        sink: DataSink
    ):
        self.config = config
        self.source = source
        self.sink = sink

        self._steps: List[ETLStep] = []
        self._metrics = {
            "records_read": 0,
            "records_written": 0,
            "records_failed": 0,
            "batches_processed": 0,
        }

    def add_step(
        self,
        name: str,
        transform: Transform,
        error_handling: str = "fail",
        checkpoint: bool = False
    ) -> "ETLPipeline":
        """Add a transformation step."""
        self._steps.append(ETLStep(
            name=name,
            transform=transform,
            error_handling=error_handling,
            checkpoint=checkpoint
        ))
        return self

    def map(self, name: str, func: Callable[[Dict], Dict]) -> "ETLPipeline":
        """Add a map transformation."""
        return self.add_step(name, MapTransform(name, func))

    def filter(self, name: str, condition: Callable[[Dict], bool]) -> "ETLPipeline":
        """Add a filter transformation."""
        return self.add_step(name, FilterTransform(name, condition))

    def select(self, name: str, columns: List[str]) -> "ETLPipeline":
        """Add a select transformation."""
        return self.add_step(name, SelectTransform(name, columns))

    def rename(self, name: str, mapping: Dict[str, str]) -> "ETLPipeline":
        """Add a rename transformation."""
        return self.add_step(name, RenameTransform(name, mapping))

    def cast(self, name: str, type_mapping: Dict[str, str]) -> "ETLPipeline":
        """Add a type cast transformation."""
        return self.add_step(name, TypeTransform(name, type_mapping))

    def aggregate(
        self,
        name: str,
        group_by: List[str],
        aggregations: Dict[str, str]
    ) -> "ETLPipeline":
        """Add an aggregation transformation."""
        return self.add_step(name, AggregateTransform(name, group_by, aggregations))

    async def run(self) -> Dict[str, Any]:
        """Run the ETL pipeline."""
        start_time = datetime.now()
        self._reset_metrics()

        try:
            # Extract
            async for batch in self.source.extract():
                self._metrics["records_read"] += len(batch)
                self._metrics["batches_processed"] += 1

                # Transform
                data = batch
                for step in self._steps:
                    try:
                        data = await step.transform.transform(data)
                    except Exception as e:
                        if step.error_handling == "fail":
                            raise
                        elif step.error_handling == "skip":
                            continue
                        # log: continue with empty data
                        data = []

                # Load
                if data:
                    written = await self.sink.load(data)
                    self._metrics["records_written"] += written

            duration = (datetime.now() - start_time).total_seconds()

            return {
                "status": "success",
                "duration_seconds": duration,
                **self._metrics
            }

        except Exception as e:
            return {
                "status": "failed",
                "error": str(e),
                **self._metrics
            }

    def _reset_metrics(self) -> None:
        """Reset pipeline metrics."""
        self._metrics = {
            "records_read": 0,
            "records_written": 0,
            "records_failed": 0,
            "batches_processed": 0,
        }


# Concrete source implementations
class DatabaseSource(DataSource):
    """Database data source."""

    def __init__(
        self,
        name: str,
        connection_string: str,
        query: str,
        batch_size: int = 1000
    ):
        super().__init__(
            name=name,
            type=SourceType.DATABASE,
            config={
                "connection_string": connection_string,
                "query": query,
            },
            batch_size=batch_size
        )

    async def extract(self) -> Iterator[List[Dict[str, Any]]]:
        """Extract data from database."""
        # Would use actual database connection in production
        yield []


class FileSource(DataSource):
    """File data source."""

    def __init__(
        self,
        name: str,
        path: str,
        format: str = "json",
        batch_size: int = 1000
    ):
        super().__init__(
            name=name,
            type=SourceType.FILE,
            config={
                "path": path,
                "format": format,
            },
            batch_size=batch_size
        )

    async def extract(self) -> Iterator[List[Dict[str, Any]]]:
        """Extract data from file."""
        import json

        path = self.config["path"]
        format = self.config["format"]

        with open(path, "r") as f:
            if format == "json":
                data = json.load(f)
                if isinstance(data, list):
                    for i in range(0, len(data), self.batch_size):
                        yield data[i:i + self.batch_size]
                else:
                    yield [data]


# Concrete sink implementations
class DatabaseSink(DataSink):
    """Database data sink."""

    def __init__(
        self,
        name: str,
        connection_string: str,
        table: str,
        batch_size: int = 1000,
        mode: str = "append"
    ):
        super().__init__(
            name=name,
            type=SinkType.DATABASE,
            config={
                "connection_string": connection_string,
                "table": table,
            },
            batch_size=batch_size,
            mode=mode
        )

    async def load(self, data: List[Dict[str, Any]]) -> int:
        """Load data to database."""
        # Would use actual database connection in production
        return len(data)


class FileSink(DataSink):
    """File data sink."""

    def __init__(
        self,
        name: str,
        path: str,
        format: str = "json",
        mode: str = "append"
    ):
        super().__init__(
            name=name,
            type=SinkType.FILE,
            config={
                "path": path,
                "format": format,
            },
            mode=mode
        )

    async def load(self, data: List[Dict[str, Any]]) -> int:
        """Load data to file."""
        import json

        path = self.config["path"]
        format = self.config["format"]

        write_mode = "w" if self.mode == "overwrite" else "a"

        with open(path, write_mode) as f:
            if format == "json":
                json.dump(data, f, indent=2, default=str)
            elif format == "jsonl":
                for row in data:
                    f.write(json.dumps(row, default=str) + "\n")

        return len(data)
