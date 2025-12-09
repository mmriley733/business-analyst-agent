"""
Testing Framework

Automated test generation, fixtures, mocking,
property-based testing, and coverage reporting.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Type, Set, Union
from enum import Enum
from datetime import datetime
import uuid
import inspect
import random
import string
import asyncio
from abc import ABC, abstractmethod


class TestType(Enum):
    """Types of tests."""
    UNIT = "unit"
    INTEGRATION = "integration"
    E2E = "e2e"
    PERFORMANCE = "performance"
    PROPERTY = "property"
    SNAPSHOT = "snapshot"
    CONTRACT = "contract"
    SMOKE = "smoke"


class TestStatus(Enum):
    """Test execution status."""
    PENDING = "pending"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"


class AssertionType(Enum):
    """Types of assertions."""
    EQUALS = "equals"
    NOT_EQUALS = "not_equals"
    TRUE = "true"
    FALSE = "false"
    NONE = "none"
    NOT_NONE = "not_none"
    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"
    GREATER_THAN = "greater_than"
    LESS_THAN = "less_than"
    INSTANCE_OF = "instance_of"
    RAISES = "raises"
    MATCHES = "matches"


@dataclass
class Assertion:
    """Test assertion."""
    assertion_type: AssertionType
    actual: Any
    expected: Any = None
    message: str = ""
    passed: bool = False

    def evaluate(self) -> bool:
        """Evaluate the assertion."""
        try:
            if self.assertion_type == AssertionType.EQUALS:
                self.passed = self.actual == self.expected
            elif self.assertion_type == AssertionType.NOT_EQUALS:
                self.passed = self.actual != self.expected
            elif self.assertion_type == AssertionType.TRUE:
                self.passed = bool(self.actual) is True
            elif self.assertion_type == AssertionType.FALSE:
                self.passed = bool(self.actual) is False
            elif self.assertion_type == AssertionType.NONE:
                self.passed = self.actual is None
            elif self.assertion_type == AssertionType.NOT_NONE:
                self.passed = self.actual is not None
            elif self.assertion_type == AssertionType.CONTAINS:
                self.passed = self.expected in self.actual
            elif self.assertion_type == AssertionType.NOT_CONTAINS:
                self.passed = self.expected not in self.actual
            elif self.assertion_type == AssertionType.GREATER_THAN:
                self.passed = self.actual > self.expected
            elif self.assertion_type == AssertionType.LESS_THAN:
                self.passed = self.actual < self.expected
            elif self.assertion_type == AssertionType.INSTANCE_OF:
                self.passed = isinstance(self.actual, self.expected)
            elif self.assertion_type == AssertionType.MATCHES:
                import re
                self.passed = bool(re.match(self.expected, str(self.actual)))
            else:
                self.passed = False

            return self.passed
        except Exception:
            self.passed = False
            return False


@dataclass
class TestCase:
    """Test case definition."""
    id: str
    name: str
    description: str
    test_type: TestType
    function: Optional[Callable] = None
    assertions: List[Assertion] = field(default_factory=list)
    setup: Optional[Callable] = None
    teardown: Optional[Callable] = None
    tags: List[str] = field(default_factory=list)
    timeout_seconds: float = 30.0
    retry_count: int = 0
    skip: bool = False
    skip_reason: str = ""
    parameters: List[Dict[str, Any]] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "test_type": self.test_type.value,
            "tags": self.tags,
            "timeout_seconds": self.timeout_seconds,
            "skip": self.skip,
            "skip_reason": self.skip_reason,
            "parameter_count": len(self.parameters)
        }


@dataclass
class TestResult:
    """Result of test execution."""
    test_id: str
    test_name: str
    status: TestStatus
    duration_ms: float
    assertions_passed: int = 0
    assertions_failed: int = 0
    error_message: str = ""
    stack_trace: str = ""
    output: str = ""
    retries: int = 0
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "test_id": self.test_id,
            "test_name": self.test_name,
            "status": self.status.value,
            "duration_ms": self.duration_ms,
            "assertions_passed": self.assertions_passed,
            "assertions_failed": self.assertions_failed,
            "error_message": self.error_message,
            "timestamp": self.timestamp.isoformat()
        }


@dataclass
class TestSuite:
    """Collection of test cases."""
    id: str
    name: str
    description: str
    tests: List[TestCase] = field(default_factory=list)
    setup_suite: Optional[Callable] = None
    teardown_suite: Optional[Callable] = None
    tags: List[str] = field(default_factory=list)
    parallel: bool = False
    max_workers: int = 4

    def add_test(self, test: TestCase) -> None:
        """Add a test case."""
        self.tests.append(test)

    def get_tests_by_type(self, test_type: TestType) -> List[TestCase]:
        """Get tests by type."""
        return [t for t in self.tests if t.test_type == test_type]

    def get_tests_by_tag(self, tag: str) -> List[TestCase]:
        """Get tests by tag."""
        return [t for t in self.tests if tag in t.tags]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "test_count": len(self.tests),
            "tags": self.tags,
            "parallel": self.parallel
        }


@dataclass
class TestFixture:
    """Test fixture for setup/teardown."""
    name: str
    scope: str = "function"  # function, class, module, session
    setup: Optional[Callable] = None
    teardown: Optional[Callable] = None
    data: Dict[str, Any] = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)

    def get(self, key: str, default: Any = None) -> Any:
        """Get fixture data."""
        return self.data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """Set fixture data."""
        self.data[key] = value


class MockFactory:
    """Factory for creating mock objects."""

    def __init__(self):
        self.mocks: Dict[str, Any] = {}
        self.call_history: Dict[str, List[Dict[str, Any]]] = {}
        self.return_values: Dict[str, Any] = {}
        self.side_effects: Dict[str, Callable] = {}

    def create_mock(
        self,
        name: str,
        spec: Optional[Type] = None,
        return_value: Any = None,
        side_effect: Optional[Callable] = None
    ) -> Callable:
        """Create a mock function."""
        self.call_history[name] = []

        if return_value is not None:
            self.return_values[name] = return_value

        if side_effect is not None:
            self.side_effects[name] = side_effect

        def mock_fn(*args, **kwargs):
            self.call_history[name].append({
                "args": args,
                "kwargs": kwargs,
                "timestamp": datetime.now().isoformat()
            })

            if name in self.side_effects:
                return self.side_effects[name](*args, **kwargs)

            return self.return_values.get(name)

        self.mocks[name] = mock_fn
        return mock_fn

    def create_async_mock(
        self,
        name: str,
        return_value: Any = None,
        side_effect: Optional[Callable] = None
    ) -> Callable:
        """Create an async mock function."""
        self.call_history[name] = []

        if return_value is not None:
            self.return_values[name] = return_value

        if side_effect is not None:
            self.side_effects[name] = side_effect

        async def async_mock_fn(*args, **kwargs):
            self.call_history[name].append({
                "args": args,
                "kwargs": kwargs,
                "timestamp": datetime.now().isoformat()
            })

            if name in self.side_effects:
                result = self.side_effects[name](*args, **kwargs)
                if asyncio.iscoroutine(result):
                    return await result
                return result

            return self.return_values.get(name)

        self.mocks[name] = async_mock_fn
        return async_mock_fn

    def create_spy(self, target: Callable, name: str) -> Callable:
        """Create a spy that wraps an existing function."""
        self.call_history[name] = []

        def spy_fn(*args, **kwargs):
            self.call_history[name].append({
                "args": args,
                "kwargs": kwargs,
                "timestamp": datetime.now().isoformat()
            })
            return target(*args, **kwargs)

        self.mocks[name] = spy_fn
        return spy_fn

    def get_call_count(self, name: str) -> int:
        """Get number of times mock was called."""
        return len(self.call_history.get(name, []))

    def get_calls(self, name: str) -> List[Dict[str, Any]]:
        """Get all calls to mock."""
        return self.call_history.get(name, [])

    def was_called_with(self, name: str, *args, **kwargs) -> bool:
        """Check if mock was called with specific arguments."""
        for call in self.call_history.get(name, []):
            if call["args"] == args and call["kwargs"] == kwargs:
                return True
        return False

    def reset(self, name: Optional[str] = None) -> None:
        """Reset mock call history."""
        if name:
            self.call_history[name] = []
        else:
            self.call_history.clear()


class TestDataGenerator:
    """Generate test data."""

    @staticmethod
    def random_string(length: int = 10) -> str:
        """Generate random string."""
        return ''.join(random.choices(string.ascii_letters, k=length))

    @staticmethod
    def random_email() -> str:
        """Generate random email."""
        return f"{TestDataGenerator.random_string(8)}@example.com"

    @staticmethod
    def random_int(min_val: int = 0, max_val: int = 1000) -> int:
        """Generate random integer."""
        return random.randint(min_val, max_val)

    @staticmethod
    def random_float(min_val: float = 0.0, max_val: float = 1000.0) -> float:
        """Generate random float."""
        return random.uniform(min_val, max_val)

    @staticmethod
    def random_bool() -> bool:
        """Generate random boolean."""
        return random.choice([True, False])

    @staticmethod
    def random_choice(options: List[Any]) -> Any:
        """Random choice from list."""
        return random.choice(options)

    @staticmethod
    def random_list(generator: Callable, count: int = 5) -> List[Any]:
        """Generate list of random values."""
        return [generator() for _ in range(count)]

    @staticmethod
    def random_dict(keys: List[str], value_generator: Callable) -> Dict[str, Any]:
        """Generate dictionary with random values."""
        return {key: value_generator() for key in keys}

    @staticmethod
    def uuid() -> str:
        """Generate UUID."""
        return str(uuid.uuid4())


class TestGenerator:
    """
    Automated test generator.

    Generates test cases from function signatures,
    docstrings, and code analysis.
    """

    def __init__(self):
        self.generated_tests: List[TestCase] = []
        self.data_generator = TestDataGenerator()

    def generate_from_function(
        self,
        func: Callable,
        test_type: TestType = TestType.UNIT,
        include_edge_cases: bool = True
    ) -> List[TestCase]:
        """Generate tests from a function."""
        tests = []
        sig = inspect.signature(func)
        doc = inspect.getdoc(func) or ""

        # Basic test case
        test = TestCase(
            id=f"TEST-{uuid.uuid4().hex[:8]}",
            name=f"test_{func.__name__}_basic",
            description=f"Basic test for {func.__name__}",
            test_type=test_type,
            tags=["generated", "basic"]
        )
        tests.append(test)

        # Generate parameter-based tests
        for param_name, param in sig.parameters.items():
            if param_name in ['self', 'cls']:
                continue

            # Type-based test generation
            if param.annotation != inspect.Parameter.empty:
                type_tests = self._generate_type_tests(
                    func, param_name, param.annotation
                )
                tests.extend(type_tests)

        # Edge case tests
        if include_edge_cases:
            edge_tests = self._generate_edge_case_tests(func, sig)
            tests.extend(edge_tests)

        self.generated_tests.extend(tests)
        return tests

    def _generate_type_tests(
        self,
        func: Callable,
        param_name: str,
        param_type: Type
    ) -> List[TestCase]:
        """Generate tests based on parameter type."""
        tests = []

        if param_type == str:
            # Empty string test
            tests.append(TestCase(
                id=f"TEST-{uuid.uuid4().hex[:8]}",
                name=f"test_{func.__name__}_{param_name}_empty_string",
                description=f"Test {param_name} with empty string",
                test_type=TestType.UNIT,
                tags=["generated", "type-based", "string"],
                parameters=[{param_name: ""}]
            ))
            # Long string test
            tests.append(TestCase(
                id=f"TEST-{uuid.uuid4().hex[:8]}",
                name=f"test_{func.__name__}_{param_name}_long_string",
                description=f"Test {param_name} with long string",
                test_type=TestType.UNIT,
                tags=["generated", "type-based", "string"],
                parameters=[{param_name: "a" * 1000}]
            ))

        elif param_type == int:
            # Zero test
            tests.append(TestCase(
                id=f"TEST-{uuid.uuid4().hex[:8]}",
                name=f"test_{func.__name__}_{param_name}_zero",
                description=f"Test {param_name} with zero",
                test_type=TestType.UNIT,
                tags=["generated", "type-based", "int"],
                parameters=[{param_name: 0}]
            ))
            # Negative test
            tests.append(TestCase(
                id=f"TEST-{uuid.uuid4().hex[:8]}",
                name=f"test_{func.__name__}_{param_name}_negative",
                description=f"Test {param_name} with negative value",
                test_type=TestType.UNIT,
                tags=["generated", "type-based", "int"],
                parameters=[{param_name: -1}]
            ))

        elif param_type == bool:
            tests.append(TestCase(
                id=f"TEST-{uuid.uuid4().hex[:8]}",
                name=f"test_{func.__name__}_{param_name}_true",
                description=f"Test {param_name} with True",
                test_type=TestType.UNIT,
                tags=["generated", "type-based", "bool"],
                parameters=[{param_name: True}]
            ))
            tests.append(TestCase(
                id=f"TEST-{uuid.uuid4().hex[:8]}",
                name=f"test_{func.__name__}_{param_name}_false",
                description=f"Test {param_name} with False",
                test_type=TestType.UNIT,
                tags=["generated", "type-based", "bool"],
                parameters=[{param_name: False}]
            ))

        return tests

    def _generate_edge_case_tests(
        self,
        func: Callable,
        sig: inspect.Signature
    ) -> List[TestCase]:
        """Generate edge case tests."""
        tests = []

        # None parameter test
        for param_name, param in sig.parameters.items():
            if param_name in ['self', 'cls']:
                continue

            if param.default is None or param.annotation == Optional:
                tests.append(TestCase(
                    id=f"TEST-{uuid.uuid4().hex[:8]}",
                    name=f"test_{func.__name__}_{param_name}_none",
                    description=f"Test {param_name} with None",
                    test_type=TestType.UNIT,
                    tags=["generated", "edge-case", "none"],
                    parameters=[{param_name: None}]
                ))

        return tests

    def generate_from_class(
        self,
        cls: Type,
        test_type: TestType = TestType.UNIT
    ) -> TestSuite:
        """Generate test suite from a class."""
        suite = TestSuite(
            id=f"SUITE-{uuid.uuid4().hex[:8]}",
            name=f"Test{cls.__name__}",
            description=f"Generated tests for {cls.__name__}",
            tags=["generated"]
        )

        # Generate tests for each public method
        for name, method in inspect.getmembers(cls, predicate=inspect.isfunction):
            if not name.startswith('_'):
                tests = self.generate_from_function(method, test_type)
                for test in tests:
                    suite.add_test(test)

        return suite

    def generate_property_tests(
        self,
        func: Callable,
        properties: List[Callable[[Any], bool]],
        num_examples: int = 100
    ) -> TestCase:
        """Generate property-based test."""
        return TestCase(
            id=f"TEST-{uuid.uuid4().hex[:8]}",
            name=f"test_{func.__name__}_properties",
            description=f"Property-based test for {func.__name__}",
            test_type=TestType.PROPERTY,
            tags=["generated", "property-based"],
            parameters=[{"num_examples": num_examples}]
        )


class PropertyBasedTester:
    """Property-based testing framework."""

    def __init__(self, seed: Optional[int] = None):
        if seed is not None:
            random.seed(seed)
        self.data_generator = TestDataGenerator()

    def forall(
        self,
        func: Callable,
        generators: Dict[str, Callable],
        property_fn: Callable[[Any], bool],
        num_examples: int = 100
    ) -> TestResult:
        """Test a property holds for all generated inputs."""
        start_time = datetime.now()
        failures = []

        for i in range(num_examples):
            # Generate inputs
            inputs = {name: gen() for name, gen in generators.items()}

            try:
                result = func(**inputs)
                if not property_fn(result):
                    failures.append({
                        "example": i,
                        "inputs": inputs,
                        "result": result,
                        "error": "Property failed"
                    })
            except Exception as e:
                failures.append({
                    "example": i,
                    "inputs": inputs,
                    "error": str(e)
                })

        duration = (datetime.now() - start_time).total_seconds() * 1000

        return TestResult(
            test_id=f"PROP-{uuid.uuid4().hex[:8]}",
            test_name=f"property_test_{func.__name__}",
            status=TestStatus.PASSED if not failures else TestStatus.FAILED,
            duration_ms=duration,
            assertions_passed=num_examples - len(failures),
            assertions_failed=len(failures),
            error_message=str(failures[0]) if failures else ""
        )

    def shrink(
        self,
        failing_input: Any,
        func: Callable,
        property_fn: Callable[[Any], bool]
    ) -> Any:
        """Shrink failing input to minimal example."""
        if isinstance(failing_input, str):
            # Try shorter strings
            for i in range(len(failing_input), 0, -1):
                shorter = failing_input[:i]
                try:
                    result = func(shorter)
                    if not property_fn(result):
                        failing_input = shorter
                except Exception:
                    failing_input = shorter

        elif isinstance(failing_input, int):
            # Try smaller integers
            current = failing_input
            while abs(current) > 0:
                try:
                    smaller = current // 2
                    result = func(smaller)
                    if not property_fn(result):
                        current = smaller
                    else:
                        break
                except Exception:
                    current = current // 2

            failing_input = current

        elif isinstance(failing_input, list):
            # Try shorter lists
            for i in range(len(failing_input), 0, -1):
                shorter = failing_input[:i]
                try:
                    result = func(shorter)
                    if not property_fn(result):
                        failing_input = shorter
                except Exception:
                    failing_input = shorter

        return failing_input


class TestRunner:
    """Execute test suites and cases."""

    def __init__(self):
        self.results: List[TestResult] = []
        self.fixtures: Dict[str, TestFixture] = {}

    def register_fixture(self, fixture: TestFixture) -> None:
        """Register a fixture."""
        self.fixtures[fixture.name] = fixture

    async def run_test(self, test: TestCase) -> TestResult:
        """Run a single test case."""
        if test.skip:
            return TestResult(
                test_id=test.id,
                test_name=test.name,
                status=TestStatus.SKIPPED,
                duration_ms=0,
                error_message=test.skip_reason
            )

        start_time = datetime.now()
        assertions_passed = 0
        assertions_failed = 0
        error_message = ""
        stack_trace = ""
        retries = 0

        try:
            # Run setup
            if test.setup:
                if asyncio.iscoroutinefunction(test.setup):
                    await test.setup()
                else:
                    test.setup()

            # Run test function
            if test.function:
                for params in (test.parameters or [{}]):
                    try:
                        if asyncio.iscoroutinefunction(test.function):
                            await asyncio.wait_for(
                                test.function(**params),
                                timeout=test.timeout_seconds
                            )
                        else:
                            test.function(**params)
                    except asyncio.TimeoutError:
                        raise TimeoutError(f"Test timed out after {test.timeout_seconds}s")

            # Evaluate assertions
            for assertion in test.assertions:
                if assertion.evaluate():
                    assertions_passed += 1
                else:
                    assertions_failed += 1

            status = TestStatus.PASSED if assertions_failed == 0 else TestStatus.FAILED

        except Exception as e:
            import traceback
            status = TestStatus.ERROR
            error_message = str(e)
            stack_trace = traceback.format_exc()

        finally:
            # Run teardown
            if test.teardown:
                try:
                    if asyncio.iscoroutinefunction(test.teardown):
                        await test.teardown()
                    else:
                        test.teardown()
                except Exception:
                    pass

        duration = (datetime.now() - start_time).total_seconds() * 1000

        result = TestResult(
            test_id=test.id,
            test_name=test.name,
            status=status,
            duration_ms=duration,
            assertions_passed=assertions_passed,
            assertions_failed=assertions_failed,
            error_message=error_message,
            stack_trace=stack_trace,
            retries=retries
        )

        self.results.append(result)
        return result

    async def run_suite(
        self,
        suite: TestSuite,
        filter_tags: Optional[List[str]] = None
    ) -> List[TestResult]:
        """Run a test suite."""
        results = []

        # Filter tests
        tests = suite.tests
        if filter_tags:
            tests = [t for t in tests if any(tag in t.tags for tag in filter_tags)]

        # Run suite setup
        if suite.setup_suite:
            if asyncio.iscoroutinefunction(suite.setup_suite):
                await suite.setup_suite()
            else:
                suite.setup_suite()

        try:
            if suite.parallel:
                # Run tests in parallel
                tasks = [self.run_test(test) for test in tests]
                results = await asyncio.gather(*tasks)
            else:
                # Run tests sequentially
                for test in tests:
                    result = await self.run_test(test)
                    results.append(result)

        finally:
            # Run suite teardown
            if suite.teardown_suite:
                if asyncio.iscoroutinefunction(suite.teardown_suite):
                    await suite.teardown_suite()
                else:
                    suite.teardown_suite()

        return list(results)

    def get_summary(self) -> Dict[str, Any]:
        """Get test run summary."""
        passed = sum(1 for r in self.results if r.status == TestStatus.PASSED)
        failed = sum(1 for r in self.results if r.status == TestStatus.FAILED)
        errored = sum(1 for r in self.results if r.status == TestStatus.ERROR)
        skipped = sum(1 for r in self.results if r.status == TestStatus.SKIPPED)
        total_duration = sum(r.duration_ms for r in self.results)

        return {
            "total": len(self.results),
            "passed": passed,
            "failed": failed,
            "errored": errored,
            "skipped": skipped,
            "pass_rate": passed / len(self.results) * 100 if self.results else 0,
            "total_duration_ms": total_duration,
            "average_duration_ms": total_duration / len(self.results) if self.results else 0
        }


class CoverageReporter:
    """Test coverage reporting."""

    def __init__(self):
        self.coverage_data: Dict[str, Dict[str, Any]] = {}

    def record_coverage(
        self,
        file_path: str,
        lines_covered: Set[int],
        lines_total: Set[int],
        branches_covered: Optional[Set[int]] = None,
        branches_total: Optional[Set[int]] = None
    ) -> None:
        """Record coverage for a file."""
        self.coverage_data[file_path] = {
            "lines_covered": lines_covered,
            "lines_total": lines_total,
            "branches_covered": branches_covered or set(),
            "branches_total": branches_total or set(),
            "line_coverage": len(lines_covered) / len(lines_total) * 100 if lines_total else 0,
            "branch_coverage": (
                len(branches_covered or set()) / len(branches_total or {1}) * 100
                if branches_total else 0
            )
        }

    def get_file_coverage(self, file_path: str) -> Optional[Dict[str, Any]]:
        """Get coverage for a specific file."""
        return self.coverage_data.get(file_path)

    def get_total_coverage(self) -> Dict[str, Any]:
        """Get total coverage across all files."""
        total_lines_covered = 0
        total_lines = 0
        total_branches_covered = 0
        total_branches = 0

        for data in self.coverage_data.values():
            total_lines_covered += len(data["lines_covered"])
            total_lines += len(data["lines_total"])
            total_branches_covered += len(data["branches_covered"])
            total_branches += len(data["branches_total"])

        return {
            "files": len(self.coverage_data),
            "line_coverage": total_lines_covered / total_lines * 100 if total_lines else 0,
            "branch_coverage": total_branches_covered / total_branches * 100 if total_branches else 0,
            "lines_covered": total_lines_covered,
            "lines_total": total_lines,
            "branches_covered": total_branches_covered,
            "branches_total": total_branches
        }

    def generate_report(self, format: str = "text") -> str:
        """Generate coverage report."""
        total = self.get_total_coverage()

        if format == "text":
            lines = [
                "=" * 60,
                "COVERAGE REPORT",
                "=" * 60,
                f"Files: {total['files']}",
                f"Line Coverage: {total['line_coverage']:.2f}%",
                f"Branch Coverage: {total['branch_coverage']:.2f}%",
                "",
                "FILE BREAKDOWN:",
                "-" * 60
            ]

            for file_path, data in self.coverage_data.items():
                lines.append(
                    f"{file_path}: {data['line_coverage']:.2f}% lines, "
                    f"{data['branch_coverage']:.2f}% branches"
                )

            lines.append("=" * 60)
            return "\n".join(lines)

        elif format == "json":
            import json
            return json.dumps({
                "summary": total,
                "files": {
                    path: {
                        "line_coverage": data["line_coverage"],
                        "branch_coverage": data["branch_coverage"],
                        "lines_covered": list(data["lines_covered"]),
                        "lines_total": list(data["lines_total"])
                    }
                    for path, data in self.coverage_data.items()
                }
            }, indent=2)

        return ""

    def check_threshold(
        self,
        line_threshold: float = 80.0,
        branch_threshold: float = 70.0
    ) -> Dict[str, Any]:
        """Check if coverage meets thresholds."""
        total = self.get_total_coverage()

        return {
            "line_coverage_met": total["line_coverage"] >= line_threshold,
            "branch_coverage_met": total["branch_coverage"] >= branch_threshold,
            "line_coverage": total["line_coverage"],
            "branch_coverage": total["branch_coverage"],
            "line_threshold": line_threshold,
            "branch_threshold": branch_threshold
        }
