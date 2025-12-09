"""
SSO Models
Owner: Dev (Coder Agent)

Data models for SSO configuration and sessions.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid


class SSOProviderType(Enum):
    """Supported SSO provider types."""
    SAML = "saml"
    OIDC = "oidc"
    OAUTH2 = "oauth2"


class SSOStatus(Enum):
    """SSO provider status."""
    ACTIVE = "active"
    INACTIVE = "inactive"
    PENDING = "pending"
    ERROR = "error"


@dataclass
class SAMLConfig:
    """SAML 2.0 configuration."""
    # Identity Provider (IdP) settings
    idp_entity_id: str
    idp_sso_url: str
    idp_slo_url: Optional[str] = None
    idp_certificate: Optional[str] = None
    idp_metadata_url: Optional[str] = None

    # Service Provider (SP) settings
    sp_entity_id: str = ""
    sp_acs_url: str = ""  # Assertion Consumer Service URL
    sp_slo_url: str = ""  # Single Logout URL
    sp_certificate: Optional[str] = None
    sp_private_key: Optional[str] = None

    # SAML options
    sign_requests: bool = True
    sign_assertions: bool = True
    encrypt_assertions: bool = False
    name_id_format: str = "urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress"

    # Attribute mappings
    attribute_mapping: Dict[str, str] = field(default_factory=lambda: {
        "email": "http://schemas.xmlsoap.org/ws/2005/05/identity/claims/emailaddress",
        "first_name": "http://schemas.xmlsoap.org/ws/2005/05/identity/claims/givenname",
        "last_name": "http://schemas.xmlsoap.org/ws/2005/05/identity/claims/surname",
        "groups": "http://schemas.microsoft.com/ws/2008/06/identity/claims/groups",
    })


@dataclass
class OIDCConfig:
    """OpenID Connect configuration."""
    # Provider settings
    issuer: str
    client_id: str
    client_secret: str
    authorization_endpoint: Optional[str] = None
    token_endpoint: Optional[str] = None
    userinfo_endpoint: Optional[str] = None
    jwks_uri: Optional[str] = None
    end_session_endpoint: Optional[str] = None

    # Discovery
    discovery_url: Optional[str] = None  # .well-known/openid-configuration

    # Scopes
    scopes: List[str] = field(default_factory=lambda: [
        "openid", "email", "profile"
    ])

    # Response settings
    response_type: str = "code"
    response_mode: str = "query"

    # Token settings
    token_endpoint_auth_method: str = "client_secret_post"

    # Claim mappings
    claim_mapping: Dict[str, str] = field(default_factory=lambda: {
        "email": "email",
        "first_name": "given_name",
        "last_name": "family_name",
        "groups": "groups",
    })


@dataclass
class SSOConfig:
    """Combined SSO configuration."""
    provider_type: SSOProviderType
    saml: Optional[SAMLConfig] = None
    oidc: Optional[OIDCConfig] = None

    # General settings
    auto_create_users: bool = True
    auto_update_users: bool = True
    default_role: str = "viewer"
    allowed_domains: List[str] = field(default_factory=list)
    admin_groups: List[str] = field(default_factory=list)
    developer_groups: List[str] = field(default_factory=list)


@dataclass
class SSOProvider:
    """SSO provider configuration."""
    id: str
    name: str
    tenant_id: str
    provider_type: SSOProviderType
    config: SSOConfig
    status: SSOStatus = SSOStatus.PENDING
    is_default: bool = False
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    last_login_at: Optional[datetime] = None
    login_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def create(
        cls,
        name: str,
        tenant_id: str,
        provider_type: SSOProviderType,
        config: SSOConfig,
        **kwargs,
    ) -> "SSOProvider":
        return cls(
            id=str(uuid.uuid4()),
            name=name,
            tenant_id=tenant_id,
            provider_type=provider_type,
            config=config,
            **kwargs,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "tenant_id": self.tenant_id,
            "provider_type": self.provider_type.value,
            "status": self.status.value,
            "is_default": self.is_default,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "last_login_at": self.last_login_at.isoformat() if self.last_login_at else None,
            "login_count": self.login_count,
        }


@dataclass
class SSOSession:
    """SSO session data."""
    id: str
    provider_id: str
    user_id: str
    tenant_id: str
    session_index: Optional[str] = None  # SAML session index
    name_id: Optional[str] = None  # SAML NameID
    id_token: Optional[str] = None  # OIDC ID token
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    expires_at: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_activity_at: datetime = field(default_factory=datetime.utcnow)
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def is_expired(self) -> bool:
        if not self.expires_at:
            return False
        return datetime.utcnow() > self.expires_at

    @classmethod
    def create(
        cls,
        provider_id: str,
        user_id: str,
        tenant_id: str,
        **kwargs,
    ) -> "SSOSession":
        return cls(
            id=str(uuid.uuid4()),
            provider_id=provider_id,
            user_id=user_id,
            tenant_id=tenant_id,
            **kwargs,
        )


@dataclass
class SSOUser:
    """User data from SSO provider."""
    email: str
    external_id: str  # ID from SSO provider
    provider_id: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    display_name: Optional[str] = None
    groups: List[str] = field(default_factory=list)
    attributes: Dict[str, Any] = field(default_factory=dict)
    raw_response: Dict[str, Any] = field(default_factory=dict)

    @property
    def full_name(self) -> str:
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.display_name or self.email


@dataclass
class SSOAuthRequest:
    """SSO authentication request state."""
    id: str
    provider_id: str
    tenant_id: str
    redirect_uri: str
    state: str
    nonce: Optional[str] = None  # OIDC nonce
    relay_state: Optional[str] = None  # SAML RelayState
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: datetime = field(default_factory=datetime.utcnow)

    @classmethod
    def create(
        cls,
        provider_id: str,
        tenant_id: str,
        redirect_uri: str,
        ttl_seconds: int = 300,
    ) -> "SSOAuthRequest":
        import secrets
        now = datetime.utcnow()
        return cls(
            id=str(uuid.uuid4()),
            provider_id=provider_id,
            tenant_id=tenant_id,
            redirect_uri=redirect_uri,
            state=secrets.token_urlsafe(32),
            nonce=secrets.token_urlsafe(32),
            relay_state=secrets.token_urlsafe(16),
            created_at=now,
            expires_at=datetime.fromtimestamp(now.timestamp() + ttl_seconds),
        )


# Well-known SSO provider presets
SSO_PRESETS = {
    "okta": {
        "type": SSOProviderType.OIDC,
        "discovery_suffix": "/.well-known/openid-configuration",
    },
    "azure_ad": {
        "type": SSOProviderType.OIDC,
        "discovery_template": "https://login.microsoftonline.com/{tenant_id}/v2.0/.well-known/openid-configuration",
    },
    "google": {
        "type": SSOProviderType.OIDC,
        "discovery_url": "https://accounts.google.com/.well-known/openid-configuration",
    },
    "onelogin": {
        "type": SSOProviderType.SAML,
    },
    "ping_identity": {
        "type": SSOProviderType.SAML,
    },
}
