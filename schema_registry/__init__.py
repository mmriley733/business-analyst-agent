"""
Message Schema Registry
Owner: Mercury (NATS Agent)

Centralized schema registry for all inter-agent messages with
versioning, validation, compatibility checking, and schema evolution.
"""

from .engine import (
    SchemaRegistryEngine,
    Schema,
    SchemaVersion,
    SchemaType,
    CompatibilityMode,
    ValidationResult,
    SchemaEvolution,
    EvolutionType,
    SchemaValidator,
    CompatibilityChecker,
    SchemaEvolver,
    MessageValidator,
    schema_registry_engine,
)

__all__ = [
    "SchemaRegistryEngine",
    "Schema",
    "SchemaVersion",
    "SchemaType",
    "CompatibilityMode",
    "ValidationResult",
    "SchemaEvolution",
    "EvolutionType",
    "SchemaValidator",
    "CompatibilityChecker",
    "SchemaEvolver",
    "MessageValidator",
    "schema_registry_engine",
]
