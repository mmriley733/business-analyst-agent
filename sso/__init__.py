"""
Single Sign-On (SSO) Integration
Owner: Dev (Coder Agent)

Enterprise SSO with SAML 2.0 and OIDC support.
"""

from .models import (
    SSOProvider,
    SSOProviderType,
    SSOConfig,
    SAMLConfig,
    OIDCConfig,
    SSOSession,
    SSOUser,
)
from .saml import SAMLProvider
from .oidc import OIDCProvider
from .service import SSOService

__all__ = [
    "SSOProvider",
    "SSOProviderType",
    "SSOConfig",
    "SAMLConfig",
    "OIDCConfig",
    "SSOSession",
    "SSOUser",
    "SAMLProvider",
    "OIDCProvider",
    "SSOService",
]
