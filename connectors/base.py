"""
Base Connector

Base classes and interfaces for enterprise connectors.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Generic, TypeVar
from datetime import datetime
from enum import Enum
from abc import ABC, abstractmethod
import asyncio


class ConnectorStatus(Enum):
    """Status of a connector."""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"
    RATE_LIMITED = "rate_limited"


class AuthType(Enum):
    """Authentication types."""
    NONE = "none"
    API_KEY = "api_key"
    BASIC = "basic"
    OAUTH2 = "oauth2"
    JWT = "jwt"
    CERTIFICATE = "certificate"


@dataclass
class ConnectorConfig:
    """Base configuration for connectors."""
    name: str
    connector_type: str

    # Connection
    host: str = ""
    port: int = 0
    timeout_seconds: int = 30

    # Authentication
    auth_type: AuthType = AuthType.NONE
    credentials: Dict[str, str] = field(default_factory=dict)

    # Connection pooling
    pool_size: int = 5
    pool_timeout: int = 30

    # Retry settings
    max_retries: int = 3
    retry_delay: float = 1.0

    # Rate limiting
    rate_limit_requests: int = 100
    rate_limit_period: int = 60  # seconds

    # Additional options
    options: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ConnectorMetrics:
    """Metrics for a connector."""
    requests_total: int = 0
    requests_success: int = 0
    requests_failed: int = 0
    bytes_sent: int = 0
    bytes_received: int = 0
    avg_latency_ms: float = 0.0
    last_error: Optional[str] = None
    last_error_time: Optional[datetime] = None
    uptime_seconds: float = 0.0


T = TypeVar('T')


class Connector(ABC, Generic[T]):
    """
    Abstract base class for all connectors.

    Provides common functionality for:
    - Connection management
    - Authentication
    - Rate limiting
    - Metrics collection
    - Error handling
    """

    def __init__(self, config: ConnectorConfig):
        self.config = config
        self.status = ConnectorStatus.DISCONNECTED
        self.metrics = ConnectorMetrics()

        self._connection: Optional[T] = None
        self._connected_at: Optional[datetime] = None
        self._rate_limit_tokens: int = config.rate_limit_requests
        self._last_token_refresh: datetime = datetime.now()
        self._lock = asyncio.Lock()

    @property
    def is_connected(self) -> bool:
        """Check if connector is connected."""
        return self.status == ConnectorStatus.CONNECTED

    @abstractmethod
    async def connect(self) -> bool:
        """Establish connection. Returns True if successful."""
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """Close connection."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if connection is healthy."""
        pass

    async def ensure_connected(self) -> None:
        """Ensure connector is connected."""
        if not self.is_connected:
            await self.connect()

    async def reconnect(self) -> bool:
        """Reconnect the connector."""
        await self.disconnect()
        return await self.connect()

    async def _check_rate_limit(self) -> None:
        """Check and enforce rate limiting."""
        async with self._lock:
            # Refresh tokens
            now = datetime.now()
            elapsed = (now - self._last_token_refresh).total_seconds()

            if elapsed >= self.config.rate_limit_period:
                self._rate_limit_tokens = self.config.rate_limit_requests
                self._last_token_refresh = now
            else:
                # Add tokens proportionally
                tokens_to_add = int(
                    (elapsed / self.config.rate_limit_period) *
                    self.config.rate_limit_requests
                )
                self._rate_limit_tokens = min(
                    self.config.rate_limit_requests,
                    self._rate_limit_tokens + tokens_to_add
                )

            if self._rate_limit_tokens <= 0:
                self.status = ConnectorStatus.RATE_LIMITED
                raise RateLimitError("Rate limit exceeded")

            self._rate_limit_tokens -= 1

    async def _execute_with_retry(
        self,
        operation: Any,
        *args,
        **kwargs
    ) -> Any:
        """Execute an operation with retry logic."""
        last_error = None

        for attempt in range(self.config.max_retries + 1):
            try:
                await self._check_rate_limit()

                start = datetime.now()
                result = await operation(*args, **kwargs)
                duration = (datetime.now() - start).total_seconds() * 1000

                # Update metrics
                self.metrics.requests_total += 1
                self.metrics.requests_success += 1
                self.metrics.avg_latency_ms = (
                    (self.metrics.avg_latency_ms * (self.metrics.requests_success - 1) + duration) /
                    self.metrics.requests_success
                )

                return result

            except RateLimitError:
                raise

            except Exception as e:
                last_error = e
                self.metrics.requests_total += 1
                self.metrics.requests_failed += 1
                self.metrics.last_error = str(e)
                self.metrics.last_error_time = datetime.now()

                if attempt < self.config.max_retries:
                    await asyncio.sleep(self.config.retry_delay * (attempt + 1))
                    continue

        raise last_error

    def get_metrics(self) -> Dict[str, Any]:
        """Get connector metrics."""
        uptime = 0.0
        if self._connected_at:
            uptime = (datetime.now() - self._connected_at).total_seconds()

        return {
            "status": self.status.value,
            "requests_total": self.metrics.requests_total,
            "requests_success": self.metrics.requests_success,
            "requests_failed": self.metrics.requests_failed,
            "success_rate": (
                self.metrics.requests_success / self.metrics.requests_total * 100
                if self.metrics.requests_total > 0 else 0
            ),
            "avg_latency_ms": self.metrics.avg_latency_ms,
            "bytes_sent": self.metrics.bytes_sent,
            "bytes_received": self.metrics.bytes_received,
            "uptime_seconds": uptime,
            "last_error": self.metrics.last_error,
            "last_error_time": (
                self.metrics.last_error_time.isoformat()
                if self.metrics.last_error_time else None
            ),
        }


class RateLimitError(Exception):
    """Raised when rate limit is exceeded."""
    pass


class ConnectionError(Exception):
    """Raised when connection fails."""
    pass


class ConnectionPool(Generic[T]):
    """
    Connection pool for managing multiple connections.

    Features:
    - Connection reuse
    - Health checking
    - Auto-scaling
    """

    def __init__(
        self,
        factory: Any,  # Callable that creates connections
        min_size: int = 1,
        max_size: int = 10,
        acquire_timeout: float = 30.0
    ):
        self.factory = factory
        self.min_size = min_size
        self.max_size = max_size
        self.acquire_timeout = acquire_timeout

        self._pool: List[T] = []
        self._in_use: List[T] = []
        self._lock = asyncio.Lock()
        self._available = asyncio.Condition()

    async def initialize(self) -> None:
        """Initialize the pool with minimum connections."""
        for _ in range(self.min_size):
            conn = await self.factory()
            self._pool.append(conn)

    async def acquire(self) -> T:
        """Acquire a connection from the pool."""
        async with self._lock:
            # Try to get from pool
            if self._pool:
                conn = self._pool.pop()
                self._in_use.append(conn)
                return conn

            # Try to create new if under max
            if len(self._in_use) < self.max_size:
                conn = await self.factory()
                self._in_use.append(conn)
                return conn

        # Wait for available connection
        async with self._available:
            await asyncio.wait_for(
                self._available.wait(),
                timeout=self.acquire_timeout
            )

            async with self._lock:
                if self._pool:
                    conn = self._pool.pop()
                    self._in_use.append(conn)
                    return conn

        raise ConnectionError("Could not acquire connection")

    async def release(self, conn: T) -> None:
        """Release a connection back to the pool."""
        async with self._lock:
            if conn in self._in_use:
                self._in_use.remove(conn)
                self._pool.append(conn)

        async with self._available:
            self._available.notify()

    async def close(self) -> None:
        """Close all connections in the pool."""
        async with self._lock:
            for conn in self._pool + self._in_use:
                try:
                    if hasattr(conn, 'close'):
                        await conn.close()
                except Exception:
                    pass

            self._pool.clear()
            self._in_use.clear()

    @property
    def size(self) -> int:
        """Get total pool size."""
        return len(self._pool) + len(self._in_use)

    @property
    def available(self) -> int:
        """Get available connections."""
        return len(self._pool)

    @property
    def in_use(self) -> int:
        """Get connections in use."""
        return len(self._in_use)


class ConnectorRegistry:
    """Registry for managing connectors."""

    def __init__(self):
        self._connectors: Dict[str, Connector] = {}

    def register(self, name: str, connector: Connector) -> None:
        """Register a connector."""
        self._connectors[name] = connector

    def get(self, name: str) -> Optional[Connector]:
        """Get a connector by name."""
        return self._connectors.get(name)

    def list(self) -> List[str]:
        """List all registered connectors."""
        return list(self._connectors.keys())

    async def connect_all(self) -> Dict[str, bool]:
        """Connect all registered connectors."""
        results = {}
        for name, connector in self._connectors.items():
            try:
                results[name] = await connector.connect()
            except Exception:
                results[name] = False
        return results

    async def disconnect_all(self) -> None:
        """Disconnect all registered connectors."""
        for connector in self._connectors.values():
            try:
                await connector.disconnect()
            except Exception:
                pass

    def get_all_metrics(self) -> Dict[str, Dict[str, Any]]:
        """Get metrics for all connectors."""
        return {
            name: connector.get_metrics()
            for name, connector in self._connectors.items()
        }


# Global registry
connector_registry = ConnectorRegistry()
