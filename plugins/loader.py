"""
Plugin Loader
Owner: Dev (Coder Agent)

Loads plugins from filesystem and validates them.
"""

import importlib
import importlib.util
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
import logging

from .models import (
    Plugin,
    PluginManifest,
    PluginConfig,
    PluginStatus,
    PluginBase,
)

logger = logging.getLogger(__name__)


class PluginLoadError(Exception):
    """Error loading a plugin."""
    pass


class PluginLoader:
    """
    Loads and validates plugins.

    Supports loading from:
    - Local directories
    - Zip archives
    - Python packages
    """

    def __init__(self, plugins_dir: str = "plugins"):
        self.plugins_dir = Path(plugins_dir)
        self.plugins_dir.mkdir(parents=True, exist_ok=True)

    def discover_plugins(self) -> List[Path]:
        """
        Discover plugins in the plugins directory.

        Returns:
            List of plugin directory paths
        """
        plugins = []

        if not self.plugins_dir.exists():
            return plugins

        for item in self.plugins_dir.iterdir():
            if item.is_dir():
                manifest_path = item / "plugin.json"
                if manifest_path.exists():
                    plugins.append(item)

        return plugins

    def load_manifest(self, plugin_path: Path) -> PluginManifest:
        """
        Load and validate a plugin manifest.

        Args:
            plugin_path: Path to plugin directory

        Returns:
            PluginManifest

        Raises:
            PluginLoadError: If manifest is invalid
        """
        manifest_path = plugin_path / "plugin.json"

        if not manifest_path.exists():
            raise PluginLoadError(f"No plugin.json found in {plugin_path}")

        try:
            with open(manifest_path) as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            raise PluginLoadError(f"Invalid plugin.json: {e}")

        # Validate required fields
        required_fields = ["name", "version", "entry_point"]
        for field in required_fields:
            if field not in data:
                raise PluginLoadError(f"Missing required field: {field}")

        return PluginManifest.from_dict(data)

    def load_plugin(
        self,
        plugin_path: Path,
        config: Optional[PluginConfig] = None,
    ) -> Plugin:
        """
        Load a plugin from a directory.

        Args:
            plugin_path: Path to plugin directory
            config: Optional plugin configuration

        Returns:
            Loaded Plugin

        Raises:
            PluginLoadError: If loading fails
        """
        config = config or PluginConfig()

        # Load manifest
        manifest = self.load_manifest(plugin_path)

        # Create plugin object
        plugin = Plugin(
            id=f"{manifest.name}:{manifest.version}",
            manifest=manifest,
            status=PluginStatus.DISCOVERED,
            config=config,
            path=str(plugin_path),
        )

        try:
            # Add plugin path to sys.path
            plugin_path_str = str(plugin_path)
            if plugin_path_str not in sys.path:
                sys.path.insert(0, plugin_path_str)

            # Import the module
            module = self._import_module(manifest.entry_point, plugin_path)
            plugin.module = module

            # Find and instantiate the plugin class
            plugin_class = self._find_plugin_class(module)
            if plugin_class:
                plugin.instance = plugin_class(config)

                # Get capabilities and hooks
                plugin.capabilities = plugin.instance.get_capabilities()
                plugin.hooks = plugin.instance.get_hooks()

            plugin.status = PluginStatus.LOADED
            plugin.loaded_at = datetime.utcnow()

            logger.info(f"Plugin loaded: {manifest.name} v{manifest.version}")

        except Exception as e:
            plugin.status = PluginStatus.ERROR
            plugin.error = str(e)
            logger.error(f"Failed to load plugin {manifest.name}: {e}")
            raise PluginLoadError(f"Failed to load plugin: {e}")

        return plugin

    def _import_module(self, entry_point: str, plugin_path: Path) -> Any:
        """Import a module from the entry point."""
        # Handle different entry point formats
        if entry_point.endswith(".py"):
            # File path
            module_path = plugin_path / entry_point
            spec = importlib.util.spec_from_file_location(
                plugin_path.name,
                module_path,
            )
            if spec and spec.loader:
                module = importlib.util.module_from_spec(spec)
                sys.modules[spec.name] = module
                spec.loader.exec_module(module)
                return module
        else:
            # Module path
            return importlib.import_module(entry_point)

        raise PluginLoadError(f"Could not import {entry_point}")

    def _find_plugin_class(self, module: Any) -> Optional[type]:
        """Find the plugin class in a module."""
        for name in dir(module):
            obj = getattr(module, name)
            if (
                isinstance(obj, type)
                and issubclass(obj, PluginBase)
                and obj is not PluginBase
            ):
                return obj
        return None

    def unload_plugin(self, plugin: Plugin):
        """
        Unload a plugin.

        Args:
            plugin: Plugin to unload
        """
        if plugin.instance:
            try:
                import asyncio
                asyncio.get_event_loop().run_until_complete(
                    plugin.instance.on_unload()
                )
            except Exception as e:
                logger.error(f"Error during plugin unload: {e}")

        # Remove from sys.path
        if plugin.path in sys.path:
            sys.path.remove(plugin.path)

        # Remove module from cache
        module_name = plugin.manifest.entry_point.replace(".py", "")
        if module_name in sys.modules:
            del sys.modules[module_name]

        plugin.status = PluginStatus.DISABLED
        plugin.module = None
        plugin.instance = None

        logger.info(f"Plugin unloaded: {plugin.name}")

    def validate_dependencies(
        self,
        manifest: PluginManifest,
    ) -> tuple[bool, List[str]]:
        """
        Validate plugin dependencies.

        Returns:
            Tuple of (is_valid, missing_dependencies)
        """
        missing = []

        for dep in manifest.dependencies:
            try:
                # Try to import the dependency
                if "==" in dep:
                    pkg_name = dep.split("==")[0]
                elif ">=" in dep:
                    pkg_name = dep.split(">=")[0]
                else:
                    pkg_name = dep

                importlib.import_module(pkg_name)
            except ImportError:
                missing.append(dep)

        return len(missing) == 0, missing

    def install_dependencies(self, manifest: PluginManifest) -> bool:
        """
        Install plugin dependencies.

        Returns:
            True if installation successful
        """
        import subprocess

        for dep in manifest.dependencies:
            try:
                subprocess.check_call(
                    [sys.executable, "-m", "pip", "install", dep],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except subprocess.CalledProcessError as e:
                logger.error(f"Failed to install dependency {dep}: {e}")
                return False

        return True
