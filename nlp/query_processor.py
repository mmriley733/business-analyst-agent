"""
Query Processor

Natural language query parsing and understanding.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple, Set
from datetime import datetime, timedelta
from enum import Enum
import re
import uuid


class QueryIntent(Enum):
    """Types of query intents."""
    SEARCH = "search"              # Find/search for something
    AGGREGATE = "aggregate"        # Sum, count, average
    COMPARE = "compare"            # Compare entities
    TREND = "trend"                # Show trends over time
    FILTER = "filter"              # Filter data
    DETAIL = "detail"              # Get details of entity
    LIST = "list"                  # List entities
    CREATE = "create"              # Create new entity
    UPDATE = "update"              # Modify entity
    DELETE = "delete"              # Remove entity
    HELP = "help"                  # Get help
    EXPLAIN = "explain"            # Explain something
    PREDICT = "predict"            # Make predictions
    UNKNOWN = "unknown"


class TimeFrame(Enum):
    """Time frame references."""
    TODAY = "today"
    YESTERDAY = "yesterday"
    THIS_WEEK = "this_week"
    LAST_WEEK = "last_week"
    THIS_MONTH = "this_month"
    LAST_MONTH = "last_month"
    THIS_QUARTER = "this_quarter"
    LAST_QUARTER = "last_quarter"
    THIS_YEAR = "this_year"
    LAST_YEAR = "last_year"
    LAST_N_DAYS = "last_n_days"
    CUSTOM = "custom"


@dataclass
class TimeRange:
    """A time range for queries."""
    start: datetime
    end: datetime
    frame: TimeFrame = TimeFrame.CUSTOM
    description: str = ""


@dataclass
class QueryEntity:
    """An entity extracted from query."""
    name: str
    value: str
    entity_type: str  # metric, dimension, filter, etc.
    position: Tuple[int, int] = (0, 0)
    confidence: float = 1.0


@dataclass
class QueryContext:
    """Context for query processing."""
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    previous_queries: List[str] = field(default_factory=list)
    previous_results: List[Any] = field(default_factory=list)

    # Domain context
    available_metrics: List[str] = field(default_factory=list)
    available_dimensions: List[str] = field(default_factory=list)
    available_entities: List[str] = field(default_factory=list)

    # User preferences
    default_time_range: TimeFrame = TimeFrame.LAST_WEEK
    preferred_format: str = "text"  # text, table, chart


@dataclass
class ParsedQuery:
    """Result of parsing a natural language query."""
    id: str
    original_query: str
    normalized_query: str

    # Intent
    intent: QueryIntent
    intent_confidence: float

    # Extracted components
    entities: List[QueryEntity] = field(default_factory=list)
    time_range: Optional[TimeRange] = None
    filters: Dict[str, Any] = field(default_factory=dict)
    aggregations: List[str] = field(default_factory=list)
    group_by: List[str] = field(default_factory=list)
    order_by: Optional[str] = None
    limit: Optional[int] = None

    # SQL translation (if applicable)
    generated_sql: Optional[str] = None

    # Metadata
    parsed_at: datetime = field(default_factory=datetime.now)
    processing_time_ms: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "original_query": self.original_query,
            "intent": self.intent.value,
            "intent_confidence": self.intent_confidence,
            "entities": [
                {"name": e.name, "value": e.value, "type": e.entity_type}
                for e in self.entities
            ],
            "time_range": {
                "start": self.time_range.start.isoformat(),
                "end": self.time_range.end.isoformat(),
                "frame": self.time_range.frame.value
            } if self.time_range else None,
            "filters": self.filters,
            "generated_sql": self.generated_sql,
        }


class QueryProcessor:
    """
    Processes natural language queries into structured representations.

    Features:
    - Intent detection
    - Entity extraction
    - Time reference parsing
    - SQL generation
    """

    def __init__(self, context: Optional[QueryContext] = None):
        self.context = context or QueryContext()
        self._setup_patterns()

    def _setup_patterns(self) -> None:
        """Set up regex patterns for query parsing."""
        # Intent patterns
        self._intent_patterns = {
            QueryIntent.AGGREGATE: [
                r'\b(total|sum|count|average|avg|mean|max|min|how many|how much)\b',
            ],
            QueryIntent.COMPARE: [
                r'\b(compare|versus|vs|difference|between|against)\b',
            ],
            QueryIntent.TREND: [
                r'\b(trend|over time|growth|change|evolution|history)\b',
            ],
            QueryIntent.SEARCH: [
                r'\b(find|search|show|display|get|look for)\b',
            ],
            QueryIntent.LIST: [
                r'\b(list|all|every|each)\b',
            ],
            QueryIntent.DETAIL: [
                r'\b(detail|info|information|about|describe)\b',
            ],
            QueryIntent.PREDICT: [
                r'\b(predict|forecast|estimate|project|expect)\b',
            ],
            QueryIntent.EXPLAIN: [
                r'\b(explain|why|how come|reason|cause)\b',
            ],
            QueryIntent.HELP: [
                r'\b(help|how do|how can|what can)\b',
            ],
        }

        # Time patterns
        self._time_patterns = {
            TimeFrame.TODAY: r'\b(today|now|current)\b',
            TimeFrame.YESTERDAY: r'\b(yesterday)\b',
            TimeFrame.THIS_WEEK: r'\b(this week|current week)\b',
            TimeFrame.LAST_WEEK: r'\b(last week|previous week|past week)\b',
            TimeFrame.THIS_MONTH: r'\b(this month|current month)\b',
            TimeFrame.LAST_MONTH: r'\b(last month|previous month|past month)\b',
            TimeFrame.THIS_QUARTER: r'\b(this quarter|current quarter|q\d)\b',
            TimeFrame.LAST_QUARTER: r'\b(last quarter|previous quarter)\b',
            TimeFrame.THIS_YEAR: r'\b(this year|current year|ytd)\b',
            TimeFrame.LAST_YEAR: r'\b(last year|previous year)\b',
            TimeFrame.LAST_N_DAYS: r'\b(last|past)\s+(\d+)\s+(days?|weeks?|months?)\b',
        }

        # Aggregation patterns
        self._aggregation_patterns = {
            'sum': r'\b(total|sum)\b',
            'count': r'\b(count|how many|number of)\b',
            'avg': r'\b(average|avg|mean)\b',
            'max': r'\b(max|maximum|highest|top)\b',
            'min': r'\b(min|minimum|lowest|bottom)\b',
        }

        # Filter patterns
        self._filter_patterns = [
            r'where\s+(\w+)\s*(=|is|equals?)\s*["\']?(\w+)["\']?',
            r'for\s+(\w+)\s*["\']?(\w+)["\']?',
            r'(\w+)\s*(greater|more|>)\s*than\s+(\d+)',
            r'(\w+)\s*(less|fewer|<)\s*than\s+(\d+)',
            r'(\w+)\s*(between)\s+(\d+)\s+and\s+(\d+)',
        ]

        # Grouping patterns
        self._group_patterns = [
            r'\b(by|per|group by|grouped by)\s+(\w+)',
            r'\b(for each|every)\s+(\w+)',
        ]

        # Ordering patterns
        self._order_patterns = [
            r'\b(order|sort|sorted|ordered)\s+by\s+(\w+)\s*(asc|desc|ascending|descending)?',
            r'\b(top|bottom)\s+(\d+)\s+(\w+)',
        ]

        # Limit patterns
        self._limit_patterns = [
            r'\b(top|first|last)\s+(\d+)\b',
            r'\b(limit|only)\s+(\d+)\b',
        ]

    def process(self, query: str) -> ParsedQuery:
        """Process a natural language query."""
        import time
        start_time = time.time()

        # Normalize query
        normalized = self._normalize_query(query)

        # Detect intent
        intent, confidence = self._detect_intent(normalized)

        # Parse components
        time_range = self._parse_time_range(normalized)
        entities = self._extract_entities(normalized)
        filters = self._extract_filters(normalized)
        aggregations = self._extract_aggregations(normalized)
        group_by = self._extract_grouping(normalized)
        order_by = self._extract_ordering(normalized)
        limit = self._extract_limit(normalized)

        # Generate SQL if applicable
        sql = self._generate_sql(
            intent, entities, time_range, filters,
            aggregations, group_by, order_by, limit
        )

        processing_time = (time.time() - start_time) * 1000

        return ParsedQuery(
            id=str(uuid.uuid4()),
            original_query=query,
            normalized_query=normalized,
            intent=intent,
            intent_confidence=confidence,
            entities=entities,
            time_range=time_range,
            filters=filters,
            aggregations=aggregations,
            group_by=group_by,
            order_by=order_by,
            limit=limit,
            generated_sql=sql,
            processing_time_ms=processing_time
        )

    def _normalize_query(self, query: str) -> str:
        """Normalize query text."""
        # Lowercase
        normalized = query.lower()
        # Remove extra whitespace
        normalized = ' '.join(normalized.split())
        # Remove punctuation at end
        normalized = normalized.rstrip('?!.')
        return normalized

    def _detect_intent(self, query: str) -> Tuple[QueryIntent, float]:
        """Detect query intent."""
        scores: Dict[QueryIntent, float] = {}

        for intent, patterns in self._intent_patterns.items():
            score = 0.0
            for pattern in patterns:
                if re.search(pattern, query, re.IGNORECASE):
                    score += 1.0

            if score > 0:
                scores[intent] = score / len(patterns)

        if not scores:
            return QueryIntent.SEARCH, 0.5

        best_intent = max(scores, key=scores.get)
        return best_intent, scores[best_intent]

    def _parse_time_range(self, query: str) -> Optional[TimeRange]:
        """Parse time references in query."""
        now = datetime.now()

        for frame, pattern in self._time_patterns.items():
            match = re.search(pattern, query, re.IGNORECASE)
            if match:
                return self._frame_to_range(frame, now, match)

        # Default time range from context
        return self._frame_to_range(self.context.default_time_range, now, None)

    def _frame_to_range(
        self,
        frame: TimeFrame,
        now: datetime,
        match: Optional[re.Match]
    ) -> TimeRange:
        """Convert time frame to date range."""
        today = now.replace(hour=0, minute=0, second=0, microsecond=0)

        if frame == TimeFrame.TODAY:
            return TimeRange(today, now, frame, "today")

        elif frame == TimeFrame.YESTERDAY:
            start = today - timedelta(days=1)
            return TimeRange(start, today, frame, "yesterday")

        elif frame == TimeFrame.THIS_WEEK:
            start = today - timedelta(days=today.weekday())
            return TimeRange(start, now, frame, "this week")

        elif frame == TimeFrame.LAST_WEEK:
            end = today - timedelta(days=today.weekday())
            start = end - timedelta(days=7)
            return TimeRange(start, end, frame, "last week")

        elif frame == TimeFrame.THIS_MONTH:
            start = today.replace(day=1)
            return TimeRange(start, now, frame, "this month")

        elif frame == TimeFrame.LAST_MONTH:
            first_of_month = today.replace(day=1)
            end = first_of_month
            start = (first_of_month - timedelta(days=1)).replace(day=1)
            return TimeRange(start, end, frame, "last month")

        elif frame == TimeFrame.LAST_N_DAYS and match:
            n = int(match.group(2))
            unit = match.group(3)
            if 'week' in unit:
                n *= 7
            elif 'month' in unit:
                n *= 30
            start = today - timedelta(days=n)
            return TimeRange(start, now, frame, f"last {n} days")

        # Default to last 7 days
        return TimeRange(today - timedelta(days=7), now, TimeFrame.LAST_WEEK, "last 7 days")

    def _extract_entities(self, query: str) -> List[QueryEntity]:
        """Extract entities from query."""
        entities = []

        # Match against known metrics
        for metric in self.context.available_metrics:
            if metric.lower() in query:
                entities.append(QueryEntity(
                    name=metric,
                    value=metric,
                    entity_type="metric",
                    confidence=1.0
                ))

        # Match against known dimensions
        for dim in self.context.available_dimensions:
            if dim.lower() in query:
                entities.append(QueryEntity(
                    name=dim,
                    value=dim,
                    entity_type="dimension",
                    confidence=1.0
                ))

        # Extract quoted strings
        quoted = re.findall(r'["\']([^"\']+)["\']', query)
        for q in quoted:
            entities.append(QueryEntity(
                name=q,
                value=q,
                entity_type="value",
                confidence=0.9
            ))

        return entities

    def _extract_filters(self, query: str) -> Dict[str, Any]:
        """Extract filter conditions from query."""
        filters = {}

        for pattern in self._filter_patterns:
            matches = re.findall(pattern, query, re.IGNORECASE)
            for match in matches:
                if len(match) >= 3:
                    field = match[0]
                    operator = match[1]
                    value = match[2]

                    if operator in ('=', 'is', 'equals', 'equal'):
                        filters[field] = value
                    elif operator in ('greater', 'more', '>'):
                        filters[f"{field}_gt"] = value
                    elif operator in ('less', 'fewer', '<'):
                        filters[f"{field}_lt"] = value

        return filters

    def _extract_aggregations(self, query: str) -> List[str]:
        """Extract aggregation functions from query."""
        aggregations = []

        for agg, pattern in self._aggregation_patterns.items():
            if re.search(pattern, query, re.IGNORECASE):
                aggregations.append(agg)

        return aggregations if aggregations else ['count']  # Default to count

    def _extract_grouping(self, query: str) -> List[str]:
        """Extract grouping dimensions from query."""
        groups = []

        for pattern in self._group_patterns:
            matches = re.findall(pattern, query, re.IGNORECASE)
            for match in matches:
                groups.append(match[1])

        return groups

    def _extract_ordering(self, query: str) -> Optional[str]:
        """Extract ordering from query."""
        for pattern in self._order_patterns:
            match = re.search(pattern, query, re.IGNORECASE)
            if match:
                field = match.group(2)
                direction = match.group(3) if len(match.groups()) > 2 else 'desc'
                if direction and 'asc' in direction.lower():
                    return f"{field} ASC"
                return f"{field} DESC"

        return None

    def _extract_limit(self, query: str) -> Optional[int]:
        """Extract limit from query."""
        for pattern in self._limit_patterns:
            match = re.search(pattern, query, re.IGNORECASE)
            if match:
                return int(match.group(2))

        return None

    def _generate_sql(
        self,
        intent: QueryIntent,
        entities: List[QueryEntity],
        time_range: Optional[TimeRange],
        filters: Dict[str, Any],
        aggregations: List[str],
        group_by: List[str],
        order_by: Optional[str],
        limit: Optional[int]
    ) -> Optional[str]:
        """Generate SQL from parsed components."""
        if intent in (QueryIntent.HELP, QueryIntent.EXPLAIN, QueryIntent.UNKNOWN):
            return None

        # Find metrics and table
        metrics = [e for e in entities if e.entity_type == "metric"]
        dimensions = [e for e in entities if e.entity_type == "dimension"]

        if not metrics:
            metrics = [QueryEntity(name="*", value="*", entity_type="metric")]

        # Build SELECT clause
        select_parts = []
        for metric in metrics:
            if aggregations:
                for agg in aggregations:
                    select_parts.append(f"{agg.upper()}({metric.value})")
            else:
                select_parts.append(metric.value)

        for dim in group_by:
            if dim not in [m.value for m in metrics]:
                select_parts.insert(0, dim)

        select_clause = ", ".join(select_parts) if select_parts else "*"

        # Build FROM clause (default table)
        from_clause = "data"

        # Build WHERE clause
        where_parts = []
        if time_range:
            where_parts.append(f"date >= '{time_range.start.strftime('%Y-%m-%d')}'")
            where_parts.append(f"date <= '{time_range.end.strftime('%Y-%m-%d')}'")

        for field, value in filters.items():
            if field.endswith('_gt'):
                where_parts.append(f"{field[:-3]} > {value}")
            elif field.endswith('_lt'):
                where_parts.append(f"{field[:-3]} < {value}")
            else:
                where_parts.append(f"{field} = '{value}'")

        where_clause = " AND ".join(where_parts) if where_parts else ""

        # Build GROUP BY clause
        group_clause = ", ".join(group_by) if group_by else ""

        # Build ORDER BY clause
        order_clause = order_by if order_by else ""

        # Build LIMIT clause
        limit_clause = str(limit) if limit else ""

        # Assemble SQL
        sql = f"SELECT {select_clause} FROM {from_clause}"
        if where_clause:
            sql += f" WHERE {where_clause}"
        if group_clause:
            sql += f" GROUP BY {group_clause}"
        if order_clause:
            sql += f" ORDER BY {order_clause}"
        if limit_clause:
            sql += f" LIMIT {limit_clause}"

        return sql


# Factory function
def create_query_processor(
    metrics: Optional[List[str]] = None,
    dimensions: Optional[List[str]] = None
) -> QueryProcessor:
    """Create a configured query processor."""
    context = QueryContext(
        available_metrics=metrics or [],
        available_dimensions=dimensions or []
    )
    return QueryProcessor(context)
