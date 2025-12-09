"""
Testing Module
Owner: Dev (Coder Agent) & Quinn (QA Agent)

AI-powered test generation, visual regression testing,
and quality assurance tools.
"""

from .test_generator import (
    TestGenerator,
    TestType,
    TestPriority,
    GeneratedTest,
    FunctionSignature,
    CoverageGap,
    MutationResult,
    TestDataFactory,
    CodeAnalyzer,
    MutationTester,
    TestQualityScorer,
    test_generator,
)

from .visual_regression import (
    VisualRegressionTester,
    VisualTestCase,
    VisualTestResult,
    VisualDiff,
    Screenshot,
    DiffRegion,
    Viewport,
    VIEWPORTS,
    DiffAlgorithm,
    ComparisonResult,
    ApprovalStatus,
    BaselineManager,
    ScreenshotCapture,
    VisualDiffReport,
    ApprovalWorkflow,
    visual_regression_tester,
)

__all__ = [
    # Test Generator
    "TestGenerator",
    "TestType",
    "TestPriority",
    "GeneratedTest",
    "FunctionSignature",
    "CoverageGap",
    "MutationResult",
    "TestDataFactory",
    "CodeAnalyzer",
    "MutationTester",
    "TestQualityScorer",
    "test_generator",
    # Visual Regression
    "VisualRegressionTester",
    "VisualTestCase",
    "VisualTestResult",
    "VisualDiff",
    "Screenshot",
    "DiffRegion",
    "Viewport",
    "VIEWPORTS",
    "DiffAlgorithm",
    "ComparisonResult",
    "ApprovalStatus",
    "BaselineManager",
    "ScreenshotCapture",
    "VisualDiffReport",
    "ApprovalWorkflow",
    "visual_regression_tester",
]
