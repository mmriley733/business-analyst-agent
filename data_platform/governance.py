"""
Data Governance

Data catalog, lineage tracking, quality rules, and classification.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Set
from datetime import datetime
from enum import Enum
import uuid


class DataClassificationLevel(Enum):
    """Data classification levels."""
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"
    PII = "pii"
    PHI = "phi"  # Protected Health Information
    PCI = "pci"  # Payment Card Industry


class QualityRuleType(Enum):
    """Types of data quality rules."""
    NOT_NULL = "not_null"
    UNIQUE = "unique"
    RANGE = "range"
    REGEX = "regex"
    REFERENTIAL = "referential"
    CUSTOM = "custom"


@dataclass
class ColumnMetadata:
    """Metadata for a column."""
    name: str
    data_type: str
    description: str = ""
    is_nullable: bool = True
    is_primary_key: bool = False
    classification: Optional[DataClassificationLevel] = None
    tags: List[str] = field(default_factory=list)
    statistics: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TableMetadata:
    """Metadata for a table/dataset."""
    id: str
    name: str
    schema_name: str = "default"
    description: str = ""
    owner: Optional[str] = None
    columns: List[ColumnMetadata] = field(default_factory=list)
    classification: DataClassificationLevel = DataClassificationLevel.INTERNAL
    tags: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    row_count: int = 0
    size_bytes: int = 0
    location: str = ""
    format: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "schema_name": self.schema_name,
            "description": self.description,
            "owner": self.owner,
            "columns": [
                {
                    "name": c.name,
                    "data_type": c.data_type,
                    "description": c.description,
                    "classification": c.classification.value if c.classification else None,
                }
                for c in self.columns
            ],
            "classification": self.classification.value,
            "tags": self.tags,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "row_count": self.row_count,
            "size_bytes": self.size_bytes,
        }


class DataCatalog:
    """
    Data catalog for metadata management.

    Features:
    - Asset registration
    - Search and discovery
    - Metadata management
    - Tag management
    """

    def __init__(self, db_pool=None):
        self.db = db_pool
        self._tables: Dict[str, TableMetadata] = {}
        self._tags: Dict[str, Set[str]] = {}  # tag -> table_ids

    async def register_table(
        self,
        name: str,
        columns: List[Dict[str, Any]],
        schema_name: str = "default",
        description: str = "",
        owner: Optional[str] = None,
        classification: DataClassificationLevel = DataClassificationLevel.INTERNAL,
        tags: Optional[List[str]] = None,
        **metadata
    ) -> TableMetadata:
        """Register a table in the catalog."""
        table_id = str(uuid.uuid4())

        column_metadata = [
            ColumnMetadata(
                name=col["name"],
                data_type=col.get("type", "string"),
                description=col.get("description", ""),
                is_nullable=col.get("nullable", True),
                is_primary_key=col.get("primary_key", False),
                classification=DataClassificationLevel(col["classification"]) if col.get("classification") else None,
            )
            for col in columns
        ]

        table = TableMetadata(
            id=table_id,
            name=name,
            schema_name=schema_name,
            description=description,
            owner=owner,
            columns=column_metadata,
            classification=classification,
            tags=tags or [],
            **{k: v for k, v in metadata.items() if k in TableMetadata.__dataclass_fields__}
        )

        self._tables[table_id] = table

        # Index by tags
        for tag in table.tags:
            if tag not in self._tags:
                self._tags[tag] = set()
            self._tags[tag].add(table_id)

        return table

    async def get_table(self, table_id: str) -> Optional[TableMetadata]:
        """Get table by ID."""
        return self._tables.get(table_id)

    async def find_table(self, name: str, schema_name: str = "default") -> Optional[TableMetadata]:
        """Find table by name."""
        for table in self._tables.values():
            if table.name == name and table.schema_name == schema_name:
                return table
        return None

    async def search(
        self,
        query: str = "",
        tags: Optional[List[str]] = None,
        classification: Optional[DataClassificationLevel] = None,
        owner: Optional[str] = None,
        limit: int = 100
    ) -> List[TableMetadata]:
        """Search for tables."""
        results = []

        for table in self._tables.values():
            # Filter by query (name or description)
            if query:
                if query.lower() not in table.name.lower() and query.lower() not in table.description.lower():
                    continue

            # Filter by tags
            if tags:
                if not any(tag in table.tags for tag in tags):
                    continue

            # Filter by classification
            if classification and table.classification != classification:
                continue

            # Filter by owner
            if owner and table.owner != owner:
                continue

            results.append(table)

            if len(results) >= limit:
                break

        return results

    async def add_tags(self, table_id: str, tags: List[str]) -> None:
        """Add tags to a table."""
        table = self._tables.get(table_id)
        if not table:
            return

        for tag in tags:
            if tag not in table.tags:
                table.tags.append(tag)
                if tag not in self._tags:
                    self._tags[tag] = set()
                self._tags[tag].add(table_id)

    async def remove_tags(self, table_id: str, tags: List[str]) -> None:
        """Remove tags from a table."""
        table = self._tables.get(table_id)
        if not table:
            return

        for tag in tags:
            if tag in table.tags:
                table.tags.remove(tag)
                if tag in self._tags:
                    self._tags[tag].discard(table_id)

    async def get_tables_by_tag(self, tag: str) -> List[TableMetadata]:
        """Get all tables with a specific tag."""
        table_ids = self._tags.get(tag, set())
        return [self._tables[tid] for tid in table_ids if tid in self._tables]


@dataclass
class LineageNode:
    """A node in the lineage graph."""
    id: str
    name: str
    type: str  # table, column, job, etc.
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class LineageEdge:
    """An edge in the lineage graph."""
    source_id: str
    target_id: str
    type: str  # derived_from, transformed_by, etc.
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)


class DataLineage:
    """
    Track data lineage and dependencies.

    Features:
    - Upstream/downstream tracking
    - Column-level lineage
    - Impact analysis
    """

    def __init__(self):
        self._nodes: Dict[str, LineageNode] = {}
        self._edges: List[LineageEdge] = []

    def add_node(
        self,
        id: str,
        name: str,
        type: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> LineageNode:
        """Add a node to the lineage graph."""
        node = LineageNode(
            id=id,
            name=name,
            type=type,
            metadata=metadata or {}
        )
        self._nodes[id] = node
        return node

    def add_edge(
        self,
        source_id: str,
        target_id: str,
        type: str = "derived_from",
        metadata: Optional[Dict[str, Any]] = None
    ) -> LineageEdge:
        """Add an edge to the lineage graph."""
        edge = LineageEdge(
            source_id=source_id,
            target_id=target_id,
            type=type,
            metadata=metadata or {}
        )
        self._edges.append(edge)
        return edge

    def get_upstream(self, node_id: str, depth: int = -1) -> List[LineageNode]:
        """Get upstream dependencies (what this node depends on)."""
        visited = set()
        result = []

        def traverse(current_id: str, current_depth: int):
            if current_id in visited:
                return
            if depth >= 0 and current_depth > depth:
                return

            visited.add(current_id)

            for edge in self._edges:
                if edge.target_id == current_id:
                    source = self._nodes.get(edge.source_id)
                    if source and source.id not in visited:
                        result.append(source)
                        traverse(source.id, current_depth + 1)

        traverse(node_id, 0)
        return result

    def get_downstream(self, node_id: str, depth: int = -1) -> List[LineageNode]:
        """Get downstream dependencies (what depends on this node)."""
        visited = set()
        result = []

        def traverse(current_id: str, current_depth: int):
            if current_id in visited:
                return
            if depth >= 0 and current_depth > depth:
                return

            visited.add(current_id)

            for edge in self._edges:
                if edge.source_id == current_id:
                    target = self._nodes.get(edge.target_id)
                    if target and target.id not in visited:
                        result.append(target)
                        traverse(target.id, current_depth + 1)

        traverse(node_id, 0)
        return result

    def impact_analysis(self, node_id: str) -> Dict[str, Any]:
        """Analyze impact of changes to a node."""
        downstream = self.get_downstream(node_id)

        return {
            "node_id": node_id,
            "affected_nodes": len(downstream),
            "affected_by_type": {
                node_type: len([n for n in downstream if n.type == node_type])
                for node_type in set(n.type for n in downstream)
            },
            "affected_list": [
                {"id": n.id, "name": n.name, "type": n.type}
                for n in downstream
            ]
        }


@dataclass
class QualityRule:
    """A data quality rule."""
    id: str
    name: str
    type: QualityRuleType
    table_id: str
    column_name: Optional[str] = None
    params: Dict[str, Any] = field(default_factory=dict)
    severity: str = "warning"  # warning, error
    description: str = ""


@dataclass
class QualityResult:
    """Result of a quality check."""
    rule_id: str
    passed: bool
    failed_count: int = 0
    total_count: int = 0
    details: Dict[str, Any] = field(default_factory=dict)
    checked_at: datetime = field(default_factory=datetime.now)


class DataQuality:
    """
    Data quality validation.

    Features:
    - Quality rules
    - Validation execution
    - Quality scoring
    """

    def __init__(self):
        self._rules: Dict[str, QualityRule] = {}

    def add_rule(
        self,
        name: str,
        rule_type: QualityRuleType,
        table_id: str,
        column_name: Optional[str] = None,
        params: Optional[Dict[str, Any]] = None,
        severity: str = "warning",
        description: str = ""
    ) -> QualityRule:
        """Add a quality rule."""
        rule_id = str(uuid.uuid4())
        rule = QualityRule(
            id=rule_id,
            name=name,
            type=rule_type,
            table_id=table_id,
            column_name=column_name,
            params=params or {},
            severity=severity,
            description=description
        )
        self._rules[rule_id] = rule
        return rule

    async def validate(
        self,
        table_id: str,
        data: List[Dict[str, Any]]
    ) -> List[QualityResult]:
        """Validate data against rules."""
        results = []

        for rule in self._rules.values():
            if rule.table_id != table_id:
                continue

            result = await self._execute_rule(rule, data)
            results.append(result)

        return results

    async def _execute_rule(
        self,
        rule: QualityRule,
        data: List[Dict[str, Any]]
    ) -> QualityResult:
        """Execute a quality rule."""
        total = len(data)
        failed = 0

        if rule.type == QualityRuleType.NOT_NULL:
            for row in data:
                value = row.get(rule.column_name)
                if value is None or value == "":
                    failed += 1

        elif rule.type == QualityRuleType.UNIQUE:
            values = [row.get(rule.column_name) for row in data]
            duplicates = len(values) - len(set(values))
            failed = duplicates

        elif rule.type == QualityRuleType.RANGE:
            min_val = rule.params.get("min")
            max_val = rule.params.get("max")
            for row in data:
                value = row.get(rule.column_name)
                if value is not None:
                    if min_val is not None and value < min_val:
                        failed += 1
                    elif max_val is not None and value > max_val:
                        failed += 1

        elif rule.type == QualityRuleType.REGEX:
            import re
            pattern = rule.params.get("pattern", "")
            for row in data:
                value = row.get(rule.column_name)
                if value is not None and not re.match(pattern, str(value)):
                    failed += 1

        return QualityResult(
            rule_id=rule.id,
            passed=failed == 0,
            failed_count=failed,
            total_count=total,
            details={
                "rule_name": rule.name,
                "column": rule.column_name,
                "failure_rate": (failed / total * 100) if total > 0 else 0,
            }
        )

    def get_quality_score(self, results: List[QualityResult]) -> float:
        """Calculate overall quality score."""
        if not results:
            return 100.0

        total_records = sum(r.total_count for r in results)
        total_failures = sum(r.failed_count for r in results)

        if total_records == 0:
            return 100.0

        return (1 - total_failures / total_records) * 100


@dataclass
class DataClassification:
    """Data classification configuration."""
    patterns: Dict[DataClassificationLevel, List[str]] = field(default_factory=dict)

    def __post_init__(self):
        # Default patterns for auto-classification
        if not self.patterns:
            self.patterns = {
                DataClassificationLevel.PII: [
                    r".*email.*", r".*phone.*", r".*ssn.*", r".*social_security.*",
                    r".*address.*", r".*birth.*date.*", r".*dob.*",
                ],
                DataClassificationLevel.PCI: [
                    r".*credit.*card.*", r".*card.*number.*", r".*cvv.*",
                    r".*expir.*date.*",
                ],
                DataClassificationLevel.PHI: [
                    r".*diagnos.*", r".*medical.*", r".*health.*",
                    r".*patient.*", r".*prescription.*",
                ],
                DataClassificationLevel.CONFIDENTIAL: [
                    r".*salary.*", r".*password.*", r".*secret.*",
                    r".*api.*key.*", r".*token.*",
                ],
            }

    def classify_column(self, column_name: str) -> Optional[DataClassificationLevel]:
        """Auto-classify a column based on its name."""
        import re
        column_lower = column_name.lower()

        for level, patterns in self.patterns.items():
            for pattern in patterns:
                if re.match(pattern, column_lower):
                    return level

        return None

    def classify_table(
        self,
        columns: List[str]
    ) -> DataClassificationLevel:
        """Classify a table based on its columns."""
        # Return highest classification found
        classifications = [self.classify_column(col) for col in columns]
        classifications = [c for c in classifications if c is not None]

        if not classifications:
            return DataClassificationLevel.INTERNAL

        # Priority order
        priority = [
            DataClassificationLevel.PHI,
            DataClassificationLevel.PCI,
            DataClassificationLevel.PII,
            DataClassificationLevel.RESTRICTED,
            DataClassificationLevel.CONFIDENTIAL,
            DataClassificationLevel.INTERNAL,
            DataClassificationLevel.PUBLIC,
        ]

        for level in priority:
            if level in classifications:
                return level

        return DataClassificationLevel.INTERNAL
