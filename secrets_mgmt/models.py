"""
Secrets Models
Owner: Dev (Coder Agent)

Data models for secrets and credentials.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid


class SecretType(Enum):
    """Type of secret."""
    API_KEY = "api_key"
    PASSWORD = "password"
    TOKEN = "token"
    CERTIFICATE = "certificate"
    SSH_KEY = "ssh_key"
    DATABASE_URL = "database_url"
    GENERIC = "generic"


class SecretProvider(Enum):
    """Secret storage provider."""
    LOCAL = "local"
    VAULT = "vault"
    AWS_SECRETS = "aws_secrets_manager"
    AZURE_KEYVAULT = "azure_keyvault"
    GCP_SECRETS = "gcp_secret_manager"


@dataclass
class Secret:
    """Secret model (metadata only, value not stored in memory)."""
    id: str
    name: str
    key: str  # Unique key for referencing
    secret_type: SecretType
    tenant_id: Optional[str] = None
    description: Optional[str] = None
    provider: SecretProvider = SecretProvider.LOCAL
    provider_path: Optional[str] = None  # Path in external provider
    version: int = 1
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None
    created_by: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "key": self.key,
            "secret_type": self.secret_type.value,
            "tenant_id": self.tenant_id,
            "description": self.description,
            "provider": self.provider.value,
            "provider_path": self.provider_path,
            "version": self.version,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "created_by": self.created_by,
            "tags": self.tags,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Secret":
        return cls(
            id=data["id"],
            name=data["name"],
            key=data["key"],
            secret_type=SecretType(data.get("secret_type", "generic")),
            tenant_id=data.get("tenant_id"),
            description=data.get("description"),
            provider=SecretProvider(data.get("provider", "local")),
            provider_path=data.get("provider_path"),
            version=data.get("version", 1),
            created_at=datetime.fromisoformat(data["created_at"]) if isinstance(data.get("created_at"), str) else data.get("created_at", datetime.utcnow()),
            updated_at=datetime.fromisoformat(data["updated_at"]) if isinstance(data.get("updated_at"), str) else data.get("updated_at", datetime.utcnow()),
            expires_at=datetime.fromisoformat(data["expires_at"]) if data.get("expires_at") else None,
            created_by=data.get("created_by"),
            tags=data.get("tags", []),
            metadata=data.get("metadata", {}),
        )

    @property
    def is_expired(self) -> bool:
        if not self.expires_at:
            return False
        return datetime.utcnow() > self.expires_at


@dataclass
class SecretCreate:
    """Secret creation request."""
    name: str
    key: str
    value: str  # The actual secret value (will be encrypted)
    secret_type: SecretType = SecretType.GENERIC
    tenant_id: Optional[str] = None
    description: Optional[str] = None
    provider: SecretProvider = SecretProvider.LOCAL
    expires_days: Optional[int] = None
    tags: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class SecretUpdate:
    """Secret update request."""
    value: Optional[str] = None  # New value (will be encrypted)
    description: Optional[str] = None
    expires_days: Optional[int] = None
    tags: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class SecretReference:
    """Reference to a secret for injection."""
    key: str
    env_var: Optional[str] = None  # Environment variable name
    file_path: Optional[str] = None  # File path to write secret
    template_key: Optional[str] = None  # Key in template

    @classmethod
    def from_string(cls, ref: str) -> "SecretReference":
        """
        Parse a secret reference string.

        Formats:
        - "secret_key" - Just the key
        - "secret_key:ENV_VAR" - Key and env var
        - "secret_key:ENV_VAR:/path/to/file" - Key, env var, and file
        """
        parts = ref.split(":")
        return cls(
            key=parts[0],
            env_var=parts[1] if len(parts) > 1 else None,
            file_path=parts[2] if len(parts) > 2 else None,
        )


@dataclass
class SecretValue:
    """Decrypted secret value (short-lived, for immediate use)."""
    key: str
    value: str
    version: int
    retrieved_at: datetime = field(default_factory=datetime.utcnow)

    def __repr__(self) -> str:
        # Never show actual value in repr
        return f"SecretValue(key='{self.key}', value='***', version={self.version})"


@dataclass
class SecretAuditLog:
    """Audit log entry for secret access."""
    id: str
    secret_id: str
    action: str  # created, read, updated, deleted
    user_id: Optional[str] = None
    ip_address: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.utcnow)
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "secret_id": self.secret_id,
            "action": self.action,
            "user_id": self.user_id,
            "ip_address": self.ip_address,
            "timestamp": self.timestamp.isoformat(),
            "details": self.details,
        }
