"""
Template and Step Models
Owner: Dev (Coder Agent)

Data models for workflow templates and custom steps.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
import uuid


class TemplateCategory(Enum):
    """Template categories."""
    DATA_PROCESSING = "data_processing"
    ANALYSIS = "analysis"
    AUTOMATION = "automation"
    INTEGRATION = "integration"
    MONITORING = "monitoring"
    REPORTING = "reporting"
    CUSTOM = "custom"


class ParameterType(Enum):
    """Parameter types for templates."""
    STRING = "string"
    NUMBER = "number"
    BOOLEAN = "boolean"
    SELECT = "select"
    MULTISELECT = "multiselect"
    JSON = "json"
    SECRET = "secret"
    FILE = "file"


@dataclass
class TemplateParameter:
    """A parameter for a template."""
    name: str
    label: str
    param_type: ParameterType
    description: Optional[str] = None
    required: bool = True
    default: Any = None
    options: Optional[List[Any]] = None  # For select/multiselect
    validation: Optional[str] = None  # Regex pattern

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "label": self.label,
            "type": self.param_type.value,
            "description": self.description,
            "required": self.required,
            "default": self.default,
            "options": self.options,
            "validation": self.validation,
        }


@dataclass
class TemplateStep:
    """A step definition in a template."""
    name: str
    step_type: str
    description: Optional[str] = None
    config: Dict[str, Any] = field(default_factory=dict)
    depends_on: List[str] = field(default_factory=list)
    condition: Optional[str] = None  # Conditional execution expression
    timeout: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "step_type": self.step_type,
            "description": self.description,
            "config": self.config,
            "depends_on": self.depends_on,
            "condition": self.condition,
            "timeout": self.timeout,
        }


@dataclass
class WorkflowTemplate:
    """A reusable workflow template."""
    id: str
    name: str
    description: str
    category: TemplateCategory
    version: str
    author: str
    steps: List[TemplateStep]
    parameters: List[TemplateParameter] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    icon: Optional[str] = None
    documentation_url: Optional[str] = None
    is_public: bool = True
    tenant_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    downloads: int = 0
    rating: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category.value,
            "version": self.version,
            "author": self.author,
            "steps": [s.to_dict() for s in self.steps],
            "parameters": [p.to_dict() for p in self.parameters],
            "tags": self.tags,
            "icon": self.icon,
            "documentation_url": self.documentation_url,
            "is_public": self.is_public,
            "tenant_id": self.tenant_id,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "downloads": self.downloads,
            "rating": self.rating,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WorkflowTemplate":
        return cls(
            id=data.get("id", str(uuid.uuid4())),
            name=data["name"],
            description=data.get("description", ""),
            category=TemplateCategory(data.get("category", "custom")),
            version=data.get("version", "1.0.0"),
            author=data.get("author", "Unknown"),
            steps=[
                TemplateStep(**s) if isinstance(s, dict) else s
                for s in data.get("steps", [])
            ],
            parameters=[
                TemplateParameter(**p) if isinstance(p, dict) else p
                for p in data.get("parameters", [])
            ],
            tags=data.get("tags", []),
            icon=data.get("icon"),
            documentation_url=data.get("documentation_url"),
            is_public=data.get("is_public", True),
            tenant_id=data.get("tenant_id"),
            downloads=data.get("downloads", 0),
            rating=data.get("rating", 0.0),
            metadata=data.get("metadata", {}),
        )


@dataclass
class StepTypeParameter:
    """Parameter definition for a step type."""
    name: str
    label: str
    param_type: ParameterType
    description: Optional[str] = None
    required: bool = True
    default: Any = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "label": self.label,
            "type": self.param_type.value,
            "description": self.description,
            "required": self.required,
            "default": self.default,
        }


@dataclass
class StepType:
    """A custom step type definition."""
    name: str
    display_name: str
    description: str
    category: str
    handler: Callable
    parameters: List[StepTypeParameter] = field(default_factory=list)
    icon: Optional[str] = None
    color: Optional[str] = None
    outputs: List[str] = field(default_factory=list)
    examples: List[Dict[str, Any]] = field(default_factory=list)
    is_async: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "display_name": self.display_name,
            "description": self.description,
            "category": self.category,
            "parameters": [p.to_dict() for p in self.parameters],
            "icon": self.icon,
            "color": self.color,
            "outputs": self.outputs,
            "examples": self.examples,
            "is_async": self.is_async,
        }


class StepTypeRegistry:
    """Registry for custom step types."""

    def __init__(self):
        self._types: Dict[str, StepType] = {}

    def register(self, step_type: StepType):
        """Register a step type."""
        self._types[step_type.name] = step_type

    def get(self, name: str) -> Optional[StepType]:
        """Get a step type by name."""
        return self._types.get(name)

    def list(self, category: Optional[str] = None) -> List[StepType]:
        """List all step types."""
        types = list(self._types.values())
        if category:
            types = [t for t in types if t.category == category]
        return types

    def unregister(self, name: str):
        """Unregister a step type."""
        if name in self._types:
            del self._types[name]

    def categories(self) -> List[str]:
        """Get all unique categories."""
        return list(set(t.category for t in self._types.values()))


# Global step type registry
_step_registry = StepTypeRegistry()


def get_step_registry() -> StepTypeRegistry:
    """Get the global step type registry."""
    return _step_registry
