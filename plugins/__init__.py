"""
Plugin System
Owner: Dev (Coder Agent)

Extensible plugin architecture for custom agent capabilities.
"""

from .models import (
    Plugin,
    PluginManifest,
    PluginConfig,
    PluginHook,
    PluginCapability,
)
from .loader import PluginLoader
from .registry import PluginRegistry
from .sandbox import PluginSandbox
from .manager import PluginManager

__all__ = [
    # Models
    "Plugin",
    "PluginManifest",
    "PluginConfig",
    "PluginHook",
    "PluginCapability",
    # Loader
    "PluginLoader",
    # Registry
    "PluginRegistry",
    # Sandbox
    "PluginSandbox",
    # Manager
    "PluginManager",
]
