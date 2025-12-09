"""
Plugin Sandbox
Owner: Dev (Coder Agent)

Provides security isolation for plugins.
"""

import ast
import builtins
import sys
from typing import Any, Callable, Dict, List, Optional, Set
import logging

logger = logging.getLogger(__name__)


class PluginSecurityError(Exception):
    """Security violation in plugin code."""
    pass


class PluginSandbox:
    """
    Security sandbox for plugin execution.

    Features:
    - Restricted builtins
    - Import control
    - Resource limits
    - Code analysis
    """

    # Allowed builtin functions
    ALLOWED_BUILTINS = {
        # Basic types
        "True", "False", "None",
        "int", "float", "str", "bool", "bytes",
        "list", "dict", "set", "tuple", "frozenset",
        # Basic functions
        "len", "range", "enumerate", "zip", "map", "filter",
        "sorted", "reversed", "min", "max", "sum", "abs",
        "all", "any", "isinstance", "issubclass", "type",
        "hasattr", "getattr", "setattr", "delattr",
        "iter", "next", "print", "repr", "str", "format",
        "round", "divmod", "pow",
        # Exceptions
        "Exception", "ValueError", "TypeError", "KeyError",
        "IndexError", "RuntimeError", "AttributeError",
    }

    # Forbidden module imports
    FORBIDDEN_MODULES = {
        "os", "subprocess", "sys", "shutil",
        "socket", "ctypes", "multiprocessing",
        "__builtins__", "builtins",
        "importlib", "imp", "code", "codeop",
        "pickle", "marshal", "shelve",
    }

    # Allowed modules
    ALLOWED_MODULES = {
        "json", "re", "datetime", "collections",
        "itertools", "functools", "typing",
        "dataclasses", "enum", "abc",
        "asyncio", "logging", "uuid",
        "math", "random", "string",
        "urllib.parse", "base64", "hashlib",
    }

    def __init__(
        self,
        permissions: Optional[List[str]] = None,
        max_memory_mb: int = 100,
        max_cpu_seconds: int = 30,
    ):
        """
        Initialize sandbox.

        Args:
            permissions: List of additional permissions
            max_memory_mb: Maximum memory usage in MB
            max_cpu_seconds: Maximum CPU time in seconds
        """
        self.permissions = set(permissions or [])
        self.max_memory_mb = max_memory_mb
        self.max_cpu_seconds = max_cpu_seconds

    def create_restricted_globals(self) -> Dict[str, Any]:
        """Create a restricted globals dict for code execution."""
        restricted = {}

        # Add allowed builtins
        for name in self.ALLOWED_BUILTINS:
            if hasattr(builtins, name):
                restricted[name] = getattr(builtins, name)

        # Custom import function
        restricted["__import__"] = self._restricted_import
        restricted["__builtins__"] = restricted

        return restricted

    def _restricted_import(
        self,
        name: str,
        globals: Dict = None,
        locals: Dict = None,
        fromlist: tuple = (),
        level: int = 0,
    ):
        """Restricted import function."""
        # Get base module name
        base_module = name.split(".")[0]

        # Check forbidden
        if base_module in self.FORBIDDEN_MODULES:
            raise PluginSecurityError(f"Import not allowed: {name}")

        # Check allowed
        if name not in self.ALLOWED_MODULES and base_module not in self.ALLOWED_MODULES:
            # Check if permission granted
            if f"import:{name}" not in self.permissions:
                raise PluginSecurityError(f"Import not allowed: {name}")

        return __import__(name, globals, locals, fromlist, level)

    def analyze_code(self, code: str) -> tuple[bool, List[str]]:
        """
        Analyze code for security issues.

        Args:
            code: Python source code

        Returns:
            Tuple of (is_safe, list_of_issues)
        """
        issues = []

        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            return False, [f"Syntax error: {e}"]

        analyzer = CodeAnalyzer(
            forbidden_modules=self.FORBIDDEN_MODULES,
            permissions=self.permissions,
        )
        analyzer.visit(tree)

        issues.extend(analyzer.issues)

        return len(issues) == 0, issues

    def execute(
        self,
        code: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Execute code in sandbox.

        Args:
            code: Python code to execute
            context: Additional context to inject

        Returns:
            Execution result dict
        """
        # Analyze code first
        is_safe, issues = self.analyze_code(code)
        if not is_safe:
            raise PluginSecurityError(f"Unsafe code: {issues}")

        # Create restricted environment
        globals_dict = self.create_restricted_globals()
        if context:
            globals_dict.update(context)

        # Execute
        try:
            exec(compile(code, "<plugin>", "exec"), globals_dict)
            return {"success": True, "result": globals_dict.get("result")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def execute_async(
        self,
        func: Callable,
        *args,
        timeout: Optional[float] = None,
        **kwargs,
    ) -> Any:
        """
        Execute an async function with timeout.

        Args:
            func: Async function to execute
            *args: Function arguments
            timeout: Timeout in seconds
            **kwargs: Function keyword arguments

        Returns:
            Function result
        """
        import asyncio

        timeout = timeout or self.max_cpu_seconds

        try:
            return await asyncio.wait_for(
                func(*args, **kwargs),
                timeout=timeout,
            )
        except asyncio.TimeoutError:
            raise PluginSecurityError(
                f"Execution timeout ({timeout}s)"
            )


class CodeAnalyzer(ast.NodeVisitor):
    """
    AST visitor for security analysis.

    Detects potentially dangerous code patterns.
    """

    def __init__(
        self,
        forbidden_modules: Set[str],
        permissions: Set[str],
    ):
        self.forbidden_modules = forbidden_modules
        self.permissions = permissions
        self.issues: List[str] = []

    def visit_Import(self, node: ast.Import):
        """Check import statements."""
        for alias in node.names:
            base = alias.name.split(".")[0]
            if base in self.forbidden_modules:
                self.issues.append(f"Forbidden import: {alias.name}")
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom):
        """Check from...import statements."""
        if node.module:
            base = node.module.split(".")[0]
            if base in self.forbidden_modules:
                self.issues.append(f"Forbidden import: {node.module}")
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call):
        """Check function calls."""
        # Check for eval/exec
        if isinstance(node.func, ast.Name):
            if node.func.id in ("eval", "exec", "compile"):
                self.issues.append(f"Dangerous function: {node.func.id}")

        # Check for __builtins__ access
        if isinstance(node.func, ast.Attribute):
            if node.func.attr.startswith("__"):
                self.issues.append(f"Dunder access: {node.func.attr}")

        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute):
        """Check attribute access."""
        # Check for dangerous attributes
        dangerous = {"__code__", "__globals__", "__closure__", "__class__"}
        if node.attr in dangerous:
            self.issues.append(f"Dangerous attribute: {node.attr}")
        self.generic_visit(node)

    def visit_Subscript(self, node: ast.Subscript):
        """Check subscript access."""
        # Check for __builtins__ access via dict
        if isinstance(node.slice, ast.Constant):
            if isinstance(node.slice.value, str):
                if node.slice.value.startswith("__"):
                    self.issues.append(
                        f"Suspicious subscript: {node.slice.value}"
                    )
        self.generic_visit(node)
