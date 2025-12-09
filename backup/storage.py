"""
Backup Storage
Owner: Dev (Coder Agent)

Storage providers for backup data.
"""

import hashlib
import logging
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, BinaryIO, Dict, List, Optional

from .models import StorageProvider

logger = logging.getLogger(__name__)


@dataclass
class StorageObject:
    """Object in backup storage."""
    key: str = ""
    size_bytes: int = 0
    checksum: str = ""
    content_type: str = "application/octet-stream"
    created_at: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, str] = field(default_factory=dict)


class BackupStorage(ABC):
    """Abstract base class for backup storage."""

    @property
    @abstractmethod
    def provider(self) -> StorageProvider:
        """Get storage provider type."""
        pass

    @abstractmethod
    async def upload(
        self,
        key: str,
        data: BinaryIO,
        metadata: Dict[str, str] = None,
    ) -> StorageObject:
        """Upload data to storage."""
        pass

    @abstractmethod
    async def download(
        self,
        key: str,
    ) -> BinaryIO:
        """Download data from storage."""
        pass

    @abstractmethod
    async def delete(self, key: str) -> bool:
        """Delete object from storage."""
        pass

    @abstractmethod
    async def exists(self, key: str) -> bool:
        """Check if object exists."""
        pass

    @abstractmethod
    async def list_objects(
        self,
        prefix: str = "",
    ) -> List[StorageObject]:
        """List objects with prefix."""
        pass

    @abstractmethod
    async def get_metadata(self, key: str) -> Optional[StorageObject]:
        """Get object metadata."""
        pass


class LocalStorage(BackupStorage):
    """
    Local filesystem backup storage.

    For development and testing.
    """

    def __init__(
        self,
        base_path: str = "/tmp/backups",
    ):
        self.base_path = base_path
        os.makedirs(base_path, exist_ok=True)
        self._objects: Dict[str, StorageObject] = {}

    @property
    def provider(self) -> StorageProvider:
        return StorageProvider.LOCAL

    def _full_path(self, key: str) -> str:
        """Get full filesystem path for key."""
        return os.path.join(self.base_path, key)

    def _compute_checksum(self, data: bytes) -> str:
        """Compute SHA256 checksum."""
        return hashlib.sha256(data).hexdigest()

    async def upload(
        self,
        key: str,
        data: BinaryIO,
        metadata: Dict[str, str] = None,
    ) -> StorageObject:
        """Upload data to local storage."""
        full_path = self._full_path(key)

        # Create directory if needed
        os.makedirs(os.path.dirname(full_path), exist_ok=True)

        # Read and write data
        content = data.read()
        with open(full_path, "wb") as f:
            f.write(content)

        obj = StorageObject(
            key=key,
            size_bytes=len(content),
            checksum=self._compute_checksum(content),
            metadata=metadata or {},
        )

        self._objects[key] = obj
        logger.info(f"Uploaded {len(content)} bytes to {key}")

        return obj

    async def download(self, key: str) -> BinaryIO:
        """Download data from local storage."""
        full_path = self._full_path(key)

        if not os.path.exists(full_path):
            raise FileNotFoundError(f"Object not found: {key}")

        import io
        with open(full_path, "rb") as f:
            content = f.read()

        return io.BytesIO(content)

    async def delete(self, key: str) -> bool:
        """Delete object from local storage."""
        full_path = self._full_path(key)

        if os.path.exists(full_path):
            os.remove(full_path)
            if key in self._objects:
                del self._objects[key]
            logger.info(f"Deleted {key}")
            return True

        return False

    async def exists(self, key: str) -> bool:
        """Check if object exists."""
        return os.path.exists(self._full_path(key))

    async def list_objects(
        self,
        prefix: str = "",
    ) -> List[StorageObject]:
        """List objects with prefix."""
        objects = []

        for key, obj in self._objects.items():
            if key.startswith(prefix):
                objects.append(obj)

        return objects

    async def get_metadata(self, key: str) -> Optional[StorageObject]:
        """Get object metadata."""
        return self._objects.get(key)


class S3Storage(BackupStorage):
    """
    AWS S3 backup storage.

    Placeholder for production S3 integration.
    """

    def __init__(
        self,
        bucket: str,
        region: str = "us-east-1",
        access_key: str = "",
        secret_key: str = "",
        endpoint_url: str = None,
    ):
        self.bucket = bucket
        self.region = region
        self.access_key = access_key
        self.secret_key = secret_key
        self.endpoint_url = endpoint_url
        self._client = None
        self._mock_objects: Dict[str, StorageObject] = {}

    @property
    def provider(self) -> StorageProvider:
        return StorageProvider.S3

    async def _ensure_client(self):
        """Initialize S3 client."""
        if self._client is None:
            # Would initialize boto3 client here
            logger.info(f"Would initialize S3 client for bucket {self.bucket}")

    async def upload(
        self,
        key: str,
        data: BinaryIO,
        metadata: Dict[str, str] = None,
    ) -> StorageObject:
        """Upload data to S3."""
        await self._ensure_client()

        content = data.read()
        checksum = hashlib.sha256(content).hexdigest()

        # Would upload to S3 here
        logger.info(f"Would upload {len(content)} bytes to s3://{self.bucket}/{key}")

        obj = StorageObject(
            key=key,
            size_bytes=len(content),
            checksum=checksum,
            metadata=metadata or {},
        )

        self._mock_objects[key] = obj
        return obj

    async def download(self, key: str) -> BinaryIO:
        """Download data from S3."""
        await self._ensure_client()

        # Would download from S3 here
        logger.info(f"Would download s3://{self.bucket}/{key}")

        import io
        return io.BytesIO(b"mock data")

    async def delete(self, key: str) -> bool:
        """Delete object from S3."""
        await self._ensure_client()

        # Would delete from S3 here
        logger.info(f"Would delete s3://{self.bucket}/{key}")

        if key in self._mock_objects:
            del self._mock_objects[key]
            return True
        return False

    async def exists(self, key: str) -> bool:
        """Check if object exists in S3."""
        await self._ensure_client()
        return key in self._mock_objects

    async def list_objects(
        self,
        prefix: str = "",
    ) -> List[StorageObject]:
        """List objects with prefix."""
        await self._ensure_client()

        return [
            obj for key, obj in self._mock_objects.items()
            if key.startswith(prefix)
        ]

    async def get_metadata(self, key: str) -> Optional[StorageObject]:
        """Get object metadata from S3."""
        await self._ensure_client()
        return self._mock_objects.get(key)

    async def get_presigned_url(
        self,
        key: str,
        expiration_seconds: int = 3600,
    ) -> str:
        """Generate presigned URL for download."""
        await self._ensure_client()

        # Would generate presigned URL here
        return f"https://{self.bucket}.s3.{self.region}.amazonaws.com/{key}?signed=true"


class StorageManager:
    """
    Manages multiple storage backends.
    """

    def __init__(self):
        self._storages: Dict[str, BackupStorage] = {}
        self._default_storage: Optional[str] = None

    def register(
        self,
        name: str,
        storage: BackupStorage,
        is_default: bool = False,
    ):
        """Register a storage backend."""
        self._storages[name] = storage

        if is_default or self._default_storage is None:
            self._default_storage = name

        logger.info(f"Registered storage: {name} ({storage.provider.value})")

    def get(self, name: str = None) -> Optional[BackupStorage]:
        """Get storage by name."""
        if name:
            return self._storages.get(name)
        if self._default_storage:
            return self._storages.get(self._default_storage)
        return None

    def list_storages(self) -> List[Dict[str, Any]]:
        """List registered storages."""
        return [
            {
                "name": name,
                "provider": storage.provider.value,
                "is_default": name == self._default_storage,
            }
            for name, storage in self._storages.items()
        ]

    async def sync(
        self,
        source_name: str,
        dest_name: str,
        prefix: str = "",
    ) -> Dict[str, Any]:
        """Sync objects between storages."""
        source = self._storages.get(source_name)
        dest = self._storages.get(dest_name)

        if not source or not dest:
            return {"error": "Storage not found"}

        objects = await source.list_objects(prefix)
        synced = 0
        failed = 0

        for obj in objects:
            try:
                data = await source.download(obj.key)
                await dest.upload(obj.key, data, obj.metadata)
                synced += 1
            except Exception as e:
                logger.error(f"Failed to sync {obj.key}: {e}")
                failed += 1

        return {
            "synced": synced,
            "failed": failed,
            "total": len(objects),
        }
