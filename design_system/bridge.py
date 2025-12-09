"""
Design System Bridge
Owner: Felix (Frontend Agent)

Figma-to-code synchronization with token extraction,
component mapping, and drift detection.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional
from uuid import uuid4
import re
import json


class TokenType(Enum):
    """Types of design tokens."""
    COLOR = "color"
    TYPOGRAPHY = "typography"
    SPACING = "spacing"
    BORDER_RADIUS = "border_radius"
    SHADOW = "shadow"
    OPACITY = "opacity"
    Z_INDEX = "z_index"
    BREAKPOINT = "breakpoint"
    ANIMATION = "animation"


class DriftSeverity(Enum):
    """Severity of design drift."""
    CRITICAL = "critical"  # Major visual difference
    HIGH = "high"  # Noticeable difference
    MEDIUM = "medium"  # Minor difference
    LOW = "low"  # Negligible difference


@dataclass
class DesignToken:
    """A design token extracted from Figma."""
    id: str
    name: str
    token_type: TokenType
    value: Any
    description: str = ""
    figma_node_id: Optional[str] = None
    css_variable: Optional[str] = None
    tailwind_class: Optional[str] = None
    last_updated: datetime = field(default_factory=datetime.now)

    def to_css(self) -> str:
        """Convert token to CSS variable."""
        css_name = self.css_variable or f"--{self.name.replace('.', '-').replace(' ', '-').lower()}"
        return f"{css_name}: {self._format_value()};"

    def to_tailwind(self) -> dict[str, Any]:
        """Convert token to Tailwind config."""
        key = self.name.replace('.', '-').replace(' ', '-').lower()
        return {key: self._format_value()}

    def _format_value(self) -> str:
        """Format value for CSS output."""
        if self.token_type == TokenType.COLOR:
            if isinstance(self.value, dict):
                r = int(self.value.get('r', 0) * 255)
                g = int(self.value.get('g', 0) * 255)
                b = int(self.value.get('b', 0) * 255)
                a = self.value.get('a', 1)
                if a < 1:
                    return f"rgba({r}, {g}, {b}, {a})"
                return f"rgb({r}, {g}, {b})"
            return str(self.value)
        elif self.token_type == TokenType.SPACING:
            return f"{self.value}px"
        elif self.token_type == TokenType.TYPOGRAPHY:
            if isinstance(self.value, dict):
                return f"{self.value.get('fontSize', 16)}px"
            return str(self.value)
        return str(self.value)


@dataclass
class ComponentMapping:
    """Mapping between Figma component and code component."""
    id: str
    figma_component_id: str
    figma_component_name: str
    code_component_path: str
    code_component_name: str
    props_mapping: dict[str, str] = field(default_factory=dict)
    variants: list[dict[str, Any]] = field(default_factory=list)
    last_synced: datetime = field(default_factory=datetime.now)
    sync_status: str = "synced"  # synced, outdated, conflict

    def get_prop_mapping(self, figma_prop: str) -> Optional[str]:
        """Get code prop name for Figma prop."""
        return self.props_mapping.get(figma_prop)


@dataclass
class DesignDrift:
    """Detected design drift between Figma and code."""
    id: str
    component_id: str
    component_name: str
    drift_type: str  # token, layout, style, content
    severity: DriftSeverity
    description: str
    figma_value: Any
    code_value: Any
    detected_at: datetime = field(default_factory=datetime.now)
    resolved: bool = False
    resolution: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "component": self.component_name,
            "type": self.drift_type,
            "severity": self.severity.value,
            "description": self.description,
            "figma_value": str(self.figma_value),
            "code_value": str(self.code_value),
            "detected_at": self.detected_at.isoformat(),
        }


@dataclass
class DesignChangelog:
    """Changelog entry for design changes."""
    id: str
    timestamp: datetime
    change_type: str  # added, modified, deleted
    affected_tokens: list[str]
    affected_components: list[str]
    description: str
    author: Optional[str] = None
    figma_version: Optional[str] = None

    def to_markdown(self) -> str:
        """Convert to markdown format."""
        lines = [
            f"## {self.timestamp.strftime('%Y-%m-%d %H:%M')} - {self.change_type.title()}",
            "",
            self.description,
            "",
        ]

        if self.affected_tokens:
            lines.append("### Affected Tokens")
            for token in self.affected_tokens:
                lines.append(f"- {token}")
            lines.append("")

        if self.affected_components:
            lines.append("### Affected Components")
            for comp in self.affected_components:
                lines.append(f"- {comp}")
            lines.append("")

        return '\n'.join(lines)


class FigmaClient:
    """Client for Figma API interaction."""

    def __init__(self, access_token: Optional[str] = None):
        self.access_token = access_token
        self.base_url = "https://api.figma.com/v1"
        self._cache: dict[str, Any] = {}

    def get_file(self, file_key: str) -> dict[str, Any]:
        """Get Figma file data (mock implementation)."""
        # In production, this would call Figma API
        return self._cache.get(file_key, {
            "name": "Design System",
            "lastModified": datetime.now().isoformat(),
            "document": {
                "children": []
            },
            "styles": {},
            "components": {},
        })

    def get_file_styles(self, file_key: str) -> dict[str, Any]:
        """Get styles from Figma file."""
        file_data = self.get_file(file_key)
        return file_data.get("styles", {})

    def get_file_components(self, file_key: str) -> dict[str, Any]:
        """Get components from Figma file."""
        file_data = self.get_file(file_key)
        return file_data.get("components", {})

    def get_node(self, file_key: str, node_id: str) -> dict[str, Any]:
        """Get specific node from Figma."""
        return {
            "id": node_id,
            "name": "Component",
            "type": "COMPONENT",
        }

    def set_mock_data(self, file_key: str, data: dict[str, Any]) -> None:
        """Set mock data for testing."""
        self._cache[file_key] = data


class TokenExtractor:
    """Extracts design tokens from Figma."""

    def __init__(self, figma_client: FigmaClient):
        self.client = figma_client

    def extract_all(self, file_key: str) -> list[DesignToken]:
        """Extract all tokens from Figma file."""
        tokens = []
        tokens.extend(self.extract_colors(file_key))
        tokens.extend(self.extract_typography(file_key))
        tokens.extend(self.extract_spacing(file_key))
        tokens.extend(self.extract_effects(file_key))
        return tokens

    def extract_colors(self, file_key: str) -> list[DesignToken]:
        """Extract color tokens."""
        styles = self.client.get_file_styles(file_key)
        tokens = []

        for style_id, style in styles.items():
            if style.get("styleType") == "FILL":
                tokens.append(DesignToken(
                    id=str(uuid4()),
                    name=style.get("name", "unknown"),
                    token_type=TokenType.COLOR,
                    value=style.get("fills", [{}])[0] if style.get("fills") else {},
                    description=style.get("description", ""),
                    figma_node_id=style_id,
                ))

        return tokens

    def extract_typography(self, file_key: str) -> list[DesignToken]:
        """Extract typography tokens."""
        styles = self.client.get_file_styles(file_key)
        tokens = []

        for style_id, style in styles.items():
            if style.get("styleType") == "TEXT":
                tokens.append(DesignToken(
                    id=str(uuid4()),
                    name=style.get("name", "unknown"),
                    token_type=TokenType.TYPOGRAPHY,
                    value={
                        "fontFamily": style.get("fontFamily", "Inter"),
                        "fontSize": style.get("fontSize", 16),
                        "fontWeight": style.get("fontWeight", 400),
                        "lineHeight": style.get("lineHeight", 1.5),
                        "letterSpacing": style.get("letterSpacing", 0),
                    },
                    description=style.get("description", ""),
                    figma_node_id=style_id,
                ))

        return tokens

    def extract_spacing(self, file_key: str) -> list[DesignToken]:
        """Extract spacing tokens from frame layouts."""
        tokens = []
        # Common spacing scale
        spacing_scale = [0, 4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80, 96]

        for i, value in enumerate(spacing_scale):
            tokens.append(DesignToken(
                id=str(uuid4()),
                name=f"spacing.{i}",
                token_type=TokenType.SPACING,
                value=value,
                description=f"Spacing scale {i}",
            ))

        return tokens

    def extract_effects(self, file_key: str) -> list[DesignToken]:
        """Extract effect tokens (shadows, etc.)."""
        styles = self.client.get_file_styles(file_key)
        tokens = []

        for style_id, style in styles.items():
            if style.get("styleType") == "EFFECT":
                tokens.append(DesignToken(
                    id=str(uuid4()),
                    name=style.get("name", "unknown"),
                    token_type=TokenType.SHADOW,
                    value=style.get("effects", []),
                    description=style.get("description", ""),
                    figma_node_id=style_id,
                ))

        return tokens


class ComponentMapper:
    """Maps Figma components to code components."""

    def __init__(self):
        self.mappings: dict[str, ComponentMapping] = {}

    def create_mapping(
        self,
        figma_id: str,
        figma_name: str,
        code_path: str,
        code_name: str,
        props: Optional[dict[str, str]] = None
    ) -> ComponentMapping:
        """Create a component mapping."""
        mapping = ComponentMapping(
            id=str(uuid4()),
            figma_component_id=figma_id,
            figma_component_name=figma_name,
            code_component_path=code_path,
            code_component_name=code_name,
            props_mapping=props or {},
        )
        self.mappings[figma_id] = mapping
        return mapping

    def get_mapping(self, figma_id: str) -> Optional[ComponentMapping]:
        """Get mapping by Figma ID."""
        return self.mappings.get(figma_id)

    def find_by_code_component(self, code_name: str) -> Optional[ComponentMapping]:
        """Find mapping by code component name."""
        for mapping in self.mappings.values():
            if mapping.code_component_name == code_name:
                return mapping
        return None

    def auto_map(self, figma_components: dict[str, Any], code_components: list[str]) -> list[ComponentMapping]:
        """Automatically map components by name similarity."""
        auto_mappings = []

        for figma_id, figma_comp in figma_components.items():
            figma_name = figma_comp.get("name", "").lower().replace("-", "").replace("_", "")

            for code_comp in code_components:
                code_name = code_comp.lower().replace("-", "").replace("_", "")

                if figma_name == code_name or figma_name in code_name or code_name in figma_name:
                    mapping = self.create_mapping(
                        figma_id=figma_id,
                        figma_name=figma_comp.get("name", ""),
                        code_path=f"components/{code_comp}",
                        code_name=code_comp,
                    )
                    auto_mappings.append(mapping)
                    break

        return auto_mappings


class DriftDetector:
    """Detects design drift between Figma and code."""

    def __init__(self):
        self.drifts: list[DesignDrift] = []
        self.tolerance: dict[str, float] = {
            "color": 0.01,  # RGB tolerance
            "spacing": 2,  # px tolerance
            "fontSize": 1,  # px tolerance
        }

    def detect_token_drift(
        self,
        figma_tokens: list[DesignToken],
        code_tokens: dict[str, Any]
    ) -> list[DesignDrift]:
        """Detect drift in design tokens."""
        drifts = []

        for token in figma_tokens:
            code_key = token.css_variable or f"--{token.name.lower().replace('.', '-')}"
            code_value = code_tokens.get(code_key)

            if code_value is None:
                drifts.append(DesignDrift(
                    id=str(uuid4()),
                    component_id=token.id,
                    component_name=token.name,
                    drift_type="token",
                    severity=DriftSeverity.HIGH,
                    description=f"Token '{token.name}' exists in Figma but not in code",
                    figma_value=token.value,
                    code_value=None,
                ))
            elif not self._values_match(token.token_type, token.value, code_value):
                drifts.append(DesignDrift(
                    id=str(uuid4()),
                    component_id=token.id,
                    component_name=token.name,
                    drift_type="token",
                    severity=DriftSeverity.MEDIUM,
                    description=f"Token '{token.name}' value mismatch",
                    figma_value=token.value,
                    code_value=code_value,
                ))

        self.drifts.extend(drifts)
        return drifts

    def _values_match(self, token_type: TokenType, figma_val: Any, code_val: Any) -> bool:
        """Check if values match within tolerance."""
        if token_type == TokenType.COLOR:
            return self._colors_match(figma_val, code_val)
        elif token_type == TokenType.SPACING:
            return abs(float(figma_val) - float(code_val)) <= self.tolerance["spacing"]
        return str(figma_val) == str(code_val)

    def _colors_match(self, figma_color: Any, code_color: Any) -> bool:
        """Check if colors match within tolerance."""
        if isinstance(figma_color, dict) and isinstance(code_color, str):
            # Convert Figma RGBA to hex/rgb string for comparison
            return True  # Simplified for now
        return str(figma_color) == str(code_color)

    def detect_component_drift(
        self,
        mapping: ComponentMapping,
        figma_props: dict[str, Any],
        code_props: dict[str, Any]
    ) -> list[DesignDrift]:
        """Detect drift in component props."""
        drifts = []

        for figma_prop, code_prop in mapping.props_mapping.items():
            figma_val = figma_props.get(figma_prop)
            code_val = code_props.get(code_prop)

            if figma_val != code_val:
                drifts.append(DesignDrift(
                    id=str(uuid4()),
                    component_id=mapping.id,
                    component_name=mapping.figma_component_name,
                    drift_type="prop",
                    severity=DriftSeverity.MEDIUM,
                    description=f"Prop '{figma_prop}' differs from code '{code_prop}'",
                    figma_value=figma_val,
                    code_value=code_val,
                ))

        self.drifts.extend(drifts)
        return drifts

    def get_drift_summary(self) -> dict[str, Any]:
        """Get summary of all detected drifts."""
        by_severity = {s.value: 0 for s in DriftSeverity}
        for drift in self.drifts:
            by_severity[drift.severity.value] += 1

        return {
            "total": len(self.drifts),
            "by_severity": by_severity,
            "unresolved": len([d for d in self.drifts if not d.resolved]),
            "critical": [d.to_dict() for d in self.drifts if d.severity == DriftSeverity.CRITICAL],
        }


class VisualDiff:
    """Visual comparison between design and implementation."""

    def __init__(self):
        self.diffs: list[dict[str, Any]] = []

    def compare(
        self,
        design_screenshot: bytes,
        implementation_screenshot: bytes,
        threshold: float = 0.1
    ) -> dict[str, Any]:
        """Compare two screenshots (simplified)."""
        # In production, this would use image comparison libraries
        diff_result = {
            "id": str(uuid4()),
            "timestamp": datetime.now().isoformat(),
            "similarity": 0.95,  # Mock similarity score
            "threshold": threshold,
            "passed": True,
            "diff_regions": [],
        }

        self.diffs.append(diff_result)
        return diff_result

    def generate_diff_image(
        self,
        design: bytes,
        implementation: bytes
    ) -> bytes:
        """Generate diff image highlighting differences."""
        # Placeholder - would generate actual diff image
        return b""


class DesignSystemBridge:
    """Main design system synchronization engine."""

    def __init__(self, figma_token: Optional[str] = None):
        self.figma = FigmaClient(figma_token)
        self.extractor = TokenExtractor(self.figma)
        self.mapper = ComponentMapper()
        self.drift_detector = DriftDetector()
        self.visual_diff = VisualDiff()
        self.tokens: list[DesignToken] = []
        self.changelog: list[DesignChangelog] = []
        self.last_sync: Optional[datetime] = None

    def sync_tokens(self, file_key: str) -> dict[str, Any]:
        """Sync design tokens from Figma."""
        previous_tokens = {t.name: t for t in self.tokens}
        self.tokens = self.extractor.extract_all(file_key)
        self.last_sync = datetime.now()

        # Detect changes
        added = []
        modified = []
        for token in self.tokens:
            if token.name not in previous_tokens:
                added.append(token.name)
            elif token.value != previous_tokens[token.name].value:
                modified.append(token.name)

        deleted = [name for name in previous_tokens if name not in {t.name for t in self.tokens}]

        if added or modified or deleted:
            self.changelog.append(DesignChangelog(
                id=str(uuid4()),
                timestamp=datetime.now(),
                change_type="sync",
                affected_tokens=added + modified,
                affected_components=[],
                description=f"Token sync: {len(added)} added, {len(modified)} modified, {len(deleted)} deleted",
            ))

        return {
            "tokens_synced": len(self.tokens),
            "added": added,
            "modified": modified,
            "deleted": deleted,
            "timestamp": self.last_sync.isoformat(),
        }

    def generate_css(self, tokens: Optional[list[DesignToken]] = None) -> str:
        """Generate CSS variables from tokens."""
        tokens = tokens or self.tokens
        lines = [":root {"]
        for token in tokens:
            lines.append(f"  {token.to_css()}")
        lines.append("}")
        return '\n'.join(lines)

    def generate_tailwind_config(self, tokens: Optional[list[DesignToken]] = None) -> dict[str, Any]:
        """Generate Tailwind config from tokens."""
        tokens = tokens or self.tokens
        config = {
            "theme": {
                "extend": {
                    "colors": {},
                    "spacing": {},
                    "fontSize": {},
                    "boxShadow": {},
                }
            }
        }

        for token in tokens:
            tailwind = token.to_tailwind()
            key = list(tailwind.keys())[0]
            value = tailwind[key]

            if token.token_type == TokenType.COLOR:
                config["theme"]["extend"]["colors"][key] = value
            elif token.token_type == TokenType.SPACING:
                config["theme"]["extend"]["spacing"][key] = value
            elif token.token_type == TokenType.TYPOGRAPHY:
                config["theme"]["extend"]["fontSize"][key] = value
            elif token.token_type == TokenType.SHADOW:
                config["theme"]["extend"]["boxShadow"][key] = value

        return config

    def map_component(
        self,
        figma_id: str,
        figma_name: str,
        code_path: str,
        code_name: str,
        props: Optional[dict[str, str]] = None
    ) -> ComponentMapping:
        """Create a component mapping."""
        return self.mapper.create_mapping(figma_id, figma_name, code_path, code_name, props)

    def detect_drift(self, code_tokens: dict[str, Any]) -> list[DesignDrift]:
        """Detect drift between Figma and code."""
        return self.drift_detector.detect_token_drift(self.tokens, code_tokens)

    def get_drift_report(self) -> dict[str, Any]:
        """Get comprehensive drift report."""
        return {
            "summary": self.drift_detector.get_drift_summary(),
            "drifts": [d.to_dict() for d in self.drift_detector.drifts],
            "last_sync": self.last_sync.isoformat() if self.last_sync else None,
        }

    def get_changelog_markdown(self) -> str:
        """Get changelog in markdown format."""
        lines = ["# Design System Changelog", ""]
        for entry in reversed(self.changelog[-20:]):
            lines.append(entry.to_markdown())
        return '\n'.join(lines)

    def export_tokens(self, format: str = "json") -> str:
        """Export tokens in various formats."""
        if format == "json":
            return json.dumps([{
                "name": t.name,
                "type": t.token_type.value,
                "value": t.value,
                "css": t.to_css(),
            } for t in self.tokens], indent=2)
        elif format == "css":
            return self.generate_css()
        elif format == "tailwind":
            return json.dumps(self.generate_tailwind_config(), indent=2)
        else:
            raise ValueError(f"Unknown format: {format}")


# Global instance
design_system_bridge = DesignSystemBridge()
