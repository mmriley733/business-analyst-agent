"""
Plugin Models
Owner: Dev (Coder Agent)

Data models for the plugin system.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
import uuid


class PluginStatus(Enum):
    """Plugin lifecycle status."""
    DISCOVERED = "discovered"
    LOADED = "loaded"
    ENABLED = "enabled"
    DISABLED = "disabled"
    ERROR = "error"


class PluginHookType(Enum):
    """Types of plugin hooks."""
    PRE_WORKFLOW = "pre_workflow"
    POST_WORKFLOW = "post_workflow"
    PRE_STEP = "pre_step"
    POST_STEP = "post_step"
    ON_ERROR = "on_error"
    ON_AGENT_MESSAGE = "on_agent_message"
    ON_TOOL_CALL = "on_tool_call"
    CUSTOM = "custom"


@dataclass
class PluginCapability:
    """A capability provided by a plugin."""
    name: str
    description: str
    handler: Optional[Callable] = None
    parameters: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.parameters,
        }


@dataclass
class PluginHook:
    """A hook registered by a plugin."""
    hook_type: PluginHookType
    handler: Callable
    priority: int = 100  # Lower = runs first
    name: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "hook_type": self.hook_type.value,
            "priority": self.priority,
            "name": self.name,
        }


@dataclass
class PluginManifest:
    """Plugin manifest (plugin.json)."""
    name: str
    version: str
    description: str
    author: str
    entry_point: str  # Python module path
    capabilities: List[str] = field(default_factory=list)
    hooks: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    python_requires: str = ">=3.9"
    permissions: List[str] = field(default_factory=list)
    config_schema: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "author": self.author,
            "entry_point": self.entry_point,
            "capabilities": self.capabilities,
            "hooks": self.hooks,
            "dependencies": self.dependencies,
            "python_requires": self.python_requires,
            "permissions": self.permissions,
            "config_schema": self.config_schema,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PluginManifest":
        return cls(
            name=data["name"],
            version=data["version"],
            description=data.get("description", ""),
            author=data.get("author", "Unknown"),
            entry_point=data["entry_point"],
            capabilities=data.get("capabilities", []),
            hooks=data.get("hooks", []),
            dependencies=data.get("dependencies", []),
            python_requires=data.get("python_requires", ">=3.9"),
            permissions=data.get("permissions", []),
            config_schema=data.get("config_schema", {}),
        )


@dataclass
class PluginConfig:
    """Plugin configuration."""
    enabled: bool = True
    settings: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "enabled": self.enabled,
            "settings": self.settings,
        }


@dataclass
class Plugin:
    """A loaded plugin."""
    id: str
    manifest: PluginManifest
    status: PluginStatus
    config: PluginConfig
    path: str
    module: Any = None  # Loaded Python module
    instance: Any = None  # Plugin class instance
    capabilities: List[PluginCapability] = field(default_factory=list)
    hooks: List[PluginHook] = field(default_factory=list)
    loaded_at: Optional[datetime] = None
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "manifest": self.manifest.to_dict(),
            "status": self.status.value,
            "config": self.config.to_dict(),
            "path": self.path,
            "capabilities": [c.to_dict() for c in self.capabilities],
            "hooks": [h.to_dict() for h in self.hooks],
            "loaded_at": self.loaded_at.isoformat() if self.loaded_at else None,
            "error": self.error,
        }

    @property
    def name(self) -> str:
        return self.manifest.name

    @property
    def version(self) -> str:
        return self.manifest.version


class PluginBase:
    """
    Base class for plugin implementations.

    Plugins should inherit from this class and implement
    the required methods.
    """

    def __init__(self, config: PluginConfig):
        self.config = config

    async def on_load(self):
        """Called when plugin is loaded."""
        pass

    async def on_unload(self):
        """Called when plugin is unloaded."""
        pass

    async def on_enable(self):
        """Called when plugin is enabled."""
        pass

    async def on_disable(self):
        """Called when plugin is disabled."""
        pass

    def get_capabilities(self) -> List[PluginCapability]:
        """Return list of capabilities provided by this plugin."""
        return []

    def get_hooks(self) -> List[PluginHook]:
        """Return list of hooks registered by this plugin."""
        return []


@dataclass
class PluginEvent:
    """Event data passed to plugin hooks."""
    event_type: str
    data: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.utcnow)
    context: Dict[str, Any] = field(default_factory=dict)
    cancelled: bool = False

    def cancel(self):
        """Cancel the event (prevent further processing)."""
        self.cancelled = True
