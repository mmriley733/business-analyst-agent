"""
Advanced Code Analytics Engine
Owner: Dev (Coder Agent)

Comprehensive code quality metrics, complexity analysis, technical
debt tracking, and trend visualization for codebases.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Optional
import ast
import hashlib
import re
import os


class DebtCategory(Enum):
    """Categories of technical debt."""
    CODE_SMELL = "code_smell"
    COMPLEXITY = "complexity"
    DUPLICATION = "duplication"
    COVERAGE = "coverage"
    DOCUMENTATION = "documentation"
    DEPENDENCY = "dependency"
    SECURITY = "security"
    PERFORMANCE = "performance"


class QualityGrade(Enum):
    """Code quality grades."""
    A = "A"
    B = "B"
    C = "C"
    D = "D"
    F = "F"


@dataclass
class ComplexityMetrics:
    """Complexity metrics for code."""
    cyclomatic: int = 0
    cognitive: int = 0
    halstead_difficulty: float = 0.0
    halstead_effort: float = 0.0
    maintainability_index: float = 100.0
    lines_of_code: int = 0
    logical_lines: int = 0
    comment_lines: int = 0

    @property
    def comment_ratio(self) -> float:
        """Calculate comment to code ratio."""
        if self.logical_lines == 0:
            return 0.0
        return self.comment_lines / self.logical_lines

    @property
    def complexity_grade(self) -> QualityGrade:
        """Get complexity grade based on cyclomatic complexity."""
        if self.cyclomatic <= 5:
            return QualityGrade.A
        elif self.cyclomatic <= 10:
            return QualityGrade.B
        elif self.cyclomatic <= 20:
            return QualityGrade.C
        elif self.cyclomatic <= 50:
            return QualityGrade.D
        else:
            return QualityGrade.F


@dataclass
class TechnicalDebt:
    """Technical debt item."""
    debt_id: str
    category: DebtCategory
    description: str
    file_path: str
    line_number: Optional[int] = None
    severity: str = "medium"  # low, medium, high, critical
    estimated_hours: float = 1.0
    created_at: datetime = field(default_factory=datetime.now)
    resolved_at: Optional[datetime] = None
    tags: list[str] = field(default_factory=list)

    @property
    def is_resolved(self) -> bool:
        """Check if debt is resolved."""
        return self.resolved_at is not None

    @property
    def age_days(self) -> int:
        """Get age of debt in days."""
        end = self.resolved_at or datetime.now()
        return (end - self.created_at).days


@dataclass
class QualityScore:
    """Overall quality score for code."""
    reliability: float = 0.0
    security: float = 0.0
    maintainability: float = 0.0
    coverage: float = 0.0
    duplication: float = 0.0

    @property
    def overall(self) -> float:
        """Calculate overall quality score."""
        weights = {
            'reliability': 0.25,
            'security': 0.25,
            'maintainability': 0.20,
            'coverage': 0.15,
            'duplication': 0.15
        }
        return (
            self.reliability * weights['reliability'] +
            self.security * weights['security'] +
            self.maintainability * weights['maintainability'] +
            self.coverage * weights['coverage'] +
            self.duplication * weights['duplication']
        )

    @property
    def grade(self) -> QualityGrade:
        """Get overall grade."""
        score = self.overall
        if score >= 90:
            return QualityGrade.A
        elif score >= 80:
            return QualityGrade.B
        elif score >= 70:
            return QualityGrade.C
        elif score >= 60:
            return QualityGrade.D
        else:
            return QualityGrade.F


@dataclass
class CodeMetrics:
    """Comprehensive code metrics."""
    file_path: str
    language: str
    lines_of_code: int = 0
    blank_lines: int = 0
    comment_lines: int = 0
    complexity: ComplexityMetrics = field(default_factory=ComplexityMetrics)
    quality_score: QualityScore = field(default_factory=QualityScore)
    issues: list[dict[str, Any]] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)


@dataclass
class FileAnalysis:
    """Analysis results for a single file."""
    file_path: str
    metrics: CodeMetrics
    hotspots: list[dict[str, Any]] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)
    analyzed_at: datetime = field(default_factory=datetime.now)


@dataclass
class ModuleAnalysis:
    """Analysis results for a module/package."""
    module_path: str
    files: list[FileAnalysis] = field(default_factory=list)
    aggregate_metrics: CodeMetrics = field(default_factory=lambda: CodeMetrics("", ""))
    coupling_score: float = 0.0
    cohesion_score: float = 0.0

    def calculate_aggregates(self) -> None:
        """Calculate aggregate metrics from files."""
        total_loc = 0
        total_complexity = 0
        total_issues = 0

        for fa in self.files:
            total_loc += fa.metrics.lines_of_code
            total_complexity += fa.metrics.complexity.cyclomatic
            total_issues += len(fa.metrics.issues)

        self.aggregate_metrics.lines_of_code = total_loc
        self.aggregate_metrics.complexity.cyclomatic = total_complexity


@dataclass
class TrendData:
    """Time-series data for trends."""
    metric_name: str
    data_points: list[tuple[datetime, float]] = field(default_factory=list)

    def add_point(self, value: float, timestamp: Optional[datetime] = None) -> None:
        """Add a data point."""
        ts = timestamp or datetime.now()
        self.data_points.append((ts, value))

    @property
    def latest(self) -> Optional[float]:
        """Get latest value."""
        if self.data_points:
            return self.data_points[-1][1]
        return None

    @property
    def trend_direction(self) -> str:
        """Calculate trend direction."""
        if len(self.data_points) < 2:
            return "stable"

        recent = [v for _, v in self.data_points[-5:]]
        if len(recent) < 2:
            return "stable"

        avg_recent = sum(recent) / len(recent)
        older = [v for _, v in self.data_points[-10:-5]]
        if not older:
            return "stable"

        avg_older = sum(older) / len(older)

        change = ((avg_recent - avg_older) / avg_older * 100) if avg_older else 0

        if change > 5:
            return "increasing"
        elif change < -5:
            return "decreasing"
        else:
            return "stable"


@dataclass
class HotspotAnalysis:
    """Analysis of code hotspots."""
    file_path: str
    change_frequency: int
    complexity_score: float
    defect_count: int
    priority_score: float

    @classmethod
    def calculate_priority(
        cls,
        change_freq: int,
        complexity: float,
        defects: int
    ) -> float:
        """Calculate hotspot priority score."""
        # Normalize and weight factors
        freq_score = min(change_freq / 100, 1.0) * 0.4
        complexity_score = min(complexity / 50, 1.0) * 0.35
        defect_score = min(defects / 10, 1.0) * 0.25
        return (freq_score + complexity_score + defect_score) * 100


class ComplexityAnalyzer:
    """Analyzes code complexity."""

    def __init__(self) -> None:
        self.cache: dict[str, ComplexityMetrics] = {}

    def analyze_python(self, source: str) -> ComplexityMetrics:
        """Analyze Python source code complexity."""
        metrics = ComplexityMetrics()

        try:
            tree = ast.parse(source)
        except SyntaxError:
            return metrics

        lines = source.split('\n')
        metrics.lines_of_code = len(lines)
        metrics.blank_lines = sum(1 for line in lines if not line.strip())
        metrics.comment_lines = sum(1 for line in lines if line.strip().startswith('#'))
        metrics.logical_lines = metrics.lines_of_code - metrics.blank_lines

        # Calculate cyclomatic complexity
        metrics.cyclomatic = self._calculate_cyclomatic(tree)

        # Calculate cognitive complexity
        metrics.cognitive = self._calculate_cognitive(tree)

        # Calculate maintainability index
        metrics.maintainability_index = self._calculate_maintainability(
            metrics.lines_of_code,
            metrics.cyclomatic,
            metrics.comment_ratio
        )

        return metrics

    def _calculate_cyclomatic(self, tree: ast.AST) -> int:
        """Calculate cyclomatic complexity."""
        complexity = 1  # Base complexity

        for node in ast.walk(tree):
            # Decision points
            if isinstance(node, (ast.If, ast.While, ast.For, ast.ExceptHandler)):
                complexity += 1
            elif isinstance(node, ast.BoolOp):
                complexity += len(node.values) - 1
            elif isinstance(node, (ast.And, ast.Or)):
                complexity += 1
            elif isinstance(node, ast.comprehension):
                complexity += 1
                if node.ifs:
                    complexity += len(node.ifs)

        return complexity

    def _calculate_cognitive(self, tree: ast.AST) -> int:
        """Calculate cognitive complexity."""
        return self._cognitive_complexity_recursive(tree, 0)

    def _cognitive_complexity_recursive(
        self,
        node: ast.AST,
        nesting: int
    ) -> int:
        """Recursively calculate cognitive complexity."""
        complexity = 0

        for child in ast.iter_child_nodes(node):
            # Structural complexity
            if isinstance(child, (ast.If, ast.While, ast.For)):
                complexity += 1 + nesting  # Base + nesting increment
                complexity += self._cognitive_complexity_recursive(child, nesting + 1)
            elif isinstance(child, ast.ExceptHandler):
                complexity += 1 + nesting
                complexity += self._cognitive_complexity_recursive(child, nesting + 1)
            elif isinstance(child, ast.BoolOp):
                complexity += len(child.values) - 1
                complexity += self._cognitive_complexity_recursive(child, nesting)
            elif isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                # Reset nesting for new function
                complexity += self._cognitive_complexity_recursive(child, 0)
            else:
                complexity += self._cognitive_complexity_recursive(child, nesting)

        return complexity

    def _calculate_maintainability(
        self,
        loc: int,
        complexity: int,
        comment_ratio: float
    ) -> float:
        """Calculate maintainability index (0-100)."""
        import math

        if loc == 0:
            return 100.0

        # Simplified maintainability index formula
        volume = loc * math.log2(loc + 1) if loc > 0 else 0
        mi = 171 - 5.2 * math.log(volume + 1) - 0.23 * complexity - 16.2 * math.log(loc + 1)

        # Bonus for comments
        mi += comment_ratio * 50

        # Normalize to 0-100
        return max(0, min(100, mi))

    def get_function_complexities(self, source: str) -> list[dict[str, Any]]:
        """Get complexity for each function."""
        results = []

        try:
            tree = ast.parse(source)
        except SyntaxError:
            return results

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                func_tree = ast.Module(body=[node], type_ignores=[])
                complexity = self._calculate_cyclomatic(func_tree)
                results.append({
                    'name': node.name,
                    'line': node.lineno,
                    'complexity': complexity,
                    'grade': self._complexity_to_grade(complexity)
                })

        return results

    def _complexity_to_grade(self, complexity: int) -> str:
        """Convert complexity to grade."""
        if complexity <= 5:
            return "A"
        elif complexity <= 10:
            return "B"
        elif complexity <= 20:
            return "C"
        elif complexity <= 50:
            return "D"
        else:
            return "F"


class DuplicationFinder:
    """Finds code duplication."""

    def __init__(self, min_lines: int = 6) -> None:
        self.min_lines = min_lines
        self.hashes: dict[str, list[tuple[str, int]]] = {}

    def analyze(
        self,
        files: dict[str, str]
    ) -> list[dict[str, Any]]:
        """Find duplications across files."""
        duplications = []
        self.hashes.clear()

        # Build hash map of code blocks
        for file_path, content in files.items():
            lines = content.split('\n')
            self._hash_blocks(file_path, lines)

        # Find duplicates
        for hash_val, locations in self.hashes.items():
            if len(locations) > 1:
                duplications.append({
                    'hash': hash_val,
                    'locations': locations,
                    'count': len(locations)
                })

        return duplications

    def _hash_blocks(self, file_path: str, lines: list[str]) -> None:
        """Hash blocks of code for duplicate detection."""
        for i in range(len(lines) - self.min_lines + 1):
            block = lines[i:i + self.min_lines]
            # Normalize whitespace
            normalized = '\n'.join(line.strip() for line in block if line.strip())
            if len(normalized) < 50:  # Skip very short blocks
                continue

            hash_val = hashlib.md5(normalized.encode()).hexdigest()

            if hash_val not in self.hashes:
                self.hashes[hash_val] = []
            self.hashes[hash_val].append((file_path, i + 1))

    def get_duplication_percentage(
        self,
        files: dict[str, str]
    ) -> float:
        """Calculate overall duplication percentage."""
        total_lines = sum(len(c.split('\n')) for c in files.values())
        if total_lines == 0:
            return 0.0

        duplications = self.analyze(files)
        duplicated_lines = sum(
            len(d['locations']) * self.min_lines
            for d in duplications
        )

        return (duplicated_lines / total_lines) * 100


class DebtTracker:
    """Tracks and manages technical debt."""

    def __init__(self) -> None:
        self.debt_items: dict[str, TechnicalDebt] = {}
        self.history: list[dict[str, Any]] = []

    def add_debt(
        self,
        category: DebtCategory,
        description: str,
        file_path: str,
        line_number: Optional[int] = None,
        severity: str = "medium",
        estimated_hours: float = 1.0
    ) -> TechnicalDebt:
        """Add a technical debt item."""
        debt_id = hashlib.md5(
            f"{category.value}_{file_path}_{description[:50]}".encode()
        ).hexdigest()[:12]

        debt = TechnicalDebt(
            debt_id=debt_id,
            category=category,
            description=description,
            file_path=file_path,
            line_number=line_number,
            severity=severity,
            estimated_hours=estimated_hours
        )

        self.debt_items[debt_id] = debt
        self._record_history("added", debt)
        return debt

    def resolve_debt(self, debt_id: str) -> bool:
        """Mark debt as resolved."""
        debt = self.debt_items.get(debt_id)
        if debt:
            debt.resolved_at = datetime.now()
            self._record_history("resolved", debt)
            return True
        return False

    def get_debt_summary(self) -> dict[str, Any]:
        """Get summary of technical debt."""
        active = [d for d in self.debt_items.values() if not d.is_resolved]

        by_category: dict[str, list[TechnicalDebt]] = {}
        by_severity: dict[str, list[TechnicalDebt]] = {}
        total_hours = 0.0

        for debt in active:
            cat = debt.category.value
            if cat not in by_category:
                by_category[cat] = []
            by_category[cat].append(debt)

            sev = debt.severity
            if sev not in by_severity:
                by_severity[sev] = []
            by_severity[sev].append(debt)

            total_hours += debt.estimated_hours

        return {
            'total_items': len(active),
            'total_hours': total_hours,
            'by_category': {k: len(v) for k, v in by_category.items()},
            'by_severity': {k: len(v) for k, v in by_severity.items()},
            'oldest_item': min(
                (d for d in active),
                key=lambda d: d.created_at,
                default=None
            ),
            'critical_items': len(by_severity.get('critical', []))
        }

    def get_debt_trend(self, days: int = 30) -> list[dict[str, Any]]:
        """Get debt trend over time."""
        cutoff = datetime.now() - timedelta(days=days)
        trend = []

        for event in self.history:
            if event['timestamp'] >= cutoff:
                trend.append(event)

        return trend

    def _record_history(self, action: str, debt: TechnicalDebt) -> None:
        """Record debt history event."""
        self.history.append({
            'timestamp': datetime.now(),
            'action': action,
            'debt_id': debt.debt_id,
            'category': debt.category.value,
            'severity': debt.severity
        })

    def import_from_todos(self, source: str) -> int:
        """Import debt from TODO/FIXME comments."""
        pattern = r'#\s*(TODO|FIXME|HACK|XXX):?\s*(.+)'
        count = 0

        for i, line in enumerate(source.split('\n'), 1):
            match = re.search(pattern, line)
            if match:
                tag = match.group(1)
                message = match.group(2).strip()

                severity = "low"
                if tag == "FIXME":
                    severity = "medium"
                elif tag == "HACK":
                    severity = "high"

                self.add_debt(
                    category=DebtCategory.CODE_SMELL,
                    description=f"{tag}: {message}",
                    file_path="unknown",
                    line_number=i,
                    severity=severity
                )
                count += 1

        return count


class TrendAnalyzer:
    """Analyzes trends in code metrics."""

    def __init__(self) -> None:
        self.trends: dict[str, TrendData] = {}
        self.snapshots: list[dict[str, Any]] = []

    def record_snapshot(self, metrics: dict[str, float]) -> None:
        """Record a metrics snapshot."""
        timestamp = datetime.now()

        for name, value in metrics.items():
            if name not in self.trends:
                self.trends[name] = TrendData(metric_name=name)
            self.trends[name].add_point(value, timestamp)

        self.snapshots.append({
            'timestamp': timestamp,
            'metrics': metrics
        })

    def get_trend(self, metric_name: str) -> Optional[TrendData]:
        """Get trend data for a metric."""
        return self.trends.get(metric_name)

    def get_trend_summary(self) -> dict[str, Any]:
        """Get summary of all trends."""
        summary = {}

        for name, trend in self.trends.items():
            summary[name] = {
                'current': trend.latest,
                'direction': trend.trend_direction,
                'data_points': len(trend.data_points)
            }

        return summary

    def compare_periods(
        self,
        metric_name: str,
        days_back: int = 7
    ) -> dict[str, Any]:
        """Compare current period to previous period."""
        trend = self.trends.get(metric_name)
        if not trend or len(trend.data_points) < 2:
            return {'error': 'Insufficient data'}

        cutoff = datetime.now() - timedelta(days=days_back)

        current_period = [v for t, v in trend.data_points if t >= cutoff]
        previous_period = [
            v for t, v in trend.data_points
            if t >= cutoff - timedelta(days=days_back) and t < cutoff
        ]

        if not current_period or not previous_period:
            return {'error': 'Insufficient data for comparison'}

        current_avg = sum(current_period) / len(current_period)
        previous_avg = sum(previous_period) / len(previous_period)

        change = ((current_avg - previous_avg) / previous_avg * 100) if previous_avg else 0

        return {
            'metric': metric_name,
            'current_avg': current_avg,
            'previous_avg': previous_avg,
            'change_percent': change,
            'improved': change < 0 if metric_name in ['complexity', 'debt', 'duplication'] else change > 0
        }


class CodeAnalyticsEngine:
    """
    Main engine for advanced code analytics.

    Provides comprehensive code quality metrics, complexity analysis,
    technical debt tracking, and trend visualization.
    """

    def __init__(self, project_root: str = ".") -> None:
        self.project_root = project_root
        self.complexity_analyzer = ComplexityAnalyzer()
        self.duplication_finder = DuplicationFinder()
        self.debt_tracker = DebtTracker()
        self.trend_analyzer = TrendAnalyzer()
        self.file_analyses: dict[str, FileAnalysis] = {}
        self.module_analyses: dict[str, ModuleAnalysis] = {}

    def analyze_file(self, file_path: str) -> FileAnalysis:
        """Analyze a single file."""
        try:
            with open(file_path, 'r') as f:
                content = f.read()
        except (IOError, UnicodeDecodeError):
            return FileAnalysis(
                file_path=file_path,
                metrics=CodeMetrics(file_path=file_path, language="unknown")
            )

        # Detect language
        language = self._detect_language(file_path)

        # Analyze complexity
        if language == "python":
            complexity = self.complexity_analyzer.analyze_python(content)
        else:
            complexity = ComplexityMetrics()

        # Create metrics
        lines = content.split('\n')
        metrics = CodeMetrics(
            file_path=file_path,
            language=language,
            lines_of_code=len(lines),
            blank_lines=sum(1 for l in lines if not l.strip()),
            comment_lines=complexity.comment_lines,
            complexity=complexity
        )

        # Find issues
        metrics.issues = self._find_issues(content, language)

        # Calculate quality score
        metrics.quality_score = self._calculate_quality_score(metrics)

        # Get function hotspots
        hotspots = []
        if language == "python":
            func_complexities = self.complexity_analyzer.get_function_complexities(content)
            for fc in func_complexities:
                if fc['complexity'] > 10:
                    hotspots.append({
                        'type': 'high_complexity',
                        'function': fc['name'],
                        'line': fc['line'],
                        'complexity': fc['complexity']
                    })

        # Generate suggestions
        suggestions = self._generate_suggestions(metrics, hotspots)

        analysis = FileAnalysis(
            file_path=file_path,
            metrics=metrics,
            hotspots=hotspots,
            suggestions=suggestions
        )

        self.file_analyses[file_path] = analysis
        return analysis

    def analyze_module(self, module_path: str) -> ModuleAnalysis:
        """Analyze a module/directory."""
        analysis = ModuleAnalysis(module_path=module_path)

        for root, _, files in os.walk(module_path):
            for file in files:
                if file.endswith('.py'):
                    file_path = os.path.join(root, file)
                    file_analysis = self.analyze_file(file_path)
                    analysis.files.append(file_analysis)

        analysis.calculate_aggregates()

        # Calculate coupling and cohesion
        analysis.coupling_score = self._calculate_coupling(analysis)
        analysis.cohesion_score = self._calculate_cohesion(analysis)

        self.module_analyses[module_path] = analysis
        return analysis

    def find_hotspots(
        self,
        change_history: Optional[dict[str, int]] = None
    ) -> list[HotspotAnalysis]:
        """Find code hotspots requiring attention."""
        hotspots = []

        for file_path, analysis in self.file_analyses.items():
            change_freq = change_history.get(file_path, 0) if change_history else 0
            complexity = analysis.metrics.complexity.cyclomatic
            defects = len([i for i in analysis.metrics.issues if i.get('severity') == 'error'])

            priority = HotspotAnalysis.calculate_priority(
                change_freq, complexity, defects
            )

            hotspots.append(HotspotAnalysis(
                file_path=file_path,
                change_frequency=change_freq,
                complexity_score=complexity,
                defect_count=defects,
                priority_score=priority
            ))

        # Sort by priority
        hotspots.sort(key=lambda h: h.priority_score, reverse=True)
        return hotspots

    def find_duplications(self) -> dict[str, Any]:
        """Find code duplications across analyzed files."""
        files = {}
        for file_path, analysis in self.file_analyses.items():
            try:
                with open(file_path, 'r') as f:
                    files[file_path] = f.read()
            except (IOError, UnicodeDecodeError):
                continue

        duplications = self.duplication_finder.analyze(files)
        percentage = self.duplication_finder.get_duplication_percentage(files)

        return {
            'duplications': duplications,
            'percentage': percentage,
            'total_instances': sum(d['count'] for d in duplications)
        }

    def get_quality_report(self) -> dict[str, Any]:
        """Generate comprehensive quality report."""
        if not self.file_analyses:
            return {'error': 'No files analyzed'}

        # Aggregate metrics
        total_loc = 0
        total_complexity = 0
        total_issues = 0
        quality_scores = []

        for analysis in self.file_analyses.values():
            total_loc += analysis.metrics.lines_of_code
            total_complexity += analysis.metrics.complexity.cyclomatic
            total_issues += len(analysis.metrics.issues)
            quality_scores.append(analysis.metrics.quality_score.overall)

        avg_quality = sum(quality_scores) / len(quality_scores) if quality_scores else 0

        # Get debt summary
        debt_summary = self.debt_tracker.get_debt_summary()

        # Get duplication info
        duplication = self.find_duplications()

        # Get hotspots
        hotspots = self.find_hotspots()[:10]

        return {
            'summary': {
                'files_analyzed': len(self.file_analyses),
                'total_lines': total_loc,
                'total_complexity': total_complexity,
                'total_issues': total_issues,
                'average_quality': avg_quality,
                'quality_grade': self._score_to_grade(avg_quality)
            },
            'debt': debt_summary,
            'duplication': {
                'percentage': duplication['percentage'],
                'instances': duplication['total_instances']
            },
            'top_hotspots': [
                {
                    'file': h.file_path,
                    'priority': h.priority_score,
                    'complexity': h.complexity_score
                }
                for h in hotspots
            ],
            'trends': self.trend_analyzer.get_trend_summary()
        }

    def record_metrics_snapshot(self) -> None:
        """Record current metrics for trend analysis."""
        if not self.file_analyses:
            return

        total_complexity = sum(
            a.metrics.complexity.cyclomatic
            for a in self.file_analyses.values()
        )
        total_issues = sum(
            len(a.metrics.issues)
            for a in self.file_analyses.values()
        )
        avg_quality = sum(
            a.metrics.quality_score.overall
            for a in self.file_analyses.values()
        ) / len(self.file_analyses)

        self.trend_analyzer.record_snapshot({
            'complexity': total_complexity,
            'issues': total_issues,
            'quality': avg_quality,
            'files': len(self.file_analyses)
        })

    def _detect_language(self, file_path: str) -> str:
        """Detect programming language from file extension."""
        ext_map = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.java': 'java',
            '.go': 'go',
            '.rs': 'rust',
            '.rb': 'ruby',
            '.php': 'php',
            '.cs': 'csharp',
            '.cpp': 'cpp',
            '.c': 'c'
        }

        _, ext = os.path.splitext(file_path)
        return ext_map.get(ext.lower(), 'unknown')

    def _find_issues(self, content: str, language: str) -> list[dict[str, Any]]:
        """Find code issues and smells."""
        issues = []

        if language == "python":
            # Check for common Python issues
            lines = content.split('\n')
            for i, line in enumerate(lines, 1):
                # Long lines
                if len(line) > 120:
                    issues.append({
                        'type': 'line_too_long',
                        'line': i,
                        'severity': 'warning',
                        'message': f'Line exceeds 120 characters ({len(line)})'
                    })

                # TODO/FIXME comments
                if re.search(r'#\s*(TODO|FIXME|HACK|XXX)', line):
                    issues.append({
                        'type': 'todo_comment',
                        'line': i,
                        'severity': 'info',
                        'message': 'TODO/FIXME comment found'
                    })

                # Bare except
                if re.match(r'\s*except\s*:', line):
                    issues.append({
                        'type': 'bare_except',
                        'line': i,
                        'severity': 'warning',
                        'message': 'Bare except clause'
                    })

        return issues

    def _calculate_quality_score(self, metrics: CodeMetrics) -> QualityScore:
        """Calculate quality score from metrics."""
        # Maintainability from complexity
        maintainability = metrics.complexity.maintainability_index

        # Reliability from issues
        issue_ratio = len(metrics.issues) / max(metrics.lines_of_code, 1) * 100
        reliability = max(0, 100 - issue_ratio * 10)

        # Placeholder scores (would be calculated from actual analysis)
        security = 85.0  # Would come from security scanning
        coverage = 70.0  # Would come from test coverage

        # Duplication score (inverted - lower duplication is better)
        duplication = 90.0  # Would come from duplication analysis

        return QualityScore(
            reliability=reliability,
            security=security,
            maintainability=maintainability,
            coverage=coverage,
            duplication=duplication
        )

    def _generate_suggestions(
        self,
        metrics: CodeMetrics,
        hotspots: list[dict]
    ) -> list[str]:
        """Generate improvement suggestions."""
        suggestions = []

        if metrics.complexity.cyclomatic > 20:
            suggestions.append(
                "Consider breaking down complex functions to reduce cyclomatic complexity"
            )

        if metrics.complexity.maintainability_index < 50:
            suggestions.append(
                "Improve code maintainability by adding documentation and reducing complexity"
            )

        if metrics.complexity.comment_ratio < 0.1:
            suggestions.append(
                "Consider adding more comments to improve code documentation"
            )

        if len(hotspots) > 3:
            suggestions.append(
                f"Found {len(hotspots)} high-complexity functions that may need refactoring"
            )

        return suggestions

    def _calculate_coupling(self, module: ModuleAnalysis) -> float:
        """Calculate module coupling score."""
        # Simplified: count cross-file imports
        total_deps = 0
        for fa in module.files:
            total_deps += len(fa.metrics.dependencies)

        # Lower is better, normalize to 0-100 (inverted)
        return max(0, 100 - total_deps * 2)

    def _calculate_cohesion(self, module: ModuleAnalysis) -> float:
        """Calculate module cohesion score."""
        # Simplified heuristic based on file organization
        # Real implementation would analyze actual code relationships
        return 75.0

    def _score_to_grade(self, score: float) -> str:
        """Convert score to letter grade."""
        if score >= 90:
            return "A"
        elif score >= 80:
            return "B"
        elif score >= 70:
            return "C"
        elif score >= 60:
            return "D"
        else:
            return "F"


# Global instance
code_analytics_engine = CodeAnalyticsEngine()
