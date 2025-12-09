"""
Data Engineering Agent (Dante)
Owner: Dev (Coder Agent)

SQL optimization, ETL pipeline design, data quality rules, schema evolution.
Personality: Methodical, precision-focused, pattern recognition.
"""

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
import uuid

logger = logging.getLogger(__name__)


class DatabaseType(str, Enum):
    """Supported database types."""
    POSTGRESQL = "postgresql"
    MYSQL = "mysql"
    SQLITE = "sqlite"
    SNOWFLAKE = "snowflake"
    BIGQUERY = "bigquery"
    REDSHIFT = "redshift"
    DATABRICKS = "databricks"


class DataQualityRule(str, Enum):
    """Data quality rule types."""
    NOT_NULL = "not_null"
    UNIQUE = "unique"
    FOREIGN_KEY = "foreign_key"
    RANGE = "range"
    PATTERN = "pattern"
    CUSTOM = "custom"
    FRESHNESS = "freshness"
    COMPLETENESS = "completeness"
    CONSISTENCY = "consistency"


class ETLStepType(str, Enum):
    """ETL step types."""
    EXTRACT = "extract"
    TRANSFORM = "transform"
    LOAD = "load"
    VALIDATE = "validate"
    AGGREGATE = "aggregate"
    JOIN = "join"
    FILTER = "filter"
    DEDUPLICATE = "deduplicate"


class SchemaChangeType(str, Enum):
    """Schema change types."""
    ADD_COLUMN = "add_column"
    DROP_COLUMN = "drop_column"
    MODIFY_COLUMN = "modify_column"
    ADD_INDEX = "add_index"
    DROP_INDEX = "drop_index"
    ADD_CONSTRAINT = "add_constraint"
    DROP_CONSTRAINT = "drop_constraint"
    RENAME = "rename"


@dataclass
class Column:
    """Database column definition."""
    name: str
    data_type: str
    nullable: bool = True
    primary_key: bool = False
    unique: bool = False
    default: Optional[str] = None
    foreign_key: Optional[str] = None  # table.column
    comment: str = ""


@dataclass
class Table:
    """Database table definition."""
    name: str
    schema: str = "public"
    columns: List[Column] = field(default_factory=list)
    primary_key: List[str] = field(default_factory=list)
    indexes: List[Dict[str, Any]] = field(default_factory=list)
    constraints: List[Dict[str, Any]] = field(default_factory=list)
    partition_by: Optional[str] = None
    comment: str = ""

    def get_column(self, name: str) -> Optional[Column]:
        for col in self.columns:
            if col.name == name:
                return col
        return None


@dataclass
class QueryAnalysis:
    """SQL query analysis result."""
    query: str
    query_type: str  # SELECT, INSERT, UPDATE, DELETE
    tables_referenced: List[str] = field(default_factory=list)
    columns_referenced: List[str] = field(default_factory=list)
    joins: List[Dict[str, Any]] = field(default_factory=list)
    where_conditions: List[str] = field(default_factory=list)
    estimated_cost: float = 0.0
    optimization_suggestions: List[str] = field(default_factory=list)
    index_recommendations: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


@dataclass
class DataQualityCheck:
    """A data quality check definition."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    rule_type: DataQualityRule = DataQualityRule.NOT_NULL
    table: str = ""
    column: str = ""
    parameters: Dict[str, Any] = field(default_factory=dict)
    severity: str = "error"  # error, warning, info
    enabled: bool = True

    def to_sql(self, db_type: DatabaseType = DatabaseType.POSTGRESQL) -> str:
        """Generate SQL for the quality check."""
        if self.rule_type == DataQualityRule.NOT_NULL:
            return f"SELECT COUNT(*) FROM {self.table} WHERE {self.column} IS NULL"
        elif self.rule_type == DataQualityRule.UNIQUE:
            return f"SELECT {self.column}, COUNT(*) FROM {self.table} GROUP BY {self.column} HAVING COUNT(*) > 1"
        elif self.rule_type == DataQualityRule.RANGE:
            min_val = self.parameters.get("min", 0)
            max_val = self.parameters.get("max", 100)
            return f"SELECT COUNT(*) FROM {self.table} WHERE {self.column} < {min_val} OR {self.column} > {max_val}"
        elif self.rule_type == DataQualityRule.PATTERN:
            pattern = self.parameters.get("pattern", ".*")
            if db_type == DatabaseType.POSTGRESQL:
                return f"SELECT COUNT(*) FROM {self.table} WHERE {self.column} !~ '{pattern}'"
            else:
                return f"SELECT COUNT(*) FROM {self.table} WHERE {self.column} NOT REGEXP '{pattern}'"
        elif self.rule_type == DataQualityRule.FRESHNESS:
            hours = self.parameters.get("max_age_hours", 24)
            return f"SELECT COUNT(*) FROM {self.table} WHERE {self.column} < NOW() - INTERVAL '{hours} hours'"
        return f"-- Custom check: {self.name}"


@dataclass
class ETLStep:
    """An ETL pipeline step."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    step_type: ETLStepType = ETLStepType.EXTRACT
    source: str = ""
    target: str = ""
    transformation: str = ""  # SQL or transformation logic
    dependencies: List[str] = field(default_factory=list)
    config: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ETLPipeline:
    """An ETL pipeline definition."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    steps: List[ETLStep] = field(default_factory=list)
    schedule: str = ""  # cron expression
    source_database: str = ""
    target_database: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)

    def get_execution_order(self) -> List[ETLStep]:
        """Get steps in execution order based on dependencies."""
        executed = set()
        ordered = []

        while len(ordered) < len(self.steps):
            for step in self.steps:
                if step.id in executed:
                    continue
                deps_met = all(d in executed for d in step.dependencies)
                if deps_met:
                    ordered.append(step)
                    executed.add(step.id)

        return ordered


@dataclass
class SchemaMigration:
    """A schema migration."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    version: str = ""
    description: str = ""
    changes: List[Dict[str, Any]] = field(default_factory=list)
    up_sql: str = ""
    down_sql: str = ""
    applied_at: Optional[datetime] = None
    is_breaking: bool = False

    def add_column(self, table: str, column: Column) -> "SchemaMigration":
        self.changes.append({
            "type": SchemaChangeType.ADD_COLUMN.value,
            "table": table,
            "column": column.name,
            "definition": column,
        })
        return self

    def drop_column(self, table: str, column: str) -> "SchemaMigration":
        self.changes.append({
            "type": SchemaChangeType.DROP_COLUMN.value,
            "table": table,
            "column": column,
        })
        self.is_breaking = True
        return self


class SQLOptimizer:
    """
    SQL query optimizer.

    Analyzes and optimizes SQL queries.
    """

    def __init__(self, db_type: DatabaseType = DatabaseType.POSTGRESQL):
        self.db_type = db_type
        self._table_stats: Dict[str, Dict[str, Any]] = {}

    def analyze_query(self, query: str) -> QueryAnalysis:
        """Analyze a SQL query."""
        analysis = QueryAnalysis(query=query)

        # Determine query type
        query_upper = query.strip().upper()
        if query_upper.startswith("SELECT"):
            analysis.query_type = "SELECT"
        elif query_upper.startswith("INSERT"):
            analysis.query_type = "INSERT"
        elif query_upper.startswith("UPDATE"):
            analysis.query_type = "UPDATE"
        elif query_upper.startswith("DELETE"):
            analysis.query_type = "DELETE"
        else:
            analysis.query_type = "OTHER"

        # Extract tables
        analysis.tables_referenced = self._extract_tables(query)

        # Extract columns
        analysis.columns_referenced = self._extract_columns(query)

        # Analyze joins
        analysis.joins = self._analyze_joins(query)

        # Generate optimization suggestions
        analysis.optimization_suggestions = self._generate_optimizations(query, analysis)

        # Index recommendations
        analysis.index_recommendations = self._recommend_indexes(analysis)

        # Warnings
        analysis.warnings = self._detect_warnings(query, analysis)

        return analysis

    def _extract_tables(self, query: str) -> List[str]:
        """Extract table names from query."""
        tables = []
        # Simple regex for FROM and JOIN clauses
        from_pattern = r'\bFROM\s+(\w+)'
        join_pattern = r'\bJOIN\s+(\w+)'

        tables.extend(re.findall(from_pattern, query, re.IGNORECASE))
        tables.extend(re.findall(join_pattern, query, re.IGNORECASE))

        return list(set(tables))

    def _extract_columns(self, query: str) -> List[str]:
        """Extract column references from query."""
        # Simple extraction - would be more sophisticated in production
        columns = []
        select_pattern = r'SELECT\s+(.+?)\s+FROM'
        match = re.search(select_pattern, query, re.IGNORECASE | re.DOTALL)
        if match:
            select_clause = match.group(1)
            if select_clause.strip() != "*":
                cols = [c.strip() for c in select_clause.split(",")]
                columns.extend(cols)
        return columns

    def _analyze_joins(self, query: str) -> List[Dict[str, Any]]:
        """Analyze join operations."""
        joins = []
        join_pattern = r'(LEFT|RIGHT|INNER|OUTER|CROSS)?\s*JOIN\s+(\w+)\s+(?:AS\s+)?(\w+)?\s*ON\s+(.+?)(?=\s+(?:LEFT|RIGHT|INNER|OUTER|CROSS|JOIN|WHERE|GROUP|ORDER|LIMIT|$))'

        for match in re.finditer(join_pattern, query, re.IGNORECASE | re.DOTALL):
            joins.append({
                "type": match.group(1) or "INNER",
                "table": match.group(2),
                "alias": match.group(3),
                "condition": match.group(4).strip(),
            })

        return joins

    def _generate_optimizations(self, query: str, analysis: QueryAnalysis) -> List[str]:
        """Generate optimization suggestions."""
        suggestions = []

        # Check for SELECT *
        if "SELECT *" in query.upper():
            suggestions.append("Avoid SELECT * - specify only needed columns to reduce I/O")

        # Check for missing WHERE on UPDATE/DELETE
        if analysis.query_type in ["UPDATE", "DELETE"]:
            if "WHERE" not in query.upper():
                suggestions.append("WARNING: No WHERE clause - this will affect all rows")

        # Check for OR conditions that might benefit from UNION
        or_count = query.upper().count(" OR ")
        if or_count > 3:
            suggestions.append("Consider using UNION instead of multiple OR conditions for better index usage")

        # Check for functions on indexed columns in WHERE
        if re.search(r'WHERE\s+\w+\([^)]+\)\s*[=<>]', query, re.IGNORECASE):
            suggestions.append("Avoid functions on columns in WHERE - they prevent index usage")

        # Check for LIKE with leading wildcard
        if re.search(r"LIKE\s+'%", query, re.IGNORECASE):
            suggestions.append("Leading wildcard in LIKE prevents index usage - consider full-text search")

        # Check for large IN clauses
        in_match = re.search(r'IN\s*\(([^)]+)\)', query, re.IGNORECASE)
        if in_match:
            items = in_match.group(1).split(",")
            if len(items) > 100:
                suggestions.append("Large IN clause detected - consider using a temporary table or JOIN")

        # Check for ORDER BY without LIMIT
        if "ORDER BY" in query.upper() and "LIMIT" not in query.upper():
            suggestions.append("ORDER BY without LIMIT may cause performance issues on large tables")

        return suggestions

    def _recommend_indexes(self, analysis: QueryAnalysis) -> List[str]:
        """Recommend indexes based on query analysis."""
        recommendations = []

        # Recommend indexes for JOIN conditions
        for join in analysis.joins:
            condition = join.get("condition", "")
            # Extract column from condition
            match = re.search(r'(\w+)\.(\w+)\s*=\s*(\w+)\.(\w+)', condition)
            if match:
                recommendations.append(
                    f"Consider index on {match.group(1)}.{match.group(2)} and {match.group(3)}.{match.group(4)}"
                )

        return recommendations

    def _detect_warnings(self, query: str, analysis: QueryAnalysis) -> List[str]:
        """Detect potential issues."""
        warnings = []

        # Cartesian product warning
        if len(analysis.tables_referenced) > 1 and not analysis.joins:
            if "WHERE" not in query.upper() or "," in query.upper().split("FROM")[1].split("WHERE")[0]:
                warnings.append("Potential Cartesian product - ensure proper JOIN conditions")

        # Subquery in SELECT
        if re.search(r'SELECT.*\(\s*SELECT', query, re.IGNORECASE):
            warnings.append("Correlated subquery in SELECT - consider using JOIN for better performance")

        return warnings

    def optimize_query(self, query: str) -> Tuple[str, List[str]]:
        """Attempt to optimize a query."""
        optimized = query
        changes = []

        # Replace SELECT * with explicit columns (placeholder)
        if "SELECT *" in optimized.upper():
            changes.append("Would replace SELECT * with explicit columns")

        # Add LIMIT if missing with ORDER BY
        if "ORDER BY" in optimized.upper() and "LIMIT" not in optimized.upper():
            optimized = optimized.rstrip(";") + " LIMIT 1000;"
            changes.append("Added LIMIT 1000 to prevent unbounded result sets")

        return optimized, changes


class DataQualityEngine:
    """
    Data quality validation engine.

    Defines and executes data quality checks.
    """

    def __init__(self, db_type: DatabaseType = DatabaseType.POSTGRESQL):
        self.db_type = db_type
        self._checks: Dict[str, DataQualityCheck] = {}
        self._results: List[Dict[str, Any]] = []

    def add_check(self, check: DataQualityCheck) -> None:
        """Add a quality check."""
        self._checks[check.id] = check

    def create_not_null_check(
        self,
        table: str,
        column: str,
        name: str = None,
    ) -> DataQualityCheck:
        """Create a NOT NULL check."""
        check = DataQualityCheck(
            name=name or f"{table}.{column}_not_null",
            rule_type=DataQualityRule.NOT_NULL,
            table=table,
            column=column,
        )
        self.add_check(check)
        return check

    def create_unique_check(
        self,
        table: str,
        column: str,
        name: str = None,
    ) -> DataQualityCheck:
        """Create a uniqueness check."""
        check = DataQualityCheck(
            name=name or f"{table}.{column}_unique",
            rule_type=DataQualityRule.UNIQUE,
            table=table,
            column=column,
        )
        self.add_check(check)
        return check

    def create_range_check(
        self,
        table: str,
        column: str,
        min_val: float,
        max_val: float,
        name: str = None,
    ) -> DataQualityCheck:
        """Create a range check."""
        check = DataQualityCheck(
            name=name or f"{table}.{column}_range",
            rule_type=DataQualityRule.RANGE,
            table=table,
            column=column,
            parameters={"min": min_val, "max": max_val},
        )
        self.add_check(check)
        return check

    def create_freshness_check(
        self,
        table: str,
        column: str,
        max_age_hours: int = 24,
        name: str = None,
    ) -> DataQualityCheck:
        """Create a freshness check."""
        check = DataQualityCheck(
            name=name or f"{table}.{column}_freshness",
            rule_type=DataQualityRule.FRESHNESS,
            table=table,
            column=column,
            parameters={"max_age_hours": max_age_hours},
        )
        self.add_check(check)
        return check

    def generate_dbt_tests(self) -> str:
        """Generate dbt-compatible test definitions."""
        tests = ["version: 2", "", "models:"]

        # Group checks by table
        by_table: Dict[str, List[DataQualityCheck]] = {}
        for check in self._checks.values():
            if check.table not in by_table:
                by_table[check.table] = []
            by_table[check.table].append(check)

        for table, checks in by_table.items():
            tests.append(f"  - name: {table}")
            tests.append("    columns:")

            by_column: Dict[str, List[DataQualityCheck]] = {}
            for check in checks:
                if check.column not in by_column:
                    by_column[check.column] = []
                by_column[check.column].append(check)

            for column, col_checks in by_column.items():
                tests.append(f"      - name: {column}")
                tests.append("        tests:")
                for check in col_checks:
                    if check.rule_type == DataQualityRule.NOT_NULL:
                        tests.append("          - not_null")
                    elif check.rule_type == DataQualityRule.UNIQUE:
                        tests.append("          - unique")

        return "\n".join(tests)

    def get_all_checks(self) -> List[DataQualityCheck]:
        """Get all quality checks."""
        return list(self._checks.values())

    def get_checks_for_table(self, table: str) -> List[DataQualityCheck]:
        """Get checks for a specific table."""
        return [c for c in self._checks.values() if c.table == table]


class ETLDesigner:
    """
    ETL pipeline designer.

    Creates and optimizes ETL workflows.
    """

    def __init__(self):
        self._pipelines: Dict[str, ETLPipeline] = {}

    def create_pipeline(
        self,
        name: str,
        description: str = "",
        source_db: str = "",
        target_db: str = "",
    ) -> ETLPipeline:
        """Create a new ETL pipeline."""
        pipeline = ETLPipeline(
            name=name,
            description=description,
            source_database=source_db,
            target_database=target_db,
        )
        self._pipelines[pipeline.id] = pipeline
        return pipeline

    def add_extract_step(
        self,
        pipeline: ETLPipeline,
        name: str,
        source_table: str,
        query: str = None,
        dependencies: List[str] = None,
    ) -> ETLStep:
        """Add an extract step."""
        step = ETLStep(
            name=name,
            step_type=ETLStepType.EXTRACT,
            source=source_table,
            transformation=query or f"SELECT * FROM {source_table}",
            dependencies=dependencies or [],
        )
        pipeline.steps.append(step)
        return step

    def add_transform_step(
        self,
        pipeline: ETLPipeline,
        name: str,
        transformation_sql: str,
        dependencies: List[str] = None,
    ) -> ETLStep:
        """Add a transform step."""
        step = ETLStep(
            name=name,
            step_type=ETLStepType.TRANSFORM,
            transformation=transformation_sql,
            dependencies=dependencies or [],
        )
        pipeline.steps.append(step)
        return step

    def add_load_step(
        self,
        pipeline: ETLPipeline,
        name: str,
        target_table: str,
        source_step: str,
        mode: str = "append",  # append, overwrite, merge
        dependencies: List[str] = None,
    ) -> ETLStep:
        """Add a load step."""
        step = ETLStep(
            name=name,
            step_type=ETLStepType.LOAD,
            source=source_step,
            target=target_table,
            config={"mode": mode},
            dependencies=dependencies or [],
        )
        pipeline.steps.append(step)
        return step

    def add_validation_step(
        self,
        pipeline: ETLPipeline,
        name: str,
        checks: List[DataQualityCheck],
        dependencies: List[str] = None,
    ) -> ETLStep:
        """Add a validation step."""
        step = ETLStep(
            name=name,
            step_type=ETLStepType.VALIDATE,
            config={"checks": [c.id for c in checks]},
            dependencies=dependencies or [],
        )
        pipeline.steps.append(step)
        return step

    def generate_airflow_dag(self, pipeline: ETLPipeline) -> str:
        """Generate Apache Airflow DAG code."""
        dag_code = [
            "from airflow import DAG",
            "from airflow.operators.python import PythonOperator",
            "from airflow.operators.sql import SQLExecuteQueryOperator",
            "from datetime import datetime, timedelta",
            "",
            "default_args = {",
            "    'owner': 'data-engineering',",
            "    'depends_on_past': False,",
            "    'email_on_failure': True,",
            "    'retries': 3,",
            "    'retry_delay': timedelta(minutes=5),",
            "}",
            "",
            f"dag = DAG(",
            f"    '{pipeline.name}',",
            f"    default_args=default_args,",
            f"    description='{pipeline.description}',",
            f"    schedule_interval='{pipeline.schedule or '@daily'}',",
            "    start_date=datetime(2024, 1, 1),",
            "    catchup=False,",
            ")",
            "",
        ]

        # Generate tasks
        for step in pipeline.steps:
            task_id = step.name.replace(" ", "_").lower()
            if step.step_type == ETLStepType.EXTRACT:
                dag_code.append(f"{task_id} = SQLExecuteQueryOperator(")
                dag_code.append(f"    task_id='{task_id}',")
                dag_code.append(f"    sql=\"\"\"{step.transformation}\"\"\",")
                dag_code.append(f"    conn_id='{pipeline.source_database}',")
                dag_code.append("    dag=dag,")
                dag_code.append(")")
            else:
                dag_code.append(f"{task_id} = PythonOperator(")
                dag_code.append(f"    task_id='{task_id}',")
                dag_code.append(f"    python_callable=lambda: None,  # Implement {step.step_type.value}")
                dag_code.append("    dag=dag,")
                dag_code.append(")")
            dag_code.append("")

        # Generate dependencies
        dag_code.append("# Dependencies")
        for step in pipeline.steps:
            task_id = step.name.replace(" ", "_").lower()
            for dep in step.dependencies:
                dep_task = dep.replace(" ", "_").lower()
                dag_code.append(f"{dep_task} >> {task_id}")

        return "\n".join(dag_code)

    def get_pipeline(self, pipeline_id: str) -> Optional[ETLPipeline]:
        """Get a pipeline by ID."""
        return self._pipelines.get(pipeline_id)

    def list_pipelines(self) -> List[ETLPipeline]:
        """List all pipelines."""
        return list(self._pipelines.values())


class SchemaEvolutionManager:
    """
    Schema evolution and migration manager.

    Handles schema changes safely.
    """

    def __init__(self, db_type: DatabaseType = DatabaseType.POSTGRESQL):
        self.db_type = db_type
        self._migrations: List[SchemaMigration] = []
        self._current_version: str = "0.0.0"

    def create_migration(
        self,
        version: str,
        description: str,
    ) -> SchemaMigration:
        """Create a new migration."""
        migration = SchemaMigration(
            version=version,
            description=description,
        )
        self._migrations.append(migration)
        return migration

    def generate_sql(self, migration: SchemaMigration) -> Tuple[str, str]:
        """Generate up and down SQL for a migration."""
        up_statements = []
        down_statements = []

        for change in migration.changes:
            change_type = SchemaChangeType(change["type"])

            if change_type == SchemaChangeType.ADD_COLUMN:
                col = change["definition"]
                nullable = "" if col.nullable else " NOT NULL"
                default = f" DEFAULT {col.default}" if col.default else ""
                up_statements.append(
                    f"ALTER TABLE {change['table']} ADD COLUMN {col.name} {col.data_type}{nullable}{default};"
                )
                down_statements.append(
                    f"ALTER TABLE {change['table']} DROP COLUMN {col.name};"
                )

            elif change_type == SchemaChangeType.DROP_COLUMN:
                up_statements.append(
                    f"ALTER TABLE {change['table']} DROP COLUMN {change['column']};"
                )
                down_statements.append(
                    f"-- Cannot automatically restore dropped column {change['column']}"
                )

            elif change_type == SchemaChangeType.ADD_INDEX:
                idx = change.get("index", {})
                columns = ", ".join(idx.get("columns", []))
                unique = "UNIQUE " if idx.get("unique") else ""
                up_statements.append(
                    f"CREATE {unique}INDEX {idx.get('name', 'idx')} ON {change['table']} ({columns});"
                )
                down_statements.append(
                    f"DROP INDEX {idx.get('name', 'idx')};"
                )

        migration.up_sql = "\n".join(up_statements)
        migration.down_sql = "\n".join(reversed(down_statements))

        return migration.up_sql, migration.down_sql

    def analyze_breaking_changes(self, migration: SchemaMigration) -> List[str]:
        """Analyze migration for breaking changes."""
        breaking = []

        for change in migration.changes:
            change_type = SchemaChangeType(change["type"])

            if change_type == SchemaChangeType.DROP_COLUMN:
                breaking.append(f"Dropping column {change['table']}.{change['column']} is breaking")

            elif change_type == SchemaChangeType.MODIFY_COLUMN:
                breaking.append(f"Modifying column {change['table']}.{change['column']} may be breaking")

            elif change_type == SchemaChangeType.DROP_CONSTRAINT:
                breaking.append(f"Dropping constraint may affect data integrity")

        return breaking

    def generate_rollback_plan(self, migration: SchemaMigration) -> str:
        """Generate a rollback plan."""
        plan = [
            f"# Rollback Plan for Migration {migration.version}",
            f"# Description: {migration.description}",
            "",
            "## Pre-rollback Checks",
            "- [ ] Notify dependent teams",
            "- [ ] Verify backup exists",
            "- [ ] Check for dependent migrations",
            "",
            "## Rollback Steps",
        ]

        if migration.down_sql:
            plan.append("```sql")
            plan.append(migration.down_sql)
            plan.append("```")
        else:
            plan.append("No automatic rollback available - manual intervention required")

        plan.extend([
            "",
            "## Post-rollback Verification",
            "- [ ] Verify schema matches expected state",
            "- [ ] Run data integrity checks",
            "- [ ] Verify application functionality",
        ])

        return "\n".join(plan)

    def get_pending_migrations(self) -> List[SchemaMigration]:
        """Get migrations not yet applied."""
        return [m for m in self._migrations if m.applied_at is None]

    def get_migration_history(self) -> List[SchemaMigration]:
        """Get applied migrations."""
        return [m for m in self._migrations if m.applied_at is not None]


class DataEngineeringAgent:
    """
    Data Engineering Agent (Dante).

    Personality: Methodical, precision-focused, pattern recognition.

    Capabilities:
    - SQL query optimization
    - ETL pipeline design
    - Data quality rules
    - Schema evolution management
    """

    def __init__(self, db_type: DatabaseType = DatabaseType.POSTGRESQL):
        self.name = "Dante"
        self.role = "Data Engineer"
        self.db_type = db_type

        self.sql_optimizer = SQLOptimizer(db_type)
        self.quality_engine = DataQualityEngine(db_type)
        self.etl_designer = ETLDesigner()
        self.schema_manager = SchemaEvolutionManager(db_type)

        logger.info(f"Data Engineering Agent '{self.name}' initialized")

    def analyze_query(self, query: str) -> QueryAnalysis:
        """Analyze and provide optimization suggestions for a SQL query."""
        logger.info(f"Analyzing query: {query[:100]}...")
        return self.sql_optimizer.analyze_query(query)

    def optimize_query(self, query: str) -> Tuple[str, List[str]]:
        """Optimize a SQL query."""
        return self.sql_optimizer.optimize_query(query)

    def create_quality_checks(
        self,
        table: str,
        columns: List[Dict[str, Any]],
    ) -> List[DataQualityCheck]:
        """Create quality checks for a table."""
        checks = []

        for col_def in columns:
            col_name = col_def.get("name")
            col_type = col_def.get("type", "").lower()

            # NOT NULL for required columns
            if not col_def.get("nullable", True):
                checks.append(
                    self.quality_engine.create_not_null_check(table, col_name)
                )

            # Unique for primary keys
            if col_def.get("primary_key") or col_def.get("unique"):
                checks.append(
                    self.quality_engine.create_unique_check(table, col_name)
                )

            # Range checks for numeric columns
            if "int" in col_type or "numeric" in col_type or "decimal" in col_type:
                if "min" in col_def or "max" in col_def:
                    checks.append(
                        self.quality_engine.create_range_check(
                            table,
                            col_name,
                            col_def.get("min", float("-inf")),
                            col_def.get("max", float("inf")),
                        )
                    )

            # Freshness for timestamp columns
            if "timestamp" in col_type or "date" in col_type:
                if col_def.get("check_freshness"):
                    checks.append(
                        self.quality_engine.create_freshness_check(
                            table,
                            col_name,
                            col_def.get("max_age_hours", 24),
                        )
                    )

        logger.info(f"Created {len(checks)} quality checks for {table}")
        return checks

    def design_etl_pipeline(
        self,
        name: str,
        source_tables: List[str],
        target_table: str,
        transformations: List[str],
        schedule: str = "@daily",
    ) -> ETLPipeline:
        """Design an ETL pipeline."""
        pipeline = self.etl_designer.create_pipeline(
            name=name,
            description=f"ETL pipeline from {source_tables} to {target_table}",
        )
        pipeline.schedule = schedule

        # Add extract steps
        extract_step_ids = []
        for table in source_tables:
            step = self.etl_designer.add_extract_step(
                pipeline,
                name=f"Extract {table}",
                source_table=table,
            )
            extract_step_ids.append(step.id)

        # Add transform steps
        transform_step_ids = []
        for i, transform in enumerate(transformations):
            deps = extract_step_ids if i == 0 else [transform_step_ids[-1]]
            step = self.etl_designer.add_transform_step(
                pipeline,
                name=f"Transform {i + 1}",
                transformation_sql=transform,
                dependencies=deps,
            )
            transform_step_ids.append(step.id)

        # Add load step
        self.etl_designer.add_load_step(
            pipeline,
            name=f"Load {target_table}",
            target_table=target_table,
            source_step=transform_step_ids[-1] if transform_step_ids else extract_step_ids[0],
            dependencies=transform_step_ids or extract_step_ids,
        )

        logger.info(f"Designed ETL pipeline: {name}")
        return pipeline

    def create_migration(
        self,
        version: str,
        description: str,
        changes: List[Dict[str, Any]],
    ) -> SchemaMigration:
        """Create a schema migration."""
        migration = self.schema_manager.create_migration(version, description)

        for change in changes:
            if change.get("action") == "add_column":
                column = Column(
                    name=change["name"],
                    data_type=change["type"],
                    nullable=change.get("nullable", True),
                    default=change.get("default"),
                )
                migration.add_column(change["table"], column)
            elif change.get("action") == "drop_column":
                migration.drop_column(change["table"], change["name"])

        # Generate SQL
        self.schema_manager.generate_sql(migration)

        # Analyze breaking changes
        breaking = self.schema_manager.analyze_breaking_changes(migration)
        if breaking:
            logger.warning(f"Migration {version} has breaking changes: {breaking}")
            migration.is_breaking = True

        logger.info(f"Created migration: {version}")
        return migration

    def generate_airflow_dag(self, pipeline: ETLPipeline) -> str:
        """Generate Airflow DAG for a pipeline."""
        return self.etl_designer.generate_airflow_dag(pipeline)

    def generate_dbt_tests(self) -> str:
        """Generate dbt test YAML."""
        return self.quality_engine.generate_dbt_tests()

    def get_stats(self) -> Dict[str, Any]:
        """Get agent statistics."""
        return {
            "name": self.name,
            "role": self.role,
            "database_type": self.db_type.value,
            "quality_checks": len(self.quality_engine.get_all_checks()),
            "pipelines": len(self.etl_designer.list_pipelines()),
            "pending_migrations": len(self.schema_manager.get_pending_migrations()),
        }
