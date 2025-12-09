"""
Mobile API
Owner: Dev (Coder Agent)

Mobile app backend, push notifications, and offline sync.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid

logger = logging.getLogger(__name__)


class Platform(str, Enum):
    """Mobile platforms."""
    IOS = "ios"
    ANDROID = "android"
    WEB = "web"


class NotificationPriority(str, Enum):
    """Notification priority levels."""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"


class SyncStatus(str, Enum):
    """Sync status."""
    SYNCED = "synced"
    PENDING = "pending"
    SYNCING = "syncing"
    CONFLICT = "conflict"
    FAILED = "failed"


@dataclass
class Device:
    """A registered mobile device."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    platform: Platform = Platform.IOS

    # Device info
    device_token: str = ""  # Push notification token
    device_model: str = ""
    os_version: str = ""
    app_version: str = ""

    # Settings
    push_enabled: bool = True
    notification_preferences: Dict[str, bool] = field(default_factory=dict)

    # Status
    is_active: bool = True
    last_active: datetime = field(default_factory=datetime.utcnow)

    # Timestamps
    registered_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "platform": self.platform.value,
            "device_model": self.device_model,
            "app_version": self.app_version,
            "push_enabled": self.push_enabled,
            "last_active": self.last_active.isoformat(),
        }


@dataclass
class PushNotification:
    """A push notification."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    device_id: str = ""
    user_id: str = ""

    # Content
    title: str = ""
    body: str = ""
    image_url: str = ""

    # Action
    action_type: str = ""  # open_url, open_screen, custom
    action_data: Dict[str, Any] = field(default_factory=dict)

    # Options
    priority: NotificationPriority = NotificationPriority.NORMAL
    badge_count: Optional[int] = None
    sound: str = "default"
    silent: bool = False

    # Delivery
    scheduled_at: Optional[datetime] = None
    sent_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    opened_at: Optional[datetime] = None

    # Status
    sent: bool = False
    delivered: bool = False
    opened: bool = False
    error: Optional[str] = None

    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_apns_payload(self) -> Dict[str, Any]:
        """Convert to APNS payload."""
        aps = {
            "alert": {
                "title": self.title,
                "body": self.body,
            },
            "sound": self.sound if not self.silent else None,
            "content-available": 1 if self.silent else 0,
        }

        if self.badge_count is not None:
            aps["badge"] = self.badge_count

        return {
            "aps": aps,
            "action_type": self.action_type,
            "action_data": self.action_data,
        }

    def to_fcm_payload(self) -> Dict[str, Any]:
        """Convert to FCM payload."""
        return {
            "notification": {
                "title": self.title,
                "body": self.body,
                "image": self.image_url or None,
            },
            "data": {
                "action_type": self.action_type,
                **{k: str(v) for k, v in self.action_data.items()},
            },
            "android": {
                "priority": self.priority.value,
            },
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "body": self.body,
            "priority": self.priority.value,
            "sent": self.sent,
            "delivered": self.delivered,
            "opened": self.opened,
            "created_at": self.created_at.isoformat(),
        }


@dataclass
class SyncRecord:
    """A sync record for offline data."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    device_id: str = ""
    user_id: str = ""

    # Data
    entity_type: str = ""  # agent, workflow, task, etc.
    entity_id: str = ""
    operation: str = ""  # create, update, delete
    data: Dict[str, Any] = field(default_factory=dict)

    # Versioning
    local_version: int = 0
    server_version: int = 0

    # Status
    status: SyncStatus = SyncStatus.PENDING
    conflict_data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

    # Timestamps
    local_timestamp: datetime = field(default_factory=datetime.utcnow)
    synced_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "operation": self.operation,
            "status": self.status.value,
            "local_version": self.local_version,
            "server_version": self.server_version,
        }


class DeviceRegistry:
    """
    Manages registered mobile devices.

    Features:
    - Device registration
    - Token management
    - Multi-device support
    """

    def __init__(self):
        self._devices: Dict[str, Device] = {}
        self._user_devices: Dict[str, List[str]] = {}  # user_id -> device_ids

    async def register_device(
        self,
        user_id: str,
        platform: Platform,
        device_token: str,
        device_model: str = "",
        os_version: str = "",
        app_version: str = "",
    ) -> Device:
        """Register a new device."""
        # Check if device already exists with this token
        for device in self._devices.values():
            if device.device_token == device_token:
                # Update existing device
                device.user_id = user_id
                device.last_active = datetime.utcnow()
                return device

        device = Device(
            user_id=user_id,
            platform=platform,
            device_token=device_token,
            device_model=device_model,
            os_version=os_version,
            app_version=app_version,
        )

        self._devices[device.id] = device

        if user_id not in self._user_devices:
            self._user_devices[user_id] = []
        self._user_devices[user_id].append(device.id)

        logger.info(f"Device registered: {device.id}")
        return device

    async def update_token(
        self,
        device_id: str,
        new_token: str,
    ) -> bool:
        """Update device push token."""
        device = self._devices.get(device_id)
        if not device:
            return False

        device.device_token = new_token
        device.last_active = datetime.utcnow()
        return True

    async def unregister_device(self, device_id: str) -> bool:
        """Unregister a device."""
        device = self._devices.pop(device_id, None)
        if not device:
            return False

        if device.user_id in self._user_devices:
            self._user_devices[device.user_id].remove(device_id)

        logger.info(f"Device unregistered: {device_id}")
        return True

    async def get_device(self, device_id: str) -> Optional[Device]:
        """Get device by ID."""
        return self._devices.get(device_id)

    async def get_user_devices(self, user_id: str) -> List[Device]:
        """Get all devices for a user."""
        device_ids = self._user_devices.get(user_id, [])
        return [self._devices[did] for did in device_ids if did in self._devices]

    async def update_preferences(
        self,
        device_id: str,
        preferences: Dict[str, bool],
    ) -> bool:
        """Update notification preferences."""
        device = self._devices.get(device_id)
        if not device:
            return False

        device.notification_preferences.update(preferences)
        return True

    async def mark_active(self, device_id: str) -> bool:
        """Mark device as active."""
        device = self._devices.get(device_id)
        if not device:
            return False

        device.last_active = datetime.utcnow()
        device.is_active = True
        return True

    def get_stats(self) -> Dict[str, Any]:
        """Get device statistics."""
        devices = list(self._devices.values())

        return {
            "total_devices": len(devices),
            "active_devices": len([d for d in devices if d.is_active]),
            "by_platform": {
                p.value: len([d for d in devices if d.platform == p])
                for p in Platform
            },
        }


class PushNotificationService:
    """
    Sends push notifications to mobile devices.

    Features:
    - APNS (iOS)
    - FCM (Android)
    - Web Push
    - Scheduled notifications
    """

    def __init__(self, device_registry: DeviceRegistry):
        self.device_registry = device_registry
        self._notifications: Dict[str, PushNotification] = {}
        self._scheduled: List[str] = []

    async def send(
        self,
        device_id: str,
        title: str,
        body: str,
        action_type: str = "",
        action_data: Dict[str, Any] = None,
        priority: NotificationPriority = NotificationPriority.NORMAL,
    ) -> PushNotification:
        """Send a push notification."""
        device = await self.device_registry.get_device(device_id)
        if not device:
            raise ValueError("Device not found")

        if not device.push_enabled:
            raise ValueError("Push notifications disabled for device")

        notification = PushNotification(
            device_id=device_id,
            user_id=device.user_id,
            title=title,
            body=body,
            action_type=action_type,
            action_data=action_data or {},
            priority=priority,
        )

        # Send based on platform
        if device.platform == Platform.IOS:
            await self._send_apns(device, notification)
        elif device.platform == Platform.ANDROID:
            await self._send_fcm(device, notification)
        else:
            await self._send_web_push(device, notification)

        self._notifications[notification.id] = notification
        return notification

    async def send_to_user(
        self,
        user_id: str,
        title: str,
        body: str,
        **kwargs,
    ) -> List[PushNotification]:
        """Send notification to all user devices."""
        devices = await self.device_registry.get_user_devices(user_id)
        notifications = []

        for device in devices:
            if device.push_enabled:
                try:
                    n = await self.send(device.id, title, body, **kwargs)
                    notifications.append(n)
                except Exception as e:
                    logger.error(f"Failed to send to {device.id}: {e}")

        return notifications

    async def schedule(
        self,
        device_id: str,
        title: str,
        body: str,
        scheduled_at: datetime,
        **kwargs,
    ) -> PushNotification:
        """Schedule a notification."""
        device = await self.device_registry.get_device(device_id)
        if not device:
            raise ValueError("Device not found")

        notification = PushNotification(
            device_id=device_id,
            user_id=device.user_id,
            title=title,
            body=body,
            scheduled_at=scheduled_at,
            **kwargs,
        )

        self._notifications[notification.id] = notification
        self._scheduled.append(notification.id)

        logger.info(f"Notification scheduled: {notification.id} for {scheduled_at}")
        return notification

    async def cancel_scheduled(self, notification_id: str) -> bool:
        """Cancel a scheduled notification."""
        if notification_id in self._scheduled:
            self._scheduled.remove(notification_id)
            del self._notifications[notification_id]
            return True
        return False

    async def _send_apns(
        self,
        device: Device,
        notification: PushNotification,
    ) -> None:
        """Send via Apple Push Notification Service."""
        payload = notification.to_apns_payload()
        logger.info(f"Would send APNS to {device.device_token[:20]}...")

        notification.sent = True
        notification.sent_at = datetime.utcnow()
        # Simulate delivery
        notification.delivered = True
        notification.delivered_at = datetime.utcnow()

    async def _send_fcm(
        self,
        device: Device,
        notification: PushNotification,
    ) -> None:
        """Send via Firebase Cloud Messaging."""
        payload = notification.to_fcm_payload()
        logger.info(f"Would send FCM to {device.device_token[:20]}...")

        notification.sent = True
        notification.sent_at = datetime.utcnow()
        notification.delivered = True
        notification.delivered_at = datetime.utcnow()

    async def _send_web_push(
        self,
        device: Device,
        notification: PushNotification,
    ) -> None:
        """Send via Web Push."""
        logger.info(f"Would send Web Push to {device.device_token[:20]}...")

        notification.sent = True
        notification.sent_at = datetime.utcnow()

    async def mark_opened(self, notification_id: str) -> bool:
        """Mark notification as opened."""
        notification = self._notifications.get(notification_id)
        if not notification:
            return False

        notification.opened = True
        notification.opened_at = datetime.utcnow()
        return True

    async def get_notification(
        self,
        notification_id: str,
    ) -> Optional[PushNotification]:
        """Get notification by ID."""
        return self._notifications.get(notification_id)

    async def get_user_notifications(
        self,
        user_id: str,
        limit: int = 50,
    ) -> List[PushNotification]:
        """Get notifications for a user."""
        notifications = [
            n for n in self._notifications.values()
            if n.user_id == user_id
        ]
        return sorted(notifications, key=lambda n: n.created_at, reverse=True)[:limit]

    def get_stats(self) -> Dict[str, Any]:
        """Get notification statistics."""
        notifications = list(self._notifications.values())

        return {
            "total_sent": len([n for n in notifications if n.sent]),
            "total_delivered": len([n for n in notifications if n.delivered]),
            "total_opened": len([n for n in notifications if n.opened]),
            "scheduled": len(self._scheduled),
        }


class OfflineSync:
    """
    Handles offline data synchronization.

    Features:
    - Conflict detection
    - Merge strategies
    - Delta sync
    """

    def __init__(self):
        self._pending_syncs: Dict[str, SyncRecord] = {}
        self._sync_history: List[SyncRecord] = []
        self._entity_versions: Dict[str, int] = {}  # entity_id -> version

    async def queue_sync(
        self,
        device_id: str,
        user_id: str,
        entity_type: str,
        entity_id: str,
        operation: str,
        data: Dict[str, Any],
        local_version: int = 0,
    ) -> SyncRecord:
        """Queue a sync operation."""
        record = SyncRecord(
            device_id=device_id,
            user_id=user_id,
            entity_type=entity_type,
            entity_id=entity_id,
            operation=operation,
            data=data,
            local_version=local_version,
            server_version=self._entity_versions.get(entity_id, 0),
        )

        self._pending_syncs[record.id] = record
        logger.info(f"Sync queued: {record.id}")
        return record

    async def process_sync(
        self,
        sync_id: str,
    ) -> SyncRecord:
        """Process a sync record."""
        record = self._pending_syncs.get(sync_id)
        if not record:
            raise ValueError("Sync record not found")

        record.status = SyncStatus.SYNCING

        # Check for conflicts
        server_version = self._entity_versions.get(record.entity_id, 0)
        if record.local_version < server_version:
            # Conflict detected
            record.status = SyncStatus.CONFLICT
            record.conflict_data = await self._get_server_data(record.entity_id)
            return record

        # Apply operation
        try:
            if record.operation == "create":
                await self._apply_create(record)
            elif record.operation == "update":
                await self._apply_update(record)
            elif record.operation == "delete":
                await self._apply_delete(record)

            record.status = SyncStatus.SYNCED
            record.synced_at = datetime.utcnow()
            record.server_version = self._entity_versions.get(record.entity_id, 0)

            # Move to history
            del self._pending_syncs[sync_id]
            self._sync_history.append(record)

        except Exception as e:
            record.status = SyncStatus.FAILED
            record.error = str(e)
            logger.error(f"Sync failed: {e}")

        return record

    async def resolve_conflict(
        self,
        sync_id: str,
        resolution: str,  # keep_local, keep_server, merge
        merged_data: Dict[str, Any] = None,
    ) -> SyncRecord:
        """Resolve a sync conflict."""
        record = self._pending_syncs.get(sync_id)
        if not record or record.status != SyncStatus.CONFLICT:
            raise ValueError("No conflict to resolve")

        if resolution == "keep_local":
            # Force local version
            record.data["_force"] = True
            return await self.process_sync(sync_id)

        elif resolution == "keep_server":
            # Discard local changes
            record.status = SyncStatus.SYNCED
            record.data = record.conflict_data
            del self._pending_syncs[sync_id]
            self._sync_history.append(record)
            return record

        elif resolution == "merge" and merged_data:
            # Use merged data
            record.data = merged_data
            record.status = SyncStatus.PENDING
            return await self.process_sync(sync_id)

        raise ValueError(f"Invalid resolution: {resolution}")

    async def _get_server_data(self, entity_id: str) -> Dict[str, Any]:
        """Get current server data for entity."""
        # Would fetch from database
        return {"server_data": True, "version": self._entity_versions.get(entity_id, 0)}

    async def _apply_create(self, record: SyncRecord) -> None:
        """Apply create operation."""
        # Would insert into database
        self._entity_versions[record.entity_id] = 1
        logger.info(f"Created entity: {record.entity_id}")

    async def _apply_update(self, record: SyncRecord) -> None:
        """Apply update operation."""
        # Would update in database
        current = self._entity_versions.get(record.entity_id, 0)
        self._entity_versions[record.entity_id] = current + 1
        logger.info(f"Updated entity: {record.entity_id}")

    async def _apply_delete(self, record: SyncRecord) -> None:
        """Apply delete operation."""
        # Would delete from database
        if record.entity_id in self._entity_versions:
            del self._entity_versions[record.entity_id]
        logger.info(f"Deleted entity: {record.entity_id}")

    async def get_pending_syncs(
        self,
        device_id: str = None,
        user_id: str = None,
    ) -> List[SyncRecord]:
        """Get pending sync records."""
        records = list(self._pending_syncs.values())

        if device_id:
            records = [r for r in records if r.device_id == device_id]
        if user_id:
            records = [r for r in records if r.user_id == user_id]

        return records

    async def get_changes_since(
        self,
        entity_type: str,
        since_version: int,
    ) -> List[Dict[str, Any]]:
        """Get changes since a version for delta sync."""
        # Would query change log
        return []

    def get_stats(self) -> Dict[str, Any]:
        """Get sync statistics."""
        pending = list(self._pending_syncs.values())

        return {
            "pending_syncs": len(pending),
            "conflicts": len([r for r in pending if r.status == SyncStatus.CONFLICT]),
            "total_synced": len(self._sync_history),
        }


class MobileAPI:
    """
    Mobile API facade.

    Provides unified API for mobile clients.
    """

    def __init__(self):
        self.device_registry = DeviceRegistry()
        self.push_service = PushNotificationService(self.device_registry)
        self.sync = OfflineSync()

    async def register_device(
        self,
        user_id: str,
        platform: str,
        device_token: str,
        **kwargs,
    ) -> Device:
        """Register mobile device."""
        return await self.device_registry.register_device(
            user_id=user_id,
            platform=Platform(platform),
            device_token=device_token,
            **kwargs,
        )

    async def send_notification(
        self,
        user_id: str,
        title: str,
        body: str,
        **kwargs,
    ) -> List[PushNotification]:
        """Send notification to user."""
        return await self.push_service.send_to_user(
            user_id=user_id,
            title=title,
            body=body,
            **kwargs,
        )

    async def sync_changes(
        self,
        device_id: str,
        changes: List[Dict[str, Any]],
    ) -> List[SyncRecord]:
        """Sync offline changes."""
        device = await self.device_registry.get_device(device_id)
        if not device:
            raise ValueError("Device not found")

        results = []
        for change in changes:
            record = await self.sync.queue_sync(
                device_id=device_id,
                user_id=device.user_id,
                entity_type=change.get("entity_type", ""),
                entity_id=change.get("entity_id", ""),
                operation=change.get("operation", ""),
                data=change.get("data", {}),
                local_version=change.get("version", 0),
            )
            processed = await self.sync.process_sync(record.id)
            results.append(processed)

        return results

    def get_stats(self) -> Dict[str, Any]:
        """Get mobile API statistics."""
        return {
            "devices": self.device_registry.get_stats(),
            "notifications": self.push_service.get_stats(),
            "sync": self.sync.get_stats(),
        }
