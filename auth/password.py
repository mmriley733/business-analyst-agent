"""
Password Hashing
Owner: Dev (Coder Agent)

Secure password hashing using bcrypt.
"""

import hashlib
import hmac
import os
import secrets
from typing import Tuple


def _get_bcrypt():
    """Lazy import bcrypt to allow fallback."""
    try:
        import bcrypt
        return bcrypt
    except ImportError:
        return None


def hash_password(password: str) -> str:
    """
    Hash a password using bcrypt.

    Args:
        password: Plain text password

    Returns:
        Hashed password string

    Falls back to PBKDF2 if bcrypt is not available.
    """
    bcrypt = _get_bcrypt()

    if bcrypt:
        salt = bcrypt.gensalt(rounds=12)
        hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
        return hashed.decode('utf-8')
    else:
        # Fallback to PBKDF2
        return _pbkdf2_hash(password)


def verify_password(password: str, hashed: str) -> bool:
    """
    Verify a password against a hash.

    Args:
        password: Plain text password to verify
        hashed: Stored password hash

    Returns:
        True if password matches
    """
    bcrypt = _get_bcrypt()

    if hashed.startswith('pbkdf2:'):
        # PBKDF2 fallback hash
        return _pbkdf2_verify(password, hashed)
    elif bcrypt:
        try:
            return bcrypt.checkpw(
                password.encode('utf-8'),
                hashed.encode('utf-8')
            )
        except Exception:
            return False
    else:
        return False


def _pbkdf2_hash(password: str, iterations: int = 260000) -> str:
    """
    Hash password using PBKDF2-SHA256.

    Args:
        password: Plain text password
        iterations: Number of iterations

    Returns:
        Hash string in format: pbkdf2:sha256:iterations$salt$hash
    """
    salt = secrets.token_hex(16)
    hash_bytes = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        salt.encode('utf-8'),
        iterations,
        dklen=32
    )
    hash_hex = hash_bytes.hex()
    return f"pbkdf2:sha256:{iterations}${salt}${hash_hex}"


def _pbkdf2_verify(password: str, hashed: str) -> bool:
    """
    Verify password against PBKDF2 hash.

    Args:
        password: Plain text password
        hashed: PBKDF2 hash string

    Returns:
        True if password matches
    """
    try:
        # Parse hash string
        parts = hashed.split('$')
        if len(parts) != 3:
            return False

        method_parts = parts[0].split(':')
        if len(method_parts) != 3 or method_parts[0] != 'pbkdf2':
            return False

        algorithm = method_parts[1]
        iterations = int(method_parts[2])
        salt = parts[1]
        stored_hash = parts[2]

        # Compute hash
        hash_bytes = hashlib.pbkdf2_hmac(
            algorithm,
            password.encode('utf-8'),
            salt.encode('utf-8'),
            iterations,
            dklen=32
        )
        computed_hash = hash_bytes.hex()

        # Constant-time comparison
        return hmac.compare_digest(stored_hash, computed_hash)
    except Exception:
        return False


def generate_password(length: int = 16) -> str:
    """
    Generate a secure random password.

    Args:
        length: Password length (default 16)

    Returns:
        Random password string
    """
    alphabet = (
        'abcdefghijklmnopqrstuvwxyz'
        'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
        '0123456789'
        '!@#$%^&*'
    )
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def check_password_strength(password: str) -> Tuple[bool, str]:
    """
    Check password strength.

    Args:
        password: Password to check

    Returns:
        Tuple of (is_valid, message)
    """
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"

    has_lower = any(c.islower() for c in password)
    has_upper = any(c.isupper() for c in password)
    has_digit = any(c.isdigit() for c in password)
    has_special = any(c in '!@#$%^&*()_+-=[]{}|;:,.<>?' for c in password)

    if not has_lower:
        return False, "Password must contain at least one lowercase letter"
    if not has_upper:
        return False, "Password must contain at least one uppercase letter"
    if not has_digit:
        return False, "Password must contain at least one digit"
    if not has_special:
        return False, "Password must contain at least one special character"

    return True, "Password is strong"


def generate_reset_token() -> str:
    """Generate a secure password reset token."""
    return secrets.token_urlsafe(32)


def generate_verification_token() -> str:
    """Generate a secure email verification token."""
    return secrets.token_urlsafe(32)
