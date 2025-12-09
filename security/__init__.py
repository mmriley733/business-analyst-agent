"""
Advanced Security Module

OAuth2/OIDC, RBAC, audit logging, and security policies.
"""

from .auth import (
    OAuth2Provider,
    OIDCConfig,
    TokenManager,
    JWTHandler,
    AuthenticationError,
)

from .rbac import (
    Permission,
    Role,
    RBACManager,
    require_permission,
    require_role,
)

from .audit import (
    AuditEvent,
    AuditLogger,
    AuditEventType,
    audit_log,
)

from .policies import (
    SecurityPolicy,
    PolicyEngine,
    PolicyViolationError,
)

from .continuous_scanner import (
    ContinuousSecurityScanner,
    SecurityFinding,
    SecurityRule,
    SecurityRuleSet,
    ScanResult,
    VulnerabilitySeverity,
    VulnerabilityCategory,
    FalsePositiveManager,
    continuous_security_scanner,
)

__all__ = [
    # Auth
    "OAuth2Provider",
    "OIDCConfig",
    "TokenManager",
    "JWTHandler",
    "AuthenticationError",
    # RBAC
    "Permission",
    "Role",
    "RBACManager",
    "require_permission",
    "require_role",
    # Audit
    "AuditEvent",
    "AuditLogger",
    "AuditEventType",
    "audit_log",
    # Policies
    "SecurityPolicy",
    "PolicyEngine",
    "PolicyViolationError",
    # Continuous Scanning
    "ContinuousSecurityScanner",
    "SecurityFinding",
    "SecurityRule",
    "SecurityRuleSet",
    "ScanResult",
    "VulnerabilitySeverity",
    "VulnerabilityCategory",
    "FalsePositiveManager",
    "continuous_security_scanner",
]
