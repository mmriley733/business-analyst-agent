"""
GraphQL API
Owner: Dev (Coder Agent)

GraphQL schema and resolvers for agent platform.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Type, Union
import uuid

logger = logging.getLogger(__name__)


class FieldType(str, Enum):
    """GraphQL field types."""
    STRING = "String"
    INT = "Int"
    FLOAT = "Float"
    BOOLEAN = "Boolean"
    ID = "ID"
    DATETIME = "DateTime"
    JSON = "JSON"
    LIST = "List"
    OBJECT = "Object"
    ENUM = "Enum"
    INPUT = "Input"


@dataclass
class GraphQLField:
    """A GraphQL field definition."""
    name: str
    field_type: FieldType
    nullable: bool = True
    list_item_type: Optional[FieldType] = None
    object_type_name: Optional[str] = None
    description: str = ""
    args: Dict[str, "GraphQLField"] = field(default_factory=dict)
    deprecation_reason: Optional[str] = None

    def to_sdl(self) -> str:
        """Convert to Schema Definition Language."""
        type_str = self._type_to_sdl()

        args_str = ""
        if self.args:
            args_parts = [f"{n}: {f._type_to_sdl()}" for n, f in self.args.items()]
            args_str = f"({', '.join(args_parts)})"

        nullable_str = "" if self.nullable else "!"
        deprecation = f' @deprecated(reason: "{self.deprecation_reason}")' if self.deprecation_reason else ""

        return f"{self.name}{args_str}: {type_str}{nullable_str}{deprecation}"

    def _type_to_sdl(self) -> str:
        if self.field_type == FieldType.LIST:
            inner = self.list_item_type.value if self.list_item_type else "String"
            return f"[{inner}]"
        elif self.field_type == FieldType.OBJECT:
            return self.object_type_name or "Object"
        else:
            return self.field_type.value


@dataclass
class GraphQLType:
    """A GraphQL type definition."""
    name: str
    fields: Dict[str, GraphQLField] = field(default_factory=dict)
    description: str = ""
    is_interface: bool = False
    implements: List[str] = field(default_factory=list)
    is_input: bool = False
    is_enum: bool = False
    enum_values: List[str] = field(default_factory=list)

    def add_field(
        self,
        name: str,
        field_type: FieldType,
        nullable: bool = True,
        **kwargs,
    ) -> "GraphQLType":
        """Add a field to the type."""
        self.fields[name] = GraphQLField(
            name=name,
            field_type=field_type,
            nullable=nullable,
            **kwargs,
        )
        return self

    def to_sdl(self) -> str:
        """Convert to Schema Definition Language."""
        if self.is_enum:
            values = "\n  ".join(self.enum_values)
            return f"enum {self.name} {{\n  {values}\n}}"

        kind = "input" if self.is_input else "interface" if self.is_interface else "type"
        implements = f" implements {' & '.join(self.implements)}" if self.implements else ""

        fields_str = "\n  ".join(f.to_sdl() for f in self.fields.values())
        return f"{kind} {self.name}{implements} {{\n  {fields_str}\n}}"


@dataclass
class GraphQLResolver:
    """A GraphQL resolver."""
    type_name: str
    field_name: str
    resolver_fn: Callable
    is_mutation: bool = False
    is_subscription: bool = False
    middleware: List[Callable] = field(default_factory=list)

    async def resolve(
        self,
        parent: Any,
        args: Dict[str, Any],
        context: Dict[str, Any],
        info: Any,
    ) -> Any:
        """Execute the resolver."""
        # Run middleware
        for mw in self.middleware:
            result = await mw(parent, args, context, info)
            if result is not None:
                return result

        # Call resolver
        return await self.resolver_fn(parent, args, context, info)


class GraphQLSchema:
    """
    GraphQL schema builder.

    Features:
    - Type definitions
    - Query/Mutation builders
    - Resolver registration
    - SDL generation
    """

    def __init__(self, name: str = "AgentPlatform"):
        self.name = name
        self._types: Dict[str, GraphQLType] = {}
        self._resolvers: Dict[str, Dict[str, GraphQLResolver]] = {}
        self._directives: List[str] = []

        # Initialize root types
        self._types["Query"] = GraphQLType(name="Query")
        self._types["Mutation"] = GraphQLType(name="Mutation")
        self._types["Subscription"] = GraphQLType(name="Subscription")

    def add_type(self, gql_type: GraphQLType) -> "GraphQLSchema":
        """Add a type to the schema."""
        self._types[gql_type.name] = gql_type
        return self

    def add_query(
        self,
        name: str,
        return_type: GraphQLType,
        args: Dict[str, GraphQLField] = None,
        resolver: Callable = None,
        description: str = "",
    ) -> "GraphQLSchema":
        """Add a query field."""
        self._types["Query"].fields[name] = GraphQLField(
            name=name,
            field_type=FieldType.OBJECT,
            object_type_name=return_type.name,
            args=args or {},
            description=description,
        )

        if resolver:
            self.add_resolver("Query", name, resolver)

        return self

    def add_mutation(
        self,
        name: str,
        return_type: GraphQLType,
        args: Dict[str, GraphQLField] = None,
        resolver: Callable = None,
        description: str = "",
    ) -> "GraphQLSchema":
        """Add a mutation field."""
        self._types["Mutation"].fields[name] = GraphQLField(
            name=name,
            field_type=FieldType.OBJECT,
            object_type_name=return_type.name,
            args=args or {},
            description=description,
        )

        if resolver:
            self.add_resolver("Mutation", name, resolver, is_mutation=True)

        return self

    def add_subscription(
        self,
        name: str,
        return_type: GraphQLType,
        args: Dict[str, GraphQLField] = None,
        resolver: Callable = None,
        description: str = "",
    ) -> "GraphQLSchema":
        """Add a subscription field."""
        self._types["Subscription"].fields[name] = GraphQLField(
            name=name,
            field_type=FieldType.OBJECT,
            object_type_name=return_type.name,
            args=args or {},
            description=description,
        )

        if resolver:
            self.add_resolver("Subscription", name, resolver, is_subscription=True)

        return self

    def add_resolver(
        self,
        type_name: str,
        field_name: str,
        resolver_fn: Callable,
        is_mutation: bool = False,
        is_subscription: bool = False,
        middleware: List[Callable] = None,
    ) -> "GraphQLSchema":
        """Add a resolver for a field."""
        if type_name not in self._resolvers:
            self._resolvers[type_name] = {}

        self._resolvers[type_name][field_name] = GraphQLResolver(
            type_name=type_name,
            field_name=field_name,
            resolver_fn=resolver_fn,
            is_mutation=is_mutation,
            is_subscription=is_subscription,
            middleware=middleware or [],
        )
        return self

    def get_resolver(
        self,
        type_name: str,
        field_name: str,
    ) -> Optional[GraphQLResolver]:
        """Get a resolver."""
        return self._resolvers.get(type_name, {}).get(field_name)

    def to_sdl(self) -> str:
        """Generate Schema Definition Language."""
        lines = [
            f'"""',
            f"{self.name} GraphQL Schema",
            f'"""',
            "",
        ]

        # Add directives
        for directive in self._directives:
            lines.append(directive)
        if self._directives:
            lines.append("")

        # Add types (non-root first)
        for name, gql_type in self._types.items():
            if name not in ["Query", "Mutation", "Subscription"]:
                if gql_type.fields or gql_type.enum_values:
                    lines.append(gql_type.to_sdl())
                    lines.append("")

        # Add root types
        for root in ["Query", "Mutation", "Subscription"]:
            if self._types[root].fields:
                lines.append(self._types[root].to_sdl())
                lines.append("")

        return "\n".join(lines)

    def get_type(self, name: str) -> Optional[GraphQLType]:
        """Get a type by name."""
        return self._types.get(name)

    def list_types(self) -> List[str]:
        """List all type names."""
        return list(self._types.keys())


class QueryBuilder:
    """
    Builds GraphQL queries programmatically.
    """

    def __init__(self, operation_name: str = None):
        self.operation_name = operation_name
        self._selections: List[Dict[str, Any]] = []
        self._variables: Dict[str, Any] = {}

    def select(
        self,
        field: str,
        alias: str = None,
        args: Dict[str, Any] = None,
        subfields: List[str] = None,
    ) -> "QueryBuilder":
        """Add a field selection."""
        self._selections.append({
            "field": field,
            "alias": alias,
            "args": args or {},
            "subfields": subfields or [],
        })
        return self

    def variable(self, name: str, value: Any) -> "QueryBuilder":
        """Add a variable."""
        self._variables[name] = value
        return self

    def build(self) -> str:
        """Build the query string."""
        fields = []
        for sel in self._selections:
            field_str = self._build_selection(sel)
            fields.append(field_str)

        op_name = f" {self.operation_name}" if self.operation_name else ""
        return f"query{op_name} {{\n  {chr(10).join(fields)}\n}}"

    def _build_selection(self, sel: Dict[str, Any], indent: int = 2) -> str:
        alias = f"{sel['alias']}: " if sel.get("alias") else ""
        field = sel["field"]

        args_str = ""
        if sel.get("args"):
            args_parts = [f"{k}: {self._format_value(v)}" for k, v in sel["args"].items()]
            args_str = f"({', '.join(args_parts)})"

        subfields_str = ""
        if sel.get("subfields"):
            sub = "\n".join(f"{'  ' * (indent // 2 + 1)}{sf}" for sf in sel["subfields"])
            subfields_str = f" {{\n{sub}\n{'  ' * (indent // 2)}}}"

        return f"{'  ' * (indent // 2)}{alias}{field}{args_str}{subfields_str}"

    def _format_value(self, value: Any) -> str:
        if isinstance(value, str):
            return f'"{value}"'
        elif isinstance(value, bool):
            return "true" if value else "false"
        elif value is None:
            return "null"
        else:
            return str(value)


class MutationBuilder:
    """
    Builds GraphQL mutations programmatically.
    """

    def __init__(self, operation_name: str = None):
        self.operation_name = operation_name
        self._mutation_name: str = ""
        self._args: Dict[str, Any] = {}
        self._return_fields: List[str] = []
        self._variables: Dict[str, Tuple[str, Any]] = {}

    def mutation(self, name: str) -> "MutationBuilder":
        """Set the mutation name."""
        self._mutation_name = name
        return self

    def arg(self, name: str, value: Any) -> "MutationBuilder":
        """Add an argument."""
        self._args[name] = value
        return self

    def input(self, input_data: Dict[str, Any]) -> "MutationBuilder":
        """Add input object."""
        self._args["input"] = input_data
        return self

    def returns(self, *fields: str) -> "MutationBuilder":
        """Specify return fields."""
        self._return_fields.extend(fields)
        return self

    def variable(
        self,
        name: str,
        gql_type: str,
        value: Any,
    ) -> "MutationBuilder":
        """Add a variable."""
        self._variables[name] = (gql_type, value)
        return self

    def build(self) -> Tuple[str, Dict[str, Any]]:
        """Build the mutation string and variables."""
        op_name = f" {self.operation_name}" if self.operation_name else ""

        # Variable definitions
        var_defs = ""
        variables = {}
        if self._variables:
            var_parts = [f"${name}: {gql_type}" for name, (gql_type, _) in self._variables.items()]
            var_defs = f"({', '.join(var_parts)})"
            variables = {name: value for name, (_, value) in self._variables.items()}

        # Arguments
        args_parts = []
        for name, value in self._args.items():
            if isinstance(value, str) and value.startswith("$"):
                args_parts.append(f"{name}: {value}")
            else:
                args_parts.append(f"{name}: {self._format_value(value)}")
        args_str = f"({', '.join(args_parts)})" if args_parts else ""

        # Return fields
        returns_str = ""
        if self._return_fields:
            fields = "\n    ".join(self._return_fields)
            returns_str = f" {{\n    {fields}\n  }}"

        mutation = f"mutation{op_name}{var_defs} {{\n  {self._mutation_name}{args_str}{returns_str}\n}}"
        return mutation, variables

    def _format_value(self, value: Any) -> str:
        if isinstance(value, str):
            return f'"{value}"'
        elif isinstance(value, bool):
            return "true" if value else "false"
        elif value is None:
            return "null"
        elif isinstance(value, dict):
            parts = [f"{k}: {self._format_value(v)}" for k, v in value.items()]
            return f"{{{', '.join(parts)}}}"
        elif isinstance(value, list):
            items = [self._format_value(v) for v in value]
            return f"[{', '.join(items)}]"
        else:
            return str(value)


from typing import Tuple


class GraphQLServer:
    """
    GraphQL server implementation.

    Features:
    - Query execution
    - Subscription handling
    - Introspection
    - Error handling
    """

    def __init__(self, schema: GraphQLSchema):
        self.schema = schema
        self._context_factory: Callable = lambda: {}
        self._execution_middleware: List[Callable] = []

    def set_context_factory(self, factory: Callable) -> None:
        """Set the context factory function."""
        self._context_factory = factory

    def add_middleware(self, middleware: Callable) -> None:
        """Add execution middleware."""
        self._execution_middleware.append(middleware)

    async def execute(
        self,
        query: str,
        variables: Dict[str, Any] = None,
        operation_name: str = None,
        context: Dict[str, Any] = None,
    ) -> Dict[str, Any]:
        """Execute a GraphQL query."""
        start_time = datetime.utcnow()

        ctx = context or self._context_factory()
        variables = variables or {}

        try:
            # Would parse and validate query
            # Would execute resolvers
            logger.info(f"Executing GraphQL: {operation_name or 'anonymous'}")

            # Mock response
            result = {
                "data": {
                    "placeholder": "Would execute actual query",
                },
            }

            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000

            result["extensions"] = {
                "executionTime": execution_time,
            }

            return result

        except Exception as e:
            logger.error(f"GraphQL execution error: {e}")
            return {
                "data": None,
                "errors": [
                    {
                        "message": str(e),
                        "locations": [],
                        "path": [],
                    }
                ],
            }

    async def subscribe(
        self,
        query: str,
        variables: Dict[str, Any] = None,
        context: Dict[str, Any] = None,
    ):
        """Subscribe to a GraphQL subscription."""
        # Would implement subscription
        logger.info("Would set up subscription")
        yield {"data": {"placeholder": "subscription event"}}

    def get_introspection_query(self) -> str:
        """Get the introspection query."""
        return """
        query IntrospectionQuery {
            __schema {
                types { name kind description }
                queryType { name }
                mutationType { name }
                subscriptionType { name }
            }
        }
        """

    async def introspect(self) -> Dict[str, Any]:
        """Run introspection query."""
        return await self.execute(self.get_introspection_query())

    def get_sdl(self) -> str:
        """Get schema SDL."""
        return self.schema.to_sdl()


def create_agent_schema() -> GraphQLSchema:
    """Create the agent platform GraphQL schema."""
    schema = GraphQLSchema("AgentPlatform")

    # Define types
    agent_type = GraphQLType(name="Agent")
    agent_type.add_field("id", FieldType.ID, nullable=False)
    agent_type.add_field("name", FieldType.STRING, nullable=False)
    agent_type.add_field("type", FieldType.STRING)
    agent_type.add_field("status", FieldType.STRING)
    agent_type.add_field("createdAt", FieldType.DATETIME)
    schema.add_type(agent_type)

    workflow_type = GraphQLType(name="Workflow")
    workflow_type.add_field("id", FieldType.ID, nullable=False)
    workflow_type.add_field("name", FieldType.STRING, nullable=False)
    workflow_type.add_field("status", FieldType.STRING)
    workflow_type.add_field("steps", FieldType.LIST, list_item_type=FieldType.OBJECT)
    schema.add_type(workflow_type)

    task_type = GraphQLType(name="Task")
    task_type.add_field("id", FieldType.ID, nullable=False)
    task_type.add_field("description", FieldType.STRING)
    task_type.add_field("status", FieldType.STRING)
    task_type.add_field("assignedTo", FieldType.OBJECT, object_type_name="Agent")
    task_type.add_field("result", FieldType.JSON)
    schema.add_type(task_type)

    # Define enums
    status_enum = GraphQLType(
        name="Status",
        is_enum=True,
        enum_values=["PENDING", "RUNNING", "COMPLETED", "FAILED", "CANCELLED"],
    )
    schema.add_type(status_enum)

    # Add queries
    schema.add_query(
        "agent",
        agent_type,
        args={"id": GraphQLField("id", FieldType.ID, nullable=False)},
        description="Get an agent by ID",
    )
    schema.add_query(
        "agents",
        agent_type,
        args={
            "status": GraphQLField("status", FieldType.STRING),
            "limit": GraphQLField("limit", FieldType.INT),
        },
        description="List agents",
    )
    schema.add_query("workflow", workflow_type, description="Get a workflow")
    schema.add_query("task", task_type, description="Get a task")

    # Add mutations
    agent_input = GraphQLType(name="CreateAgentInput", is_input=True)
    agent_input.add_field("name", FieldType.STRING, nullable=False)
    agent_input.add_field("type", FieldType.STRING, nullable=False)
    agent_input.add_field("config", FieldType.JSON)
    schema.add_type(agent_input)

    schema.add_mutation(
        "createAgent",
        agent_type,
        args={"input": GraphQLField("input", FieldType.INPUT, object_type_name="CreateAgentInput")},
        description="Create a new agent",
    )
    schema.add_mutation(
        "deleteAgent",
        agent_type,
        args={"id": GraphQLField("id", FieldType.ID, nullable=False)},
        description="Delete an agent",
    )

    # Add subscriptions
    schema.add_subscription(
        "agentStatusChanged",
        agent_type,
        args={"agentId": GraphQLField("agentId", FieldType.ID)},
        description="Subscribe to agent status changes",
    )

    return schema
