#!/usr/bin/env python3
"""
NATS Agent Communication System - "Mercury"

Mercury is the swift messenger who enables seamless communication between all agents.
Enables agent-to-agent coordination via NATS JetStream with turn-based messaging.
Supports work queues, ACKs, and message replay for debugging coordination issues.

Personality: Fast, reliable, connects everyone, never drops a message.

Architecture:
    ┌─────────┐                              ┌──────────┐
    │  Agent  │◀────── NATS JetStream ──────▶│  Agent   │
    │    A    │       (work queues, ACKs)    │    B     │
    └────┬────┘                              └────┬─────┘
         │                                        │
         └──────────── Matrix Chat ───────────────┘
                    (human oversight)

Turn System:
    - Agents check messages every 30 minutes (configurable)
    - Leave a message, sleep for a cycle
    - Other agent sees message on their turn
    - Enables async coordination without real-time sync

Usage:
    python3 nats_agent_communication.py --demo
    python3 nats_agent_communication.py --status
    python3 nats_agent_communication.py --send <agent> <message>
    python3 nats_agent_communication.py --receive <agent>
    python3 nats_agent_communication.py --replay <stream>
    python3 nats_agent_communication.py --start-coordinator
"""

AGENT_NAME = "Mercury"
AGENT_ROLE = "Communications Coordinator"

import json
import subprocess
import sys
import os
import time
import hashlib
from datetime import datetime, timedelta
from dataclasses import dataclass, field, asdict
from typing import Optional, List, Dict, Any, Callable
from enum import Enum
from pathlib import Path
import threading
import signal


# =============================================================================
# ENUMS AND CONSTANTS
# =============================================================================

class MessageType(Enum):
    """Types of inter-agent messages."""
    WORK_REQUEST = "work_request"
    WORK_RESPONSE = "work_response"
    STATUS_UPDATE = "status_update"
    BLOCKER = "blocker"
    HELP_REQUEST = "help_request"
    API_DESIGN = "api_design"
    HANDOFF = "handoff"
    ACK = "ack"
    HEARTBEAT = "heartbeat"
    COORDINATION = "coordination"


class AgentRole(Enum):
    """Known agent roles in the system."""
    BACKEND = "backend"
    FRONTEND = "frontend"
    BUSINESS_ANALYST = "business_analyst"
    PROJECT_MANAGER = "project_manager"
    GIT_EXPERT = "git_expert"
    SECURITY = "security"
    INFRASTRUCTURE = "infrastructure"
    COORDINATOR = "coordinator"


class MessagePriority(Enum):
    """Message priority levels."""
    LOW = 0
    NORMAL = 1
    HIGH = 2
    URGENT = 3


# Stream configuration
STREAMS = {
    "INTEGRATION": {
        "subjects": ["agent.>"],
        "retention": "limits",
        "max_msgs": 10000,
        "max_age": "168h",  # 7 days
        "description": "Main integration stream for agent coordination"
    },
    "WORK_QUEUE": {
        "subjects": ["work.>"],
        "retention": "workqueue",
        "max_msgs": 1000,
        "description": "Work queue with exactly-once delivery"
    },
    "EVENTS": {
        "subjects": ["event.>"],
        "retention": "limits",
        "max_msgs": 5000,
        "max_age": "72h",
        "description": "System events and notifications"
    }
}

# Default turn interval (30 minutes)
DEFAULT_TURN_INTERVAL_SECONDS = 1800


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class AgentMessage:
    """A message between agents."""
    id: str
    sender: str
    recipient: str
    message_type: str
    subject: str
    body: str
    priority: int = MessagePriority.NORMAL.value
    timestamp: str = field(default_factory=lambda: datetime.now().astimezone().isoformat())
    correlation_id: Optional[str] = None
    reply_to: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    requires_ack: bool = False
    ttl_seconds: Optional[int] = None

    def to_json(self) -> str:
        """Serialize message to JSON."""
        return json.dumps(asdict(self), indent=2)

    @classmethod
    def from_json(cls, json_str: str) -> "AgentMessage":
        """Deserialize message from JSON."""
        data = json.loads(json_str)
        return cls(**data)

    def generate_id(self) -> str:
        """Generate unique message ID."""
        content = f"{self.sender}:{self.recipient}:{self.timestamp}:{self.subject}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]


@dataclass
class AgentState:
    """Current state of an agent."""
    agent_id: str
    role: str
    status: str = "idle"
    last_heartbeat: Optional[str] = None
    current_task: Optional[str] = None
    pending_messages: int = 0
    last_turn: Optional[str] = None
    next_turn: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TurnResult:
    """Result of processing a turn."""
    agent_id: str
    turn_start: str
    turn_end: str
    messages_received: int
    messages_sent: int
    actions_taken: List[str]
    errors: List[str]


# =============================================================================
# NATS CLI WRAPPER
# =============================================================================

class NATSClient:
    """
    Wrapper around NATS CLI for agent communication.
    Uses subprocess to execute nats commands.
    """

    def __init__(self, server: str = "localhost:4222", context: Optional[str] = None):
        self.server = server
        self.context = context
        self._verify_nats_cli()

    def _verify_nats_cli(self) -> bool:
        """Verify NATS CLI is available."""
        try:
            result = subprocess.run(
                ["nats", "--version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            return result.returncode == 0
        except (subprocess.SubprocessError, FileNotFoundError):
            return False

    def _build_command(self, *args) -> List[str]:
        """Build NATS CLI command with common options."""
        cmd = ["nats"]
        if self.context:
            cmd.extend(["--context", self.context])
        else:
            cmd.extend(["--server", self.server])
        cmd.extend(args)
        return cmd

    def _run(self, *args, timeout: int = 30) -> subprocess.CompletedProcess:
        """Execute NATS CLI command."""
        cmd = self._build_command(*args)
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout
        )

    # -------------------------------------------------------------------------
    # Stream Operations
    # -------------------------------------------------------------------------

    def create_stream(self, name: str, config: Dict[str, Any]) -> bool:
        """Create a JetStream stream."""
        subjects = ",".join(config.get("subjects", []))
        cmd = [
            "stream", "add", name,
            "--subjects", subjects,
            "--retention", config.get("retention", "limits"),
            "--max-msgs", str(config.get("max_msgs", 10000)),
            "--max-age", config.get("max_age", "168h"),
            "--storage", "file",
            "--replicas", "1",
            "--discard", "old",
            "--dupe-window", "2m",
            "--no-deny-delete",
            "--no-deny-purge",
            "-f"  # Force creation without prompts
        ]

        result = self._run(*cmd)
        return result.returncode == 0

    def stream_exists(self, name: str) -> bool:
        """Check if a stream exists."""
        result = self._run("stream", "info", name)
        return result.returncode == 0

    def stream_info(self, name: str) -> Optional[Dict[str, Any]]:
        """Get stream information."""
        result = self._run("stream", "info", name, "-j")
        if result.returncode == 0:
            try:
                return json.loads(result.stdout)
            except json.JSONDecodeError:
                return None
        return None

    def stream_view(self, name: str, count: int = 100) -> List[Dict[str, Any]]:
        """View messages in a stream."""
        result = self._run("stream", "view", name, "--last", str(count), "-j")
        messages = []
        if result.returncode == 0:
            for line in result.stdout.strip().split("\n"):
                if line:
                    try:
                        messages.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
        return messages

    def purge_stream(self, name: str) -> bool:
        """Purge all messages from a stream."""
        result = self._run("stream", "purge", name, "-f")
        return result.returncode == 0

    def delete_stream(self, name: str) -> bool:
        """Delete a stream."""
        result = self._run("stream", "rm", name, "-f")
        return result.returncode == 0

    # -------------------------------------------------------------------------
    # Consumer Operations
    # -------------------------------------------------------------------------

    def create_consumer(self, stream: str, consumer: str,
                        filter_subject: Optional[str] = None,
                        durable: bool = True) -> bool:
        """Create a JetStream consumer."""
        cmd = [
            "consumer", "add", stream, consumer,
            "--ack", "explicit",
            "--deliver", "all",
            "--replay", "instant",
            "--wait", "30s",
            "-f"
        ]

        if filter_subject:
            cmd.extend(["--filter", filter_subject])

        if durable:
            cmd.append("--durable")

        result = self._run(*cmd)
        return result.returncode == 0

    def consumer_next(self, stream: str, consumer: str,
                      count: int = 1, timeout: int = 5) -> List[Dict[str, Any]]:
        """Get next message(s) from a consumer."""
        result = self._run(
            "consumer", "next", stream, consumer,
            "--count", str(count),
            "--wait", f"{timeout}s",
            "-j"
        )

        messages = []
        if result.returncode == 0 and result.stdout.strip():
            for line in result.stdout.strip().split("\n"):
                if line:
                    try:
                        messages.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
        return messages

    # -------------------------------------------------------------------------
    # Publish/Subscribe Operations
    # -------------------------------------------------------------------------

    def publish(self, subject: str, message: str) -> bool:
        """Publish a message to a subject."""
        result = subprocess.run(
            self._build_command("pub", subject),
            input=message,
            capture_output=True,
            text=True,
            timeout=10
        )
        return result.returncode == 0

    def request(self, subject: str, message: str,
                timeout: int = 5) -> Optional[str]:
        """Send a request and wait for response."""
        result = subprocess.run(
            self._build_command("req", subject, "--wait", f"{timeout}s"),
            input=message,
            capture_output=True,
            text=True,
            timeout=timeout + 5
        )

        if result.returncode == 0:
            return result.stdout.strip()
        return None

    # -------------------------------------------------------------------------
    # Server Operations
    # -------------------------------------------------------------------------

    def server_check(self) -> bool:
        """Check if NATS server is accessible."""
        result = self._run("server", "check", "connection")
        return result.returncode == 0

    def server_info(self) -> Optional[Dict[str, Any]]:
        """Get NATS server information."""
        result = self._run("server", "info", "-j")
        if result.returncode == 0:
            try:
                return json.loads(result.stdout)
            except json.JSONDecodeError:
                return None
        return None


# =============================================================================
# AGENT COMMUNICATION SYSTEM
# =============================================================================

class AgentCommunicator:
    """
    Handles agent-to-agent communication via NATS.
    Implements turn-based messaging system.
    """

    def __init__(self, agent_id: str, role: AgentRole,
                 nats_server: str = "localhost:4222",
                 turn_interval: int = DEFAULT_TURN_INTERVAL_SECONDS):
        self.agent_id = agent_id
        self.role = role
        self.turn_interval = turn_interval
        self.nats = NATSClient(server=nats_server)
        self.state = AgentState(agent_id=agent_id, role=role.value)
        self.message_handlers: Dict[str, Callable] = {}
        self._running = False
        self._setup_streams()

    def _setup_streams(self):
        """Ensure required streams exist."""
        for name, config in STREAMS.items():
            if not self.nats.stream_exists(name):
                self.nats.create_stream(name, config)

    def _get_subject(self, recipient: str, message_type: MessageType) -> str:
        """Generate NATS subject for a message."""
        return f"agent.{recipient}.{message_type.value}"

    # -------------------------------------------------------------------------
    # Message Operations
    # -------------------------------------------------------------------------

    def send_message(self, recipient: str, message_type: MessageType,
                     subject: str, body: str,
                     priority: MessagePriority = MessagePriority.NORMAL,
                     requires_ack: bool = False,
                     correlation_id: Optional[str] = None,
                     metadata: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """
        Send a message to another agent.

        Args:
            recipient: Target agent ID
            message_type: Type of message
            subject: Brief subject line
            body: Message content
            priority: Message priority
            requires_ack: Whether to require acknowledgment
            correlation_id: ID for message threading
            metadata: Additional metadata

        Returns:
            Message ID if sent successfully, None otherwise
        """
        msg = AgentMessage(
            id="",
            sender=self.agent_id,
            recipient=recipient,
            message_type=message_type.value,
            subject=subject,
            body=body,
            priority=priority.value,
            requires_ack=requires_ack,
            correlation_id=correlation_id,
            metadata=metadata or {}
        )
        msg.id = msg.generate_id()

        nats_subject = self._get_subject(recipient, message_type)

        if self.nats.publish(nats_subject, msg.to_json()):
            return msg.id
        return None

    def send_work_request(self, recipient: str, task: str,
                          details: Dict[str, Any],
                          priority: MessagePriority = MessagePriority.NORMAL) -> Optional[str]:
        """Send a work request to another agent."""
        return self.send_message(
            recipient=recipient,
            message_type=MessageType.WORK_REQUEST,
            subject=f"Work Request: {task}",
            body=json.dumps(details, indent=2),
            priority=priority,
            requires_ack=True,
            metadata={"task": task}
        )

    def send_blocker(self, recipient: str, blocker: str,
                     impact: str, help_needed: str) -> Optional[str]:
        """Flag a blocker to another agent."""
        return self.send_message(
            recipient=recipient,
            message_type=MessageType.BLOCKER,
            subject=f"BLOCKER: {blocker}",
            body=json.dumps({
                "blocker": blocker,
                "impact": impact,
                "help_needed": help_needed
            }, indent=2),
            priority=MessagePriority.HIGH,
            requires_ack=True
        )

    def send_api_design(self, recipient: str, api_name: str,
                        endpoints: List[Dict[str, Any]],
                        notes: str = "") -> Optional[str]:
        """Share API design with another agent."""
        return self.send_message(
            recipient=recipient,
            message_type=MessageType.API_DESIGN,
            subject=f"API Design: {api_name}",
            body=json.dumps({
                "api_name": api_name,
                "endpoints": endpoints,
                "notes": notes
            }, indent=2),
            priority=MessagePriority.NORMAL,
            metadata={"api_name": api_name}
        )

    def send_handoff(self, recipient: str, context: str,
                     files: List[str], next_steps: List[str]) -> Optional[str]:
        """Hand off work to another agent."""
        return self.send_message(
            recipient=recipient,
            message_type=MessageType.HANDOFF,
            subject="Work Handoff",
            body=json.dumps({
                "context": context,
                "files_involved": files,
                "next_steps": next_steps
            }, indent=2),
            priority=MessagePriority.HIGH,
            requires_ack=True
        )

    def send_ack(self, original_message_id: str, recipient: str,
                 status: str = "received", notes: str = "") -> Optional[str]:
        """Acknowledge receipt of a message."""
        return self.send_message(
            recipient=recipient,
            message_type=MessageType.ACK,
            subject=f"ACK: {original_message_id}",
            body=json.dumps({
                "original_message_id": original_message_id,
                "status": status,
                "notes": notes
            }),
            correlation_id=original_message_id
        )

    def send_heartbeat(self) -> Optional[str]:
        """Send heartbeat to coordinator."""
        return self.send_message(
            recipient="coordinator",
            message_type=MessageType.HEARTBEAT,
            subject=f"Heartbeat: {self.agent_id}",
            body=json.dumps({
                "agent_id": self.agent_id,
                "role": self.role.value,
                "status": self.state.status,
                "current_task": self.state.current_task
            })
        )

    # -------------------------------------------------------------------------
    # Receive Operations
    # -------------------------------------------------------------------------

    def receive_messages(self, count: int = 10,
                         timeout: int = 5) -> List[AgentMessage]:
        """
        Receive pending messages for this agent.

        Args:
            count: Maximum number of messages to receive
            timeout: Timeout in seconds

        Returns:
            List of AgentMessage objects
        """
        consumer_name = f"{self.agent_id}-consumer"

        # Ensure consumer exists
        self.nats.create_consumer(
            stream="INTEGRATION",
            consumer=consumer_name,
            filter_subject=f"agent.{self.agent_id}.>",
            durable=True
        )

        raw_messages = self.nats.consumer_next(
            stream="INTEGRATION",
            consumer=consumer_name,
            count=count,
            timeout=timeout
        )

        messages = []
        for raw in raw_messages:
            if "data" in raw:
                try:
                    msg = AgentMessage.from_json(raw["data"])
                    messages.append(msg)
                except (json.JSONDecodeError, TypeError):
                    continue

        return messages

    def register_handler(self, message_type: MessageType,
                         handler: Callable[[AgentMessage], None]):
        """Register a handler for a specific message type."""
        self.message_handlers[message_type.value] = handler

    def process_message(self, message: AgentMessage):
        """Process a received message using registered handlers."""
        handler = self.message_handlers.get(message.message_type)
        if handler:
            handler(message)

        # Auto-acknowledge if required
        if message.requires_ack:
            self.send_ack(message.id, message.sender)

    # -------------------------------------------------------------------------
    # Turn System
    # -------------------------------------------------------------------------

    def execute_turn(self, message_handler: Optional[Callable] = None) -> TurnResult:
        """
        Execute a single turn in the turn-based system.

        This is the core of the coordination system:
        1. Check for incoming messages
        2. Process each message
        3. Send any outgoing messages
        4. Update state and heartbeat

        Args:
            message_handler: Optional custom handler for messages

        Returns:
            TurnResult with turn statistics
        """
        turn_start = datetime.now().astimezone().isoformat()
        actions = []
        errors = []
        messages_sent = 0

        # Receive messages
        messages = self.receive_messages()

        # Process messages
        for msg in messages:
            try:
                if message_handler:
                    message_handler(msg)
                else:
                    self.process_message(msg)
                actions.append(f"Processed: {msg.message_type} from {msg.sender}")
            except Exception as e:
                errors.append(f"Error processing {msg.id}: {str(e)}")

        # Send heartbeat
        if self.send_heartbeat():
            messages_sent += 1

        # Update state
        self.state.last_turn = turn_start
        self.state.next_turn = (
            datetime.now().astimezone() + timedelta(seconds=self.turn_interval)
        ).isoformat()
        self.state.pending_messages = len(messages)

        turn_end = datetime.now().astimezone().isoformat()

        return TurnResult(
            agent_id=self.agent_id,
            turn_start=turn_start,
            turn_end=turn_end,
            messages_received=len(messages),
            messages_sent=messages_sent,
            actions_taken=actions,
            errors=errors
        )

    def start_turn_loop(self, message_handler: Optional[Callable] = None):
        """
        Start the turn-based message loop.
        Checks for messages every turn_interval seconds.
        """
        self._running = True

        def signal_handler(sig, frame):
            print("\nShutting down turn loop...")
            self._running = False

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

        print(f"Starting turn loop for {self.agent_id}")
        print(f"Turn interval: {self.turn_interval} seconds")
        print("Press Ctrl+C to stop\n")

        while self._running:
            result = self.execute_turn(message_handler)

            print(f"[{result.turn_start}] Turn completed")
            print(f"  Messages received: {result.messages_received}")
            print(f"  Messages sent: {result.messages_sent}")

            if result.actions_taken:
                print(f"  Actions: {', '.join(result.actions_taken)}")
            if result.errors:
                print(f"  Errors: {', '.join(result.errors)}")

            print(f"  Next turn: {self.state.next_turn}\n")

            # Sleep until next turn
            time.sleep(self.turn_interval)

        print("Turn loop stopped")

    def stop_turn_loop(self):
        """Stop the turn-based message loop."""
        self._running = False


# =============================================================================
# COORDINATOR
# =============================================================================

class AgentCoordinator:
    """
    Central coordinator for the agent communication system.
    Monitors agent health, manages message routing, provides oversight.
    """

    def __init__(self, nats_server: str = "localhost:4222"):
        self.nats = NATSClient(server=nats_server)
        self.agents: Dict[str, AgentState] = {}
        self.communicator = AgentCommunicator(
            agent_id="coordinator",
            role=AgentRole.COORDINATOR,
            nats_server=nats_server,
            turn_interval=60  # Coordinator checks more frequently
        )

    def register_agent(self, agent_id: str, role: AgentRole) -> bool:
        """Register an agent with the coordinator."""
        self.agents[agent_id] = AgentState(
            agent_id=agent_id,
            role=role.value,
            status="registered",
            last_heartbeat=datetime.now().astimezone().isoformat()
        )
        return True

    def get_agent_status(self, agent_id: str) -> Optional[AgentState]:
        """Get status of a specific agent."""
        return self.agents.get(agent_id)

    def get_all_agents(self) -> Dict[str, AgentState]:
        """Get status of all registered agents."""
        return self.agents

    def broadcast_message(self, message_type: MessageType,
                          subject: str, body: str,
                          exclude: Optional[List[str]] = None) -> int:
        """
        Broadcast a message to all registered agents.

        Returns:
            Number of agents messaged
        """
        exclude = exclude or []
        count = 0

        for agent_id in self.agents:
            if agent_id not in exclude:
                if self.communicator.send_message(
                    recipient=agent_id,
                    message_type=message_type,
                    subject=subject,
                    body=body
                ):
                    count += 1

        return count

    def replay_stream(self, stream: str = "INTEGRATION",
                      count: int = 100) -> List[Dict[str, Any]]:
        """
        Replay messages from a stream for debugging.

        This is crucial for debugging coordination issues -
        JetStream persists all messages so you can see what happened.
        """
        return self.nats.stream_view(stream, count)

    def get_system_status(self) -> Dict[str, Any]:
        """Get overall system status."""
        stream_info = {}
        for stream_name in STREAMS:
            info = self.nats.stream_info(stream_name)
            if info:
                stream_info[stream_name] = {
                    "messages": info.get("state", {}).get("messages", 0),
                    "bytes": info.get("state", {}).get("bytes", 0),
                    "consumers": info.get("state", {}).get("consumer_count", 0)
                }

        return {
            "timestamp": datetime.now().astimezone().isoformat(),
            "nats_connected": self.nats.server_check(),
            "registered_agents": len(self.agents),
            "agents": {k: asdict(v) for k, v in self.agents.items()},
            "streams": stream_info
        }

    def process_heartbeat(self, message: AgentMessage):
        """Process a heartbeat message from an agent."""
        try:
            data = json.loads(message.body)
            agent_id = data.get("agent_id")
            if agent_id:
                if agent_id not in self.agents:
                    self.agents[agent_id] = AgentState(
                        agent_id=agent_id,
                        role=data.get("role", "unknown")
                    )

                self.agents[agent_id].status = data.get("status", "active")
                self.agents[agent_id].current_task = data.get("current_task")
                self.agents[agent_id].last_heartbeat = message.timestamp
        except json.JSONDecodeError:
            pass

    def start(self):
        """Start the coordinator."""
        # Register heartbeat handler
        self.communicator.register_handler(
            MessageType.HEARTBEAT,
            self.process_heartbeat
        )

        # Start turn loop
        self.communicator.start_turn_loop()


# =============================================================================
# CLI INTERFACE
# =============================================================================

def print_banner():
    """Print CLI banner."""
    banner = """
╔══════════════════════════════════════════════════════════════════╗
║             NATS Agent Communication System                       ║
║                                                                   ║
║   ┌─────────┐                              ┌──────────┐          ║
║   │  Agent  │◀────── NATS JetStream ──────▶│  Agent   │          ║
║   │    A    │       (work queues, ACKs)    │    B     │          ║
║   └────┬────┘                              └────┬─────┘          ║
║        │                                        │                ║
║        └──────────── Matrix Chat ───────────────┘                ║
║                   (human oversight)                              ║
╚══════════════════════════════════════════════════════════════════╝
"""
    print(banner)


def cmd_status(nats: NATSClient):
    """Show system status."""
    print("\n## System Status\n")

    # Check NATS connection
    if nats.server_check():
        print("NATS Server: **Connected**")
        info = nats.server_info()
        if info:
            print(f"  Server ID: {info.get('server_id', 'unknown')[:16]}...")
            print(f"  Version: {info.get('version', 'unknown')}")
    else:
        print("NATS Server: **Disconnected**")
        print("\nTo start NATS server:")
        print("  nats-server -js")
        return

    # Check streams
    print("\n### Streams\n")
    for stream_name, config in STREAMS.items():
        info = nats.stream_info(stream_name)
        if info:
            state = info.get("state", {})
            print(f"**{stream_name}**")
            print(f"  Messages: {state.get('messages', 0)}")
            print(f"  Bytes: {state.get('bytes', 0)}")
            print(f"  Consumers: {state.get('consumer_count', 0)}")
        else:
            print(f"**{stream_name}**: Not created")
            print(f"  Run with --setup to create streams")


def cmd_setup(nats: NATSClient):
    """Setup NATS streams for agent communication."""
    print("\n## Setting up NATS Streams\n")

    for stream_name, config in STREAMS.items():
        print(f"Creating stream: {stream_name}...")
        if nats.create_stream(stream_name, config):
            print(f"  ✓ Created {stream_name}")
        else:
            if nats.stream_exists(stream_name):
                print(f"  → {stream_name} already exists")
            else:
                print(f"  ✗ Failed to create {stream_name}")

    print("\nSetup complete!")


def cmd_send(nats: NATSClient, recipient: str, message: str,
             sender: str = "cli", msg_type: str = "coordination"):
    """Send a message to an agent."""
    print(f"\n## Sending Message\n")

    msg = AgentMessage(
        id="",
        sender=sender,
        recipient=recipient,
        message_type=msg_type,
        subject="CLI Message",
        body=message
    )
    msg.id = msg.generate_id()

    subject = f"agent.{recipient}.{msg_type}"

    if nats.publish(subject, msg.to_json()):
        print(f"✓ Message sent to {recipient}")
        print(f"  Message ID: {msg.id}")
        print(f"  Subject: {subject}")
    else:
        print(f"✗ Failed to send message")


def cmd_receive(nats: NATSClient, agent_id: str, count: int = 10):
    """Receive messages for an agent."""
    print(f"\n## Messages for {agent_id}\n")

    consumer_name = f"{agent_id}-consumer"

    # Create consumer if needed
    nats.create_consumer(
        stream="INTEGRATION",
        consumer=consumer_name,
        filter_subject=f"agent.{agent_id}.>",
        durable=True
    )

    messages = nats.consumer_next(
        stream="INTEGRATION",
        consumer=consumer_name,
        count=count,
        timeout=5
    )

    if not messages:
        print("No pending messages")
        return

    for i, raw in enumerate(messages, 1):
        print(f"### Message {i}")
        if "data" in raw:
            try:
                msg = AgentMessage.from_json(raw["data"])
                print(f"  From: {msg.sender}")
                print(f"  Type: {msg.message_type}")
                print(f"  Subject: {msg.subject}")
                print(f"  Time: {msg.timestamp}")
                print(f"  Body: {msg.body[:100]}...")
            except (json.JSONDecodeError, TypeError):
                print(f"  Raw: {raw['data'][:100]}...")
        print()


def cmd_replay(nats: NATSClient, stream: str = "INTEGRATION", count: int = 50):
    """Replay messages from a stream."""
    print(f"\n## Stream Replay: {stream}\n")
    print(f"Showing last {count} messages\n")

    messages = nats.stream_view(stream, count)

    if not messages:
        print("No messages in stream")
        return

    for i, raw in enumerate(messages, 1):
        print(f"--- Message {i} ---")
        if "subject" in raw:
            print(f"Subject: {raw['subject']}")
        if "data" in raw:
            try:
                data = json.loads(raw["data"]) if isinstance(raw["data"], str) else raw["data"]
                print(f"From: {data.get('sender', 'unknown')}")
                print(f"To: {data.get('recipient', 'unknown')}")
                print(f"Type: {data.get('message_type', 'unknown')}")
                print(f"Time: {data.get('timestamp', 'unknown')}")
            except (json.JSONDecodeError, TypeError):
                print(f"Data: {str(raw['data'])[:100]}...")
        print()


def cmd_demo(nats: NATSClient):
    """Run a demonstration of the system."""
    print("\n## NATS Agent Communication Demo\n")

    # Setup streams
    print("### Step 1: Setting up streams")
    cmd_setup(nats)

    # Simulate backend agent sending API design
    print("\n### Step 2: Backend sends API design to Frontend")

    comm = AgentCommunicator(
        agent_id="backend",
        role=AgentRole.BACKEND
    )

    msg_id = comm.send_api_design(
        recipient="frontend",
        api_name="User Authentication API",
        endpoints=[
            {
                "method": "POST",
                "path": "/api/auth/login",
                "request": {"email": "string", "password": "string"},
                "response": {"token": "string", "user": "object"}
            },
            {
                "method": "POST",
                "path": "/api/auth/register",
                "request": {"email": "string", "password": "string", "name": "string"},
                "response": {"user": "object"}
            }
        ],
        notes="JWT tokens expire after 1 hour. Refresh token flow coming in next iteration."
    )

    if msg_id:
        print(f"  ✓ API design sent (ID: {msg_id})")

    # Simulate frontend agent flagging a blocker
    print("\n### Step 3: Frontend flags a blocker")

    frontend_comm = AgentCommunicator(
        agent_id="frontend",
        role=AgentRole.FRONTEND
    )

    blocker_id = frontend_comm.send_blocker(
        recipient="backend",
        blocker="Missing error response schema",
        impact="Cannot implement proper error handling in UI",
        help_needed="Need error response format for all auth endpoints"
    )

    if blocker_id:
        print(f"  ✓ Blocker flagged (ID: {blocker_id})")

    # Show messages in stream
    print("\n### Step 4: Viewing stream history")
    cmd_replay(nats, "INTEGRATION", 10)

    print("\n### Demo Complete!")
    print("\nThe turn system allows agents to:")
    print("  • Check messages every 30 minutes")
    print("  • Leave messages for sleeping agents")
    print("  • Coordinate without real-time sync")
    print("\nUse --replay INTEGRATION to debug coordination issues")


def cmd_start_coordinator():
    """Start the coordinator service."""
    print("\n## Starting Agent Coordinator\n")

    coordinator = AgentCoordinator()

    print("Coordinator is now running.")
    print("Registered agents will appear as they send heartbeats.\n")

    coordinator.start()


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="NATS Agent Communication System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --demo                    Run demonstration
  %(prog)s --status                  Show system status
  %(prog)s --setup                   Setup NATS streams
  %(prog)s --send frontend "Hello"   Send message to agent
  %(prog)s --receive backend         Receive messages for agent
  %(prog)s --replay INTEGRATION      Replay stream messages
  %(prog)s --start-coordinator       Start coordinator service
        """
    )

    parser.add_argument("--demo", action="store_true",
                        help="Run demonstration")
    parser.add_argument("--status", action="store_true",
                        help="Show system status")
    parser.add_argument("--setup", action="store_true",
                        help="Setup NATS streams")
    parser.add_argument("--send", nargs=2, metavar=("AGENT", "MESSAGE"),
                        help="Send message to agent")
    parser.add_argument("--receive", metavar="AGENT",
                        help="Receive messages for agent")
    parser.add_argument("--replay", metavar="STREAM", nargs="?",
                        const="INTEGRATION",
                        help="Replay stream messages")
    parser.add_argument("--start-coordinator", action="store_true",
                        help="Start coordinator service")
    parser.add_argument("--server", default="localhost:4222",
                        help="NATS server address")
    parser.add_argument("--count", type=int, default=50,
                        help="Number of messages to retrieve")

    args = parser.parse_args()

    # Initialize NATS client
    nats = NATSClient(server=args.server)

    print_banner()

    if args.demo:
        cmd_demo(nats)
    elif args.status:
        cmd_status(nats)
    elif args.setup:
        cmd_setup(nats)
    elif args.send:
        cmd_send(nats, args.send[0], args.send[1])
    elif args.receive:
        cmd_receive(nats, args.receive, args.count)
    elif args.replay:
        cmd_replay(nats, args.replay, args.count)
    elif args.start_coordinator:
        cmd_start_coordinator()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
