"""
AI Pair Programming Engine
Owner: Dev (Coder Agent)

Context-aware coding assistance with real-time suggestions,
multi-line completions, refactoring, and documentation generation.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Optional
from uuid import uuid4
import ast
import re


class SuggestionType(Enum):
    """Types of code suggestions."""
    COMPLETION = "completion"
    REFACTORING = "refactoring"
    BUG_FIX = "bug_fix"
    DOCUMENTATION = "documentation"
    OPTIMIZATION = "optimization"
    SECURITY = "security"
    STYLE = "style"
    TEST = "test"


class ConfidenceLevel(Enum):
    """Confidence level for suggestions."""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class CodeContext:
    """Context for code analysis."""
    file_path: str
    language: str
    content: str
    cursor_line: int
    cursor_column: int
    selection_start: Optional[tuple[int, int]] = None
    selection_end: Optional[tuple[int, int]] = None
    project_root: Optional[str] = None
    imports: list[str] = field(default_factory=list)
    symbols: list[str] = field(default_factory=list)
    recent_edits: list[dict[str, Any]] = field(default_factory=list)

    def get_current_line(self) -> str:
        """Get the current line of code."""
        lines = self.content.split('\n')
        if 0 <= self.cursor_line < len(lines):
            return lines[self.cursor_line]
        return ""

    def get_context_window(self, lines_before: int = 10, lines_after: int = 5) -> str:
        """Get surrounding context."""
        lines = self.content.split('\n')
        start = max(0, self.cursor_line - lines_before)
        end = min(len(lines), self.cursor_line + lines_after + 1)
        return '\n'.join(lines[start:end])


@dataclass
class CodeSuggestion:
    """A code suggestion from the assistant."""
    id: str
    suggestion_type: SuggestionType
    content: str
    description: str
    confidence: ConfidenceLevel
    start_line: int
    end_line: int
    replacement_text: str
    preview: str
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "type": self.suggestion_type.value,
            "content": self.content,
            "description": self.description,
            "confidence": self.confidence.value,
            "start_line": self.start_line,
            "end_line": self.end_line,
            "preview": self.preview,
        }


@dataclass
class RefactoringSuggestion:
    """A refactoring suggestion."""
    id: str
    name: str
    description: str
    before_code: str
    after_code: str
    affected_files: list[str]
    complexity_reduction: float
    risk_level: str  # low, medium, high
    steps: list[str] = field(default_factory=list)

    def apply(self) -> bool:
        """Apply the refactoring (placeholder)."""
        return True


@dataclass
class CodeExplanation:
    """Explanation of code."""
    code_snippet: str
    summary: str
    detailed_explanation: str
    key_concepts: list[str]
    related_patterns: list[str]
    complexity: str
    suggestions: list[str] = field(default_factory=list)


@dataclass
class InlineDocumentation:
    """Generated inline documentation."""
    function_name: str
    docstring: str
    parameters: list[dict[str, str]]
    returns: dict[str, str]
    raises: list[dict[str, str]]
    examples: list[str]
    format: str = "google"  # google, numpy, sphinx


@dataclass
class BugDetection:
    """Detected bug or potential issue."""
    id: str
    severity: str  # critical, high, medium, low
    bug_type: str
    description: str
    line_number: int
    code_snippet: str
    suggested_fix: str
    confidence: float
    references: list[str] = field(default_factory=list)


@dataclass
class CodeCompletion:
    """Code completion result."""
    id: str
    text: str
    display_text: str
    completion_type: str  # function, variable, class, keyword, snippet
    detail: str
    documentation: str
    insert_text: str
    sort_priority: int
    filter_text: str


class ProjectIndexer:
    """Indexes project files for context-aware suggestions."""

    def __init__(self):
        self.file_index: dict[str, dict[str, Any]] = {}
        self.symbol_table: dict[str, list[dict[str, Any]]] = {}
        self.import_graph: dict[str, list[str]] = {}
        self.last_indexed: Optional[datetime] = None

    def index_file(self, file_path: str, content: str) -> dict[str, Any]:
        """Index a single file."""
        file_info = {
            "path": file_path,
            "language": self._detect_language(file_path),
            "size": len(content),
            "lines": content.count('\n') + 1,
            "symbols": [],
            "imports": [],
            "classes": [],
            "functions": [],
            "indexed_at": datetime.now().isoformat(),
        }

        if file_info["language"] == "python":
            file_info.update(self._index_python(content))

        self.file_index[file_path] = file_info
        self._update_symbol_table(file_path, file_info)
        return file_info

    def _detect_language(self, file_path: str) -> str:
        """Detect programming language from file extension."""
        ext_map = {
            ".py": "python",
            ".js": "javascript",
            ".ts": "typescript",
            ".tsx": "typescript",
            ".jsx": "javascript",
            ".java": "java",
            ".go": "go",
            ".rs": "rust",
            ".rb": "ruby",
            ".php": "php",
            ".cs": "csharp",
            ".cpp": "cpp",
            ".c": "c",
            ".swift": "swift",
            ".kt": "kotlin",
        }
        for ext, lang in ext_map.items():
            if file_path.endswith(ext):
                return lang
        return "unknown"

    def _index_python(self, content: str) -> dict[str, Any]:
        """Index Python-specific elements."""
        result = {
            "imports": [],
            "classes": [],
            "functions": [],
            "symbols": [],
        }

        try:
            tree = ast.parse(content)

            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        result["imports"].append(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    for alias in node.names:
                        result["imports"].append(f"{module}.{alias.name}")
                elif isinstance(node, ast.ClassDef):
                    result["classes"].append({
                        "name": node.name,
                        "line": node.lineno,
                        "methods": [m.name for m in node.body if isinstance(m, ast.FunctionDef)],
                    })
                    result["symbols"].append(node.name)
                elif isinstance(node, ast.FunctionDef):
                    result["functions"].append({
                        "name": node.name,
                        "line": node.lineno,
                        "args": [arg.arg for arg in node.args.args],
                    })
                    result["symbols"].append(node.name)

        except SyntaxError:
            pass

        return result

    def _update_symbol_table(self, file_path: str, file_info: dict[str, Any]) -> None:
        """Update global symbol table."""
        for symbol in file_info.get("symbols", []):
            if symbol not in self.symbol_table:
                self.symbol_table[symbol] = []
            self.symbol_table[symbol].append({
                "file": file_path,
                "type": "class" if any(c["name"] == symbol for c in file_info.get("classes", [])) else "function",
            })

    def find_symbol(self, symbol: str) -> list[dict[str, Any]]:
        """Find all occurrences of a symbol."""
        return self.symbol_table.get(symbol, [])

    def get_file_symbols(self, file_path: str) -> list[str]:
        """Get all symbols defined in a file."""
        file_info = self.file_index.get(file_path, {})
        return file_info.get("symbols", [])

    def search_symbols(self, query: str, limit: int = 20) -> list[dict[str, Any]]:
        """Search for symbols matching query."""
        results = []
        query_lower = query.lower()

        for symbol, locations in self.symbol_table.items():
            if query_lower in symbol.lower():
                for loc in locations:
                    results.append({
                        "symbol": symbol,
                        "file": loc["file"],
                        "type": loc["type"],
                        "score": 1.0 if symbol.lower().startswith(query_lower) else 0.5,
                    })

        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:limit]


class ContextAnalyzer:
    """Analyzes code context for intelligent suggestions."""

    def __init__(self, indexer: ProjectIndexer):
        self.indexer = indexer
        self.pattern_cache: dict[str, list[str]] = {}

    def analyze(self, context: CodeContext) -> dict[str, Any]:
        """Analyze the code context."""
        analysis = {
            "current_scope": self._determine_scope(context),
            "available_symbols": self._get_available_symbols(context),
            "expected_types": self._infer_expected_types(context),
            "patterns": self._detect_patterns(context),
            "completions": self._suggest_completions(context),
        }
        return analysis

    def _determine_scope(self, context: CodeContext) -> dict[str, Any]:
        """Determine current scope (class, function, module)."""
        scope = {
            "type": "module",
            "name": None,
            "class": None,
            "function": None,
        }

        lines = context.content.split('\n')
        indent_level = 0
        current_line = context.get_current_line()
        if current_line:
            indent_level = len(current_line) - len(current_line.lstrip())

        # Walk backwards to find enclosing scope
        for i in range(context.cursor_line - 1, -1, -1):
            line = lines[i]
            line_indent = len(line) - len(line.lstrip())

            if line_indent < indent_level:
                if line.strip().startswith("class "):
                    match = re.match(r'\s*class\s+(\w+)', line)
                    if match:
                        scope["class"] = match.group(1)
                        scope["type"] = "class"
                elif line.strip().startswith("def "):
                    match = re.match(r'\s*def\s+(\w+)', line)
                    if match:
                        scope["function"] = match.group(1)
                        scope["type"] = "function"
                indent_level = line_indent

        return scope

    def _get_available_symbols(self, context: CodeContext) -> list[str]:
        """Get symbols available at current position."""
        symbols = []

        # Add imports
        symbols.extend(context.imports)

        # Add file symbols
        if context.file_path:
            symbols.extend(self.indexer.get_file_symbols(context.file_path))

        # Add local variables (simple heuristic)
        lines = context.content.split('\n')[:context.cursor_line]
        for line in lines:
            match = re.match(r'\s*(\w+)\s*=', line)
            if match:
                symbols.append(match.group(1))

        return list(set(symbols))

    def _infer_expected_types(self, context: CodeContext) -> list[str]:
        """Infer expected types at cursor position."""
        current_line = context.get_current_line()
        expected = []

        # After ":" in function definition
        if re.search(r'def\s+\w+\([^)]*:\s*$', current_line):
            expected.append("type_annotation")

        # After "->" for return type
        if re.search(r'->\s*$', current_line):
            expected.append("return_type")

        # After "=" for assignment
        if re.search(r'=\s*$', current_line):
            expected.append("expression")

        # After "(" for function call
        if re.search(r'\(\s*$', current_line):
            expected.append("argument")

        return expected

    def _detect_patterns(self, context: CodeContext) -> list[str]:
        """Detect code patterns in context."""
        patterns = []
        window = context.get_context_window()

        pattern_checks = [
            (r'for\s+\w+\s+in\s+', "iteration"),
            (r'if\s+.*:', "conditional"),
            (r'try:', "error_handling"),
            (r'class\s+\w+.*:', "class_definition"),
            (r'def\s+\w+\(', "function_definition"),
            (r'with\s+.*:', "context_manager"),
            (r'@\w+', "decorator"),
            (r'async\s+def', "async_function"),
            (r'await\s+', "async_await"),
        ]

        for pattern, name in pattern_checks:
            if re.search(pattern, window):
                patterns.append(name)

        return patterns

    def _suggest_completions(self, context: CodeContext) -> list[str]:
        """Suggest completions based on context."""
        suggestions = []
        current_line = context.get_current_line()

        # Get partial word at cursor
        before_cursor = current_line[:context.cursor_column]
        match = re.search(r'(\w+)$', before_cursor)
        partial = match.group(1) if match else ""

        if partial:
            # Search for matching symbols
            matches = self.indexer.search_symbols(partial)
            suggestions.extend([m["symbol"] for m in matches])

        return suggestions[:10]


class PairProgrammingEngine:
    """Main AI Pair Programming Engine."""

    def __init__(self):
        self.indexer = ProjectIndexer()
        self.analyzer = ContextAnalyzer(self.indexer)
        self.suggestion_history: list[CodeSuggestion] = []
        self.accepted_suggestions: dict[str, int] = {}
        self.rejected_suggestions: dict[str, int] = {}

    def index_project(self, project_root: str, files: list[tuple[str, str]]) -> dict[str, Any]:
        """Index a project for context-aware suggestions."""
        indexed = 0
        for file_path, content in files:
            self.indexer.index_file(file_path, content)
            indexed += 1

        self.indexer.last_indexed = datetime.now()

        return {
            "files_indexed": indexed,
            "total_symbols": len(self.indexer.symbol_table),
            "indexed_at": self.indexer.last_indexed.isoformat(),
        }

    def get_completions(
        self,
        context: CodeContext,
        max_results: int = 10
    ) -> list[CodeCompletion]:
        """Get code completions for current context."""
        analysis = self.analyzer.analyze(context)
        completions = []

        for i, suggestion in enumerate(analysis["completions"][:max_results]):
            symbol_info = self.indexer.find_symbol(suggestion)
            completion = CodeCompletion(
                id=str(uuid4()),
                text=suggestion,
                display_text=suggestion,
                completion_type=symbol_info[0]["type"] if symbol_info else "unknown",
                detail=f"from {symbol_info[0]['file']}" if symbol_info else "",
                documentation="",
                insert_text=suggestion,
                sort_priority=i,
                filter_text=suggestion.lower(),
            )
            completions.append(completion)

        return completions

    def get_suggestions(
        self,
        context: CodeContext,
        suggestion_types: Optional[list[SuggestionType]] = None
    ) -> list[CodeSuggestion]:
        """Get code suggestions for current context."""
        suggestions = []
        analysis = self.analyzer.analyze(context)

        # Generate suggestions based on patterns
        if "function_definition" in analysis["patterns"]:
            suggestions.extend(self._suggest_docstring(context))

        if "error_handling" in analysis["patterns"]:
            suggestions.extend(self._suggest_error_handling(context))

        if "iteration" in analysis["patterns"]:
            suggestions.extend(self._suggest_iteration_improvements(context))

        # Filter by type if specified
        if suggestion_types:
            suggestions = [s for s in suggestions if s.suggestion_type in suggestion_types]

        self.suggestion_history.extend(suggestions)
        return suggestions

    def _suggest_docstring(self, context: CodeContext) -> list[CodeSuggestion]:
        """Suggest docstring for function."""
        suggestions = []
        lines = context.content.split('\n')

        for i, line in enumerate(lines):
            match = re.match(r'\s*def\s+(\w+)\s*\(([^)]*)\)', line)
            if match and i + 1 < len(lines):
                next_line = lines[i + 1].strip()
                if not next_line.startswith('"""') and not next_line.startswith("'''"):
                    func_name = match.group(1)
                    params = match.group(2)

                    docstring = self._generate_docstring(func_name, params)
                    suggestions.append(CodeSuggestion(
                        id=str(uuid4()),
                        suggestion_type=SuggestionType.DOCUMENTATION,
                        content=docstring,
                        description=f"Add docstring for {func_name}",
                        confidence=ConfidenceLevel.HIGH,
                        start_line=i + 1,
                        end_line=i + 1,
                        replacement_text=docstring,
                        preview=docstring[:100] + "...",
                    ))

        return suggestions

    def _generate_docstring(self, func_name: str, params: str) -> str:
        """Generate a docstring for a function."""
        param_list = [p.strip().split(':')[0].strip() for p in params.split(',') if p.strip() and p.strip() != 'self']

        lines = ['    """']
        lines.append(f"    {func_name.replace('_', ' ').title()}.")
        lines.append("")

        if param_list:
            lines.append("    Args:")
            for param in param_list:
                lines.append(f"        {param}: Description of {param}.")
            lines.append("")

        lines.append("    Returns:")
        lines.append("        Description of return value.")
        lines.append('    """')

        return '\n'.join(lines)

    def _suggest_error_handling(self, context: CodeContext) -> list[CodeSuggestion]:
        """Suggest improvements to error handling."""
        suggestions = []
        lines = context.content.split('\n')

        for i, line in enumerate(lines):
            if 'except:' in line or 'except Exception:' in line:
                suggestions.append(CodeSuggestion(
                    id=str(uuid4()),
                    suggestion_type=SuggestionType.BUG_FIX,
                    content="Use specific exception types",
                    description="Bare except or generic Exception catches too broadly",
                    confidence=ConfidenceLevel.HIGH,
                    start_line=i,
                    end_line=i,
                    replacement_text=line.replace('except:', 'except ValueError:').replace('except Exception:', 'except ValueError:'),
                    preview="Consider catching specific exceptions",
                ))

        return suggestions

    def _suggest_iteration_improvements(self, context: CodeContext) -> list[CodeSuggestion]:
        """Suggest improvements to iteration patterns."""
        suggestions = []
        lines = context.content.split('\n')

        for i, line in enumerate(lines):
            # Suggest enumerate for index access
            if re.search(r'for\s+\w+\s+in\s+range\s*\(\s*len\s*\(', line):
                suggestions.append(CodeSuggestion(
                    id=str(uuid4()),
                    suggestion_type=SuggestionType.OPTIMIZATION,
                    content="Use enumerate instead of range(len())",
                    description="More Pythonic iteration with enumerate",
                    confidence=ConfidenceLevel.MEDIUM,
                    start_line=i,
                    end_line=i,
                    replacement_text="# Consider using: for i, item in enumerate(items):",
                    preview="Use enumerate for index+value iteration",
                ))

        return suggestions

    def explain_code(self, code: str, language: str = "python") -> CodeExplanation:
        """Explain a code snippet."""
        # Analyze the code structure
        key_concepts = []
        patterns = []
        suggestions = []

        if language == "python":
            try:
                tree = ast.parse(code)
                for node in ast.walk(tree):
                    if isinstance(node, ast.ClassDef):
                        key_concepts.append(f"Class: {node.name}")
                        patterns.append("object-oriented")
                    elif isinstance(node, ast.FunctionDef):
                        key_concepts.append(f"Function: {node.name}")
                    elif isinstance(node, ast.AsyncFunctionDef):
                        key_concepts.append(f"Async function: {node.name}")
                        patterns.append("asynchronous")
                    elif isinstance(node, ast.ListComp):
                        patterns.append("list comprehension")
                    elif isinstance(node, ast.DictComp):
                        patterns.append("dict comprehension")
            except SyntaxError:
                pass

        # Generate explanation
        line_count = code.count('\n') + 1
        complexity = "simple" if line_count < 20 else "moderate" if line_count < 50 else "complex"

        return CodeExplanation(
            code_snippet=code[:200] + "..." if len(code) > 200 else code,
            summary=f"This {complexity} {language} code contains {len(key_concepts)} main elements.",
            detailed_explanation=f"The code defines {len(key_concepts)} symbols using patterns: {', '.join(set(patterns)) or 'standard'}.",
            key_concepts=key_concepts,
            related_patterns=list(set(patterns)),
            complexity=complexity,
            suggestions=suggestions,
        )

    def generate_documentation(
        self,
        code: str,
        doc_format: str = "google"
    ) -> InlineDocumentation:
        """Generate documentation for code."""
        # Parse function definition
        match = re.search(r'def\s+(\w+)\s*\(([^)]*)\)', code)
        if not match:
            return InlineDocumentation(
                function_name="unknown",
                docstring="",
                parameters=[],
                returns={},
                raises=[],
                examples=[],
            )

        func_name = match.group(1)
        params_str = match.group(2)

        # Parse parameters
        parameters = []
        for param in params_str.split(','):
            param = param.strip()
            if param and param != 'self':
                parts = param.split(':')
                param_name = parts[0].strip()
                param_type = parts[1].strip() if len(parts) > 1 else "Any"
                parameters.append({
                    "name": param_name,
                    "type": param_type,
                    "description": f"The {param_name} parameter.",
                })

        # Generate docstring
        docstring_lines = [f'"""{func_name.replace("_", " ").title()}.']
        docstring_lines.append("")

        if parameters:
            docstring_lines.append("Args:")
            for param in parameters:
                docstring_lines.append(f"    {param['name']} ({param['type']}): {param['description']}")
            docstring_lines.append("")

        docstring_lines.append("Returns:")
        docstring_lines.append("    The result of the operation.")
        docstring_lines.append('"""')

        return InlineDocumentation(
            function_name=func_name,
            docstring='\n'.join(docstring_lines),
            parameters=parameters,
            returns={"type": "Any", "description": "The result of the operation."},
            raises=[],
            examples=[f"{func_name}()  # Example usage"],
            format=doc_format,
        )

    def detect_bugs(self, context: CodeContext) -> list[BugDetection]:
        """Detect potential bugs in code."""
        bugs = []
        lines = context.content.split('\n')

        for i, line in enumerate(lines):
            # Check for common issues
            if '== None' in line:
                bugs.append(BugDetection(
                    id=str(uuid4()),
                    severity="low",
                    bug_type="style",
                    description="Use 'is None' instead of '== None'",
                    line_number=i,
                    code_snippet=line.strip(),
                    suggested_fix=line.replace('== None', 'is None'),
                    confidence=0.95,
                    references=["PEP 8"],
                ))

            if '!= None' in line:
                bugs.append(BugDetection(
                    id=str(uuid4()),
                    severity="low",
                    bug_type="style",
                    description="Use 'is not None' instead of '!= None'",
                    line_number=i,
                    code_snippet=line.strip(),
                    suggested_fix=line.replace('!= None', 'is not None'),
                    confidence=0.95,
                    references=["PEP 8"],
                ))

            # Mutable default argument
            if re.search(r'def\s+\w+\s*\([^)]*=\s*\[\]', line) or re.search(r'def\s+\w+\s*\([^)]*=\s*\{\}', line):
                bugs.append(BugDetection(
                    id=str(uuid4()),
                    severity="high",
                    bug_type="bug",
                    description="Mutable default argument - can lead to unexpected behavior",
                    line_number=i,
                    code_snippet=line.strip(),
                    suggested_fix="Use None as default and initialize inside function",
                    confidence=0.99,
                    references=["Python gotchas"],
                ))

        return bugs

    def get_refactoring_suggestions(self, context: CodeContext) -> list[RefactoringSuggestion]:
        """Get refactoring suggestions for the code."""
        suggestions = []

        # Check for long functions
        lines = context.content.split('\n')
        current_func_start = None
        current_func_name = None

        for i, line in enumerate(lines):
            if re.match(r'\s*def\s+(\w+)', line):
                if current_func_start is not None:
                    func_length = i - current_func_start
                    if func_length > 50:
                        suggestions.append(RefactoringSuggestion(
                            id=str(uuid4()),
                            name="Extract Method",
                            description=f"Function '{current_func_name}' is {func_length} lines - consider breaking it down",
                            before_code=f"# {current_func_name}: {func_length} lines",
                            after_code="# Multiple smaller functions",
                            affected_files=[context.file_path],
                            complexity_reduction=0.3,
                            risk_level="medium",
                            steps=[
                                "Identify logical blocks within the function",
                                "Extract each block to a separate function",
                                "Replace blocks with function calls",
                            ],
                        ))

                match = re.match(r'\s*def\s+(\w+)', line)
                current_func_name = match.group(1) if match else None
                current_func_start = i

        return suggestions

    def accept_suggestion(self, suggestion_id: str) -> bool:
        """Record acceptance of a suggestion."""
        self.accepted_suggestions[suggestion_id] = self.accepted_suggestions.get(suggestion_id, 0) + 1
        return True

    def reject_suggestion(self, suggestion_id: str) -> bool:
        """Record rejection of a suggestion."""
        self.rejected_suggestions[suggestion_id] = self.rejected_suggestions.get(suggestion_id, 0) + 1
        return True

    def get_statistics(self) -> dict[str, Any]:
        """Get usage statistics."""
        total_suggestions = len(self.suggestion_history)
        total_accepted = sum(self.accepted_suggestions.values())
        total_rejected = sum(self.rejected_suggestions.values())

        return {
            "total_suggestions": total_suggestions,
            "accepted": total_accepted,
            "rejected": total_rejected,
            "acceptance_rate": total_accepted / max(total_accepted + total_rejected, 1),
            "indexed_files": len(self.indexer.file_index),
            "indexed_symbols": len(self.indexer.symbol_table),
        }


# Global instance
pair_programming_engine = PairProgrammingEngine()
