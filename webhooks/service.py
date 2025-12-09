"""
Webhook Service
Owner: Dev (Coder Agent)

Core webhook management service.
"""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
import logging

from .models import (
    Webhook,
    WebhookCreate,
    WebhookUpdate,
    WebhookEvent,
    WebhookEventType,
    WebhookStatus,
)
from .signature import generate_secret
from .delivery import WebhookDeliveryService

logger = logging.getLogger(__name__)


class WebhookError(Exception):
    """Webhook-related error."""
    pass


class WebhookService:
    """
    Webhook management service.

    Features:
    - Webhook CRUD operations
    - Event emission
    - Subscription matching
    - Delivery coordination
    """

    def __init__(
        self,
        delivery_service: Optional[WebhookDeliveryService] = None,
        store: Optional[Any] = None,
    ):
        """
        Initialize webhook service.

        Args:
            delivery_service: Service for delivering webhooks
            store: Webhook storage backend
        """
        self.delivery = delivery_service or WebhookDeliveryService()
        self.store = store or InMemoryWebhookStore()

    async def create_webhook(
        self,
        data: WebhookCreate,
        created_by: Optional[str] = None,
    ) -> Webhook:
        """
        Create a new webhook.

        Args:
            data: Webhook creation data
            created_by: User ID

        Returns:
            Created webhook
        """
        # Generate secret
        secret = generate_secret()

        webhook = Webhook(
            id=str(uuid.uuid4()),
            name=data.name,
            url=data.url,
            secret=secret,
            events=data.events,
            status=WebhookStatus.ACTIVE,
            tenant_id=data.tenant_id,
            created_by=created_by,
            headers=data.headers or {},
            metadata=data.metadata or {},
        )

        await self.store.create(webhook)

        logger.info(f"Webhook created: {webhook.name}")
        return webhook

    async def get_webhook(self, webhook_id: str) -> Optional[Webhook]:
        """Get a webhook by ID."""
        return await self.store.get(webhook_id)

    async def update_webhook(
        self,
        webhook_id: str,
        update: WebhookUpdate,
    ) -> Webhook:
        """
        Update a webhook.

        Args:
            webhook_id: Webhook ID
            update: Update data

        Returns:
            Updated webhook
        """
        webhook = await self.store.get(webhook_id)
        if not webhook:
            raise WebhookError("Webhook not found")

        if update.name is not None:
            webhook.name = update.name
        if update.url is not None:
            webhook.url = update.url
        if update.events is not None:
            webhook.events = update.events
        if update.status is not None:
            webhook.status = update.status
        if update.headers is not None:
            webhook.headers = update.headers
        if update.metadata is not None:
            webhook.metadata.update(update.metadata)

        webhook.updated_at = datetime.utcnow()

        await self.store.update(webhook)
        return webhook

    async def delete_webhook(self, webhook_id: str) -> bool:
        """Delete a webhook."""
        webhook = await self.store.get(webhook_id)
        if not webhook:
            raise WebhookError("Webhook not found")

        await self.store.delete(webhook_id)
        logger.info(f"Webhook deleted: {webhook.name}")
        return True

    async def list_webhooks(
        self,
        tenant_id: Optional[str] = None,
        status: Optional[WebhookStatus] = None,
        event_type: Optional[WebhookEventType] = None,
    ) -> List[Webhook]:
        """
        List webhooks with optional filters.

        Args:
            tenant_id: Filter by tenant
            status: Filter by status
            event_type: Filter by subscribed event

        Returns:
            List of webhooks
        """
        return await self.store.list(
            tenant_id=tenant_id,
            status=status,
            event_type=event_type,
        )

    async def emit_event(
        self,
        event_type: WebhookEventType,
        payload: Dict[str, Any],
        tenant_id: Optional[str] = None,
    ) -> WebhookEvent:
        """
        Emit an event to all matching webhooks.

        Args:
            event_type: Type of event
            payload: Event payload
            tenant_id: Tenant ID for filtering webhooks

        Returns:
            Created event
        """
        event = WebhookEvent.create(
            event_type=event_type,
            payload=payload,
            tenant_id=tenant_id,
        )

        # Find matching webhooks
        webhooks = await self.store.list(
            tenant_id=tenant_id,
            status=WebhookStatus.ACTIVE,
        )

        matching = [w for w in webhooks if w.matches_event(event_type)]

        if matching:
            # Deliver asynchronously
            import asyncio
            asyncio.create_task(
                self.delivery.deliver_batch(matching, event)
            )

            logger.info(
                f"Event {event_type.value} emitted to {len(matching)} webhooks"
            )

        return event

    async def regenerate_secret(self, webhook_id: str) -> str:
        """
        Regenerate webhook secret.

        Args:
            webhook_id: Webhook ID

        Returns:
            New secret
        """
        webhook = await self.store.get(webhook_id)
        if not webhook:
            raise WebhookError("Webhook not found")

        new_secret = generate_secret()
        webhook.secret = new_secret
        webhook.updated_at = datetime.utcnow()

        await self.store.update(webhook)

        logger.info(f"Webhook secret regenerated: {webhook.name}")
        return new_secret

    async def pause_webhook(self, webhook_id: str) -> Webhook:
        """Pause a webhook."""
        return await self.update_webhook(
            webhook_id,
            WebhookUpdate(status=WebhookStatus.PAUSED),
        )

    async def resume_webhook(self, webhook_id: str) -> Webhook:
        """Resume a paused webhook."""
        webhook = await self.store.get(webhook_id)
        if not webhook:
            raise WebhookError("Webhook not found")

        # Reset failure count when resuming
        webhook.failure_count = 0
        webhook.status = WebhookStatus.ACTIVE
        webhook.updated_at = datetime.utcnow()

        await self.store.update(webhook)
        return webhook

    async def test_webhook(self, webhook_id: str) -> Dict[str, Any]:
        """
        Send a test event to a webhook.

        Args:
            webhook_id: Webhook ID

        Returns:
            Delivery result
        """
        webhook = await self.store.get(webhook_id)
        if not webhook:
            raise WebhookError("Webhook not found")

        # Create test event
        test_event = WebhookEvent.create(
            event_type=WebhookEventType.SYSTEM_ALERT,
            payload={
                "type": "test",
                "message": "This is a test webhook delivery",
                "timestamp": datetime.utcnow().isoformat(),
            },
            tenant_id=webhook.tenant_id,
        )

        # Deliver
        delivery = await self.delivery.deliver(webhook, test_event)

        return {
            "success": delivery.status.value == "success",
            "status_code": delivery.response_status,
            "duration_ms": delivery.duration_ms,
            "error": delivery.error,
        }

    def get_delivery_stats(self) -> Dict[str, Any]:
        """Get delivery statistics."""
        return self.delivery.get_stats()


class InMemoryWebhookStore:
    """In-memory webhook storage."""

    def __init__(self):
        self._webhooks: Dict[str, Webhook] = {}

    async def create(self, webhook: Webhook):
        self._webhooks[webhook.id] = webhook

    async def get(self, webhook_id: str) -> Optional[Webhook]:
        return self._webhooks.get(webhook_id)

    async def update(self, webhook: Webhook):
        self._webhooks[webhook.id] = webhook

    async def delete(self, webhook_id: str):
        if webhook_id in self._webhooks:
            del self._webhooks[webhook_id]

    async def list(
        self,
        tenant_id: Optional[str] = None,
        status: Optional[WebhookStatus] = None,
        event_type: Optional[WebhookEventType] = None,
    ) -> List[Webhook]:
        result = []
        for webhook in self._webhooks.values():
            if tenant_id and webhook.tenant_id != tenant_id:
                continue
            if status and webhook.status != status:
                continue
            if event_type and not webhook.matches_event(event_type):
                continue
            result.append(webhook)
        return result
