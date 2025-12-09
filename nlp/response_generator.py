"""
Response Generator

Generate natural language responses from data and results.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime
from enum import Enum


class ResponseType(Enum):
    """Types of responses."""
    TEXT = "text"
    TABLE = "table"
    CHART = "chart"
    LIST = "list"
    ERROR = "error"
    CLARIFICATION = "clarification"
    CONFIRMATION = "confirmation"
    SUGGESTION = "suggestion"


@dataclass
class Response:
    """A generated response."""
    response_type: ResponseType
    text: str
    data: Optional[Any] = None

    # Rich content
    table_data: Optional[Dict[str, Any]] = None
    chart_data: Optional[Dict[str, Any]] = None
    suggestions: List[str] = field(default_factory=list)

    # Metadata
    confidence: float = 1.0
    source: str = ""
    generated_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.response_type.value,
            "text": self.text,
            "data": self.data,
            "table_data": self.table_data,
            "chart_data": self.chart_data,
            "suggestions": self.suggestions,
            "confidence": self.confidence,
        }


class ResponseFormatter:
    """
    Formats data into response-friendly structures.
    """

    def format_number(
        self,
        value: float,
        precision: int = 2,
        prefix: str = "",
        suffix: str = ""
    ) -> str:
        """Format a number with optional prefix/suffix."""
        if abs(value) >= 1_000_000_000:
            formatted = f"{value / 1_000_000_000:.{precision}f}B"
        elif abs(value) >= 1_000_000:
            formatted = f"{value / 1_000_000:.{precision}f}M"
        elif abs(value) >= 1_000:
            formatted = f"{value / 1_000:.{precision}f}K"
        else:
            formatted = f"{value:.{precision}f}"

        return f"{prefix}{formatted}{suffix}"

    def format_percentage(self, value: float, precision: int = 1) -> str:
        """Format as percentage."""
        return f"{value:.{precision}f}%"

    def format_change(
        self,
        current: float,
        previous: float,
        show_direction: bool = True
    ) -> str:
        """Format a change/comparison."""
        if previous == 0:
            return "N/A"

        change = current - previous
        change_pct = (change / abs(previous)) * 100

        direction = "increased" if change > 0 else "decreased" if change < 0 else "unchanged"
        arrow = "+" if change > 0 else ""

        if show_direction:
            return f"{direction} by {arrow}{change_pct:.1f}%"
        return f"{arrow}{change_pct:.1f}%"

    def format_list(
        self,
        items: List[str],
        conjunction: str = "and",
        max_items: int = 5
    ) -> str:
        """Format a list of items in natural language."""
        if not items:
            return ""

        if len(items) == 1:
            return items[0]

        if len(items) == 2:
            return f"{items[0]} {conjunction} {items[1]}"

        if len(items) > max_items:
            displayed = items[:max_items]
            remaining = len(items) - max_items
            return f"{', '.join(displayed)}, {conjunction} {remaining} more"

        return f"{', '.join(items[:-1])}, {conjunction} {items[-1]}"

    def format_time_range(
        self,
        start: datetime,
        end: datetime
    ) -> str:
        """Format a time range."""
        if start.date() == end.date():
            return f"on {start.strftime('%B %d, %Y')}"

        return f"from {start.strftime('%B %d')} to {end.strftime('%B %d, %Y')}"


class ResponseGenerator:
    """
    Generates natural language responses.

    Features:
    - Template-based responses
    - Dynamic data insertion
    - Context-aware generation
    - Multi-format output
    """

    def __init__(self):
        self.formatter = ResponseFormatter()
        self._templates: Dict[str, Dict[str, str]] = {}
        self._setup_templates()

    def _setup_templates(self) -> None:
        """Set up response templates."""
        self._templates = {
            # Query responses
            "metric_value": {
                "simple": "The {metric} is {value}.",
                "with_change": "The {metric} is {value}, {change} compared to {period}.",
                "with_target": "The {metric} is {value}, which is {target_status} the target of {target}.",
            },
            "aggregate": {
                "sum": "The total {metric} is {value}.",
                "count": "There are {value} {metric}.",
                "average": "The average {metric} is {value}.",
                "max": "The highest {metric} is {value}.",
                "min": "The lowest {metric} is {value}.",
            },
            "comparison": {
                "simple": "{metric_a} ({value_a}) is {comparison} {metric_b} ({value_b}).",
                "percentage": "{metric_a} is {difference}% {direction} than {metric_b}.",
            },
            "trend": {
                "increasing": "{metric} has been increasing, growing by {change}% over the period.",
                "decreasing": "{metric} has been declining, dropping by {change}% over the period.",
                "stable": "{metric} has remained relatively stable over the period.",
                "volatile": "{metric} has shown high volatility over the period.",
            },
            "list_results": {
                "with_count": "Found {count} results. Here are the top items:",
                "empty": "No results found matching your criteria.",
                "single": "Found 1 result: {item}.",
            },
            # Action responses
            "action_success": {
                "create": "Successfully created {item}.",
                "update": "Successfully updated {item}.",
                "delete": "Successfully deleted {item}.",
                "export": "Successfully exported {item} to {format}.",
            },
            "action_error": {
                "generic": "Sorry, I couldn't complete that action: {error}",
                "permission": "You don't have permission to {action} {item}.",
                "not_found": "Couldn't find {item}.",
            },
            # Clarification
            "clarification": {
                "ambiguous": "I found multiple matches for '{term}'. Did you mean: {options}?",
                "missing_info": "I need more information. {question}",
                "confirm": "Just to confirm, you want to {action}?",
            },
            # Suggestions
            "suggestions": {
                "did_you_mean": "Did you mean: {suggestions}?",
                "also_try": "You might also want to try: {suggestions}.",
                "related": "Related queries: {suggestions}.",
            },
            # Errors
            "error": {
                "generic": "I'm sorry, something went wrong. Please try again.",
                "no_data": "No data available for {item}.",
                "invalid_query": "I didn't understand that query. {hint}",
            },
            # Greetings
            "greeting": {
                "morning": "Good morning! How can I help you today?",
                "afternoon": "Good afternoon! What would you like to know?",
                "evening": "Good evening! How can I assist you?",
                "default": "Hello! How can I help you?",
            },
        }

    def generate(
        self,
        template_category: str,
        template_name: str,
        data: Dict[str, Any],
        response_type: ResponseType = ResponseType.TEXT
    ) -> Response:
        """Generate a response from a template."""
        templates = self._templates.get(template_category, {})
        template = templates.get(template_name, templates.get("simple", "{data}"))

        # Format data values
        formatted_data = self._format_data(data)

        # Fill template
        try:
            text = template.format(**formatted_data)
        except KeyError as e:
            text = f"Error generating response: missing {e}"

        return Response(
            response_type=response_type,
            text=text,
            data=data,
            confidence=1.0
        )

    def generate_metric_response(
        self,
        metric_name: str,
        value: float,
        previous_value: Optional[float] = None,
        target: Optional[float] = None,
        period: str = "last period"
    ) -> Response:
        """Generate a response for a metric value."""
        data = {
            "metric": metric_name,
            "value": self.formatter.format_number(value),
        }

        template_name = "simple"

        if previous_value is not None:
            data["change"] = self.formatter.format_change(value, previous_value)
            data["period"] = period
            template_name = "with_change"

        if target is not None:
            target_diff = ((value - target) / target) * 100
            if target_diff >= 0:
                data["target_status"] = f"{target_diff:.1f}% above"
            else:
                data["target_status"] = f"{abs(target_diff):.1f}% below"
            data["target"] = self.formatter.format_number(target)
            template_name = "with_target"

        return self.generate("metric_value", template_name, data)

    def generate_aggregate_response(
        self,
        aggregation: str,
        metric_name: str,
        value: float
    ) -> Response:
        """Generate a response for an aggregation."""
        data = {
            "metric": metric_name,
            "value": self.formatter.format_number(value),
        }

        return self.generate("aggregate", aggregation, data)

    def generate_comparison_response(
        self,
        metric_a: str,
        value_a: float,
        metric_b: str,
        value_b: float
    ) -> Response:
        """Generate a comparison response."""
        difference = ((value_a - value_b) / value_b) * 100 if value_b != 0 else 0

        if value_a > value_b:
            comparison = "higher than"
            direction = "higher"
        elif value_a < value_b:
            comparison = "lower than"
            direction = "lower"
        else:
            comparison = "equal to"
            direction = "equal to"

        data = {
            "metric_a": metric_a,
            "value_a": self.formatter.format_number(value_a),
            "metric_b": metric_b,
            "value_b": self.formatter.format_number(value_b),
            "comparison": comparison,
            "difference": f"{abs(difference):.1f}",
            "direction": direction,
        }

        return self.generate("comparison", "percentage", data)

    def generate_trend_response(
        self,
        metric_name: str,
        trend_type: str,
        change_percent: float
    ) -> Response:
        """Generate a trend analysis response."""
        data = {
            "metric": metric_name,
            "change": f"{abs(change_percent):.1f}",
        }

        return self.generate("trend", trend_type, data)

    def generate_list_response(
        self,
        items: List[Dict[str, Any]],
        item_template: str = "{name}"
    ) -> Response:
        """Generate a list response."""
        if not items:
            return self.generate("list_results", "empty", {}, ResponseType.TEXT)

        if len(items) == 1:
            item_str = item_template.format(**items[0])
            return self.generate(
                "list_results", "single",
                {"item": item_str},
                ResponseType.TEXT
            )

        # Build table data
        table_data = {
            "columns": list(items[0].keys()) if items else [],
            "rows": [list(item.values()) for item in items],
        }

        response = self.generate(
            "list_results", "with_count",
            {"count": len(items)},
            ResponseType.TABLE
        )
        response.table_data = table_data

        return response

    def generate_clarification(
        self,
        term: str,
        options: List[str]
    ) -> Response:
        """Generate a clarification request."""
        data = {
            "term": term,
            "options": self.formatter.format_list(options, "or"),
        }

        response = self.generate(
            "clarification", "ambiguous",
            data,
            ResponseType.CLARIFICATION
        )
        response.suggestions = options

        return response

    def generate_error(
        self,
        error_type: str,
        details: Dict[str, Any]
    ) -> Response:
        """Generate an error response."""
        return self.generate(
            "error", error_type,
            details,
            ResponseType.ERROR
        )

    def generate_greeting(self) -> Response:
        """Generate a greeting response."""
        hour = datetime.now().hour

        if 5 <= hour < 12:
            template = "morning"
        elif 12 <= hour < 17:
            template = "afternoon"
        elif 17 <= hour < 22:
            template = "evening"
        else:
            template = "default"

        return self.generate("greeting", template, {})

    def _format_data(self, data: Dict[str, Any]) -> Dict[str, str]:
        """Format data values for template insertion."""
        formatted = {}

        for key, value in data.items():
            if isinstance(value, float):
                formatted[key] = self.formatter.format_number(value)
            elif isinstance(value, datetime):
                formatted[key] = value.strftime("%B %d, %Y")
            elif isinstance(value, list):
                formatted[key] = self.formatter.format_list(
                    [str(v) for v in value]
                )
            else:
                formatted[key] = str(value)

        return formatted

    def add_template(
        self,
        category: str,
        name: str,
        template: str
    ) -> None:
        """Add a custom template."""
        if category not in self._templates:
            self._templates[category] = {}

        self._templates[category][name] = template


# Global response generator
response_generator = ResponseGenerator()
