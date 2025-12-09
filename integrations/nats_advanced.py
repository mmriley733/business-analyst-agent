"""
NATS Advanced Patterns

Request-reply workflows, dead letter queues, message deduplication,
stream mirroring, KV store, and object store.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Awaitable, Set
from enum import Enum
from datetime import datetime, timedelta
import asyncio
import hashlib
import json
import uuid


class DeliveryPolicy(Enum):
    """Stream delivery policy."""
    ALL = "all"
    LAST = "last"
    NEW = "new"
    BY_START_SEQUENCE = "by_start_sequence"
    BY_START_TIME = "by_start_time"
    LAST_PER_SUBJECT = "last_per_subject"


class AckPolicy(Enum):
    """Consumer acknowledgment policy."""
    NONE = "none"
    ALL = "all"
    EXPLICIT = "explicit"


class ReplayPolicy(Enum):
    """Message replay policy."""
    INSTANT = "instant"
    ORIGINAL = "original"


class RetentionPolicy(Enum):
    """Stream retention policy."""
    LIMITS = "limits"
    INTEREST = "interest"
    WORKQUEUE = "workqueue"


class StorageType(Enum):
    """Stream storage type."""
    FILE = "file"
    MEMORY = "memory"


@dataclass
class StreamConfig:
    """JetStream stream configuration."""
    name: str
    subjects: List[str]
    retention: RetentionPolicy = RetentionPolicy.LIMITS
    storage: StorageType = StorageType.FILE
    max_consumers: int = -1
    max_msgs: int = -1
    max_bytes: int = -1
    max_age: Optional[timedelta] = None
    max_msg_size: int = -1
    discard: str = "old"
    duplicate_window: timedelta = field(default_factory=lambda: timedelta(minutes=2))
    replicas: int = 1
    no_ack: bool = False
    allow_rollup: bool = False
    deny_delete: bool = False
    deny_purge: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert to API format."""
        config = {
            "name": self.name,
            "subjects": self.subjects,
            "retention": self.retention.value,
            "storage": self.storage.value,
            "max_consumers": self.max_consumers,
            "max_msgs": self.max_msgs,
            "max_bytes": self.max_bytes,
            "max_msg_size": self.max_msg_size,
            "discard": self.discard,
            "num_replicas": self.replicas,
            "no_ack": self.no_ack,
            "allow_rollup_hdrs": self.allow_rollup,
            "deny_delete": self.deny_delete,
            "deny_purge": self.deny_purge
        }
        if self.max_age:
            config["max_age"] = int(self.max_age.total_seconds() * 1e9)
        if self.duplicate_window:
            config["duplicate_window"] = int(self.duplicate_window.total_seconds() * 1e9)
        return config


@dataclass
class ConsumerConfig:
    """JetStream consumer configuration."""
    name: str
    durable_name: Optional[str] = None
    deliver_subject: Optional[str] = None
    deliver_policy: DeliveryPolicy = DeliveryPolicy.ALL
    ack_policy: AckPolicy = AckPolicy.EXPLICIT
    ack_wait: timedelta = field(default_factory=lambda: timedelta(seconds=30))
    max_deliver: int = -1
    filter_subject: Optional[str] = None
    replay_policy: ReplayPolicy = ReplayPolicy.INSTANT
    max_waiting: int = 512
    max_ack_pending: int = 1024
    flow_control: bool = False
    idle_heartbeat: Optional[timedelta] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to API format."""
        config = {
            "name": self.name,
            "deliver_policy": self.deliver_policy.value,
            "ack_policy": self.ack_policy.value,
            "ack_wait": int(self.ack_wait.total_seconds() * 1e9),
            "max_deliver": self.max_deliver,
            "replay_policy": self.replay_policy.value,
            "max_waiting": self.max_waiting,
            "max_ack_pending": self.max_ack_pending,
            "flow_control": self.flow_control
        }
        if self.durable_name:
            config["durable_name"] = self.durable_name
        if self.deliver_subject:
            config["deliver_subject"] = self.deliver_subject
        if self.filter_subject:
            config["filter_subject"] = self.filter_subject
        if self.idle_heartbeat:
            config["idle_heartbeat"] = int(self.idle_heartbeat.total_seconds() * 1e9)
        return config


@dataclass
class Message:
    """NATS message."""
    subject: str
    data: bytes
    headers: Dict[str, str] = field(default_factory=dict)
    reply: Optional[str] = None
    sequence: Optional[int] = None
    timestamp: datetime = field(default_factory=datetime.now)
    stream: Optional[str] = None

    @property
    def data_str(self) -> str:
        """Get data as string."""
        return self.data.decode('utf-8')

    @property
    def data_json(self) -> Any:
        """Get data as JSON."""
        return json.loads(self.data)

    def get_msg_id(self) -> Optional[str]:
        """Get message ID from headers."""
        return self.headers.get("Nats-Msg-Id")


class NATSAdvancedClient:
    """
    Advanced NATS client with JetStream support.

    Provides comprehensive NATS integration including streams,
    consumers, request-reply, and advanced patterns.
    """

    def __init__(
        self,
        servers: List[str],
        name: Optional[str] = None,
        user: Optional[str] = None,
        password: Optional[str] = None,
        token: Optional[str] = None
    ):
        self.servers = servers
        self.name = name or f"client-{uuid.uuid4().hex[:8]}"
        self.user = user
        self.password = password
        self.token = token
        self._nc = None
        self._js = None
        self._subscriptions: Dict[str, Any] = {}

    async def connect(self) -> None:
        """Connect to NATS servers."""
        # In real implementation, use nats-py
        pass

    async def close(self) -> None:
        """Close connection."""
        if self._nc:
            await self._nc.close()

    async def publish(
        self,
        subject: str,
        data: bytes,
        headers: Optional[Dict[str, str]] = None,
        reply: Optional[str] = None
    ) -> None:
        """Publish message."""
        msg = Message(subject=subject, data=data, headers=headers or {}, reply=reply)
        # In real implementation, use nats-py
        pass

    async def subscribe(
        self,
        subject: str,
        callback: Callable[[Message], Awaitable[None]],
        queue: Optional[str] = None
    ) -> str:
        """Subscribe to subject."""
        sub_id = f"sub-{uuid.uuid4().hex[:8]}"
        self._subscriptions[sub_id] = {
            "subject": subject,
            "callback": callback,
            "queue": queue
        }
        return sub_id

    async def unsubscribe(self, sub_id: str) -> None:
        """Unsubscribe."""
        if sub_id in self._subscriptions:
            del self._subscriptions[sub_id]

    # JetStream Operations
    async def create_stream(self, config: StreamConfig) -> Dict[str, Any]:
        """Create JetStream stream."""
        # In real implementation, use nats-py JetStream
        return {"stream": config.name, "created": True}

    async def delete_stream(self, stream_name: str) -> None:
        """Delete stream."""
        pass

    async def get_stream_info(self, stream_name: str) -> Dict[str, Any]:
        """Get stream information."""
        return {
            "name": stream_name,
            "messages": 0,
            "bytes": 0,
            "consumer_count": 0
        }

    async def create_consumer(
        self,
        stream_name: str,
        config: ConsumerConfig
    ) -> Dict[str, Any]:
        """Create consumer on stream."""
        return {"consumer": config.name, "stream": stream_name}

    async def delete_consumer(
        self,
        stream_name: str,
        consumer_name: str
    ) -> None:
        """Delete consumer."""
        pass

    async def js_publish(
        self,
        subject: str,
        data: bytes,
        headers: Optional[Dict[str, str]] = None,
        msg_id: Optional[str] = None,
        expect_stream: Optional[str] = None,
        expect_last_seq: Optional[int] = None
    ) -> Dict[str, Any]:
        """Publish to JetStream with acknowledgment."""
        hdrs = headers or {}
        if msg_id:
            hdrs["Nats-Msg-Id"] = msg_id
        if expect_stream:
            hdrs["Nats-Expected-Stream"] = expect_stream
        if expect_last_seq is not None:
            hdrs["Nats-Expected-Last-Sequence"] = str(expect_last_seq)

        # In real implementation, use nats-py JetStream
        return {
            "stream": expect_stream or "unknown",
            "sequence": 1,
            "duplicate": False
        }


class RequestReplyHandler:
    """
    Request-reply pattern implementation.

    Provides synchronous request-reply messaging with
    timeout handling and scatter-gather patterns.
    """

    def __init__(self, client: NATSAdvancedClient):
        self.client = client
        self._pending_requests: Dict[str, asyncio.Future] = {}

    async def request(
        self,
        subject: str,
        data: bytes,
        timeout: float = 5.0,
        headers: Optional[Dict[str, str]] = None
    ) -> Message:
        """Send request and wait for reply."""
        inbox = f"_INBOX.{uuid.uuid4().hex}"
        future: asyncio.Future = asyncio.Future()
        self._pending_requests[inbox] = future

        async def handle_reply(msg: Message) -> None:
            if inbox in self._pending_requests:
                self._pending_requests[inbox].set_result(msg)

        sub_id = await self.client.subscribe(inbox, handle_reply)

        try:
            await self.client.publish(subject, data, headers=headers, reply=inbox)
            return await asyncio.wait_for(future, timeout=timeout)
        finally:
            await self.client.unsubscribe(sub_id)
            self._pending_requests.pop(inbox, None)

    async def scatter_gather(
        self,
        subject: str,
        data: bytes,
        timeout: float = 5.0,
        max_responses: int = 10,
        headers: Optional[Dict[str, str]] = None
    ) -> List[Message]:
        """Send request to multiple responders and gather responses."""
        inbox = f"_INBOX.{uuid.uuid4().hex}"
        responses: List[Message] = []
        done_event = asyncio.Event()

        async def handle_reply(msg: Message) -> None:
            responses.append(msg)
            if len(responses) >= max_responses:
                done_event.set()

        sub_id = await self.client.subscribe(inbox, handle_reply)

        try:
            await self.client.publish(subject, data, headers=headers, reply=inbox)
            try:
                await asyncio.wait_for(done_event.wait(), timeout=timeout)
            except asyncio.TimeoutError:
                pass  # Return whatever we got
            return responses
        finally:
            await self.client.unsubscribe(sub_id)

    async def respond(
        self,
        original_msg: Message,
        data: bytes,
        headers: Optional[Dict[str, str]] = None
    ) -> None:
        """Send response to a request."""
        if original_msg.reply:
            await self.client.publish(original_msg.reply, data, headers=headers)

    def create_service(
        self,
        subject: str,
        handler: Callable[[Message], Awaitable[bytes]],
        queue_group: Optional[str] = None
    ) -> 'RequestReplyService':
        """Create a request-reply service."""
        return RequestReplyService(self, subject, handler, queue_group)


class RequestReplyService:
    """Request-reply service wrapper."""

    def __init__(
        self,
        handler: RequestReplyHandler,
        subject: str,
        callback: Callable[[Message], Awaitable[bytes]],
        queue_group: Optional[str] = None
    ):
        self.handler = handler
        self.subject = subject
        self.callback = callback
        self.queue_group = queue_group
        self._sub_id: Optional[str] = None
        self._running = False

    async def start(self) -> None:
        """Start the service."""
        async def process_request(msg: Message) -> None:
            try:
                response = await self.callback(msg)
                await self.handler.respond(msg, response)
            except Exception as e:
                error_response = json.dumps({"error": str(e)}).encode()
                await self.handler.respond(msg, error_response, headers={"error": "true"})

        self._sub_id = await self.handler.client.subscribe(
            self.subject,
            process_request,
            queue=self.queue_group
        )
        self._running = True

    async def stop(self) -> None:
        """Stop the service."""
        if self._sub_id:
            await self.handler.client.unsubscribe(self._sub_id)
        self._running = False


class DeadLetterQueue:
    """
    Dead letter queue implementation.

    Handles failed message processing with retry logic
    and permanent failure storage.
    """

    def __init__(
        self,
        client: NATSAdvancedClient,
        dlq_stream: str = "DLQ",
        max_retries: int = 3,
        retry_delay: timedelta = timedelta(seconds=30)
    ):
        self.client = client
        self.dlq_stream = dlq_stream
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self._retry_counts: Dict[str, int] = {}

    async def setup(self) -> None:
        """Set up DLQ stream."""
        config = StreamConfig(
            name=self.dlq_stream,
            subjects=[f"{self.dlq_stream}.*"],
            retention=RetentionPolicy.LIMITS,
            max_age=timedelta(days=30)
        )
        await self.client.create_stream(config)

    async def handle_failed_message(
        self,
        original_subject: str,
        msg: Message,
        error: str
    ) -> bool:
        """
        Handle a failed message.

        Returns True if message should be retried, False if sent to DLQ.
        """
        msg_id = msg.get_msg_id() or hashlib.md5(msg.data).hexdigest()
        retry_count = self._retry_counts.get(msg_id, 0)

        if retry_count < self.max_retries:
            self._retry_counts[msg_id] = retry_count + 1
            # Schedule retry
            await asyncio.sleep(self.retry_delay.total_seconds())
            return True

        # Send to DLQ
        await self.send_to_dlq(original_subject, msg, error, retry_count)
        self._retry_counts.pop(msg_id, None)
        return False

    async def send_to_dlq(
        self,
        original_subject: str,
        msg: Message,
        error: str,
        retry_count: int
    ) -> None:
        """Send message to dead letter queue."""
        dlq_subject = f"{self.dlq_stream}.{original_subject.replace('.', '_')}"

        headers = {
            **msg.headers,
            "X-Original-Subject": original_subject,
            "X-Error": error,
            "X-Retry-Count": str(retry_count),
            "X-Failed-At": datetime.now().isoformat()
        }

        await self.client.js_publish(dlq_subject, msg.data, headers=headers)

    async def get_dlq_messages(
        self,
        original_subject: Optional[str] = None,
        limit: int = 100
    ) -> List[Message]:
        """Retrieve messages from DLQ."""
        # In real implementation, create consumer and fetch messages
        return []

    async def replay_dlq_message(
        self,
        msg: Message
    ) -> None:
        """Replay a message from DLQ to original subject."""
        original_subject = msg.headers.get("X-Original-Subject")
        if original_subject:
            # Remove DLQ headers
            headers = {k: v for k, v in msg.headers.items() if not k.startswith("X-")}
            await self.client.js_publish(original_subject, msg.data, headers=headers)

    async def purge_dlq(
        self,
        older_than: Optional[timedelta] = None
    ) -> int:
        """Purge messages from DLQ."""
        # In real implementation, use stream purge
        return 0


class MessageDeduplicator:
    """
    Message deduplication.

    Prevents duplicate message processing using
    message IDs and sliding window tracking.
    """

    def __init__(
        self,
        client: NATSAdvancedClient,
        window: timedelta = timedelta(minutes=5),
        use_stream_dedup: bool = True
    ):
        self.client = client
        self.window = window
        self.use_stream_dedup = use_stream_dedup
        self._seen_ids: Dict[str, datetime] = {}
        self._cleanup_task: Optional[asyncio.Task] = None

    async def start(self) -> None:
        """Start deduplicator."""
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())

    async def stop(self) -> None:
        """Stop deduplicator."""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass

    async def _cleanup_loop(self) -> None:
        """Periodically clean up expired entries."""
        while True:
            await asyncio.sleep(60)
            cutoff = datetime.now() - self.window
            expired = [k for k, v in self._seen_ids.items() if v < cutoff]
            for k in expired:
                del self._seen_ids[k]

    def generate_msg_id(self, subject: str, data: bytes) -> str:
        """Generate unique message ID."""
        content = f"{subject}:{data.hex()}:{datetime.now().timestamp()}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    async def is_duplicate(self, msg_id: str) -> bool:
        """Check if message is a duplicate."""
        if msg_id in self._seen_ids:
            return True
        self._seen_ids[msg_id] = datetime.now()
        return False

    async def publish_with_dedup(
        self,
        subject: str,
        data: bytes,
        msg_id: Optional[str] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """Publish with deduplication."""
        if msg_id is None:
            msg_id = self.generate_msg_id(subject, data)

        if self.use_stream_dedup:
            # Let JetStream handle deduplication
            result = await self.client.js_publish(
                subject,
                data,
                headers=headers,
                msg_id=msg_id
            )
            return result

        # Application-level deduplication
        if await self.is_duplicate(msg_id):
            return {"duplicate": True, "msg_id": msg_id}

        await self.client.publish(
            subject,
            data,
            headers={**(headers or {}), "Nats-Msg-Id": msg_id}
        )
        return {"duplicate": False, "msg_id": msg_id}

    def deduplicated_handler(
        self,
        handler: Callable[[Message], Awaitable[None]]
    ) -> Callable[[Message], Awaitable[None]]:
        """Wrap handler with deduplication logic."""
        async def wrapper(msg: Message) -> None:
            msg_id = msg.get_msg_id()
            if msg_id is None:
                msg_id = hashlib.md5(msg.data).hexdigest()

            if await self.is_duplicate(msg_id):
                return  # Skip duplicate

            await handler(msg)

        return wrapper


class StreamMirror:
    """
    Stream mirroring for cross-cluster replication.

    Provides stream mirroring and sourcing capabilities
    for disaster recovery and geo-distribution.
    """

    def __init__(self, client: NATSAdvancedClient):
        self.client = client
        self._mirrors: Dict[str, Dict[str, Any]] = {}

    async def create_mirror(
        self,
        name: str,
        source_stream: str,
        source_domain: Optional[str] = None,
        filter_subject: Optional[str] = None,
        start_seq: Optional[int] = None
    ) -> Dict[str, Any]:
        """Create a mirror stream."""
        mirror_config = {
            "name": source_stream
        }
        if source_domain:
            mirror_config["domain"] = source_domain
        if filter_subject:
            mirror_config["filter_subject"] = filter_subject
        if start_seq:
            mirror_config["opt_start_seq"] = start_seq

        config = StreamConfig(
            name=name,
            subjects=[],  # Mirrors don't have their own subjects
            retention=RetentionPolicy.LIMITS
        )
        config_dict = config.to_dict()
        config_dict["mirror"] = mirror_config

        result = await self.client.create_stream(config)
        self._mirrors[name] = {
            "source": source_stream,
            "domain": source_domain,
            "created_at": datetime.now().isoformat()
        }
        return result

    async def create_source_aggregate(
        self,
        name: str,
        sources: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Create stream that aggregates from multiple sources.

        sources: List of {"name": "stream", "filter_subject": "optional"}
        """
        config = StreamConfig(
            name=name,
            subjects=[],
            retention=RetentionPolicy.LIMITS
        )
        config_dict = config.to_dict()
        config_dict["sources"] = [
            {
                "name": s["name"],
                "filter_subject": s.get("filter_subject")
            }
            for s in sources
        ]

        return await self.client.create_stream(config)

    async def get_mirror_status(self, name: str) -> Dict[str, Any]:
        """Get mirror synchronization status."""
        info = await self.client.get_stream_info(name)

        return {
            "name": name,
            "source": self._mirrors.get(name, {}).get("source"),
            "messages": info.get("messages", 0),
            "lag": info.get("mirror", {}).get("lag", 0),
            "active": info.get("mirror", {}).get("active", False),
            "last_seen": info.get("mirror", {}).get("last_activity")
        }

    async def pause_mirror(self, name: str) -> None:
        """Pause mirror synchronization."""
        # In real implementation, update stream config
        pass

    async def resume_mirror(self, name: str) -> None:
        """Resume mirror synchronization."""
        pass


class NATSKeyValue:
    """
    NATS JetStream Key-Value store.

    Provides distributed key-value storage with
    versioning and watch capabilities.
    """

    def __init__(
        self,
        client: NATSAdvancedClient,
        bucket: str,
        ttl: Optional[timedelta] = None,
        max_value_size: int = 1024 * 1024,  # 1MB default
        history: int = 1,
        replicas: int = 1
    ):
        self.client = client
        self.bucket = bucket
        self.ttl = ttl
        self.max_value_size = max_value_size
        self.history = history
        self.replicas = replicas
        self._kv = None

    async def create(self) -> None:
        """Create KV bucket."""
        config = StreamConfig(
            name=f"KV_{self.bucket}",
            subjects=[f"$KV.{self.bucket}.>"],
            retention=RetentionPolicy.LIMITS,
            max_msgs=-1,
            max_bytes=-1,
            max_msg_size=self.max_value_size,
            replicas=self.replicas,
            allow_rollup=True,
            deny_delete=False,
            deny_purge=False
        )
        if self.ttl:
            config.max_age = self.ttl

        await self.client.create_stream(config)

    async def get(self, key: str) -> Optional[bytes]:
        """Get value by key."""
        # In real implementation, use KV API
        return None

    async def put(
        self,
        key: str,
        value: bytes,
        revision: Optional[int] = None
    ) -> int:
        """Put value, optionally with expected revision for CAS."""
        subject = f"$KV.{self.bucket}.{key}"
        headers = {}

        if revision is not None:
            headers["Nats-Expected-Last-Subject-Sequence"] = str(revision)

        result = await self.client.js_publish(subject, value, headers=headers)
        return result.get("sequence", 0)

    async def create_key(self, key: str, value: bytes) -> int:
        """Create key only if it doesn't exist."""
        return await self.put(key, value, revision=0)

    async def update(
        self,
        key: str,
        value: bytes,
        revision: int
    ) -> int:
        """Update key only if revision matches (CAS)."""
        return await self.put(key, value, revision=revision)

    async def delete(self, key: str) -> None:
        """Delete key (mark as deleted)."""
        subject = f"$KV.{self.bucket}.{key}"
        await self.client.js_publish(
            subject,
            b"",
            headers={"KV-Operation": "DEL"}
        )

    async def purge(self, key: str) -> None:
        """Purge all revisions of key."""
        subject = f"$KV.{self.bucket}.{key}"
        await self.client.js_publish(
            subject,
            b"",
            headers={"KV-Operation": "PURGE", "Nats-Rollup": "sub"}
        )

    async def keys(self, filter_pattern: Optional[str] = None) -> List[str]:
        """List all keys in bucket."""
        # In real implementation, iterate stream
        return []

    async def watch(
        self,
        key_pattern: str,
        callback: Callable[[str, Optional[bytes], int], Awaitable[None]],
        include_history: bool = False
    ) -> str:
        """Watch for changes to keys matching pattern."""
        subject = f"$KV.{self.bucket}.{key_pattern}"

        async def handle_update(msg: Message) -> None:
            key = msg.subject.split(".")[-1]
            value = msg.data if msg.headers.get("KV-Operation") != "DEL" else None
            revision = msg.sequence or 0
            await callback(key, value, revision)

        return await self.client.subscribe(subject, handle_update)


class NATSObjectStore:
    """
    NATS JetStream Object Store.

    Provides distributed object storage for large files
    with chunking and metadata support.
    """

    def __init__(
        self,
        client: NATSAdvancedClient,
        bucket: str,
        chunk_size: int = 128 * 1024,  # 128KB chunks
        replicas: int = 1
    ):
        self.client = client
        self.bucket = bucket
        self.chunk_size = chunk_size
        self.replicas = replicas

    async def create(self) -> None:
        """Create object store bucket."""
        # Create chunk stream
        chunk_config = StreamConfig(
            name=f"OBJ_{self.bucket}",
            subjects=[f"$O.{self.bucket}.C.>"],
            retention=RetentionPolicy.LIMITS,
            replicas=self.replicas,
            allow_rollup=True
        )
        await self.client.create_stream(chunk_config)

        # Create meta stream
        meta_config = StreamConfig(
            name=f"OBJ_{self.bucket}_META",
            subjects=[f"$O.{self.bucket}.M.>"],
            retention=RetentionPolicy.LIMITS,
            replicas=self.replicas,
            allow_rollup=True
        )
        await self.client.create_stream(meta_config)

    async def put(
        self,
        name: str,
        data: bytes,
        description: Optional[str] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """Put object into store."""
        obj_id = uuid.uuid4().hex
        chunks = [data[i:i + self.chunk_size] for i in range(0, len(data), self.chunk_size)]

        # Store chunks
        for i, chunk in enumerate(chunks):
            chunk_subject = f"$O.{self.bucket}.C.{obj_id}.{i}"
            await self.client.js_publish(chunk_subject, chunk)

        # Store metadata
        meta = {
            "name": name,
            "bucket": self.bucket,
            "nuid": obj_id,
            "size": len(data),
            "chunks": len(chunks),
            "digest": hashlib.sha256(data).hexdigest(),
            "mtime": datetime.now().isoformat(),
            "description": description,
            "headers": headers or {}
        }
        meta_subject = f"$O.{self.bucket}.M.{name}"
        await self.client.js_publish(meta_subject, json.dumps(meta).encode())

        return meta

    async def get(self, name: str) -> Optional[bytes]:
        """Get object from store."""
        # Get metadata
        meta = await self.get_info(name)
        if not meta:
            return None

        obj_id = meta.get("nuid")
        num_chunks = meta.get("chunks", 0)

        # Fetch and reassemble chunks
        data = b""
        for i in range(num_chunks):
            # In real implementation, fetch from stream
            pass

        return data if data else None

    async def get_info(self, name: str) -> Optional[Dict[str, Any]]:
        """Get object metadata."""
        # In real implementation, fetch from meta stream
        return None

    async def delete(self, name: str) -> None:
        """Delete object."""
        meta = await self.get_info(name)
        if meta:
            obj_id = meta.get("nuid")
            # Delete chunks and metadata
            # In real implementation, purge from streams

    async def list(self) -> List[Dict[str, Any]]:
        """List all objects in bucket."""
        # In real implementation, iterate meta stream
        return []

    async def watch(
        self,
        callback: Callable[[Dict[str, Any]], Awaitable[None]]
    ) -> str:
        """Watch for object changes."""
        subject = f"$O.{self.bucket}.M.>"

        async def handle_update(msg: Message) -> None:
            meta = json.loads(msg.data)
            await callback(meta)

        return await self.client.subscribe(subject, handle_update)
