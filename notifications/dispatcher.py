"""
Notification Dispatcher
Owner: Dev (Coder Agent)

Queuing, routing, and dispatching notifications.
"""

import asyncio
import logging
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, List, Optional

from .models import (
    Notification,
    NotificationChannel,
    NotificationPriority,
    NotificationStatus,
    NotificationPreference,
)
from .channels import (
    NotificationSender,
    ChannelRegistry,
    SendResult,
)

logger = logging.getLogger(__name__)


@dataclass
class QueuedNotification:
    """A notification in the queue."""
    notification: Notification
    priority: int  # Lower = higher priority
    queued_at: datetime = field(default_factory=datetime.utcnow)
    attempt: int = 0


class NotificationQueue:
    """
    Priority queue for notifications.
    """

    def __init__(self, max_size: int = 10000):
        self._queues: Dict[int, deque] = {}  # priority -> queue
        self._max_size = max_size
        self._total_count = 0

    def _priority_to_int(self, priority: NotificationPriority) -> int:
        """Convert priority to integer (lower = higher priority)."""
        mapping = {
            NotificationPriority.CRITICAL: 0,
            NotificationPriority.URGENT: 1,
            NotificationPriority.HIGH: 2,
            NotificationPriority.NORMAL: 3,
            NotificationPriority.LOW: 4,
        }
        return mapping.get(priority, 3)

    def enqueue(self, notification: Notification) -> bool:
        """Add notification to queue."""
        if self._total_count >= self._max_size:
            logger.warning("Notification queue full, dropping notification")
            return False

        priority = self._priority_to_int(notification.priority)

        if priority not in self._queues:
            self._queues[priority] = deque()

        queued = QueuedNotification(
            notification=notification,
            priority=priority,
        )

        self._queues[priority].append(queued)
        self._total_count += 1
        notification.status = NotificationStatus.QUEUED

        return True

    def dequeue(self) -> Optional[QueuedNotification]:
        """Get next notification from queue (highest priority first)."""
        for priority in sorted(self._queues.keys()):
            if self._queues[priority]:
                self._total_count -= 1
                return self._queues[priority].popleft()
        return None

    def peek(self) -> Optional[QueuedNotification]:
        """Peek at next notification without removing."""
        for priority in sorted(self._queues.keys()):
            if self._queues[priority]:
                return self._queues[priority][0]
        return None

    def size(self) -> int:
        """Get queue size."""
        return self._total_count

    def size_by_priority(self) -> Dict[str, int]:
        """Get queue size by priority."""
        result = {}
        priority_names = {0: "critical", 1: "urgent", 2: "high", 3: "normal", 4: "low"}
        for priority, queue in self._queues.items():
            name = priority_names.get(priority, str(priority))
            result[name] = len(queue)
        return result

    def clear(self):
        """Clear the queue."""
        self._queues.clear()
        self._total_count = 0


class NotificationRouter:
    """
    Routes notifications to appropriate channels based on preferences.
    """

    def __init__(self):
        self._preferences: Dict[str, NotificationPreference] = {}
        self._default_preference = NotificationPreference(
            enabled_channels=[
                NotificationChannel.EMAIL,
                NotificationChannel.IN_APP,
            ],
        )

    def set_preference(self, user_id: str, preference: NotificationPreference):
        """Set notification preference for user."""
        preference.user_id = user_id
        self._preferences[user_id] = preference

    def get_preference(self, user_id: str) -> NotificationPreference:
        """Get preference for user."""
        return self._preferences.get(user_id, self._default_preference)

    def route(
        self,
        notification: Notification,
    ) -> List[Notification]:
        """
        Route notification to appropriate channels.

        May return multiple notifications for different channels.
        """
        preference = self.get_preference(notification.recipient_id)

        # Check if should notify at all
        if not preference.should_notify(notification):
            return []

        # Route to enabled channels
        routed = []
        for channel in preference.enabled_channels:
            if notification.channel == NotificationChannel.IN_APP or channel == notification.channel:
                routed_notification = Notification(
                    title=notification.title,
                    message=notification.message,
                    html_content=notification.html_content,
                    channel=channel,
                    priority=notification.priority,
                    recipient_id=notification.recipient_id,
                    recipient_email=notification.recipient_email,
                    recipient_phone=notification.recipient_phone,
                    recipient_metadata=notification.recipient_metadata,
                    source_type=notification.source_type,
                    source_id=notification.source_id,
                    metadata=notification.metadata,
                    tags=notification.tags,
                    group_key=notification.group_key,
                    thread_id=notification.thread_id,
                )
                routed.append(routed_notification)

        return routed

    def should_batch(self, notification: Notification) -> bool:
        """Check if notification should be batched."""
        preference = self.get_preference(notification.recipient_id)
        return preference.digest_enabled and notification.priority in [
            NotificationPriority.LOW,
            NotificationPriority.NORMAL,
        ]


class NotificationDispatcher:
    """
    Main notification dispatcher.

    Features:
    - Queue management
    - Channel routing
    - Retry handling
    - Rate limiting
    - Batch processing
    """

    def __init__(
        self,
        channel_registry: ChannelRegistry = None,
        router: NotificationRouter = None,
        max_concurrent: int = 10,
        retry_delays: List[int] = None,
    ):
        self.channel_registry = channel_registry or ChannelRegistry()
        self.router = router or NotificationRouter()
        self.queue = NotificationQueue()

        self._max_concurrent = max_concurrent
        self._retry_delays = retry_delays or [60, 300, 900]  # 1min, 5min, 15min
        self._processing = False
        self._send_count = 0
        self._fail_count = 0

        # Rate limiting
        self._rate_limits: Dict[str, int] = {}  # channel -> max per minute
        self._rate_counts: Dict[str, List[datetime]] = {}

        # Callbacks
        self._on_send: Optional[Callable[[Notification, SendResult], None]] = None
        self._on_fail: Optional[Callable[[Notification, str], None]] = None

    def set_rate_limit(self, channel: NotificationChannel, per_minute: int):
        """Set rate limit for a channel."""
        self._rate_limits[channel.value] = per_minute

    def check_rate_limit(self, channel: NotificationChannel) -> bool:
        """Check if rate limit allows sending."""
        limit = self._rate_limits.get(channel.value)
        if not limit:
            return True

        now = datetime.utcnow()
        minute_ago = now - timedelta(minutes=1)

        # Clean old entries
        if channel.value in self._rate_counts:
            self._rate_counts[channel.value] = [
                t for t in self._rate_counts[channel.value]
                if t > minute_ago
            ]
        else:
            self._rate_counts[channel.value] = []

        return len(self._rate_counts[channel.value]) < limit

    def record_send(self, channel: NotificationChannel):
        """Record a send for rate limiting."""
        if channel.value not in self._rate_counts:
            self._rate_counts[channel.value] = []
        self._rate_counts[channel.value].append(datetime.utcnow())

    async def send(self, notification: Notification) -> SendResult:
        """Send a single notification directly."""
        sender = self.channel_registry.get(notification.channel)
        if not sender:
            return SendResult(
                success=False,
                notification_id=notification.id,
                channel=notification.channel,
                error=f"No sender for channel {notification.channel.value}",
            )

        # Check rate limit
        if not self.check_rate_limit(notification.channel):
            # Queue instead
            self.queue.enqueue(notification)
            return SendResult(
                success=False,
                notification_id=notification.id,
                channel=notification.channel,
                error="Rate limited, queued for later",
                is_retryable=True,
            )

        # Validate
        if not await sender.validate(notification):
            return SendResult(
                success=False,
                notification_id=notification.id,
                channel=notification.channel,
                error="Validation failed",
            )

        notification.status = NotificationStatus.SENDING

        # Send
        result = await sender.send(notification)
        self.record_send(notification.channel)

        if result.success:
            notification.status = NotificationStatus.SENT
            notification.sent_at = result.delivered_at
            self._send_count += 1
            if self._on_send:
                self._on_send(notification, result)
        else:
            notification.status = NotificationStatus.FAILED
            notification.last_error = result.error
            self._fail_count += 1
            if self._on_fail:
                self._on_fail(notification, result.error)

        return result

    async def send_routed(self, notification: Notification) -> List[SendResult]:
        """Send notification to all appropriate channels."""
        routed = self.router.route(notification)
        results = []

        for routed_notification in routed:
            result = await self.send(routed_notification)
            results.append(result)

        return results

    def enqueue(self, notification: Notification) -> bool:
        """Add notification to queue."""
        return self.queue.enqueue(notification)

    async def process_queue(
        self,
        batch_size: int = 100,
    ) -> Dict[str, Any]:
        """Process queued notifications."""
        if self._processing:
            return {"status": "already_processing"}

        self._processing = True
        processed = 0
        succeeded = 0
        failed = 0
        requeued = 0

        try:
            semaphore = asyncio.Semaphore(self._max_concurrent)

            async def process_one():
                nonlocal processed, succeeded, failed, requeued

                queued = self.queue.dequeue()
                if not queued:
                    return

                async with semaphore:
                    result = await self.send(queued.notification)
                    processed += 1

                    if result.success:
                        succeeded += 1
                    elif result.is_retryable and queued.attempt < len(self._retry_delays):
                        # Requeue for retry
                        queued.notification.retry_count = queued.attempt + 1
                        queued.notification.next_retry_at = datetime.utcnow() + timedelta(
                            seconds=self._retry_delays[queued.attempt]
                        )
                        queued.notification.status = NotificationStatus.RETRYING
                        self.queue.enqueue(queued.notification)
                        requeued += 1
                    else:
                        failed += 1

            tasks = []
            for _ in range(min(batch_size, self.queue.size())):
                if self.queue.size() > 0:
                    tasks.append(process_one())

            if tasks:
                await asyncio.gather(*tasks)

        finally:
            self._processing = False

        return {
            "processed": processed,
            "succeeded": succeeded,
            "failed": failed,
            "requeued": requeued,
            "remaining": self.queue.size(),
        }

    async def start_background_processing(
        self,
        interval_seconds: int = 5,
    ):
        """Start background queue processing."""
        logger.info("Starting background notification processing")

        while True:
            if self.queue.size() > 0:
                result = await self.process_queue()
                logger.debug(f"Processed notifications: {result}")
            await asyncio.sleep(interval_seconds)

    def on_send(self, callback: Callable[[Notification, SendResult], None]):
        """Set callback for successful sends."""
        self._on_send = callback

    def on_fail(self, callback: Callable[[Notification, str], None]):
        """Set callback for failed sends."""
        self._on_fail = callback

    def get_stats(self) -> Dict[str, Any]:
        """Get dispatcher statistics."""
        return {
            "queue_size": self.queue.size(),
            "queue_by_priority": self.queue.size_by_priority(),
            "total_sent": self._send_count,
            "total_failed": self._fail_count,
            "success_rate": (
                self._send_count / (self._send_count + self._fail_count)
                if (self._send_count + self._fail_count) > 0 else 0
            ),
            "is_processing": self._processing,
            "rate_limits": self._rate_limits,
        }


class NotificationService:
    """
    High-level notification service.

    Combines all notification components.
    """

    def __init__(self):
        self.channel_registry = ChannelRegistry()
        self.router = NotificationRouter()
        self.dispatcher = NotificationDispatcher(
            channel_registry=self.channel_registry,
            router=self.router,
        )

        self._notification_history: List[Notification] = []
        self._max_history = 10000

    async def notify(
        self,
        recipient_id: str,
        title: str,
        message: str,
        channel: NotificationChannel = None,
        priority: NotificationPriority = NotificationPriority.NORMAL,
        **kwargs,
    ) -> List[SendResult]:
        """Send a notification."""
        notification = Notification(
            title=title,
            message=message,
            channel=channel or NotificationChannel.IN_APP,
            priority=priority,
            recipient_id=recipient_id,
            **kwargs,
        )

        self._add_to_history(notification)

        if channel:
            results = [await self.dispatcher.send(notification)]
        else:
            results = await self.dispatcher.send_routed(notification)

        return results

    async def notify_batch(
        self,
        notifications: List[Notification],
    ) -> List[SendResult]:
        """Send multiple notifications."""
        results = []
        for notification in notifications:
            self._add_to_history(notification)
            result = await self.dispatcher.send(notification)
            results.append(result)
        return results

    def queue(self, notification: Notification) -> bool:
        """Queue a notification for later delivery."""
        self._add_to_history(notification)
        return self.dispatcher.enqueue(notification)

    async def process_queue(self) -> Dict[str, Any]:
        """Process queued notifications."""
        return await self.dispatcher.process_queue()

    def _add_to_history(self, notification: Notification):
        """Add notification to history."""
        self._notification_history.append(notification)
        if len(self._notification_history) > self._max_history:
            self._notification_history = self._notification_history[-self._max_history:]

    def get_history(
        self,
        recipient_id: str = None,
        limit: int = 100,
    ) -> List[Notification]:
        """Get notification history."""
        history = self._notification_history

        if recipient_id:
            history = [n for n in history if n.recipient_id == recipient_id]

        return history[-limit:]

    def set_preference(self, user_id: str, preference: NotificationPreference):
        """Set user notification preferences."""
        self.router.set_preference(user_id, preference)

    def get_stats(self) -> Dict[str, Any]:
        """Get service statistics."""
        return {
            "dispatcher": self.dispatcher.get_stats(),
            "history_size": len(self._notification_history),
        }
