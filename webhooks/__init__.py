"""
Webhook Integration System
Owner: Dev (Coder Agent) & Mercury (NATS Agent)

Provides webhook subscriptions, delivery, management,
and external webhook consumers for GitHub, Jira, Slack.
"""

from .models import (
    Webhook,
    WebhookCreate,
    WebhookEvent,
    WebhookDelivery,
    WebhookEventType,
)
from .service import WebhookService
from .delivery import WebhookDeliveryService
from .signature import sign_payload, verify_signature
from .consumers import (
    WebhookReceiver,
    WebhookSource,
    WebhookHandler,
    GitHubWebhookHandler,
    JiraWebhookHandler,
    SlackWebhookHandler,
    SignatureVerifier,
    EventRouter,
    WebhookReplay,
    WebhookTransformer,
    WebhookSimulator,
    webhook_receiver,
)

__all__ = [
    # Models
    "Webhook",
    "WebhookCreate",
    "WebhookEvent",
    "WebhookDelivery",
    "WebhookEventType",
    # Service
    "WebhookService",
    # Delivery
    "WebhookDeliveryService",
    # Signature
    "sign_payload",
    "verify_signature",
    # External Webhook Consumers
    "WebhookReceiver",
    "WebhookSource",
    "WebhookHandler",
    "GitHubWebhookHandler",
    "JiraWebhookHandler",
    "SlackWebhookHandler",
    "SignatureVerifier",
    "EventRouter",
    "WebhookReplay",
    "WebhookTransformer",
    "WebhookSimulator",
    "webhook_receiver",
]
