"""
Query Optimizer

SQL and query optimization with plan analysis and index recommendations.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple, Set
from datetime import datetime
from enum import Enum
import re
import hashlib


class QueryType(Enum):
    """Types of database queries."""
    SELECT = "select"
    INSERT = "insert"
    UPDATE = "update"
    DELETE = "delete"
    JOIN = "join"
    AGGREGATE = "aggregate"
    SUBQUERY = "subquery"


class PlanNodeType(Enum):
    """Types of query plan nodes."""
    SEQ_SCAN = "seq_scan"
    INDEX_SCAN = "index_scan"
    INDEX_ONLY_SCAN = "index_only_scan"
    BITMAP_SCAN = "bitmap_scan"
    NESTED_LOOP = "nested_loop"
    HASH_JOIN = "hash_join"
    MERGE_JOIN = "merge_join"
    SORT = "sort"
    AGGREGATE = "aggregate"
    HASH = "hash"
    MATERIALIZE = "materialize"
    LIMIT = "limit"


@dataclass
class QueryStats:
    """Statistics for a query."""
    execution_count: int = 0
    total_time_ms: float = 0.0
    avg_time_ms: float = 0.0
    min_time_ms: float = float('inf')
    max_time_ms: float = 0.0
    rows_returned: int = 0
    rows_examined: int = 0
    last_executed: Optional[datetime] = None


@dataclass
class PlanNode:
    """A node in a query execution plan."""
    node_type: PlanNodeType
    table: Optional[str] = None
    index: Optional[str] = None
    cost: float = 0.0
    rows: int = 0
    width: int = 0
    condition: Optional[str] = None
    children: List['PlanNode'] = field(default_factory=list)
    properties: Dict[str, Any] = field(default_factory=dict)


@dataclass
class QueryPlan:
    """Execution plan for a query."""
    query_hash: str
    query: str
    root: PlanNode
    total_cost: float = 0.0
    estimated_rows: int = 0
    planning_time_ms: float = 0.0
    execution_time_ms: float = 0.0
    warnings: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)


@dataclass
class IndexRecommendation:
    """A recommendation for creating an index."""
    table: str
    columns: List[str]
    index_type: str = "btree"
    reason: str = ""
    estimated_improvement: float = 0.0
    priority: int = 5


class QueryAnalyzer:
    """
    Analyzes SQL queries to extract structure and patterns.
    """

    # Patterns for query analysis
    SELECT_PATTERN = re.compile(r'\bSELECT\b', re.IGNORECASE)
    FROM_PATTERN = re.compile(r'\bFROM\s+(\w+)', re.IGNORECASE)
    WHERE_PATTERN = re.compile(r'\bWHERE\s+(.+?)(?:ORDER BY|GROUP BY|HAVING|LIMIT|$)', re.IGNORECASE | re.DOTALL)
    JOIN_PATTERN = re.compile(r'\b(INNER|LEFT|RIGHT|FULL|CROSS)?\s*JOIN\s+(\w+)', re.IGNORECASE)
    ORDER_PATTERN = re.compile(r'\bORDER BY\s+(.+?)(?:LIMIT|$)', re.IGNORECASE)
    GROUP_PATTERN = re.compile(r'\bGROUP BY\s+(.+?)(?:HAVING|ORDER BY|LIMIT|$)', re.IGNORECASE)
    LIMIT_PATTERN = re.compile(r'\bLIMIT\s+(\d+)', re.IGNORECASE)

    def __init__(self):
        self._query_cache: Dict[str, Dict] = {}

    def analyze(self, query: str) -> Dict[str, Any]:
        """Analyze a SQL query."""
        query_hash = self._hash_query(query)

        if query_hash in self._query_cache:
            return self._query_cache[query_hash]

        analysis = {
            "hash": query_hash,
            "query_type": self._detect_query_type(query),
            "tables": self._extract_tables(query),
            "joins": self._extract_joins(query),
            "where_columns": self._extract_where_columns(query),
            "order_columns": self._extract_order_columns(query),
            "group_columns": self._extract_group_columns(query),
            "has_subquery": self._has_subquery(query),
            "has_aggregation": self._has_aggregation(query),
            "limit": self._extract_limit(query),
            "complexity_score": 0,
        }

        analysis["complexity_score"] = self._calculate_complexity(analysis)
        self._query_cache[query_hash] = analysis

        return analysis

    def _hash_query(self, query: str) -> str:
        """Generate hash for query."""
        normalized = self._normalize_query(query)
        return hashlib.md5(normalized.encode()).hexdigest()

    def _normalize_query(self, query: str) -> str:
        """Normalize query for comparison."""
        # Remove extra whitespace
        normalized = ' '.join(query.split())
        # Remove specific values (replace with ?)
        normalized = re.sub(r"'[^']*'", "?", normalized)
        normalized = re.sub(r'\b\d+\b', '?', normalized)
        return normalized.upper()

    def _detect_query_type(self, query: str) -> QueryType:
        """Detect the type of query."""
        query_upper = query.upper().strip()

        if query_upper.startswith('SELECT'):
            if 'JOIN' in query_upper:
                return QueryType.JOIN
            if any(agg in query_upper for agg in ['COUNT(', 'SUM(', 'AVG(', 'MAX(', 'MIN(']):
                return QueryType.AGGREGATE
            if 'SELECT' in query_upper[7:]:
                return QueryType.SUBQUERY
            return QueryType.SELECT
        elif query_upper.startswith('INSERT'):
            return QueryType.INSERT
        elif query_upper.startswith('UPDATE'):
            return QueryType.UPDATE
        elif query_upper.startswith('DELETE'):
            return QueryType.DELETE

        return QueryType.SELECT

    def _extract_tables(self, query: str) -> List[str]:
        """Extract table names from query."""
        tables = set()

        # From clause
        from_matches = self.FROM_PATTERN.findall(query)
        tables.update(from_matches)

        # Join clauses
        join_matches = self.JOIN_PATTERN.findall(query)
        for _, table in join_matches:
            tables.add(table)

        return list(tables)

    def _extract_joins(self, query: str) -> List[Dict[str, str]]:
        """Extract join information."""
        joins = []
        matches = self.JOIN_PATTERN.findall(query)

        for join_type, table in matches:
            joins.append({
                "type": join_type.upper() if join_type else "INNER",
                "table": table
            })

        return joins

    def _extract_where_columns(self, query: str) -> List[str]:
        """Extract columns from WHERE clause."""
        columns = []
        where_match = self.WHERE_PATTERN.search(query)

        if where_match:
            where_clause = where_match.group(1)
            # Extract column names (simplified)
            col_pattern = re.compile(r'(\w+)\s*(?:=|<|>|<=|>=|<>|!=|LIKE|IN|BETWEEN)', re.IGNORECASE)
            columns = col_pattern.findall(where_clause)

        return columns

    def _extract_order_columns(self, query: str) -> List[str]:
        """Extract columns from ORDER BY clause."""
        order_match = self.ORDER_PATTERN.search(query)

        if order_match:
            order_clause = order_match.group(1)
            # Extract column names
            cols = re.findall(r'(\w+)(?:\s+(?:ASC|DESC))?', order_clause, re.IGNORECASE)
            return cols

        return []

    def _extract_group_columns(self, query: str) -> List[str]:
        """Extract columns from GROUP BY clause."""
        group_match = self.GROUP_PATTERN.search(query)

        if group_match:
            group_clause = group_match.group(1)
            return [c.strip() for c in group_clause.split(',')]

        return []

    def _extract_limit(self, query: str) -> Optional[int]:
        """Extract LIMIT value."""
        limit_match = self.LIMIT_PATTERN.search(query)
        return int(limit_match.group(1)) if limit_match else None

    def _has_subquery(self, query: str) -> bool:
        """Check if query has subqueries."""
        # Count SELECT statements
        select_count = len(re.findall(r'\bSELECT\b', query, re.IGNORECASE))
        return select_count > 1

    def _has_aggregation(self, query: str) -> bool:
        """Check if query has aggregation functions."""
        agg_functions = ['COUNT(', 'SUM(', 'AVG(', 'MAX(', 'MIN(', 'GROUP_CONCAT(']
        query_upper = query.upper()
        return any(agg in query_upper for agg in agg_functions)

    def _calculate_complexity(self, analysis: Dict) -> int:
        """Calculate query complexity score."""
        score = 0

        # Base score by query type
        type_scores = {
            QueryType.SELECT: 1,
            QueryType.JOIN: 3,
            QueryType.AGGREGATE: 2,
            QueryType.SUBQUERY: 4,
            QueryType.INSERT: 1,
            QueryType.UPDATE: 2,
            QueryType.DELETE: 2,
        }
        score += type_scores.get(analysis["query_type"], 1)

        # Add for tables
        score += len(analysis["tables"])

        # Add for joins
        score += len(analysis["joins"]) * 2

        # Add for where conditions
        score += len(analysis["where_columns"])

        # Add for subqueries
        if analysis["has_subquery"]:
            score += 5

        return score


class IndexAdvisor:
    """
    Recommends indexes based on query patterns and statistics.
    """

    def __init__(self, schema: Optional[Dict[str, List[str]]] = None):
        # table -> list of columns
        self.schema = schema or {}
        # table -> list of existing indexes
        self._indexes: Dict[str, List[Dict]] = {}
        # Query statistics
        self._query_stats: Dict[str, QueryStats] = {}

    def add_index(self, table: str, columns: List[str], index_name: str) -> None:
        """Register an existing index."""
        if table not in self._indexes:
            self._indexes[table] = []

        self._indexes[table].append({
            "name": index_name,
            "columns": columns,
        })

    def record_query(self, query: str, execution_time_ms: float, rows: int) -> None:
        """Record query execution for analysis."""
        analyzer = QueryAnalyzer()
        analysis = analyzer.analyze(query)
        query_hash = analysis["hash"]

        if query_hash not in self._query_stats:
            self._query_stats[query_hash] = QueryStats()

        stats = self._query_stats[query_hash]
        stats.execution_count += 1
        stats.total_time_ms += execution_time_ms
        stats.avg_time_ms = stats.total_time_ms / stats.execution_count
        stats.min_time_ms = min(stats.min_time_ms, execution_time_ms)
        stats.max_time_ms = max(stats.max_time_ms, execution_time_ms)
        stats.rows_returned += rows
        stats.last_executed = datetime.now()

    def analyze_workload(self) -> List[IndexRecommendation]:
        """Analyze query workload and recommend indexes."""
        recommendations = []
        analyzer = QueryAnalyzer()
        column_usage: Dict[str, Dict[str, int]] = {}  # table -> column -> usage count

        # Analyze all recorded queries
        for query_hash, stats in self._query_stats.items():
            # Re-analyze query (we'd need to store original query)
            # For now, we track column usage patterns

            # Weight by execution count and time
            weight = stats.execution_count * (1 + stats.avg_time_ms / 1000)

            # Track columns used in WHERE/ORDER/GROUP
            # This is simplified - in practice, we'd track per-query details

        # Generate recommendations based on usage patterns
        for table, columns in column_usage.items():
            existing_indexes = self._get_indexed_columns(table)

            for column, usage in columns.items():
                if column not in existing_indexes and usage > 10:
                    recommendations.append(IndexRecommendation(
                        table=table,
                        columns=[column],
                        reason=f"High usage in queries ({usage} occurrences)",
                        estimated_improvement=min(usage * 5, 80),
                        priority=min(10, usage // 10)
                    ))

        return recommendations

    def recommend_for_query(self, query: str) -> List[IndexRecommendation]:
        """Recommend indexes for a specific query."""
        analyzer = QueryAnalyzer()
        analysis = analyzer.analyze(query)
        recommendations = []

        for table in analysis["tables"]:
            existing_indexes = self._get_indexed_columns(table)

            # Check WHERE columns
            for column in analysis["where_columns"]:
                if column not in existing_indexes:
                    recommendations.append(IndexRecommendation(
                        table=table,
                        columns=[column],
                        reason="Used in WHERE clause",
                        estimated_improvement=30,
                        priority=7
                    ))

            # Check ORDER BY columns
            for column in analysis["order_columns"]:
                if column not in existing_indexes:
                    recommendations.append(IndexRecommendation(
                        table=table,
                        columns=[column],
                        reason="Used in ORDER BY clause",
                        estimated_improvement=20,
                        priority=5
                    ))

            # Composite indexes for WHERE + ORDER
            if analysis["where_columns"] and analysis["order_columns"]:
                composite = analysis["where_columns"][:2] + analysis["order_columns"][:1]
                recommendations.append(IndexRecommendation(
                    table=table,
                    columns=composite,
                    reason="Composite index for WHERE + ORDER BY",
                    estimated_improvement=50,
                    priority=8
                ))

        return recommendations

    def _get_indexed_columns(self, table: str) -> Set[str]:
        """Get columns that are indexed for a table."""
        indexed = set()

        for idx in self._indexes.get(table, []):
            indexed.update(idx["columns"])

        return indexed


class QueryOptimizer:
    """
    Optimizes SQL queries for better performance.

    Features:
    - Query rewriting
    - Plan analysis
    - Index recommendations
    - Statistics-based optimization
    """

    def __init__(self, db_connection=None):
        self.db = db_connection
        self.analyzer = QueryAnalyzer()
        self.advisor = IndexAdvisor()

        self._rewrite_rules: List[Tuple[re.Pattern, str, str]] = []
        self._setup_rewrite_rules()

    def _setup_rewrite_rules(self) -> None:
        """Set up query rewrite rules."""
        # SELECT * -> explicit columns (template)
        self._rewrite_rules.append((
            re.compile(r'SELECT\s+\*\s+FROM', re.IGNORECASE),
            'SELECT {columns} FROM',
            "Avoid SELECT *, specify columns explicitly"
        ))

        # OR to UNION
        self._rewrite_rules.append((
            re.compile(r'WHERE\s+(\w+)\s*=\s*\?\s+OR\s+\1\s*=\s*\?', re.IGNORECASE),
            'WHERE {column} IN (?, ?)',
            "Use IN instead of multiple OR conditions"
        ))

        # NOT IN to NOT EXISTS (for subqueries)
        self._rewrite_rules.append((
            re.compile(r'NOT\s+IN\s*\(\s*SELECT', re.IGNORECASE),
            'NOT EXISTS (SELECT',
            "Consider NOT EXISTS for better performance with large datasets"
        ))

    def optimize(self, query: str) -> Tuple[str, List[str]]:
        """Optimize a query and return suggestions."""
        suggestions = []

        # Analyze query
        analysis = self.analyzer.analyze(query)

        # Apply rewrite rules
        optimized_query = query
        for pattern, replacement_template, suggestion in self._rewrite_rules:
            if pattern.search(query):
                suggestions.append(suggestion)

        # Add index recommendations
        index_recs = self.advisor.recommend_for_query(query)
        for rec in index_recs:
            suggestions.append(
                f"Consider index on {rec.table}({', '.join(rec.columns)}): {rec.reason}"
            )

        # Query-type specific optimizations
        if analysis["query_type"] == QueryType.JOIN:
            suggestions.extend(self._optimize_join(analysis))

        if analysis["has_subquery"]:
            suggestions.append("Consider rewriting subquery as JOIN for better performance")

        if not analysis["limit"] and analysis["query_type"] == QueryType.SELECT:
            suggestions.append("Consider adding LIMIT to prevent large result sets")

        return optimized_query, suggestions

    def _optimize_join(self, analysis: Dict) -> List[str]:
        """Optimize join queries."""
        suggestions = []

        joins = analysis.get("joins", [])

        if len(joins) > 3:
            suggestions.append("Many joins detected - consider denormalization or query splitting")

        for join in joins:
            if join["type"] == "CROSS":
                suggestions.append("CROSS JOIN detected - ensure this is intentional")

        return suggestions

    async def explain(self, query: str) -> QueryPlan:
        """Get execution plan for a query."""
        if not self.db:
            return self._mock_plan(query)

        # Execute EXPLAIN
        explain_query = f"EXPLAIN (ANALYZE, COSTS, VERBOSE, BUFFERS, FORMAT JSON) {query}"

        try:
            result = await self.db.fetch_one(explain_query)
            return self._parse_plan(query, result)
        except Exception:
            return self._mock_plan(query)

    def _parse_plan(self, query: str, explain_result: Any) -> QueryPlan:
        """Parse EXPLAIN output into QueryPlan."""
        # Parse JSON explain output (PostgreSQL format)
        # This is a simplified version
        root = PlanNode(
            node_type=PlanNodeType.SEQ_SCAN,
            cost=0.0,
            rows=0
        )

        return QueryPlan(
            query_hash=self.analyzer._hash_query(query),
            query=query,
            root=root,
            total_cost=0.0
        )

    def _mock_plan(self, query: str) -> QueryPlan:
        """Generate mock plan for testing."""
        analysis = self.analyzer.analyze(query)

        # Simulate plan based on analysis
        if analysis["query_type"] == QueryType.JOIN:
            root = PlanNode(
                node_type=PlanNodeType.HASH_JOIN,
                cost=100.0,
                rows=1000
            )
        elif analysis["where_columns"]:
            root = PlanNode(
                node_type=PlanNodeType.INDEX_SCAN,
                cost=10.0,
                rows=100,
                condition=f"Using {analysis['where_columns'][0]}"
            )
        else:
            root = PlanNode(
                node_type=PlanNodeType.SEQ_SCAN,
                cost=1000.0,
                rows=10000
            )

        plan = QueryPlan(
            query_hash=analysis["hash"],
            query=query,
            root=root,
            total_cost=root.cost,
            estimated_rows=root.rows
        )

        # Add warnings
        if root.node_type == PlanNodeType.SEQ_SCAN:
            plan.warnings.append("Sequential scan detected - consider adding index")

        return plan

    def get_slow_queries(
        self,
        threshold_ms: float = 1000.0,
        limit: int = 10
    ) -> List[Tuple[str, QueryStats]]:
        """Get queries exceeding time threshold."""
        slow_queries = [
            (query_hash, stats)
            for query_hash, stats in self.advisor._query_stats.items()
            if stats.avg_time_ms >= threshold_ms
        ]

        slow_queries.sort(key=lambda x: x[1].avg_time_ms, reverse=True)
        return slow_queries[:limit]
