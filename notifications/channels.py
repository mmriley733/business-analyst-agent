"""
Notification Channels
Owner: Dev (Coder Agent)

Channel implementations for sending notifications.
"""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

from .models import (
    Notification,
    NotificationChannel,
    NotificationStatus,
)

logger = logging.getLogger(__name__)


@dataclass
class SendResult:
    """Result of sending a notification."""
    success: bool = False
    notification_id: str = ""
    channel: NotificationChannel = NotificationChannel.IN_APP

    # Delivery info
    external_id: Optional[str] = None  # ID from external service
    delivered_at: Optional[datetime] = None

    # Error info
    error: Optional[str] = None
    error_code: Optional[str] = None
    is_retryable: bool = False

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)


class NotificationSender(ABC):
    """Abstract base class for notification senders."""

    @property
    @abstractmethod
    def channel(self) -> NotificationChannel:
        """Get the channel this sender handles."""
        pass

    @abstractmethod
    async def send(self, notification: Notification) -> SendResult:
        """Send a notification."""
        pass

    @abstractmethod
    async def send_batch(
        self,
        notifications: List[Notification],
    ) -> List[SendResult]:
        """Send multiple notifications."""
        pass

    async def validate(self, notification: Notification) -> bool:
        """Validate notification can be sent."""
        return True

    async def health_check(self) -> bool:
        """Check if channel is healthy."""
        return True


class EmailSender(NotificationSender):
    """
    Email notification sender.

    Placeholder for email integration (SendGrid, SES, etc.).
    """

    def __init__(
        self,
        api_key: str = "",
        from_email: str = "notifications@example.com",
        from_name: str = "AI Agent Suite",
    ):
        self.api_key = api_key
        self.from_email = from_email
        self.from_name = from_name
        self._client = None
        self._stats = {"sent": 0, "failed": 0}

    @property
    def channel(self) -> NotificationChannel:
        return NotificationChannel.EMAIL

    async def send(self, notification: Notification) -> SendResult:
        """Send email notification."""
        if not notification.recipient_email:
            return SendResult(
                success=False,
                notification_id=notification.id,
                channel=self.channel,
                error="No recipient email",
            )

        try:
            # Would integrate with email service here
            logger.info(
                f"Would send email to {notification.recipient_email}: "
                f"{notification.title}"
            )

            self._stats["sent"] += 1

            return SendResult(
                success=True,
                notification_id=notification.id,
                channel=self.channel,
                external_id=f"email_{notification.id}",
                delivered_at=datetime.utcnow(),
            )

        except Exception as e:
            self._stats["failed"] += 1
            return SendResult(
                success=False,
                notification_id=notification.id,
                channel=self.channel,
                error=str(e),
                is_retryable=True,
            )

    async def send_batch(
        self,
        notifications: List[Notification],
    ) -> List[SendResult]:
        """Send batch of emails."""
        results = []
        for notification in notifications:
            result = await self.send(notification)
            results.append(result)
        return results

    async def validate(self, notification: Notification) -> bool:
        """Validate email notification."""
        if not notification.recipient_email:
            return False
        # Basic email format check
        return "@" in notification.recipient_email

    def get_stats(self) -> Dict[str, Any]:
        return self._stats


class SlackSender(NotificationSender):
    """
    Slack notification sender.

    Placeholder for Slack integration.
    """

    def __init__(
        self,
        bot_token: str = "",
        default_channel: str = "#notifications",
    ):
        self.bot_token = bot_token
        self.default_channel = default_channel
        self._client = None
        self._stats = {"sent": 0, "failed": 0}

    @property
    def channel(self) -> NotificationChannel:
        return NotificationChannel.SLACK

    async def send(self, notification: Notification) -> SendResult:
        """Send Slack notification."""
        slack_channel = notification.recipient_metadata.get(
            "slack_channel",
            self.default_channel
        )

        try:
            # Build Slack message
            blocks = self._build_blocks(notification)

            # Would send via Slack API here
            logger.info(
                f"Would send Slack message to {slack_channel}: "
                f"{notification.title}"
            )

            self._stats["sent"] += 1

            return SendResult(
                success=True,
                notification_id=notification.id,
                channel=self.channel,
                external_id=f"slack_{notification.id}",
                delivered_at=datetime.utcnow(),
                metadata={"channel": slack_channel},
            )

        except Exception as e:
            self._stats["failed"] += 1
            return SendResult(
                success=False,
                notification_id=notification.id,
                channel=self.channel,
                error=str(e),
                is_retryable=True,
            )

    def _build_blocks(self, notification: Notification) -> List[Dict[str, Any]]:
        """Build Slack blocks for notification."""
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": notification.title,
                }
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": notification.message,
                }
            },
        ]

        # Add priority indicator
        if notification.priority.value in ["urgent", "critical"]:
            blocks.insert(0, {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f":warning: *{notification.priority.value.upper()}*"
                    }
                ]
            })

        return blocks

    async def send_batch(
        self,
        notifications: List[Notification],
    ) -> List[SendResult]:
        """Send batch of Slack messages."""
        results = []
        for notification in notifications:
            result = await self.send(notification)
            results.append(result)
        return results

    def get_stats(self) -> Dict[str, Any]:
        return self._stats


class WebhookSender(NotificationSender):
    """
    Webhook notification sender.

    Sends notifications to configured webhook URLs.
    """

    def __init__(
        self,
        default_url: str = "",
        timeout_seconds: int = 30,
        headers: Dict[str, str] = None,
    ):
        self.default_url = default_url
        self.timeout_seconds = timeout_seconds
        self.headers = headers or {"Content-Type": "application/json"}
        self._stats = {"sent": 0, "failed": 0}

    @property
    def channel(self) -> NotificationChannel:
        return NotificationChannel.WEBHOOK

    async def send(self, notification: Notification) -> SendResult:
        """Send webhook notification."""
        url = notification.recipient_metadata.get("webhook_url", self.default_url)

        if not url:
            return SendResult(
                success=False,
                notification_id=notification.id,
                channel=self.channel,
                error="No webhook URL configured",
            )

        try:
            payload = self._build_payload(notification)

            # Would send HTTP request here
            logger.info(f"Would POST to {url}: {notification.title}")

            self._stats["sent"] += 1

            return SendResult(
                success=True,
                notification_id=notification.id,
                channel=self.channel,
                delivered_at=datetime.utcnow(),
                metadata={"url": url},
            )

        except Exception as e:
            self._stats["failed"] += 1
            return SendResult(
                success=False,
                notification_id=notification.id,
                channel=self.channel,
                error=str(e),
                is_retryable=True,
            )

    def _build_payload(self, notification: Notification) -> Dict[str, Any]:
        """Build webhook payload."""
        return {
            "id": notification.id,
            "title": notification.title,
            "message": notification.message,
            "priority": notification.priority.value,
            "source_type": notification.source_type,
            "source_id": notification.source_id,
            "metadata": notification.metadata,
            "timestamp": notification.created_at.isoformat(),
        }

    async def send_batch(
        self,
        notifications: List[Notification],
    ) -> List[SendResult]:
        """Send batch of webhook notifications."""
        results = []
        for notification in notifications:
            result = await self.send(notification)
            results.append(result)
        return results

    def get_stats(self) -> Dict[str, Any]:
        return self._stats


class SMSSender(NotificationSender):
    """
    SMS notification sender.

    Placeholder for SMS integration (Twilio, etc.).
    """

    def __init__(
        self,
        account_sid: str = "",
        auth_token: str = "",
        from_number: str = "",
    ):
        self.account_sid = account_sid
        self.auth_token = auth_token
        self.from_number = from_number
        self._client = None
        self._stats = {"sent": 0, "failed": 0}

    @property
    def channel(self) -> NotificationChannel:
        return NotificationChannel.SMS

    async def send(self, notification: Notification) -> SendResult:
        """Send SMS notification."""
        if not notification.recipient_phone:
            return SendResult(
                success=False,
                notification_id=notification.id,
                channel=self.channel,
                error="No recipient phone number",
            )

        try:
            # Truncate message for SMS
            sms_message = f"{notification.title}: {notification.message}"
            if len(sms_message) > 160:
                sms_message = sms_message[:157] + "..."

            # Would send via Twilio here
            logger.info(
                f"Would send SMS to {notification.recipient_phone}: "
                f"{sms_message}"
            )

            self._stats["sent"] += 1

            return SendResult(
                success=True,
                notification_id=notification.id,
                channel=self.channel,
                external_id=f"sms_{notification.id}",
                delivered_at=datetime.utcnow(),
            )

        except Exception as e:
            self._stats["failed"] += 1
            return SendResult(
                success=False,
                notification_id=notification.id,
                channel=self.channel,
                error=str(e),
                is_retryable=True,
            )

    async def send_batch(
        self,
        notifications: List[Notification],
    ) -> List[SendResult]:
        """Send batch of SMS."""
        results = []
        for notification in notifications:
            result = await self.send(notification)
            results.append(result)
        return results

    async def validate(self, notification: Notification) -> bool:
        """Validate SMS notification."""
        if not notification.recipient_phone:
            return False
        # Basic phone format check (digits, +, -, spaces)
        phone = notification.recipient_phone
        cleaned = "".join(c for c in phone if c.isdigit())
        return len(cleaned) >= 10

    def get_stats(self) -> Dict[str, Any]:
        return self._stats


class InAppSender(NotificationSender):
    """
    In-app notification sender.

    Stores notifications for retrieval via API.
    """

    def __init__(self):
        self._notifications: Dict[str, List[Notification]] = {}  # user_id -> notifications
        self._stats = {"sent": 0}

    @property
    def channel(self) -> NotificationChannel:
        return NotificationChannel.IN_APP

    async def send(self, notification: Notification) -> SendResult:
        """Store in-app notification."""
        user_id = notification.recipient_id

        if user_id not in self._notifications:
            self._notifications[user_id] = []

        notification.status = NotificationStatus.DELIVERED
        notification.delivered_at = datetime.utcnow()
        self._notifications[user_id].append(notification)

        self._stats["sent"] += 1

        return SendResult(
            success=True,
            notification_id=notification.id,
            channel=self.channel,
            delivered_at=datetime.utcnow(),
        )

    async def send_batch(
        self,
        notifications: List[Notification],
    ) -> List[SendResult]:
        """Store batch of in-app notifications."""
        results = []
        for notification in notifications:
            result = await self.send(notification)
            results.append(result)
        return results

    def get_unread(self, user_id: str) -> List[Notification]:
        """Get unread notifications for user."""
        notifications = self._notifications.get(user_id, [])
        return [n for n in notifications if n.read_at is None]

    def mark_read(self, user_id: str, notification_id: str) -> bool:
        """Mark notification as read."""
        notifications = self._notifications.get(user_id, [])
        for n in notifications:
            if n.id == notification_id:
                n.read_at = datetime.utcnow()
                return True
        return False

    def get_stats(self) -> Dict[str, Any]:
        total_stored = sum(len(n) for n in self._notifications.values())
        return {
            **self._stats,
            "users_with_notifications": len(self._notifications),
            "total_stored": total_stored,
        }


class ChannelRegistry:
    """Registry of notification channels."""

    def __init__(self):
        self._senders: Dict[NotificationChannel, NotificationSender] = {}
        self._register_defaults()

    def _register_defaults(self):
        """Register default senders."""
        self.register(EmailSender())
        self.register(SlackSender())
        self.register(WebhookSender())
        self.register(SMSSender())
        self.register(InAppSender())

    def register(self, sender: NotificationSender):
        """Register a sender."""
        self._senders[sender.channel] = sender
        logger.info(f"Registered sender for {sender.channel.value}")

    def get(self, channel: NotificationChannel) -> Optional[NotificationSender]:
        """Get sender for channel."""
        return self._senders.get(channel)

    def list_channels(self) -> List[NotificationChannel]:
        """List registered channels."""
        return list(self._senders.keys())

    async def health_check_all(self) -> Dict[str, bool]:
        """Check health of all channels."""
        results = {}
        for channel, sender in self._senders.items():
            try:
                results[channel.value] = await sender.health_check()
            except Exception:
                results[channel.value] = False
        return results
