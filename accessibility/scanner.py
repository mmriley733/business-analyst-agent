"""
Accessibility Scanner
Owner: Felix (Frontend Developer Agent)

Automated accessibility testing for WCAG 2.1 compliance.
Includes color contrast checking, keyboard navigation validation,
and ARIA attribute verification.
"""

import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
import math


class WCAGLevel(Enum):
    """WCAG conformance levels."""
    A = "A"
    AA = "AA"
    AAA = "AAA"


class WCAGCriterion(Enum):
    """WCAG 2.1 Success Criteria."""
    # Perceivable
    NON_TEXT_CONTENT = "1.1.1"
    AUDIO_VIDEO_ALTERNATIVES = "1.2.1"
    CAPTIONS = "1.2.2"
    INFO_RELATIONSHIPS = "1.3.1"
    MEANINGFUL_SEQUENCE = "1.3.2"
    SENSORY_CHARACTERISTICS = "1.3.3"
    USE_OF_COLOR = "1.4.1"
    CONTRAST_MINIMUM = "1.4.3"
    RESIZE_TEXT = "1.4.4"
    IMAGES_OF_TEXT = "1.4.5"
    CONTRAST_ENHANCED = "1.4.6"

    # Operable
    KEYBOARD = "2.1.1"
    NO_KEYBOARD_TRAP = "2.1.2"
    TIMING_ADJUSTABLE = "2.2.1"
    PAUSE_STOP_HIDE = "2.2.2"
    BYPASS_BLOCKS = "2.4.1"
    PAGE_TITLED = "2.4.2"
    FOCUS_ORDER = "2.4.3"
    LINK_PURPOSE = "2.4.4"
    MULTIPLE_WAYS = "2.4.5"
    HEADINGS_LABELS = "2.4.6"
    FOCUS_VISIBLE = "2.4.7"

    # Understandable
    LANGUAGE_OF_PAGE = "3.1.1"
    ON_FOCUS = "3.2.1"
    ON_INPUT = "3.2.2"
    ERROR_IDENTIFICATION = "3.3.1"
    LABELS_INSTRUCTIONS = "3.3.2"

    # Robust
    PARSING = "4.1.1"
    NAME_ROLE_VALUE = "4.1.2"


@dataclass
class AccessibilityFinding:
    """An accessibility issue finding."""
    id: str
    title: str
    description: str
    wcag_criterion: WCAGCriterion
    wcag_level: WCAGLevel
    severity: str  # critical, serious, moderate, minor
    element: str  # HTML element or selector
    file_path: str = ""
    line_number: Optional[int] = None
    code_snippet: str = ""
    recommendation: str = ""
    auto_fixable: bool = False
    fix_code: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "wcag_criterion": self.wcag_criterion.value,
            "wcag_level": self.wcag_level.value,
            "severity": self.severity,
            "element": self.element,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "recommendation": self.recommendation,
            "auto_fixable": self.auto_fixable,
        }


@dataclass
class AccessibilityScanResult:
    """Result of an accessibility scan."""
    files_scanned: int
    findings: List[AccessibilityFinding]
    passed_rules: int
    failed_rules: int
    wcag_level_achieved: Optional[WCAGLevel]
    scan_duration_ms: float
    scanned_at: datetime = field(default_factory=datetime.now)

    @property
    def compliance_score(self) -> float:
        """Calculate compliance score (0-100)."""
        total = self.passed_rules + self.failed_rules
        if total == 0:
            return 100.0
        return (self.passed_rules / total) * 100

    def to_dict(self) -> Dict[str, Any]:
        return {
            "files_scanned": self.files_scanned,
            "total_findings": len(self.findings),
            "passed_rules": self.passed_rules,
            "failed_rules": self.failed_rules,
            "compliance_score": round(self.compliance_score, 1),
            "wcag_level_achieved": self.wcag_level_achieved.value if self.wcag_level_achieved else None,
            "scan_duration_ms": round(self.scan_duration_ms, 2),
        }


class AccessibilityRule:
    """Base class for accessibility rules."""

    def __init__(
        self,
        rule_id: str,
        title: str,
        wcag_criterion: WCAGCriterion,
        wcag_level: WCAGLevel,
        severity: str = "moderate",
    ):
        self.rule_id = rule_id
        self.title = title
        self.wcag_criterion = wcag_criterion
        self.wcag_level = wcag_level
        self.severity = severity

    def check(self, html: str, file_path: str) -> List[AccessibilityFinding]:
        """Check HTML against this rule. Override in subclasses."""
        return []


class ImageAltTextRule(AccessibilityRule):
    """Check that images have alt text."""

    def __init__(self):
        super().__init__(
            rule_id="IMG001",
            title="Images must have alt text",
            wcag_criterion=WCAGCriterion.NON_TEXT_CONTENT,
            wcag_level=WCAGLevel.A,
            severity="critical",
        )

    def check(self, html: str, file_path: str) -> List[AccessibilityFinding]:
        findings = []

        # Find img tags without alt attribute
        img_pattern = r'<img\s+(?![^>]*\balt\s*=)[^>]*>'
        for match in re.finditer(img_pattern, html, re.IGNORECASE):
            line_number = html[:match.start()].count('\n') + 1
            findings.append(AccessibilityFinding(
                id=f"{self.rule_id}-{line_number}",
                title=self.title,
                description="Image element is missing alt attribute.",
                wcag_criterion=self.wcag_criterion,
                wcag_level=self.wcag_level,
                severity=self.severity,
                element=match.group()[:100],
                file_path=file_path,
                line_number=line_number,
                recommendation="Add alt attribute describing the image content, or alt='' for decorative images.",
                auto_fixable=False,
            ))

        # Find img tags with empty alt (might be intentional for decorative)
        empty_alt_pattern = r'<img\s+[^>]*\balt\s*=\s*["\']["\'][^>]*>'
        for match in re.finditer(empty_alt_pattern, html, re.IGNORECASE):
            line_number = html[:match.start()].count('\n') + 1
            findings.append(AccessibilityFinding(
                id=f"{self.rule_id}-empty-{line_number}",
                title="Image has empty alt text",
                description="Image has empty alt attribute. Verify this is intentional for decorative images.",
                wcag_criterion=self.wcag_criterion,
                wcag_level=self.wcag_level,
                severity="minor",
                element=match.group()[:100],
                file_path=file_path,
                line_number=line_number,
                recommendation="If decorative, empty alt is correct. Otherwise, add descriptive alt text.",
                auto_fixable=False,
            ))

        return findings


class FormLabelRule(AccessibilityRule):
    """Check that form inputs have labels."""

    def __init__(self):
        super().__init__(
            rule_id="FORM001",
            title="Form inputs must have labels",
            wcag_criterion=WCAGCriterion.LABELS_INSTRUCTIONS,
            wcag_level=WCAGLevel.A,
            severity="serious",
        )

    def check(self, html: str, file_path: str) -> List[AccessibilityFinding]:
        findings = []

        # Find inputs without aria-label, aria-labelledby, or associated label
        input_pattern = r'<input\s+(?![^>]*(?:aria-label|aria-labelledby|id\s*=\s*["\'][^"\']+["\'])[^>]*>)[^>]*type\s*=\s*["\'](?!hidden|submit|button)["\'][^>]*>'

        for match in re.finditer(input_pattern, html, re.IGNORECASE):
            line_number = html[:match.start()].count('\n') + 1
            findings.append(AccessibilityFinding(
                id=f"{self.rule_id}-{line_number}",
                title=self.title,
                description="Form input is missing a label.",
                wcag_criterion=self.wcag_criterion,
                wcag_level=self.wcag_level,
                severity=self.severity,
                element=match.group()[:100],
                file_path=file_path,
                line_number=line_number,
                recommendation="Add a <label> element with 'for' attribute, or use aria-label/aria-labelledby.",
                auto_fixable=False,
            ))

        return findings


class HeadingStructureRule(AccessibilityRule):
    """Check heading structure."""

    def __init__(self):
        super().__init__(
            rule_id="HEAD001",
            title="Headings should be in logical order",
            wcag_criterion=WCAGCriterion.INFO_RELATIONSHIPS,
            wcag_level=WCAGLevel.A,
            severity="moderate",
        )

    def check(self, html: str, file_path: str) -> List[AccessibilityFinding]:
        findings = []

        # Find all headings
        heading_pattern = r'<h([1-6])[^>]*>'
        headings = [(int(m.group(1)), m.start()) for m in re.finditer(heading_pattern, html, re.IGNORECASE)]

        prev_level = 0
        for level, pos in headings:
            line_number = html[:pos].count('\n') + 1

            # Check for skipped levels (e.g., h1 -> h3)
            if prev_level > 0 and level > prev_level + 1:
                findings.append(AccessibilityFinding(
                    id=f"{self.rule_id}-skip-{line_number}",
                    title="Heading level skipped",
                    description=f"Heading skipped from h{prev_level} to h{level}.",
                    wcag_criterion=self.wcag_criterion,
                    wcag_level=self.wcag_level,
                    severity=self.severity,
                    element=f"h{level}",
                    file_path=file_path,
                    line_number=line_number,
                    recommendation=f"Use h{prev_level + 1} instead, or restructure the heading hierarchy.",
                    auto_fixable=False,
                ))

            prev_level = level

        # Check for missing h1
        h1_exists = any(level == 1 for level, _ in headings)
        if headings and not h1_exists:
            findings.append(AccessibilityFinding(
                id=f"{self.rule_id}-no-h1",
                title="Page missing h1 heading",
                description="Page does not have an h1 heading.",
                wcag_criterion=self.wcag_criterion,
                wcag_level=self.wcag_level,
                severity="serious",
                element="document",
                file_path=file_path,
                recommendation="Add an h1 heading that describes the main content of the page.",
                auto_fixable=False,
            ))

        return findings


class LinkTextRule(AccessibilityRule):
    """Check that links have descriptive text."""

    def __init__(self):
        super().__init__(
            rule_id="LINK001",
            title="Links must have descriptive text",
            wcag_criterion=WCAGCriterion.LINK_PURPOSE,
            wcag_level=WCAGLevel.A,
            severity="serious",
        )

    def check(self, html: str, file_path: str) -> List[AccessibilityFinding]:
        findings = []

        # Find links with non-descriptive text
        non_descriptive = ['click here', 'here', 'read more', 'more', 'link', 'learn more']

        link_pattern = r'<a\s+[^>]*>([^<]*)</a>'
        for match in re.finditer(link_pattern, html, re.IGNORECASE):
            link_text = match.group(1).strip().lower()
            line_number = html[:match.start()].count('\n') + 1

            if link_text in non_descriptive:
                findings.append(AccessibilityFinding(
                    id=f"{self.rule_id}-{line_number}",
                    title=self.title,
                    description=f"Link text '{link_text}' is not descriptive.",
                    wcag_criterion=self.wcag_criterion,
                    wcag_level=self.wcag_level,
                    severity=self.severity,
                    element=match.group()[:100],
                    file_path=file_path,
                    line_number=line_number,
                    recommendation="Use descriptive link text that explains the destination or purpose.",
                    auto_fixable=False,
                ))

            # Check for empty links
            if not link_text and 'aria-label' not in match.group().lower():
                findings.append(AccessibilityFinding(
                    id=f"{self.rule_id}-empty-{line_number}",
                    title="Link has no accessible text",
                    description="Link has no text content or aria-label.",
                    wcag_criterion=self.wcag_criterion,
                    wcag_level=self.wcag_level,
                    severity="critical",
                    element=match.group()[:100],
                    file_path=file_path,
                    line_number=line_number,
                    recommendation="Add text content or aria-label to the link.",
                    auto_fixable=False,
                ))

        return findings


class ColorContrastChecker:
    """Checks color contrast ratios for WCAG compliance."""

    @staticmethod
    def hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
        """Convert hex color to RGB."""
        hex_color = hex_color.lstrip('#')
        if len(hex_color) == 3:
            hex_color = ''.join([c * 2 for c in hex_color])
        return tuple(int(hex_color[i:i + 2], 16) for i in (0, 2, 4))

    @staticmethod
    def relative_luminance(rgb: Tuple[int, int, int]) -> float:
        """Calculate relative luminance."""
        def channel_luminance(c: int) -> float:
            c = c / 255
            return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

        r, g, b = rgb
        return 0.2126 * channel_luminance(r) + 0.7152 * channel_luminance(g) + 0.0722 * channel_luminance(b)

    @staticmethod
    def contrast_ratio(color1: str, color2: str) -> float:
        """Calculate contrast ratio between two colors."""
        rgb1 = ColorContrastChecker.hex_to_rgb(color1)
        rgb2 = ColorContrastChecker.hex_to_rgb(color2)

        l1 = ColorContrastChecker.relative_luminance(rgb1)
        l2 = ColorContrastChecker.relative_luminance(rgb2)

        lighter = max(l1, l2)
        darker = min(l1, l2)

        return (lighter + 0.05) / (darker + 0.05)

    @staticmethod
    def check_wcag_aa(foreground: str, background: str, is_large_text: bool = False) -> bool:
        """Check if contrast meets WCAG AA."""
        ratio = ColorContrastChecker.contrast_ratio(foreground, background)
        threshold = 3.0 if is_large_text else 4.5
        return ratio >= threshold

    @staticmethod
    def check_wcag_aaa(foreground: str, background: str, is_large_text: bool = False) -> bool:
        """Check if contrast meets WCAG AAA."""
        ratio = ColorContrastChecker.contrast_ratio(foreground, background)
        threshold = 4.5 if is_large_text else 7.0
        return ratio >= threshold

    def check(self, css_content: str, file_path: str) -> List[AccessibilityFinding]:
        """Check CSS for color contrast issues (heuristic-based)."""
        findings = []

        # This is a simplified checker - in production would parse CSS properly
        # and check actual color combinations

        # Find color definitions
        color_pattern = r'color\s*:\s*(#[0-9a-fA-F]{3,6}|rgb\([^)]+\))'
        bg_pattern = r'background(?:-color)?\s*:\s*(#[0-9a-fA-F]{3,6}|rgb\([^)]+\))'

        # Just flag potential issues for manual review
        colors = re.findall(color_pattern, css_content)
        backgrounds = re.findall(bg_pattern, css_content)

        if colors and backgrounds:
            findings.append(AccessibilityFinding(
                id="CONTRAST-001",
                title="Color contrast review needed",
                description=f"Found {len(colors)} text colors and {len(backgrounds)} background colors. Review contrast ratios.",
                wcag_criterion=WCAGCriterion.CONTRAST_MINIMUM,
                wcag_level=WCAGLevel.AA,
                severity="moderate",
                element="stylesheet",
                file_path=file_path,
                recommendation="Verify all color combinations meet WCAG AA contrast ratio of 4.5:1 for normal text.",
                auto_fixable=False,
            ))

        return findings


class KeyboardNavigationValidator:
    """Validates keyboard navigation accessibility."""

    def check(self, html: str, file_path: str) -> List[AccessibilityFinding]:
        """Check for keyboard navigation issues."""
        findings = []

        # Check for positive tabindex (disrupts natural tab order)
        tabindex_pattern = r'tabindex\s*=\s*["\']([1-9][0-9]*)["\']'
        for match in re.finditer(tabindex_pattern, html):
            line_number = html[:match.start()].count('\n') + 1
            findings.append(AccessibilityFinding(
                id=f"KBD001-{line_number}",
                title="Positive tabindex value",
                description=f"tabindex='{match.group(1)}' disrupts natural keyboard navigation order.",
                wcag_criterion=WCAGCriterion.FOCUS_ORDER,
                wcag_level=WCAGLevel.A,
                severity="serious",
                element=f"tabindex={match.group(1)}",
                file_path=file_path,
                line_number=line_number,
                recommendation="Use tabindex='0' to add to tab order, or remove to use natural DOM order.",
                auto_fixable=True,
                fix_code='tabindex="0"',
            ))

        # Check for click handlers without keyboard support
        onclick_pattern = r'onclick\s*=\s*["\'][^"\']+["\'](?![^>]*(?:onkeypress|onkeydown|onkeyup))'
        for match in re.finditer(onclick_pattern, html, re.IGNORECASE):
            line_number = html[:match.start()].count('\n') + 1
            findings.append(AccessibilityFinding(
                id=f"KBD002-{line_number}",
                title="Click handler without keyboard support",
                description="Element has onclick but no keyboard event handler.",
                wcag_criterion=WCAGCriterion.KEYBOARD,
                wcag_level=WCAGLevel.A,
                severity="serious",
                element=match.group()[:100],
                file_path=file_path,
                line_number=line_number,
                recommendation="Add onkeypress or onkeydown handler for keyboard users.",
                auto_fixable=False,
            ))

        # Check for elements that should be focusable
        interactive_non_button = r'<(?:div|span)\s+[^>]*onclick[^>]*>(?![^<]*role\s*=\s*["\']button["\'])'
        for match in re.finditer(interactive_non_button, html, re.IGNORECASE):
            line_number = html[:match.start()].count('\n') + 1
            findings.append(AccessibilityFinding(
                id=f"KBD003-{line_number}",
                title="Non-interactive element with click handler",
                description="div/span with onclick should be a button or have role='button'.",
                wcag_criterion=WCAGCriterion.NAME_ROLE_VALUE,
                wcag_level=WCAGLevel.A,
                severity="serious",
                element=match.group()[:100],
                file_path=file_path,
                line_number=line_number,
                recommendation="Use <button> element, or add role='button' and tabindex='0'.",
                auto_fixable=False,
            ))

        return findings


class ARIAValidator:
    """Validates ARIA attribute usage."""

    VALID_ROLES = {
        'alert', 'alertdialog', 'application', 'article', 'banner', 'button',
        'cell', 'checkbox', 'columnheader', 'combobox', 'complementary',
        'contentinfo', 'definition', 'dialog', 'directory', 'document', 'feed',
        'figure', 'form', 'grid', 'gridcell', 'group', 'heading', 'img', 'link',
        'list', 'listbox', 'listitem', 'log', 'main', 'marquee', 'math', 'menu',
        'menubar', 'menuitem', 'menuitemcheckbox', 'menuitemradio', 'navigation',
        'none', 'note', 'option', 'presentation', 'progressbar', 'radio',
        'radiogroup', 'region', 'row', 'rowgroup', 'rowheader', 'scrollbar',
        'search', 'searchbox', 'separator', 'slider', 'spinbutton', 'status',
        'switch', 'tab', 'table', 'tablist', 'tabpanel', 'term', 'textbox',
        'timer', 'toolbar', 'tooltip', 'tree', 'treegrid', 'treeitem'
    }

    def check(self, html: str, file_path: str) -> List[AccessibilityFinding]:
        """Check ARIA attribute usage."""
        findings = []

        # Check for invalid roles
        role_pattern = r'role\s*=\s*["\']([^"\']+)["\']'
        for match in re.finditer(role_pattern, html, re.IGNORECASE):
            role = match.group(1).lower()
            line_number = html[:match.start()].count('\n') + 1

            if role not in self.VALID_ROLES:
                findings.append(AccessibilityFinding(
                    id=f"ARIA001-{line_number}",
                    title="Invalid ARIA role",
                    description=f"'{role}' is not a valid ARIA role.",
                    wcag_criterion=WCAGCriterion.NAME_ROLE_VALUE,
                    wcag_level=WCAGLevel.A,
                    severity="serious",
                    element=f"role='{role}'",
                    file_path=file_path,
                    line_number=line_number,
                    recommendation=f"Use a valid ARIA role. Did you mean one of: {', '.join(sorted([r for r in self.VALID_ROLES if r.startswith(role[:3])])[:5])}?",
                    auto_fixable=False,
                ))

        # Check for aria-hidden on focusable elements
        aria_hidden_pattern = r'<(?:a|button|input|select|textarea)\s+[^>]*aria-hidden\s*=\s*["\']true["\'][^>]*>'
        for match in re.finditer(aria_hidden_pattern, html, re.IGNORECASE):
            line_number = html[:match.start()].count('\n') + 1
            findings.append(AccessibilityFinding(
                id=f"ARIA002-{line_number}",
                title="Focusable element with aria-hidden",
                description="Focusable element should not have aria-hidden='true'.",
                wcag_criterion=WCAGCriterion.NAME_ROLE_VALUE,
                wcag_level=WCAGLevel.A,
                severity="critical",
                element=match.group()[:100],
                file_path=file_path,
                line_number=line_number,
                recommendation="Remove aria-hidden or make the element non-focusable.",
                auto_fixable=False,
            ))

        # Check for duplicate IDs (ARIA references)
        id_pattern = r'id\s*=\s*["\']([^"\']+)["\']'
        ids = [m.group(1) for m in re.finditer(id_pattern, html)]
        duplicates = [id for id in set(ids) if ids.count(id) > 1]

        for dup_id in duplicates:
            findings.append(AccessibilityFinding(
                id=f"ARIA003-{dup_id}",
                title="Duplicate ID attribute",
                description=f"ID '{dup_id}' is used multiple times. IDs must be unique.",
                wcag_criterion=WCAGCriterion.PARSING,
                wcag_level=WCAGLevel.A,
                severity="serious",
                element=f"id='{dup_id}'",
                file_path=file_path,
                recommendation="Ensure each ID is unique on the page.",
                auto_fixable=False,
            ))

        return findings


class AccessibilityScanner:
    """
    Main accessibility scanner that orchestrates all checks.

    Usage:
        scanner = AccessibilityScanner()
        result = scanner.scan_file("index.html")
        print(result.compliance_score)
    """

    def __init__(self, target_level: WCAGLevel = WCAGLevel.AA):
        self.target_level = target_level
        self._rules: List[AccessibilityRule] = []
        self._contrast_checker = ColorContrastChecker()
        self._keyboard_validator = KeyboardNavigationValidator()
        self._aria_validator = ARIAValidator()

        # Register default rules
        self._rules.extend([
            ImageAltTextRule(),
            FormLabelRule(),
            HeadingStructureRule(),
            LinkTextRule(),
        ])

    def add_rule(self, rule: AccessibilityRule):
        """Add a custom rule."""
        self._rules.append(rule)

    def scan_html(self, html: str, file_path: str = "") -> AccessibilityScanResult:
        """Scan HTML content for accessibility issues."""
        import time
        start_time = time.time()

        findings = []
        passed_rules = 0
        failed_rules = 0

        # Run all rules
        for rule in self._rules:
            rule_findings = rule.check(html, file_path)
            if rule_findings:
                findings.extend(rule_findings)
                failed_rules += 1
            else:
                passed_rules += 1

        # Run keyboard validation
        kbd_findings = self._keyboard_validator.check(html, file_path)
        findings.extend(kbd_findings)
        if kbd_findings:
            failed_rules += 1
        else:
            passed_rules += 1

        # Run ARIA validation
        aria_findings = self._aria_validator.check(html, file_path)
        findings.extend(aria_findings)
        if aria_findings:
            failed_rules += 1
        else:
            passed_rules += 1

        duration_ms = (time.time() - start_time) * 1000

        # Determine achieved WCAG level
        level_achieved = self._determine_level_achieved(findings)

        return AccessibilityScanResult(
            files_scanned=1,
            findings=findings,
            passed_rules=passed_rules,
            failed_rules=failed_rules,
            wcag_level_achieved=level_achieved,
            scan_duration_ms=duration_ms,
        )

    def scan_file(self, file_path: str) -> AccessibilityScanResult:
        """Scan an HTML file."""
        from pathlib import Path

        path = Path(file_path)
        if not path.exists():
            return AccessibilityScanResult(
                files_scanned=0,
                findings=[],
                passed_rules=0,
                failed_rules=0,
                wcag_level_achieved=None,
                scan_duration_ms=0,
            )

        html = path.read_text()
        return self.scan_html(html, file_path)

    def _determine_level_achieved(self, findings: List[AccessibilityFinding]) -> Optional[WCAGLevel]:
        """Determine the WCAG level achieved based on findings."""
        has_level_a_failure = any(
            f.wcag_level == WCAGLevel.A and f.severity in ['critical', 'serious']
            for f in findings
        )
        has_level_aa_failure = any(
            f.wcag_level == WCAGLevel.AA and f.severity in ['critical', 'serious']
            for f in findings
        )

        if has_level_a_failure:
            return None
        elif has_level_aa_failure:
            return WCAGLevel.A
        else:
            return WCAGLevel.AA

    def generate_report(self, result: AccessibilityScanResult) -> str:
        """Generate accessibility report."""
        lines = [
            "# Accessibility Scan Report",
            f"**Scanned:** {result.scanned_at.strftime('%Y-%m-%d %H:%M')}",
            f"**Files Scanned:** {result.files_scanned}",
            "",
            "## Summary",
            "",
            f"- **Compliance Score:** {result.compliance_score:.1f}%",
            f"- **WCAG Level Achieved:** {result.wcag_level_achieved.value if result.wcag_level_achieved else 'None'}",
            f"- **Rules Passed:** {result.passed_rules}",
            f"- **Rules Failed:** {result.failed_rules}",
            f"- **Total Findings:** {len(result.findings)}",
            "",
        ]

        if result.findings:
            lines.extend([
                "## Findings by Severity",
                "",
            ])

            for severity in ['critical', 'serious', 'moderate', 'minor']:
                severity_findings = [f for f in result.findings if f.severity == severity]
                if severity_findings:
                    emoji = {'critical': '🔴', 'serious': '🟠', 'moderate': '🟡', 'minor': '🟢'}.get(severity, '⚪')
                    lines.append(f"### {emoji} {severity.upper()} ({len(severity_findings)})")
                    lines.append("")
                    for finding in severity_findings:
                        lines.append(f"#### {finding.title}")
                        lines.append(f"- **WCAG:** {finding.wcag_criterion.value} (Level {finding.wcag_level.value})")
                        lines.append(f"- **Element:** `{finding.element[:50]}...`" if len(finding.element) > 50 else f"- **Element:** `{finding.element}`")
                        if finding.file_path:
                            lines.append(f"- **Location:** {finding.file_path}:{finding.line_number or '?'}")
                        lines.append("")
                        lines.append(finding.description)
                        lines.append("")
                        lines.append(f"**Recommendation:** {finding.recommendation}")
                        lines.append("")

        return "\n".join(lines)


# Global scanner instance
accessibility_scanner = AccessibilityScanner()
