"""
Auto-generated API Documentation System
Owner: Docu (Technical Writer Agent)

Documentation that automatically updates when code changes,
with examples generated from tests.
Fulfills Docu's wishlist item for zero documentation drift.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Callable, Tuple
import inspect
import re
import uuid
import ast
import json


class HTTPMethod(Enum):
    """HTTP methods."""
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    PATCH = "PATCH"
    DELETE = "DELETE"
    OPTIONS = "OPTIONS"
    HEAD = "HEAD"


class ParameterLocation(Enum):
    """Where a parameter is located."""
    PATH = "path"
    QUERY = "query"
    HEADER = "header"
    BODY = "body"
    COOKIE = "cookie"


class DataType(Enum):
    """Data types for parameters."""
    STRING = "string"
    INTEGER = "integer"
    NUMBER = "number"
    BOOLEAN = "boolean"
    ARRAY = "array"
    OBJECT = "object"
    FILE = "file"


@dataclass
class Parameter:
    """An API parameter."""
    name: str
    location: ParameterLocation
    data_type: DataType = DataType.STRING
    required: bool = False
    description: str = ""
    default: Any = None
    example: Any = None
    enum: List[Any] = field(default_factory=list)
    schema: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RequestBody:
    """Request body specification."""
    content_type: str = "application/json"
    schema: Dict[str, Any] = field(default_factory=dict)
    example: Any = None
    required: bool = True
    description: str = ""


@dataclass
class Response:
    """API response specification."""
    status_code: int
    description: str = ""
    content_type: str = "application/json"
    schema: Dict[str, Any] = field(default_factory=dict)
    example: Any = None
    headers: Dict[str, str] = field(default_factory=dict)


@dataclass
class Endpoint:
    """An API endpoint."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    path: str = ""
    method: HTTPMethod = HTTPMethod.GET
    summary: str = ""
    description: str = ""

    # Tags for grouping
    tags: List[str] = field(default_factory=list)

    # Parameters
    parameters: List[Parameter] = field(default_factory=list)
    request_body: Optional[RequestBody] = None

    # Responses
    responses: List[Response] = field(default_factory=list)

    # Security
    security: List[str] = field(default_factory=list)

    # Metadata
    deprecated: bool = False
    source_file: str = ""
    source_line: int = 0
    last_updated: datetime = field(default_factory=datetime.now)

    # Examples from tests
    test_examples: List[Dict[str, Any]] = field(default_factory=list)

    def to_openapi(self) -> Dict[str, Any]:
        """Convert to OpenAPI format."""
        spec = {
            "summary": self.summary,
            "description": self.description,
            "tags": self.tags,
            "deprecated": self.deprecated,
        }

        if self.parameters:
            spec["parameters"] = [
                {
                    "name": p.name,
                    "in": p.location.value,
                    "required": p.required,
                    "description": p.description,
                    "schema": {
                        "type": p.data_type.value,
                        **({"default": p.default} if p.default else {}),
                        **({"enum": p.enum} if p.enum else {}),
                    },
                    **({"example": p.example} if p.example else {}),
                }
                for p in self.parameters
            ]

        if self.request_body:
            spec["requestBody"] = {
                "required": self.request_body.required,
                "description": self.request_body.description,
                "content": {
                    self.request_body.content_type: {
                        "schema": self.request_body.schema,
                        **({"example": self.request_body.example} if self.request_body.example else {}),
                    }
                }
            }

        if self.responses:
            spec["responses"] = {}
            for r in self.responses:
                spec["responses"][str(r.status_code)] = {
                    "description": r.description,
                    "content": {
                        r.content_type: {
                            "schema": r.schema,
                            **({"example": r.example} if r.example else {}),
                        }
                    }
                }

        if self.security:
            spec["security"] = [{s: []} for s in self.security]

        return spec


@dataclass
class APIDocumentation:
    """Complete API documentation."""
    title: str = "API Documentation"
    description: str = ""
    version: str = "1.0.0"

    # Server info
    servers: List[Dict[str, str]] = field(default_factory=list)

    # Endpoints
    endpoints: List[Endpoint] = field(default_factory=list)

    # Schemas
    schemas: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    # Security schemes
    security_schemes: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    # Tags
    tags: List[Dict[str, str]] = field(default_factory=list)

    # Metadata
    generated_at: datetime = field(default_factory=datetime.now)
    source_hash: str = ""  # Hash of source code for change detection

    def to_openapi(self) -> Dict[str, Any]:
        """Convert to OpenAPI 3.0 specification."""
        paths = {}
        for endpoint in self.endpoints:
            if endpoint.path not in paths:
                paths[endpoint.path] = {}
            paths[endpoint.path][endpoint.method.value.lower()] = endpoint.to_openapi()

        return {
            "openapi": "3.0.0",
            "info": {
                "title": self.title,
                "description": self.description,
                "version": self.version,
            },
            "servers": self.servers or [{"url": "/api/v1"}],
            "paths": paths,
            "components": {
                "schemas": self.schemas,
                "securitySchemes": self.security_schemes,
            },
            "tags": self.tags,
        }


class CodeAnalyzer:
    """Analyzes code to extract API information."""

    def __init__(self):
        self._route_patterns = [
            # Flask/FastAPI style
            r'@(?:app|router|api)\.(get|post|put|patch|delete|options|head)\(["\']([^"\']+)["\']',
            # Generic decorator
            r'@route\(["\']([^"\']+)["\'](?:,\s*methods=\[(.*?)\])?',
        ]

    def analyze_file(self, filepath: str, content: str) -> List[Endpoint]:
        """Analyze a Python file for API endpoints."""
        endpoints = []

        try:
            tree = ast.parse(content)
        except SyntaxError:
            return endpoints

        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                endpoint = self._analyze_function(node, filepath, content)
                if endpoint:
                    endpoints.append(endpoint)

        return endpoints

    def _analyze_function(
        self,
        node: ast.FunctionDef,
        filepath: str,
        content: str,
    ) -> Optional[Endpoint]:
        """Analyze a function definition for API info."""
        # Check for route decorators
        route_info = self._extract_route_info(node)
        if not route_info:
            return None

        path, method = route_info

        # Extract docstring
        docstring = ast.get_docstring(node) or ""
        summary, description = self._parse_docstring(docstring)

        # Extract parameters
        parameters = self._extract_parameters(node, docstring)

        # Extract return type / responses
        responses = self._extract_responses(node, docstring)

        return Endpoint(
            path=path,
            method=HTTPMethod(method.upper()),
            summary=summary or node.name.replace("_", " ").title(),
            description=description,
            parameters=parameters,
            responses=responses,
            source_file=filepath,
            source_line=node.lineno,
        )

    def _extract_route_info(self, node: ast.FunctionDef) -> Optional[Tuple[str, str]]:
        """Extract route path and method from decorators."""
        for decorator in node.decorator_list:
            if isinstance(decorator, ast.Call):
                if isinstance(decorator.func, ast.Attribute):
                    method = decorator.func.attr.upper()
                    if method in [m.value for m in HTTPMethod]:
                        # Get path from first argument
                        if decorator.args:
                            if isinstance(decorator.args[0], ast.Constant):
                                return (decorator.args[0].value, method)

                elif isinstance(decorator.func, ast.Name):
                    if decorator.func.id == "route":
                        # Extract path
                        path = ""
                        method = "GET"
                        if decorator.args and isinstance(decorator.args[0], ast.Constant):
                            path = decorator.args[0].value
                        for kw in decorator.keywords:
                            if kw.arg == "methods" and isinstance(kw.value, ast.List):
                                if kw.value.elts:
                                    method = ast.literal_eval(kw.value.elts[0])
                        if path:
                            return (path, method)

        return None

    def _parse_docstring(self, docstring: str) -> Tuple[str, str]:
        """Parse docstring into summary and description."""
        if not docstring:
            return "", ""

        lines = docstring.strip().split("\n")
        summary = lines[0].strip()

        description = ""
        if len(lines) > 1:
            description = "\n".join(lines[1:]).strip()

        return summary, description

    def _extract_parameters(
        self,
        node: ast.FunctionDef,
        docstring: str,
    ) -> List[Parameter]:
        """Extract parameters from function signature and docstring."""
        parameters = []

        # From function arguments
        for arg in node.args.args:
            if arg.arg in ("self", "cls", "request"):
                continue

            param = Parameter(
                name=arg.arg,
                location=ParameterLocation.QUERY,  # Default
                data_type=self._infer_type(arg.annotation),
            )

            # Check if it's a path parameter
            if "{" + arg.arg + "}" in node.name or arg.arg + "_id" in node.name:
                param.location = ParameterLocation.PATH
                param.required = True

            parameters.append(param)

        # From docstring (Args section)
        args_match = re.search(r'Args?:\s*\n((?:\s+\w+.*\n)+)', docstring)
        if args_match:
            for line in args_match.group(1).split("\n"):
                match = re.match(r'\s+(\w+)(?:\s*\((\w+)\))?:\s*(.*)', line)
                if match:
                    name, type_hint, desc = match.groups()
                    # Update existing or add new
                    found = False
                    for p in parameters:
                        if p.name == name:
                            p.description = desc
                            if type_hint:
                                p.data_type = self._type_from_string(type_hint)
                            found = True
                            break
                    if not found:
                        parameters.append(Parameter(
                            name=name,
                            location=ParameterLocation.QUERY,
                            description=desc,
                            data_type=self._type_from_string(type_hint) if type_hint else DataType.STRING,
                        ))

        return parameters

    def _extract_responses(
        self,
        node: ast.FunctionDef,
        docstring: str,
    ) -> List[Response]:
        """Extract response information."""
        responses = []

        # Default success response
        responses.append(Response(
            status_code=200,
            description="Successful response",
        ))

        # From docstring (Returns section)
        returns_match = re.search(r'Returns?:\s*\n?(.*?)(?:\n\s*\n|$)', docstring, re.DOTALL)
        if returns_match:
            responses[0].description = returns_match.group(1).strip()

        # From docstring (Raises section for error responses)
        raises_match = re.search(r'Raises?:\s*\n((?:\s+\w+.*\n?)+)', docstring)
        if raises_match:
            for line in raises_match.group(1).split("\n"):
                if "404" in line or "NotFound" in line:
                    responses.append(Response(status_code=404, description="Not found"))
                elif "400" in line or "BadRequest" in line:
                    responses.append(Response(status_code=400, description="Bad request"))
                elif "401" in line or "Unauthorized" in line:
                    responses.append(Response(status_code=401, description="Unauthorized"))
                elif "403" in line or "Forbidden" in line:
                    responses.append(Response(status_code=403, description="Forbidden"))

        return responses

    def _infer_type(self, annotation) -> DataType:
        """Infer DataType from type annotation."""
        if annotation is None:
            return DataType.STRING

        if isinstance(annotation, ast.Name):
            name = annotation.id.lower()
            if name in ("int", "integer"):
                return DataType.INTEGER
            elif name in ("float", "number", "decimal"):
                return DataType.NUMBER
            elif name in ("bool", "boolean"):
                return DataType.BOOLEAN
            elif name in ("list", "array"):
                return DataType.ARRAY
            elif name in ("dict", "object"):
                return DataType.OBJECT

        return DataType.STRING

    def _type_from_string(self, type_str: str) -> DataType:
        """Convert type string to DataType."""
        type_lower = type_str.lower()
        if type_lower in ("int", "integer"):
            return DataType.INTEGER
        elif type_lower in ("float", "number", "decimal"):
            return DataType.NUMBER
        elif type_lower in ("bool", "boolean"):
            return DataType.BOOLEAN
        elif type_lower in ("list", "array"):
            return DataType.ARRAY
        elif type_lower in ("dict", "object"):
            return DataType.OBJECT
        return DataType.STRING


class TestExampleExtractor:
    """Extracts examples from test files."""

    def extract_from_test(self, test_content: str) -> List[Dict[str, Any]]:
        """Extract API examples from test content."""
        examples = []

        # Look for HTTP client calls
        patterns = [
            # pytest/requests style
            r'client\.(get|post|put|patch|delete)\(["\']([^"\']+)["\'](?:,\s*(?:json|data)=(\{[^}]+\}))?',
            # aiohttp style
            r'session\.(get|post|put|patch|delete)\(["\']([^"\']+)["\']',
        ]

        for pattern in patterns:
            for match in re.finditer(pattern, test_content, re.MULTILINE):
                method = match.group(1).upper()
                path = match.group(2)
                body = match.group(3) if len(match.groups()) > 2 else None

                example = {
                    "method": method,
                    "path": path,
                    "request_body": body,
                    "source": "test",
                }

                # Try to find assertion for response
                after_match = test_content[match.end():match.end() + 500]
                status_match = re.search(r'assert.*?status.*?(\d{3})', after_match)
                if status_match:
                    example["expected_status"] = int(status_match.group(1))

                examples.append(example)

        return examples


class AutoAPIDocGenerator:
    """
    Automatic API documentation generator.

    Features:
    - Parses code to extract API endpoints
    - Extracts examples from tests
    - Generates OpenAPI specifications
    - Detects documentation drift
    """

    def __init__(self):
        self.analyzer = CodeAnalyzer()
        self.test_extractor = TestExampleExtractor()
        self._documentation: Optional[APIDocumentation] = None
        self._source_files: Dict[str, str] = {}  # filepath -> hash

    def scan_codebase(
        self,
        source_files: Dict[str, str],  # filepath -> content
        test_files: Dict[str, str] = None,  # filepath -> content
    ) -> APIDocumentation:
        """Scan codebase and generate documentation."""
        endpoints = []

        # Analyze source files
        for filepath, content in source_files.items():
            file_endpoints = self.analyzer.analyze_file(filepath, content)
            endpoints.extend(file_endpoints)

        # Extract examples from tests
        if test_files:
            test_examples = []
            for filepath, content in test_files.items():
                examples = self.test_extractor.extract_from_test(content)
                test_examples.extend(examples)

            # Match examples to endpoints
            for endpoint in endpoints:
                for example in test_examples:
                    if self._path_matches(endpoint.path, example["path"]) and \
                       endpoint.method.value == example["method"]:
                        endpoint.test_examples.append(example)

        # Create documentation
        self._documentation = APIDocumentation(
            endpoints=endpoints,
            generated_at=datetime.now(),
        )

        return self._documentation

    def _path_matches(self, endpoint_path: str, test_path: str) -> bool:
        """Check if test path matches endpoint path (with path params)."""
        # Convert endpoint path params to regex
        pattern = re.sub(r'\{(\w+)\}', r'[^/]+', endpoint_path)
        return bool(re.match(f"^{pattern}$", test_path))

    def generate_openapi(self) -> Dict[str, Any]:
        """Generate OpenAPI specification."""
        if not self._documentation:
            return {}
        return self._documentation.to_openapi()

    def generate_markdown(self) -> str:
        """Generate Markdown documentation."""
        if not self._documentation:
            return ""

        lines = [
            f"# {self._documentation.title}",
            "",
            self._documentation.description,
            "",
            f"**Version:** {self._documentation.version}",
            f"**Generated:** {self._documentation.generated_at.isoformat()}",
            "",
            "---",
            "",
            "## Endpoints",
            "",
        ]

        # Group by tags
        tagged: Dict[str, List[Endpoint]] = {}
        for endpoint in self._documentation.endpoints:
            tag = endpoint.tags[0] if endpoint.tags else "Other"
            if tag not in tagged:
                tagged[tag] = []
            tagged[tag].append(endpoint)

        for tag, endpoints in tagged.items():
            lines.append(f"### {tag}")
            lines.append("")

            for endpoint in endpoints:
                lines.append(f"#### {endpoint.method.value} {endpoint.path}")
                lines.append("")
                lines.append(endpoint.summary)
                lines.append("")

                if endpoint.description:
                    lines.append(endpoint.description)
                    lines.append("")

                if endpoint.parameters:
                    lines.append("**Parameters:**")
                    lines.append("")
                    lines.append("| Name | Location | Type | Required | Description |")
                    lines.append("|------|----------|------|----------|-------------|")
                    for p in endpoint.parameters:
                        lines.append(
                            f"| {p.name} | {p.location.value} | {p.data_type.value} | "
                            f"{'Yes' if p.required else 'No'} | {p.description} |"
                        )
                    lines.append("")

                if endpoint.request_body:
                    lines.append("**Request Body:**")
                    lines.append("")
                    lines.append(f"Content-Type: `{endpoint.request_body.content_type}`")
                    lines.append("")
                    if endpoint.request_body.example:
                        lines.append("```json")
                        lines.append(json.dumps(endpoint.request_body.example, indent=2))
                        lines.append("```")
                        lines.append("")

                if endpoint.responses:
                    lines.append("**Responses:**")
                    lines.append("")
                    for r in endpoint.responses:
                        lines.append(f"- **{r.status_code}**: {r.description}")
                        if r.example:
                            lines.append("  ```json")
                            lines.append(f"  {json.dumps(r.example, indent=2)}")
                            lines.append("  ```")
                    lines.append("")

                if endpoint.test_examples:
                    lines.append("**Examples from Tests:**")
                    lines.append("")
                    for ex in endpoint.test_examples[:2]:
                        lines.append(f"- `{ex['method']} {ex['path']}`")
                        if ex.get("expected_status"):
                            lines.append(f"  - Expected: {ex['expected_status']}")
                    lines.append("")

                lines.append("---")
                lines.append("")

        return "\n".join(lines)

    def check_drift(
        self,
        source_files: Dict[str, str],
    ) -> List[Dict[str, Any]]:
        """Check for documentation drift."""
        drift_issues = []

        if not self._documentation:
            return drift_issues

        # Re-scan and compare
        current_endpoints = []
        for filepath, content in source_files.items():
            file_endpoints = self.analyzer.analyze_file(filepath, content)
            current_endpoints.extend(file_endpoints)

        # Find new endpoints (not documented)
        documented_paths = {(e.path, e.method) for e in self._documentation.endpoints}
        current_paths = {(e.path, e.method) for e in current_endpoints}

        new_paths = current_paths - documented_paths
        for path, method in new_paths:
            drift_issues.append({
                "type": "new_endpoint",
                "severity": "warning",
                "message": f"New endpoint not in documentation: {method.value} {path}",
            })

        removed_paths = documented_paths - current_paths
        for path, method in removed_paths:
            drift_issues.append({
                "type": "removed_endpoint",
                "severity": "error",
                "message": f"Documented endpoint no longer exists: {method.value} {path}",
            })

        return drift_issues

    def register_endpoint(
        self,
        path: str,
        method: HTTPMethod,
        summary: str,
        description: str = "",
        parameters: List[Parameter] = None,
        request_body: RequestBody = None,
        responses: List[Response] = None,
        tags: List[str] = None,
    ) -> Endpoint:
        """Manually register an endpoint."""
        endpoint = Endpoint(
            path=path,
            method=method,
            summary=summary,
            description=description,
            parameters=parameters or [],
            request_body=request_body,
            responses=responses or [Response(status_code=200, description="Success")],
            tags=tags or [],
        )

        if not self._documentation:
            self._documentation = APIDocumentation()

        self._documentation.endpoints.append(endpoint)
        return endpoint

    def add_schema(self, name: str, schema: Dict[str, Any]):
        """Add a reusable schema."""
        if not self._documentation:
            self._documentation = APIDocumentation()
        self._documentation.schemas[name] = schema

    def set_info(
        self,
        title: str = None,
        description: str = None,
        version: str = None,
    ):
        """Set documentation info."""
        if not self._documentation:
            self._documentation = APIDocumentation()

        if title:
            self._documentation.title = title
        if description:
            self._documentation.description = description
        if version:
            self._documentation.version = version

    def get_statistics(self) -> Dict[str, Any]:
        """Get documentation statistics."""
        if not self._documentation:
            return {"status": "not_generated"}

        endpoints = self._documentation.endpoints
        documented_count = len([e for e in endpoints if e.description])
        with_examples = len([e for e in endpoints if e.test_examples])

        return {
            "total_endpoints": len(endpoints),
            "documented_endpoints": documented_count,
            "documentation_coverage": f"{documented_count / len(endpoints) * 100:.1f}%" if endpoints else "0%",
            "endpoints_with_test_examples": with_examples,
            "test_coverage": f"{with_examples / len(endpoints) * 100:.1f}%" if endpoints else "0%",
            "generated_at": self._documentation.generated_at.isoformat(),
            "by_method": {
                method.value: len([e for e in endpoints if e.method == method])
                for method in HTTPMethod
            },
        }


# Decorator for auto-documenting endpoints
def document(
    summary: str,
    description: str = "",
    tags: List[str] = None,
    responses: Dict[int, str] = None,
):
    """Decorator to add documentation to an endpoint."""
    def decorator(func):
        func._api_docs = {
            "summary": summary,
            "description": description,
            "tags": tags or [],
            "responses": responses or {200: "Success"},
        }
        return func
    return decorator


# Global instance for Docu
auto_api_docs = AutoAPIDocGenerator()
