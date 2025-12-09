"""
Plugin Manager
Owner: Dev (Coder Agent)

High-level plugin management interface.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional
import logging

from .models import (
    Plugin,
    PluginConfig,
    PluginStatus,
    PluginCapability,
    PluginHookType,
    PluginEvent,
)
from .loader import PluginLoader
from .registry import PluginRegistry
from .sandbox import PluginSandbox

logger = logging.getLogger(__name__)


class PluginManager:
    """
    High-level plugin management.

    Features:
    - Plugin lifecycle management
    - Discovery and auto-loading
    - Capability routing
    - Hook dispatch
    - Configuration management
    """

    def __init__(
        self,
        plugins_dir: str = "plugins",
        auto_load: bool = True,
        sandbox_enabled: bool = True,
    ):
        self.plugins_dir = plugins_dir
        self.sandbox_enabled = sandbox_enabled

        self.loader = PluginLoader(plugins_dir)
        self.registry = PluginRegistry()
        self.sandbox = PluginSandbox() if sandbox_enabled else None

        self._configs: Dict[str, PluginConfig] = {}

        if auto_load:
            self.discover_and_load()

    def discover_and_load(self) -> List[Plugin]:
        """
        Discover and load all plugins.

        Returns:
            List of loaded plugins
        """
        loaded = []

        for plugin_path in self.loader.discover_plugins():
            try:
                plugin = self.load_plugin(plugin_path)
                loaded.append(plugin)
            except Exception as e:
                logger.error(f"Failed to load plugin from {plugin_path}: {e}")

        return loaded

    def load_plugin(
        self,
        path: Path,
        config: Optional[PluginConfig] = None,
        auto_enable: bool = True,
    ) -> Plugin:
        """
        Load a plugin.

        Args:
            path: Path to plugin directory
            config: Optional plugin configuration
            auto_enable: Whether to auto-enable after loading

        Returns:
            Loaded plugin
        """
        # Load from disk
        plugin = self.loader.load_plugin(path, config)

        # Register
        self.registry.register(plugin)

        # Store config
        self._configs[plugin.id] = plugin.config

        # Call on_load hook
        if plugin.instance:
            import asyncio
            try:
                asyncio.get_event_loop().run_until_complete(
                    plugin.instance.on_load()
                )
            except RuntimeError:
                # No event loop, create one
                asyncio.run(plugin.instance.on_load())

        # Auto-enable if requested
        if auto_enable and plugin.config.enabled:
            self.enable_plugin(plugin.id)

        return plugin

    def unload_plugin(self, plugin_id: str):
        """
        Unload a plugin.

        Args:
            plugin_id: Plugin ID
        """
        plugin = self.registry.get_plugin(plugin_id)
        if not plugin:
            return

        # Disable first
        self.disable_plugin(plugin_id)

        # Unregister
        self.registry.unregister(plugin_id)

        # Unload from loader
        self.loader.unload_plugin(plugin)

        # Remove config
        if plugin_id in self._configs:
            del self._configs[plugin_id]

    def enable_plugin(self, plugin_id: str) -> bool:
        """Enable a plugin."""
        return self.registry.enable_plugin(plugin_id)

    def disable_plugin(self, plugin_id: str) -> bool:
        """Disable a plugin."""
        return self.registry.disable_plugin(plugin_id)

    def get_plugin(self, plugin_id: str) -> Optional[Plugin]:
        """Get a plugin by ID."""
        return self.registry.get_plugin(plugin_id)

    def list_plugins(
        self,
        status: Optional[PluginStatus] = None,
    ) -> List[Plugin]:
        """List all plugins."""
        return self.registry.list_plugins(status)

    def list_capabilities(self) -> List[PluginCapability]:
        """List all registered capabilities."""
        return self.registry.list_capabilities()

    async def invoke(self, capability: str, **kwargs) -> Any:
        """
        Invoke a plugin capability.

        Args:
            capability: Capability name
            **kwargs: Arguments to pass

        Returns:
            Capability result
        """
        if self.sandbox:
            return await self.sandbox.execute_async(
                self.registry.invoke_capability,
                capability,
                **kwargs,
            )
        return await self.registry.invoke_capability(capability, **kwargs)

    async def dispatch(
        self,
        hook_type: PluginHookType,
        data: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> PluginEvent:
        """
        Dispatch an event to plugin hooks.

        Args:
            hook_type: Type of hook
            data: Event data
            context: Additional context

        Returns:
            Processed event
        """
        event = PluginEvent(
            event_type=hook_type.value,
            data=data,
            context=context or {},
        )

        return await self.registry.dispatch_hook(hook_type, event)

    def configure_plugin(
        self,
        plugin_id: str,
        settings: Dict[str, Any],
    ):
        """
        Update plugin configuration.

        Args:
            plugin_id: Plugin ID
            settings: New settings
        """
        plugin = self.registry.get_plugin(plugin_id)
        if not plugin:
            raise ValueError(f"Plugin not found: {plugin_id}")

        plugin.config.settings.update(settings)
        self._configs[plugin_id] = plugin.config

    def get_config(self, plugin_id: str) -> Optional[PluginConfig]:
        """Get plugin configuration."""
        return self._configs.get(plugin_id)

    def save_configs(self, path: str = "plugin_configs.json"):
        """Save plugin configurations to file."""
        import json

        configs = {
            pid: config.to_dict()
            for pid, config in self._configs.items()
        }

        with open(path, "w") as f:
            json.dump(configs, f, indent=2)

    def load_configs(self, path: str = "plugin_configs.json"):
        """Load plugin configurations from file."""
        import json
        from pathlib import Path

        if not Path(path).exists():
            return

        with open(path) as f:
            configs = json.load(f)

        for pid, config_data in configs.items():
            self._configs[pid] = PluginConfig(
                enabled=config_data.get("enabled", True),
                settings=config_data.get("settings", {}),
            )

            # Apply to loaded plugin
            plugin = self.registry.get_plugin(pid)
            if plugin:
                plugin.config = self._configs[pid]

    def install_plugin(
        self,
        source: str,
        name: Optional[str] = None,
    ) -> Plugin:
        """
        Install a plugin from source.

        Args:
            source: Plugin source (git URL, zip file, etc.)
            name: Optional plugin name override

        Returns:
            Installed plugin
        """
        import tempfile
        import zipfile
        import shutil

        plugins_path = Path(self.plugins_dir)

        # Handle different source types
        if source.endswith(".zip"):
            # Zip file
            plugin_name = name or Path(source).stem
            plugin_path = plugins_path / plugin_name

            with zipfile.ZipFile(source, "r") as zf:
                zf.extractall(plugin_path)

        elif source.startswith(("http://", "https://", "git@")):
            # Git repository
            import subprocess

            plugin_name = name or source.split("/")[-1].replace(".git", "")
            plugin_path = plugins_path / plugin_name

            subprocess.run(
                ["git", "clone", source, str(plugin_path)],
                check=True,
            )

        else:
            # Local directory
            plugin_path = Path(source)

        # Load the installed plugin
        return self.load_plugin(plugin_path)

    def uninstall_plugin(self, plugin_id: str, delete_files: bool = True):
        """
        Uninstall a plugin.

        Args:
            plugin_id: Plugin ID
            delete_files: Whether to delete plugin files
        """
        plugin = self.registry.get_plugin(plugin_id)
        if not plugin:
            return

        # Unload
        self.unload_plugin(plugin_id)

        # Delete files
        if delete_files:
            import shutil
            plugin_path = Path(plugin.path)
            if plugin_path.exists():
                shutil.rmtree(plugin_path)

        logger.info(f"Plugin uninstalled: {plugin_id}")

    def get_stats(self) -> Dict[str, Any]:
        """Get plugin manager statistics."""
        return self.registry.get_stats()


# Global instance
_manager: Optional[PluginManager] = None


def get_plugin_manager() -> PluginManager:
    """Get the global plugin manager."""
    global _manager
    if _manager is None:
        _manager = PluginManager()
    return _manager


def initialize_plugins(
    plugins_dir: str = "plugins",
    auto_load: bool = True,
) -> PluginManager:
    """Initialize the plugin system."""
    global _manager
    _manager = PluginManager(plugins_dir=plugins_dir, auto_load=auto_load)
    return _manager
