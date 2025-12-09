"""
IDE Integration Framework Engine
Owner: Dev (Coder Agent)

Framework for integrating AI Agent Suite capabilities into IDEs
with extensions, language server protocol support, and real-time sync.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional, Callable
import hashlib
import json


class IDEType(Enum):
    """Supported IDE types."""
    VSCODE = "vscode"
    JETBRAINS = "jetbrains"
    NEOVIM = "neovim"
    VIM = "vim"
    EMACS = "emacs"
    SUBLIME = "sublime"
    ATOM = "atom"
    ECLIPSE = "eclipse"


class LSPMethod(Enum):
    """Language Server Protocol methods."""
    INITIALIZE = "initialize"
    INITIALIZED = "initialized"
    SHUTDOWN = "shutdown"
    EXIT = "exit"
    TEXT_DOCUMENT_DID_OPEN = "textDocument/didOpen"
    TEXT_DOCUMENT_DID_CHANGE = "textDocument/didChange"
    TEXT_DOCUMENT_DID_SAVE = "textDocument/didSave"
    TEXT_DOCUMENT_DID_CLOSE = "textDocument/didClose"
    TEXT_DOCUMENT_COMPLETION = "textDocument/completion"
    TEXT_DOCUMENT_HOVER = "textDocument/hover"
    TEXT_DOCUMENT_DEFINITION = "textDocument/definition"
    TEXT_DOCUMENT_REFERENCES = "textDocument/references"
    TEXT_DOCUMENT_CODE_ACTION = "textDocument/codeAction"
    TEXT_DOCUMENT_FORMATTING = "textDocument/formatting"
    TEXT_DOCUMENT_RENAME = "textDocument/rename"
    WORKSPACE_DID_CHANGE_CONFIGURATION = "workspace/didChangeConfiguration"
    WORKSPACE_EXECUTE_COMMAND = "workspace/executeCommand"


class DiagnosticSeverity(Enum):
    """Diagnostic severity levels."""
    ERROR = 1
    WARNING = 2
    INFORMATION = 3
    HINT = 4


class CompletionItemKind(Enum):
    """Completion item kinds."""
    TEXT = 1
    METHOD = 2
    FUNCTION = 3
    CONSTRUCTOR = 4
    FIELD = 5
    VARIABLE = 6
    CLASS = 7
    INTERFACE = 8
    MODULE = 9
    PROPERTY = 10
    UNIT = 11
    VALUE = 12
    ENUM = 13
    KEYWORD = 14
    SNIPPET = 15
    COLOR = 16
    FILE = 17
    REFERENCE = 18
    FOLDER = 19
    ENUM_MEMBER = 20
    CONSTANT = 21
    STRUCT = 22
    EVENT = 23
    OPERATOR = 24
    TYPE_PARAMETER = 25


@dataclass
class LSPMessage:
    """Language Server Protocol message."""
    jsonrpc: str = "2.0"
    id: Optional[int] = None
    method: Optional[str] = None
    params: Optional[dict[str, Any]] = None
    result: Optional[Any] = None
    error: Optional[dict[str, Any]] = None

    def to_json(self) -> str:
        """Convert to JSON string."""
        msg: dict[str, Any] = {"jsonrpc": self.jsonrpc}
        if self.id is not None:
            msg["id"] = self.id
        if self.method is not None:
            msg["method"] = self.method
        if self.params is not None:
            msg["params"] = self.params
        if self.result is not None:
            msg["result"] = self.result
        if self.error is not None:
            msg["error"] = self.error
        return json.dumps(msg)

    @classmethod
    def from_json(cls, data: str) -> 'LSPMessage':
        """Create from JSON string."""
        obj = json.loads(data)
        return cls(
            jsonrpc=obj.get("jsonrpc", "2.0"),
            id=obj.get("id"),
            method=obj.get("method"),
            params=obj.get("params"),
            result=obj.get("result"),
            error=obj.get("error")
        )


@dataclass
class Diagnostic:
    """Code diagnostic (error, warning, etc.)."""
    message: str
    severity: DiagnosticSeverity
    line: int
    column: int
    end_line: Optional[int] = None
    end_column: Optional[int] = None
    source: str = "ai-agent"
    code: Optional[str] = None
    related_info: list[dict[str, Any]] = field(default_factory=list)

    def to_lsp(self) -> dict[str, Any]:
        """Convert to LSP diagnostic format."""
        diag: dict[str, Any] = {
            "range": {
                "start": {"line": self.line, "character": self.column},
                "end": {
                    "line": self.end_line or self.line,
                    "character": self.end_column or self.column
                }
            },
            "message": self.message,
            "severity": self.severity.value,
            "source": self.source
        }
        if self.code:
            diag["code"] = self.code
        if self.related_info:
            diag["relatedInformation"] = self.related_info
        return diag


@dataclass
class CodeAction:
    """Code action (quick fix, refactoring, etc.)."""
    title: str
    kind: str  # e.g., "quickfix", "refactor", "source"
    diagnostics: list[Diagnostic] = field(default_factory=list)
    edit: Optional[dict[str, Any]] = None
    command: Optional[dict[str, Any]] = None
    is_preferred: bool = False

    def to_lsp(self) -> dict[str, Any]:
        """Convert to LSP code action format."""
        action: dict[str, Any] = {
            "title": self.title,
            "kind": self.kind,
            "isPreferred": self.is_preferred
        }
        if self.diagnostics:
            action["diagnostics"] = [d.to_lsp() for d in self.diagnostics]
        if self.edit:
            action["edit"] = self.edit
        if self.command:
            action["command"] = self.command
        return action


@dataclass
class CompletionItem:
    """Code completion item."""
    label: str
    kind: CompletionItemKind
    detail: str = ""
    documentation: str = ""
    insert_text: Optional[str] = None
    insert_text_format: int = 1  # 1=PlainText, 2=Snippet
    sort_text: Optional[str] = None
    filter_text: Optional[str] = None
    preselect: bool = False
    additional_edits: list[dict[str, Any]] = field(default_factory=list)

    def to_lsp(self) -> dict[str, Any]:
        """Convert to LSP completion item format."""
        item: dict[str, Any] = {
            "label": self.label,
            "kind": self.kind.value,
            "detail": self.detail,
            "documentation": {
                "kind": "markdown",
                "value": self.documentation
            } if self.documentation else "",
            "insertTextFormat": self.insert_text_format,
            "preselect": self.preselect
        }
        if self.insert_text:
            item["insertText"] = self.insert_text
        if self.sort_text:
            item["sortText"] = self.sort_text
        if self.filter_text:
            item["filterText"] = self.filter_text
        if self.additional_edits:
            item["additionalTextEdits"] = self.additional_edits
        return item


@dataclass
class Command:
    """IDE command."""
    command_id: str
    title: str
    description: str
    handler: Optional[Callable] = None
    keybinding: Optional[str] = None
    when: Optional[str] = None
    category: str = "AI Agent"

    def to_package_json(self) -> dict[str, Any]:
        """Convert to VS Code package.json command format."""
        return {
            "command": self.command_id,
            "title": self.title,
            "category": self.category
        }

    def to_keybinding(self) -> Optional[dict[str, Any]]:
        """Convert to keybinding format."""
        if not self.keybinding:
            return None
        return {
            "command": self.command_id,
            "key": self.keybinding,
            "when": self.when or "editorTextFocus"
        }


@dataclass
class CommandContext:
    """Context for command execution."""
    file_path: Optional[str] = None
    selection_start: Optional[tuple[int, int]] = None
    selection_end: Optional[tuple[int, int]] = None
    selected_text: Optional[str] = None
    cursor_position: Optional[tuple[int, int]] = None
    workspace_root: Optional[str] = None
    language_id: Optional[str] = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ExtensionManifest:
    """Extension manifest (package.json for VS Code)."""
    name: str
    display_name: str
    description: str
    version: str
    publisher: str
    engines: dict[str, str] = field(default_factory=lambda: {"vscode": "^1.80.0"})
    categories: list[str] = field(default_factory=list)
    activation_events: list[str] = field(default_factory=list)
    main: str = "./out/extension.js"
    commands: list[Command] = field(default_factory=list)
    configuration: dict[str, Any] = field(default_factory=dict)

    def to_package_json(self) -> dict[str, Any]:
        """Convert to package.json format."""
        pkg: dict[str, Any] = {
            "name": self.name,
            "displayName": self.display_name,
            "description": self.description,
            "version": self.version,
            "publisher": self.publisher,
            "engines": self.engines,
            "categories": self.categories,
            "activationEvents": self.activation_events,
            "main": self.main,
            "contributes": {
                "commands": [c.to_package_json() for c in self.commands],
                "keybindings": [
                    kb for c in self.commands
                    if (kb := c.to_keybinding()) is not None
                ]
            }
        }

        if self.configuration:
            pkg["contributes"]["configuration"] = self.configuration

        return pkg


@dataclass
class Extension:
    """IDE extension."""
    extension_id: str
    manifest: ExtensionManifest
    ide_type: IDEType
    enabled: bool = True
    installed_at: datetime = field(default_factory=datetime.now)

    def get_extension_path(self) -> str:
        """Get extension installation path."""
        paths = {
            IDEType.VSCODE: f"~/.vscode/extensions/{self.manifest.publisher}.{self.manifest.name}-{self.manifest.version}",
            IDEType.JETBRAINS: f"~/.local/share/JetBrains/plugins/{self.manifest.name}",
            IDEType.NEOVIM: f"~/.local/share/nvim/site/pack/plugins/start/{self.manifest.name}",
            IDEType.VIM: f"~/.vim/pack/plugins/start/{self.manifest.name}",
            IDEType.SUBLIME: f"~/Library/Application Support/Sublime Text/Packages/{self.manifest.name}",
        }
        return paths.get(self.ide_type, f"~/.{self.ide_type.value}/extensions/{self.manifest.name}")


@dataclass
class SyncEvent:
    """Real-time sync event."""
    event_id: str
    event_type: str  # "file_change", "config_update", "diagnostic", etc.
    source: str
    data: dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.now)

    def to_json(self) -> str:
        """Convert to JSON."""
        return json.dumps({
            "id": self.event_id,
            "type": self.event_type,
            "source": self.source,
            "data": self.data,
            "timestamp": self.timestamp.isoformat()
        })


class LanguageServer:
    """Language Server Protocol implementation."""

    def __init__(self, name: str = "ai-agent-lsp") -> None:
        self.name = name
        self.capabilities: dict[str, Any] = {}
        self.handlers: dict[str, Callable] = {}
        self.documents: dict[str, str] = {}  # uri -> content
        self.diagnostics: dict[str, list[Diagnostic]] = {}  # uri -> diagnostics
        self.initialized = False
        self.request_id = 0

    def register_handler(
        self,
        method: LSPMethod,
        handler: Callable
    ) -> None:
        """Register a method handler."""
        self.handlers[method.value] = handler

    def handle_message(self, message: LSPMessage) -> Optional[LSPMessage]:
        """Handle an incoming LSP message."""
        if message.method:
            handler = self.handlers.get(message.method)
            if handler:
                try:
                    result = handler(message.params or {})
                    if message.id is not None:
                        return LSPMessage(id=message.id, result=result)
                except Exception as e:
                    if message.id is not None:
                        return LSPMessage(
                            id=message.id,
                            error={"code": -32603, "message": str(e)}
                        )
            elif message.id is not None:
                return LSPMessage(
                    id=message.id,
                    error={"code": -32601, "message": f"Method not found: {message.method}"}
                )
        return None

    def initialize(self, params: dict[str, Any]) -> dict[str, Any]:
        """Handle initialize request."""
        self.initialized = True
        return {
            "capabilities": {
                "textDocumentSync": {
                    "openClose": True,
                    "change": 2,  # Incremental
                    "save": {"includeText": True}
                },
                "completionProvider": {
                    "resolveProvider": True,
                    "triggerCharacters": [".", ":", "<", '"', "'", "/"]
                },
                "hoverProvider": True,
                "definitionProvider": True,
                "referencesProvider": True,
                "codeActionProvider": {
                    "codeActionKinds": [
                        "quickfix",
                        "refactor",
                        "refactor.extract",
                        "refactor.inline",
                        "source.organizeImports"
                    ]
                },
                "documentFormattingProvider": True,
                "renameProvider": True,
                "executeCommandProvider": {
                    "commands": ["ai.explain", "ai.refactor", "ai.test", "ai.document"]
                }
            },
            "serverInfo": {
                "name": self.name,
                "version": "1.0.0"
            }
        }

    def did_open(self, params: dict[str, Any]) -> None:
        """Handle textDocument/didOpen."""
        doc = params.get("textDocument", {})
        uri = doc.get("uri", "")
        text = doc.get("text", "")
        self.documents[uri] = text
        self._analyze_document(uri)

    def did_change(self, params: dict[str, Any]) -> None:
        """Handle textDocument/didChange."""
        doc = params.get("textDocument", {})
        uri = doc.get("uri", "")
        changes = params.get("contentChanges", [])

        if changes:
            # For full sync, take the last change
            self.documents[uri] = changes[-1].get("text", "")
            self._analyze_document(uri)

    def did_save(self, params: dict[str, Any]) -> None:
        """Handle textDocument/didSave."""
        doc = params.get("textDocument", {})
        uri = doc.get("uri", "")
        text = params.get("text")
        if text:
            self.documents[uri] = text
        self._analyze_document(uri)

    def completion(self, params: dict[str, Any]) -> dict[str, Any]:
        """Handle textDocument/completion."""
        doc = params.get("textDocument", {})
        uri = doc.get("uri", "")
        position = params.get("position", {})

        content = self.documents.get(uri, "")
        completions = self._get_completions(content, position)

        return {
            "isIncomplete": False,
            "items": [c.to_lsp() for c in completions]
        }

    def hover(self, params: dict[str, Any]) -> Optional[dict[str, Any]]:
        """Handle textDocument/hover."""
        doc = params.get("textDocument", {})
        uri = doc.get("uri", "")
        position = params.get("position", {})

        content = self.documents.get(uri, "")
        hover_info = self._get_hover_info(content, position)

        if hover_info:
            return {
                "contents": {
                    "kind": "markdown",
                    "value": hover_info
                }
            }
        return None

    def code_action(self, params: dict[str, Any]) -> list[dict[str, Any]]:
        """Handle textDocument/codeAction."""
        doc = params.get("textDocument", {})
        uri = doc.get("uri", "")
        range_info = params.get("range", {})
        context = params.get("context", {})

        actions = self._get_code_actions(uri, range_info, context)
        return [a.to_lsp() for a in actions]

    def _analyze_document(self, uri: str) -> None:
        """Analyze document and produce diagnostics."""
        content = self.documents.get(uri, "")
        diagnostics = []

        # Simple analysis (would be more sophisticated in practice)
        lines = content.split('\n')
        for i, line in enumerate(lines):
            # Check for common issues
            if len(line) > 120:
                diagnostics.append(Diagnostic(
                    message=f"Line exceeds 120 characters ({len(line)})",
                    severity=DiagnosticSeverity.WARNING,
                    line=i,
                    column=120,
                    end_column=len(line)
                ))

            if 'TODO' in line or 'FIXME' in line:
                diagnostics.append(Diagnostic(
                    message="TODO/FIXME comment found",
                    severity=DiagnosticSeverity.INFORMATION,
                    line=i,
                    column=line.find('TODO') if 'TODO' in line else line.find('FIXME'),
                    code="todo-comment"
                ))

        self.diagnostics[uri] = diagnostics

    def _get_completions(
        self,
        content: str,
        position: dict[str, int]
    ) -> list[CompletionItem]:
        """Get completion items."""
        completions = []

        # AI-powered completion suggestions
        completions.append(CompletionItem(
            label="ai.explain",
            kind=CompletionItemKind.SNIPPET,
            detail="Explain selected code",
            documentation="Uses AI to explain the selected code",
            insert_text="# AI Explanation:\n# $0"
        ))

        completions.append(CompletionItem(
            label="ai.refactor",
            kind=CompletionItemKind.SNIPPET,
            detail="Refactor selected code",
            documentation="Uses AI to suggest refactoring"
        ))

        return completions

    def _get_hover_info(
        self,
        content: str,
        position: dict[str, int]
    ) -> Optional[str]:
        """Get hover information."""
        line = position.get("line", 0)
        lines = content.split('\n')

        if 0 <= line < len(lines):
            current_line = lines[line]
            # Simple word extraction
            # In practice, would parse and provide more info
            return f"**Line {line + 1}**\n\n```\n{current_line}\n```"

        return None

    def _get_code_actions(
        self,
        uri: str,
        range_info: dict[str, Any],
        context: dict[str, Any]
    ) -> list[CodeAction]:
        """Get code actions for range."""
        actions = []

        # Diagnostic-based quick fixes
        diagnostics = context.get("diagnostics", [])
        for diag in diagnostics:
            if diag.get("code") == "todo-comment":
                actions.append(CodeAction(
                    title="Resolve TODO with AI",
                    kind="quickfix",
                    command={
                        "command": "ai.resolveTodo",
                        "title": "Resolve TODO",
                        "arguments": [uri, range_info]
                    }
                ))

        # General AI actions
        actions.extend([
            CodeAction(
                title="Explain with AI",
                kind="source",
                command={
                    "command": "ai.explain",
                    "title": "Explain Code",
                    "arguments": [uri, range_info]
                }
            ),
            CodeAction(
                title="Refactor with AI",
                kind="refactor",
                command={
                    "command": "ai.refactor",
                    "title": "Refactor",
                    "arguments": [uri, range_info]
                }
            ),
            CodeAction(
                title="Generate tests with AI",
                kind="source",
                command={
                    "command": "ai.test",
                    "title": "Generate Tests",
                    "arguments": [uri, range_info]
                }
            )
        ])

        return actions

    def get_diagnostics(self, uri: str) -> list[dict[str, Any]]:
        """Get diagnostics for a document."""
        diagnostics = self.diagnostics.get(uri, [])
        return [d.to_lsp() for d in diagnostics]


class SyncManager:
    """Manages real-time sync between IDE and agent suite."""

    def __init__(self) -> None:
        self.subscribers: dict[str, list[Callable]] = {}
        self.event_queue: list[SyncEvent] = []
        self.connection_status: dict[str, bool] = {}

    def subscribe(
        self,
        event_type: str,
        callback: Callable[[SyncEvent], None]
    ) -> str:
        """Subscribe to an event type."""
        if event_type not in self.subscribers:
            self.subscribers[event_type] = []

        subscription_id = hashlib.md5(
            f"{event_type}_{datetime.now()}".encode()
        ).hexdigest()[:8]

        self.subscribers[event_type].append(callback)
        return subscription_id

    def publish(self, event: SyncEvent) -> None:
        """Publish an event to subscribers."""
        self.event_queue.append(event)

        callbacks = self.subscribers.get(event.event_type, [])
        callbacks.extend(self.subscribers.get("*", []))  # Wildcard subscribers

        for callback in callbacks:
            try:
                callback(event)
            except Exception:
                pass  # Log error in production

    def connect(self, client_id: str) -> bool:
        """Register a client connection."""
        self.connection_status[client_id] = True
        return True

    def disconnect(self, client_id: str) -> None:
        """Unregister a client connection."""
        self.connection_status[client_id] = False

    def get_pending_events(
        self,
        since: Optional[datetime] = None,
        event_type: Optional[str] = None
    ) -> list[SyncEvent]:
        """Get pending events."""
        events = self.event_queue

        if since:
            events = [e for e in events if e.timestamp > since]

        if event_type:
            events = [e for e in events if e.event_type == event_type]

        return events


class ConfigurationManager:
    """Manages IDE extension configuration."""

    def __init__(self) -> None:
        self.configs: dict[str, dict[str, Any]] = {}
        self.defaults: dict[str, dict[str, Any]] = {}
        self.listeners: list[Callable] = []

    def register_defaults(self, config_id: str, defaults: dict[str, Any]) -> None:
        """Register default configuration values."""
        self.defaults[config_id] = defaults
        if config_id not in self.configs:
            self.configs[config_id] = defaults.copy()

    def get(self, config_id: str, key: str, default: Any = None) -> Any:
        """Get a configuration value."""
        config = self.configs.get(config_id, {})
        return config.get(key, self.defaults.get(config_id, {}).get(key, default))

    def set(self, config_id: str, key: str, value: Any) -> None:
        """Set a configuration value."""
        if config_id not in self.configs:
            self.configs[config_id] = {}
        old_value = self.configs[config_id].get(key)
        self.configs[config_id][key] = value

        # Notify listeners
        for listener in self.listeners:
            listener(config_id, key, old_value, value)

    def get_all(self, config_id: str) -> dict[str, Any]:
        """Get all configuration for an ID."""
        defaults = self.defaults.get(config_id, {})
        config = self.configs.get(config_id, {})
        return {**defaults, **config}

    def add_listener(self, callback: Callable) -> None:
        """Add a configuration change listener."""
        self.listeners.append(callback)

    def to_vscode_config(self, config_id: str) -> dict[str, Any]:
        """Convert to VS Code configuration schema."""
        defaults = self.defaults.get(config_id, {})
        properties = {}

        for key, value in defaults.items():
            prop: dict[str, Any] = {
                "default": value,
                "description": f"Configuration for {key}"
            }

            if isinstance(value, bool):
                prop["type"] = "boolean"
            elif isinstance(value, int):
                prop["type"] = "integer"
            elif isinstance(value, float):
                prop["type"] = "number"
            elif isinstance(value, list):
                prop["type"] = "array"
            elif isinstance(value, dict):
                prop["type"] = "object"
            else:
                prop["type"] = "string"

            properties[f"{config_id}.{key}"] = prop

        return {
            "title": config_id.replace(".", " ").title(),
            "properties": properties
        }


class IDEIntegrationEngine:
    """
    Main engine for IDE integration.

    Provides framework for integrating AI Agent Suite capabilities
    into IDEs with extensions, LSP support, and real-time sync.
    """

    def __init__(self) -> None:
        self.extensions: dict[str, Extension] = {}
        self.language_server = LanguageServer()
        self.sync_manager = SyncManager()
        self.config_manager = ConfigurationManager()
        self.commands: dict[str, Command] = {}
        self._setup_default_handlers()
        self._setup_default_config()

    def _setup_default_handlers(self) -> None:
        """Setup default LSP handlers."""
        self.language_server.register_handler(
            LSPMethod.INITIALIZE,
            self.language_server.initialize
        )
        self.language_server.register_handler(
            LSPMethod.TEXT_DOCUMENT_DID_OPEN,
            self.language_server.did_open
        )
        self.language_server.register_handler(
            LSPMethod.TEXT_DOCUMENT_DID_CHANGE,
            self.language_server.did_change
        )
        self.language_server.register_handler(
            LSPMethod.TEXT_DOCUMENT_DID_SAVE,
            self.language_server.did_save
        )
        self.language_server.register_handler(
            LSPMethod.TEXT_DOCUMENT_COMPLETION,
            self.language_server.completion
        )
        self.language_server.register_handler(
            LSPMethod.TEXT_DOCUMENT_HOVER,
            self.language_server.hover
        )
        self.language_server.register_handler(
            LSPMethod.TEXT_DOCUMENT_CODE_ACTION,
            self.language_server.code_action
        )

    def _setup_default_config(self) -> None:
        """Setup default configuration."""
        self.config_manager.register_defaults("ai-agent", {
            "enabled": True,
            "autoComplete": True,
            "showDiagnostics": True,
            "serverUrl": "http://localhost:8080",
            "maxCompletions": 10,
            "debounceMs": 300
        })

    def register_command(
        self,
        command_id: str,
        title: str,
        description: str,
        handler: Optional[Callable] = None,
        keybinding: Optional[str] = None
    ) -> Command:
        """Register an IDE command."""
        command = Command(
            command_id=command_id,
            title=title,
            description=description,
            handler=handler,
            keybinding=keybinding
        )

        self.commands[command_id] = command
        return command

    def create_extension(
        self,
        name: str,
        display_name: str,
        description: str,
        version: str,
        publisher: str,
        ide_type: IDEType = IDEType.VSCODE
    ) -> Extension:
        """Create an IDE extension."""
        extension_id = hashlib.md5(f"{publisher}.{name}".encode()).hexdigest()[:12]

        manifest = ExtensionManifest(
            name=name,
            display_name=display_name,
            description=description,
            version=version,
            publisher=publisher,
            commands=list(self.commands.values()),
            configuration=self.config_manager.to_vscode_config("ai-agent")
        )

        extension = Extension(
            extension_id=extension_id,
            manifest=manifest,
            ide_type=ide_type
        )

        self.extensions[extension_id] = extension
        return extension

    def generate_extension_package(self, extension_id: str) -> dict[str, str]:
        """Generate extension package files."""
        extension = self.extensions.get(extension_id)
        if not extension:
            return {}

        files = {}

        # package.json
        files["package.json"] = json.dumps(
            extension.manifest.to_package_json(),
            indent=2
        )

        # Extension entry point
        if extension.ide_type == IDEType.VSCODE:
            files["src/extension.ts"] = self._generate_vscode_extension(extension)

        # README
        files["README.md"] = self._generate_readme(extension)

        return files

    def _generate_vscode_extension(self, extension: Extension) -> str:
        """Generate VS Code extension entry point."""
        commands_code = []
        for cmd in extension.manifest.commands:
            commands_code.append(f'''
    context.subscriptions.push(
        vscode.commands.registerCommand('{cmd.command_id}', async () => {{
            // {cmd.description}
            const editor = vscode.window.activeTextEditor;
            if (editor) {{
                const selection = editor.selection;
                const text = editor.document.getText(selection);
                // Send to AI agent
                vscode.window.showInformationMessage('Processing: {cmd.title}');
            }}
        }})
    );''')

        return f'''import * as vscode from 'vscode';

export function activate(context: vscode.ExtensionContext) {{
    console.log('{extension.manifest.display_name} is now active!');

    // Register commands
    {"".join(commands_code)}

    // Setup language client
    // const client = new LanguageClient(...);
}}

export function deactivate() {{}}
'''

    def _generate_readme(self, extension: Extension) -> str:
        """Generate README for extension."""
        commands_list = "\n".join(
            f"- **{cmd.title}**: {cmd.description}"
            for cmd in extension.manifest.commands
        )

        return f"""# {extension.manifest.display_name}

{extension.manifest.description}

## Features

{commands_list}

## Installation

1. Install from the VS Code marketplace
2. Configure settings as needed
3. Start using AI-powered features!

## Configuration

See extension settings for available options.

## Version

{extension.manifest.version}
"""

    def handle_lsp_message(self, message: str) -> Optional[str]:
        """Handle an LSP message."""
        try:
            lsp_msg = LSPMessage.from_json(message)
            response = self.language_server.handle_message(lsp_msg)
            if response:
                return response.to_json()
        except Exception:
            pass
        return None

    def execute_command(
        self,
        command_id: str,
        context: CommandContext
    ) -> Any:
        """Execute a registered command."""
        command = self.commands.get(command_id)
        if not command or not command.handler:
            return None

        return command.handler(context)

    def publish_event(
        self,
        event_type: str,
        source: str,
        data: dict[str, Any]
    ) -> SyncEvent:
        """Publish a sync event."""
        event_id = hashlib.md5(
            f"{event_type}_{datetime.now()}".encode()
        ).hexdigest()[:8]

        event = SyncEvent(
            event_id=event_id,
            event_type=event_type,
            source=source,
            data=data
        )

        self.sync_manager.publish(event)
        return event

    def get_diagnostics(self, file_uri: str) -> list[dict[str, Any]]:
        """Get diagnostics for a file."""
        return self.language_server.get_diagnostics(file_uri)

    def get_configuration(self, key: str, default: Any = None) -> Any:
        """Get configuration value."""
        return self.config_manager.get("ai-agent", key, default)

    def set_configuration(self, key: str, value: Any) -> None:
        """Set configuration value."""
        self.config_manager.set("ai-agent", key, value)

    def get_extension_stats(self) -> dict[str, Any]:
        """Get extension statistics."""
        return {
            'total_extensions': len(self.extensions),
            'total_commands': len(self.commands),
            'lsp_initialized': self.language_server.initialized,
            'open_documents': len(self.language_server.documents),
            'active_connections': sum(
                1 for v in self.sync_manager.connection_status.values() if v
            )
        }


# Global instance
ide_integration_engine = IDEIntegrationEngine()
