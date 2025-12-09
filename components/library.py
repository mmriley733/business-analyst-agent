"""
Smart Component Library
Owner: Felix (Frontend Agent)

AI-powered component library with semantic search, usage analytics,
and context-aware suggestions.
"""

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple


class ComponentCategory(Enum):
    """Component categories."""
    LAYOUT = "layout"
    NAVIGATION = "navigation"
    FORM = "form"
    DATA_DISPLAY = "data_display"
    FEEDBACK = "feedback"
    OVERLAY = "overlay"
    MEDIA = "media"
    UTILITY = "utility"


class ComponentComplexity(Enum):
    """Component complexity levels."""
    ATOMIC = "atomic"          # Basic building blocks (Button, Input)
    MOLECULE = "molecule"      # Combinations (SearchBar, FormField)
    ORGANISM = "organism"      # Complex (Header, DataTable)
    TEMPLATE = "template"      # Page sections
    PAGE = "page"              # Full pages


@dataclass
class AccessibilityInfo:
    """Accessibility information for a component."""
    wcag_level: str = "AA"  # A, AA, AAA
    aria_roles: List[str] = field(default_factory=list)
    keyboard_support: bool = True
    screen_reader_tested: bool = False
    color_contrast_ratio: Optional[float] = None
    focus_visible: bool = True
    issues: List[str] = field(default_factory=list)

    @property
    def score(self) -> float:
        """Calculate accessibility score (0-100)."""
        score = 50.0  # Base score

        if self.wcag_level == "AAA":
            score += 20
        elif self.wcag_level == "AA":
            score += 10

        if self.keyboard_support:
            score += 10
        if self.screen_reader_tested:
            score += 10
        if self.focus_visible:
            score += 5
        if self.color_contrast_ratio and self.color_contrast_ratio >= 4.5:
            score += 5

        # Deduct for issues
        score -= len(self.issues) * 5

        return max(0, min(100, score))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "wcag_level": self.wcag_level,
            "aria_roles": self.aria_roles,
            "keyboard_support": self.keyboard_support,
            "screen_reader_tested": self.screen_reader_tested,
            "score": self.score,
            "issues": self.issues,
        }


@dataclass
class ComponentProp:
    """A component property/prop definition."""
    name: str
    type: str
    required: bool = False
    default_value: Any = None
    description: str = ""
    options: List[Any] = field(default_factory=list)  # For enum-like props

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "type": self.type,
            "required": self.required,
            "default": self.default_value,
            "description": self.description,
            "options": self.options if self.options else None,
        }


@dataclass
class ComponentExample:
    """A usage example for a component."""
    name: str
    description: str
    code: str
    preview_url: Optional[str] = None
    tags: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "code": self.code,
            "preview_url": self.preview_url,
            "tags": self.tags,
        }


@dataclass
class Component:
    """A UI component in the library."""
    id: str
    name: str
    description: str
    category: ComponentCategory
    complexity: ComponentComplexity

    # Source and implementation
    source_path: str
    package: str = ""
    version: str = "1.0.0"

    # API
    props: List[ComponentProp] = field(default_factory=list)
    slots: List[str] = field(default_factory=list)
    events: List[str] = field(default_factory=list)

    # Documentation
    examples: List[ComponentExample] = field(default_factory=list)
    documentation_url: Optional[str] = None

    # Quality
    accessibility: AccessibilityInfo = field(default_factory=AccessibilityInfo)
    test_coverage: float = 0.0
    has_storybook: bool = False

    # Metadata
    tags: List[str] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)
    related_components: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    # Usage stats (populated by analytics)
    usage_count: int = 0
    popularity_score: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category.value,
            "complexity": self.complexity.value,
            "props": [p.to_dict() for p in self.props],
            "accessibility_score": self.accessibility.score,
            "test_coverage": f"{self.test_coverage:.1f}%",
            "usage_count": self.usage_count,
            "tags": self.tags,
        }


@dataclass
class ComponentUsage:
    """Tracks usage of a component."""
    component_id: str
    file_path: str
    line_number: int
    props_used: List[str]
    timestamp: datetime = field(default_factory=datetime.now)
    project: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "component_id": self.component_id,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "props_used": self.props_used,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class ComponentSuggestion:
    """An AI-generated component suggestion."""
    component: Component
    confidence: float
    reason: str
    context_match: str
    alternative_components: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "component": self.component.to_dict(),
            "confidence": f"{self.confidence:.0%}",
            "reason": self.reason,
            "context_match": self.context_match,
            "alternatives": self.alternative_components,
        }


class SemanticSearch:
    """
    Semantic search engine for components.
    """

    def __init__(self):
        # Keywords mapped to categories
        self._category_keywords = {
            ComponentCategory.LAYOUT: [
                "container", "grid", "flex", "stack", "box", "spacer",
                "divider", "center", "wrap", "layout"
            ],
            ComponentCategory.NAVIGATION: [
                "menu", "nav", "breadcrumb", "tabs", "pagination",
                "stepper", "link", "sidebar", "drawer"
            ],
            ComponentCategory.FORM: [
                "input", "button", "select", "checkbox", "radio",
                "switch", "slider", "form", "field", "textarea",
                "datepicker", "upload", "dropdown"
            ],
            ComponentCategory.DATA_DISPLAY: [
                "table", "list", "card", "avatar", "badge", "tag",
                "chip", "stat", "timeline", "tree", "accordion"
            ],
            ComponentCategory.FEEDBACK: [
                "alert", "toast", "notification", "progress", "spinner",
                "skeleton", "loading", "error", "success", "warning"
            ],
            ComponentCategory.OVERLAY: [
                "modal", "dialog", "popover", "tooltip", "drawer",
                "sheet", "overlay", "popup"
            ],
            ComponentCategory.MEDIA: [
                "image", "video", "audio", "icon", "avatar", "carousel",
                "gallery", "player"
            ],
            ComponentCategory.UTILITY: [
                "portal", "transition", "animation", "scroll", "resize",
                "clipboard", "focus", "hover"
            ],
        }

        # Synonyms for better matching
        self._synonyms = {
            "btn": "button",
            "img": "image",
            "nav": "navigation",
            "msg": "message",
            "err": "error",
            "warn": "warning",
            "info": "information",
            "dlg": "dialog",
            "txt": "text",
            "lbl": "label",
        }

    def search(
        self,
        query: str,
        components: List[Component],
        limit: int = 10,
    ) -> List[Tuple[Component, float]]:
        """Search components by query."""
        query_lower = query.lower()

        # Expand synonyms
        for abbrev, full in self._synonyms.items():
            query_lower = query_lower.replace(abbrev, full)

        query_terms = set(query_lower.split())

        scored_components = []
        for component in components:
            score = self._calculate_relevance(component, query_terms, query_lower)
            if score > 0:
                scored_components.append((component, score))

        # Sort by score descending
        scored_components.sort(key=lambda x: x[1], reverse=True)

        return scored_components[:limit]

    def _calculate_relevance(
        self,
        component: Component,
        query_terms: Set[str],
        full_query: str,
    ) -> float:
        """Calculate relevance score for a component."""
        score = 0.0

        # Name match (highest weight)
        name_lower = component.name.lower()
        if full_query in name_lower:
            score += 100
        elif any(term in name_lower for term in query_terms):
            score += 50

        # Description match
        desc_lower = component.description.lower()
        matching_terms = sum(1 for term in query_terms if term in desc_lower)
        score += matching_terms * 10

        # Tag match
        component_tags = set(t.lower() for t in component.tags)
        tag_matches = len(query_terms & component_tags)
        score += tag_matches * 20

        # Keyword match
        component_keywords = set(k.lower() for k in component.keywords)
        keyword_matches = len(query_terms & component_keywords)
        score += keyword_matches * 15

        # Category keyword match
        for category, keywords in self._category_keywords.items():
            if any(term in keywords for term in query_terms):
                if component.category == category:
                    score += 25

        # Boost popular components
        score += component.popularity_score * 0.1

        return score

    def find_similar(
        self,
        component: Component,
        all_components: List[Component],
        limit: int = 5,
    ) -> List[Component]:
        """Find similar components."""
        similar = []

        for other in all_components:
            if other.id == component.id:
                continue

            similarity = self._calculate_similarity(component, other)
            if similarity > 0.3:
                similar.append((other, similarity))

        similar.sort(key=lambda x: x[1], reverse=True)
        return [c for c, _ in similar[:limit]]

    def _calculate_similarity(
        self,
        comp1: Component,
        comp2: Component,
    ) -> float:
        """Calculate similarity between two components."""
        score = 0.0

        # Same category
        if comp1.category == comp2.category:
            score += 0.3

        # Same complexity
        if comp1.complexity == comp2.complexity:
            score += 0.1

        # Tag overlap
        tags1 = set(comp1.tags)
        tags2 = set(comp2.tags)
        if tags1 and tags2:
            overlap = len(tags1 & tags2) / len(tags1 | tags2)
            score += overlap * 0.3

        # Keyword overlap
        kw1 = set(comp1.keywords)
        kw2 = set(comp2.keywords)
        if kw1 and kw2:
            overlap = len(kw1 & kw2) / len(kw1 | kw2)
            score += overlap * 0.3

        return score


class UsageAnalytics:
    """
    Tracks and analyzes component usage.
    """

    def __init__(self, storage_path: str = "./component_analytics"):
        self._storage_path = Path(storage_path)
        self._storage_path.mkdir(parents=True, exist_ok=True)
        self._usage_file = self._storage_path / "usage.json"
        self._usage_data: List[Dict[str, Any]] = self._load_usage()

    def _load_usage(self) -> List[Dict[str, Any]]:
        """Load usage data."""
        if self._usage_file.exists():
            with open(self._usage_file, "r") as f:
                return json.load(f)
        return []

    def _save_usage(self):
        """Save usage data."""
        with open(self._usage_file, "w") as f:
            json.dump(self._usage_data, f, indent=2)

    def track_usage(self, usage: ComponentUsage):
        """Track a component usage."""
        self._usage_data.append(usage.to_dict())
        self._save_usage()

    def get_usage_count(self, component_id: str) -> int:
        """Get usage count for a component."""
        return sum(1 for u in self._usage_data if u["component_id"] == component_id)

    def get_popular_components(self, limit: int = 10) -> List[Tuple[str, int]]:
        """Get most used components."""
        counts: Dict[str, int] = {}
        for usage in self._usage_data:
            comp_id = usage["component_id"]
            counts[comp_id] = counts.get(comp_id, 0) + 1

        sorted_counts = sorted(counts.items(), key=lambda x: x[1], reverse=True)
        return sorted_counts[:limit]

    def get_prop_usage(self, component_id: str) -> Dict[str, int]:
        """Get prop usage statistics for a component."""
        prop_counts: Dict[str, int] = {}

        for usage in self._usage_data:
            if usage["component_id"] == component_id:
                for prop in usage.get("props_used", []):
                    prop_counts[prop] = prop_counts.get(prop, 0) + 1

        return prop_counts

    def get_usage_trends(
        self,
        component_id: str,
        days: int = 30,
    ) -> List[Dict[str, Any]]:
        """Get usage trends over time."""
        from collections import defaultdict

        daily_counts = defaultdict(int)

        for usage in self._usage_data:
            if usage["component_id"] == component_id:
                date = usage["timestamp"][:10]  # Extract date part
                daily_counts[date] += 1

        return [
            {"date": date, "count": count}
            for date, count in sorted(daily_counts.items())
        ][-days:]


class SuggestionEngine:
    """
    AI-powered component suggestion engine.
    """

    def __init__(self, search: SemanticSearch, analytics: UsageAnalytics):
        self._search = search
        self._analytics = analytics

        # Context patterns for suggestions
        self._context_patterns = {
            "form": ["form", "input", "submit", "validation", "field"],
            "list": ["list", "items", "collection", "array", "map"],
            "modal": ["dialog", "modal", "popup", "confirm", "alert"],
            "navigation": ["menu", "nav", "route", "link", "page"],
            "data": ["table", "grid", "data", "display", "show"],
        }

    def suggest_for_context(
        self,
        context: str,
        components: List[Component],
        limit: int = 5,
    ) -> List[ComponentSuggestion]:
        """Suggest components based on code context."""
        suggestions = []

        # Detect context type
        context_type = self._detect_context_type(context)

        # Search for relevant components
        search_results = self._search.search(context_type or context, components, limit * 2)

        for component, relevance in search_results[:limit]:
            # Calculate confidence based on relevance and popularity
            popularity = self._analytics.get_usage_count(component.id)
            confidence = min(0.95, (relevance / 100) * 0.7 + (min(popularity, 100) / 100) * 0.3)

            suggestion = ComponentSuggestion(
                component=component,
                confidence=confidence,
                reason=self._generate_reason(component, context_type or context),
                context_match=context_type or "general",
                alternative_components=[
                    c.id for c in self._search.find_similar(component, components, 3)
                ],
            )
            suggestions.append(suggestion)

        return suggestions

    def _detect_context_type(self, context: str) -> Optional[str]:
        """Detect the type of context from code."""
        context_lower = context.lower()

        for ctx_type, patterns in self._context_patterns.items():
            if any(pattern in context_lower for pattern in patterns):
                return ctx_type

        return None

    def _generate_reason(self, component: Component, context: str) -> str:
        """Generate reason for suggestion."""
        reasons = []

        if component.accessibility.score >= 80:
            reasons.append("excellent accessibility")

        if component.test_coverage >= 80:
            reasons.append("well-tested")

        if component.usage_count > 50:
            reasons.append("widely used")

        if component.has_storybook:
            reasons.append("has interactive examples")

        if not reasons:
            reasons.append(f"matches {context} context")

        return f"Suggested because: {', '.join(reasons)}"

    def suggest_composition(
        self,
        base_component: Component,
        components: List[Component],
    ) -> List[ComponentSuggestion]:
        """Suggest components that work well together."""
        suggestions = []

        # Find components that are commonly used together
        related_ids = set(base_component.related_components)

        for component in components:
            if component.id in related_ids:
                suggestions.append(ComponentSuggestion(
                    component=component,
                    confidence=0.85,
                    reason=f"Often used with {base_component.name}",
                    context_match="composition",
                ))

        # Also suggest based on complexity progression
        complexity_order = [
            ComponentComplexity.ATOMIC,
            ComponentComplexity.MOLECULE,
            ComponentComplexity.ORGANISM,
        ]

        if base_component.complexity in complexity_order:
            current_idx = complexity_order.index(base_component.complexity)

            if current_idx < len(complexity_order) - 1:
                next_complexity = complexity_order[current_idx + 1]
                for component in components:
                    if (component.complexity == next_complexity and
                        component.category == base_component.category and
                        component.id not in [s.component.id for s in suggestions]):
                        suggestions.append(ComponentSuggestion(
                            component=component,
                            confidence=0.7,
                            reason=f"Higher-level {component.category.value} component",
                            context_match="complexity_progression",
                        ))

        return suggestions[:5]


class ComponentPlayground:
    """
    Live component playground for previewing components.
    """

    def __init__(self, output_dir: str = "./component_playground"):
        self._output_dir = Path(output_dir)
        self._output_dir.mkdir(parents=True, exist_ok=True)

    def generate_preview(
        self,
        component: Component,
        props: Dict[str, Any],
    ) -> str:
        """Generate a preview URL for component with props."""
        preview_id = hashlib.md5(
            f"{component.id}:{json.dumps(props, sort_keys=True)}".encode()
        ).hexdigest()[:12]

        # Generate preview HTML
        html = self._generate_preview_html(component, props)

        preview_path = self._output_dir / f"{preview_id}.html"
        with open(preview_path, "w") as f:
            f.write(html)

        return str(preview_path)

    def _generate_preview_html(
        self,
        component: Component,
        props: Dict[str, Any],
    ) -> str:
        """Generate preview HTML."""
        props_json = json.dumps(props, indent=2)

        return f"""<!DOCTYPE html>
<html>
<head>
    <title>Preview: {component.name}</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            padding: 20px;
            background: #f5f5f5;
        }}
        .preview-container {{
            background: white;
            padding: 40px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .props-panel {{
            margin-top: 20px;
            padding: 16px;
            background: #1e1e1e;
            color: #d4d4d4;
            border-radius: 4px;
            font-family: monospace;
            font-size: 14px;
        }}
        h1 {{ margin: 0 0 8px 0; }}
        .meta {{ color: #666; font-size: 14px; }}
    </style>
</head>
<body>
    <h1>{component.name}</h1>
    <p class="meta">{component.description}</p>

    <div class="preview-container">
        <!-- Component would render here -->
        <div id="component-preview">
            [{component.name} preview with props]
        </div>
    </div>

    <div class="props-panel">
        <strong>Props:</strong>
        <pre>{props_json}</pre>
    </div>
</body>
</html>
"""

    def generate_comparison(
        self,
        components: List[Component],
    ) -> str:
        """Generate side-by-side comparison of components."""
        comparison_id = hashlib.md5(
            ":".join(c.id for c in components).encode()
        ).hexdigest()[:12]

        html = self._generate_comparison_html(components)

        comparison_path = self._output_dir / f"compare_{comparison_id}.html"
        with open(comparison_path, "w") as f:
            f.write(html)

        return str(comparison_path)

    def _generate_comparison_html(self, components: List[Component]) -> str:
        """Generate comparison HTML."""
        cards = ""
        for comp in components:
            cards += f"""
            <div class="component-card">
                <h3>{comp.name}</h3>
                <p>{comp.description}</p>
                <div class="meta">
                    <span>Category: {comp.category.value}</span>
                    <span>Complexity: {comp.complexity.value}</span>
                    <span>A11y Score: {comp.accessibility.score:.0f}</span>
                </div>
            </div>
"""

        return f"""<!DOCTYPE html>
<html>
<head>
    <title>Component Comparison</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            padding: 20px;
        }}
        .comparison-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
        }}
        .component-card {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            border: 1px solid #e5e5e5;
        }}
        .component-card h3 {{ margin: 0 0 8px 0; }}
        .meta {{ font-size: 12px; color: #666; }}
        .meta span {{ display: block; margin-top: 4px; }}
    </style>
</head>
<body>
    <h1>Component Comparison</h1>
    <div class="comparison-grid">
        {cards}
    </div>
</body>
</html>
"""


class ComponentLibrary:
    """
    Main component library manager.
    """

    def __init__(
        self,
        storage_path: str = "./component_library",
        analytics_path: str = "./component_analytics",
    ):
        self._storage_path = Path(storage_path)
        self._storage_path.mkdir(parents=True, exist_ok=True)
        self._components_file = self._storage_path / "components.json"

        self._components: Dict[str, Component] = {}
        self._search = SemanticSearch()
        self._analytics = UsageAnalytics(analytics_path)
        self._suggestions = SuggestionEngine(self._search, self._analytics)
        self._playground = ComponentPlayground()

        self._load_components()
        self._initialize_sample_components()

    def _load_components(self):
        """Load components from storage."""
        if self._components_file.exists():
            with open(self._components_file, "r") as f:
                data = json.load(f)
                # Would deserialize components here
                pass

    def _save_components(self):
        """Save components to storage."""
        data = {
            comp_id: comp.to_dict()
            for comp_id, comp in self._components.items()
        }
        with open(self._components_file, "w") as f:
            json.dump(data, f, indent=2)

    def _initialize_sample_components(self):
        """Initialize with sample components."""
        samples = [
            Component(
                id="btn-primary",
                name="Button",
                description="Primary action button with multiple variants and sizes",
                category=ComponentCategory.FORM,
                complexity=ComponentComplexity.ATOMIC,
                source_path="components/Button/Button.tsx",
                props=[
                    ComponentProp("variant", "string", False, "primary", "Button style variant",
                                  ["primary", "secondary", "outline", "ghost"]),
                    ComponentProp("size", "string", False, "medium", "Button size",
                                  ["small", "medium", "large"]),
                    ComponentProp("disabled", "boolean", False, False, "Disable the button"),
                    ComponentProp("loading", "boolean", False, False, "Show loading state"),
                    ComponentProp("onClick", "function", False, None, "Click handler"),
                ],
                accessibility=AccessibilityInfo(
                    wcag_level="AA",
                    aria_roles=["button"],
                    keyboard_support=True,
                    screen_reader_tested=True,
                    color_contrast_ratio=4.5,
                ),
                test_coverage=95.0,
                has_storybook=True,
                tags=["button", "action", "interactive", "form"],
                keywords=["click", "submit", "action", "cta"],
            ),
            Component(
                id="input-text",
                name="TextInput",
                description="Text input field with validation and helper text support",
                category=ComponentCategory.FORM,
                complexity=ComponentComplexity.ATOMIC,
                source_path="components/TextInput/TextInput.tsx",
                props=[
                    ComponentProp("value", "string", True, "", "Input value"),
                    ComponentProp("onChange", "function", True, None, "Change handler"),
                    ComponentProp("placeholder", "string", False, "", "Placeholder text"),
                    ComponentProp("error", "string", False, "", "Error message"),
                    ComponentProp("disabled", "boolean", False, False, "Disable input"),
                ],
                accessibility=AccessibilityInfo(
                    wcag_level="AA",
                    aria_roles=["textbox"],
                    keyboard_support=True,
                ),
                test_coverage=88.0,
                has_storybook=True,
                tags=["input", "text", "form", "field"],
                keywords=["type", "enter", "text", "input"],
            ),
            Component(
                id="modal-dialog",
                name="Modal",
                description="Accessible modal dialog with focus trap and keyboard navigation",
                category=ComponentCategory.OVERLAY,
                complexity=ComponentComplexity.MOLECULE,
                source_path="components/Modal/Modal.tsx",
                props=[
                    ComponentProp("isOpen", "boolean", True, False, "Control modal visibility"),
                    ComponentProp("onClose", "function", True, None, "Close handler"),
                    ComponentProp("title", "string", False, "", "Modal title"),
                    ComponentProp("size", "string", False, "medium", "Modal size",
                                  ["small", "medium", "large", "fullscreen"]),
                ],
                accessibility=AccessibilityInfo(
                    wcag_level="AA",
                    aria_roles=["dialog"],
                    keyboard_support=True,
                    screen_reader_tested=True,
                ),
                test_coverage=82.0,
                has_storybook=True,
                tags=["modal", "dialog", "overlay", "popup"],
                keywords=["popup", "dialog", "confirm", "alert"],
                related_components=["btn-primary"],
            ),
            Component(
                id="data-table",
                name="DataTable",
                description="Sortable, filterable data table with pagination",
                category=ComponentCategory.DATA_DISPLAY,
                complexity=ComponentComplexity.ORGANISM,
                source_path="components/DataTable/DataTable.tsx",
                props=[
                    ComponentProp("data", "array", True, [], "Table data"),
                    ComponentProp("columns", "array", True, [], "Column definitions"),
                    ComponentProp("sortable", "boolean", False, True, "Enable sorting"),
                    ComponentProp("pagination", "boolean", False, True, "Enable pagination"),
                    ComponentProp("pageSize", "number", False, 10, "Rows per page"),
                ],
                accessibility=AccessibilityInfo(
                    wcag_level="AA",
                    aria_roles=["table", "grid"],
                    keyboard_support=True,
                ),
                test_coverage=75.0,
                has_storybook=True,
                tags=["table", "data", "grid", "list"],
                keywords=["data", "rows", "columns", "sort", "filter"],
            ),
            Component(
                id="nav-menu",
                name="NavigationMenu",
                description="Responsive navigation menu with dropdown support",
                category=ComponentCategory.NAVIGATION,
                complexity=ComponentComplexity.ORGANISM,
                source_path="components/NavigationMenu/NavigationMenu.tsx",
                props=[
                    ComponentProp("items", "array", True, [], "Menu items"),
                    ComponentProp("orientation", "string", False, "horizontal", "Menu orientation",
                                  ["horizontal", "vertical"]),
                    ComponentProp("activeItem", "string", False, "", "Currently active item"),
                ],
                accessibility=AccessibilityInfo(
                    wcag_level="AA",
                    aria_roles=["navigation", "menubar"],
                    keyboard_support=True,
                ),
                test_coverage=78.0,
                has_storybook=True,
                tags=["navigation", "menu", "nav", "links"],
                keywords=["menu", "navigate", "links", "routes"],
            ),
        ]

        for comp in samples:
            self._components[comp.id] = comp

    def register_component(self, component: Component) -> str:
        """Register a new component."""
        self._components[component.id] = component
        self._save_components()
        return component.id

    def get_component(self, component_id: str) -> Optional[Component]:
        """Get a component by ID."""
        return self._components.get(component_id)

    def search(self, query: str, limit: int = 10) -> List[Tuple[Component, float]]:
        """Search for components."""
        return self._search.search(query, list(self._components.values()), limit)

    def get_suggestions(
        self,
        context: str,
        limit: int = 5,
    ) -> List[ComponentSuggestion]:
        """Get component suggestions for a context."""
        return self._suggestions.suggest_for_context(
            context,
            list(self._components.values()),
            limit,
        )

    def get_composition_suggestions(
        self,
        component_id: str,
    ) -> List[ComponentSuggestion]:
        """Get composition suggestions for a component."""
        component = self._components.get(component_id)
        if not component:
            return []

        return self._suggestions.suggest_composition(
            component,
            list(self._components.values()),
        )

    def track_usage(
        self,
        component_id: str,
        file_path: str,
        line_number: int,
        props_used: List[str],
    ):
        """Track component usage."""
        usage = ComponentUsage(
            component_id=component_id,
            file_path=file_path,
            line_number=line_number,
            props_used=props_used,
        )
        self._analytics.track_usage(usage)

        # Update component usage count
        if component_id in self._components:
            self._components[component_id].usage_count += 1

    def get_popular(self, limit: int = 10) -> List[Component]:
        """Get most popular components."""
        popular_ids = self._analytics.get_popular_components(limit)
        return [
            self._components[comp_id]
            for comp_id, _ in popular_ids
            if comp_id in self._components
        ]

    def generate_preview(
        self,
        component_id: str,
        props: Dict[str, Any],
    ) -> Optional[str]:
        """Generate preview for a component."""
        component = self._components.get(component_id)
        if not component:
            return None

        return self._playground.generate_preview(component, props)

    def compare_components(self, component_ids: List[str]) -> Optional[str]:
        """Generate comparison of components."""
        components = [
            self._components[cid]
            for cid in component_ids
            if cid in self._components
        ]

        if not components:
            return None

        return self._playground.generate_comparison(components)

    def get_by_category(self, category: ComponentCategory) -> List[Component]:
        """Get all components in a category."""
        return [
            c for c in self._components.values()
            if c.category == category
        ]

    def get_by_accessibility_score(
        self,
        min_score: float = 80.0,
    ) -> List[Component]:
        """Get components with high accessibility scores."""
        return [
            c for c in self._components.values()
            if c.accessibility.score >= min_score
        ]

    def generate_documentation(self, component_id: str) -> Optional[str]:
        """Auto-generate documentation for a component."""
        component = self._components.get(component_id)
        if not component:
            return None

        # Generate markdown documentation
        props_table = "| Prop | Type | Required | Default | Description |\n"
        props_table += "|------|------|----------|---------|-------------|\n"

        for prop in component.props:
            required = "Yes" if prop.required else "No"
            default = str(prop.default_value) if prop.default_value is not None else "-"
            props_table += f"| {prop.name} | `{prop.type}` | {required} | {default} | {prop.description} |\n"

        doc = f"""# {component.name}

{component.description}

## Category
{component.category.value}

## Complexity
{component.complexity.value}

## Props

{props_table}

## Accessibility

- WCAG Level: {component.accessibility.wcag_level}
- Keyboard Support: {'Yes' if component.accessibility.keyboard_support else 'No'}
- Accessibility Score: {component.accessibility.score:.0f}/100

## Usage

```tsx
import {{ {component.name} }} from '{component.package or "components"}';

<{component.name}
  // Add props here
/>
```

## Tags
{', '.join(component.tags)}
"""

        return doc

    def get_library_stats(self) -> Dict[str, Any]:
        """Get library statistics."""
        components = list(self._components.values())

        by_category = {}
        for cat in ComponentCategory:
            by_category[cat.value] = len([c for c in components if c.category == cat])

        by_complexity = {}
        for comp in ComponentComplexity:
            by_complexity[comp.value] = len([c for c in components if c.complexity == comp])

        avg_a11y = sum(c.accessibility.score for c in components) / len(components) if components else 0
        avg_coverage = sum(c.test_coverage for c in components) / len(components) if components else 0

        return {
            "total_components": len(components),
            "by_category": by_category,
            "by_complexity": by_complexity,
            "average_accessibility_score": f"{avg_a11y:.1f}",
            "average_test_coverage": f"{avg_coverage:.1f}%",
            "with_storybook": len([c for c in components if c.has_storybook]),
        }


# Global component library instance
component_library = ComponentLibrary()
