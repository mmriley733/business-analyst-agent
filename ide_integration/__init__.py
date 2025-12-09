"""
IDE Integration Framework
Owner: Dev (Coder Agent)

Framework for integrating AI Agent Suite capabilities into IDEs
with extensions, language server protocol support, and real-time sync.
"""

from .engine import (
    IDEIntegrationEngine,
    IDEType,
    Extension,
    ExtensionManifest,
    Command,
    CommandContext,
    LanguageServer,
    LSPMessage,
    LSPMethod,
    DiagnosticSeverity,
    Diagnostic,
    CodeAction,
    CompletionItem,
    CompletionItemKind,
    SyncManager,
    SyncEvent,
    ConfigurationManager,
    ide_integration_engine,
)

__all__ = [
    "IDEIntegrationEngine",
    "IDEType",
    "Extension",
    "ExtensionManifest",
    "Command",
    "CommandContext",
    "LanguageServer",
    "LSPMessage",
    "LSPMethod",
    "DiagnosticSeverity",
    "Diagnostic",
    "CodeAction",
    "CompletionItem",
    "CompletionItemKind",
    "SyncManager",
    "SyncEvent",
    "ConfigurationManager",
    "ide_integration_engine",
]
