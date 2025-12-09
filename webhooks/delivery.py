"""
Webhook Delivery Service
Owner: Dev (Coder Agent)

Handles reliable webhook delivery with retries.
"""

import asyncio
import json
import time
from datetime import datetime
from typing import Any, Dict, List, Optional
import logging

from .models import (
    Webhook,
    WebhookEvent,
    WebhookDelivery,
    WebhookStatus,
    DeliveryStatus,
)
from .signature import create_signature_header

logger = logging.getLogger(__name__)


class WebhookDeliveryService:
    """
    Reliable webhook delivery with retries.

    Features:
    - Async HTTP delivery
    - Exponential backoff retries
    - Delivery logging
    - Failure tracking
    """

    def __init__(
        self,
        max_retries: int = 3,
        retry_delays: Optional[List[int]] = None,
        timeout: int = 30,
        max_concurrent: int = 10,
    ):
        """
        Initialize delivery service.

        Args:
            max_retries: Maximum retry attempts
            retry_delays: Delay in seconds between retries (exponential backoff)
            timeout: Request timeout in seconds
            max_concurrent: Maximum concurrent deliveries
        """
        self.max_retries = max_retries
        self.retry_delays = retry_delays or [60, 300, 900]  # 1min, 5min, 15min
        self.timeout = timeout
        self.max_concurrent = max_concurrent

        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._delivery_log: List[WebhookDelivery] = []
        self._pending_retries: List[tuple[Webhook, WebhookEvent, int]] = []

    async def deliver(
        self,
        webhook: Webhook,
        event: WebhookEvent,
    ) -> WebhookDelivery:
        """
        Deliver an event to a webhook.

        Args:
            webhook: Webhook to deliver to
            event: Event to deliver

        Returns:
            WebhookDelivery record
        """
        return await self._deliver_with_retries(webhook, event, attempt=1)

    async def _deliver_with_retries(
        self,
        webhook: Webhook,
        event: WebhookEvent,
        attempt: int,
    ) -> WebhookDelivery:
        """Deliver with retry logic."""
        delivery = WebhookDelivery.create(
            webhook_id=webhook.id,
            event_id=event.id,
            attempt=attempt,
        )

        async with self._semaphore:
            try:
                # Make HTTP request
                success, delivery = await self._make_request(webhook, event, delivery)

                if success:
                    delivery.status = DeliveryStatus.SUCCESS
                    logger.info(f"Webhook delivered: {webhook.name} <- {event.event_type.value}")
                else:
                    # Schedule retry if attempts remaining
                    if attempt < self.max_retries:
                        delivery.status = DeliveryStatus.RETRYING
                        self._schedule_retry(webhook, event, attempt + 1)
                    else:
                        delivery.status = DeliveryStatus.FAILED
                        logger.warning(
                            f"Webhook delivery failed after {attempt} attempts: "
                            f"{webhook.name}"
                        )

            except Exception as e:
                delivery.status = DeliveryStatus.FAILED
                delivery.error = str(e)
                logger.error(f"Webhook delivery error: {e}")

        delivery.completed_at = datetime.utcnow()
        self._delivery_log.append(delivery)
        return delivery

    async def _make_request(
        self,
        webhook: Webhook,
        event: WebhookEvent,
        delivery: WebhookDelivery,
    ) -> tuple[bool, WebhookDelivery]:
        """Make the HTTP request."""
        try:
            import aiohttp
        except ImportError:
            raise ImportError("aiohttp required: pip install aiohttp")

        # Prepare payload
        payload = json.dumps(event.to_dict())
        delivery.request_body = payload

        # Create headers
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "AgentSuite-Webhook/1.0",
            "X-Webhook-ID": webhook.id,
            "X-Event-ID": event.id,
            "X-Event-Type": event.event_type.value,
        }

        # Add signature
        sig_headers = create_signature_header(payload, webhook.secret)
        headers.update(sig_headers)

        # Add custom headers
        headers.update(webhook.headers)

        start_time = time.time()

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    webhook.url,
                    data=payload,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=self.timeout),
                ) as response:
                    delivery.response_status = response.status
                    delivery.response_body = await response.text()
                    delivery.duration_ms = (time.time() - start_time) * 1000

                    # Success if 2xx status
                    return 200 <= response.status < 300, delivery

        except asyncio.TimeoutError:
            delivery.error = "Request timeout"
            delivery.duration_ms = (time.time() - start_time) * 1000
            return False, delivery

        except Exception as e:
            delivery.error = str(e)
            delivery.duration_ms = (time.time() - start_time) * 1000
            return False, delivery

    def _schedule_retry(
        self,
        webhook: Webhook,
        event: WebhookEvent,
        attempt: int,
    ):
        """Schedule a retry attempt."""
        delay = self.retry_delays[min(attempt - 1, len(self.retry_delays) - 1)]
        self._pending_retries.append((webhook, event, attempt))

        # Start retry task
        asyncio.create_task(self._delayed_retry(webhook, event, attempt, delay))

    async def _delayed_retry(
        self,
        webhook: Webhook,
        event: WebhookEvent,
        attempt: int,
        delay: int,
    ):
        """Execute a delayed retry."""
        await asyncio.sleep(delay)
        await self._deliver_with_retries(webhook, event, attempt)

    async def deliver_batch(
        self,
        webhooks: List[Webhook],
        event: WebhookEvent,
    ) -> List[WebhookDelivery]:
        """
        Deliver an event to multiple webhooks.

        Args:
            webhooks: List of webhooks to deliver to
            event: Event to deliver

        Returns:
            List of delivery records
        """
        tasks = [
            self.deliver(webhook, event)
            for webhook in webhooks
            if webhook.status == WebhookStatus.ACTIVE
            and webhook.matches_event(event.event_type)
        ]

        return await asyncio.gather(*tasks)

    def get_delivery_log(
        self,
        webhook_id: Optional[str] = None,
        event_id: Optional[str] = None,
        status: Optional[DeliveryStatus] = None,
        limit: int = 100,
    ) -> List[WebhookDelivery]:
        """Get delivery log with optional filters."""
        logs = self._delivery_log

        if webhook_id:
            logs = [d for d in logs if d.webhook_id == webhook_id]
        if event_id:
            logs = [d for d in logs if d.event_id == event_id]
        if status:
            logs = [d for d in logs if d.status == status]

        return sorted(
            logs,
            key=lambda d: d.created_at,
            reverse=True,
        )[:limit]

    def get_pending_retries(self) -> List[tuple[str, str, int]]:
        """Get list of pending retries."""
        return [
            (w.id, e.id, a)
            for w, e, a in self._pending_retries
        ]

    def get_stats(self) -> Dict[str, Any]:
        """Get delivery statistics."""
        total = len(self._delivery_log)
        success = sum(1 for d in self._delivery_log if d.status == DeliveryStatus.SUCCESS)
        failed = sum(1 for d in self._delivery_log if d.status == DeliveryStatus.FAILED)
        retrying = sum(1 for d in self._delivery_log if d.status == DeliveryStatus.RETRYING)

        avg_duration = 0
        durations = [d.duration_ms for d in self._delivery_log if d.duration_ms]
        if durations:
            avg_duration = sum(durations) / len(durations)

        return {
            "total_deliveries": total,
            "successful": success,
            "failed": failed,
            "retrying": retrying,
            "pending_retries": len(self._pending_retries),
            "avg_duration_ms": round(avg_duration, 2),
            "success_rate": round(success / total * 100, 2) if total > 0 else 0,
        }
