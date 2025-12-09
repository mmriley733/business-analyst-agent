"""
Integration Hub
Owner: Dev (Coder Agent)

Third-party integrations, webhooks, and OAuth providers.
"""

import logging
import hmac
import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
import uuid

logger = logging.getLogger(__name__)


class IntegrationCategory(str, Enum):
    """Integration categories."""
    COMMUNICATION = "communication"
    CRM = "crm"
    DATABASE = "database"
    DEVOPS = "devops"
    FILE_STORAGE = "file_storage"
    MONITORING = "monitoring"
    PAYMENT = "payment"
    PRODUCTIVITY = "productivity"
    ANALYTICS = "analytics"
    CUSTOM = "custom"


class IntegrationStatus(str, Enum):
    """Integration status."""
    AVAILABLE = "available"
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"
    DEPRECATED = "deprecated"


class WebhookStatus(str, Enum):
    """Webhook status."""
    ACTIVE = "active"
    PAUSED = "paused"
    FAILED = "failed"
    DISABLED = "disabled"


class OAuthGrantType(str, Enum):
    """OAuth grant types."""
    AUTHORIZATION_CODE = "authorization_code"
    CLIENT_CREDENTIALS = "client_credentials"
    REFRESH_TOKEN = "refresh_token"


@dataclass
class IntegrationConfig:
    """Configuration for an integration."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    display_name: str = ""
    description: str = ""
    category: IntegrationCategory = IntegrationCategory.CUSTOM
    icon_url: str = ""

    # Authentication
    auth_type: str = "oauth2"  # oauth2, api_key, basic, none
    oauth_provider_id: Optional[str] = None

    # API
    base_url: str = ""
    api_version: str = ""
    rate_limit: int = 100  # requests per minute

    # Features
    supported_actions: List[str] = field(default_factory=list)
    supported_triggers: List[str] = field(default_factory=list)
    webhook_events: List[str] = field(default_factory=list)

    # Configuration schema
    config_schema: Dict[str, Any] = field(default_factory=dict)

    # Status
    status: IntegrationStatus = IntegrationStatus.AVAILABLE
    deprecated_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "display_name": self.display_name,
            "description": self.description,
            "category": self.category.value,
            "auth_type": self.auth_type,
            "supported_actions": self.supported_actions,
            "status": self.status.value,
        }


@dataclass
class OAuthProvider:
    """OAuth provider configuration."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    display_name: str = ""

    # OAuth endpoints
    authorization_url: str = ""
    token_url: str = ""
    revoke_url: str = ""
    userinfo_url: str = ""

    # Credentials (encrypted in production)
    client_id: str = ""
    client_secret: str = ""

    # Scopes
    default_scopes: List[str] = field(default_factory=list)
    available_scopes: List[str] = field(default_factory=list)

    # Options
    pkce_required: bool = False
    supports_refresh: bool = True

    def get_authorization_url(
        self,
        redirect_uri: str,
        state: str,
        scopes: List[str] = None,
    ) -> str:
        """Generate authorization URL."""
        scopes = scopes or self.default_scopes
        scope_str = " ".join(scopes)

        return (
            f"{self.authorization_url}?"
            f"client_id={self.client_id}&"
            f"redirect_uri={redirect_uri}&"
            f"response_type=code&"
            f"scope={scope_str}&"
            f"state={state}"
        )


@dataclass
class OAuthToken:
    """OAuth token data."""
    access_token: str = ""
    refresh_token: str = ""
    token_type: str = "Bearer"
    expires_at: Optional[datetime] = None
    scopes: List[str] = field(default_factory=list)

    @property
    def is_expired(self) -> bool:
        if not self.expires_at:
            return False
        return datetime.utcnow() >= self.expires_at


@dataclass
class Integration:
    """An active integration connection."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    config_id: str = ""
    organization_id: str = ""
    user_id: str = ""

    # Status
    status: IntegrationStatus = IntegrationStatus.CONNECTED
    last_sync: Optional[datetime] = None
    error_message: Optional[str] = None

    # Authentication
    auth_data: Dict[str, Any] = field(default_factory=dict)  # Encrypted
    token: Optional[OAuthToken] = None

    # Configuration
    settings: Dict[str, Any] = field(default_factory=dict)

    # Webhooks
    webhook_ids: List[str] = field(default_factory=list)

    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "config_id": self.config_id,
            "status": self.status.value,
            "last_sync": self.last_sync.isoformat() if self.last_sync else None,
            "created_at": self.created_at.isoformat(),
        }


@dataclass
class WebhookDelivery:
    """A webhook delivery attempt."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    webhook_id: str = ""
    event_type: str = ""
    payload: Dict[str, Any] = field(default_factory=dict)

    # Response
    status_code: int = 0
    response_body: str = ""
    response_time_ms: float = 0.0

    # Status
    success: bool = False
    attempt: int = 1
    max_attempts: int = 5

    # Timing
    delivered_at: datetime = field(default_factory=datetime.utcnow)
    next_retry_at: Optional[datetime] = None


@dataclass
class Webhook:
    """A webhook configuration."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    integration_id: str = ""
    name: str = ""

    # Target
    url: str = ""
    http_method: str = "POST"
    headers: Dict[str, str] = field(default_factory=dict)

    # Events
    events: List[str] = field(default_factory=list)  # Event types to trigger on

    # Security
    secret: str = field(default_factory=lambda: str(uuid.uuid4()))
    signature_header: str = "X-Webhook-Signature"

    # Status
    status: WebhookStatus = WebhookStatus.ACTIVE
    failure_count: int = 0
    last_triggered: Optional[datetime] = None
    last_success: Optional[datetime] = None

    # Delivery settings
    timeout_seconds: int = 30
    retry_count: int = 3
    retry_delay_seconds: int = 60

    # History
    deliveries: List[WebhookDelivery] = field(default_factory=list)

    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)

    def sign_payload(self, payload: str) -> str:
        """Sign payload with secret."""
        return hmac.new(
            self.secret.encode(),
            payload.encode(),
            hashlib.sha256,
        ).hexdigest()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "url": self.url,
            "events": self.events,
            "status": self.status.value,
            "failure_count": self.failure_count,
            "last_triggered": self.last_triggered.isoformat() if self.last_triggered else None,
        }


class IntegrationHub:
    """
    Central hub for managing integrations.

    Features:
    - Integration catalog
    - OAuth flow handling
    - Webhook management
    - API request proxying
    """

    def __init__(self):
        self._configs: Dict[str, IntegrationConfig] = {}
        self._integrations: Dict[str, Integration] = {}
        self._oauth_providers: Dict[str, OAuthProvider] = {}
        self._webhooks: Dict[str, Webhook] = {}
        self._pending_oauth_states: Dict[str, Dict[str, Any]] = {}

        # Initialize built-in integrations
        self._init_builtin_integrations()

    def _init_builtin_integrations(self):
        """Initialize built-in integrations."""
        builtins = [
            IntegrationConfig(
                name="slack",
                display_name="Slack",
                description="Send messages and receive events from Slack",
                category=IntegrationCategory.COMMUNICATION,
                auth_type="oauth2",
                supported_actions=["send_message", "create_channel", "upload_file"],
                supported_triggers=["message_received", "mention", "reaction"],
                webhook_events=["message", "app_mention", "reaction_added"],
            ),
            IntegrationConfig(
                name="github",
                display_name="GitHub",
                description="Interact with GitHub repositories",
                category=IntegrationCategory.DEVOPS,
                auth_type="oauth2",
                supported_actions=["create_issue", "create_pr", "comment"],
                supported_triggers=["push", "pull_request", "issue"],
                webhook_events=["push", "pull_request", "issues"],
            ),
            IntegrationConfig(
                name="jira",
                display_name="Jira",
                description="Manage Jira issues and projects",
                category=IntegrationCategory.PRODUCTIVITY,
                auth_type="oauth2",
                supported_actions=["create_issue", "update_issue", "add_comment"],
                supported_triggers=["issue_created", "issue_updated"],
            ),
            IntegrationConfig(
                name="salesforce",
                display_name="Salesforce",
                description="Integrate with Salesforce CRM",
                category=IntegrationCategory.CRM,
                auth_type="oauth2",
                supported_actions=["create_lead", "update_contact", "query"],
            ),
        ]

        for config in builtins:
            self._configs[config.id] = config

    async def get_available_integrations(
        self,
        category: IntegrationCategory = None,
    ) -> List[IntegrationConfig]:
        """Get available integrations."""
        configs = [
            c for c in self._configs.values()
            if c.status != IntegrationStatus.DEPRECATED
        ]

        if category:
            configs = [c for c in configs if c.category == category]

        return configs

    async def get_integration_config(
        self,
        config_id: str = None,
        name: str = None,
    ) -> Optional[IntegrationConfig]:
        """Get integration configuration."""
        if config_id:
            return self._configs.get(config_id)

        if name:
            for config in self._configs.values():
                if config.name == name:
                    return config
        return None

    async def start_oauth_flow(
        self,
        config_id: str,
        organization_id: str,
        user_id: str,
        redirect_uri: str,
        scopes: List[str] = None,
    ) -> str:
        """Start OAuth authorization flow."""
        config = self._configs.get(config_id)
        if not config:
            raise ValueError("Integration not found")

        provider = self._oauth_providers.get(config.oauth_provider_id)
        if not provider:
            # Create default provider based on config
            provider = OAuthProvider(name=config.name)

        state = str(uuid.uuid4())
        self._pending_oauth_states[state] = {
            "config_id": config_id,
            "organization_id": organization_id,
            "user_id": user_id,
            "redirect_uri": redirect_uri,
            "created_at": datetime.utcnow(),
        }

        return provider.get_authorization_url(redirect_uri, state, scopes)

    async def complete_oauth_flow(
        self,
        state: str,
        code: str,
    ) -> Integration:
        """Complete OAuth flow with authorization code."""
        pending = self._pending_oauth_states.pop(state, None)
        if not pending:
            raise ValueError("Invalid or expired state")

        # Would exchange code for tokens
        logger.info(f"Would exchange code for tokens")

        token = OAuthToken(
            access_token=f"access_{uuid.uuid4()}",
            refresh_token=f"refresh_{uuid.uuid4()}",
            expires_at=datetime.utcnow() + timedelta(hours=1),
        )

        integration = Integration(
            config_id=pending["config_id"],
            organization_id=pending["organization_id"],
            user_id=pending["user_id"],
            token=token,
        )

        self._integrations[integration.id] = integration
        logger.info(f"Integration connected: {integration.id}")

        return integration

    async def connect_with_api_key(
        self,
        config_id: str,
        organization_id: str,
        user_id: str,
        api_key: str,
    ) -> Integration:
        """Connect integration with API key."""
        config = self._configs.get(config_id)
        if not config:
            raise ValueError("Integration not found")

        integration = Integration(
            config_id=config_id,
            organization_id=organization_id,
            user_id=user_id,
            auth_data={"api_key": api_key},  # Would be encrypted
        )

        self._integrations[integration.id] = integration
        logger.info(f"Integration connected with API key: {integration.id}")

        return integration

    async def disconnect_integration(
        self,
        integration_id: str,
    ) -> bool:
        """Disconnect an integration."""
        integration = self._integrations.get(integration_id)
        if not integration:
            return False

        # Revoke OAuth token if applicable
        if integration.token:
            # Would revoke token
            pass

        # Remove webhooks
        for webhook_id in integration.webhook_ids:
            self._webhooks.pop(webhook_id, None)

        integration.status = IntegrationStatus.DISCONNECTED
        del self._integrations[integration_id]

        logger.info(f"Integration disconnected: {integration_id}")
        return True

    async def get_integration(
        self,
        integration_id: str,
    ) -> Optional[Integration]:
        """Get an integration."""
        return self._integrations.get(integration_id)

    async def list_integrations(
        self,
        organization_id: str = None,
        status: IntegrationStatus = None,
    ) -> List[Integration]:
        """List integrations."""
        integrations = list(self._integrations.values())

        if organization_id:
            integrations = [i for i in integrations if i.organization_id == organization_id]
        if status:
            integrations = [i for i in integrations if i.status == status]

        return integrations

    async def refresh_token(
        self,
        integration_id: str,
    ) -> bool:
        """Refresh OAuth token for integration."""
        integration = self._integrations.get(integration_id)
        if not integration or not integration.token:
            return False

        if not integration.token.refresh_token:
            return False

        # Would refresh token
        logger.info(f"Would refresh token for {integration_id}")

        integration.token.access_token = f"access_{uuid.uuid4()}"
        integration.token.expires_at = datetime.utcnow() + timedelta(hours=1)
        integration.updated_at = datetime.utcnow()

        return True

    async def create_webhook(
        self,
        integration_id: str,
        name: str,
        url: str,
        events: List[str],
    ) -> Webhook:
        """Create a webhook."""
        integration = self._integrations.get(integration_id)
        if not integration:
            raise ValueError("Integration not found")

        webhook = Webhook(
            integration_id=integration_id,
            name=name,
            url=url,
            events=events,
        )

        self._webhooks[webhook.id] = webhook
        integration.webhook_ids.append(webhook.id)

        logger.info(f"Webhook created: {webhook.id}")
        return webhook

    async def trigger_webhook(
        self,
        webhook_id: str,
        event_type: str,
        payload: Dict[str, Any],
    ) -> WebhookDelivery:
        """Trigger a webhook."""
        webhook = self._webhooks.get(webhook_id)
        if not webhook:
            raise ValueError("Webhook not found")

        if webhook.status != WebhookStatus.ACTIVE:
            raise ValueError("Webhook not active")

        if event_type not in webhook.events:
            raise ValueError("Event type not subscribed")

        delivery = WebhookDelivery(
            webhook_id=webhook_id,
            event_type=event_type,
            payload=payload,
        )

        # Sign payload
        import json
        payload_str = json.dumps(payload)
        signature = webhook.sign_payload(payload_str)

        # Would send HTTP request
        logger.info(f"Would deliver webhook to {webhook.url}")

        delivery.success = True
        delivery.status_code = 200
        delivery.response_time_ms = 150.0

        webhook.last_triggered = datetime.utcnow()
        webhook.last_success = datetime.utcnow()
        webhook.deliveries.append(delivery)

        return delivery

    async def get_webhook(self, webhook_id: str) -> Optional[Webhook]:
        """Get a webhook."""
        return self._webhooks.get(webhook_id)

    async def list_webhooks(
        self,
        integration_id: str = None,
    ) -> List[Webhook]:
        """List webhooks."""
        webhooks = list(self._webhooks.values())

        if integration_id:
            webhooks = [w for w in webhooks if w.integration_id == integration_id]

        return webhooks

    async def update_webhook(
        self,
        webhook_id: str,
        updates: Dict[str, Any],
    ) -> Optional[Webhook]:
        """Update a webhook."""
        webhook = self._webhooks.get(webhook_id)
        if not webhook:
            return None

        for key, value in updates.items():
            if hasattr(webhook, key):
                setattr(webhook, key, value)

        return webhook

    async def delete_webhook(self, webhook_id: str) -> bool:
        """Delete a webhook."""
        webhook = self._webhooks.pop(webhook_id, None)
        if not webhook:
            return False

        # Remove from integration
        integration = self._integrations.get(webhook.integration_id)
        if integration:
            integration.webhook_ids.remove(webhook_id)

        return True

    async def execute_action(
        self,
        integration_id: str,
        action: str,
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Execute an integration action."""
        integration = self._integrations.get(integration_id)
        if not integration:
            raise ValueError("Integration not found")

        config = self._configs.get(integration.config_id)
        if action not in config.supported_actions:
            raise ValueError(f"Action not supported: {action}")

        # Would execute action via integration API
        logger.info(f"Would execute {action} on {config.name}")

        integration.last_sync = datetime.utcnow()

        return {
            "success": True,
            "action": action,
            "result": {"placeholder": "Action result"},
        }

    def get_stats(self) -> Dict[str, Any]:
        """Get integration statistics."""
        integrations = list(self._integrations.values())

        return {
            "available_integrations": len(self._configs),
            "connected_integrations": len(integrations),
            "active_webhooks": len([w for w in self._webhooks.values() if w.status == WebhookStatus.ACTIVE]),
            "by_category": {
                cat.value: len([c for c in self._configs.values() if c.category == cat])
                for cat in IntegrationCategory
            },
        }
