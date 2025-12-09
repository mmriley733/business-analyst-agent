"""
Natural Language Data Query System
Owner: Iris (Data Analyst Agent)

Query data using natural language instead of SQL.
Fulfills Iris's wishlist item for democratized data access.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple, Set
import re
import uuid


class QueryType(Enum):
    """Types of data queries."""
    SELECT = "select"
    AGGREGATE = "aggregate"
    JOIN = "join"
    FILTER = "filter"
    GROUP = "group"
    ORDER = "order"
    LIMIT = "limit"


class AggregateFunction(Enum):
    """SQL aggregate functions."""
    COUNT = "COUNT"
    SUM = "SUM"
    AVG = "AVG"
    MIN = "MIN"
    MAX = "MAX"
    DISTINCT = "COUNT DISTINCT"


class ComparisonOperator(Enum):
    """Comparison operators."""
    EQUALS = "="
    NOT_EQUALS = "!="
    GREATER_THAN = ">"
    LESS_THAN = "<"
    GREATER_OR_EQUAL = ">="
    LESS_OR_EQUAL = "<="
    LIKE = "LIKE"
    IN = "IN"
    BETWEEN = "BETWEEN"
    IS_NULL = "IS NULL"
    IS_NOT_NULL = "IS NOT NULL"


class SortOrder(Enum):
    """Sort orders."""
    ASC = "ASC"
    DESC = "DESC"


@dataclass
class TableSchema:
    """Schema information for a table."""
    name: str
    columns: Dict[str, str] = field(default_factory=dict)  # column -> type
    primary_key: Optional[str] = None
    foreign_keys: Dict[str, Tuple[str, str]] = field(default_factory=dict)  # column -> (table, column)
    description: str = ""
    aliases: List[str] = field(default_factory=list)  # Natural language aliases


@dataclass
class ColumnInfo:
    """Information about a column."""
    name: str
    table: str
    data_type: str
    description: str = ""
    aliases: List[str] = field(default_factory=list)
    is_metric: bool = False  # Numeric, can be aggregated
    is_dimension: bool = False  # Categorical, can be grouped by


@dataclass
class ParsedQuery:
    """A parsed natural language query."""
    original_text: str
    query_type: QueryType

    # Core components
    select_columns: List[str] = field(default_factory=list)
    from_tables: List[str] = field(default_factory=list)

    # Aggregations
    aggregations: List[Tuple[AggregateFunction, str]] = field(default_factory=list)
    group_by: List[str] = field(default_factory=list)

    # Filtering
    where_conditions: List[Dict[str, Any]] = field(default_factory=list)
    having_conditions: List[Dict[str, Any]] = field(default_factory=list)

    # Ordering
    order_by: List[Tuple[str, SortOrder]] = field(default_factory=list)
    limit: Optional[int] = None

    # Metadata
    confidence: float = 0.0
    ambiguities: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)


@dataclass
class QueryResult:
    """Result of a natural language query."""
    success: bool
    data: List[Dict[str, Any]] = field(default_factory=list)
    columns: List[str] = field(default_factory=list)
    row_count: int = 0

    # Generated SQL
    sql: str = ""

    # Natural language response
    explanation: str = ""
    summary: str = ""

    # Visualization suggestions
    chart_type: Optional[str] = None
    chart_config: Dict[str, Any] = field(default_factory=dict)

    # Errors
    error: Optional[str] = None
    suggestions: List[str] = field(default_factory=list)


class SchemaRegistry:
    """Registry of available database schemas."""

    def __init__(self):
        self._tables: Dict[str, TableSchema] = {}
        self._columns: Dict[str, ColumnInfo] = {}  # "table.column" -> info
        self._aliases: Dict[str, str] = {}  # alias -> table or column

        # Pre-populate with common business data patterns
        self._initialize_common_schemas()

    def _initialize_common_schemas(self):
        """Initialize common business schemas."""

        # Users/Customers table
        self.register_table(TableSchema(
            name="users",
            columns={
                "id": "integer",
                "name": "string",
                "email": "string",
                "created_at": "datetime",
                "status": "string",
                "plan": "string",
                "revenue": "decimal",
            },
            primary_key="id",
            description="User accounts",
            aliases=["customers", "accounts", "members", "people"],
        ))

        self.register_column(ColumnInfo(
            name="revenue", table="users", data_type="decimal",
            description="Total revenue from user",
            aliases=["earnings", "income", "money", "sales"],
            is_metric=True,
        ))

        # Orders table
        self.register_table(TableSchema(
            name="orders",
            columns={
                "id": "integer",
                "user_id": "integer",
                "amount": "decimal",
                "status": "string",
                "created_at": "datetime",
                "product_id": "integer",
            },
            primary_key="id",
            foreign_keys={"user_id": ("users", "id")},
            description="Customer orders",
            aliases=["purchases", "transactions", "sales"],
        ))

        self.register_column(ColumnInfo(
            name="amount", table="orders", data_type="decimal",
            description="Order amount",
            aliases=["total", "price", "cost", "value"],
            is_metric=True,
        ))

        # Products table
        self.register_table(TableSchema(
            name="products",
            columns={
                "id": "integer",
                "name": "string",
                "category": "string",
                "price": "decimal",
                "inventory": "integer",
            },
            primary_key="id",
            description="Products",
            aliases=["items", "goods", "inventory"],
        ))

        # Events/Activity table
        self.register_table(TableSchema(
            name="events",
            columns={
                "id": "integer",
                "user_id": "integer",
                "event_type": "string",
                "timestamp": "datetime",
                "properties": "json",
            },
            primary_key="id",
            foreign_keys={"user_id": ("users", "id")},
            description="User activity events",
            aliases=["activity", "actions", "logs", "tracking"],
        ))

    def register_table(self, schema: TableSchema):
        """Register a table schema."""
        self._tables[schema.name] = schema
        self._aliases[schema.name] = schema.name
        for alias in schema.aliases:
            self._aliases[alias.lower()] = schema.name

    def register_column(self, column: ColumnInfo):
        """Register column info."""
        key = f"{column.table}.{column.name}"
        self._columns[key] = column
        self._aliases[column.name.lower()] = key
        for alias in column.aliases:
            self._aliases[alias.lower()] = key

    def resolve_table(self, text: str) -> Optional[str]:
        """Resolve text to a table name."""
        text_lower = text.lower()
        if text_lower in self._aliases:
            result = self._aliases[text_lower]
            if result in self._tables:
                return result
        return None

    def resolve_column(self, text: str, table: str = None) -> Optional[Tuple[str, str]]:
        """Resolve text to (table, column)."""
        text_lower = text.lower()
        if text_lower in self._aliases:
            result = self._aliases[text_lower]
            if "." in result:
                t, c = result.split(".")
                if table is None or t == table:
                    return (t, c)

        # Check columns directly
        if table:
            if table in self._tables:
                for col in self._tables[table].columns:
                    if col.lower() == text_lower:
                        return (table, col)
        else:
            # Search all tables
            for t_name, t_schema in self._tables.items():
                for col in t_schema.columns:
                    if col.lower() == text_lower:
                        return (t_name, col)

        return None

    def get_metrics(self) -> List[ColumnInfo]:
        """Get all metric columns."""
        return [c for c in self._columns.values() if c.is_metric]

    def get_dimensions(self) -> List[ColumnInfo]:
        """Get all dimension columns."""
        return [c for c in self._columns.values() if c.is_dimension]


class NaturalLanguageParser:
    """Parses natural language into query components."""

    def __init__(self, schema: SchemaRegistry):
        self.schema = schema

        # Intent patterns
        self._aggregate_patterns = {
            r'\b(how many|count|number of|total\s+count)\b': AggregateFunction.COUNT,
            r'\b(total|sum|sum of|add up)\b': AggregateFunction.SUM,
            r'\b(average|avg|mean)\b': AggregateFunction.AVG,
            r'\b(minimum|min|lowest|smallest)\b': AggregateFunction.MIN,
            r'\b(maximum|max|highest|largest|biggest)\b': AggregateFunction.MAX,
            r'\b(unique|distinct|different)\b': AggregateFunction.DISTINCT,
        }

        # Time patterns
        self._time_patterns = {
            r'\btoday\b': ('created_at', '>=', 'TODAY'),
            r'\byesterday\b': ('created_at', '=', 'YESTERDAY'),
            r'\blast week\b': ('created_at', '>=', 'LAST_WEEK'),
            r'\blast month\b': ('created_at', '>=', 'LAST_MONTH'),
            r'\blast year\b': ('created_at', '>=', 'LAST_YEAR'),
            r'\bthis week\b': ('created_at', '>=', 'THIS_WEEK'),
            r'\bthis month\b': ('created_at', '>=', 'THIS_MONTH'),
            r'\bthis year\b': ('created_at', '>=', 'THIS_YEAR'),
            r'\blast (\d+) days?\b': ('created_at', '>=', 'LAST_N_DAYS'),
        }

        # Comparison patterns
        self._comparison_patterns = {
            r'\b(more than|greater than|over|above|exceeds?)\s+(\d+)': (ComparisonOperator.GREATER_THAN, 2),
            r'\b(less than|under|below|fewer than)\s+(\d+)': (ComparisonOperator.LESS_THAN, 2),
            r'\b(at least|minimum)\s+(\d+)': (ComparisonOperator.GREATER_OR_EQUAL, 2),
            r'\b(at most|maximum)\s+(\d+)': (ComparisonOperator.LESS_OR_EQUAL, 2),
            r'\b(equals?|is|exactly)\s+(\d+)': (ComparisonOperator.EQUALS, 2),
        }

        # Grouping patterns
        self._group_patterns = [
            r'\bby\s+(\w+)\b',
            r'\bper\s+(\w+)\b',
            r'\bfor each\s+(\w+)\b',
            r'\bgrouped? by\s+(\w+)\b',
        ]

        # Ordering patterns
        self._order_patterns = {
            r'\b(top|first|highest|most)\s+(\d+)?\b': (SortOrder.DESC, 'limit'),
            r'\b(bottom|last|lowest|least)\s+(\d+)?\b': (SortOrder.ASC, 'limit'),
            r'\bsorted?\s+(by\s+)?(\w+)?\s*(asc|ascending)?\b': (SortOrder.ASC, None),
            r'\bsorted?\s+(by\s+)?(\w+)?\s*(desc|descending)\b': (SortOrder.DESC, None),
            r'\border(ed)?\s+(by\s+)?(\w+)\b': (SortOrder.ASC, None),
        }

    def parse(self, text: str) -> ParsedQuery:
        """Parse natural language text into query components."""
        text_lower = text.lower().strip()
        query = ParsedQuery(original_text=text, query_type=QueryType.SELECT)

        # Detect aggregation
        for pattern, func in self._aggregate_patterns.items():
            if re.search(pattern, text_lower):
                # Find what to aggregate
                metric_match = self._find_metric(text_lower)
                if metric_match:
                    query.aggregations.append((func, metric_match))
                    query.query_type = QueryType.AGGREGATE
                break

        # Find tables
        tables = self._find_tables(text_lower)
        query.from_tables = tables if tables else ["users"]  # Default

        # Find columns to select
        if not query.aggregations:
            columns = self._find_columns(text_lower, query.from_tables)
            query.select_columns = columns if columns else ["*"]

        # Find grouping
        for pattern in self._group_patterns:
            match = re.search(pattern, text_lower)
            if match:
                group_col = match.group(1)
                resolved = self.schema.resolve_column(group_col)
                if resolved:
                    query.group_by.append(f"{resolved[0]}.{resolved[1]}")
                else:
                    query.group_by.append(group_col)

        # Find time filters
        for pattern, (col, op, value) in self._time_patterns.items():
            match = re.search(pattern, text_lower)
            if match:
                query.where_conditions.append({
                    "column": col,
                    "operator": op,
                    "value": value,
                    "is_time": True,
                })

        # Find comparison filters
        for pattern, (op, group_idx) in self._comparison_patterns.items():
            match = re.search(pattern, text_lower)
            if match:
                value = int(match.group(group_idx))
                # Find what column this applies to
                metric = self._find_metric_near_position(text_lower, match.start())
                if metric:
                    query.where_conditions.append({
                        "column": metric,
                        "operator": op.value,
                        "value": value,
                    })

        # Find ordering
        for pattern, (order, limit_flag) in self._order_patterns.items():
            match = re.search(pattern, text_lower)
            if match:
                # Check for limit number
                groups = match.groups()
                for g in groups:
                    if g and g.isdigit():
                        query.limit = int(g)
                        break

                # Find what to order by
                if query.aggregations:
                    query.order_by.append((query.aggregations[0][1], order))
                elif query.select_columns and query.select_columns[0] != "*":
                    query.order_by.append((query.select_columns[0], order))

        # Default limit if showing "top N"
        if query.order_by and not query.limit:
            query.limit = 10

        # Calculate confidence
        query.confidence = self._calculate_confidence(query)

        return query

    def _find_tables(self, text: str) -> List[str]:
        """Find tables mentioned in text."""
        tables = []
        words = text.split()
        for word in words:
            resolved = self.schema.resolve_table(word)
            if resolved and resolved not in tables:
                tables.append(resolved)
        return tables

    def _find_columns(self, text: str, tables: List[str]) -> List[str]:
        """Find columns mentioned in text."""
        columns = []
        words = text.split()
        for word in words:
            for table in tables:
                resolved = self.schema.resolve_column(word, table)
                if resolved:
                    columns.append(f"{resolved[0]}.{resolved[1]}")
                    break
        return columns

    def _find_metric(self, text: str) -> Optional[str]:
        """Find a metric column in text."""
        metrics = self.schema.get_metrics()
        for metric in metrics:
            if metric.name.lower() in text:
                return f"{metric.table}.{metric.name}"
            for alias in metric.aliases:
                if alias.lower() in text:
                    return f"{metric.table}.{metric.name}"
        return None

    def _find_metric_near_position(self, text: str, position: int) -> Optional[str]:
        """Find metric near a position in text."""
        # Look at words before the position
        before_text = text[:position]
        words = before_text.split()[-3:]  # Last 3 words

        for word in words:
            metric = self.schema.resolve_column(word)
            if metric:
                return f"{metric[0]}.{metric[1]}"

        return self._find_metric(text)

    def _calculate_confidence(self, query: ParsedQuery) -> float:
        """Calculate confidence in the parsed query."""
        confidence = 0.5

        if query.from_tables:
            confidence += 0.2
        if query.select_columns or query.aggregations:
            confidence += 0.2
        if query.where_conditions:
            confidence += 0.1

        if query.ambiguities:
            confidence -= 0.1 * len(query.ambiguities)

        return max(0.1, min(1.0, confidence))


class SQLGenerator:
    """Generates SQL from parsed queries."""

    def generate(self, query: ParsedQuery) -> str:
        """Generate SQL from parsed query."""
        parts = []

        # SELECT clause
        select_items = []

        if query.aggregations:
            for func, col in query.aggregations:
                select_items.append(f"{func.value}({col})")

        if query.group_by:
            select_items.extend(query.group_by)

        if query.select_columns and not query.aggregations:
            select_items.extend(query.select_columns)

        if not select_items:
            select_items = ["*"]

        parts.append(f"SELECT {', '.join(select_items)}")

        # FROM clause
        if query.from_tables:
            parts.append(f"FROM {', '.join(query.from_tables)}")

        # WHERE clause
        if query.where_conditions:
            conditions = []
            for cond in query.where_conditions:
                if cond.get("is_time"):
                    conditions.append(self._generate_time_condition(cond))
                else:
                    conditions.append(f"{cond['column']} {cond['operator']} {cond['value']}")

            parts.append(f"WHERE {' AND '.join(conditions)}")

        # GROUP BY clause
        if query.group_by:
            parts.append(f"GROUP BY {', '.join(query.group_by)}")

        # HAVING clause
        if query.having_conditions:
            conditions = [
                f"{c['column']} {c['operator']} {c['value']}"
                for c in query.having_conditions
            ]
            parts.append(f"HAVING {' AND '.join(conditions)}")

        # ORDER BY clause
        if query.order_by:
            order_items = [f"{col} {order.value}" for col, order in query.order_by]
            parts.append(f"ORDER BY {', '.join(order_items)}")

        # LIMIT clause
        if query.limit:
            parts.append(f"LIMIT {query.limit}")

        return "\n".join(parts)

    def _generate_time_condition(self, cond: Dict[str, Any]) -> str:
        """Generate time-based condition."""
        col = cond["column"]
        value = cond["value"]

        now = datetime.now()

        if value == "TODAY":
            return f"{col} >= '{now.strftime('%Y-%m-%d')}'"
        elif value == "YESTERDAY":
            yesterday = now - timedelta(days=1)
            return f"DATE({col}) = '{yesterday.strftime('%Y-%m-%d')}'"
        elif value == "THIS_WEEK":
            start_of_week = now - timedelta(days=now.weekday())
            return f"{col} >= '{start_of_week.strftime('%Y-%m-%d')}'"
        elif value == "LAST_WEEK":
            start_of_last_week = now - timedelta(days=now.weekday() + 7)
            return f"{col} >= '{start_of_last_week.strftime('%Y-%m-%d')}'"
        elif value == "THIS_MONTH":
            return f"{col} >= '{now.strftime('%Y-%m-01')}'"
        elif value == "LAST_MONTH":
            first_of_month = now.replace(day=1)
            last_month = first_of_month - timedelta(days=1)
            return f"{col} >= '{last_month.strftime('%Y-%m-01')}'"
        elif value == "THIS_YEAR":
            return f"{col} >= '{now.strftime('%Y-01-01')}'"
        elif value == "LAST_YEAR":
            last_year = now.year - 1
            return f"{col} >= '{last_year}-01-01'"
        elif value == "LAST_N_DAYS":
            # Would need to extract N from pattern match
            return f"{col} >= DATE_SUB(NOW(), INTERVAL 30 DAY)"

        return f"{col} IS NOT NULL"


class ResponseGenerator:
    """Generates natural language responses from query results."""

    def generate(self, query: ParsedQuery, result: QueryResult) -> str:
        """Generate natural language response."""
        if not result.success:
            return f"I couldn't complete that query. {result.error or 'Please try rephrasing.'}"

        if not result.data:
            return "No data found matching your query."

        # Generate based on query type
        if query.aggregations:
            return self._generate_aggregate_response(query, result)
        else:
            return self._generate_list_response(query, result)

    def _generate_aggregate_response(self, query: ParsedQuery, result: QueryResult) -> str:
        """Generate response for aggregate queries."""
        if not result.data:
            return "No results found."

        parts = []
        row = result.data[0]  # First row of aggregate result

        for func, col in query.aggregations:
            col_name = col.split(".")[-1] if "." in col else col
            key = f"{func.value}({col})"

            # Find the value in result
            value = None
            for k, v in row.items():
                if key.lower() in k.lower() or col_name.lower() in k.lower():
                    value = v
                    break

            if value is not None:
                if func == AggregateFunction.COUNT:
                    parts.append(f"There are **{value:,}** {col_name}s")
                elif func == AggregateFunction.SUM:
                    parts.append(f"The total {col_name} is **${value:,.2f}**" if 'amount' in col_name.lower() or 'revenue' in col_name.lower() else f"The total {col_name} is **{value:,}**")
                elif func == AggregateFunction.AVG:
                    parts.append(f"The average {col_name} is **{value:,.2f}**")
                elif func == AggregateFunction.MIN:
                    parts.append(f"The minimum {col_name} is **{value:,}**")
                elif func == AggregateFunction.MAX:
                    parts.append(f"The maximum {col_name} is **{value:,}**")

        if query.group_by:
            parts.append(f"(grouped by {', '.join(g.split('.')[-1] for g in query.group_by)})")

        if query.where_conditions:
            time_filters = [c for c in query.where_conditions if c.get("is_time")]
            if time_filters:
                parts.append(f"for the specified time period")

        return " ".join(parts) + "."

    def _generate_list_response(self, query: ParsedQuery, result: QueryResult) -> str:
        """Generate response for list queries."""
        count = len(result.data)

        if count == 0:
            return "No results found."

        table = query.from_tables[0] if query.from_tables else "records"

        response = f"Found **{count}** {table}"

        if query.where_conditions:
            response += " matching your criteria"

        if query.order_by:
            col, order = query.order_by[0]
            col_name = col.split(".")[-1] if "." in col else col
            direction = "highest" if order == SortOrder.DESC else "lowest"
            response += f", sorted by {direction} {col_name}"

        response += "."

        return response

    def suggest_visualization(self, query: ParsedQuery, result: QueryResult) -> Tuple[str, Dict]:
        """Suggest a visualization for the results."""
        if not result.data:
            return None, {}

        # Aggregate with group by -> bar chart
        if query.aggregations and query.group_by:
            return "bar", {
                "x": query.group_by[0].split(".")[-1],
                "y": f"{query.aggregations[0][0].value}({query.aggregations[0][1].split('.')[-1]})",
                "title": query.original_text,
            }

        # Time-based aggregation -> line chart
        if query.aggregations and any(c.get("is_time") for c in query.where_conditions):
            return "line", {
                "x": "date",
                "y": query.aggregations[0][1].split(".")[-1],
                "title": query.original_text,
            }

        # Simple list -> table
        return "table", {
            "columns": result.columns,
            "title": query.original_text,
        }


class NaturalLanguageDataQuery:
    """
    Main natural language data query interface.

    Enables non-technical users to query data using plain English.
    """

    def __init__(self):
        self.schema = SchemaRegistry()
        self.parser = NaturalLanguageParser(self.schema)
        self.sql_generator = SQLGenerator()
        self.response_generator = ResponseGenerator()

        # Query history for context
        self._history: List[Tuple[str, QueryResult]] = []

    def query(self, text: str, execute: bool = False) -> QueryResult:
        """
        Process a natural language query.

        Args:
            text: Natural language query
            execute: Whether to actually execute the query (requires DB connection)

        Returns:
            QueryResult with SQL and optional results
        """
        # Parse the query
        parsed = self.parser.parse(text)

        # Generate SQL
        sql = self.sql_generator.generate(parsed)

        # Create result
        result = QueryResult(
            success=True,
            sql=sql,
            columns=parsed.select_columns if parsed.select_columns != ["*"] else [],
        )

        if execute:
            # Would execute SQL here with actual database
            # For now, return mock data
            result.data = self._generate_mock_data(parsed)
            result.row_count = len(result.data)

        # Generate natural language response
        result.explanation = self.response_generator.generate(parsed, result)

        # Suggest visualization
        chart_type, chart_config = self.response_generator.suggest_visualization(parsed, result)
        result.chart_type = chart_type
        result.chart_config = chart_config

        # Add suggestions if confidence is low
        if parsed.confidence < 0.7:
            result.suggestions = self._generate_suggestions(parsed)

        # Store in history
        self._history.append((text, result))

        return result

    def _generate_mock_data(self, parsed: ParsedQuery) -> List[Dict[str, Any]]:
        """Generate mock data for demonstration."""
        import random

        if parsed.aggregations:
            # Return aggregate result
            row = {}
            for func, col in parsed.aggregations:
                col_name = col.split(".")[-1] if "." in col else col
                key = f"{func.value}({col})"

                if func == AggregateFunction.COUNT:
                    row[key] = random.randint(100, 10000)
                elif func == AggregateFunction.SUM:
                    row[key] = random.uniform(10000, 1000000)
                elif func == AggregateFunction.AVG:
                    row[key] = random.uniform(50, 500)
                else:
                    row[key] = random.uniform(1, 1000)

            if parsed.group_by:
                # Return multiple rows for grouped data
                groups = ["Group A", "Group B", "Group C", "Group D", "Group E"]
                return [
                    {**row, parsed.group_by[0].split(".")[-1]: g}
                    for g in groups[:parsed.limit or 5]
                ]

            return [row]

        # Return list data
        limit = parsed.limit or 10
        return [
            {"id": i, "name": f"Item {i}", "value": random.uniform(10, 1000)}
            for i in range(1, limit + 1)
        ]

    def _generate_suggestions(self, parsed: ParsedQuery) -> List[str]:
        """Generate suggestions for improving the query."""
        suggestions = []

        if not parsed.from_tables:
            suggestions.append("Try specifying what you want to query (e.g., 'users', 'orders', 'products')")

        if not parsed.aggregations and not parsed.select_columns:
            suggestions.append("Try asking for specific data like 'show me total revenue' or 'count of orders'")

        if parsed.ambiguities:
            for amb in parsed.ambiguities:
                suggestions.append(f"Clarify: {amb}")

        return suggestions

    def get_examples(self) -> List[Dict[str, str]]:
        """Get example queries for users."""
        return [
            {
                "query": "How many users do we have?",
                "description": "Count total users",
            },
            {
                "query": "Show me total revenue this month",
                "description": "Sum revenue for current month",
            },
            {
                "query": "Top 10 customers by revenue",
                "description": "List highest-value customers",
            },
            {
                "query": "Average order amount last week",
                "description": "Calculate average order value",
            },
            {
                "query": "Count of orders by status",
                "description": "Group orders by their status",
            },
            {
                "query": "Users with more than 5 orders",
                "description": "Filter users by order count",
            },
        ]

    def register_table(self, schema: TableSchema):
        """Register a custom table schema."""
        self.schema.register_table(schema)

    def register_column(self, column: ColumnInfo):
        """Register custom column info."""
        self.schema.register_column(column)


# Global instance for Iris
nl_data_query = NaturalLanguageDataQuery()
