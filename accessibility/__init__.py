"""
Accessibility Module
Owner: Felix (Frontend Developer Agent)

Automated accessibility testing and fixes for WCAG 2.1 compliance.
"""

from .scanner import (
    AccessibilityScanner,
    AccessibilityFinding,
    AccessibilityRule,
    WCAGLevel,
    WCAGCriterion,
    AccessibilityScanResult,
    ColorContrastChecker,
    KeyboardNavigationValidator,
    ARIAValidator,
    accessibility_scanner,
)

__all__ = [
    "AccessibilityScanner",
    "AccessibilityFinding",
    "AccessibilityRule",
    "WCAGLevel",
    "WCAGCriterion",
    "AccessibilityScanResult",
    "ColorContrastChecker",
    "KeyboardNavigationValidator",
    "ARIAValidator",
    "accessibility_scanner",
]
