"""
Authentication System
Owner: Dev (Coder Agent)

Provides JWT authentication, OAuth2 support, and user management.
"""

from .models import User, UserCreate, UserUpdate, Token, TokenData
from .jwt import (
    create_access_token,
    create_refresh_token,
    verify_token,
    decode_token,
    JWTConfig,
)
from .password import hash_password, verify_password
from .oauth import OAuthProvider, GoogleOAuth, GitHubOAuth
from .service import AuthService
from .dependencies import get_current_user, require_auth, require_role

__all__ = [
    # Models
    "User",
    "UserCreate",
    "UserUpdate",
    "Token",
    "TokenData",
    # JWT
    "create_access_token",
    "create_refresh_token",
    "verify_token",
    "decode_token",
    "JWTConfig",
    # Password
    "hash_password",
    "verify_password",
    # OAuth
    "OAuthProvider",
    "GoogleOAuth",
    "GitHubOAuth",
    # Service
    "AuthService",
    # Dependencies
    "get_current_user",
    "require_auth",
    "require_role",
]
