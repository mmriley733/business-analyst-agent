"""
Scaffolding CLI

Project templates, code generation, component scaffolding,
and developer productivity tools.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Set
from enum import Enum
from datetime import datetime
from pathlib import Path
import uuid
import os
import re


class TemplateType(Enum):
    """Types of project templates."""
    AGENT = "agent"
    SERVICE = "service"
    API = "api"
    CLI = "cli"
    LIBRARY = "library"
    COMPONENT = "component"
    MODULE = "module"
    TEST = "test"
    CONFIG = "config"


class Language(Enum):
    """Supported languages."""
    PYTHON = "python"
    TYPESCRIPT = "typescript"
    JAVASCRIPT = "javascript"
    GO = "go"
    RUST = "rust"


@dataclass
class TemplateVariable:
    """Variable in a template."""
    name: str
    description: str
    default: Optional[str] = None
    required: bool = True
    validator: Optional[Callable[[str], bool]] = None
    transformer: Optional[Callable[[str], str]] = None

    def validate(self, value: str) -> bool:
        """Validate value."""
        if self.validator:
            return self.validator(value)
        return True

    def transform(self, value: str) -> str:
        """Transform value."""
        if self.transformer:
            return self.transformer(value)
        return value


@dataclass
class TemplateFile:
    """File in a template."""
    path: str
    content: str
    executable: bool = False
    condition: Optional[str] = None

    def render(self, variables: Dict[str, str]) -> str:
        """Render file content with variables."""
        content = self.content
        for name, value in variables.items():
            content = content.replace(f"{{{{ {name} }}}}", value)
            content = content.replace(f"{{{{{name}}}}}", value)
        return content

    def get_rendered_path(self, variables: Dict[str, str]) -> str:
        """Get rendered file path."""
        path = self.path
        for name, value in variables.items():
            path = path.replace(f"{{{{ {name} }}}}", value)
            path = path.replace(f"{{{{{name}}}}}", value)
        return path


@dataclass
class ProjectTemplate:
    """Project template definition."""
    id: str
    name: str
    description: str
    template_type: TemplateType
    language: Language
    version: str = "1.0.0"
    variables: List[TemplateVariable] = field(default_factory=list)
    files: List[TemplateFile] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    dev_dependencies: List[str] = field(default_factory=list)
    post_commands: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "template_type": self.template_type.value,
            "language": self.language.value,
            "version": self.version,
            "variables": [v.name for v in self.variables],
            "file_count": len(self.files),
            "dependencies": self.dependencies,
            "tags": self.tags
        }


class TemplateEngine:
    """Template rendering engine."""

    def __init__(self):
        self.filters: Dict[str, Callable[[str], str]] = {}
        self._register_default_filters()

    def _register_default_filters(self) -> None:
        """Register default filters."""
        self.filters["upper"] = str.upper
        self.filters["lower"] = str.lower
        self.filters["title"] = str.title
        self.filters["snake_case"] = self._to_snake_case
        self.filters["camel_case"] = self._to_camel_case
        self.filters["pascal_case"] = self._to_pascal_case
        self.filters["kebab_case"] = self._to_kebab_case
        self.filters["capitalize"] = str.capitalize

    def _to_snake_case(self, s: str) -> str:
        """Convert to snake_case."""
        s = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', s)
        return re.sub('([a-z0-9])([A-Z])', r'\1_\2', s).lower().replace('-', '_')

    def _to_camel_case(self, s: str) -> str:
        """Convert to camelCase."""
        parts = re.split(r'[_\-\s]+', s)
        return parts[0].lower() + ''.join(p.title() for p in parts[1:])

    def _to_pascal_case(self, s: str) -> str:
        """Convert to PascalCase."""
        parts = re.split(r'[_\-\s]+', s)
        return ''.join(p.title() for p in parts)

    def _to_kebab_case(self, s: str) -> str:
        """Convert to kebab-case."""
        s = re.sub('(.)([A-Z][a-z]+)', r'\1-\2', s)
        return re.sub('([a-z0-9])([A-Z])', r'\1-\2', s).lower().replace('_', '-')

    def register_filter(self, name: str, func: Callable[[str], str]) -> None:
        """Register a custom filter."""
        self.filters[name] = func

    def render(self, template: str, variables: Dict[str, str]) -> str:
        """Render a template string."""
        result = template

        # Handle filters: {{ name | filter }}
        filter_pattern = r'\{\{\s*(\w+)\s*\|\s*(\w+)\s*\}\}'
        for match in re.finditer(filter_pattern, template):
            var_name = match.group(1)
            filter_name = match.group(2)
            if var_name in variables and filter_name in self.filters:
                filtered = self.filters[filter_name](variables[var_name])
                result = result.replace(match.group(0), filtered)

        # Handle simple variables: {{ name }}
        for name, value in variables.items():
            result = result.replace(f"{{{{ {name} }}}}", value)
            result = result.replace(f"{{{{{name}}}}}", value)

        return result

    def render_file(
        self,
        template_file: TemplateFile,
        variables: Dict[str, str]
    ) -> tuple[str, str]:
        """Render a template file, returning (path, content)."""
        path = self.render(template_file.path, variables)
        content = self.render(template_file.content, variables)
        return path, content


@dataclass
class GeneratedFile:
    """A generated file."""
    path: str
    content: str
    created_at: datetime = field(default_factory=datetime.now)
    template_id: Optional[str] = None


class FileGenerator:
    """Generate files from templates."""

    def __init__(self, base_path: str = "."):
        self.base_path = Path(base_path)
        self.generated_files: List[GeneratedFile] = []
        self.engine = TemplateEngine()

    def generate(
        self,
        template: ProjectTemplate,
        variables: Dict[str, str],
        output_path: Optional[str] = None
    ) -> List[GeneratedFile]:
        """Generate files from a template."""
        output = Path(output_path) if output_path else self.base_path
        generated = []

        # Validate variables
        for var in template.variables:
            if var.required and var.name not in variables:
                if var.default:
                    variables[var.name] = var.default
                else:
                    raise ValueError(f"Missing required variable: {var.name}")

            if var.name in variables:
                if not var.validate(variables[var.name]):
                    raise ValueError(f"Invalid value for {var.name}")
                variables[var.name] = var.transform(variables[var.name])

        # Generate files
        for template_file in template.files:
            # Check condition
            if template_file.condition:
                condition_var = template_file.condition.lstrip("!")
                negate = template_file.condition.startswith("!")
                if condition_var in variables:
                    value = variables[condition_var].lower() in ("true", "yes", "1")
                    if negate:
                        value = not value
                    if not value:
                        continue

            path, content = self.engine.render_file(template_file, variables)
            full_path = output / path

            gen_file = GeneratedFile(
                path=str(full_path),
                content=content,
                template_id=template.id
            )
            generated.append(gen_file)

        self.generated_files.extend(generated)
        return generated

    def write_files(self, files: List[GeneratedFile]) -> List[str]:
        """Write generated files to disk."""
        written = []

        for gen_file in files:
            path = Path(gen_file.path)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(gen_file.content)
            written.append(str(path))

        return written

    def preview(self, files: List[GeneratedFile]) -> Dict[str, str]:
        """Preview generated files without writing."""
        return {f.path: f.content for f in files}


class CodeGenerator:
    """Generate code snippets and boilerplate."""

    def __init__(self, language: Language = Language.PYTHON):
        self.language = language

    def generate_class(
        self,
        name: str,
        base_classes: Optional[List[str]] = None,
        attributes: Optional[Dict[str, str]] = None,
        methods: Optional[List[Dict[str, Any]]] = None,
        docstring: Optional[str] = None
    ) -> str:
        """Generate a class definition."""
        if self.language == Language.PYTHON:
            return self._generate_python_class(
                name, base_classes, attributes, methods, docstring
            )
        elif self.language == Language.TYPESCRIPT:
            return self._generate_typescript_class(
                name, base_classes, attributes, methods, docstring
            )
        return ""

    def _generate_python_class(
        self,
        name: str,
        base_classes: Optional[List[str]] = None,
        attributes: Optional[Dict[str, str]] = None,
        methods: Optional[List[Dict[str, Any]]] = None,
        docstring: Optional[str] = None
    ) -> str:
        """Generate Python class."""
        lines = []

        # Class declaration
        bases = f"({', '.join(base_classes)})" if base_classes else ""
        lines.append(f"class {name}{bases}:")

        # Docstring
        if docstring:
            lines.append(f'    """{docstring}"""')
            lines.append("")

        # Constructor
        if attributes:
            init_params = ", ".join(
                f"{attr}: {type_hint}" for attr, type_hint in attributes.items()
            )
            lines.append(f"    def __init__(self, {init_params}):")
            for attr in attributes:
                lines.append(f"        self.{attr} = {attr}")
            lines.append("")

        # Methods
        if methods:
            for method in methods:
                method_name = method.get("name", "method")
                params = method.get("params", "")
                return_type = method.get("return_type", "None")
                body = method.get("body", "pass")
                method_doc = method.get("docstring", "")

                lines.append(f"    def {method_name}(self{', ' + params if params else ''}) -> {return_type}:")
                if method_doc:
                    lines.append(f'        """{method_doc}"""')
                lines.append(f"        {body}")
                lines.append("")

        if not attributes and not methods:
            lines.append("    pass")

        return "\n".join(lines)

    def _generate_typescript_class(
        self,
        name: str,
        base_classes: Optional[List[str]] = None,
        attributes: Optional[Dict[str, str]] = None,
        methods: Optional[List[Dict[str, Any]]] = None,
        docstring: Optional[str] = None
    ) -> str:
        """Generate TypeScript class."""
        lines = []

        # Docstring
        if docstring:
            lines.append(f"/**")
            lines.append(f" * {docstring}")
            lines.append(f" */")

        # Class declaration
        extends = f" extends {base_classes[0]}" if base_classes else ""
        implements = f" implements {', '.join(base_classes[1:])}" if base_classes and len(base_classes) > 1 else ""
        lines.append(f"class {name}{extends}{implements} {{")

        # Attributes
        if attributes:
            for attr, type_hint in attributes.items():
                lines.append(f"  private {attr}: {type_hint};")
            lines.append("")

            # Constructor
            constructor_params = ", ".join(
                f"{attr}: {type_hint}" for attr, type_hint in attributes.items()
            )
            lines.append(f"  constructor({constructor_params}) {{")
            for attr in attributes:
                lines.append(f"    this.{attr} = {attr};")
            lines.append("  }")
            lines.append("")

        # Methods
        if methods:
            for method in methods:
                method_name = method.get("name", "method")
                params = method.get("params", "")
                return_type = method.get("return_type", "void")
                body = method.get("body", "// TODO: implement")

                lines.append(f"  {method_name}({params}): {return_type} {{")
                lines.append(f"    {body}")
                lines.append("  }")
                lines.append("")

        lines.append("}")
        return "\n".join(lines)

    def generate_function(
        self,
        name: str,
        params: Optional[Dict[str, str]] = None,
        return_type: str = "None",
        body: str = "pass",
        docstring: Optional[str] = None,
        is_async: bool = False
    ) -> str:
        """Generate a function."""
        if self.language == Language.PYTHON:
            return self._generate_python_function(
                name, params, return_type, body, docstring, is_async
            )
        elif self.language == Language.TYPESCRIPT:
            return self._generate_typescript_function(
                name, params, return_type, body, docstring, is_async
            )
        return ""

    def _generate_python_function(
        self,
        name: str,
        params: Optional[Dict[str, str]] = None,
        return_type: str = "None",
        body: str = "pass",
        docstring: Optional[str] = None,
        is_async: bool = False
    ) -> str:
        """Generate Python function."""
        lines = []

        param_str = ", ".join(
            f"{p}: {t}" for p, t in (params or {}).items()
        )

        async_prefix = "async " if is_async else ""
        lines.append(f"{async_prefix}def {name}({param_str}) -> {return_type}:")

        if docstring:
            lines.append(f'    """{docstring}"""')

        for line in body.split("\n"):
            lines.append(f"    {line}")

        return "\n".join(lines)

    def _generate_typescript_function(
        self,
        name: str,
        params: Optional[Dict[str, str]] = None,
        return_type: str = "void",
        body: str = "// TODO: implement",
        docstring: Optional[str] = None,
        is_async: bool = False
    ) -> str:
        """Generate TypeScript function."""
        lines = []

        if docstring:
            lines.append(f"/**")
            lines.append(f" * {docstring}")
            lines.append(f" */")

        param_str = ", ".join(
            f"{p}: {t}" for p, t in (params or {}).items()
        )

        async_prefix = "async " if is_async else ""
        return_promise = f"Promise<{return_type}>" if is_async else return_type

        lines.append(f"{async_prefix}function {name}({param_str}): {return_promise} {{")

        for line in body.split("\n"):
            lines.append(f"  {line}")

        lines.append("}")

        return "\n".join(lines)

    def generate_dataclass(
        self,
        name: str,
        fields: Dict[str, str],
        docstring: Optional[str] = None
    ) -> str:
        """Generate a dataclass/interface."""
        if self.language == Language.PYTHON:
            lines = ["from dataclasses import dataclass", ""]
            lines.append("@dataclass")
            lines.append(f"class {name}:")
            if docstring:
                lines.append(f'    """{docstring}"""')
            for field_name, field_type in fields.items():
                lines.append(f"    {field_name}: {field_type}")
            return "\n".join(lines)

        elif self.language == Language.TYPESCRIPT:
            lines = []
            if docstring:
                lines.append(f"/**")
                lines.append(f" * {docstring}")
                lines.append(f" */")
            lines.append(f"interface {name} {{")
            for field_name, field_type in fields.items():
                lines.append(f"  {field_name}: {field_type};")
            lines.append("}")
            return "\n".join(lines)

        return ""

    def generate_enum(
        self,
        name: str,
        values: List[str],
        docstring: Optional[str] = None
    ) -> str:
        """Generate an enum."""
        if self.language == Language.PYTHON:
            lines = ["from enum import Enum", ""]
            lines.append(f"class {name}(Enum):")
            if docstring:
                lines.append(f'    """{docstring}"""')
            for value in values:
                lines.append(f'    {value.upper()} = "{value.lower()}"')
            return "\n".join(lines)

        elif self.language == Language.TYPESCRIPT:
            lines = []
            if docstring:
                lines.append(f"/**")
                lines.append(f" * {docstring}")
                lines.append(f" */")
            lines.append(f"enum {name} {{")
            for value in values:
                lines.append(f'  {value} = "{value.lower()}",')
            lines.append("}")
            return "\n".join(lines)

        return ""


class ComponentScaffolder:
    """Scaffold components for the agent system."""

    def __init__(self):
        self.engine = TemplateEngine()
        self.templates: Dict[str, ProjectTemplate] = {}
        self._register_default_templates()

    def _register_default_templates(self) -> None:
        """Register default component templates."""
        # Agent template
        self.templates["agent"] = ProjectTemplate(
            id="agent-template",
            name="Agent",
            description="Business analyst agent template",
            template_type=TemplateType.AGENT,
            language=Language.PYTHON,
            variables=[
                TemplateVariable("name", "Agent name", required=True),
                TemplateVariable("description", "Agent description", default=""),
                TemplateVariable("personality", "Agent personality", default="helpful"),
            ],
            files=[
                TemplateFile(
                    path="{{ name | snake_case }}_agent.py",
                    content='''"""
{{ name | pascal_case }} Agent

{{ description }}
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime


@dataclass
class {{ name | pascal_case }}Agent:
    """
    {{ description }}

    Personality: {{ personality }}
    """

    name: str = "{{ name | pascal_case }}"
    agent_id: str = field(default_factory=lambda: f"AGENT-{uuid.uuid4().hex[:8]}")
    created_at: datetime = field(default_factory=datetime.now)

    async def process(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Process a request."""
        # TODO: Implement agent logic
        return {
            "agent": self.name,
            "status": "processed",
            "request": request
        }

    async def handle_message(self, message: str) -> str:
        """Handle a message."""
        # TODO: Implement message handling
        return f"[{self.name}] Received: {message}"
'''
                ),
                TemplateFile(
                    path="tests/test_{{ name | snake_case }}_agent.py",
                    content='''"""
Tests for {{ name | pascal_case }} Agent
"""

import pytest
from {{ name | snake_case }}_agent import {{ name | pascal_case }}Agent


class Test{{ name | pascal_case }}Agent:
    """Test cases for {{ name | pascal_case }}Agent."""

    @pytest.fixture
    def agent(self):
        """Create agent instance."""
        return {{ name | pascal_case }}Agent()

    @pytest.mark.asyncio
    async def test_process(self, agent):
        """Test process method."""
        result = await agent.process({"test": "data"})
        assert result["status"] == "processed"

    @pytest.mark.asyncio
    async def test_handle_message(self, agent):
        """Test handle_message method."""
        response = await agent.handle_message("Hello")
        assert "{{ name | pascal_case }}" in response
'''
                )
            ]
        )

        # Service template
        self.templates["service"] = ProjectTemplate(
            id="service-template",
            name="Service",
            description="Microservice template",
            template_type=TemplateType.SERVICE,
            language=Language.PYTHON,
            variables=[
                TemplateVariable("name", "Service name", required=True),
                TemplateVariable("port", "Service port", default="8080"),
            ],
            files=[
                TemplateFile(
                    path="{{ name | snake_case }}_service.py",
                    content='''"""
{{ name | pascal_case }} Service

Microservice for {{ name }}.
"""

from dataclasses import dataclass, field
from typing import Dict, Any
import asyncio


@dataclass
class {{ name | pascal_case }}Service:
    """{{ name | pascal_case }} service."""

    port: int = {{ port }}
    running: bool = False

    async def start(self) -> None:
        """Start the service."""
        self.running = True
        print(f"{{ name | pascal_case }} service started on port {self.port}")

    async def stop(self) -> None:
        """Stop the service."""
        self.running = False
        print("{{ name | pascal_case }} service stopped")

    async def health_check(self) -> Dict[str, Any]:
        """Health check endpoint."""
        return {
            "service": "{{ name | snake_case }}",
            "status": "healthy" if self.running else "stopped",
            "port": self.port
        }
'''
                )
            ]
        )

        # Integration template
        self.templates["integration"] = ProjectTemplate(
            id="integration-template",
            name="Integration",
            description="Third-party integration template",
            template_type=TemplateType.MODULE,
            language=Language.PYTHON,
            variables=[
                TemplateVariable("name", "Integration name", required=True),
                TemplateVariable("api_url", "API base URL", default="https://api.example.com"),
            ],
            files=[
                TemplateFile(
                    path="integrations/{{ name | snake_case }}.py",
                    content='''"""
{{ name | pascal_case }} Integration

Integration with {{ name }} API.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
import aiohttp


@dataclass
class {{ name | pascal_case }}Client:
    """Client for {{ name }} API."""

    api_url: str = "{{ api_url }}"
    api_key: Optional[str] = None
    timeout: int = 30

    async def _request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Make API request."""
        headers = {
            "Content-Type": "application/json"
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        url = f"{self.api_url}/{endpoint}"

        async with aiohttp.ClientSession() as session:
            async with session.request(
                method,
                url,
                json=data,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=self.timeout)
            ) as response:
                return await response.json()

    async def get(self, endpoint: str) -> Dict[str, Any]:
        """GET request."""
        return await self._request("GET", endpoint)

    async def post(self, endpoint: str, data: Dict) -> Dict[str, Any]:
        """POST request."""
        return await self._request("POST", endpoint, data)
'''
                )
            ]
        )

    def get_template(self, template_name: str) -> Optional[ProjectTemplate]:
        """Get a template by name."""
        return self.templates.get(template_name)

    def list_templates(self) -> List[Dict[str, Any]]:
        """List available templates."""
        return [t.to_dict() for t in self.templates.values()]

    def scaffold(
        self,
        template_name: str,
        variables: Dict[str, str],
        output_path: str = "."
    ) -> List[GeneratedFile]:
        """Scaffold a component from a template."""
        template = self.get_template(template_name)
        if not template:
            raise ValueError(f"Template not found: {template_name}")

        generator = FileGenerator(output_path)
        return generator.generate(template, variables, output_path)

    def register_template(self, template: ProjectTemplate) -> None:
        """Register a custom template."""
        self.templates[template.id] = template


class ScaffoldingCLI:
    """Command-line interface for scaffolding."""

    def __init__(self):
        self.scaffolder = ComponentScaffolder()
        self.commands: Dict[str, Callable] = {
            "new": self.cmd_new,
            "list": self.cmd_list,
            "info": self.cmd_info,
            "generate": self.cmd_generate,
        }

    def parse_args(self, args: List[str]) -> Dict[str, Any]:
        """Parse command line arguments."""
        if not args:
            return {"command": "help"}

        command = args[0]
        parsed = {"command": command, "args": [], "options": {}}

        i = 1
        while i < len(args):
            arg = args[i]
            if arg.startswith("--"):
                key = arg[2:]
                if i + 1 < len(args) and not args[i + 1].startswith("-"):
                    parsed["options"][key] = args[i + 1]
                    i += 1
                else:
                    parsed["options"][key] = True
            elif arg.startswith("-"):
                key = arg[1:]
                parsed["options"][key] = True
            else:
                parsed["args"].append(arg)
            i += 1

        return parsed

    def run(self, args: List[str]) -> str:
        """Run CLI command."""
        parsed = self.parse_args(args)
        command = parsed.get("command", "help")

        if command in self.commands:
            return self.commands[command](parsed)

        return self.cmd_help(parsed)

    def cmd_new(self, parsed: Dict[str, Any]) -> str:
        """Create new component from template."""
        if not parsed["args"]:
            return "Usage: scaffold new <template> --name <name> [--options...]"

        template_name = parsed["args"][0]
        variables = parsed.get("options", {})

        try:
            files = self.scaffolder.scaffold(
                template_name,
                variables,
                variables.get("output", ".")
            )

            output = [f"Created {len(files)} files:"]
            for f in files:
                output.append(f"  - {f.path}")

            return "\n".join(output)

        except ValueError as e:
            return f"Error: {e}"

    def cmd_list(self, parsed: Dict[str, Any]) -> str:
        """List available templates."""
        templates = self.scaffolder.list_templates()

        lines = ["Available templates:", ""]
        for t in templates:
            lines.append(f"  {t['id']}")
            lines.append(f"    Type: {t['template_type']}")
            lines.append(f"    Language: {t['language']}")
            lines.append(f"    Description: {t['description']}")
            lines.append("")

        return "\n".join(lines)

    def cmd_info(self, parsed: Dict[str, Any]) -> str:
        """Show template info."""
        if not parsed["args"]:
            return "Usage: scaffold info <template>"

        template_name = parsed["args"][0]
        template = self.scaffolder.get_template(template_name)

        if not template:
            return f"Template not found: {template_name}"

        lines = [
            f"Template: {template.name}",
            f"ID: {template.id}",
            f"Type: {template.template_type.value}",
            f"Language: {template.language.value}",
            f"Description: {template.description}",
            "",
            "Variables:",
        ]

        for var in template.variables:
            required = "(required)" if var.required else "(optional)"
            default = f" [default: {var.default}]" if var.default else ""
            lines.append(f"  --{var.name} {required}{default}")
            lines.append(f"      {var.description}")

        lines.append("")
        lines.append(f"Files: {len(template.files)}")
        for f in template.files:
            lines.append(f"  - {f.path}")

        return "\n".join(lines)

    def cmd_generate(self, parsed: Dict[str, Any]) -> str:
        """Generate code snippet."""
        if not parsed["args"]:
            return "Usage: scaffold generate <type> --name <name>"

        gen_type = parsed["args"][0]
        options = parsed.get("options", {})
        name = options.get("name", "Example")

        generator = CodeGenerator(Language.PYTHON)

        if gen_type == "class":
            code = generator.generate_class(
                name,
                base_classes=options.get("bases", "").split(",") if options.get("bases") else None,
                docstring=options.get("doc", f"{name} class")
            )
        elif gen_type == "function":
            code = generator.generate_function(
                name,
                return_type=options.get("return", "None"),
                is_async=options.get("async", False),
                docstring=options.get("doc", f"{name} function")
            )
        elif gen_type == "dataclass":
            code = generator.generate_dataclass(
                name,
                fields={"id": "str", "name": "str", "created_at": "datetime"},
                docstring=options.get("doc", f"{name} dataclass")
            )
        elif gen_type == "enum":
            values = options.get("values", "VALUE_A,VALUE_B").split(",")
            code = generator.generate_enum(
                name,
                values,
                docstring=options.get("doc", f"{name} enum")
            )
        else:
            return f"Unknown type: {gen_type}"

        return code

    def cmd_help(self, parsed: Dict[str, Any]) -> str:
        """Show help."""
        return """
Scaffolding CLI

Commands:
  new <template>     Create new component from template
  list               List available templates
  info <template>    Show template information
  generate <type>    Generate code snippet

Examples:
  scaffold new agent --name MyAgent --description "Custom agent"
  scaffold list
  scaffold info agent
  scaffold generate class --name MyClass --doc "My class"
"""
