"""
JWT Token Management
Owner: Dev (Coder Agent)

Provides JWT creation, verification, and management.
"""

import os
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import jwt

from .models import TokenData, UserRole


@dataclass
class JWTConfig:
    """JWT configuration."""
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7
    issuer: str = "agent-suite"
    audience: str = "agent-suite-api"

    @classmethod
    def from_env(cls) -> "JWTConfig":
        """Create config from environment variables."""
        return cls(
            secret_key=os.getenv("JWT_SECRET_KEY", "dev-secret-change-in-production"),
            algorithm=os.getenv("JWT_ALGORITHM", "HS256"),
            access_token_expire_minutes=int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "60")),
            refresh_token_expire_days=int(os.getenv("JWT_REFRESH_TOKEN_EXPIRE_DAYS", "7")),
            issuer=os.getenv("JWT_ISSUER", "agent-suite"),
            audience=os.getenv("JWT_AUDIENCE", "agent-suite-api"),
        )


# Default config
_config: Optional[JWTConfig] = None


def get_config() -> JWTConfig:
    """Get JWT configuration."""
    global _config
    if _config is None:
        _config = JWTConfig.from_env()
    return _config


def configure_jwt(config: JWTConfig):
    """Set JWT configuration."""
    global _config
    _config = config


def create_access_token(
    user_id: str,
    email: str,
    role: UserRole,
    tenant_id: Optional[str] = None,
    scopes: Optional[List[str]] = None,
    config: Optional[JWTConfig] = None,
) -> str:
    """
    Create an access token.

    Args:
        user_id: User ID to encode
        email: User email
        role: User role
        tenant_id: Optional tenant ID for multi-tenancy
        scopes: Optional list of permission scopes
        config: Optional JWT configuration

    Returns:
        Encoded JWT access token
    """
    cfg = config or get_config()
    now = datetime.utcnow()
    expire = now + timedelta(minutes=cfg.access_token_expire_minutes)

    payload = {
        "sub": user_id,
        "email": email,
        "role": role.value,
        "tenant_id": tenant_id,
        "scopes": scopes or [],
        "type": "access",
        "iat": now,
        "exp": expire,
        "iss": cfg.issuer,
        "aud": cfg.audience,
        "jti": str(uuid.uuid4()),
    }

    return jwt.encode(payload, cfg.secret_key, algorithm=cfg.algorithm)


def create_refresh_token(
    user_id: str,
    config: Optional[JWTConfig] = None,
) -> str:
    """
    Create a refresh token.

    Args:
        user_id: User ID to encode
        config: Optional JWT configuration

    Returns:
        Encoded JWT refresh token
    """
    cfg = config or get_config()
    now = datetime.utcnow()
    expire = now + timedelta(days=cfg.refresh_token_expire_days)

    payload = {
        "sub": user_id,
        "type": "refresh",
        "iat": now,
        "exp": expire,
        "iss": cfg.issuer,
        "aud": cfg.audience,
        "jti": str(uuid.uuid4()),
    }

    return jwt.encode(payload, cfg.secret_key, algorithm=cfg.algorithm)


def decode_token(
    token: str,
    config: Optional[JWTConfig] = None,
) -> Dict[str, Any]:
    """
    Decode a JWT token without verification.

    Args:
        token: JWT token to decode
        config: Optional JWT configuration

    Returns:
        Decoded payload

    Raises:
        jwt.DecodeError: If token is malformed
    """
    cfg = config or get_config()
    return jwt.decode(
        token,
        cfg.secret_key,
        algorithms=[cfg.algorithm],
        options={"verify_signature": False},
    )


def verify_token(
    token: str,
    token_type: str = "access",
    config: Optional[JWTConfig] = None,
) -> TokenData:
    """
    Verify and decode a JWT token.

    Args:
        token: JWT token to verify
        token_type: Expected token type ("access" or "refresh")
        config: Optional JWT configuration

    Returns:
        TokenData with decoded information

    Raises:
        jwt.InvalidTokenError: If token is invalid or expired
        ValueError: If token type doesn't match
    """
    cfg = config or get_config()

    try:
        payload = jwt.decode(
            token,
            cfg.secret_key,
            algorithms=[cfg.algorithm],
            issuer=cfg.issuer,
            audience=cfg.audience,
        )
    except jwt.ExpiredSignatureError:
        raise jwt.InvalidTokenError("Token has expired")
    except jwt.InvalidAudienceError:
        raise jwt.InvalidTokenError("Invalid token audience")
    except jwt.InvalidIssuerError:
        raise jwt.InvalidTokenError("Invalid token issuer")

    # Verify token type
    if payload.get("type") != token_type:
        raise ValueError(f"Expected {token_type} token, got {payload.get('type')}")

    return TokenData(
        user_id=payload["sub"],
        email=payload.get("email", ""),
        role=UserRole(payload.get("role", "user")),
        tenant_id=payload.get("tenant_id"),
        scopes=payload.get("scopes", []),
        exp=datetime.fromtimestamp(payload["exp"]) if payload.get("exp") else None,
        iat=datetime.fromtimestamp(payload["iat"]) if payload.get("iat") else None,
        jti=payload.get("jti"),
    )


def refresh_access_token(
    refresh_token: str,
    email: str,
    role: UserRole,
    tenant_id: Optional[str] = None,
    scopes: Optional[List[str]] = None,
    config: Optional[JWTConfig] = None,
) -> str:
    """
    Create a new access token from a refresh token.

    Args:
        refresh_token: Valid refresh token
        email: User email (not stored in refresh token)
        role: User role (not stored in refresh token)
        tenant_id: Optional tenant ID
        scopes: Optional permission scopes
        config: Optional JWT configuration

    Returns:
        New access token

    Raises:
        jwt.InvalidTokenError: If refresh token is invalid
    """
    token_data = verify_token(refresh_token, token_type="refresh", config=config)

    return create_access_token(
        user_id=token_data.user_id,
        email=email,
        role=role,
        tenant_id=tenant_id,
        scopes=scopes,
        config=config,
    )


def extract_token_from_header(authorization: str) -> str:
    """
    Extract JWT token from Authorization header.

    Args:
        authorization: Authorization header value (e.g., "Bearer <token>")

    Returns:
        Extracted token

    Raises:
        ValueError: If header format is invalid
    """
    if not authorization:
        raise ValueError("Missing Authorization header")

    parts = authorization.split()
    if len(parts) != 2:
        raise ValueError("Invalid Authorization header format")

    scheme, token = parts
    if scheme.lower() != "bearer":
        raise ValueError("Invalid authentication scheme, expected Bearer")

    return token


class TokenBlacklist:
    """
    Simple in-memory token blacklist.

    In production, use Redis or a database for persistence.
    """

    def __init__(self):
        self._blacklist: Dict[str, datetime] = {}

    def add(self, jti: str, expires_at: datetime):
        """Add a token to the blacklist."""
        self._blacklist[jti] = expires_at

    def is_blacklisted(self, jti: str) -> bool:
        """Check if a token is blacklisted."""
        return jti in self._blacklist

    def cleanup(self):
        """Remove expired entries from the blacklist."""
        now = datetime.utcnow()
        self._blacklist = {
            jti: exp for jti, exp in self._blacklist.items()
            if exp > now
        }


# Global blacklist instance
_blacklist = TokenBlacklist()


def get_token_blacklist() -> TokenBlacklist:
    """Get the token blacklist instance."""
    return _blacklist


def revoke_token(token: str, config: Optional[JWTConfig] = None):
    """
    Revoke a token by adding it to the blacklist.

    Args:
        token: Token to revoke
        config: Optional JWT configuration
    """
    try:
        payload = decode_token(token, config)
        jti = payload.get("jti")
        exp = datetime.fromtimestamp(payload["exp"]) if payload.get("exp") else None

        if jti and exp:
            _blacklist.add(jti, exp)
    except Exception:
        pass  # Ignore errors for invalid tokens


def is_token_revoked(token: str, config: Optional[JWTConfig] = None) -> bool:
    """
    Check if a token has been revoked.

    Args:
        token: Token to check
        config: Optional JWT configuration

    Returns:
        True if token is revoked
    """
    try:
        payload = decode_token(token, config)
        jti = payload.get("jti")
        return jti is not None and _blacklist.is_blacklisted(jti)
    except Exception:
        return True  # Treat invalid tokens as revoked
