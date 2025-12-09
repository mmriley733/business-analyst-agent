"""
Ecosystem Expansion
Owner: Dev (Coder Agent)

Agent marketplace, integrations, mobile support, and IDE extensions.
"""

from .marketplace import (
    AgentMarketplace,
    MarketplaceAgent,
    AgentListing,
    Review,
    Purchase,
)
from .integrations import (
    IntegrationHub,
    Integration,
    IntegrationConfig,
    Webhook,
    OAuthProvider,
)
from .mobile import (
    MobileAPI,
    PushNotificationService,
    DeviceRegistry,
    OfflineSync,
)
from .extensions import (
    ExtensionRegistry,
    VSCodeExtension,
    ExtensionConfig,
    ExtensionCommand,
)

__all__ = [
    # Marketplace
    "AgentMarketplace",
    "MarketplaceAgent",
    "AgentListing",
    "Review",
    "Purchase",
    # Integrations
    "IntegrationHub",
    "Integration",
    "IntegrationConfig",
    "Webhook",
    "OAuthProvider",
    # Mobile
    "MobileAPI",
    "PushNotificationService",
    "DeviceRegistry",
    "OfflineSync",
    # Extensions
    "ExtensionRegistry",
    "VSCodeExtension",
    "ExtensionConfig",
    "ExtensionCommand",
]
