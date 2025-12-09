"""
Encryption Service
Owner: Dev (Coder Agent)

Provides encryption at rest for secrets.
"""

import base64
import os
from abc import ABC, abstractmethod
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class EncryptionService(ABC):
    """Abstract base class for encryption services."""

    @abstractmethod
    def encrypt(self, plaintext: str) -> str:
        """Encrypt plaintext and return ciphertext."""
        pass

    @abstractmethod
    def decrypt(self, ciphertext: str) -> str:
        """Decrypt ciphertext and return plaintext."""
        pass


class Fernet(EncryptionService):
    """
    Fernet symmetric encryption.

    Uses the cryptography library's Fernet implementation
    which provides AES-128-CBC with HMAC-SHA256.
    """

    def __init__(self, key: Optional[str] = None):
        """
        Initialize Fernet encryption.

        Args:
            key: Base64-encoded encryption key (32 bytes).
                 If not provided, reads from ENCRYPTION_KEY env var.
        """
        self._key = key or os.getenv("ENCRYPTION_KEY")
        if not self._key:
            logger.warning("No encryption key provided, generating ephemeral key")
            self._key = self._generate_key()

        self._fernet = None

    def _get_fernet(self):
        """Lazy-load Fernet instance."""
        if self._fernet is None:
            try:
                from cryptography.fernet import Fernet as CryptoFernet
                self._fernet = CryptoFernet(self._key.encode())
            except ImportError:
                raise ImportError(
                    "cryptography package required: pip install cryptography"
                )
        return self._fernet

    @staticmethod
    def _generate_key() -> str:
        """Generate a new Fernet key."""
        try:
            from cryptography.fernet import Fernet as CryptoFernet
            return CryptoFernet.generate_key().decode()
        except ImportError:
            # Fallback: generate a compatible key
            return base64.urlsafe_b64encode(os.urandom(32)).decode()

    def encrypt(self, plaintext: str) -> str:
        """Encrypt plaintext using Fernet."""
        fernet = self._get_fernet()
        encrypted = fernet.encrypt(plaintext.encode())
        return encrypted.decode()

    def decrypt(self, ciphertext: str) -> str:
        """Decrypt ciphertext using Fernet."""
        fernet = self._get_fernet()
        decrypted = fernet.decrypt(ciphertext.encode())
        return decrypted.decode()


class AESEncryption(EncryptionService):
    """
    AES-256-GCM encryption.

    Provides authenticated encryption with associated data.
    """

    def __init__(self, key: Optional[str] = None):
        """
        Initialize AES encryption.

        Args:
            key: Base64-encoded 32-byte key.
        """
        self._key_b64 = key or os.getenv("ENCRYPTION_KEY")
        if not self._key_b64:
            logger.warning("No encryption key provided, generating ephemeral key")
            self._key_b64 = base64.b64encode(os.urandom(32)).decode()

        self._key = base64.b64decode(self._key_b64)

    def encrypt(self, plaintext: str) -> str:
        """Encrypt using AES-256-GCM."""
        try:
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        except ImportError:
            raise ImportError(
                "cryptography package required: pip install cryptography"
            )

        # Generate random nonce
        nonce = os.urandom(12)

        # Encrypt
        aesgcm = AESGCM(self._key)
        ciphertext = aesgcm.encrypt(nonce, plaintext.encode(), None)

        # Combine nonce and ciphertext
        combined = nonce + ciphertext
        return base64.b64encode(combined).decode()

    def decrypt(self, ciphertext: str) -> str:
        """Decrypt using AES-256-GCM."""
        try:
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        except ImportError:
            raise ImportError(
                "cryptography package required: pip install cryptography"
            )

        # Decode and split nonce and ciphertext
        combined = base64.b64decode(ciphertext)
        nonce = combined[:12]
        encrypted = combined[12:]

        # Decrypt
        aesgcm = AESGCM(self._key)
        plaintext = aesgcm.decrypt(nonce, encrypted, None)
        return plaintext.decode()


class NoEncryption(EncryptionService):
    """
    No encryption (for development/testing only).

    WARNING: Do not use in production!
    """

    def __init__(self):
        logger.warning("Using NoEncryption - NOT SECURE FOR PRODUCTION")

    def encrypt(self, plaintext: str) -> str:
        """Return base64-encoded plaintext (not secure!)."""
        return base64.b64encode(plaintext.encode()).decode()

    def decrypt(self, ciphertext: str) -> str:
        """Return decoded plaintext."""
        return base64.b64decode(ciphertext).decode()


def get_encryption_service(
    encryption_type: str = "fernet",
    key: Optional[str] = None,
) -> EncryptionService:
    """
    Get an encryption service instance.

    Args:
        encryption_type: Type of encryption ("fernet", "aes", "none")
        key: Encryption key

    Returns:
        EncryptionService instance
    """
    if encryption_type == "fernet":
        return Fernet(key)
    elif encryption_type == "aes":
        return AESEncryption(key)
    elif encryption_type == "none":
        return NoEncryption()
    else:
        raise ValueError(f"Unknown encryption type: {encryption_type}")


def generate_encryption_key(key_type: str = "fernet") -> str:
    """
    Generate a new encryption key.

    Args:
        key_type: Type of key to generate

    Returns:
        Base64-encoded key
    """
    if key_type == "fernet":
        return Fernet._generate_key()
    elif key_type == "aes":
        return base64.b64encode(os.urandom(32)).decode()
    else:
        raise ValueError(f"Unknown key type: {key_type}")
