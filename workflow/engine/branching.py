"""
Conditional Branching

Support for complex branching logic in workflows.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Union
from enum import Enum


class ConditionOperator(Enum):
    """Operators for conditions."""
    EQUALS = "=="
    NOT_EQUALS = "!="
    GREATER = ">"
    LESS = "<"
    GREATER_EQUAL = ">="
    LESS_EQUAL = "<="
    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"
    STARTS_WITH = "starts_with"
    ENDS_WITH = "ends_with"
    MATCHES = "matches"  # Regex
    IN = "in"
    NOT_IN = "not_in"
    IS_NULL = "is_null"
    IS_NOT_NULL = "is_not_null"
    IS_EMPTY = "is_empty"
    IS_NOT_EMPTY = "is_not_empty"


class LogicalOperator(Enum):
    """Logical operators."""
    AND = "and"
    OR = "or"
    NOT = "not"


@dataclass
class BranchCondition:
    """A single condition in a branch."""
    left: str                       # Variable or value
    operator: ConditionOperator
    right: Optional[Any] = None     # Value to compare against

    def evaluate(self, context: Dict[str, Any]) -> bool:
        """Evaluate this condition."""
        left_value = self._resolve_value(self.left, context)
        right_value = self._resolve_value(self.right, context) if self.right is not None else None

        if self.operator == ConditionOperator.EQUALS:
            return left_value == right_value
        elif self.operator == ConditionOperator.NOT_EQUALS:
            return left_value != right_value
        elif self.operator == ConditionOperator.GREATER:
            return left_value > right_value
        elif self.operator == ConditionOperator.LESS:
            return left_value < right_value
        elif self.operator == ConditionOperator.GREATER_EQUAL:
            return left_value >= right_value
        elif self.operator == ConditionOperator.LESS_EQUAL:
            return left_value <= right_value
        elif self.operator == ConditionOperator.CONTAINS:
            return right_value in left_value
        elif self.operator == ConditionOperator.NOT_CONTAINS:
            return right_value not in left_value
        elif self.operator == ConditionOperator.STARTS_WITH:
            return str(left_value).startswith(str(right_value))
        elif self.operator == ConditionOperator.ENDS_WITH:
            return str(left_value).endswith(str(right_value))
        elif self.operator == ConditionOperator.MATCHES:
            import re
            return bool(re.match(str(right_value), str(left_value)))
        elif self.operator == ConditionOperator.IN:
            return left_value in right_value
        elif self.operator == ConditionOperator.NOT_IN:
            return left_value not in right_value
        elif self.operator == ConditionOperator.IS_NULL:
            return left_value is None
        elif self.operator == ConditionOperator.IS_NOT_NULL:
            return left_value is not None
        elif self.operator == ConditionOperator.IS_EMPTY:
            return not left_value
        elif self.operator == ConditionOperator.IS_NOT_EMPTY:
            return bool(left_value)

        return False

    def _resolve_value(self, value: Any, context: Dict[str, Any]) -> Any:
        """Resolve a value, potentially from context."""
        if isinstance(value, str) and value.startswith("${") and value.endswith("}"):
            var_path = value[2:-1]
            return self._get_nested(context, var_path)
        return value

    def _get_nested(self, data: Dict, path: str) -> Any:
        """Get a nested value from a dictionary."""
        parts = path.split(".")
        current = data
        for part in parts:
            if isinstance(current, dict):
                current = current.get(part)
            else:
                return None
        return current


@dataclass
class CompositeCondition:
    """A composite condition combining multiple conditions."""
    operator: LogicalOperator
    conditions: List[Union[BranchCondition, "CompositeCondition"]] = field(default_factory=list)

    def evaluate(self, context: Dict[str, Any]) -> bool:
        """Evaluate the composite condition."""
        if self.operator == LogicalOperator.AND:
            return all(c.evaluate(context) for c in self.conditions)
        elif self.operator == LogicalOperator.OR:
            return any(c.evaluate(context) for c in self.conditions)
        elif self.operator == LogicalOperator.NOT:
            if self.conditions:
                return not self.conditions[0].evaluate(context)
        return False


@dataclass
class ConditionalBranch:
    """A conditional branch with a condition and target."""
    name: str
    condition: Union[BranchCondition, CompositeCondition]
    target_step: str
    priority: int = 0  # Higher priority evaluated first

    def evaluate(self, context: Dict[str, Any]) -> bool:
        """Evaluate if this branch should be taken."""
        return self.condition.evaluate(context)


@dataclass
class SwitchNode:
    """A switch node with multiple branches."""
    id: str
    name: str
    variable: str  # Variable to switch on
    cases: Dict[Any, str] = field(default_factory=dict)  # value -> target_step
    default: Optional[str] = None

    def evaluate(self, context: Dict[str, Any]) -> Optional[str]:
        """Determine which branch to take."""
        value = context.get(self.variable)

        # Check cases
        if value in self.cases:
            return self.cases[value]

        return self.default


class BranchEvaluator:
    """Evaluate branching logic."""

    def __init__(self):
        self._custom_functions: Dict[str, Callable] = {}

    def register_function(self, name: str, func: Callable) -> None:
        """Register a custom function for use in conditions."""
        self._custom_functions[name] = func

    def evaluate_branches(
        self,
        branches: List[ConditionalBranch],
        context: Dict[str, Any]
    ) -> Optional[str]:
        """Evaluate branches and return the first matching target."""
        # Sort by priority
        sorted_branches = sorted(branches, key=lambda b: -b.priority)

        for branch in sorted_branches:
            if branch.evaluate(context):
                return branch.target_step

        return None

    def evaluate_switch(
        self,
        switch: SwitchNode,
        context: Dict[str, Any]
    ) -> Optional[str]:
        """Evaluate a switch node."""
        return switch.evaluate(context)

    def build_condition(self, spec: Dict[str, Any]) -> Union[BranchCondition, CompositeCondition]:
        """Build a condition from a specification."""
        if "operator" in spec and spec["operator"] in [op.value for op in LogicalOperator]:
            # Composite condition
            return CompositeCondition(
                operator=LogicalOperator(spec["operator"]),
                conditions=[self.build_condition(c) for c in spec.get("conditions", [])]
            )
        else:
            # Simple condition
            return BranchCondition(
                left=spec.get("left", ""),
                operator=ConditionOperator(spec.get("operator", "==")),
                right=spec.get("right")
            )

    def evaluate_expression(self, expression: str, context: Dict[str, Any]) -> Any:
        """Evaluate a string expression."""
        # Handle function calls
        import re
        func_match = re.match(r"(\w+)\((.*)\)", expression.strip())
        if func_match:
            func_name = func_match.group(1)
            args_str = func_match.group(2)

            if func_name in self._custom_functions:
                # Parse arguments
                args = [self._resolve_arg(a.strip(), context) for a in args_str.split(",") if a.strip()]
                return self._custom_functions[func_name](*args)

        # Simple variable reference
        if expression.startswith("${") and expression.endswith("}"):
            var_path = expression[2:-1]
            return self._get_nested(context, var_path)

        return expression

    def _resolve_arg(self, arg: str, context: Dict[str, Any]) -> Any:
        """Resolve an argument value."""
        if arg.startswith("${") and arg.endswith("}"):
            var_path = arg[2:-1]
            return self._get_nested(context, var_path)
        if arg.startswith('"') and arg.endswith('"'):
            return arg[1:-1]
        if arg.isdigit():
            return int(arg)
        try:
            return float(arg)
        except ValueError:
            return arg

    def _get_nested(self, data: Dict, path: str) -> Any:
        """Get nested value."""
        parts = path.split(".")
        current = data
        for part in parts:
            if isinstance(current, dict):
                current = current.get(part)
            elif isinstance(current, list) and part.isdigit():
                current = current[int(part)]
            else:
                return None
        return current


# Built-in condition functions
def register_builtin_functions(evaluator: BranchEvaluator) -> None:
    """Register built-in functions."""

    def is_business_hours() -> bool:
        from datetime import datetime
        now = datetime.now()
        return 9 <= now.hour < 17 and now.weekday() < 5

    def is_weekend() -> bool:
        from datetime import datetime
        return datetime.now().weekday() >= 5

    def random_bool(probability: float = 0.5) -> bool:
        import random
        return random.random() < probability

    def length(value: Any) -> int:
        return len(value) if value else 0

    def to_lower(value: str) -> str:
        return value.lower() if value else ""

    def to_upper(value: str) -> str:
        return value.upper() if value else ""

    evaluator.register_function("is_business_hours", is_business_hours)
    evaluator.register_function("is_weekend", is_weekend)
    evaluator.register_function("random", random_bool)
    evaluator.register_function("length", length)
    evaluator.register_function("lower", to_lower)
    evaluator.register_function("upper", to_upper)
