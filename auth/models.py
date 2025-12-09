"""
Authentication Models
Owner: Dev (Coder Agent)

Data models for users, tokens, and authentication.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid


class UserRole(Enum):
    """User roles for authorization."""
    ADMIN = "admin"
    USER = "user"
    VIEWER = "viewer"
    SERVICE = "service"


class UserStatus(Enum):
    """User account status."""
    ACTIVE = "active"
    INACTIVE = "inactive"
    PENDING = "pending"
    SUSPENDED = "suspended"


@dataclass
class User:
    """User model."""
    id: str
    email: str
    username: str
    role: UserRole
    status: UserStatus
    hashed_password: Optional[str] = None
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None
    tenant_id: Optional[str] = None
    oauth_provider: Optional[str] = None
    oauth_id: Optional[str] = None
    email_verified: bool = False
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    last_login: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self, include_sensitive: bool = False) -> Dict[str, Any]:
        """Convert to dictionary."""
        result = {
            "id": self.id,
            "email": self.email,
            "username": self.username,
            "role": self.role.value,
            "status": self.status.value,
            "full_name": self.full_name,
            "avatar_url": self.avatar_url,
            "tenant_id": self.tenant_id,
            "oauth_provider": self.oauth_provider,
            "email_verified": self.email_verified,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "last_login": self.last_login.isoformat() if self.last_login else None,
            "metadata": self.metadata,
        }
        if include_sensitive:
            result["hashed_password"] = self.hashed_password
            result["oauth_id"] = self.oauth_id
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "User":
        """Create from dictionary."""
        return cls(
            id=data["id"],
            email=data["email"],
            username=data["username"],
            role=UserRole(data.get("role", "user")),
            status=UserStatus(data.get("status", "active")),
            hashed_password=data.get("hashed_password"),
            full_name=data.get("full_name"),
            avatar_url=data.get("avatar_url"),
            tenant_id=data.get("tenant_id"),
            oauth_provider=data.get("oauth_provider"),
            oauth_id=data.get("oauth_id"),
            email_verified=data.get("email_verified", False),
            created_at=datetime.fromisoformat(data["created_at"]) if isinstance(data.get("created_at"), str) else data.get("created_at", datetime.utcnow()),
            updated_at=datetime.fromisoformat(data["updated_at"]) if isinstance(data.get("updated_at"), str) else data.get("updated_at", datetime.utcnow()),
            last_login=datetime.fromisoformat(data["last_login"]) if data.get("last_login") else None,
            metadata=data.get("metadata", {}),
        )


@dataclass
class UserCreate:
    """User creation request."""
    email: str
    username: str
    password: str
    full_name: Optional[str] = None
    role: UserRole = UserRole.USER
    tenant_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "email": self.email,
            "username": self.username,
            "password": self.password,
            "full_name": self.full_name,
            "role": self.role.value,
            "tenant_id": self.tenant_id,
        }


@dataclass
class UserUpdate:
    """User update request."""
    email: Optional[str] = None
    username: Optional[str] = None
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None
    role: Optional[UserRole] = None
    status: Optional[UserStatus] = None
    metadata: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        result = {}
        if self.email is not None:
            result["email"] = self.email
        if self.username is not None:
            result["username"] = self.username
        if self.full_name is not None:
            result["full_name"] = self.full_name
        if self.avatar_url is not None:
            result["avatar_url"] = self.avatar_url
        if self.role is not None:
            result["role"] = self.role.value
        if self.status is not None:
            result["status"] = self.status.value
        if self.metadata is not None:
            result["metadata"] = self.metadata
        return result


@dataclass
class Token:
    """Authentication token response."""
    access_token: str
    refresh_token: Optional[str] = None
    token_type: str = "bearer"
    expires_in: int = 3600

    def to_dict(self) -> Dict[str, Any]:
        return {
            "access_token": self.access_token,
            "refresh_token": self.refresh_token,
            "token_type": self.token_type,
            "expires_in": self.expires_in,
        }


@dataclass
class TokenData:
    """Decoded token data."""
    user_id: str
    email: str
    role: UserRole
    tenant_id: Optional[str] = None
    scopes: List[str] = field(default_factory=list)
    exp: Optional[datetime] = None
    iat: Optional[datetime] = None
    jti: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "user_id": self.user_id,
            "email": self.email,
            "role": self.role.value,
            "tenant_id": self.tenant_id,
            "scopes": self.scopes,
            "exp": self.exp.isoformat() if self.exp else None,
            "iat": self.iat.isoformat() if self.iat else None,
            "jti": self.jti,
        }


@dataclass
class PasswordResetRequest:
    """Password reset request."""
    email: str


@dataclass
class PasswordReset:
    """Password reset with token."""
    token: str
    new_password: str


@dataclass
class EmailVerification:
    """Email verification token."""
    user_id: str
    token: str
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None

    @classmethod
    def create(cls, user_id: str, hours_valid: int = 24) -> "EmailVerification":
        from datetime import timedelta
        return cls(
            user_id=user_id,
            token=str(uuid.uuid4()),
            expires_at=datetime.utcnow() + timedelta(hours=hours_valid),
        )

    @property
    def is_expired(self) -> bool:
        if not self.expires_at:
            return False
        return datetime.utcnow() > self.expires_at


@dataclass
class PasswordResetToken:
    """Password reset token."""
    user_id: str
    token: str
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None
    used: bool = False

    @classmethod
    def create(cls, user_id: str, hours_valid: int = 1) -> "PasswordResetToken":
        from datetime import timedelta
        return cls(
            user_id=user_id,
            token=str(uuid.uuid4()),
            expires_at=datetime.utcnow() + timedelta(hours=hours_valid),
        )

    @property
    def is_expired(self) -> bool:
        if not self.expires_at:
            return False
        return datetime.utcnow() > self.expires_at

    @property
    def is_valid(self) -> bool:
        return not self.used and not self.is_expired
