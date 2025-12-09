"""
Developer Experience

Testing frameworks, scaffolding CLI, code generation,
and developer productivity tools.
"""

from .testing import (
    TestGenerator,
    TestCase,
    TestSuite,
    TestFixture,
    MockFactory,
    TestRunner,
    CoverageReporter,
    PropertyBasedTester,
)

from .scaffolding import (
    ScaffoldingCLI,
    ProjectTemplate,
    CodeGenerator,
    ComponentScaffolder,
    TemplateEngine,
    FileGenerator,
)

from .debugging import (
    DebugSession,
    Profiler,
    MemoryAnalyzer,
    TraceCollector,
    LogAggregator,
    PerformanceProfiler,
)

__all__ = [
    # Testing
    "TestGenerator",
    "TestCase",
    "TestSuite",
    "TestFixture",
    "MockFactory",
    "TestRunner",
    "CoverageReporter",
    "PropertyBasedTester",
    # Scaffolding
    "ScaffoldingCLI",
    "ProjectTemplate",
    "CodeGenerator",
    "ComponentScaffolder",
    "TemplateEngine",
    "FileGenerator",
    # Debugging
    "DebugSession",
    "Profiler",
    "MemoryAnalyzer",
    "TraceCollector",
    "LogAggregator",
    "PerformanceProfiler",
]
