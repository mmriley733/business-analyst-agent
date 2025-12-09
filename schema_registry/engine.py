"""
Message Schema Registry Engine
Owner: Mercury (NATS Agent)

Centralized schema registry for all inter-agent messages with
versioning, validation, compatibility checking, and schema evolution.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional
import hashlib
import json
import re


class SchemaType(Enum):
    """Schema format types."""
    JSON_SCHEMA = "json_schema"
    AVRO = "avro"
    PROTOBUF = "protobuf"
    THRIFT = "thrift"


class CompatibilityMode(Enum):
    """Schema compatibility modes."""
    NONE = "none"
    BACKWARD = "backward"
    FORWARD = "forward"
    FULL = "full"
    BACKWARD_TRANSITIVE = "backward_transitive"
    FORWARD_TRANSITIVE = "forward_transitive"
    FULL_TRANSITIVE = "full_transitive"


class EvolutionType(Enum):
    """Types of schema evolution."""
    FIELD_ADDED = "field_added"
    FIELD_REMOVED = "field_removed"
    FIELD_RENAMED = "field_renamed"
    FIELD_TYPE_CHANGED = "field_type_changed"
    FIELD_MADE_OPTIONAL = "field_made_optional"
    FIELD_MADE_REQUIRED = "field_made_required"
    DEFAULT_ADDED = "default_added"
    DEFAULT_REMOVED = "default_removed"
    ENUM_VALUE_ADDED = "enum_value_added"
    ENUM_VALUE_REMOVED = "enum_value_removed"


@dataclass
class ValidationResult:
    """Result of schema validation."""
    valid: bool
    errors: list[dict[str, Any]] = field(default_factory=list)
    warnings: list[dict[str, Any]] = field(default_factory=list)
    path: Optional[str] = None

    def add_error(self, message: str, path: str = "") -> None:
        """Add a validation error."""
        self.errors.append({"message": message, "path": path})
        self.valid = False

    def add_warning(self, message: str, path: str = "") -> None:
        """Add a validation warning."""
        self.warnings.append({"message": message, "path": path})

    def merge(self, other: 'ValidationResult') -> None:
        """Merge another validation result."""
        self.errors.extend(other.errors)
        self.warnings.extend(other.warnings)
        if not other.valid:
            self.valid = False


@dataclass
class SchemaEvolution:
    """A schema evolution change."""
    evolution_type: EvolutionType
    field_name: str
    old_value: Optional[Any] = None
    new_value: Optional[Any] = None
    breaking: bool = False
    description: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": self.evolution_type.value,
            "field": self.field_name,
            "old_value": self.old_value,
            "new_value": self.new_value,
            "breaking": self.breaking,
            "description": self.description
        }


@dataclass
class SchemaVersion:
    """A specific version of a schema."""
    version: int
    schema_definition: dict[str, Any]
    created_at: datetime = field(default_factory=datetime.now)
    fingerprint: str = ""
    deprecated: bool = False
    deprecation_message: str = ""

    def __post_init__(self):
        if not self.fingerprint:
            self.fingerprint = self._calculate_fingerprint()

    def _calculate_fingerprint(self) -> str:
        """Calculate schema fingerprint."""
        canonical = json.dumps(self.schema_definition, sort_keys=True)
        return hashlib.sha256(canonical.encode()).hexdigest()[:16]


@dataclass
class Schema:
    """A schema with version history."""
    schema_id: str
    subject: str
    schema_type: SchemaType
    compatibility_mode: CompatibilityMode = CompatibilityMode.BACKWARD
    versions: list[SchemaVersion] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def latest_version(self) -> Optional[SchemaVersion]:
        """Get the latest version."""
        if not self.versions:
            return None
        return max(self.versions, key=lambda v: v.version)

    @property
    def version_count(self) -> int:
        """Get number of versions."""
        return len(self.versions)

    def get_version(self, version: int) -> Optional[SchemaVersion]:
        """Get a specific version."""
        for v in self.versions:
            if v.version == version:
                return v
        return None

    def add_version(self, schema_definition: dict[str, Any]) -> SchemaVersion:
        """Add a new version."""
        next_version = (self.latest_version.version + 1) if self.latest_version else 1
        version = SchemaVersion(
            version=next_version,
            schema_definition=schema_definition
        )
        self.versions.append(version)
        self.updated_at = datetime.now()
        return version


class SchemaValidator:
    """Validates messages against schemas."""

    def __init__(self) -> None:
        self.type_validators: dict[str, callable] = {
            "string": lambda v: isinstance(v, str),
            "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
            "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
            "boolean": lambda v: isinstance(v, bool),
            "array": lambda v: isinstance(v, list),
            "object": lambda v: isinstance(v, dict),
            "null": lambda v: v is None,
        }

    def validate(
        self,
        message: Any,
        schema: dict[str, Any],
        path: str = ""
    ) -> ValidationResult:
        """Validate a message against a JSON schema."""
        result = ValidationResult(valid=True, path=path)

        schema_type = schema.get("type")
        if schema_type:
            if isinstance(schema_type, list):
                # Union type
                valid_for_any = False
                for t in schema_type:
                    if self._validate_type(message, t):
                        valid_for_any = True
                        break
                if not valid_for_any:
                    result.add_error(
                        f"Value does not match any of types: {schema_type}",
                        path
                    )
            elif not self._validate_type(message, schema_type):
                result.add_error(
                    f"Expected type '{schema_type}', got '{type(message).__name__}'",
                    path
                )
                return result

        # Validate properties for objects
        if schema_type == "object" and isinstance(message, dict):
            result.merge(self._validate_object(message, schema, path))

        # Validate items for arrays
        if schema_type == "array" and isinstance(message, list):
            result.merge(self._validate_array(message, schema, path))

        # Validate enum
        if "enum" in schema:
            if message not in schema["enum"]:
                result.add_error(
                    f"Value must be one of: {schema['enum']}",
                    path
                )

        # Validate string constraints
        if schema_type == "string" and isinstance(message, str):
            result.merge(self._validate_string(message, schema, path))

        # Validate number constraints
        if schema_type in ["integer", "number"] and isinstance(message, (int, float)):
            result.merge(self._validate_number(message, schema, path))

        return result

    def _validate_type(self, value: Any, expected_type: str) -> bool:
        """Validate value type."""
        validator = self.type_validators.get(expected_type)
        if validator:
            return validator(value)
        return True

    def _validate_object(
        self,
        obj: dict,
        schema: dict[str, Any],
        path: str
    ) -> ValidationResult:
        """Validate object properties."""
        result = ValidationResult(valid=True)

        properties = schema.get("properties", {})
        required = schema.get("required", [])
        additional = schema.get("additionalProperties", True)

        # Check required fields
        for req in required:
            if req not in obj:
                result.add_error(f"Missing required field: {req}", f"{path}.{req}")

        # Validate each property
        for prop_name, prop_value in obj.items():
            prop_path = f"{path}.{prop_name}" if path else prop_name
            prop_schema = properties.get(prop_name)

            if prop_schema:
                result.merge(self.validate(prop_value, prop_schema, prop_path))
            elif additional is False:
                result.add_error(f"Additional property not allowed: {prop_name}", prop_path)
            elif isinstance(additional, dict):
                result.merge(self.validate(prop_value, additional, prop_path))

        return result

    def _validate_array(
        self,
        arr: list,
        schema: dict[str, Any],
        path: str
    ) -> ValidationResult:
        """Validate array items."""
        result = ValidationResult(valid=True)

        items_schema = schema.get("items")
        min_items = schema.get("minItems", 0)
        max_items = schema.get("maxItems")
        unique_items = schema.get("uniqueItems", False)

        if len(arr) < min_items:
            result.add_error(f"Array must have at least {min_items} items", path)

        if max_items is not None and len(arr) > max_items:
            result.add_error(f"Array must have at most {max_items} items", path)

        if unique_items and len(arr) != len(set(str(x) for x in arr)):
            result.add_error("Array items must be unique", path)

        if items_schema:
            for i, item in enumerate(arr):
                item_path = f"{path}[{i}]"
                result.merge(self.validate(item, items_schema, item_path))

        return result

    def _validate_string(
        self,
        value: str,
        schema: dict[str, Any],
        path: str
    ) -> ValidationResult:
        """Validate string constraints."""
        result = ValidationResult(valid=True)

        min_length = schema.get("minLength", 0)
        max_length = schema.get("maxLength")
        pattern = schema.get("pattern")
        format_type = schema.get("format")

        if len(value) < min_length:
            result.add_error(f"String must be at least {min_length} characters", path)

        if max_length is not None and len(value) > max_length:
            result.add_error(f"String must be at most {max_length} characters", path)

        if pattern and not re.match(pattern, value):
            result.add_error(f"String must match pattern: {pattern}", path)

        if format_type:
            if not self._validate_format(value, format_type):
                result.add_warning(f"String may not be valid {format_type}", path)

        return result

    def _validate_number(
        self,
        value: float,
        schema: dict[str, Any],
        path: str
    ) -> ValidationResult:
        """Validate number constraints."""
        result = ValidationResult(valid=True)

        minimum = schema.get("minimum")
        maximum = schema.get("maximum")
        exclusive_min = schema.get("exclusiveMinimum")
        exclusive_max = schema.get("exclusiveMaximum")
        multiple_of = schema.get("multipleOf")

        if minimum is not None and value < minimum:
            result.add_error(f"Value must be >= {minimum}", path)

        if maximum is not None and value > maximum:
            result.add_error(f"Value must be <= {maximum}", path)

        if exclusive_min is not None and value <= exclusive_min:
            result.add_error(f"Value must be > {exclusive_min}", path)

        if exclusive_max is not None and value >= exclusive_max:
            result.add_error(f"Value must be < {exclusive_max}", path)

        if multiple_of is not None and value % multiple_of != 0:
            result.add_error(f"Value must be multiple of {multiple_of}", path)

        return result

    def _validate_format(self, value: str, format_type: str) -> bool:
        """Validate string format."""
        formats = {
            "email": r'^[\w\.-]+@[\w\.-]+\.\w+$',
            "uri": r'^https?://[\w\.-]+',
            "date": r'^\d{4}-\d{2}-\d{2}$',
            "date-time": r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}',
            "uuid": r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',
        }

        pattern = formats.get(format_type)
        if pattern:
            return bool(re.match(pattern, value, re.IGNORECASE))
        return True


class CompatibilityChecker:
    """Checks schema compatibility."""

    def check_compatibility(
        self,
        old_schema: dict[str, Any],
        new_schema: dict[str, Any],
        mode: CompatibilityMode
    ) -> tuple[bool, list[SchemaEvolution]]:
        """Check if new schema is compatible with old schema."""
        evolutions = self._detect_evolutions(old_schema, new_schema)

        if mode == CompatibilityMode.NONE:
            return True, evolutions

        compatible = True

        for evolution in evolutions:
            if mode in [CompatibilityMode.BACKWARD, CompatibilityMode.BACKWARD_TRANSITIVE]:
                # New readers can read old data
                if evolution.evolution_type == EvolutionType.FIELD_MADE_REQUIRED:
                    evolution.breaking = True
                    compatible = False
                elif evolution.evolution_type == EvolutionType.FIELD_REMOVED:
                    # OK if field was optional
                    pass
                elif evolution.evolution_type == EvolutionType.FIELD_TYPE_CHANGED:
                    evolution.breaking = True
                    compatible = False

            elif mode in [CompatibilityMode.FORWARD, CompatibilityMode.FORWARD_TRANSITIVE]:
                # Old readers can read new data
                if evolution.evolution_type == EvolutionType.FIELD_ADDED:
                    if not self._has_default(new_schema, evolution.field_name):
                        evolution.breaking = True
                        compatible = False
                elif evolution.evolution_type == EvolutionType.FIELD_TYPE_CHANGED:
                    evolution.breaking = True
                    compatible = False

            elif mode in [CompatibilityMode.FULL, CompatibilityMode.FULL_TRANSITIVE]:
                # Both directions must be compatible
                if evolution.evolution_type in [
                    EvolutionType.FIELD_MADE_REQUIRED,
                    EvolutionType.FIELD_TYPE_CHANGED,
                    EvolutionType.ENUM_VALUE_REMOVED
                ]:
                    evolution.breaking = True
                    compatible = False
                elif evolution.evolution_type == EvolutionType.FIELD_ADDED:
                    if not self._has_default(new_schema, evolution.field_name):
                        evolution.breaking = True
                        compatible = False

        return compatible, evolutions

    def _detect_evolutions(
        self,
        old_schema: dict[str, Any],
        new_schema: dict[str, Any],
        path: str = ""
    ) -> list[SchemaEvolution]:
        """Detect all schema changes."""
        evolutions = []

        old_props = old_schema.get("properties", {})
        new_props = new_schema.get("properties", {})
        old_required = set(old_schema.get("required", []))
        new_required = set(new_schema.get("required", []))

        # Check for removed fields
        for field_name in old_props:
            if field_name not in new_props:
                evolutions.append(SchemaEvolution(
                    evolution_type=EvolutionType.FIELD_REMOVED,
                    field_name=f"{path}{field_name}",
                    old_value=old_props[field_name],
                    description=f"Field '{field_name}' was removed"
                ))

        # Check for added fields
        for field_name in new_props:
            if field_name not in old_props:
                evolutions.append(SchemaEvolution(
                    evolution_type=EvolutionType.FIELD_ADDED,
                    field_name=f"{path}{field_name}",
                    new_value=new_props[field_name],
                    description=f"Field '{field_name}' was added"
                ))

        # Check for modified fields
        for field_name in old_props:
            if field_name in new_props:
                old_field = old_props[field_name]
                new_field = new_props[field_name]

                # Type change
                if old_field.get("type") != new_field.get("type"):
                    evolutions.append(SchemaEvolution(
                        evolution_type=EvolutionType.FIELD_TYPE_CHANGED,
                        field_name=f"{path}{field_name}",
                        old_value=old_field.get("type"),
                        new_value=new_field.get("type"),
                        description=f"Field '{field_name}' type changed"
                    ))

                # Required status change
                was_required = field_name in old_required
                is_required = field_name in new_required

                if was_required and not is_required:
                    evolutions.append(SchemaEvolution(
                        evolution_type=EvolutionType.FIELD_MADE_OPTIONAL,
                        field_name=f"{path}{field_name}",
                        description=f"Field '{field_name}' made optional"
                    ))
                elif not was_required and is_required:
                    evolutions.append(SchemaEvolution(
                        evolution_type=EvolutionType.FIELD_MADE_REQUIRED,
                        field_name=f"{path}{field_name}",
                        description=f"Field '{field_name}' made required"
                    ))

                # Default value changes
                had_default = "default" in old_field
                has_default = "default" in new_field

                if not had_default and has_default:
                    evolutions.append(SchemaEvolution(
                        evolution_type=EvolutionType.DEFAULT_ADDED,
                        field_name=f"{path}{field_name}",
                        new_value=new_field["default"],
                        description=f"Default added to '{field_name}'"
                    ))
                elif had_default and not has_default:
                    evolutions.append(SchemaEvolution(
                        evolution_type=EvolutionType.DEFAULT_REMOVED,
                        field_name=f"{path}{field_name}",
                        old_value=old_field["default"],
                        description=f"Default removed from '{field_name}'"
                    ))

                # Enum changes
                old_enum = set(old_field.get("enum", []))
                new_enum = set(new_field.get("enum", []))

                if old_enum or new_enum:
                    added = new_enum - old_enum
                    removed = old_enum - new_enum

                    for val in added:
                        evolutions.append(SchemaEvolution(
                            evolution_type=EvolutionType.ENUM_VALUE_ADDED,
                            field_name=f"{path}{field_name}",
                            new_value=val,
                            description=f"Enum value '{val}' added"
                        ))

                    for val in removed:
                        evolutions.append(SchemaEvolution(
                            evolution_type=EvolutionType.ENUM_VALUE_REMOVED,
                            field_name=f"{path}{field_name}",
                            old_value=val,
                            description=f"Enum value '{val}' removed"
                        ))

        return evolutions

    def _has_default(self, schema: dict[str, Any], field_name: str) -> bool:
        """Check if field has a default value."""
        props = schema.get("properties", {})
        field = props.get(field_name, {})
        return "default" in field


class SchemaEvolver:
    """Handles schema evolution operations."""

    def __init__(self) -> None:
        self.compatibility_checker = CompatibilityChecker()

    def evolve_schema(
        self,
        current: dict[str, Any],
        changes: list[dict[str, Any]]
    ) -> dict[str, Any]:
        """Apply evolution changes to a schema."""
        evolved = json.loads(json.dumps(current))  # Deep copy

        for change in changes:
            change_type = change.get("type")
            field_name = change.get("field")

            if change_type == "add_field":
                self._add_field(evolved, field_name, change.get("definition", {}))
            elif change_type == "remove_field":
                self._remove_field(evolved, field_name)
            elif change_type == "rename_field":
                self._rename_field(evolved, field_name, change.get("new_name"))
            elif change_type == "change_type":
                self._change_type(evolved, field_name, change.get("new_type"))
            elif change_type == "add_default":
                self._add_default(evolved, field_name, change.get("default"))
            elif change_type == "make_optional":
                self._make_optional(evolved, field_name)
            elif change_type == "make_required":
                self._make_required(evolved, field_name)

        return evolved

    def _add_field(
        self,
        schema: dict[str, Any],
        field_name: str,
        definition: dict[str, Any]
    ) -> None:
        """Add a field to the schema."""
        if "properties" not in schema:
            schema["properties"] = {}
        schema["properties"][field_name] = definition

    def _remove_field(self, schema: dict[str, Any], field_name: str) -> None:
        """Remove a field from the schema."""
        if "properties" in schema and field_name in schema["properties"]:
            del schema["properties"][field_name]
        if "required" in schema and field_name in schema["required"]:
            schema["required"].remove(field_name)

    def _rename_field(
        self,
        schema: dict[str, Any],
        old_name: str,
        new_name: str
    ) -> None:
        """Rename a field in the schema."""
        if "properties" in schema and old_name in schema["properties"]:
            schema["properties"][new_name] = schema["properties"].pop(old_name)
        if "required" in schema:
            schema["required"] = [
                new_name if r == old_name else r
                for r in schema["required"]
            ]

    def _change_type(
        self,
        schema: dict[str, Any],
        field_name: str,
        new_type: str
    ) -> None:
        """Change field type."""
        if "properties" in schema and field_name in schema["properties"]:
            schema["properties"][field_name]["type"] = new_type

    def _add_default(
        self,
        schema: dict[str, Any],
        field_name: str,
        default: Any
    ) -> None:
        """Add default value to field."""
        if "properties" in schema and field_name in schema["properties"]:
            schema["properties"][field_name]["default"] = default

    def _make_optional(self, schema: dict[str, Any], field_name: str) -> None:
        """Make a field optional."""
        if "required" in schema and field_name in schema["required"]:
            schema["required"].remove(field_name)

    def _make_required(self, schema: dict[str, Any], field_name: str) -> None:
        """Make a field required."""
        if "required" not in schema:
            schema["required"] = []
        if field_name not in schema["required"]:
            schema["required"].append(field_name)


class MessageValidator:
    """Validates messages in the messaging system."""

    def __init__(self, registry: 'SchemaRegistryEngine') -> None:
        self.registry = registry
        self.validator = SchemaValidator()
        self.cache: dict[str, dict[str, Any]] = {}

    def validate_message(
        self,
        subject: str,
        message: Any,
        version: Optional[int] = None
    ) -> ValidationResult:
        """Validate a message against its schema."""
        schema = self.registry.get_schema(subject)
        if not schema:
            result = ValidationResult(valid=False)
            result.add_error(f"No schema found for subject: {subject}")
            return result

        schema_version = schema.get_version(version) if version else schema.latest_version
        if not schema_version:
            result = ValidationResult(valid=False)
            result.add_error(f"Schema version not found: {version}")
            return result

        return self.validator.validate(message, schema_version.schema_definition)


class SchemaRegistryEngine:
    """
    Main engine for message schema registry.

    Provides centralized schema management with versioning,
    validation, compatibility checking, and schema evolution.
    """

    def __init__(self) -> None:
        self.schemas: dict[str, Schema] = {}
        self.subjects: dict[str, str] = {}  # subject -> schema_id
        self.validator = SchemaValidator()
        self.compatibility_checker = CompatibilityChecker()
        self.evolver = SchemaEvolver()

    def register_schema(
        self,
        subject: str,
        schema_definition: dict[str, Any],
        schema_type: SchemaType = SchemaType.JSON_SCHEMA,
        compatibility_mode: CompatibilityMode = CompatibilityMode.BACKWARD
    ) -> Schema:
        """Register a new schema or add version to existing."""
        existing_schema = self.get_schema(subject)

        if existing_schema:
            # Check compatibility before adding new version
            latest = existing_schema.latest_version
            if latest:
                compatible, evolutions = self.compatibility_checker.check_compatibility(
                    latest.schema_definition,
                    schema_definition,
                    existing_schema.compatibility_mode
                )
                if not compatible:
                    breaking = [e for e in evolutions if e.breaking]
                    raise ValueError(
                        f"Schema incompatible: {[e.description for e in breaking]}"
                    )

            existing_schema.add_version(schema_definition)
            return existing_schema

        # Create new schema
        schema_id = hashlib.md5(subject.encode()).hexdigest()[:12]

        schema = Schema(
            schema_id=schema_id,
            subject=subject,
            schema_type=schema_type,
            compatibility_mode=compatibility_mode
        )
        schema.add_version(schema_definition)

        self.schemas[schema_id] = schema
        self.subjects[subject] = schema_id
        return schema

    def get_schema(self, subject: str) -> Optional[Schema]:
        """Get schema by subject."""
        schema_id = self.subjects.get(subject)
        if schema_id:
            return self.schemas.get(schema_id)
        return None

    def get_schema_version(
        self,
        subject: str,
        version: int
    ) -> Optional[SchemaVersion]:
        """Get specific schema version."""
        schema = self.get_schema(subject)
        if schema:
            return schema.get_version(version)
        return None

    def validate(
        self,
        subject: str,
        message: Any,
        version: Optional[int] = None
    ) -> ValidationResult:
        """Validate a message against a schema."""
        schema = self.get_schema(subject)
        if not schema:
            result = ValidationResult(valid=False)
            result.add_error(f"No schema found for subject: {subject}")
            return result

        schema_version = schema.get_version(version) if version else schema.latest_version
        if not schema_version:
            result = ValidationResult(valid=False)
            result.add_error(f"Schema version not found")
            return result

        return self.validator.validate(message, schema_version.schema_definition)

    def check_compatibility(
        self,
        subject: str,
        new_schema: dict[str, Any]
    ) -> tuple[bool, list[SchemaEvolution]]:
        """Check if new schema is compatible with existing."""
        schema = self.get_schema(subject)
        if not schema or not schema.latest_version:
            return True, []

        return self.compatibility_checker.check_compatibility(
            schema.latest_version.schema_definition,
            new_schema,
            schema.compatibility_mode
        )

    def set_compatibility_mode(
        self,
        subject: str,
        mode: CompatibilityMode
    ) -> bool:
        """Set compatibility mode for a subject."""
        schema = self.get_schema(subject)
        if schema:
            schema.compatibility_mode = mode
            return True
        return False

    def deprecate_version(
        self,
        subject: str,
        version: int,
        message: str = ""
    ) -> bool:
        """Deprecate a schema version."""
        schema = self.get_schema(subject)
        if not schema:
            return False

        version_obj = schema.get_version(version)
        if version_obj:
            version_obj.deprecated = True
            version_obj.deprecation_message = message
            return True
        return False

    def delete_schema(self, subject: str) -> bool:
        """Delete a schema and all its versions."""
        schema_id = self.subjects.get(subject)
        if schema_id:
            del self.schemas[schema_id]
            del self.subjects[subject]
            return True
        return False

    def list_subjects(self) -> list[str]:
        """List all registered subjects."""
        return list(self.subjects.keys())

    def list_versions(self, subject: str) -> list[int]:
        """List all versions for a subject."""
        schema = self.get_schema(subject)
        if schema:
            return [v.version for v in schema.versions]
        return []

    def get_schema_diff(
        self,
        subject: str,
        from_version: int,
        to_version: int
    ) -> list[SchemaEvolution]:
        """Get changes between two versions."""
        schema = self.get_schema(subject)
        if not schema:
            return []

        from_v = schema.get_version(from_version)
        to_v = schema.get_version(to_version)

        if not from_v or not to_v:
            return []

        _, evolutions = self.compatibility_checker.check_compatibility(
            from_v.schema_definition,
            to_v.schema_definition,
            CompatibilityMode.NONE
        )
        return evolutions

    def evolve_schema(
        self,
        subject: str,
        changes: list[dict[str, Any]]
    ) -> Optional[SchemaVersion]:
        """Apply evolution changes to create a new version."""
        schema = self.get_schema(subject)
        if not schema or not schema.latest_version:
            return None

        evolved = self.evolver.evolve_schema(
            schema.latest_version.schema_definition,
            changes
        )

        # Check compatibility
        compatible, _ = self.check_compatibility(subject, evolved)
        if not compatible:
            raise ValueError("Evolution would create incompatible schema")

        return schema.add_version(evolved)

    def create_message_validator(self) -> MessageValidator:
        """Create a message validator instance."""
        return MessageValidator(self)

    def get_registry_stats(self) -> dict[str, Any]:
        """Get registry statistics."""
        total_versions = sum(s.version_count for s in self.schemas.values())

        by_type: dict[str, int] = {}
        for schema in self.schemas.values():
            type_key = schema.schema_type.value
            by_type[type_key] = by_type.get(type_key, 0) + 1

        by_compatibility: dict[str, int] = {}
        for schema in self.schemas.values():
            mode = schema.compatibility_mode.value
            by_compatibility[mode] = by_compatibility.get(mode, 0) + 1

        return {
            "total_subjects": len(self.subjects),
            "total_schemas": len(self.schemas),
            "total_versions": total_versions,
            "by_type": by_type,
            "by_compatibility_mode": by_compatibility
        }

    def export_schema(self, subject: str, format: str = "json") -> str:
        """Export schema definition."""
        schema = self.get_schema(subject)
        if not schema or not schema.latest_version:
            return ""

        if format == "json":
            return json.dumps(schema.latest_version.schema_definition, indent=2)
        elif format == "typescript":
            return self._to_typescript(schema.latest_version.schema_definition)
        else:
            return json.dumps(schema.latest_version.schema_definition)

    def _to_typescript(self, schema: dict[str, Any]) -> str:
        """Convert JSON schema to TypeScript interface."""
        lines = ["interface Message {"]

        for prop_name, prop_def in schema.get("properties", {}).items():
            ts_type = self._json_type_to_ts(prop_def.get("type", "any"))
            required = prop_name in schema.get("required", [])
            optional = "" if required else "?"
            lines.append(f"  {prop_name}{optional}: {ts_type};")

        lines.append("}")
        return "\n".join(lines)

    def _json_type_to_ts(self, json_type: str) -> str:
        """Convert JSON type to TypeScript type."""
        mapping = {
            "string": "string",
            "integer": "number",
            "number": "number",
            "boolean": "boolean",
            "array": "any[]",
            "object": "Record<string, any>",
            "null": "null"
        }
        return mapping.get(json_type, "any")


# Global instance
schema_registry_engine = SchemaRegistryEngine()
