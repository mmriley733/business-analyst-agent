"""
Connection Pool

High-performance connection pooling for databases and services.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Generic, TypeVar
from datetime import datetime, timedelta
from enum import Enum
from contextlib import asynccontextmanager
import asyncio
import threading
import time


T = TypeVar('T')


class PoolState(Enum):
    """State of the connection pool."""
    STARTING = "starting"
    RUNNING = "running"
    DRAINING = "draining"
    STOPPED = "stopped"


class ConnectionState(Enum):
    """State of a pooled connection."""
    IDLE = "idle"
    IN_USE = "in_use"
    VALIDATING = "validating"
    BROKEN = "broken"
    CLOSED = "closed"


@dataclass
class PoolConfig:
    """Configuration for connection pool."""
    # Size limits
    min_size: int = 5
    max_size: int = 20
    max_overflow: int = 10  # Extra connections beyond max_size

    # Timeouts
    acquire_timeout_seconds: float = 30.0
    connect_timeout_seconds: float = 10.0
    idle_timeout_seconds: float = 300.0
    max_lifetime_seconds: float = 3600.0

    # Validation
    validate_on_borrow: bool = True
    validate_on_return: bool = False
    validation_interval_seconds: float = 60.0

    # Behavior
    fifo: bool = True  # First-in-first-out vs LIFO
    pre_ping: bool = True  # Ping before use
    recycle_on_error: bool = True


@dataclass
class PoolStats:
    """Statistics for connection pool."""
    total_connections: int = 0
    idle_connections: int = 0
    in_use_connections: int = 0
    overflow_connections: int = 0

    # Request stats
    total_requests: int = 0
    successful_acquires: int = 0
    failed_acquires: int = 0
    timeouts: int = 0

    # Connection lifecycle
    connections_created: int = 0
    connections_destroyed: int = 0
    connections_recycled: int = 0

    # Timing
    avg_acquire_time_ms: float = 0.0
    avg_use_time_ms: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_connections": self.total_connections,
            "idle_connections": self.idle_connections,
            "in_use_connections": self.in_use_connections,
            "overflow_connections": self.overflow_connections,
            "total_requests": self.total_requests,
            "successful_acquires": self.successful_acquires,
            "failed_acquires": self.failed_acquires,
            "timeouts": self.timeouts,
            "avg_acquire_time_ms": self.avg_acquire_time_ms,
        }


@dataclass
class PooledConnection(Generic[T]):
    """A connection managed by the pool."""
    id: str
    connection: T
    state: ConnectionState = ConnectionState.IDLE

    # Timestamps
    created_at: datetime = field(default_factory=datetime.now)
    last_used_at: datetime = field(default_factory=datetime.now)
    last_validated_at: Optional[datetime] = None

    # Usage stats
    use_count: int = 0
    error_count: int = 0

    def is_expired(self, max_lifetime: timedelta) -> bool:
        """Check if connection has exceeded max lifetime."""
        return datetime.now() - self.created_at > max_lifetime

    def is_idle_too_long(self, idle_timeout: timedelta) -> bool:
        """Check if connection has been idle too long."""
        return datetime.now() - self.last_used_at > idle_timeout

    def needs_validation(self, validation_interval: timedelta) -> bool:
        """Check if connection needs validation."""
        if self.last_validated_at is None:
            return True
        return datetime.now() - self.last_validated_at > validation_interval


class ConnectionPool(Generic[T]):
    """
    High-performance async connection pool.

    Features:
    - Configurable size limits
    - Connection validation
    - Automatic recycling
    - Overflow handling
    - Statistics tracking
    """

    def __init__(
        self,
        factory: Callable[[], T],
        config: Optional[PoolConfig] = None,
        validator: Optional[Callable[[T], bool]] = None,
        destructor: Optional[Callable[[T], None]] = None
    ):
        self.factory = factory
        self.config = config or PoolConfig()
        self.validator = validator
        self.destructor = destructor

        self._state = PoolState.STOPPED
        self._pool: asyncio.Queue = asyncio.Queue()
        self._connections: Dict[str, PooledConnection[T]] = {}
        self._overflow_count = 0
        self._stats = PoolStats()
        self._lock = asyncio.Lock()
        self._conn_counter = 0

        # For acquire timing
        self._acquire_times: List[float] = []
        self._use_times: List[float] = []

    async def start(self) -> None:
        """Start the pool and create initial connections."""
        self._state = PoolState.STARTING

        # Create minimum connections
        for _ in range(self.config.min_size):
            try:
                conn = await self._create_connection()
                await self._pool.put(conn.id)
            except Exception:
                pass

        self._state = PoolState.RUNNING

        # Start background maintenance
        asyncio.create_task(self._maintenance_loop())

    async def stop(self) -> None:
        """Stop the pool and close all connections."""
        self._state = PoolState.DRAINING

        # Close all connections
        async with self._lock:
            for conn_id, pooled_conn in list(self._connections.items()):
                await self._destroy_connection(pooled_conn)

            self._connections.clear()

        self._state = PoolState.STOPPED

    @asynccontextmanager
    async def acquire(self):
        """Acquire a connection from the pool."""
        start_time = time.time()
        conn = await self._acquire()

        try:
            yield conn.connection
            use_time = (time.time() - start_time) * 1000
            self._use_times.append(use_time)
        except Exception as e:
            conn.error_count += 1
            if self.config.recycle_on_error:
                conn.state = ConnectionState.BROKEN
            raise
        finally:
            await self._release(conn)

    async def _acquire(self) -> PooledConnection[T]:
        """Internal acquire implementation."""
        self._stats.total_requests += 1
        start_time = time.time()

        try:
            conn = await self._try_acquire()
            acquire_time = (time.time() - start_time) * 1000
            self._acquire_times.append(acquire_time)
            self._stats.successful_acquires += 1
            return conn

        except asyncio.TimeoutError:
            self._stats.timeouts += 1
            self._stats.failed_acquires += 1
            raise

        except Exception:
            self._stats.failed_acquires += 1
            raise

    async def _try_acquire(self) -> PooledConnection[T]:
        """Try to acquire a connection."""
        timeout = self.config.acquire_timeout_seconds

        while True:
            # Try to get from pool
            try:
                conn_id = await asyncio.wait_for(
                    self._pool.get(),
                    timeout=0.1
                )

                conn = self._connections.get(conn_id)
                if conn is None:
                    continue

                # Validate if needed
                if self.config.validate_on_borrow:
                    if not await self._validate_connection(conn):
                        await self._destroy_connection(conn)
                        continue

                # Check expiration
                if conn.is_expired(timedelta(seconds=self.config.max_lifetime_seconds)):
                    await self._destroy_connection(conn)
                    continue

                conn.state = ConnectionState.IN_USE
                conn.last_used_at = datetime.now()
                conn.use_count += 1
                self._update_stats()

                return conn

            except asyncio.TimeoutError:
                pass

            # Try to create new connection
            async with self._lock:
                total = len(self._connections)

                if total < self.config.max_size:
                    conn = await self._create_connection()
                    conn.state = ConnectionState.IN_USE
                    return conn

                elif self._overflow_count < self.config.max_overflow:
                    conn = await self._create_connection()
                    conn.state = ConnectionState.IN_USE
                    self._overflow_count += 1
                    return conn

            # Wait for a connection to be released
            try:
                conn_id = await asyncio.wait_for(
                    self._pool.get(),
                    timeout=timeout
                )

                conn = self._connections.get(conn_id)
                if conn:
                    conn.state = ConnectionState.IN_USE
                    conn.last_used_at = datetime.now()
                    conn.use_count += 1
                    self._update_stats()
                    return conn

            except asyncio.TimeoutError:
                raise asyncio.TimeoutError("Timeout acquiring connection from pool")

    async def _release(self, conn: PooledConnection[T]) -> None:
        """Release a connection back to the pool."""
        if conn.state == ConnectionState.BROKEN:
            await self._destroy_connection(conn)
            return

        # Validate on return if configured
        if self.config.validate_on_return:
            if not await self._validate_connection(conn):
                await self._destroy_connection(conn)
                return

        # Check if connection should be recycled
        if conn.is_expired(timedelta(seconds=self.config.max_lifetime_seconds)):
            await self._destroy_connection(conn)
            return

        # Return to pool
        conn.state = ConnectionState.IDLE
        conn.last_used_at = datetime.now()

        # Check for overflow
        async with self._lock:
            if len(self._connections) > self.config.max_size:
                self._overflow_count = max(0, self._overflow_count - 1)
                await self._destroy_connection(conn)
                return

        await self._pool.put(conn.id)
        self._update_stats()

    async def _create_connection(self) -> PooledConnection[T]:
        """Create a new pooled connection."""
        self._conn_counter += 1
        conn_id = f"conn_{self._conn_counter}"

        try:
            if asyncio.iscoroutinefunction(self.factory):
                raw_conn = await asyncio.wait_for(
                    self.factory(),
                    timeout=self.config.connect_timeout_seconds
                )
            else:
                raw_conn = self.factory()

            pooled = PooledConnection(
                id=conn_id,
                connection=raw_conn
            )

            self._connections[conn_id] = pooled
            self._stats.connections_created += 1
            self._update_stats()

            return pooled

        except Exception as e:
            raise ConnectionError(f"Failed to create connection: {e}")

    async def _destroy_connection(self, conn: PooledConnection[T]) -> None:
        """Destroy a pooled connection."""
        conn.state = ConnectionState.CLOSED

        if self.destructor:
            try:
                if asyncio.iscoroutinefunction(self.destructor):
                    await self.destructor(conn.connection)
                else:
                    self.destructor(conn.connection)
            except Exception:
                pass

        self._connections.pop(conn.id, None)
        self._stats.connections_destroyed += 1
        self._update_stats()

    async def _validate_connection(self, conn: PooledConnection[T]) -> bool:
        """Validate a connection."""
        if not self.validator:
            return True

        conn.state = ConnectionState.VALIDATING

        try:
            if asyncio.iscoroutinefunction(self.validator):
                result = await self.validator(conn.connection)
            else:
                result = self.validator(conn.connection)

            conn.last_validated_at = datetime.now()
            return result

        except Exception:
            return False

    async def _maintenance_loop(self) -> None:
        """Background maintenance for connection pool."""
        while self._state == PoolState.RUNNING:
            try:
                await asyncio.sleep(30)  # Every 30 seconds
                await self._perform_maintenance()
            except asyncio.CancelledError:
                break
            except Exception:
                pass

    async def _perform_maintenance(self) -> None:
        """Perform pool maintenance."""
        async with self._lock:
            idle_timeout = timedelta(seconds=self.config.idle_timeout_seconds)
            validation_interval = timedelta(seconds=self.config.validation_interval_seconds)

            # Check each idle connection
            for conn_id, conn in list(self._connections.items()):
                if conn.state != ConnectionState.IDLE:
                    continue

                # Remove idle connections if above min size
                if len(self._connections) > self.config.min_size:
                    if conn.is_idle_too_long(idle_timeout):
                        await self._destroy_connection(conn)
                        continue

                # Validate connections periodically
                if conn.needs_validation(validation_interval):
                    if not await self._validate_connection(conn):
                        await self._destroy_connection(conn)

            # Ensure minimum connections
            while len(self._connections) < self.config.min_size:
                try:
                    conn = await self._create_connection()
                    await self._pool.put(conn.id)
                except Exception:
                    break

    def _update_stats(self) -> None:
        """Update pool statistics."""
        self._stats.total_connections = len(self._connections)
        self._stats.idle_connections = sum(
            1 for c in self._connections.values()
            if c.state == ConnectionState.IDLE
        )
        self._stats.in_use_connections = sum(
            1 for c in self._connections.values()
            if c.state == ConnectionState.IN_USE
        )
        self._stats.overflow_connections = self._overflow_count

        # Calculate averages
        if self._acquire_times:
            self._stats.avg_acquire_time_ms = sum(self._acquire_times[-100:]) / len(self._acquire_times[-100:])

        if self._use_times:
            self._stats.avg_use_time_ms = sum(self._use_times[-100:]) / len(self._use_times[-100:])

    def get_stats(self) -> PoolStats:
        """Get pool statistics."""
        self._update_stats()
        return self._stats


class ConnectionManager:
    """
    Manages multiple connection pools.

    Provides a unified interface for managing pools to different
    databases and services.
    """

    def __init__(self):
        self._pools: Dict[str, ConnectionPool] = {}
        self._configs: Dict[str, PoolConfig] = {}

    async def create_pool(
        self,
        name: str,
        factory: Callable,
        config: Optional[PoolConfig] = None,
        validator: Optional[Callable] = None,
        destructor: Optional[Callable] = None
    ) -> ConnectionPool:
        """Create and register a connection pool."""
        if name in self._pools:
            raise ValueError(f"Pool already exists: {name}")

        pool = ConnectionPool(
            factory=factory,
            config=config,
            validator=validator,
            destructor=destructor
        )

        await pool.start()
        self._pools[name] = pool
        self._configs[name] = config or PoolConfig()

        return pool

    def get_pool(self, name: str) -> Optional[ConnectionPool]:
        """Get a connection pool by name."""
        return self._pools.get(name)

    @asynccontextmanager
    async def connection(self, pool_name: str):
        """Get a connection from a named pool."""
        pool = self._pools.get(pool_name)
        if not pool:
            raise ValueError(f"Pool not found: {pool_name}")

        async with pool.acquire() as conn:
            yield conn

    async def close_pool(self, name: str) -> None:
        """Close and remove a pool."""
        pool = self._pools.pop(name, None)
        if pool:
            await pool.stop()
            self._configs.pop(name, None)

    async def close_all(self) -> None:
        """Close all pools."""
        for name in list(self._pools.keys()):
            await self.close_pool(name)

    def get_all_stats(self) -> Dict[str, Dict]:
        """Get stats for all pools."""
        return {
            name: pool.get_stats().to_dict()
            for name, pool in self._pools.items()
        }

    def list_pools(self) -> List[str]:
        """List all registered pools."""
        return list(self._pools.keys())


# Global connection manager
connection_manager = ConnectionManager()
