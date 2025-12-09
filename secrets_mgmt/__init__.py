"""
Secrets Management
Owner: Dev (Coder Agent)

Secure credential storage with encryption and external provider support.
"""

from .models import Secret, SecretCreate, SecretReference
from .encryption import EncryptionService, Fernet as FernetEncryption
from .service import SecretsService
from .providers import (
    SecretProvider,
    LocalSecretProvider,
    VaultProvider,
    AWSSecretsProvider,
)
from .injector import SecretInjector

__all__ = [
    # Models
    "Secret",
    "SecretCreate",
    "SecretReference",
    # Encryption
    "EncryptionService",
    "FernetEncryption",
    # Service
    "SecretsService",
    # Providers
    "SecretProvider",
    "LocalSecretProvider",
    "VaultProvider",
    "AWSSecretsProvider",
    # Injector
    "SecretInjector",
]
