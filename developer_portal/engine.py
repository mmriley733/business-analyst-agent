"""
Developer Portal Enhancement Engine
Owner: Docu (Documentation Agent)

Enhanced developer portal with API documentation, interactive examples,
SDK generation, and developer experience improvements.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional
import hashlib
import json
import re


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
    """API parameter locations."""
    PATH = "path"
    QUERY = "query"
    HEADER = "header"
    BODY = "body"
    COOKIE = "cookie"


class SDKLanguage(Enum):
    """Supported SDK languages."""
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
    GO = "go"
    JAVA = "java"
    RUBY = "ruby"
    PHP = "php"
    CSHARP = "csharp"
    RUST = "rust"
    SWIFT = "swift"
    KOTLIN = "kotlin"


@dataclass
class APIParameter:
    """API endpoint parameter."""
    name: str
    location: ParameterLocation
    param_type: str
    description: str = ""
    required: bool = False
    default: Optional[Any] = None
    example: Optional[Any] = None
    enum_values: list[str] = field(default_factory=list)

    def to_openapi(self) -> dict[str, Any]:
        """Convert to OpenAPI parameter format."""
        schema: dict[str, Any] = {"type": self.param_type}
        if self.enum_values:
            schema["enum"] = self.enum_values
        if self.default is not None:
            schema["default"] = self.default
        if self.example is not None:
            schema["example"] = self.example

        return {
            "name": self.name,
            "in": self.location.value,
            "description": self.description,
            "required": self.required,
            "schema": schema
        }


@dataclass
class APIResponse:
    """API response definition."""
    status_code: int
    description: str
    content_type: str = "application/json"
    schema: Optional[dict[str, Any]] = None
    example: Optional[Any] = None
    headers: dict[str, str] = field(default_factory=dict)

    def to_openapi(self) -> dict[str, Any]:
        """Convert to OpenAPI response format."""
        response: dict[str, Any] = {
            "description": self.description
        }

        if self.schema or self.example:
            content: dict[str, Any] = {}
            if self.schema:
                content["schema"] = self.schema
            if self.example:
                content["example"] = self.example
            response["content"] = {self.content_type: content}

        if self.headers:
            response["headers"] = {
                name: {"description": desc, "schema": {"type": "string"}}
                for name, desc in self.headers.items()
            }

        return response


@dataclass
class APIExample:
    """Interactive API example."""
    example_id: str
    title: str
    description: str
    request: dict[str, Any]
    response: dict[str, Any]
    language: str = "curl"
    tags: list[str] = field(default_factory=list)

    def to_curl(self, base_url: str) -> str:
        """Generate curl command."""
        method = self.request.get('method', 'GET')
        path = self.request.get('path', '')
        headers = self.request.get('headers', {})
        body = self.request.get('body')

        cmd = f"curl -X {method} '{base_url}{path}'"

        for key, value in headers.items():
            cmd += f" \\\n  -H '{key}: {value}'"

        if body:
            cmd += f" \\\n  -d '{json.dumps(body)}'"

        return cmd

    def to_python(self, base_url: str) -> str:
        """Generate Python requests code."""
        method = self.request.get('method', 'GET').lower()
        path = self.request.get('path', '')
        headers = self.request.get('headers', {})
        body = self.request.get('body')

        code = ["import requests", ""]
        code.append(f'url = "{base_url}{path}"')

        if headers:
            code.append(f"headers = {json.dumps(headers, indent=4)}")
        else:
            code.append("headers = {}")

        if body:
            code.append(f"data = {json.dumps(body, indent=4)}")
            code.append(f"response = requests.{method}(url, headers=headers, json=data)")
        else:
            code.append(f"response = requests.{method}(url, headers=headers)")

        code.append("print(response.json())")

        return "\n".join(code)

    def to_javascript(self, base_url: str) -> str:
        """Generate JavaScript fetch code."""
        method = self.request.get('method', 'GET')
        path = self.request.get('path', '')
        headers = self.request.get('headers', {})
        body = self.request.get('body')

        code = [f'const url = "{base_url}{path}";', ""]
        code.append("const options = {")
        code.append(f'  method: "{method}",')
        code.append(f"  headers: {json.dumps(headers, indent=4).replace(chr(10), chr(10) + '  ')},")

        if body:
            code.append(f"  body: JSON.stringify({json.dumps(body)})")
        code.append("};")
        code.append("")
        code.append("fetch(url, options)")
        code.append("  .then(response => response.json())")
        code.append("  .then(data => console.log(data))")
        code.append("  .catch(error => console.error('Error:', error));")

        return "\n".join(code)


@dataclass
class APISchema:
    """API schema/model definition."""
    schema_id: str
    name: str
    description: str
    properties: dict[str, dict[str, Any]] = field(default_factory=dict)
    required: list[str] = field(default_factory=list)
    example: Optional[dict[str, Any]] = None

    def to_openapi(self) -> dict[str, Any]:
        """Convert to OpenAPI schema format."""
        schema: dict[str, Any] = {
            "type": "object",
            "description": self.description,
            "properties": self.properties
        }
        if self.required:
            schema["required"] = self.required
        if self.example:
            schema["example"] = self.example
        return schema

    def to_typescript(self) -> str:
        """Generate TypeScript interface."""
        lines = [f"interface {self.name} {{"]

        for prop_name, prop_def in self.properties.items():
            prop_type = self._ts_type(prop_def.get('type', 'any'))
            optional = "?" if prop_name not in self.required else ""
            desc = prop_def.get('description', '')
            if desc:
                lines.append(f"  /** {desc} */")
            lines.append(f"  {prop_name}{optional}: {prop_type};")

        lines.append("}")
        return "\n".join(lines)

    def _ts_type(self, json_type: str) -> str:
        """Convert JSON type to TypeScript type."""
        type_map = {
            'string': 'string',
            'integer': 'number',
            'number': 'number',
            'boolean': 'boolean',
            'array': 'any[]',
            'object': 'Record<string, any>'
        }
        return type_map.get(json_type, 'any')


@dataclass
class APIEndpoint:
    """API endpoint definition."""
    endpoint_id: str
    path: str
    method: HTTPMethod
    summary: str
    description: str = ""
    tags: list[str] = field(default_factory=list)
    parameters: list[APIParameter] = field(default_factory=list)
    request_body: Optional[APISchema] = None
    responses: list[APIResponse] = field(default_factory=list)
    examples: list[APIExample] = field(default_factory=list)
    deprecated: bool = False
    auth_required: bool = True
    rate_limit: Optional[str] = None

    def to_openapi(self) -> dict[str, Any]:
        """Convert to OpenAPI operation format."""
        operation: dict[str, Any] = {
            "summary": self.summary,
            "description": self.description,
            "operationId": self.endpoint_id,
            "tags": self.tags,
            "deprecated": self.deprecated
        }

        if self.parameters:
            operation["parameters"] = [p.to_openapi() for p in self.parameters]

        if self.request_body:
            operation["requestBody"] = {
                "content": {
                    "application/json": {
                        "schema": self.request_body.to_openapi()
                    }
                }
            }

        if self.responses:
            operation["responses"] = {
                str(r.status_code): r.to_openapi()
                for r in self.responses
            }
        else:
            operation["responses"] = {"200": {"description": "Success"}}

        if self.auth_required:
            operation["security"] = [{"bearerAuth": []}]

        return operation


@dataclass
class DeveloperGuide:
    """Developer guide/tutorial."""
    guide_id: str
    title: str
    description: str
    content: str
    order: int = 0
    category: str = "getting-started"
    estimated_time: str = "5 min"
    prerequisites: list[str] = field(default_factory=list)
    next_guides: list[str] = field(default_factory=list)

    def to_html(self) -> str:
        """Convert guide to HTML."""
        html = [
            f"<article class='guide' id='{self.guide_id}'>",
            f"  <h1>{self.title}</h1>",
            f"  <p class='description'>{self.description}</p>",
            f"  <span class='time'>Estimated time: {self.estimated_time}</span>"
        ]

        if self.prerequisites:
            html.append("  <div class='prerequisites'>")
            html.append("    <h3>Prerequisites</h3>")
            html.append("    <ul>")
            for prereq in self.prerequisites:
                html.append(f"      <li>{prereq}</li>")
            html.append("    </ul>")
            html.append("  </div>")

        html.append(f"  <div class='content'>{self.content}</div>")

        if self.next_guides:
            html.append("  <div class='next-steps'>")
            html.append("    <h3>Next Steps</h3>")
            html.append("    <ul>")
            for guide in self.next_guides:
                html.append(f"      <li><a href='#{guide}'>{guide}</a></li>")
            html.append("    </ul>")
            html.append("  </div>")

        html.append("</article>")
        return "\n".join(html)


@dataclass
class Changelog:
    """API changelog entry."""
    version: str
    date: datetime
    changes: list[dict[str, str]] = field(default_factory=list)
    breaking: bool = False

    def add_change(
        self,
        change_type: str,
        description: str,
        endpoint: Optional[str] = None
    ) -> None:
        """Add a change entry."""
        self.changes.append({
            'type': change_type,
            'description': description,
            'endpoint': endpoint or ''
        })

    def to_markdown(self) -> str:
        """Convert to Markdown."""
        lines = [
            f"## {self.version} ({self.date.strftime('%Y-%m-%d')})",
            ""
        ]

        if self.breaking:
            lines.append("**Breaking Changes**")
            lines.append("")

        # Group by type
        by_type: dict[str, list[dict]] = {}
        for change in self.changes:
            ct = change['type']
            if ct not in by_type:
                by_type[ct] = []
            by_type[ct].append(change)

        type_labels = {
            'added': 'Added',
            'changed': 'Changed',
            'deprecated': 'Deprecated',
            'removed': 'Removed',
            'fixed': 'Fixed',
            'security': 'Security'
        }

        for change_type, changes in by_type.items():
            label = type_labels.get(change_type, change_type.title())
            lines.append(f"### {label}")
            lines.append("")
            for change in changes:
                endpoint = f" (`{change['endpoint']}`)" if change['endpoint'] else ""
                lines.append(f"- {change['description']}{endpoint}")
            lines.append("")

        return "\n".join(lines)


class SDKGenerator:
    """Generates SDKs from API definitions."""

    def __init__(self) -> None:
        self.templates: dict[SDKLanguage, dict[str, str]] = {}
        self._load_templates()

    def _load_templates(self) -> None:
        """Load SDK templates."""
        # Python template
        self.templates[SDKLanguage.PYTHON] = {
            'client': '''"""
{name} API Client
Auto-generated SDK
"""

import requests
from typing import Any, Optional, Dict

class {class_name}Client:
    """Client for {name} API."""

    def __init__(self, base_url: str, api_key: Optional[str] = None):
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.session = requests.Session()
        if api_key:
            self.session.headers['Authorization'] = f'Bearer {{api_key}}'

{methods}
''',
            'method': '''    def {method_name}(self{params}) -> Dict[str, Any]:
        """{summary}

        {description}
        """
        url = f"{{self.base_url}}{path}"
        response = self.session.{http_method}(url{request_args})
        response.raise_for_status()
        return response.json()
'''
        }

        # TypeScript template
        self.templates[SDKLanguage.TYPESCRIPT] = {
            'client': '''/**
 * {name} API Client
 * Auto-generated SDK
 */

export interface ClientConfig {{
  baseUrl: string;
  apiKey?: string;
}}

export class {class_name}Client {{
  private baseUrl: string;
  private apiKey?: string;

  constructor(config: ClientConfig) {{
    this.baseUrl = config.baseUrl.replace(/\\/$/, '');
    this.apiKey = config.apiKey;
  }}

  private async request<T>(
    method: string,
    path: string,
    options?: RequestInit
  ): Promise<T> {{
    const headers: HeadersInit = {{
      'Content-Type': 'application/json',
      ...(this.apiKey && {{ Authorization: `Bearer ${{this.apiKey}}` }}),
      ...options?.headers,
    }};

    const response = await fetch(`${{this.baseUrl}}${{path}}`, {{
      method,
      headers,
      ...options,
    }});

    if (!response.ok) {{
      throw new Error(`HTTP error! status: ${{response.status}}`);
    }}

    return response.json();
  }}

{methods}
}}
''',
            'method': '''  async {method_name}({params}): Promise<{return_type}> {{
    return this.request<{return_type}>('{http_method}', `{path}`{request_args});
  }}
'''
        }

    def generate(
        self,
        endpoints: list[APIEndpoint],
        language: SDKLanguage,
        name: str = "API"
    ) -> dict[str, str]:
        """Generate SDK for given endpoints."""
        if language not in self.templates:
            raise ValueError(f"Unsupported language: {language}")

        templates = self.templates[language]
        methods = []

        for endpoint in endpoints:
            method_code = self._generate_method(endpoint, language, templates)
            methods.append(method_code)

        class_name = self._to_class_name(name)
        client_code = templates['client'].format(
            name=name,
            class_name=class_name,
            methods="\n".join(methods)
        )

        return {
            f"{name.lower()}_client.{'py' if language == SDKLanguage.PYTHON else 'ts'}": client_code
        }

    def _generate_method(
        self,
        endpoint: APIEndpoint,
        language: SDKLanguage,
        templates: dict[str, str]
    ) -> str:
        """Generate a single method."""
        method_name = self._to_method_name(endpoint.endpoint_id)
        http_method = endpoint.method.value.lower()

        # Build parameters
        params = self._build_params(endpoint.parameters, language)
        request_args = self._build_request_args(endpoint, language)

        # Build path with parameters
        path = endpoint.path
        for param in endpoint.parameters:
            if param.location == ParameterLocation.PATH:
                if language == SDKLanguage.PYTHON:
                    path = path.replace(f"{{{param.name}}}", f"{{{param.name}}}")
                else:
                    path = path.replace(f"{{{param.name}}}", f"${{{param.name}}}")

        return templates['method'].format(
            method_name=method_name,
            params=params,
            summary=endpoint.summary,
            description=endpoint.description,
            path=path,
            http_method=http_method,
            request_args=request_args,
            return_type="any"  # TypeScript
        )

    def _build_params(
        self,
        parameters: list[APIParameter],
        language: SDKLanguage
    ) -> str:
        """Build method parameters."""
        params = []

        for param in parameters:
            if language == SDKLanguage.PYTHON:
                type_hint = self._python_type(param.param_type)
                if param.required:
                    params.append(f"{param.name}: {type_hint}")
                else:
                    params.append(f"{param.name}: Optional[{type_hint}] = None")
            else:  # TypeScript
                type_hint = self._ts_type(param.param_type)
                optional = "" if param.required else "?"
                params.append(f"{param.name}{optional}: {type_hint}")

        if params:
            return ", " + ", ".join(params)
        return ""

    def _build_request_args(
        self,
        endpoint: APIEndpoint,
        language: SDKLanguage
    ) -> str:
        """Build request arguments."""
        args = []

        # Query parameters
        query_params = [p for p in endpoint.parameters if p.location == ParameterLocation.QUERY]
        if query_params:
            if language == SDKLanguage.PYTHON:
                params_dict = ", ".join(f"'{p.name}': {p.name}" for p in query_params)
                args.append(f"params={{{params_dict}}}")
            else:
                # TypeScript would use URLSearchParams
                pass

        # Request body
        if endpoint.request_body:
            if language == SDKLanguage.PYTHON:
                args.append("json=data")
            else:
                args.append(", { body: JSON.stringify(data) }")

        if args:
            return ", " + ", ".join(args)
        return ""

    def _to_class_name(self, name: str) -> str:
        """Convert to class name."""
        return "".join(word.title() for word in re.split(r'[\s_-]', name))

    def _to_method_name(self, name: str) -> str:
        """Convert to method name."""
        # Convert to snake_case for Python-style
        s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
        return re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1).lower()

    def _python_type(self, json_type: str) -> str:
        """Convert JSON type to Python type."""
        type_map = {
            'string': 'str',
            'integer': 'int',
            'number': 'float',
            'boolean': 'bool',
            'array': 'list',
            'object': 'dict'
        }
        return type_map.get(json_type, 'Any')

    def _ts_type(self, json_type: str) -> str:
        """Convert JSON type to TypeScript type."""
        type_map = {
            'string': 'string',
            'integer': 'number',
            'number': 'number',
            'boolean': 'boolean',
            'array': 'any[]',
            'object': 'Record<string, any>'
        }
        return type_map.get(json_type, 'any')


class InteractivePlayground:
    """Interactive API playground."""

    def __init__(self, base_url: str) -> None:
        self.base_url = base_url
        self.saved_requests: list[dict[str, Any]] = []
        self.history: list[dict[str, Any]] = []

    def create_request(
        self,
        endpoint: APIEndpoint,
        parameters: dict[str, Any],
        headers: Optional[dict[str, str]] = None
    ) -> dict[str, Any]:
        """Create a request from endpoint and parameters."""
        # Build URL with path parameters
        url = self.base_url + endpoint.path
        for param in endpoint.parameters:
            if param.location == ParameterLocation.PATH:
                url = url.replace(f"{{{param.name}}}", str(parameters.get(param.name, '')))

        # Extract query parameters
        query_params = {
            p.name: parameters.get(p.name)
            for p in endpoint.parameters
            if p.location == ParameterLocation.QUERY and p.name in parameters
        }

        # Build request object
        request = {
            'method': endpoint.method.value,
            'url': url,
            'headers': headers or {},
            'params': query_params
        }

        # Add body if present
        body_params = {
            p.name: parameters.get(p.name)
            for p in endpoint.parameters
            if p.location == ParameterLocation.BODY and p.name in parameters
        }
        if body_params:
            request['body'] = body_params

        return request

    def execute_request(self, request: dict[str, Any]) -> dict[str, Any]:
        """Execute a request (mock for demonstration)."""
        # In real implementation, would make actual HTTP request
        result = {
            'request': request,
            'response': {
                'status': 200,
                'headers': {'Content-Type': 'application/json'},
                'body': {'message': 'Success', 'data': {}}
            },
            'timing': {
                'started': datetime.now().isoformat(),
                'duration_ms': 150
            }
        }

        self.history.append(result)
        return result

    def save_request(
        self,
        name: str,
        request: dict[str, Any]
    ) -> str:
        """Save a request for later use."""
        request_id = hashlib.md5(f"{name}_{datetime.now()}".encode()).hexdigest()[:8]

        self.saved_requests.append({
            'id': request_id,
            'name': name,
            'request': request,
            'created_at': datetime.now().isoformat()
        })

        return request_id

    def get_history(self, limit: int = 10) -> list[dict[str, Any]]:
        """Get request history."""
        return self.history[-limit:]

    def generate_code(
        self,
        request: dict[str, Any],
        language: str = "curl"
    ) -> str:
        """Generate code for a request."""
        method = request.get('method', 'GET')
        url = request.get('url', '')
        headers = request.get('headers', {})
        body = request.get('body')

        if language == "curl":
            cmd = f"curl -X {method} '{url}'"
            for key, value in headers.items():
                cmd += f" \\\n  -H '{key}: {value}'"
            if body:
                cmd += f" \\\n  -d '{json.dumps(body)}'"
            return cmd

        elif language == "python":
            code = ["import requests", ""]
            code.append(f'response = requests.{method.lower()}(')
            code.append(f'    "{url}",')
            if headers:
                code.append(f"    headers={headers},")
            if body:
                code.append(f"    json={body}")
            code.append(")")
            code.append("print(response.json())")
            return "\n".join(code)

        elif language == "javascript":
            code = [f'fetch("{url}", {{']
            code.append(f'  method: "{method}",')
            if headers:
                code.append(f"  headers: {json.dumps(headers, indent=4)},")
            if body:
                code.append(f"  body: JSON.stringify({json.dumps(body)})")
            code.append("})")
            code.append("  .then(r => r.json())")
            code.append("  .then(console.log);")
            return "\n".join(code)

        return ""


class SearchIndex:
    """Search index for documentation."""

    def __init__(self) -> None:
        self.documents: dict[str, dict[str, Any]] = {}
        self.inverted_index: dict[str, set[str]] = {}

    def add_document(
        self,
        doc_id: str,
        title: str,
        content: str,
        doc_type: str,
        url: str,
        tags: Optional[list[str]] = None
    ) -> None:
        """Add a document to the index."""
        self.documents[doc_id] = {
            'id': doc_id,
            'title': title,
            'content': content,
            'type': doc_type,
            'url': url,
            'tags': tags or []
        }

        # Build inverted index
        words = self._tokenize(f"{title} {content}")
        for word in words:
            if word not in self.inverted_index:
                self.inverted_index[word] = set()
            self.inverted_index[word].add(doc_id)

    def search(
        self,
        query: str,
        doc_type: Optional[str] = None,
        limit: int = 10
    ) -> list[dict[str, Any]]:
        """Search the index."""
        words = self._tokenize(query)
        if not words:
            return []

        # Find documents containing all words
        result_ids: Optional[set[str]] = None
        for word in words:
            matching = self.inverted_index.get(word, set())
            if result_ids is None:
                result_ids = matching.copy()
            else:
                result_ids &= matching

        if not result_ids:
            return []

        # Filter by type
        results = []
        for doc_id in result_ids:
            doc = self.documents[doc_id]
            if doc_type and doc['type'] != doc_type:
                continue
            results.append({
                **doc,
                'score': self._calculate_score(doc, words)
            })

        # Sort by score
        results.sort(key=lambda x: x['score'], reverse=True)
        return results[:limit]

    def _tokenize(self, text: str) -> list[str]:
        """Tokenize text for indexing."""
        # Lowercase and split on non-alphanumeric
        words = re.findall(r'\w+', text.lower())
        # Remove very short words
        return [w for w in words if len(w) > 2]

    def _calculate_score(self, doc: dict[str, Any], query_words: list[str]) -> float:
        """Calculate relevance score."""
        score = 0.0
        title_lower = doc['title'].lower()
        content_lower = doc['content'].lower()

        for word in query_words:
            # Title matches are worth more
            if word in title_lower:
                score += 10
            # Content matches
            score += content_lower.count(word)

        return score


class DocumentationBuilder:
    """Builds documentation from API definitions."""

    def __init__(self) -> None:
        self.endpoints: list[APIEndpoint] = []
        self.schemas: list[APISchema] = []
        self.guides: list[DeveloperGuide] = []
        self.changelogs: list[Changelog] = []

    def add_endpoint(self, endpoint: APIEndpoint) -> None:
        """Add an API endpoint."""
        self.endpoints.append(endpoint)

    def add_schema(self, schema: APISchema) -> None:
        """Add an API schema."""
        self.schemas.append(schema)

    def add_guide(self, guide: DeveloperGuide) -> None:
        """Add a developer guide."""
        self.guides.append(guide)

    def add_changelog(self, changelog: Changelog) -> None:
        """Add a changelog entry."""
        self.changelogs.append(changelog)

    def build_openapi(self, info: dict[str, Any]) -> dict[str, Any]:
        """Build OpenAPI specification."""
        spec: dict[str, Any] = {
            "openapi": "3.0.3",
            "info": info,
            "paths": {},
            "components": {
                "schemas": {},
                "securitySchemes": {
                    "bearerAuth": {
                        "type": "http",
                        "scheme": "bearer"
                    }
                }
            }
        }

        # Add endpoints
        for endpoint in self.endpoints:
            if endpoint.path not in spec["paths"]:
                spec["paths"][endpoint.path] = {}
            spec["paths"][endpoint.path][endpoint.method.value.lower()] = endpoint.to_openapi()

        # Add schemas
        for schema in self.schemas:
            spec["components"]["schemas"][schema.name] = schema.to_openapi()

        return spec

    def build_markdown(self) -> str:
        """Build Markdown documentation."""
        sections = ["# API Documentation", ""]

        # Table of contents
        sections.append("## Table of Contents")
        sections.append("")
        for endpoint in self.endpoints:
            anchor = endpoint.endpoint_id.lower().replace('_', '-')
            sections.append(f"- [{endpoint.method.value} {endpoint.path}](#{anchor})")
        sections.append("")

        # Endpoints
        sections.append("## Endpoints")
        sections.append("")

        for endpoint in self.endpoints:
            sections.append(f"### {endpoint.method.value} {endpoint.path}")
            sections.append("")
            sections.append(f"**{endpoint.summary}**")
            sections.append("")
            if endpoint.description:
                sections.append(endpoint.description)
                sections.append("")

            if endpoint.parameters:
                sections.append("#### Parameters")
                sections.append("")
                sections.append("| Name | Location | Type | Required | Description |")
                sections.append("|------|----------|------|----------|-------------|")
                for param in endpoint.parameters:
                    req = "Yes" if param.required else "No"
                    sections.append(
                        f"| {param.name} | {param.location.value} | "
                        f"{param.param_type} | {req} | {param.description} |"
                    )
                sections.append("")

            if endpoint.responses:
                sections.append("#### Responses")
                sections.append("")
                for response in endpoint.responses:
                    sections.append(f"**{response.status_code}**: {response.description}")
                    sections.append("")

            sections.append("---")
            sections.append("")

        # Schemas
        if self.schemas:
            sections.append("## Schemas")
            sections.append("")
            for schema in self.schemas:
                sections.append(f"### {schema.name}")
                sections.append("")
                sections.append(schema.description)
                sections.append("")
                if schema.properties:
                    sections.append("| Property | Type | Description |")
                    sections.append("|----------|------|-------------|")
                    for prop_name, prop_def in schema.properties.items():
                        sections.append(
                            f"| {prop_name} | {prop_def.get('type', 'any')} | "
                            f"{prop_def.get('description', '')} |"
                        )
                    sections.append("")

        # Changelog
        if self.changelogs:
            sections.append("## Changelog")
            sections.append("")
            for cl in sorted(self.changelogs, key=lambda c: c.date, reverse=True):
                sections.append(cl.to_markdown())

        return "\n".join(sections)


class DeveloperPortalEngine:
    """
    Main engine for the developer portal.

    Provides API documentation, interactive examples, SDK generation,
    and developer experience improvements.
    """

    def __init__(self, base_url: str = "https://api.example.com") -> None:
        self.base_url = base_url
        self.doc_builder = DocumentationBuilder()
        self.sdk_generator = SDKGenerator()
        self.playground = InteractivePlayground(base_url)
        self.search_index = SearchIndex()
        self.endpoints: dict[str, APIEndpoint] = {}
        self.schemas: dict[str, APISchema] = {}
        self.guides: dict[str, DeveloperGuide] = {}

    def register_endpoint(
        self,
        path: str,
        method: HTTPMethod,
        summary: str,
        description: str = "",
        tags: Optional[list[str]] = None,
        parameters: Optional[list[APIParameter]] = None,
        responses: Optional[list[APIResponse]] = None
    ) -> APIEndpoint:
        """Register an API endpoint."""
        endpoint_id = hashlib.md5(f"{method.value}_{path}".encode()).hexdigest()[:12]

        endpoint = APIEndpoint(
            endpoint_id=endpoint_id,
            path=path,
            method=method,
            summary=summary,
            description=description,
            tags=tags or [],
            parameters=parameters or [],
            responses=responses or []
        )

        self.endpoints[endpoint_id] = endpoint
        self.doc_builder.add_endpoint(endpoint)

        # Add to search index
        self.search_index.add_document(
            doc_id=endpoint_id,
            title=f"{method.value} {path}",
            content=f"{summary} {description}",
            doc_type="endpoint",
            url=f"/api/{endpoint_id}",
            tags=tags
        )

        return endpoint

    def register_schema(
        self,
        name: str,
        description: str,
        properties: dict[str, dict[str, Any]],
        required: Optional[list[str]] = None
    ) -> APISchema:
        """Register an API schema."""
        schema_id = hashlib.md5(name.encode()).hexdigest()[:8]

        schema = APISchema(
            schema_id=schema_id,
            name=name,
            description=description,
            properties=properties,
            required=required or []
        )

        self.schemas[schema_id] = schema
        self.doc_builder.add_schema(schema)

        # Add to search index
        self.search_index.add_document(
            doc_id=schema_id,
            title=name,
            content=description,
            doc_type="schema",
            url=f"/schemas/{schema_id}"
        )

        return schema

    def add_guide(
        self,
        title: str,
        description: str,
        content: str,
        category: str = "getting-started",
        estimated_time: str = "5 min"
    ) -> DeveloperGuide:
        """Add a developer guide."""
        guide_id = hashlib.md5(title.encode()).hexdigest()[:8]

        guide = DeveloperGuide(
            guide_id=guide_id,
            title=title,
            description=description,
            content=content,
            category=category,
            estimated_time=estimated_time
        )

        self.guides[guide_id] = guide
        self.doc_builder.add_guide(guide)

        # Add to search index
        self.search_index.add_document(
            doc_id=guide_id,
            title=title,
            content=f"{description} {content}",
            doc_type="guide",
            url=f"/guides/{guide_id}"
        )

        return guide

    def add_changelog(
        self,
        version: str,
        changes: list[dict[str, str]],
        breaking: bool = False
    ) -> Changelog:
        """Add a changelog entry."""
        changelog = Changelog(
            version=version,
            date=datetime.now(),
            breaking=breaking
        )

        for change in changes:
            changelog.add_change(
                change.get('type', 'changed'),
                change.get('description', ''),
                change.get('endpoint')
            )

        self.doc_builder.add_changelog(changelog)
        return changelog

    def generate_sdk(
        self,
        language: SDKLanguage,
        name: str = "API"
    ) -> dict[str, str]:
        """Generate SDK for given language."""
        return self.sdk_generator.generate(
            list(self.endpoints.values()),
            language,
            name
        )

    def generate_openapi(self, info: dict[str, Any]) -> dict[str, Any]:
        """Generate OpenAPI specification."""
        return self.doc_builder.build_openapi(info)

    def generate_docs(self, format: str = "markdown") -> str:
        """Generate documentation."""
        if format == "markdown":
            return self.doc_builder.build_markdown()
        elif format == "openapi":
            return json.dumps(self.generate_openapi({}), indent=2)
        else:
            raise ValueError(f"Unsupported format: {format}")

    def search(
        self,
        query: str,
        doc_type: Optional[str] = None
    ) -> list[dict[str, Any]]:
        """Search documentation."""
        return self.search_index.search(query, doc_type)

    def try_endpoint(
        self,
        endpoint_id: str,
        parameters: dict[str, Any],
        headers: Optional[dict[str, str]] = None
    ) -> dict[str, Any]:
        """Try an endpoint in the playground."""
        endpoint = self.endpoints.get(endpoint_id)
        if not endpoint:
            return {'error': f'Endpoint not found: {endpoint_id}'}

        request = self.playground.create_request(endpoint, parameters, headers)
        return self.playground.execute_request(request)

    def get_code_example(
        self,
        endpoint_id: str,
        language: str = "curl"
    ) -> str:
        """Get code example for an endpoint."""
        endpoint = self.endpoints.get(endpoint_id)
        if not endpoint:
            return ""

        # Create sample request
        sample_params = {}
        for param in endpoint.parameters:
            if param.example is not None:
                sample_params[param.name] = param.example
            elif param.default is not None:
                sample_params[param.name] = param.default

        request = self.playground.create_request(endpoint, sample_params)
        return self.playground.generate_code(request, language)

    def get_portal_stats(self) -> dict[str, Any]:
        """Get portal statistics."""
        return {
            'total_endpoints': len(self.endpoints),
            'total_schemas': len(self.schemas),
            'total_guides': len(self.guides),
            'endpoints_by_method': self._count_by_method(),
            'indexed_documents': len(self.search_index.documents)
        }

    def _count_by_method(self) -> dict[str, int]:
        """Count endpoints by HTTP method."""
        counts: dict[str, int] = {}
        for endpoint in self.endpoints.values():
            method = endpoint.method.value
            counts[method] = counts.get(method, 0) + 1
        return counts


# Global instance
developer_portal_engine = DeveloperPortalEngine()
