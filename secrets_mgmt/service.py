"""
Secrets Service
Owner: Dev (Coder Agent)

Core service for secret management operations.
"""

import uuid
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
import logging

from .models import (
    Secret,
    SecretCreate,
    SecretUpdate,
    SecretValue,
    SecretAuditLog,
    SecretType,
    SecretProvider as SecretProviderEnum,
)
from .encryption import EncryptionService, Fernet
from .providers import SecretProvider, LocalSecretProvider

logger = logging.getLogger(__name__)


class SecretError(Exception):
    """Secret-related error."""
    pass


class SecretsService:
    """
    Secrets management service.

    Features:
    - Create, read, update, delete secrets
    - Encryption at rest
    - External provider support
    - Audit logging
    - Version tracking
    """

    def __init__(
        self,
        encryption: Optional[EncryptionService] = None,
        provider: Optional[SecretProvider] = None,
        store: Optional[Any] = None,
    ):
        """
        Initialize secrets service.

        Args:
            encryption: Encryption service for local secrets
            provider: External secret provider
            store: Metadata storage backend
        """
        self.encryption = encryption or Fernet()
        self.provider = provider or LocalSecretProvider()
        self.store = store or InMemorySecretStore()
        self._audit_logs: List[SecretAuditLog] = []

    async def create_secret(
        self,
        data: SecretCreate,
        created_by: Optional[str] = None,
    ) -> Secret:
        """
        Create a new secret.

        Args:
            data: Secret creation data
            created_by: User ID who created the secret

        Returns:
            Created secret (metadata only)
        """
        # Check if key already exists
        existing = await self.store.get_by_key(data.key, data.tenant_id)
        if existing:
            raise SecretError(f"Secret with key '{data.key}' already exists")

        # Create secret metadata
        secret = Secret(
            id=str(uuid.uuid4()),
            name=data.name,
            key=data.key,
            secret_type=data.secret_type,
            tenant_id=data.tenant_id,
            description=data.description,
            provider=data.provider,
            provider_path=self._get_provider_path(data.key, data.tenant_id),
            expires_at=datetime.utcnow() + timedelta(days=data.expires_days) if data.expires_days else None,
            created_by=created_by,
            tags=data.tags or [],
            metadata=data.metadata or {},
        )

        # Store encrypted value
        if data.provider == SecretProviderEnum.LOCAL:
            encrypted = self.encryption.encrypt(data.value)
            await self.provider.set_secret(secret.provider_path, encrypted)
        else:
            await self.provider.set_secret(secret.provider_path, data.value)

        # Store metadata
        await self.store.create(secret)

        # Audit log
        self._log_audit(secret.id, "created", created_by)

        logger.info(f"Secret created: {secret.key}")
        return secret

    async def get_secret(
        self,
        key: str,
        tenant_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Optional[SecretValue]:
        """
        Get a secret value.

        Args:
            key: Secret key
            tenant_id: Tenant ID for isolation
            user_id: User ID for audit

        Returns:
            SecretValue with decrypted value
        """
        secret = await self.store.get_by_key(key, tenant_id)
        if not secret:
            return None

        if secret.is_expired:
            logger.warning(f"Attempted to access expired secret: {key}")
            return None

        # Get value from provider
        encrypted = await self.provider.get_secret(secret.provider_path)
        if not encrypted:
            return None

        # Decrypt if local provider
        if secret.provider == SecretProviderEnum.LOCAL:
            value = self.encryption.decrypt(encrypted)
        else:
            value = encrypted

        # Audit log
        self._log_audit(secret.id, "read", user_id)

        return SecretValue(
            key=secret.key,
            value=value,
            version=secret.version,
        )

    async def update_secret(
        self,
        key: str,
        update: SecretUpdate,
        tenant_id: Optional[str] = None,
        updated_by: Optional[str] = None,
    ) -> Secret:
        """
        Update a secret.

        Args:
            key: Secret key
            update: Update data
            tenant_id: Tenant ID
            updated_by: User ID

        Returns:
            Updated secret metadata
        """
        secret = await self.store.get_by_key(key, tenant_id)
        if not secret:
            raise SecretError(f"Secret '{key}' not found")

        # Update value if provided
        if update.value is not None:
            if secret.provider == SecretProviderEnum.LOCAL:
                encrypted = self.encryption.encrypt(update.value)
                await self.provider.set_secret(secret.provider_path, encrypted)
            else:
                await self.provider.set_secret(secret.provider_path, update.value)

            secret.version += 1

        # Update metadata
        if update.description is not None:
            secret.description = update.description
        if update.expires_days is not None:
            secret.expires_at = datetime.utcnow() + timedelta(days=update.expires_days)
        if update.tags is not None:
            secret.tags = update.tags
        if update.metadata is not None:
            secret.metadata.update(update.metadata)

        secret.updated_at = datetime.utcnow()

        await self.store.update(secret)

        # Audit log
        self._log_audit(secret.id, "updated", updated_by)

        logger.info(f"Secret updated: {key}")
        return secret

    async def delete_secret(
        self,
        key: str,
        tenant_id: Optional[str] = None,
        deleted_by: Optional[str] = None,
    ) -> bool:
        """
        Delete a secret.

        Args:
            key: Secret key
            tenant_id: Tenant ID
            deleted_by: User ID

        Returns:
            True if deleted
        """
        secret = await self.store.get_by_key(key, tenant_id)
        if not secret:
            raise SecretError(f"Secret '{key}' not found")

        # Delete value from provider
        await self.provider.delete_secret(secret.provider_path)

        # Delete metadata
        await self.store.delete(secret.id)

        # Audit log
        self._log_audit(secret.id, "deleted", deleted_by)

        logger.info(f"Secret deleted: {key}")
        return True

    async def list_secrets(
        self,
        tenant_id: Optional[str] = None,
        secret_type: Optional[SecretType] = None,
        tags: Optional[List[str]] = None,
    ) -> List[Secret]:
        """
        List secrets (metadata only, no values).

        Args:
            tenant_id: Filter by tenant
            secret_type: Filter by type
            tags: Filter by tags

        Returns:
            List of secret metadata
        """
        return await self.store.list(
            tenant_id=tenant_id,
            secret_type=secret_type,
            tags=tags,
        )

    async def rotate_secret(
        self,
        key: str,
        new_value: str,
        tenant_id: Optional[str] = None,
        rotated_by: Optional[str] = None,
    ) -> Secret:
        """
        Rotate a secret to a new value.

        Args:
            key: Secret key
            new_value: New secret value
            tenant_id: Tenant ID
            rotated_by: User ID

        Returns:
            Updated secret
        """
        update = SecretUpdate(value=new_value)
        secret = await self.update_secret(key, update, tenant_id, rotated_by)

        self._log_audit(secret.id, "rotated", rotated_by)

        logger.info(f"Secret rotated: {key} (version {secret.version})")
        return secret

    async def get_audit_logs(
        self,
        secret_id: Optional[str] = None,
        action: Optional[str] = None,
        limit: int = 100,
    ) -> List[SecretAuditLog]:
        """Get audit logs for secrets."""
        logs = self._audit_logs

        if secret_id:
            logs = [l for l in logs if l.secret_id == secret_id]
        if action:
            logs = [l for l in logs if l.action == action]

        return sorted(logs, key=lambda l: l.timestamp, reverse=True)[:limit]

    def _get_provider_path(
        self,
        key: str,
        tenant_id: Optional[str] = None,
    ) -> str:
        """Generate provider path for a secret."""
        if tenant_id:
            return f"tenants/{tenant_id}/secrets/{key}"
        return f"secrets/{key}"

    def _log_audit(
        self,
        secret_id: str,
        action: str,
        user_id: Optional[str] = None,
    ):
        """Log an audit event."""
        log = SecretAuditLog(
            id=str(uuid.uuid4()),
            secret_id=secret_id,
            action=action,
            user_id=user_id,
        )
        self._audit_logs.append(log)


class InMemorySecretStore:
    """In-memory secret metadata storage."""

    def __init__(self):
        self._secrets: Dict[str, Secret] = {}

    async def create(self, secret: Secret):
        self._secrets[secret.id] = secret

    async def get(self, secret_id: str) -> Optional[Secret]:
        return self._secrets.get(secret_id)

    async def get_by_key(
        self,
        key: str,
        tenant_id: Optional[str] = None,
    ) -> Optional[Secret]:
        for secret in self._secrets.values():
            if secret.key == key:
                if tenant_id is None or secret.tenant_id == tenant_id:
                    return secret
        return None

    async def update(self, secret: Secret):
        self._secrets[secret.id] = secret

    async def delete(self, secret_id: str):
        if secret_id in self._secrets:
            del self._secrets[secret_id]

    async def list(
        self,
        tenant_id: Optional[str] = None,
        secret_type: Optional[SecretType] = None,
        tags: Optional[List[str]] = None,
    ) -> List[Secret]:
        result = []
        for secret in self._secrets.values():
            if tenant_id and secret.tenant_id != tenant_id:
                continue
            if secret_type and secret.secret_type != secret_type:
                continue
            if tags and not all(t in secret.tags for t in tags):
                continue
            result.append(secret)
        return result
