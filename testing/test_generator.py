"""
AI-Powered Test Generation Engine
Owner: Dev (Coder Agent)

Automatically generates comprehensive test cases based on code analysis,
coverage gaps, and behavioral patterns.
"""

import ast
import hashlib
import random
import string
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set, Tuple, Type


class TestType(Enum):
    """Types of tests that can be generated."""
    UNIT = "unit"
    INTEGRATION = "integration"
    E2E = "end_to_end"
    PROPERTY = "property_based"
    MUTATION = "mutation"
    FUZZ = "fuzz"


class TestPriority(Enum):
    """Priority for generated tests."""
    CRITICAL = "critical"  # Core functionality
    HIGH = "high"          # Important paths
    MEDIUM = "medium"      # Standard coverage
    LOW = "low"            # Edge cases


@dataclass
class CoverageGap:
    """Represents an uncovered code section."""
    file_path: str
    start_line: int
    end_line: int
    function_name: Optional[str] = None
    class_name: Optional[str] = None
    gap_type: str = "branch"  # branch, line, function
    complexity: int = 1
    priority: TestPriority = TestPriority.MEDIUM

    def to_dict(self) -> Dict[str, Any]:
        return {
            "file_path": self.file_path,
            "lines": f"{self.start_line}-{self.end_line}",
            "function": self.function_name,
            "class": self.class_name,
            "gap_type": self.gap_type,
            "complexity": self.complexity,
            "priority": self.priority.value,
        }


@dataclass
class FunctionSignature:
    """Extracted function signature for test generation."""
    name: str
    parameters: List[Tuple[str, Optional[str]]]  # (name, type_hint)
    return_type: Optional[str] = None
    decorators: List[str] = field(default_factory=list)
    docstring: Optional[str] = None
    is_async: bool = False
    is_method: bool = False
    is_static: bool = False
    is_classmethod: bool = False
    class_name: Optional[str] = None
    complexity: int = 1

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "parameters": self.parameters,
            "return_type": self.return_type,
            "is_async": self.is_async,
            "class_name": self.class_name,
            "complexity": self.complexity,
        }


@dataclass
class GeneratedTest:
    """A generated test case."""
    id: str
    name: str
    test_type: TestType
    target_function: str
    target_file: str
    code: str
    description: str
    priority: TestPriority = TestPriority.MEDIUM
    estimated_coverage: float = 0.0
    dependencies: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "test_type": self.test_type.value,
            "target": f"{self.target_file}::{self.target_function}",
            "priority": self.priority.value,
            "coverage": f"{self.estimated_coverage:.1f}%",
            "tags": self.tags,
        }


@dataclass
class MutationResult:
    """Result of mutation testing."""
    original_code: str
    mutated_code: str
    mutation_type: str
    location: Tuple[int, int]  # (line, column)
    killed: bool = False
    surviving_test: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "mutation_type": self.mutation_type,
            "location": f"line {self.location[0]}, col {self.location[1]}",
            "killed": self.killed,
        }


class TestDataFactory:
    """
    Generates realistic test data for various types.
    """

    def __init__(self):
        self._generators: Dict[str, Callable[[], Any]] = {
            "str": self._generate_string,
            "int": self._generate_int,
            "float": self._generate_float,
            "bool": self._generate_bool,
            "list": self._generate_list,
            "dict": self._generate_dict,
            "None": lambda: None,
            "datetime": self._generate_datetime,
            "email": self._generate_email,
            "url": self._generate_url,
            "uuid": self._generate_uuid,
            "phone": self._generate_phone,
            "name": self._generate_name,
        }

        # Sample data pools
        self._names = ["Alice", "Bob", "Charlie", "Diana", "Eve", "Frank"]
        self._domains = ["example.com", "test.org", "demo.net"]
        self._words = ["quick", "brown", "fox", "jumps", "over", "lazy", "dog"]

    def generate(self, type_hint: Optional[str], context: str = "") -> Any:
        """Generate test data based on type hint and context."""
        if type_hint is None:
            return self._infer_from_context(context)

        # Handle Optional types
        if type_hint.startswith("Optional["):
            inner_type = type_hint[9:-1]
            if random.random() < 0.3:
                return None
            return self.generate(inner_type, context)

        # Handle List types
        if type_hint.startswith("List[") or type_hint.startswith("list["):
            inner_type = type_hint[5:-1]
            return [self.generate(inner_type) for _ in range(random.randint(1, 5))]

        # Handle Dict types
        if type_hint.startswith("Dict[") or type_hint.startswith("dict["):
            return self._generate_dict()

        # Check for semantic hints in parameter name
        if context:
            semantic_type = self._detect_semantic_type(context)
            if semantic_type and semantic_type in self._generators:
                return self._generators[semantic_type]()

        # Use type-based generator
        base_type = type_hint.split("[")[0].lower()
        if base_type in self._generators:
            return self._generators[base_type]()

        return self._generate_string()

    def _detect_semantic_type(self, context: str) -> Optional[str]:
        """Detect semantic type from parameter name."""
        context_lower = context.lower()

        if "email" in context_lower:
            return "email"
        if "url" in context_lower or "link" in context_lower:
            return "url"
        if "id" in context_lower or "uuid" in context_lower:
            return "uuid"
        if "phone" in context_lower or "tel" in context_lower:
            return "phone"
        if "name" in context_lower:
            return "name"
        if "count" in context_lower or "num" in context_lower:
            return "int"
        if "flag" in context_lower or "is_" in context_lower:
            return "bool"

        return None

    def _infer_from_context(self, context: str) -> Any:
        """Infer data type from context when no type hint available."""
        semantic = self._detect_semantic_type(context)
        if semantic:
            return self._generators[semantic]()
        return self._generate_string()

    def _generate_string(self) -> str:
        return " ".join(random.choices(self._words, k=random.randint(2, 5)))

    def _generate_int(self) -> int:
        return random.randint(1, 1000)

    def _generate_float(self) -> float:
        return round(random.uniform(0.0, 1000.0), 2)

    def _generate_bool(self) -> bool:
        return random.choice([True, False])

    def _generate_list(self) -> List[Any]:
        return [self._generate_string() for _ in range(random.randint(1, 5))]

    def _generate_dict(self) -> Dict[str, Any]:
        return {
            f"key_{i}": self._generate_string()
            for i in range(random.randint(1, 3))
        }

    def _generate_datetime(self) -> str:
        return datetime.now().isoformat()

    def _generate_email(self) -> str:
        name = random.choice(self._names).lower()
        domain = random.choice(self._domains)
        return f"{name}@{domain}"

    def _generate_url(self) -> str:
        domain = random.choice(self._domains)
        path = "/".join(random.choices(self._words, k=2))
        return f"https://{domain}/{path}"

    def _generate_uuid(self) -> str:
        return hashlib.md5(
            "".join(random.choices(string.ascii_letters, k=16)).encode()
        ).hexdigest()

    def _generate_phone(self) -> str:
        return f"+1-{random.randint(200,999)}-{random.randint(200,999)}-{random.randint(1000,9999)}"

    def _generate_name(self) -> str:
        return random.choice(self._names)

    def generate_edge_cases(self, type_hint: Optional[str]) -> List[Any]:
        """Generate edge case values for a type."""
        if type_hint is None:
            return [None, "", 0, [], {}]

        base_type = type_hint.split("[")[0].lower()

        edge_cases = {
            "str": ["", " ", "   ", "\n", "\t", "a" * 1000, "<script>alert('xss')</script>"],
            "int": [0, -1, 1, -2147483648, 2147483647],
            "float": [0.0, -0.0, float("inf"), float("-inf"), 0.1 + 0.2],
            "bool": [True, False],
            "list": [[], [None], [1] * 1000],
            "dict": [{}, {"": ""}, {None: None}],
        }

        return edge_cases.get(base_type, [None, ""])


class CodeAnalyzer:
    """
    Analyzes Python code to extract testable elements.
    """

    def __init__(self):
        self._complexity_weights = {
            ast.If: 1,
            ast.For: 2,
            ast.While: 2,
            ast.Try: 1,
            ast.ExceptHandler: 1,
            ast.With: 1,
            ast.Match: 2,
            ast.ListComp: 1,
            ast.DictComp: 1,
            ast.SetComp: 1,
            ast.GeneratorExp: 1,
        }

    def analyze_file(self, file_path: str, source_code: str) -> List[FunctionSignature]:
        """Analyze a Python file and extract function signatures."""
        try:
            tree = ast.parse(source_code)
        except SyntaxError:
            return []

        functions = []
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
                sig = self._extract_signature(node, file_path)
                functions.append(sig)

        return functions

    def _extract_signature(
        self,
        node: ast.FunctionDef,
        file_path: str,
        class_name: Optional[str] = None,
    ) -> FunctionSignature:
        """Extract function signature from AST node."""
        # Get parameters
        parameters = []
        for arg in node.args.args:
            type_hint = None
            if arg.annotation:
                type_hint = ast.unparse(arg.annotation)
            parameters.append((arg.arg, type_hint))

        # Get return type
        return_type = None
        if node.returns:
            return_type = ast.unparse(node.returns)

        # Get decorators
        decorators = [ast.unparse(d) for d in node.decorator_list]

        # Get docstring
        docstring = ast.get_docstring(node)

        # Calculate complexity
        complexity = self._calculate_complexity(node)

        # Determine method type
        is_static = any("staticmethod" in d for d in decorators)
        is_classmethod = any("classmethod" in d for d in decorators)
        is_method = len(parameters) > 0 and parameters[0][0] in ("self", "cls")

        return FunctionSignature(
            name=node.name,
            parameters=parameters,
            return_type=return_type,
            decorators=decorators,
            docstring=docstring,
            is_async=isinstance(node, ast.AsyncFunctionDef),
            is_method=is_method,
            is_static=is_static,
            is_classmethod=is_classmethod,
            class_name=class_name,
            complexity=complexity,
        )

    def _calculate_complexity(self, node: ast.AST) -> int:
        """Calculate cyclomatic complexity of a function."""
        complexity = 1  # Base complexity

        for child in ast.walk(node):
            for node_type, weight in self._complexity_weights.items():
                if isinstance(child, node_type):
                    complexity += weight
                    break

        return complexity

    def find_coverage_gaps(
        self,
        file_path: str,
        source_code: str,
        covered_lines: Set[int],
    ) -> List[CoverageGap]:
        """Find uncovered code sections."""
        try:
            tree = ast.parse(source_code)
        except SyntaxError:
            return []

        gaps = []
        all_lines = set(range(1, len(source_code.split("\n")) + 1))
        uncovered = all_lines - covered_lines

        # Group consecutive uncovered lines
        if not uncovered:
            return []

        sorted_uncovered = sorted(uncovered)
        current_start = sorted_uncovered[0]
        current_end = sorted_uncovered[0]

        for line in sorted_uncovered[1:]:
            if line == current_end + 1:
                current_end = line
            else:
                gaps.append(CoverageGap(
                    file_path=file_path,
                    start_line=current_start,
                    end_line=current_end,
                ))
                current_start = line
                current_end = line

        gaps.append(CoverageGap(
            file_path=file_path,
            start_line=current_start,
            end_line=current_end,
        ))

        return gaps


class TestTemplate(ABC):
    """Base class for test templates."""

    @abstractmethod
    def generate(
        self,
        function: FunctionSignature,
        data_factory: TestDataFactory,
    ) -> str:
        """Generate test code."""
        pass


class UnitTestTemplate(TestTemplate):
    """Template for unit tests."""

    def generate(
        self,
        function: FunctionSignature,
        data_factory: TestDataFactory,
    ) -> str:
        """Generate a unit test for the function."""
        test_name = f"test_{function.name}"

        # Generate test data for parameters
        param_setup = []
        param_calls = []

        for param_name, type_hint in function.parameters:
            if param_name in ("self", "cls"):
                continue

            value = data_factory.generate(type_hint, param_name)
            param_setup.append(f"    {param_name} = {repr(value)}")
            param_calls.append(param_name)

        setup_code = "\n".join(param_setup) if param_setup else "    # No parameters"
        call_args = ", ".join(param_calls)

        # Handle async functions
        if function.is_async:
            decorator = "@pytest.mark.asyncio\n"
            async_prefix = "async "
            await_prefix = "await "
        else:
            decorator = ""
            async_prefix = ""
            await_prefix = ""

        # Generate the test
        test_code = f'''
{decorator}def {test_name}():
    """Test {function.name} with generated data."""
    # Arrange
{setup_code}

    # Act
    result = {await_prefix}{function.name}({call_args})

    # Assert
    assert result is not None  # TODO: Add specific assertions
'''

        return test_code.strip()


class PropertyTestTemplate(TestTemplate):
    """Template for property-based tests using Hypothesis."""

    def generate(
        self,
        function: FunctionSignature,
        data_factory: TestDataFactory,
    ) -> str:
        """Generate a property-based test."""
        test_name = f"test_{function.name}_properties"

        # Map types to Hypothesis strategies
        strategies = []
        param_names = []

        for param_name, type_hint in function.parameters:
            if param_name in ("self", "cls"):
                continue

            strategy = self._type_to_strategy(type_hint)
            strategies.append(f"{param_name}={strategy}")
            param_names.append(param_name)

        strategy_decorator = f"@given({', '.join(strategies)})" if strategies else "@given()"
        params = ", ".join(param_names)

        test_code = f'''
from hypothesis import given, strategies as st

{strategy_decorator}
def {test_name}({params}):
    """Property-based test for {function.name}."""
    # The function should not raise unexpected exceptions
    try:
        result = {function.name}({params})
        # Add property assertions here
        # Example: assert invariant_holds(result)
    except (ValueError, TypeError) as e:
        pass  # Expected exceptions for invalid input
'''

        return test_code.strip()

    def _type_to_strategy(self, type_hint: Optional[str]) -> str:
        """Convert type hint to Hypothesis strategy."""
        if type_hint is None:
            return "st.text()"

        type_map = {
            "str": "st.text(max_size=100)",
            "int": "st.integers(min_value=-1000, max_value=1000)",
            "float": "st.floats(allow_nan=False, allow_infinity=False)",
            "bool": "st.booleans()",
            "list": "st.lists(st.text(), max_size=10)",
            "dict": "st.dictionaries(st.text(max_size=10), st.text(max_size=10))",
        }

        base_type = type_hint.split("[")[0].lower()
        return type_map.get(base_type, "st.text()")


class EdgeCaseTestTemplate(TestTemplate):
    """Template for edge case tests."""

    def generate(
        self,
        function: FunctionSignature,
        data_factory: TestDataFactory,
    ) -> str:
        """Generate edge case tests."""
        test_name = f"test_{function.name}_edge_cases"

        # Generate edge case test cases
        test_cases = []
        for param_name, type_hint in function.parameters:
            if param_name in ("self", "cls"):
                continue

            edge_cases = data_factory.generate_edge_cases(type_hint)
            for i, value in enumerate(edge_cases[:3]):  # Limit to 3 edge cases per param
                test_cases.append(f"        ({repr(value)},),  # Edge case for {param_name}")

        cases_code = "\n".join(test_cases) if test_cases else "        (None,),"

        test_code = f'''
import pytest

@pytest.mark.parametrize("input_value", [
{cases_code}
])
def {test_name}(input_value):
    """Test {function.name} with edge case inputs."""
    try:
        result = {function.name}(input_value)
        # Function should handle edge cases gracefully
    except (ValueError, TypeError, AttributeError) as e:
        # Expected exceptions for edge cases
        pass
'''

        return test_code.strip()


class MutationTester:
    """
    Performs mutation testing to identify weak tests.
    """

    def __init__(self):
        self._mutations = [
            ("==", "!=", "equality_negation"),
            ("!=", "==", "inequality_negation"),
            ("<", ">=", "less_than_boundary"),
            (">", "<=", "greater_than_boundary"),
            ("<=", ">", "less_equal_boundary"),
            (">=", "<", "greater_equal_boundary"),
            ("+", "-", "arithmetic_negation"),
            ("-", "+", "arithmetic_swap"),
            ("*", "/", "multiplication_swap"),
            ("True", "False", "boolean_flip"),
            ("False", "True", "boolean_flip"),
            ("and", "or", "logical_swap"),
            ("or", "and", "logical_swap"),
            ("return ", "return not ", "return_negation"),
        ]

    def generate_mutations(
        self,
        source_code: str,
        max_mutations: int = 10,
    ) -> List[MutationResult]:
        """Generate mutations for the source code."""
        mutations = []
        lines = source_code.split("\n")

        for line_num, line in enumerate(lines, 1):
            for original, mutated, mutation_type in self._mutations:
                if original in line and len(mutations) < max_mutations:
                    mutated_line = line.replace(original, mutated, 1)
                    mutated_lines = lines.copy()
                    mutated_lines[line_num - 1] = mutated_line

                    mutations.append(MutationResult(
                        original_code=line,
                        mutated_code=mutated_line,
                        mutation_type=mutation_type,
                        location=(line_num, line.find(original)),
                    ))

        return mutations

    def evaluate_mutation(
        self,
        mutation: MutationResult,
        test_runner: Callable[[str], bool],
        mutated_source: str,
    ) -> MutationResult:
        """Evaluate if a mutation is killed by tests."""
        # Run tests against mutated code
        tests_pass = test_runner(mutated_source)

        # If tests still pass, mutation survived (weak tests)
        mutation.killed = not tests_pass

        return mutation


class TestQualityScorer:
    """
    Scores the quality of generated tests.
    """

    def __init__(self):
        self._weights = {
            "coverage": 0.3,
            "assertions": 0.2,
            "edge_cases": 0.15,
            "readability": 0.15,
            "mutation_score": 0.2,
        }

    def score_test(self, test: GeneratedTest) -> Dict[str, float]:
        """Score a generated test."""
        scores = {
            "coverage": self._score_coverage(test),
            "assertions": self._score_assertions(test),
            "edge_cases": self._score_edge_cases(test),
            "readability": self._score_readability(test),
            "mutation_score": 0.5,  # Placeholder until mutation testing runs
        }

        # Calculate weighted total
        total = sum(
            scores[metric] * weight
            for metric, weight in self._weights.items()
        )

        return {
            **scores,
            "total": round(total, 2),
        }

    def _score_coverage(self, test: GeneratedTest) -> float:
        """Score based on estimated coverage."""
        return min(test.estimated_coverage / 100, 1.0)

    def _score_assertions(self, test: GeneratedTest) -> float:
        """Score based on number of assertions."""
        assertion_count = test.code.count("assert ")
        return min(assertion_count / 5, 1.0)

    def _score_edge_cases(self, test: GeneratedTest) -> float:
        """Score based on edge case coverage."""
        edge_indicators = ["None", "[]", "{}", '""', "0", "-1", "boundary"]
        count = sum(1 for ind in edge_indicators if ind in test.code)
        return min(count / len(edge_indicators), 1.0)

    def _score_readability(self, test: GeneratedTest) -> float:
        """Score based on test readability."""
        lines = test.code.split("\n")

        # Check for good practices
        has_docstring = '"""' in test.code or "'''" in test.code
        has_arrange_act_assert = "# Arrange" in test.code or "# Act" in test.code
        reasonable_length = 5 <= len(lines) <= 50

        score = 0.0
        if has_docstring:
            score += 0.4
        if has_arrange_act_assert:
            score += 0.3
        if reasonable_length:
            score += 0.3

        return score


class TestGenerator:
    """
    Main test generation engine.
    """

    def __init__(self):
        self._analyzer = CodeAnalyzer()
        self._data_factory = TestDataFactory()
        self._mutation_tester = MutationTester()
        self._quality_scorer = TestQualityScorer()

        self._templates: Dict[TestType, TestTemplate] = {
            TestType.UNIT: UnitTestTemplate(),
            TestType.PROPERTY: PropertyTestTemplate(),
            TestType.FUZZ: EdgeCaseTestTemplate(),
        }

        self._generated_tests: Dict[str, GeneratedTest] = {}

    def generate_tests(
        self,
        file_path: str,
        source_code: str,
        test_types: Optional[List[TestType]] = None,
        coverage_data: Optional[Set[int]] = None,
    ) -> List[GeneratedTest]:
        """Generate tests for a source file."""
        if test_types is None:
            test_types = [TestType.UNIT, TestType.PROPERTY]

        # Analyze source code
        functions = self._analyzer.analyze_file(file_path, source_code)

        # Find coverage gaps if coverage data provided
        gaps = []
        if coverage_data is not None:
            gaps = self._analyzer.find_coverage_gaps(file_path, source_code, coverage_data)

        # Prioritize functions
        prioritized = self._prioritize_functions(functions, gaps)

        # Generate tests
        generated = []
        for func, priority in prioritized:
            for test_type in test_types:
                if test_type in self._templates:
                    test = self._generate_test(func, test_type, file_path, priority)
                    generated.append(test)
                    self._generated_tests[test.id] = test

        return generated

    def _prioritize_functions(
        self,
        functions: List[FunctionSignature],
        gaps: List[CoverageGap],
    ) -> List[Tuple[FunctionSignature, TestPriority]]:
        """Prioritize functions for test generation."""
        prioritized = []

        for func in functions:
            # Skip private functions by default
            if func.name.startswith("_") and not func.name.startswith("__"):
                priority = TestPriority.LOW
            elif func.complexity > 10:
                priority = TestPriority.CRITICAL
            elif func.complexity > 5:
                priority = TestPriority.HIGH
            else:
                priority = TestPriority.MEDIUM

            prioritized.append((func, priority))

        # Sort by priority
        priority_order = {
            TestPriority.CRITICAL: 0,
            TestPriority.HIGH: 1,
            TestPriority.MEDIUM: 2,
            TestPriority.LOW: 3,
        }

        prioritized.sort(key=lambda x: priority_order[x[1]])

        return prioritized

    def _generate_test(
        self,
        func: FunctionSignature,
        test_type: TestType,
        file_path: str,
        priority: TestPriority,
    ) -> GeneratedTest:
        """Generate a single test."""
        template = self._templates[test_type]
        code = template.generate(func, self._data_factory)

        test_id = hashlib.md5(
            f"{file_path}:{func.name}:{test_type.value}".encode()
        ).hexdigest()[:12]

        return GeneratedTest(
            id=test_id,
            name=f"test_{func.name}_{test_type.value}",
            test_type=test_type,
            target_function=func.name,
            target_file=file_path,
            code=code,
            description=f"Auto-generated {test_type.value} test for {func.name}",
            priority=priority,
            estimated_coverage=self._estimate_coverage(func, test_type),
            tags=[test_type.value, priority.value],
        )

    def _estimate_coverage(
        self,
        func: FunctionSignature,
        test_type: TestType,
    ) -> float:
        """Estimate coverage for a test type."""
        base_coverage = {
            TestType.UNIT: 60.0,
            TestType.PROPERTY: 75.0,
            TestType.FUZZ: 50.0,
            TestType.E2E: 40.0,
            TestType.INTEGRATION: 55.0,
        }

        coverage = base_coverage.get(test_type, 50.0)

        # Adjust based on complexity
        if func.complexity > 10:
            coverage *= 0.7
        elif func.complexity > 5:
            coverage *= 0.85

        return min(coverage, 100.0)

    def generate_mutation_tests(
        self,
        source_code: str,
        existing_tests: List[GeneratedTest],
    ) -> List[MutationResult]:
        """Generate mutation tests to find weak spots."""
        mutations = self._mutation_tester.generate_mutations(source_code)
        return mutations

    def score_tests(
        self,
        tests: List[GeneratedTest],
    ) -> Dict[str, Dict[str, float]]:
        """Score all generated tests."""
        return {
            test.id: self._quality_scorer.score_test(test)
            for test in tests
        }

    def generate_test_file(
        self,
        tests: List[GeneratedTest],
        module_name: str,
    ) -> str:
        """Generate a complete test file."""
        imports = [
            "import pytest",
            "from hypothesis import given, strategies as st",
            "",
            f"# Auto-generated tests for {module_name}",
            f"# Generated at: {datetime.now().isoformat()}",
            "",
        ]

        test_code = "\n\n".join(test.code for test in tests)

        return "\n".join(imports) + "\n\n" + test_code

    def get_recommendations(
        self,
        file_path: str,
        source_code: str,
    ) -> List[Dict[str, Any]]:
        """Get test generation recommendations."""
        functions = self._analyzer.analyze_file(file_path, source_code)

        recommendations = []
        for func in functions:
            rec = {
                "function": func.name,
                "complexity": func.complexity,
                "recommended_tests": [],
                "priority": "medium",
            }

            if func.complexity > 10:
                rec["priority"] = "critical"
                rec["recommended_tests"] = ["unit", "property", "mutation"]
            elif func.complexity > 5:
                rec["priority"] = "high"
                rec["recommended_tests"] = ["unit", "property"]
            else:
                rec["recommended_tests"] = ["unit"]

            if func.is_async:
                rec["notes"] = "Async function - ensure proper async test handling"

            recommendations.append(rec)

        return recommendations


# Global test generator instance
test_generator = TestGenerator()
