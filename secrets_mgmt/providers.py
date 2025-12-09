"""
Secret Providers
Owner: Dev (Coder Agent)

External secret provider integrations.
"""

import os
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class SecretProvider(ABC):
    """Abstract base class for secret providers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name."""
        pass

    @abstractmethod
    async def get_secret(self, path: str) -> Optional[str]:
        """Get a secret value by path."""
        pass

    @abstractmethod
    async def set_secret(self, path: str, value: str) -> bool:
        """Set a secret value at path."""
        pass

    @abstractmethod
    async def delete_secret(self, path: str) -> bool:
        """Delete a secret at path."""
        pass

    @abstractmethod
    async def list_secrets(self, prefix: str = "") -> list:
        """List secret paths with optional prefix."""
        pass


class LocalSecretProvider(SecretProvider):
    """
    Local encrypted file-based secret storage.

    Stores secrets in an encrypted local file. Suitable for development
    and single-node deployments.
    """

    def __init__(
        self,
        storage_path: str = ".secrets",
        encryption_key: Optional[str] = None,
    ):
        self.storage_path = storage_path
        self._secrets: Dict[str, str] = {}
        self._loaded = False

        from .encryption import Fernet
        self._encryption = Fernet(encryption_key)

    @property
    def name(self) -> str:
        return "local"

    def _ensure_loaded(self):
        """Load secrets from file if not already loaded."""
        if self._loaded:
            return

        import json

        if os.path.exists(self.storage_path):
            try:
                with open(self.storage_path, "r") as f:
                    encrypted_data = f.read()
                if encrypted_data:
                    decrypted = self._encryption.decrypt(encrypted_data)
                    self._secrets = json.loads(decrypted)
            except Exception as e:
                logger.error(f"Failed to load secrets: {e}")
                self._secrets = {}

        self._loaded = True

    def _save(self):
        """Save secrets to file."""
        import json

        data = json.dumps(self._secrets)
        encrypted = self._encryption.encrypt(data)

        # Create directory if needed
        os.makedirs(os.path.dirname(self.storage_path) or ".", exist_ok=True)

        with open(self.storage_path, "w") as f:
            f.write(encrypted)

    async def get_secret(self, path: str) -> Optional[str]:
        """Get a secret value by path."""
        self._ensure_loaded()
        return self._secrets.get(path)

    async def set_secret(self, path: str, value: str) -> bool:
        """Set a secret value at path."""
        self._ensure_loaded()
        self._secrets[path] = value
        self._save()
        return True

    async def delete_secret(self, path: str) -> bool:
        """Delete a secret at path."""
        self._ensure_loaded()
        if path in self._secrets:
            del self._secrets[path]
            self._save()
            return True
        return False

    async def list_secrets(self, prefix: str = "") -> list:
        """List secret paths with optional prefix."""
        self._ensure_loaded()
        if prefix:
            return [k for k in self._secrets.keys() if k.startswith(prefix)]
        return list(self._secrets.keys())


class VaultProvider(SecretProvider):
    """
    HashiCorp Vault secret provider.

    Integrates with Vault for enterprise secret management.
    """

    def __init__(
        self,
        url: Optional[str] = None,
        token: Optional[str] = None,
        mount_point: str = "secret",
    ):
        self.url = url or os.getenv("VAULT_ADDR", "http://localhost:8200")
        self.token = token or os.getenv("VAULT_TOKEN")
        self.mount_point = mount_point
        self._client = None

    @property
    def name(self) -> str:
        return "vault"

    def _get_client(self):
        """Get or create Vault client."""
        if self._client is None:
            try:
                import hvac
                self._client = hvac.Client(url=self.url, token=self.token)
            except ImportError:
                raise ImportError("hvac package required: pip install hvac")
        return self._client

    async def get_secret(self, path: str) -> Optional[str]:
        """Get a secret from Vault."""
        client = self._get_client()
        try:
            response = client.secrets.kv.v2.read_secret_version(
                path=path,
                mount_point=self.mount_point,
            )
            data = response.get("data", {}).get("data", {})
            return data.get("value")
        except Exception as e:
            logger.error(f"Vault get_secret error: {e}")
            return None

    async def set_secret(self, path: str, value: str) -> bool:
        """Set a secret in Vault."""
        client = self._get_client()
        try:
            client.secrets.kv.v2.create_or_update_secret(
                path=path,
                secret={"value": value},
                mount_point=self.mount_point,
            )
            return True
        except Exception as e:
            logger.error(f"Vault set_secret error: {e}")
            return False

    async def delete_secret(self, path: str) -> bool:
        """Delete a secret from Vault."""
        client = self._get_client()
        try:
            client.secrets.kv.v2.delete_metadata_and_all_versions(
                path=path,
                mount_point=self.mount_point,
            )
            return True
        except Exception as e:
            logger.error(f"Vault delete_secret error: {e}")
            return False

    async def list_secrets(self, prefix: str = "") -> list:
        """List secrets in Vault."""
        client = self._get_client()
        try:
            response = client.secrets.kv.v2.list_secrets(
                path=prefix,
                mount_point=self.mount_point,
            )
            keys = response.get("data", {}).get("keys", [])
            return [f"{prefix}/{k}" if prefix else k for k in keys]
        except Exception as e:
            logger.error(f"Vault list_secrets error: {e}")
            return []


class AWSSecretsProvider(SecretProvider):
    """
    AWS Secrets Manager provider.

    Integrates with AWS Secrets Manager for cloud-based secret storage.
    """

    def __init__(
        self,
        region: Optional[str] = None,
        access_key: Optional[str] = None,
        secret_key: Optional[str] = None,
    ):
        self.region = region or os.getenv("AWS_REGION", "us-east-1")
        self.access_key = access_key or os.getenv("AWS_ACCESS_KEY_ID")
        self.secret_key = secret_key or os.getenv("AWS_SECRET_ACCESS_KEY")
        self._client = None

    @property
    def name(self) -> str:
        return "aws_secrets_manager"

    def _get_client(self):
        """Get or create boto3 client."""
        if self._client is None:
            try:
                import boto3
                self._client = boto3.client(
                    "secretsmanager",
                    region_name=self.region,
                    aws_access_key_id=self.access_key,
                    aws_secret_access_key=self.secret_key,
                )
            except ImportError:
                raise ImportError("boto3 package required: pip install boto3")
        return self._client

    async def get_secret(self, path: str) -> Optional[str]:
        """Get a secret from AWS Secrets Manager."""
        client = self._get_client()
        try:
            response = client.get_secret_value(SecretId=path)
            return response.get("SecretString")
        except client.exceptions.ResourceNotFoundException:
            return None
        except Exception as e:
            logger.error(f"AWS get_secret error: {e}")
            return None

    async def set_secret(self, path: str, value: str) -> bool:
        """Set a secret in AWS Secrets Manager."""
        client = self._get_client()
        try:
            # Try to update existing secret
            try:
                client.put_secret_value(SecretId=path, SecretString=value)
            except client.exceptions.ResourceNotFoundException:
                # Create new secret
                client.create_secret(Name=path, SecretString=value)
            return True
        except Exception as e:
            logger.error(f"AWS set_secret error: {e}")
            return False

    async def delete_secret(self, path: str) -> bool:
        """Delete a secret from AWS Secrets Manager."""
        client = self._get_client()
        try:
            client.delete_secret(
                SecretId=path,
                ForceDeleteWithoutRecovery=True,
            )
            return True
        except Exception as e:
            logger.error(f"AWS delete_secret error: {e}")
            return False

    async def list_secrets(self, prefix: str = "") -> list:
        """List secrets in AWS Secrets Manager."""
        client = self._get_client()
        try:
            secrets = []
            paginator = client.get_paginator("list_secrets")
            for page in paginator.paginate():
                for secret in page.get("SecretList", []):
                    name = secret["Name"]
                    if prefix and not name.startswith(prefix):
                        continue
                    secrets.append(name)
            return secrets
        except Exception as e:
            logger.error(f"AWS list_secrets error: {e}")
            return []


class EnvironmentProvider(SecretProvider):
    """
    Environment variable provider.

    Reads secrets from environment variables.
    Useful for containerized deployments.
    """

    def __init__(self, prefix: str = "SECRET_"):
        self.prefix = prefix

    @property
    def name(self) -> str:
        return "environment"

    async def get_secret(self, path: str) -> Optional[str]:
        """Get a secret from environment variables."""
        env_name = f"{self.prefix}{path.upper().replace('/', '_')}"
        return os.getenv(env_name)

    async def set_secret(self, path: str, value: str) -> bool:
        """Set environment variable (only for current process)."""
        env_name = f"{self.prefix}{path.upper().replace('/', '_')}"
        os.environ[env_name] = value
        return True

    async def delete_secret(self, path: str) -> bool:
        """Unset environment variable."""
        env_name = f"{self.prefix}{path.upper().replace('/', '_')}"
        if env_name in os.environ:
            del os.environ[env_name]
            return True
        return False

    async def list_secrets(self, prefix: str = "") -> list:
        """List secrets from environment variables."""
        full_prefix = f"{self.prefix}{prefix.upper().replace('/', '_')}"
        return [
            k[len(self.prefix):].lower().replace("_", "/")
            for k in os.environ.keys()
            if k.startswith(full_prefix)
        ]


# Provider registry
_PROVIDERS: Dict[str, type] = {
    "local": LocalSecretProvider,
    "vault": VaultProvider,
    "aws_secrets_manager": AWSSecretsProvider,
    "environment": EnvironmentProvider,
}


def get_secret_provider(
    name: str,
    **kwargs,
) -> SecretProvider:
    """Get a secret provider by name."""
    if name not in _PROVIDERS:
        raise ValueError(f"Unknown secret provider: {name}")
    return _PROVIDERS[name](**kwargs)
