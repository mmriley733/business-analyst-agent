"""
Intelligent Test Prioritization Engine
Owner: Quinn (QA Agent)

ML-based test ordering with impact analysis, risk-based selection,
and historical failure pattern recognition for optimal test execution.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Optional
import hashlib
import re
import ast
import math


class TestPriority(Enum):
    """Test priority levels."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    SKIP = "skip"


class TestImpact(Enum):
    """Test impact categories."""
    SMOKE = "smoke"
    REGRESSION = "regression"
    INTEGRATION = "integration"
    UNIT = "unit"
    E2E = "e2e"
    PERFORMANCE = "performance"


@dataclass
class TestHistory:
    """Historical test execution data."""
    test_id: str
    total_runs: int = 0
    failures: int = 0
    last_failure: Optional[datetime] = None
    avg_duration_ms: float = 0.0
    flaky_count: int = 0
    last_run: Optional[datetime] = None
    consecutive_passes: int = 0
    consecutive_failures: int = 0

    @property
    def failure_rate(self) -> float:
        """Calculate failure rate."""
        if self.total_runs == 0:
            return 0.0
        return self.failures / self.total_runs

    @property
    def is_flaky(self) -> bool:
        """Check if test is flaky."""
        return self.flaky_count >= 3

    def record_result(self, passed: bool, duration_ms: float) -> None:
        """Record a test execution result."""
        self.total_runs += 1
        self.last_run = datetime.now()

        # Update running average for duration
        self.avg_duration_ms = (
            (self.avg_duration_ms * (self.total_runs - 1) + duration_ms)
            / self.total_runs
        )

        if passed:
            if self.consecutive_failures > 0:
                self.flaky_count += 1
            self.consecutive_passes += 1
            self.consecutive_failures = 0
        else:
            if self.consecutive_passes > 0:
                self.flaky_count += 1
            self.failures += 1
            self.last_failure = datetime.now()
            self.consecutive_failures += 1
            self.consecutive_passes = 0


@dataclass
class FailurePattern:
    """Detected failure pattern."""
    pattern_id: str
    description: str
    affected_tests: list[str]
    trigger_conditions: dict[str, Any]
    confidence: float
    occurrences: int
    last_seen: datetime

    def matches(self, context: dict[str, Any]) -> bool:
        """Check if pattern matches current context."""
        for key, value in self.trigger_conditions.items():
            if key not in context:
                return False
            if isinstance(value, list):
                if context[key] not in value:
                    return False
            elif context[key] != value:
                return False
        return True


@dataclass
class RiskScore:
    """Risk assessment for a test."""
    test_id: str
    base_score: float
    change_impact_score: float
    history_score: float
    dependency_score: float
    time_score: float

    @property
    def total_score(self) -> float:
        """Calculate weighted total risk score."""
        weights = {
            'base': 0.15,
            'change_impact': 0.35,
            'history': 0.25,
            'dependency': 0.15,
            'time': 0.10
        }
        return (
            self.base_score * weights['base'] +
            self.change_impact_score * weights['change_impact'] +
            self.history_score * weights['history'] +
            self.dependency_score * weights['dependency'] +
            self.time_score * weights['time']
        )

    @property
    def priority(self) -> TestPriority:
        """Determine priority from score."""
        score = self.total_score
        if score >= 0.8:
            return TestPriority.CRITICAL
        elif score >= 0.6:
            return TestPriority.HIGH
        elif score >= 0.4:
            return TestPriority.MEDIUM
        elif score >= 0.2:
            return TestPriority.LOW
        else:
            return TestPriority.SKIP


@dataclass
class ChangeImpact:
    """Impact analysis for code changes."""
    changed_files: list[str]
    changed_functions: list[str]
    changed_classes: list[str]
    affected_modules: list[str]
    dependency_depth: int
    risk_level: str

    def affects_test(self, test: 'TestCase') -> float:
        """Calculate how much change affects a test (0-1)."""
        score = 0.0

        # Direct file match
        for cf in self.changed_files:
            if cf in test.covered_files:
                score += 0.4
                break

        # Function/method match
        for func in self.changed_functions:
            if func in test.covered_functions:
                score += 0.3
                break

        # Module match
        for module in self.affected_modules:
            if any(module in f for f in test.covered_files):
                score += 0.2
                break

        # Dependency match
        if any(dep in self.affected_modules for dep in test.dependencies):
            score += 0.1

        return min(score, 1.0)


@dataclass
class TestCase:
    """Test case with metadata for prioritization."""
    test_id: str
    name: str
    file_path: str
    impact_type: TestImpact
    covered_files: list[str] = field(default_factory=list)
    covered_functions: list[str] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    estimated_duration_ms: float = 1000.0
    priority_override: Optional[TestPriority] = None

    @classmethod
    def from_pytest(cls, item: dict[str, Any]) -> 'TestCase':
        """Create TestCase from pytest item."""
        test_id = hashlib.md5(
            f"{item.get('file', '')}::{item.get('name', '')}".encode()
        ).hexdigest()[:12]

        # Determine impact type from markers or path
        impact = TestImpact.UNIT
        markers = item.get('markers', [])
        path = item.get('file', '')

        if 'smoke' in markers or 'smoke' in path:
            impact = TestImpact.SMOKE
        elif 'e2e' in markers or 'e2e' in path:
            impact = TestImpact.E2E
        elif 'integration' in markers or 'integration' in path:
            impact = TestImpact.INTEGRATION
        elif 'performance' in markers or 'perf' in path:
            impact = TestImpact.PERFORMANCE

        return cls(
            test_id=test_id,
            name=item.get('name', ''),
            file_path=item.get('file', ''),
            impact_type=impact,
            tags=markers
        )


class CoverageAnalyzer:
    """Analyzes test coverage and file relationships."""

    def __init__(self) -> None:
        self.coverage_map: dict[str, list[str]] = {}  # test_id -> covered files
        self.reverse_map: dict[str, list[str]] = {}   # file -> test_ids

    def load_coverage(self, coverage_data: dict[str, Any]) -> None:
        """Load coverage data from coverage.py or similar."""
        for test_id, files in coverage_data.items():
            self.coverage_map[test_id] = files
            for f in files:
                if f not in self.reverse_map:
                    self.reverse_map[f] = []
                self.reverse_map[f].append(test_id)

    def get_tests_for_files(self, files: list[str]) -> list[str]:
        """Get all tests that cover given files."""
        tests = set()
        for f in files:
            if f in self.reverse_map:
                tests.update(self.reverse_map[f])
        return list(tests)

    def get_coverage_for_test(self, test_id: str) -> list[str]:
        """Get files covered by a test."""
        return self.coverage_map.get(test_id, [])

    def analyze_coverage_gaps(self, all_files: list[str]) -> dict[str, Any]:
        """Find files with no test coverage."""
        covered = set(self.reverse_map.keys())
        uncovered = [f for f in all_files if f not in covered]

        return {
            'total_files': len(all_files),
            'covered_files': len(covered),
            'uncovered_files': uncovered,
            'coverage_percent': (len(covered) / len(all_files) * 100) if all_files else 0
        }


class ImpactAnalyzer:
    """Analyzes code change impact on tests."""

    def __init__(self, project_root: str = ".") -> None:
        self.project_root = project_root
        self.dependency_graph: dict[str, list[str]] = {}

    def analyze_changes(
        self,
        changed_files: list[str],
        diff_content: Optional[str] = None
    ) -> ChangeImpact:
        """Analyze impact of code changes."""
        changed_functions: list[str] = []
        changed_classes: list[str] = []
        affected_modules: set[str] = set()

        # Parse diff to find changed functions/classes
        if diff_content:
            changed_functions, changed_classes = self._parse_diff(diff_content)

        # Find affected modules
        for f in changed_files:
            module = self._file_to_module(f)
            affected_modules.add(module)

            # Add dependent modules
            deps = self._get_dependents(module)
            affected_modules.update(deps)

        # Calculate dependency depth
        depth = self._calculate_dependency_depth(changed_files)

        # Assess risk level
        risk = self._assess_risk(changed_files, changed_functions)

        return ChangeImpact(
            changed_files=changed_files,
            changed_functions=changed_functions,
            changed_classes=changed_classes,
            affected_modules=list(affected_modules),
            dependency_depth=depth,
            risk_level=risk
        )

    def _parse_diff(self, diff: str) -> tuple[list[str], list[str]]:
        """Parse diff to extract changed functions and classes."""
        functions = []
        classes = []

        # Match function definitions
        func_pattern = r'^\+\s*(?:async\s+)?def\s+(\w+)'
        for match in re.finditer(func_pattern, diff, re.MULTILINE):
            functions.append(match.group(1))

        # Match class definitions
        class_pattern = r'^\+\s*class\s+(\w+)'
        for match in re.finditer(class_pattern, diff, re.MULTILINE):
            classes.append(match.group(1))

        # Match modified functions (context lines)
        context_func = r'^@@.*@@.*def\s+(\w+)'
        for match in re.finditer(context_func, diff, re.MULTILINE):
            if match.group(1) not in functions:
                functions.append(match.group(1))

        return functions, classes

    def _file_to_module(self, file_path: str) -> str:
        """Convert file path to module name."""
        module = file_path.replace('/', '.').replace('\\', '.')
        if module.endswith('.py'):
            module = module[:-3]
        return module

    def _get_dependents(self, module: str) -> list[str]:
        """Get modules that depend on given module."""
        return self.dependency_graph.get(module, [])

    def _calculate_dependency_depth(self, files: list[str]) -> int:
        """Calculate how deep in dependency tree the changes are."""
        max_depth = 0
        for f in files:
            module = self._file_to_module(f)
            depth = self._get_depth(module)
            max_depth = max(max_depth, depth)
        return max_depth

    def _get_depth(self, module: str, visited: Optional[set] = None) -> int:
        """Get dependency depth for a module."""
        if visited is None:
            visited = set()

        if module in visited:
            return 0
        visited.add(module)

        deps = self.dependency_graph.get(module, [])
        if not deps:
            return 0

        return 1 + max(self._get_depth(d, visited) for d in deps)

    def _assess_risk(self, files: list[str], functions: list[str]) -> str:
        """Assess overall risk level of changes."""
        high_risk_patterns = [
            'auth', 'security', 'payment', 'database', 'migration',
            'config', 'settings', 'credential', 'encrypt', 'decrypt'
        ]

        for f in files + functions:
            f_lower = f.lower()
            if any(p in f_lower for p in high_risk_patterns):
                return 'high'

        if len(files) > 10 or len(functions) > 20:
            return 'high'
        elif len(files) > 5 or len(functions) > 10:
            return 'medium'
        else:
            return 'low'

    def build_dependency_graph(self, files: list[str]) -> None:
        """Build dependency graph from source files."""
        for file_path in files:
            if not file_path.endswith('.py'):
                continue

            try:
                with open(file_path, 'r') as f:
                    content = f.read()

                tree = ast.parse(content)
                module = self._file_to_module(file_path)

                imports = []
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            imports.append(alias.name)
                    elif isinstance(node, ast.ImportFrom):
                        if node.module:
                            imports.append(node.module)

                # Add reverse dependencies
                for imp in imports:
                    if imp not in self.dependency_graph:
                        self.dependency_graph[imp] = []
                    self.dependency_graph[imp].append(module)

            except Exception:
                continue


class RiskCalculator:
    """Calculates risk scores for test prioritization."""

    def __init__(self) -> None:
        self.history_store: dict[str, TestHistory] = {}

    def calculate_risk(
        self,
        test: TestCase,
        change_impact: Optional[ChangeImpact] = None,
        history: Optional[TestHistory] = None
    ) -> RiskScore:
        """Calculate comprehensive risk score for a test."""
        # Base score from test type
        base_score = self._base_score(test)

        # Change impact score
        change_score = 0.0
        if change_impact:
            change_score = change_impact.affects_test(test)

        # History score
        history_score = 0.0
        if history:
            history_score = self._history_score(history)

        # Dependency score
        dep_score = self._dependency_score(test)

        # Time score (recently modified tests get priority)
        time_score = self._time_score(history)

        return RiskScore(
            test_id=test.test_id,
            base_score=base_score,
            change_impact_score=change_score,
            history_score=history_score,
            dependency_score=dep_score,
            time_score=time_score
        )

    def _base_score(self, test: TestCase) -> float:
        """Base score from test type and tags."""
        type_scores = {
            TestImpact.SMOKE: 1.0,
            TestImpact.E2E: 0.8,
            TestImpact.INTEGRATION: 0.6,
            TestImpact.REGRESSION: 0.5,
            TestImpact.UNIT: 0.3,
            TestImpact.PERFORMANCE: 0.4
        }

        score = type_scores.get(test.impact_type, 0.5)

        # Boost for critical tags
        critical_tags = ['critical', 'security', 'auth', 'payment']
        if any(tag in test.tags for tag in critical_tags):
            score = min(score + 0.2, 1.0)

        return score

    def _history_score(self, history: TestHistory) -> float:
        """Score based on historical failure patterns."""
        score = 0.0

        # Failure rate contribution
        score += history.failure_rate * 0.5

        # Recent failure boost
        if history.last_failure:
            days_since = (datetime.now() - history.last_failure).days
            if days_since < 7:
                score += 0.3
            elif days_since < 30:
                score += 0.1

        # Flaky test penalty (run more to confirm)
        if history.is_flaky:
            score += 0.2

        # Consecutive failures
        if history.consecutive_failures > 0:
            score += min(history.consecutive_failures * 0.1, 0.3)

        return min(score, 1.0)

    def _dependency_score(self, test: TestCase) -> float:
        """Score based on dependency count."""
        dep_count = len(test.dependencies)
        # More dependencies = higher risk
        return min(dep_count / 10, 1.0)

    def _time_score(self, history: Optional[TestHistory]) -> float:
        """Score based on time since last run."""
        if not history or not history.last_run:
            return 1.0  # Never run = high priority

        days_since = (datetime.now() - history.last_run).days
        if days_since > 30:
            return 1.0
        elif days_since > 7:
            return 0.7
        elif days_since > 1:
            return 0.4
        else:
            return 0.1


class PatternRecognizer:
    """Recognizes failure patterns for predictive prioritization."""

    def __init__(self) -> None:
        self.patterns: list[FailurePattern] = []
        self.failure_events: list[dict[str, Any]] = []

    def record_failure(
        self,
        test_id: str,
        context: dict[str, Any],
        error_message: str
    ) -> None:
        """Record a test failure for pattern analysis."""
        self.failure_events.append({
            'test_id': test_id,
            'context': context,
            'error': error_message,
            'timestamp': datetime.now()
        })

        # Analyze for new patterns periodically
        if len(self.failure_events) % 10 == 0:
            self._analyze_patterns()

    def get_predicted_failures(
        self,
        tests: list[TestCase],
        context: dict[str, Any]
    ) -> list[tuple[str, float]]:
        """Predict which tests are likely to fail."""
        predictions = []

        for test in tests:
            probability = 0.0

            for pattern in self.patterns:
                if test.test_id in pattern.affected_tests:
                    if pattern.matches(context):
                        probability = max(probability, pattern.confidence)

            if probability > 0:
                predictions.append((test.test_id, probability))

        return sorted(predictions, key=lambda x: x[1], reverse=True)

    def _analyze_patterns(self) -> None:
        """Analyze failure events to detect patterns."""
        if len(self.failure_events) < 5:
            return

        # Group failures by test
        by_test: dict[str, list[dict]] = {}
        for event in self.failure_events:
            test_id = event['test_id']
            if test_id not in by_test:
                by_test[test_id] = []
            by_test[test_id].append(event)

        # Find tests that fail together
        time_window = timedelta(minutes=5)
        co_failures: dict[str, dict[str, int]] = {}

        for i, event1 in enumerate(self.failure_events):
            for event2 in self.failure_events[i+1:]:
                if abs((event1['timestamp'] - event2['timestamp'])) < time_window:
                    t1, t2 = event1['test_id'], event2['test_id']
                    if t1 not in co_failures:
                        co_failures[t1] = {}
                    if t2 not in co_failures[t1]:
                        co_failures[t1][t2] = 0
                    co_failures[t1][t2] += 1

        # Create patterns for frequently co-failing tests
        for t1, others in co_failures.items():
            for t2, count in others.items():
                if count >= 3:
                    pattern_id = hashlib.md5(f"{t1}:{t2}".encode()).hexdigest()[:8]

                    # Check if pattern exists
                    existing = next(
                        (p for p in self.patterns if p.pattern_id == pattern_id),
                        None
                    )

                    if existing:
                        existing.occurrences = count
                        existing.last_seen = datetime.now()
                    else:
                        self.patterns.append(FailurePattern(
                            pattern_id=pattern_id,
                            description=f"Tests {t1} and {t2} fail together",
                            affected_tests=[t1, t2],
                            trigger_conditions={},
                            confidence=min(count / 10, 0.9),
                            occurrences=count,
                            last_seen=datetime.now()
                        ))

    def get_failure_clusters(self) -> list[list[str]]:
        """Get clusters of tests that tend to fail together."""
        clusters: list[set[str]] = []

        for pattern in self.patterns:
            if len(pattern.affected_tests) < 2:
                continue

            # Find existing cluster containing any of these tests
            merged = False
            for cluster in clusters:
                if any(t in cluster for t in pattern.affected_tests):
                    cluster.update(pattern.affected_tests)
                    merged = True
                    break

            if not merged:
                clusters.append(set(pattern.affected_tests))

        return [list(c) for c in clusters]


class TestPrioritizationEngine:
    """
    Main engine for intelligent test prioritization.

    Uses ML-based ordering with impact analysis, risk scores,
    and historical failure patterns for optimal test execution.
    """

    def __init__(self, project_root: str = ".") -> None:
        self.project_root = project_root
        self.coverage_analyzer = CoverageAnalyzer()
        self.impact_analyzer = ImpactAnalyzer(project_root)
        self.risk_calculator = RiskCalculator()
        self.pattern_recognizer = PatternRecognizer()
        self.test_registry: dict[str, TestCase] = {}
        self.history: dict[str, TestHistory] = {}

    def register_test(self, test: TestCase) -> None:
        """Register a test case."""
        self.test_registry[test.test_id] = test
        if test.test_id not in self.history:
            self.history[test.test_id] = TestHistory(test_id=test.test_id)

    def register_tests_from_pytest(self, items: list[dict]) -> int:
        """Register tests from pytest collection."""
        count = 0
        for item in items:
            test = TestCase.from_pytest(item)
            self.register_test(test)
            count += 1
        return count

    def prioritize(
        self,
        changed_files: Optional[list[str]] = None,
        diff_content: Optional[str] = None,
        time_budget_ms: Optional[float] = None,
        context: Optional[dict[str, Any]] = None
    ) -> list[tuple[TestCase, RiskScore]]:
        """
        Prioritize tests based on changes and risk.

        Args:
            changed_files: Files that have changed
            diff_content: Git diff content
            time_budget_ms: Time budget for test execution
            context: Additional context for pattern matching

        Returns:
            Ordered list of (test, risk_score) tuples
        """
        # Analyze change impact
        change_impact = None
        if changed_files:
            change_impact = self.impact_analyzer.analyze_changes(
                changed_files, diff_content
            )

        # Calculate risk for all tests
        scored_tests: list[tuple[TestCase, RiskScore]] = []

        for test in self.test_registry.values():
            # Check for priority override
            if test.priority_override == TestPriority.SKIP:
                continue

            history = self.history.get(test.test_id)
            risk = self.risk_calculator.calculate_risk(
                test, change_impact, history
            )
            scored_tests.append((test, risk))

        # Boost predicted failures
        if context:
            predictions = self.pattern_recognizer.get_predicted_failures(
                list(self.test_registry.values()), context
            )
            prediction_map = dict(predictions)

            for i, (test, risk) in enumerate(scored_tests):
                if test.test_id in prediction_map:
                    # Boost the change impact score
                    boosted_risk = RiskScore(
                        test_id=risk.test_id,
                        base_score=risk.base_score,
                        change_impact_score=max(
                            risk.change_impact_score,
                            prediction_map[test.test_id]
                        ),
                        history_score=risk.history_score,
                        dependency_score=risk.dependency_score,
                        time_score=risk.time_score
                    )
                    scored_tests[i] = (test, boosted_risk)

        # Sort by total risk score (descending)
        scored_tests.sort(key=lambda x: x[1].total_score, reverse=True)

        # Apply time budget if specified
        if time_budget_ms is not None:
            scored_tests = self._apply_time_budget(scored_tests, time_budget_ms)

        return scored_tests

    def _apply_time_budget(
        self,
        tests: list[tuple[TestCase, RiskScore]],
        budget_ms: float
    ) -> list[tuple[TestCase, RiskScore]]:
        """Select tests that fit within time budget."""
        selected = []
        remaining_budget = budget_ms

        for test, risk in tests:
            duration = test.estimated_duration_ms
            history = self.history.get(test.test_id)
            if history and history.avg_duration_ms > 0:
                duration = history.avg_duration_ms

            if duration <= remaining_budget:
                selected.append((test, risk))
                remaining_budget -= duration
            elif risk.priority == TestPriority.CRITICAL:
                # Always include critical tests
                selected.append((test, risk))
                remaining_budget -= duration

        return selected

    def record_result(
        self,
        test_id: str,
        passed: bool,
        duration_ms: float,
        error_message: Optional[str] = None,
        context: Optional[dict[str, Any]] = None
    ) -> None:
        """Record a test execution result."""
        if test_id in self.history:
            self.history[test_id].record_result(passed, duration_ms)

        if not passed and error_message and context:
            self.pattern_recognizer.record_failure(
                test_id, context, error_message
            )

    def get_test_selection(
        self,
        mode: str = "all",
        changed_files: Optional[list[str]] = None
    ) -> list[TestCase]:
        """
        Get test selection based on mode.

        Modes:
            - "all": All tests, prioritized
            - "affected": Only tests affected by changes
            - "smoke": Smoke tests only
            - "failed": Previously failed tests
            - "flaky": Flaky tests for verification
        """
        if mode == "affected" and changed_files:
            affected_ids = self.coverage_analyzer.get_tests_for_files(changed_files)
            tests = [
                self.test_registry[tid]
                for tid in affected_ids
                if tid in self.test_registry
            ]
            # Prioritize affected tests
            prioritized = self.prioritize(changed_files=changed_files)
            return [t for t, _ in prioritized if t in tests]

        elif mode == "smoke":
            return [
                t for t in self.test_registry.values()
                if t.impact_type == TestImpact.SMOKE
            ]

        elif mode == "failed":
            return [
                self.test_registry[tid]
                for tid, hist in self.history.items()
                if hist.consecutive_failures > 0 and tid in self.test_registry
            ]

        elif mode == "flaky":
            return [
                self.test_registry[tid]
                for tid, hist in self.history.items()
                if hist.is_flaky and tid in self.test_registry
            ]

        else:  # "all"
            prioritized = self.prioritize(changed_files=changed_files)
            return [t for t, _ in prioritized]

    def get_optimization_report(self) -> dict[str, Any]:
        """Get test suite optimization recommendations."""
        total_tests = len(self.test_registry)

        # Find slow tests
        slow_tests = [
            (tid, h.avg_duration_ms)
            for tid, h in self.history.items()
            if h.avg_duration_ms > 5000  # > 5 seconds
        ]
        slow_tests.sort(key=lambda x: x[1], reverse=True)

        # Find flaky tests
        flaky_tests = [
            tid for tid, h in self.history.items()
            if h.is_flaky
        ]

        # Find never-failing tests (candidates for removal?)
        never_fail = [
            tid for tid, h in self.history.items()
            if h.total_runs > 50 and h.failures == 0
        ]

        # Failure clusters
        clusters = self.pattern_recognizer.get_failure_clusters()

        # Coverage gaps
        coverage_gaps = self.coverage_analyzer.analyze_coverage_gaps(
            list(self.test_registry.keys())
        )

        return {
            'total_tests': total_tests,
            'slow_tests': slow_tests[:10],
            'flaky_tests': flaky_tests,
            'never_failing_tests': len(never_fail),
            'failure_clusters': clusters,
            'coverage': coverage_gaps,
            'recommendations': self._generate_recommendations(
                slow_tests, flaky_tests, never_fail, clusters
            )
        }

    def _generate_recommendations(
        self,
        slow_tests: list[tuple[str, float]],
        flaky_tests: list[str],
        never_fail: list[str],
        clusters: list[list[str]]
    ) -> list[str]:
        """Generate optimization recommendations."""
        recommendations = []

        if slow_tests:
            recommendations.append(
                f"Consider optimizing {len(slow_tests)} slow tests "
                f"(slowest: {slow_tests[0][1]:.0f}ms)"
            )

        if flaky_tests:
            recommendations.append(
                f"Investigate {len(flaky_tests)} flaky tests for reliability"
            )

        if len(never_fail) > 20:
            recommendations.append(
                f"Review {len(never_fail)} tests that never fail - "
                "may be candidates for removal or strengthening"
            )

        if clusters:
            recommendations.append(
                f"Found {len(clusters)} failure clusters - "
                "consider shared fixtures or common root causes"
            )

        return recommendations

    def export_prioritization(
        self,
        changed_files: Optional[list[str]] = None
    ) -> dict[str, Any]:
        """Export prioritization data for CI integration."""
        prioritized = self.prioritize(changed_files=changed_files)

        return {
            'timestamp': datetime.now().isoformat(),
            'changed_files': changed_files or [],
            'total_tests': len(prioritized),
            'tests': [
                {
                    'id': test.test_id,
                    'name': test.name,
                    'file': test.file_path,
                    'priority': risk.priority.value,
                    'score': risk.total_score,
                    'estimated_duration_ms': test.estimated_duration_ms
                }
                for test, risk in prioritized
            ]
        }


# Global instance
test_prioritization_engine = TestPrioritizationEngine()
