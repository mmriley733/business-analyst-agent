"""
Template Gallery
Owner: Dev (Coder Agent)

Template discovery, import/export, and management.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
import logging

from .models import (
    WorkflowTemplate,
    TemplateCategory,
    TemplateStep,
    TemplateParameter,
)

logger = logging.getLogger(__name__)


class TemplateGallery:
    """
    Template gallery for discovering and managing templates.

    Features:
    - Template storage and retrieval
    - Search and filtering
    - Import/export
    - Rating and downloads tracking
    """

    def __init__(self, templates_dir: str = "templates"):
        self.templates_dir = Path(templates_dir)
        self.templates_dir.mkdir(parents=True, exist_ok=True)
        self._templates: Dict[str, WorkflowTemplate] = {}
        self._load_builtin_templates()

    def _load_builtin_templates(self):
        """Load built-in starter templates."""
        builtins = [
            WorkflowTemplate(
                id="data-pipeline",
                name="Data Pipeline",
                description="Extract, transform, and load data from various sources",
                category=TemplateCategory.DATA_PROCESSING,
                version="1.0.0",
                author="Agent Suite Team",
                steps=[
                    TemplateStep(
                        name="extract",
                        step_type="data_extract",
                        description="Extract data from source",
                        config={"source": "${source_url}"},
                    ),
                    TemplateStep(
                        name="transform",
                        step_type="data_transform",
                        description="Transform extracted data",
                        config={"operations": "${transform_ops}"},
                        depends_on=["extract"],
                    ),
                    TemplateStep(
                        name="load",
                        step_type="data_load",
                        description="Load data to destination",
                        config={"destination": "${dest_url}"},
                        depends_on=["transform"],
                    ),
                ],
                parameters=[
                    TemplateParameter(
                        name="source_url",
                        label="Source URL",
                        param_type="string",
                        description="URL of data source",
                    ),
                    TemplateParameter(
                        name="transform_ops",
                        label="Transform Operations",
                        param_type="json",
                        description="JSON array of transform operations",
                        default=[],
                    ),
                    TemplateParameter(
                        name="dest_url",
                        label="Destination URL",
                        param_type="string",
                        description="URL of data destination",
                    ),
                ],
                tags=["etl", "data", "pipeline"],
                icon="database",
            ),
            WorkflowTemplate(
                id="code-review",
                name="Automated Code Review",
                description="Analyze code for quality, security, and best practices",
                category=TemplateCategory.ANALYSIS,
                version="1.0.0",
                author="Agent Suite Team",
                steps=[
                    TemplateStep(
                        name="lint",
                        step_type="code_lint",
                        description="Run linters on code",
                        config={"path": "${code_path}"},
                    ),
                    TemplateStep(
                        name="security_scan",
                        step_type="security_scan",
                        description="Scan for security vulnerabilities",
                        config={"path": "${code_path}"},
                        depends_on=["lint"],
                    ),
                    TemplateStep(
                        name="quality_check",
                        step_type="code_quality",
                        description="Check code quality metrics",
                        config={"path": "${code_path}"},
                        depends_on=["lint"],
                    ),
                    TemplateStep(
                        name="generate_report",
                        step_type="report_generate",
                        description="Generate review report",
                        depends_on=["security_scan", "quality_check"],
                    ),
                ],
                parameters=[
                    TemplateParameter(
                        name="code_path",
                        label="Code Path",
                        param_type="string",
                        description="Path to code directory",
                    ),
                ],
                tags=["code", "review", "security", "quality"],
                icon="code",
            ),
            WorkflowTemplate(
                id="scheduled-report",
                name="Scheduled Report",
                description="Generate and distribute reports on a schedule",
                category=TemplateCategory.REPORTING,
                version="1.0.0",
                author="Agent Suite Team",
                steps=[
                    TemplateStep(
                        name="gather_data",
                        step_type="data_query",
                        description="Query data for report",
                        config={"query": "${query}"},
                    ),
                    TemplateStep(
                        name="generate_report",
                        step_type="report_generate",
                        description="Generate report from data",
                        config={"format": "${format}"},
                        depends_on=["gather_data"],
                    ),
                    TemplateStep(
                        name="distribute",
                        step_type="notification_send",
                        description="Send report to recipients",
                        config={"recipients": "${recipients}"},
                        depends_on=["generate_report"],
                    ),
                ],
                parameters=[
                    TemplateParameter(
                        name="query",
                        label="Data Query",
                        param_type="string",
                        description="Query to gather report data",
                    ),
                    TemplateParameter(
                        name="format",
                        label="Report Format",
                        param_type="select",
                        options=["pdf", "html", "csv"],
                        default="pdf",
                    ),
                    TemplateParameter(
                        name="recipients",
                        label="Recipients",
                        param_type="string",
                        description="Comma-separated email addresses",
                    ),
                ],
                tags=["report", "scheduled", "automation"],
                icon="chart",
            ),
            WorkflowTemplate(
                id="api-integration",
                name="API Integration",
                description="Connect and sync data between APIs",
                category=TemplateCategory.INTEGRATION,
                version="1.0.0",
                author="Agent Suite Team",
                steps=[
                    TemplateStep(
                        name="fetch_source",
                        step_type="http_request",
                        description="Fetch data from source API",
                        config={
                            "url": "${source_api}",
                            "method": "GET",
                        },
                    ),
                    TemplateStep(
                        name="transform",
                        step_type="data_transform",
                        description="Transform data for target",
                        config={"mapping": "${field_mapping}"},
                        depends_on=["fetch_source"],
                    ),
                    TemplateStep(
                        name="push_target",
                        step_type="http_request",
                        description="Push data to target API",
                        config={
                            "url": "${target_api}",
                            "method": "POST",
                        },
                        depends_on=["transform"],
                    ),
                ],
                parameters=[
                    TemplateParameter(
                        name="source_api",
                        label="Source API URL",
                        param_type="string",
                    ),
                    TemplateParameter(
                        name="target_api",
                        label="Target API URL",
                        param_type="string",
                    ),
                    TemplateParameter(
                        name="field_mapping",
                        label="Field Mapping",
                        param_type="json",
                        default={},
                    ),
                ],
                tags=["api", "integration", "sync"],
                icon="link",
            ),
        ]

        for template in builtins:
            self._templates[template.id] = template

    def add_template(self, template: WorkflowTemplate):
        """Add a template to the gallery."""
        self._templates[template.id] = template
        logger.info(f"Template added: {template.name}")

    def get_template(self, template_id: str) -> Optional[WorkflowTemplate]:
        """Get a template by ID."""
        template = self._templates.get(template_id)
        if template:
            template.downloads += 1
        return template

    def list_templates(
        self,
        category: Optional[TemplateCategory] = None,
        tags: Optional[List[str]] = None,
        search: Optional[str] = None,
        is_public: bool = True,
        tenant_id: Optional[str] = None,
    ) -> List[WorkflowTemplate]:
        """
        List templates with filters.

        Args:
            category: Filter by category
            tags: Filter by tags (any match)
            search: Search in name and description
            is_public: Include public templates
            tenant_id: Include tenant's private templates

        Returns:
            List of matching templates
        """
        result = []

        for template in self._templates.values():
            # Visibility filter
            if not template.is_public and template.tenant_id != tenant_id:
                continue

            # Category filter
            if category and template.category != category:
                continue

            # Tags filter
            if tags and not any(t in template.tags for t in tags):
                continue

            # Search filter
            if search:
                search_lower = search.lower()
                if (
                    search_lower not in template.name.lower()
                    and search_lower not in template.description.lower()
                ):
                    continue

            result.append(template)

        # Sort by downloads (popularity)
        return sorted(result, key=lambda t: t.downloads, reverse=True)

    def remove_template(self, template_id: str) -> bool:
        """Remove a template from the gallery."""
        if template_id in self._templates:
            del self._templates[template_id]
            return True
        return False

    def export_template(
        self,
        template_id: str,
        format: str = "json",
    ) -> Optional[str]:
        """
        Export a template.

        Args:
            template_id: Template ID
            format: Export format (json or yaml)

        Returns:
            Exported template string
        """
        template = self._templates.get(template_id)
        if not template:
            return None

        data = template.to_dict()

        if format == "json":
            return json.dumps(data, indent=2)
        elif format == "yaml":
            try:
                import yaml
                return yaml.dump(data, default_flow_style=False)
            except ImportError:
                logger.warning("PyYAML not installed, falling back to JSON")
                return json.dumps(data, indent=2)
        else:
            raise ValueError(f"Unknown format: {format}")

    def import_template(
        self,
        data: str,
        format: str = "json",
    ) -> WorkflowTemplate:
        """
        Import a template.

        Args:
            data: Template data string
            format: Import format (json or yaml)

        Returns:
            Imported template
        """
        if format == "json":
            template_data = json.loads(data)
        elif format == "yaml":
            try:
                import yaml
                template_data = yaml.safe_load(data)
            except ImportError:
                raise ImportError("PyYAML required for YAML import")
        else:
            raise ValueError(f"Unknown format: {format}")

        template = WorkflowTemplate.from_dict(template_data)
        self.add_template(template)
        return template

    def save_to_file(self, template_id: str) -> Path:
        """Save a template to file."""
        template = self._templates.get(template_id)
        if not template:
            raise ValueError(f"Template not found: {template_id}")

        file_path = self.templates_dir / f"{template_id}.json"
        with open(file_path, "w") as f:
            json.dump(template.to_dict(), f, indent=2)

        return file_path

    def load_from_file(self, file_path: Path) -> WorkflowTemplate:
        """Load a template from file."""
        with open(file_path) as f:
            data = json.load(f)

        template = WorkflowTemplate.from_dict(data)
        self.add_template(template)
        return template

    def rate_template(
        self,
        template_id: str,
        rating: float,
    ) -> Optional[float]:
        """
        Rate a template (1-5).

        Returns new average rating.
        """
        template = self._templates.get(template_id)
        if not template:
            return None

        # Simple average (in production, would track individual ratings)
        template.rating = (template.rating + rating) / 2
        return template.rating

    def get_categories(self) -> List[Dict[str, Any]]:
        """Get all categories with counts."""
        counts: Dict[TemplateCategory, int] = {}
        for template in self._templates.values():
            counts[template.category] = counts.get(template.category, 0) + 1

        return [
            {
                "category": cat.value,
                "name": cat.name.replace("_", " ").title(),
                "count": counts.get(cat, 0),
            }
            for cat in TemplateCategory
        ]

    def get_popular_tags(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get most popular tags."""
        tag_counts: Dict[str, int] = {}
        for template in self._templates.values():
            for tag in template.tags:
                tag_counts[tag] = tag_counts.get(tag, 0) + 1

        sorted_tags = sorted(
            tag_counts.items(),
            key=lambda x: x[1],
            reverse=True,
        )

        return [
            {"tag": tag, "count": count}
            for tag, count in sorted_tags[:limit]
        ]
