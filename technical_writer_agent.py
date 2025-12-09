"""
Docu v2 - Technical Writer Specialist Agent

API documentation, architecture diagrams, user guides,
and technical documentation expertise.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Union
from enum import Enum
from datetime import datetime
import re
import json


class DocType(Enum):
    """Types of documentation."""
    API_REFERENCE = "api_reference"
    ARCHITECTURE = "architecture"
    USER_GUIDE = "user_guide"
    TUTORIAL = "tutorial"
    RUNBOOK = "runbook"
    ADR = "adr"  # Architecture Decision Record
    README = "readme"
    CHANGELOG = "changelog"
    FAQ = "faq"
    GLOSSARY = "glossary"


class DiagramType(Enum):
    """Types of diagrams."""
    SEQUENCE = "sequence"
    CLASS = "class"
    FLOWCHART = "flowchart"
    ERD = "erd"
    COMPONENT = "component"
    DEPLOYMENT = "deployment"
    STATE = "state"
    ACTIVITY = "activity"
    C4_CONTEXT = "c4_context"
    C4_CONTAINER = "c4_container"
    C4_COMPONENT = "c4_component"


class AudienceLevel(Enum):
    """Target audience expertise level."""
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


@dataclass
class APIEndpoint:
    """API endpoint documentation."""
    path: str
    method: str
    summary: str
    description: str
    parameters: List[Dict[str, Any]] = field(default_factory=list)
    request_body: Optional[Dict[str, Any]] = None
    responses: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    security: List[str] = field(default_factory=list)
    examples: List[Dict[str, Any]] = field(default_factory=list)
    deprecated: bool = False


@dataclass
class CodeExample:
    """Code example with explanation."""
    language: str
    code: str
    title: str
    description: str
    output: Optional[str] = None
    notes: List[str] = field(default_factory=list)


@dataclass
class Section:
    """Documentation section."""
    id: str
    title: str
    content: str
    subsections: List['Section'] = field(default_factory=list)
    examples: List[CodeExample] = field(default_factory=list)
    order: int = 0


@dataclass
class Document:
    """Technical document."""
    id: str
    title: str
    doc_type: DocType
    version: str
    created_at: datetime
    updated_at: datetime
    author: str
    audience: AudienceLevel
    sections: List[Section] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    related_docs: List[str] = field(default_factory=list)

    def to_markdown(self) -> str:
        """Convert document to markdown."""
        md = f"# {self.title}\n\n"
        md += f"*Version: {self.version} | Last updated: {self.updated_at.strftime('%Y-%m-%d')}*\n\n"

        for section in sorted(self.sections, key=lambda s: s.order):
            md += self._section_to_markdown(section, level=2)

        return md

    def _section_to_markdown(self, section: Section, level: int) -> str:
        """Convert section to markdown."""
        heading = "#" * level
        md = f"{heading} {section.title}\n\n"
        md += f"{section.content}\n\n"

        for example in section.examples:
            md += f"**{example.title}**\n\n"
            md += f"```{example.language}\n{example.code}\n```\n\n"
            if example.output:
                md += f"Output:\n```\n{example.output}\n```\n\n"

        for subsection in section.subsections:
            md += self._section_to_markdown(subsection, level + 1)

        return md


@dataclass
class ArchitectureDecisionRecord:
    """Architecture Decision Record (ADR)."""
    id: str
    title: str
    date: datetime
    status: str  # proposed, accepted, deprecated, superseded
    context: str
    decision: str
    consequences: List[str]
    alternatives_considered: List[Dict[str, str]] = field(default_factory=list)
    related_adrs: List[str] = field(default_factory=list)

    def to_markdown(self) -> str:
        """Convert ADR to markdown."""
        md = f"# ADR-{self.id}: {self.title}\n\n"
        md += f"**Date:** {self.date.strftime('%Y-%m-%d')}\n\n"
        md += f"**Status:** {self.status}\n\n"

        md += "## Context\n\n"
        md += f"{self.context}\n\n"

        md += "## Decision\n\n"
        md += f"{self.decision}\n\n"

        md += "## Consequences\n\n"
        for consequence in self.consequences:
            md += f"- {consequence}\n"
        md += "\n"

        if self.alternatives_considered:
            md += "## Alternatives Considered\n\n"
            for alt in self.alternatives_considered:
                md += f"### {alt.get('name', 'Alternative')}\n\n"
                md += f"{alt.get('description', '')}\n\n"
                md += f"**Pros:** {alt.get('pros', 'N/A')}\n\n"
                md += f"**Cons:** {alt.get('cons', 'N/A')}\n\n"

        return md


class APIDocumentationGenerator:
    """Generate API documentation."""

    def __init__(self):
        self.endpoints: List[APIEndpoint] = []
        self.base_url: str = ""
        self.version: str = "1.0.0"

    def add_endpoint(self, endpoint: APIEndpoint) -> None:
        """Add an API endpoint."""
        self.endpoints.append(endpoint)

    def parse_openapi_spec(self, spec: Dict[str, Any]) -> None:
        """Parse OpenAPI specification."""
        self.base_url = spec.get("servers", [{}])[0].get("url", "")
        self.version = spec.get("info", {}).get("version", "1.0.0")

        paths = spec.get("paths", {})
        for path, methods in paths.items():
            for method, details in methods.items():
                if method in ["get", "post", "put", "patch", "delete"]:
                    endpoint = APIEndpoint(
                        path=path,
                        method=method.upper(),
                        summary=details.get("summary", ""),
                        description=details.get("description", ""),
                        parameters=details.get("parameters", []),
                        request_body=details.get("requestBody"),
                        responses=details.get("responses", {}),
                        tags=details.get("tags", []),
                        security=details.get("security", []),
                        deprecated=details.get("deprecated", False)
                    )
                    self.endpoints.append(endpoint)

    def generate_markdown(self) -> str:
        """Generate markdown API documentation."""
        md = "# API Reference\n\n"
        md += f"**Base URL:** `{self.base_url}`\n\n"
        md += f"**Version:** {self.version}\n\n"
        md += "---\n\n"

        # Group by tags
        tags: Dict[str, List[APIEndpoint]] = {}
        for endpoint in self.endpoints:
            tag = endpoint.tags[0] if endpoint.tags else "Other"
            if tag not in tags:
                tags[tag] = []
            tags[tag].append(endpoint)

        for tag, endpoints in tags.items():
            md += f"## {tag}\n\n"
            for endpoint in endpoints:
                md += self._endpoint_to_markdown(endpoint)
            md += "---\n\n"

        return md

    def _endpoint_to_markdown(self, endpoint: APIEndpoint) -> str:
        """Convert endpoint to markdown."""
        badge = "⚠️ DEPRECATED " if endpoint.deprecated else ""
        md = f"### {badge}{endpoint.method} `{endpoint.path}`\n\n"
        md += f"{endpoint.summary}\n\n"

        if endpoint.description:
            md += f"{endpoint.description}\n\n"

        # Parameters
        if endpoint.parameters:
            md += "**Parameters:**\n\n"
            md += "| Name | In | Type | Required | Description |\n"
            md += "|------|-----|------|----------|-------------|\n"
            for param in endpoint.parameters:
                required = "✓" if param.get("required", False) else ""
                md += f"| `{param.get('name', '')}` | {param.get('in', '')} | {param.get('schema', {}).get('type', '')} | {required} | {param.get('description', '')} |\n"
            md += "\n"

        # Request body
        if endpoint.request_body:
            md += "**Request Body:**\n\n"
            content = endpoint.request_body.get("content", {})
            for content_type, schema in content.items():
                md += f"Content-Type: `{content_type}`\n\n"
                md += "```json\n"
                md += json.dumps(schema.get("schema", {}), indent=2)
                md += "\n```\n\n"

        # Responses
        if endpoint.responses:
            md += "**Responses:**\n\n"
            for status_code, response in endpoint.responses.items():
                md += f"- **{status_code}**: {response.get('description', '')}\n"
            md += "\n"

        # Examples
        if endpoint.examples:
            md += "**Examples:**\n\n"
            for example in endpoint.examples:
                md += f"*{example.get('title', 'Example')}*\n\n"
                md += "```bash\n"
                md += example.get("curl", "")
                md += "\n```\n\n"

        return md

    def generate_curl_examples(self) -> List[Dict[str, str]]:
        """Generate cURL examples for all endpoints."""
        examples = []
        for endpoint in self.endpoints:
            curl = f"curl -X {endpoint.method} '{self.base_url}{endpoint.path}'"

            if endpoint.security:
                curl += " \\\n  -H 'Authorization: Bearer $TOKEN'"

            if endpoint.request_body:
                curl += " \\\n  -H 'Content-Type: application/json'"
                curl += " \\\n  -d '{}'"

            examples.append({
                "endpoint": f"{endpoint.method} {endpoint.path}",
                "curl": curl
            })

        return examples


class DiagramGenerator:
    """Generate architecture diagrams in various formats."""

    def __init__(self):
        self.diagrams: Dict[str, str] = {}

    def generate_mermaid(
        self,
        diagram_type: DiagramType,
        elements: List[Dict[str, Any]],
        title: Optional[str] = None
    ) -> str:
        """Generate Mermaid diagram code."""
        if diagram_type == DiagramType.SEQUENCE:
            return self._generate_sequence_diagram(elements, title)
        elif diagram_type == DiagramType.FLOWCHART:
            return self._generate_flowchart(elements, title)
        elif diagram_type == DiagramType.CLASS:
            return self._generate_class_diagram(elements, title)
        elif diagram_type == DiagramType.ERD:
            return self._generate_erd(elements, title)
        elif diagram_type == DiagramType.C4_CONTEXT:
            return self._generate_c4_context(elements, title)
        elif diagram_type == DiagramType.STATE:
            return self._generate_state_diagram(elements, title)
        else:
            return f"graph TD\n  A[Unsupported diagram type: {diagram_type.value}]"

    def _generate_sequence_diagram(
        self,
        elements: List[Dict[str, Any]],
        title: Optional[str]
    ) -> str:
        """Generate sequence diagram."""
        lines = ["sequenceDiagram"]

        if title:
            lines.append(f"    title {title}")

        # Add participants
        participants = set()
        for element in elements:
            participants.add(element.get("from", ""))
            participants.add(element.get("to", ""))

        for participant in sorted(participants):
            if participant:
                lines.append(f"    participant {participant}")

        # Add interactions
        for element in elements:
            from_actor = element.get("from", "A")
            to_actor = element.get("to", "B")
            message = element.get("message", "")
            arrow_type = element.get("type", "->")

            arrow_map = {
                "sync": "->>",
                "async": "-))",
                "response": "-->>",
                "note": "Note"
            }
            arrow = arrow_map.get(arrow_type, "->>")

            if arrow_type == "note":
                position = element.get("position", "right of")
                lines.append(f"    Note {position} {from_actor}: {message}")
            else:
                lines.append(f"    {from_actor}{arrow}{to_actor}: {message}")

        return "\n".join(lines)

    def _generate_flowchart(
        self,
        elements: List[Dict[str, Any]],
        title: Optional[str]
    ) -> str:
        """Generate flowchart."""
        lines = ["flowchart TD"]

        if title:
            lines.append(f"    subgraph {title}")

        for element in elements:
            node_id = element.get("id", "node")
            label = element.get("label", "")
            shape = element.get("shape", "rectangle")

            shape_map = {
                "rectangle": f"[{label}]",
                "rounded": f"({label})",
                "diamond": f"{{{label}}}",
                "circle": f"(({label}))",
                "stadium": f"([{label}])",
                "hexagon": f"{{{{{label}}}}}"
            }
            node_shape = shape_map.get(shape, f"[{label}]")

            lines.append(f"    {node_id}{node_shape}")

        # Add connections
        for element in elements:
            connections = element.get("connections", [])
            node_id = element.get("id", "node")
            for conn in connections:
                target = conn.get("to", "")
                label = conn.get("label", "")
                if label:
                    lines.append(f"    {node_id} -->|{label}| {target}")
                else:
                    lines.append(f"    {node_id} --> {target}")

        if title:
            lines.append("    end")

        return "\n".join(lines)

    def _generate_class_diagram(
        self,
        elements: List[Dict[str, Any]],
        title: Optional[str]
    ) -> str:
        """Generate class diagram."""
        lines = ["classDiagram"]

        for element in elements:
            class_name = element.get("name", "Class")

            # Add class with attributes and methods
            attributes = element.get("attributes", [])
            methods = element.get("methods", [])

            lines.append(f"    class {class_name} {{")
            for attr in attributes:
                visibility = attr.get("visibility", "+")
                name = attr.get("name", "attribute")
                attr_type = attr.get("type", "string")
                lines.append(f"        {visibility}{attr_type} {name}")
            for method in methods:
                visibility = method.get("visibility", "+")
                name = method.get("name", "method")
                return_type = method.get("return_type", "void")
                params = method.get("params", "")
                lines.append(f"        {visibility}{name}({params}) {return_type}")
            lines.append("    }")

            # Add relationships
            relationships = element.get("relationships", [])
            for rel in relationships:
                target = rel.get("target", "")
                rel_type = rel.get("type", "association")
                label = rel.get("label", "")

                rel_map = {
                    "inheritance": "<|--",
                    "composition": "*--",
                    "aggregation": "o--",
                    "association": "-->",
                    "dependency": "..>",
                    "realization": "<|.."
                }
                arrow = rel_map.get(rel_type, "-->")

                if label:
                    lines.append(f"    {class_name} {arrow} {target} : {label}")
                else:
                    lines.append(f"    {class_name} {arrow} {target}")

        return "\n".join(lines)

    def _generate_erd(
        self,
        elements: List[Dict[str, Any]],
        title: Optional[str]
    ) -> str:
        """Generate entity-relationship diagram."""
        lines = ["erDiagram"]

        for element in elements:
            entity_name = element.get("name", "ENTITY")
            attributes = element.get("attributes", [])

            lines.append(f"    {entity_name} {{")
            for attr in attributes:
                attr_type = attr.get("type", "string")
                attr_name = attr.get("name", "attribute")
                key = attr.get("key", "")
                key_marker = " PK" if key == "primary" else " FK" if key == "foreign" else ""
                lines.append(f"        {attr_type} {attr_name}{key_marker}")
            lines.append("    }")

            # Add relationships
            relationships = element.get("relationships", [])
            for rel in relationships:
                target = rel.get("target", "")
                cardinality = rel.get("cardinality", "||--||")
                label = rel.get("label", "relates")
                lines.append(f"    {entity_name} {cardinality} {target} : {label}")

        return "\n".join(lines)

    def _generate_c4_context(
        self,
        elements: List[Dict[str, Any]],
        title: Optional[str]
    ) -> str:
        """Generate C4 context diagram."""
        lines = ["C4Context"]

        if title:
            lines.append(f"    title {title}")

        for element in elements:
            elem_type = element.get("type", "system")
            elem_id = element.get("id", "system")
            name = element.get("name", "System")
            description = element.get("description", "")

            if elem_type == "person":
                lines.append(f'    Person({elem_id}, "{name}", "{description}")')
            elif elem_type == "system":
                lines.append(f'    System({elem_id}, "{name}", "{description}")')
            elif elem_type == "external_system":
                lines.append(f'    System_Ext({elem_id}, "{name}", "{description}")')
            elif elem_type == "container":
                lines.append(f'    Container({elem_id}, "{name}", "{description}")')

        # Add relationships
        for element in elements:
            elem_id = element.get("id", "")
            relationships = element.get("relationships", [])
            for rel in relationships:
                target = rel.get("target", "")
                label = rel.get("label", "uses")
                lines.append(f'    Rel({elem_id}, {target}, "{label}")')

        return "\n".join(lines)

    def _generate_state_diagram(
        self,
        elements: List[Dict[str, Any]],
        title: Optional[str]
    ) -> str:
        """Generate state diagram."""
        lines = ["stateDiagram-v2"]

        for element in elements:
            state_id = element.get("id", "state")
            label = element.get("label", "")
            state_type = element.get("type", "normal")

            if state_type == "start":
                lines.append(f"    [*] --> {state_id}")
            elif state_type == "end":
                lines.append(f"    {state_id} --> [*]")

            if label:
                lines.append(f"    {state_id} : {label}")

            # Add transitions
            transitions = element.get("transitions", [])
            for trans in transitions:
                target = trans.get("to", "")
                trigger = trans.get("trigger", "")
                if trigger:
                    lines.append(f"    {state_id} --> {target} : {trigger}")
                else:
                    lines.append(f"    {state_id} --> {target}")

        return "\n".join(lines)


class UserGuideGenerator:
    """Generate user guides and tutorials."""

    def __init__(self):
        self.guides: Dict[str, Document] = {}

    def create_getting_started_guide(
        self,
        product_name: str,
        features: List[str],
        prerequisites: List[str],
        installation_steps: List[str],
        first_steps: List[Dict[str, str]]
    ) -> Document:
        """Create a getting started guide."""
        doc = Document(
            id=f"getting-started-{product_name.lower().replace(' ', '-')}",
            title=f"Getting Started with {product_name}",
            doc_type=DocType.USER_GUIDE,
            version="1.0",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            author="Technical Writing Team",
            audience=AudienceLevel.BEGINNER,
            sections=[]
        )

        # Introduction
        doc.sections.append(Section(
            id="intro",
            title="Introduction",
            content=f"Welcome to {product_name}! This guide will help you get started quickly.",
            order=1
        ))

        # Prerequisites
        prereq_content = "Before you begin, make sure you have:\n\n"
        prereq_content += "\n".join(f"- {prereq}" for prereq in prerequisites)
        doc.sections.append(Section(
            id="prerequisites",
            title="Prerequisites",
            content=prereq_content,
            order=2
        ))

        # Installation
        install_content = "Follow these steps to install:\n\n"
        install_content += "\n".join(f"{i+1}. {step}" for i, step in enumerate(installation_steps))
        doc.sections.append(Section(
            id="installation",
            title="Installation",
            content=install_content,
            order=3
        ))

        # First steps
        steps_section = Section(
            id="first-steps",
            title="Your First Steps",
            content="Let's walk through the basic usage:",
            subsections=[],
            order=4
        )

        for i, step in enumerate(first_steps):
            steps_section.subsections.append(Section(
                id=f"step-{i+1}",
                title=step.get("title", f"Step {i+1}"),
                content=step.get("content", ""),
                examples=[CodeExample(
                    language=step.get("language", "bash"),
                    code=step.get("code", ""),
                    title="Example",
                    description=""
                )] if step.get("code") else [],
                order=i+1
            ))

        doc.sections.append(steps_section)

        # Features overview
        features_content = "Key features include:\n\n"
        features_content += "\n".join(f"- **{feature}**" for feature in features)
        doc.sections.append(Section(
            id="features",
            title="Key Features",
            content=features_content,
            order=5
        ))

        self.guides[doc.id] = doc
        return doc

    def create_tutorial(
        self,
        title: str,
        objective: str,
        steps: List[Dict[str, Any]],
        audience: AudienceLevel = AudienceLevel.INTERMEDIATE
    ) -> Document:
        """Create a tutorial document."""
        doc = Document(
            id=f"tutorial-{title.lower().replace(' ', '-')}",
            title=title,
            doc_type=DocType.TUTORIAL,
            version="1.0",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            author="Technical Writing Team",
            audience=audience,
            sections=[]
        )

        # Objective
        doc.sections.append(Section(
            id="objective",
            title="What You'll Learn",
            content=objective,
            order=1
        ))

        # Tutorial steps
        for i, step in enumerate(steps):
            step_section = Section(
                id=f"step-{i+1}",
                title=f"Step {i+1}: {step.get('title', '')}",
                content=step.get("content", ""),
                order=i+2
            )

            if step.get("code"):
                step_section.examples.append(CodeExample(
                    language=step.get("language", "python"),
                    code=step["code"],
                    title="Code",
                    description=step.get("code_description", ""),
                    output=step.get("output")
                ))

            if step.get("notes"):
                for note in step["notes"]:
                    step_section.content += f"\n\n> **Note:** {note}"

            doc.sections.append(step_section)

        # Summary
        doc.sections.append(Section(
            id="summary",
            title="Summary",
            content="Congratulations! You've completed this tutorial.",
            order=len(steps) + 2
        ))

        self.guides[doc.id] = doc
        return doc

    def create_faq(
        self,
        product_name: str,
        questions: List[Dict[str, str]]
    ) -> Document:
        """Create FAQ document."""
        doc = Document(
            id=f"faq-{product_name.lower().replace(' ', '-')}",
            title=f"{product_name} FAQ",
            doc_type=DocType.FAQ,
            version="1.0",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            author="Technical Writing Team",
            audience=AudienceLevel.BEGINNER,
            sections=[]
        )

        for i, qa in enumerate(questions):
            doc.sections.append(Section(
                id=f"q{i+1}",
                title=qa.get("question", ""),
                content=qa.get("answer", ""),
                order=i+1
            ))

        self.guides[doc.id] = doc
        return doc


class ChangelogGenerator:
    """Generate and manage changelogs."""

    def __init__(self):
        self.releases: List[Dict[str, Any]] = []

    def add_release(
        self,
        version: str,
        date: datetime,
        changes: Dict[str, List[str]]
    ) -> None:
        """Add a release to the changelog."""
        self.releases.append({
            "version": version,
            "date": date,
            "changes": changes
        })

    def generate_markdown(self) -> str:
        """Generate markdown changelog."""
        md = "# Changelog\n\n"
        md += "All notable changes to this project will be documented in this file.\n\n"
        md += "The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),\n"
        md += "and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).\n\n"

        for release in sorted(self.releases, key=lambda r: r["version"], reverse=True):
            md += f"## [{release['version']}] - {release['date'].strftime('%Y-%m-%d')}\n\n"

            for category, items in release["changes"].items():
                if items:
                    md += f"### {category}\n\n"
                    for item in items:
                        md += f"- {item}\n"
                    md += "\n"

        return md

    def generate_release_notes(self, version: str) -> str:
        """Generate release notes for specific version."""
        release = next((r for r in self.releases if r["version"] == version), None)

        if not release:
            return f"No release found for version {version}"

        md = f"# Release Notes - v{version}\n\n"
        md += f"Released on {release['date'].strftime('%B %d, %Y')}\n\n"

        # Highlight section
        if release["changes"].get("Added"):
            md += "## What's New\n\n"
            for item in release["changes"]["Added"][:3]:
                md += f"🎉 {item}\n\n"

        # All changes
        for category, items in release["changes"].items():
            if items:
                emoji_map = {
                    "Added": "✨",
                    "Changed": "🔄",
                    "Fixed": "🐛",
                    "Deprecated": "⚠️",
                    "Removed": "🗑️",
                    "Security": "🔒"
                }
                emoji = emoji_map.get(category, "•")
                md += f"## {category}\n\n"
                for item in items:
                    md += f"{emoji} {item}\n"
                md += "\n"

        return md


class TechnicalWriterAgent:
    """
    Docu v2 - Technical Writer Specialist Agent

    Provides API documentation, architecture diagrams,
    user guides, and technical documentation capabilities.
    """

    def __init__(self):
        self.api_generator = APIDocumentationGenerator()
        self.diagram_generator = DiagramGenerator()
        self.guide_generator = UserGuideGenerator()
        self.changelog_generator = ChangelogGenerator()
        self.adrs: Dict[str, ArchitectureDecisionRecord] = {}

    async def analyze_documentation_request(
        self,
        request: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze and respond to documentation request."""
        request_lower = request.lower()

        if any(word in request_lower for word in ["api", "endpoint", "swagger", "openapi"]):
            return await self._handle_api_docs_request(request, context)
        elif any(word in request_lower for word in ["diagram", "architecture", "visual"]):
            return await self._handle_diagram_request(request, context)
        elif any(word in request_lower for word in ["guide", "tutorial", "how to", "getting started"]):
            return await self._handle_guide_request(request, context)
        elif any(word in request_lower for word in ["adr", "decision", "architecture decision"]):
            return await self._handle_adr_request(request, context)
        elif any(word in request_lower for word in ["changelog", "release notes", "version"]):
            return await self._handle_changelog_request(request, context)
        else:
            return await self._provide_documentation_guidance(request, context)

    async def _handle_api_docs_request(
        self,
        request: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle API documentation requests."""
        openapi_spec = context.get("openapi_spec")

        if openapi_spec:
            self.api_generator.parse_openapi_spec(openapi_spec)

        return {
            "type": "api_documentation",
            "markdown": self.api_generator.generate_markdown(),
            "curl_examples": self.api_generator.generate_curl_examples(),
            "endpoint_count": len(self.api_generator.endpoints)
        }

    async def _handle_diagram_request(
        self,
        request: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle diagram generation requests."""
        diagram_type = context.get("diagram_type", DiagramType.FLOWCHART)
        elements = context.get("elements", [])
        title = context.get("title")

        if isinstance(diagram_type, str):
            diagram_type = DiagramType(diagram_type)

        mermaid_code = self.diagram_generator.generate_mermaid(
            diagram_type, elements, title
        )

        return {
            "type": "diagram",
            "diagram_type": diagram_type.value,
            "mermaid_code": mermaid_code,
            "usage": f"```mermaid\n{mermaid_code}\n```"
        }

    async def _handle_guide_request(
        self,
        request: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle user guide requests."""
        guide_type = context.get("guide_type", "getting_started")

        if guide_type == "getting_started":
            doc = self.guide_generator.create_getting_started_guide(
                product_name=context.get("product_name", "Product"),
                features=context.get("features", []),
                prerequisites=context.get("prerequisites", []),
                installation_steps=context.get("installation_steps", []),
                first_steps=context.get("first_steps", [])
            )
        elif guide_type == "tutorial":
            doc = self.guide_generator.create_tutorial(
                title=context.get("title", "Tutorial"),
                objective=context.get("objective", ""),
                steps=context.get("steps", [])
            )
        elif guide_type == "faq":
            doc = self.guide_generator.create_faq(
                product_name=context.get("product_name", "Product"),
                questions=context.get("questions", [])
            )
        else:
            return {"error": f"Unknown guide type: {guide_type}"}

        return {
            "type": "user_guide",
            "guide_type": guide_type,
            "document_id": doc.id,
            "markdown": doc.to_markdown()
        }

    async def _handle_adr_request(
        self,
        request: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle ADR requests."""
        adr = ArchitectureDecisionRecord(
            id=context.get("id", f"{len(self.adrs) + 1:03d}"),
            title=context.get("title", "Architecture Decision"),
            date=datetime.now(),
            status=context.get("status", "proposed"),
            context=context.get("context", ""),
            decision=context.get("decision", ""),
            consequences=context.get("consequences", []),
            alternatives_considered=context.get("alternatives", [])
        )

        self.adrs[adr.id] = adr

        return {
            "type": "adr",
            "adr_id": adr.id,
            "markdown": adr.to_markdown()
        }

    async def _handle_changelog_request(
        self,
        request: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle changelog requests."""
        version = context.get("version")

        if version and "changes" in context:
            self.changelog_generator.add_release(
                version=version,
                date=datetime.now(),
                changes=context["changes"]
            )

        if version:
            return {
                "type": "release_notes",
                "version": version,
                "markdown": self.changelog_generator.generate_release_notes(version)
            }

        return {
            "type": "changelog",
            "markdown": self.changelog_generator.generate_markdown()
        }

    async def _provide_documentation_guidance(
        self,
        request: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Provide general documentation guidance."""
        return {
            "type": "documentation_guidance",
            "capabilities": [
                "API reference documentation (OpenAPI/Swagger)",
                "Architecture diagrams (Mermaid)",
                "User guides and tutorials",
                "Getting started guides",
                "Architecture Decision Records (ADRs)",
                "Changelogs and release notes",
                "FAQ documents"
            ],
            "diagram_types": [dt.value for dt in DiagramType],
            "best_practices": [
                "Write for your audience's expertise level",
                "Use clear, concise language",
                "Include code examples",
                "Keep documentation up-to-date with code",
                "Use diagrams to explain complex concepts",
                "Document decisions, not just outcomes"
            ]
        }

    def generate_readme(
        self,
        project_name: str,
        description: str,
        features: List[str],
        installation: str,
        usage: str,
        contributing: Optional[str] = None,
        license_type: str = "MIT"
    ) -> str:
        """Generate a README file."""
        md = f"# {project_name}\n\n"
        md += f"{description}\n\n"

        # Badges placeholder
        md += "![Build Status](https://img.shields.io/badge/build-passing-brightgreen)\n"
        md += f"![License](https://img.shields.io/badge/license-{license_type}-blue)\n\n"

        # Features
        md += "## Features\n\n"
        for feature in features:
            md += f"- {feature}\n"
        md += "\n"

        # Installation
        md += "## Installation\n\n"
        md += f"```bash\n{installation}\n```\n\n"

        # Usage
        md += "## Usage\n\n"
        md += f"{usage}\n\n"

        # Contributing
        if contributing:
            md += "## Contributing\n\n"
            md += f"{contributing}\n\n"

        # License
        md += "## License\n\n"
        md += f"This project is licensed under the {license_type} License.\n"

        return md
