"""
Plugin Registry
Owner: Dev (Coder Agent)

Central registry for managing plugins.
"""

from datetime import datetime
from typing import Any, Callable, Dict, List, Optional
import logging

from .models import (
    Plugin,
    PluginConfig,
    PluginStatus,
    PluginCapability,
    PluginHook,
    PluginHookType,
    PluginEvent,
)

logger = logging.getLogger(__name__)


class PluginRegistry:
    """
    Central registry for all plugins.

    Features:
    - Plugin registration and lookup
    - Capability discovery
    - Hook management
    - Event dispatch
    """

    def __init__(self):
        self._plugins: Dict[str, Plugin] = {}
        self._capabilities: Dict[str, tuple[Plugin, PluginCapability]] = {}
        self._hooks: Dict[PluginHookType, List[tuple[Plugin, PluginHook]]] = {}

    def register(self, plugin: Plugin):
        """
        Register a plugin.

        Args:
            plugin: Plugin to register
        """
        self._plugins[plugin.id] = plugin

        # Register capabilities
        for cap in plugin.capabilities:
            self._capabilities[cap.name] = (plugin, cap)
            logger.debug(f"Registered capability: {cap.name} from {plugin.name}")

        # Register hooks
        for hook in plugin.hooks:
            if hook.hook_type not in self._hooks:
                self._hooks[hook.hook_type] = []
            self._hooks[hook.hook_type].append((plugin, hook))
            logger.debug(f"Registered hook: {hook.hook_type.value} from {plugin.name}")

        # Sort hooks by priority
        for hook_type in self._hooks:
            self._hooks[hook_type].sort(key=lambda x: x[1].priority)

        logger.info(f"Plugin registered: {plugin.name}")

    def unregister(self, plugin_id: str):
        """
        Unregister a plugin.

        Args:
            plugin_id: Plugin ID to unregister
        """
        plugin = self._plugins.get(plugin_id)
        if not plugin:
            return

        # Remove capabilities
        for cap in plugin.capabilities:
            if cap.name in self._capabilities:
                del self._capabilities[cap.name]

        # Remove hooks
        for hook_type in self._hooks:
            self._hooks[hook_type] = [
                (p, h) for p, h in self._hooks[hook_type]
                if p.id != plugin_id
            ]

        del self._plugins[plugin_id]
        logger.info(f"Plugin unregistered: {plugin.name}")

    def get_plugin(self, plugin_id: str) -> Optional[Plugin]:
        """Get a plugin by ID."""
        return self._plugins.get(plugin_id)

    def get_plugin_by_name(self, name: str) -> Optional[Plugin]:
        """Get a plugin by name (returns latest version)."""
        matching = [
            p for p in self._plugins.values()
            if p.manifest.name == name
        ]
        if matching:
            return sorted(matching, key=lambda p: p.manifest.version, reverse=True)[0]
        return None

    def list_plugins(
        self,
        status: Optional[PluginStatus] = None,
    ) -> List[Plugin]:
        """
        List all registered plugins.

        Args:
            status: Optional status filter

        Returns:
            List of plugins
        """
        plugins = list(self._plugins.values())
        if status:
            plugins = [p for p in plugins if p.status == status]
        return plugins

    def get_capability(self, name: str) -> Optional[PluginCapability]:
        """Get a capability by name."""
        entry = self._capabilities.get(name)
        return entry[1] if entry else None

    def list_capabilities(self) -> List[PluginCapability]:
        """List all registered capabilities."""
        return [cap for _, cap in self._capabilities.values()]

    async def invoke_capability(
        self,
        name: str,
        **kwargs,
    ) -> Any:
        """
        Invoke a capability.

        Args:
            name: Capability name
            **kwargs: Arguments to pass to handler

        Returns:
            Result from capability handler
        """
        entry = self._capabilities.get(name)
        if not entry:
            raise ValueError(f"Unknown capability: {name}")

        plugin, capability = entry

        if not capability.handler:
            raise ValueError(f"Capability {name} has no handler")

        if plugin.status != PluginStatus.ENABLED:
            raise ValueError(f"Plugin {plugin.name} is not enabled")

        logger.debug(f"Invoking capability: {name}")
        return await capability.handler(**kwargs)

    async def dispatch_hook(
        self,
        hook_type: PluginHookType,
        event: PluginEvent,
    ) -> PluginEvent:
        """
        Dispatch an event to all registered hooks.

        Args:
            hook_type: Type of hook to dispatch
            event: Event data

        Returns:
            Modified event (may be cancelled)
        """
        hooks = self._hooks.get(hook_type, [])

        for plugin, hook in hooks:
            if plugin.status != PluginStatus.ENABLED:
                continue

            if event.cancelled:
                break

            try:
                logger.debug(f"Dispatching {hook_type.value} to {plugin.name}")
                result = hook.handler(event)
                if hasattr(result, "__await__"):
                    await result
            except Exception as e:
                logger.error(f"Hook error in {plugin.name}: {e}")
                event.context["errors"] = event.context.get("errors", [])
                event.context["errors"].append({
                    "plugin": plugin.name,
                    "error": str(e),
                })

        return event

    def enable_plugin(self, plugin_id: str) -> bool:
        """
        Enable a plugin.

        Args:
            plugin_id: Plugin ID

        Returns:
            True if enabled
        """
        plugin = self._plugins.get(plugin_id)
        if not plugin:
            return False

        if plugin.status == PluginStatus.ERROR:
            logger.warning(f"Cannot enable plugin {plugin.name}: has errors")
            return False

        plugin.status = PluginStatus.ENABLED

        if plugin.instance:
            try:
                import asyncio
                asyncio.get_event_loop().run_until_complete(
                    plugin.instance.on_enable()
                )
            except Exception as e:
                logger.error(f"Error enabling plugin {plugin.name}: {e}")

        logger.info(f"Plugin enabled: {plugin.name}")
        return True

    def disable_plugin(self, plugin_id: str) -> bool:
        """
        Disable a plugin.

        Args:
            plugin_id: Plugin ID

        Returns:
            True if disabled
        """
        plugin = self._plugins.get(plugin_id)
        if not plugin:
            return False

        if plugin.instance:
            try:
                import asyncio
                asyncio.get_event_loop().run_until_complete(
                    plugin.instance.on_disable()
                )
            except Exception as e:
                logger.error(f"Error disabling plugin {plugin.name}: {e}")

        plugin.status = PluginStatus.DISABLED
        logger.info(f"Plugin disabled: {plugin.name}")
        return True

    def get_stats(self) -> Dict[str, Any]:
        """Get registry statistics."""
        status_counts = {}
        for plugin in self._plugins.values():
            status_counts[plugin.status.value] = status_counts.get(plugin.status.value, 0) + 1

        return {
            "total_plugins": len(self._plugins),
            "status_counts": status_counts,
            "total_capabilities": len(self._capabilities),
            "total_hooks": sum(len(hooks) for hooks in self._hooks.values()),
            "hooks_by_type": {
                hook_type.value: len(hooks)
                for hook_type, hooks in self._hooks.items()
            },
        }
