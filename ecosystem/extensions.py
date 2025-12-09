"""
IDE Extensions
Owner: Dev (Coder Agent)

VS Code extension support and IDE integration.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
import uuid

logger = logging.getLogger(__name__)


class ExtensionType(str, Enum):
    """Extension types."""
    VSCODE = "vscode"
    JETBRAINS = "jetbrains"
    VIM = "vim"
    EMACS = "emacs"
    SUBLIME = "sublime"
    CUSTOM = "custom"


class CommandCategory(str, Enum):
    """Command categories."""
    AGENT = "agent"
    WORKFLOW = "workflow"
    TASK = "task"
    DEBUG = "debug"
    NAVIGATION = "navigation"
    EDITOR = "editor"


class ExtensionStatus(str, Enum):
    """Extension status."""
    ACTIVE = "active"
    DISABLED = "disabled"
    ERROR = "error"
    UPDATING = "updating"


@dataclass
class ExtensionCommand:
    """A command provided by an extension."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    title: str = ""
    description: str = ""
    category: CommandCategory = CommandCategory.AGENT

    # Keybinding
    keybinding: str = ""  # e.g., "ctrl+shift+a"
    when: str = ""  # Context condition

    # Handler
    handler: Optional[Callable] = None

    # Options
    args_schema: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "title": self.title,
            "description": self.description,
            "category": self.category.value,
            "keybinding": self.keybinding,
        }


@dataclass
class ExtensionView:
    """A view provided by an extension."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    title: str = ""
    location: str = "sidebar"  # sidebar, panel, editor

    # Content
    view_type: str = "tree"  # tree, webview, custom
    icon: str = ""

    # Data
    data_provider: Optional[Callable] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "title": self.title,
            "location": self.location,
            "view_type": self.view_type,
        }


@dataclass
class ExtensionConfig:
    """Configuration for an extension."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    extension_type: ExtensionType = ExtensionType.VSCODE

    # Connection
    server_url: str = ""
    api_key: str = ""

    # Features
    enable_inline_suggestions: bool = True
    enable_code_actions: bool = True
    enable_diagnostics: bool = True
    enable_hover: bool = True
    enable_completions: bool = True

    # Agent settings
    default_agent_id: str = ""
    auto_attach_agent: bool = False

    # UI settings
    show_status_bar: bool = True
    show_sidebar: bool = True
    theme: str = "auto"

    # Logging
    log_level: str = "info"
    telemetry_enabled: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "extension_type": self.extension_type.value,
            "server_url": self.server_url,
            "enable_inline_suggestions": self.enable_inline_suggestions,
            "enable_code_actions": self.enable_code_actions,
            "enable_diagnostics": self.enable_diagnostics,
        }


@dataclass
class VSCodeExtension:
    """VS Code extension representation."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = "agent-platform"
    display_name: str = "Agent Platform"
    version: str = "1.0.0"
    publisher: str = "agent-platform"

    # Metadata
    description: str = "AI Agent Platform integration for VS Code"
    categories: List[str] = field(default_factory=lambda: ["AI", "Other"])
    keywords: List[str] = field(default_factory=list)

    # Activation
    activation_events: List[str] = field(default_factory=lambda: ["onStartupFinished"])

    # Contributions
    commands: List[ExtensionCommand] = field(default_factory=list)
    views: List[ExtensionView] = field(default_factory=list)
    configuration: ExtensionConfig = field(default_factory=ExtensionConfig)

    # Status
    status: ExtensionStatus = ExtensionStatus.ACTIVE

    # Connection
    connected: bool = False
    last_connected: Optional[datetime] = None

    def to_package_json(self) -> Dict[str, Any]:
        """Generate VS Code package.json contribution."""
        return {
            "name": self.name,
            "displayName": self.display_name,
            "version": self.version,
            "publisher": self.publisher,
            "description": self.description,
            "categories": self.categories,
            "activationEvents": self.activation_events,
            "contributes": {
                "commands": [
                    {
                        "command": f"{self.name}.{cmd.name}",
                        "title": cmd.title,
                        "category": self.display_name,
                    }
                    for cmd in self.commands
                ],
                "views": {
                    "agent-platform": [
                        {
                            "id": view.id,
                            "name": view.title,
                            "type": view.view_type,
                        }
                        for view in self.views
                        if view.location == "sidebar"
                    ],
                },
                "configuration": {
                    "title": self.display_name,
                    "properties": self._get_config_properties(),
                },
                "keybindings": [
                    {
                        "command": f"{self.name}.{cmd.name}",
                        "key": cmd.keybinding,
                        "when": cmd.when,
                    }
                    for cmd in self.commands
                    if cmd.keybinding
                ],
            },
        }

    def _get_config_properties(self) -> Dict[str, Any]:
        """Get configuration properties."""
        return {
            f"{self.name}.serverUrl": {
                "type": "string",
                "default": "",
                "description": "Agent Platform server URL",
            },
            f"{self.name}.apiKey": {
                "type": "string",
                "default": "",
                "description": "API key for authentication",
            },
            f"{self.name}.enableInlineSuggestions": {
                "type": "boolean",
                "default": True,
                "description": "Enable inline code suggestions",
            },
            f"{self.name}.enableCodeActions": {
                "type": "boolean",
                "default": True,
                "description": "Enable AI code actions",
            },
            f"{self.name}.defaultAgentId": {
                "type": "string",
                "default": "",
                "description": "Default agent to use",
            },
        }

    def add_command(
        self,
        name: str,
        title: str,
        handler: Callable = None,
        keybinding: str = "",
        category: CommandCategory = CommandCategory.AGENT,
    ) -> ExtensionCommand:
        """Add a command to the extension."""
        command = ExtensionCommand(
            name=name,
            title=title,
            handler=handler,
            keybinding=keybinding,
            category=category,
        )
        self.commands.append(command)
        return command

    def add_view(
        self,
        name: str,
        title: str,
        location: str = "sidebar",
        view_type: str = "tree",
    ) -> ExtensionView:
        """Add a view to the extension."""
        view = ExtensionView(
            name=name,
            title=title,
            location=location,
            view_type=view_type,
        )
        self.views.append(view)
        return view

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "display_name": self.display_name,
            "version": self.version,
            "status": self.status.value,
            "connected": self.connected,
            "command_count": len(self.commands),
            "view_count": len(self.views),
        }


@dataclass
class LanguageServerProtocol:
    """LSP implementation for agent integration."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # Capabilities
    text_document_sync: bool = True
    completion_provider: bool = True
    hover_provider: bool = True
    code_action_provider: bool = True
    diagnostic_provider: bool = True
    inline_completion_provider: bool = True

    # State
    initialized: bool = False
    workspace_folders: List[str] = field(default_factory=list)
    open_documents: Dict[str, str] = field(default_factory=dict)

    async def initialize(
        self,
        workspace_folders: List[str],
    ) -> Dict[str, Any]:
        """Handle LSP initialize request."""
        self.workspace_folders = workspace_folders
        self.initialized = True

        return {
            "capabilities": {
                "textDocumentSync": {
                    "openClose": True,
                    "change": 2,  # Incremental
                    "save": {"includeText": True},
                },
                "completionProvider": {
                    "triggerCharacters": [".", "/", "@"],
                } if self.completion_provider else None,
                "hoverProvider": self.hover_provider,
                "codeActionProvider": self.code_action_provider,
                "diagnosticProvider": {
                    "interFileDependencies": True,
                    "workspaceDiagnostics": True,
                } if self.diagnostic_provider else None,
            },
        }

    async def handle_completion(
        self,
        document_uri: str,
        position: Dict[str, int],
        context: Dict[str, Any] = None,
    ) -> List[Dict[str, Any]]:
        """Handle completion request."""
        # Would generate completions using agent
        return [
            {
                "label": "agent.run()",
                "kind": 3,  # Function
                "detail": "Run the agent",
                "documentation": "Execute the agent with the current context",
                "insertText": "agent.run()",
            },
        ]

    async def handle_hover(
        self,
        document_uri: str,
        position: Dict[str, int],
    ) -> Optional[Dict[str, Any]]:
        """Handle hover request."""
        # Would generate hover info using agent
        return {
            "contents": {
                "kind": "markdown",
                "value": "**Agent Function**\n\nThis function interacts with the agent platform.",
            },
        }

    async def handle_code_action(
        self,
        document_uri: str,
        range: Dict[str, Any],
        diagnostics: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """Handle code action request."""
        actions = []

        # Add AI-powered code actions
        actions.append({
            "title": "Fix with AI",
            "kind": "quickfix.ai",
            "command": {
                "title": "Fix with AI",
                "command": "agent-platform.fixWithAI",
                "arguments": [document_uri, range],
            },
        })

        actions.append({
            "title": "Explain this code",
            "kind": "info.ai",
            "command": {
                "title": "Explain Code",
                "command": "agent-platform.explainCode",
                "arguments": [document_uri, range],
            },
        })

        return actions

    async def handle_inline_completion(
        self,
        document_uri: str,
        position: Dict[str, int],
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Handle inline completion (Copilot-style)."""
        # Would generate inline completions using agent
        return {
            "items": [
                {
                    "insertText": "// AI-generated code suggestion",
                    "range": {
                        "start": position,
                        "end": position,
                    },
                },
            ],
        }


class ExtensionRegistry:
    """
    Registry for IDE extensions.

    Features:
    - Extension lifecycle
    - Command registration
    - LSP integration
    """

    def __init__(self):
        self._extensions: Dict[str, VSCodeExtension] = {}
        self._lsp_instances: Dict[str, LanguageServerProtocol] = {}
        self._command_handlers: Dict[str, Callable] = {}

        # Initialize default VS Code extension
        self._init_default_extension()

    def _init_default_extension(self):
        """Initialize default VS Code extension."""
        ext = VSCodeExtension()

        # Add default commands
        ext.add_command(
            name="runAgent",
            title="Run Agent",
            keybinding="ctrl+shift+r",
            category=CommandCategory.AGENT,
        )
        ext.add_command(
            name="stopAgent",
            title="Stop Agent",
            keybinding="ctrl+shift+s",
            category=CommandCategory.AGENT,
        )
        ext.add_command(
            name="selectAgent",
            title="Select Agent",
            keybinding="ctrl+shift+a",
            category=CommandCategory.AGENT,
        )
        ext.add_command(
            name="createWorkflow",
            title="Create Workflow",
            category=CommandCategory.WORKFLOW,
        )
        ext.add_command(
            name="runWorkflow",
            title="Run Workflow",
            category=CommandCategory.WORKFLOW,
        )
        ext.add_command(
            name="explainCode",
            title="Explain Selected Code",
            keybinding="ctrl+shift+e",
            category=CommandCategory.EDITOR,
        )
        ext.add_command(
            name="fixWithAI",
            title="Fix with AI",
            keybinding="ctrl+shift+f",
            category=CommandCategory.EDITOR,
        )
        ext.add_command(
            name="generateTests",
            title="Generate Tests",
            category=CommandCategory.EDITOR,
        )
        ext.add_command(
            name="generateDocs",
            title="Generate Documentation",
            category=CommandCategory.EDITOR,
        )
        ext.add_command(
            name="showAgentPanel",
            title="Show Agent Panel",
            category=CommandCategory.NAVIGATION,
        )

        # Add default views
        ext.add_view(
            name="agents",
            title="Agents",
            location="sidebar",
            view_type="tree",
        )
        ext.add_view(
            name="workflows",
            title="Workflows",
            location="sidebar",
            view_type="tree",
        )
        ext.add_view(
            name="tasks",
            title="Active Tasks",
            location="sidebar",
            view_type="tree",
        )
        ext.add_view(
            name="chat",
            title="Agent Chat",
            location="panel",
            view_type="webview",
        )

        self._extensions[ext.id] = ext

    def get_extension(
        self,
        extension_id: str = None,
        extension_type: ExtensionType = None,
    ) -> Optional[VSCodeExtension]:
        """Get an extension."""
        if extension_id:
            return self._extensions.get(extension_id)

        if extension_type:
            for ext in self._extensions.values():
                if ext.configuration.extension_type == extension_type:
                    return ext

        # Return first extension
        return next(iter(self._extensions.values()), None)

    def list_extensions(self) -> List[VSCodeExtension]:
        """List all extensions."""
        return list(self._extensions.values())

    async def connect_extension(
        self,
        extension_id: str,
        server_url: str,
        api_key: str,
    ) -> bool:
        """Connect extension to server."""
        ext = self._extensions.get(extension_id)
        if not ext:
            return False

        ext.configuration.server_url = server_url
        ext.configuration.api_key = api_key

        # Would establish connection
        logger.info(f"Would connect extension {extension_id} to {server_url}")

        ext.connected = True
        ext.last_connected = datetime.utcnow()
        ext.status = ExtensionStatus.ACTIVE

        return True

    async def disconnect_extension(self, extension_id: str) -> bool:
        """Disconnect extension from server."""
        ext = self._extensions.get(extension_id)
        if not ext:
            return False

        ext.connected = False
        ext.status = ExtensionStatus.DISABLED

        return True

    def register_command_handler(
        self,
        command_name: str,
        handler: Callable,
    ) -> None:
        """Register a command handler."""
        self._command_handlers[command_name] = handler

    async def execute_command(
        self,
        command_name: str,
        args: List[Any] = None,
    ) -> Any:
        """Execute a command."""
        handler = self._command_handlers.get(command_name)
        if handler:
            return await handler(*(args or []))

        # Find command in extensions
        for ext in self._extensions.values():
            for cmd in ext.commands:
                if cmd.name == command_name and cmd.handler:
                    return await cmd.handler(*(args or []))

        raise ValueError(f"Command not found: {command_name}")

    def get_lsp(self, extension_id: str = None) -> LanguageServerProtocol:
        """Get or create LSP instance."""
        ext_id = extension_id or list(self._extensions.keys())[0]

        if ext_id not in self._lsp_instances:
            self._lsp_instances[ext_id] = LanguageServerProtocol()

        return self._lsp_instances[ext_id]

    async def handle_lsp_message(
        self,
        extension_id: str,
        method: str,
        params: Dict[str, Any],
    ) -> Any:
        """Handle LSP message."""
        lsp = self.get_lsp(extension_id)

        if method == "initialize":
            return await lsp.initialize(params.get("workspaceFolders", []))
        elif method == "textDocument/completion":
            return await lsp.handle_completion(
                params.get("textDocument", {}).get("uri", ""),
                params.get("position", {}),
                params.get("context"),
            )
        elif method == "textDocument/hover":
            return await lsp.handle_hover(
                params.get("textDocument", {}).get("uri", ""),
                params.get("position", {}),
            )
        elif method == "textDocument/codeAction":
            return await lsp.handle_code_action(
                params.get("textDocument", {}).get("uri", ""),
                params.get("range", {}),
                params.get("context", {}).get("diagnostics", []),
            )
        elif method == "textDocument/inlineCompletion":
            return await lsp.handle_inline_completion(
                params.get("textDocument", {}).get("uri", ""),
                params.get("position", {}),
                params.get("context", {}),
            )

        return None

    def generate_extension_manifest(
        self,
        extension_id: str,
    ) -> Dict[str, Any]:
        """Generate extension manifest (package.json)."""
        ext = self._extensions.get(extension_id)
        if not ext:
            raise ValueError("Extension not found")

        return ext.to_package_json()

    def get_stats(self) -> Dict[str, Any]:
        """Get extension statistics."""
        extensions = list(self._extensions.values())

        return {
            "total_extensions": len(extensions),
            "connected": len([e for e in extensions if e.connected]),
            "total_commands": sum(len(e.commands) for e in extensions),
            "total_views": sum(len(e.views) for e in extensions),
        }
