"""
External Webhook Consumers
Owner: Mercury (NATS Integration Agent)

Receive and process webhooks from GitHub, Jira, Slack
for event-driven automation with signature verification.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set
import asyncio
import hashlib
import hmac
import json
import uuid


class WebhookSource(Enum):
    """Supported webhook sources."""
    GITHUB = "github"
    JIRA = "jira"
    SLACK = "slack"
    GITLAB = "gitlab"
    BITBUCKET = "bitbucket"
    CUSTOM = "custom"


class DeliveryStatus(Enum):
    """Webhook delivery status."""
    PENDING = "pending"
    DELIVERED = "delivered"
    FAILED = "failed"
    RETRYING = "retrying"


@dataclass
class WebhookEvent:
    """A received webhook event."""
    id: str
    source: WebhookSource
    event_type: str
    payload: Dict[str, Any]
    headers: Dict[str, str]
    received_at: datetime = field(default_factory=datetime.now)

    # Processing state
    processed: bool = False
    processed_at: Optional[datetime] = None
    processing_result: Optional[Dict[str, Any]] = None

    # Signature verification
    signature_valid: bool = False
    signature_header: Optional[str] = None

    # Routing
    routed_to: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "source": self.source.value,
            "event_type": self.event_type,
            "received_at": self.received_at.isoformat(),
            "processed": self.processed,
            "signature_valid": self.signature_valid,
            "routed_to": self.routed_to,
        }


class SignatureVerifier:
    """Verify webhook signatures for different sources."""

    def __init__(self):
        self._secrets: Dict[WebhookSource, str] = {}

    def set_secret(self, source: WebhookSource, secret: str):
        """Set secret for a webhook source."""
        self._secrets[source] = secret

    def verify(
        self,
        source: WebhookSource,
        payload: bytes,
        signature: str,
    ) -> bool:
        """Verify webhook signature."""
        secret = self._secrets.get(source)
        if not secret:
            return False

        if source == WebhookSource.GITHUB:
            return self._verify_github(payload, signature, secret)
        elif source == WebhookSource.SLACK:
            return self._verify_slack(payload, signature, secret)
        elif source == WebhookSource.JIRA:
            return self._verify_jira(payload, signature, secret)
        else:
            return self._verify_hmac_sha256(payload, signature, secret)

    def _verify_github(
        self,
        payload: bytes,
        signature: str,
        secret: str,
    ) -> bool:
        """Verify GitHub webhook signature."""
        # GitHub uses sha256=<signature> format
        if not signature.startswith("sha256="):
            return False

        expected_sig = signature[7:]
        computed = hmac.new(
            secret.encode(),
            payload,
            hashlib.sha256
        ).hexdigest()

        return hmac.compare_digest(expected_sig, computed)

    def _verify_slack(
        self,
        payload: bytes,
        signature: str,
        secret: str,
    ) -> bool:
        """Verify Slack webhook signature."""
        # Slack uses v0=<signature> format with timestamp
        if not signature.startswith("v0="):
            return False

        expected_sig = signature[3:]
        computed = hmac.new(
            secret.encode(),
            payload,
            hashlib.sha256
        ).hexdigest()

        return hmac.compare_digest(expected_sig, computed)

    def _verify_jira(
        self,
        payload: bytes,
        signature: str,
        secret: str,
    ) -> bool:
        """Verify Jira webhook signature."""
        computed = hmac.new(
            secret.encode(),
            payload,
            hashlib.sha256
        ).hexdigest()

        return hmac.compare_digest(signature, computed)

    def _verify_hmac_sha256(
        self,
        payload: bytes,
        signature: str,
        secret: str,
    ) -> bool:
        """Generic HMAC-SHA256 verification."""
        computed = hmac.new(
            secret.encode(),
            payload,
            hashlib.sha256
        ).hexdigest()

        return hmac.compare_digest(signature.lower(), computed.lower())


class WebhookHandler:
    """Base webhook handler."""

    def __init__(self, source: WebhookSource):
        self._source = source
        self._event_handlers: Dict[str, List[Callable]] = {}

    def register_handler(self, event_type: str, handler: Callable):
        """Register handler for event type."""
        if event_type not in self._event_handlers:
            self._event_handlers[event_type] = []
        self._event_handlers[event_type].append(handler)

    async def handle(self, event: WebhookEvent) -> Dict[str, Any]:
        """Handle a webhook event."""
        handlers = self._event_handlers.get(event.event_type, [])
        handlers.extend(self._event_handlers.get("*", []))  # Catch-all handlers

        results = []
        for handler in handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    result = await handler(event)
                else:
                    result = handler(event)
                results.append({"handler": handler.__name__, "success": True, "result": result})
            except Exception as e:
                results.append({"handler": handler.__name__, "success": False, "error": str(e)})

        return {
            "event_id": event.id,
            "event_type": event.event_type,
            "handlers_executed": len(results),
            "results": results,
        }


class GitHubWebhookHandler(WebhookHandler):
    """Handler for GitHub webhooks."""

    def __init__(self):
        super().__init__(WebhookSource.GITHUB)
        self._register_default_handlers()

    def _register_default_handlers(self):
        """Register default GitHub event handlers."""
        self.register_handler("push", self._handle_push)
        self.register_handler("pull_request", self._handle_pull_request)
        self.register_handler("issues", self._handle_issues)
        self.register_handler("release", self._handle_release)
        self.register_handler("workflow_run", self._handle_workflow_run)

    async def _handle_push(self, event: WebhookEvent) -> Dict[str, Any]:
        """Handle push event."""
        payload = event.payload
        return {
            "action": "push_received",
            "repository": payload.get("repository", {}).get("full_name"),
            "ref": payload.get("ref"),
            "commits_count": len(payload.get("commits", [])),
            "pusher": payload.get("pusher", {}).get("name"),
        }

    async def _handle_pull_request(self, event: WebhookEvent) -> Dict[str, Any]:
        """Handle pull request event."""
        payload = event.payload
        action = payload.get("action")
        pr = payload.get("pull_request", {})

        return {
            "action": f"pr_{action}",
            "pr_number": pr.get("number"),
            "title": pr.get("title"),
            "author": pr.get("user", {}).get("login"),
            "base": pr.get("base", {}).get("ref"),
            "head": pr.get("head", {}).get("ref"),
        }

    async def _handle_issues(self, event: WebhookEvent) -> Dict[str, Any]:
        """Handle issues event."""
        payload = event.payload
        action = payload.get("action")
        issue = payload.get("issue", {})

        return {
            "action": f"issue_{action}",
            "issue_number": issue.get("number"),
            "title": issue.get("title"),
            "author": issue.get("user", {}).get("login"),
            "labels": [l.get("name") for l in issue.get("labels", [])],
        }

    async def _handle_release(self, event: WebhookEvent) -> Dict[str, Any]:
        """Handle release event."""
        payload = event.payload
        action = payload.get("action")
        release = payload.get("release", {})

        return {
            "action": f"release_{action}",
            "tag_name": release.get("tag_name"),
            "name": release.get("name"),
            "prerelease": release.get("prerelease"),
            "draft": release.get("draft"),
        }

    async def _handle_workflow_run(self, event: WebhookEvent) -> Dict[str, Any]:
        """Handle workflow run event."""
        payload = event.payload
        workflow_run = payload.get("workflow_run", {})

        return {
            "action": payload.get("action"),
            "workflow_name": workflow_run.get("name"),
            "conclusion": workflow_run.get("conclusion"),
            "status": workflow_run.get("status"),
            "run_number": workflow_run.get("run_number"),
        }


class JiraWebhookHandler(WebhookHandler):
    """Handler for Jira webhooks."""

    def __init__(self):
        super().__init__(WebhookSource.JIRA)
        self._register_default_handlers()

    def _register_default_handlers(self):
        """Register default Jira event handlers."""
        self.register_handler("jira:issue_created", self._handle_issue_created)
        self.register_handler("jira:issue_updated", self._handle_issue_updated)
        self.register_handler("jira:issue_deleted", self._handle_issue_deleted)
        self.register_handler("sprint_started", self._handle_sprint_started)
        self.register_handler("sprint_closed", self._handle_sprint_closed)

    async def _handle_issue_created(self, event: WebhookEvent) -> Dict[str, Any]:
        """Handle issue created event."""
        payload = event.payload
        issue = payload.get("issue", {})
        fields = issue.get("fields", {})

        return {
            "action": "issue_created",
            "issue_key": issue.get("key"),
            "summary": fields.get("summary"),
            "issue_type": fields.get("issuetype", {}).get("name"),
            "project": fields.get("project", {}).get("key"),
            "reporter": fields.get("reporter", {}).get("displayName"),
        }

    async def _handle_issue_updated(self, event: WebhookEvent) -> Dict[str, Any]:
        """Handle issue updated event."""
        payload = event.payload
        issue = payload.get("issue", {})
        changelog = payload.get("changelog", {})

        changed_fields = [
            item.get("field") for item in changelog.get("items", [])
        ]

        return {
            "action": "issue_updated",
            "issue_key": issue.get("key"),
            "changed_fields": changed_fields,
            "user": payload.get("user", {}).get("displayName"),
        }

    async def _handle_issue_deleted(self, event: WebhookEvent) -> Dict[str, Any]:
        """Handle issue deleted event."""
        payload = event.payload
        issue = payload.get("issue", {})

        return {
            "action": "issue_deleted",
            "issue_key": issue.get("key"),
            "user": payload.get("user", {}).get("displayName"),
        }

    async def _handle_sprint_started(self, event: WebhookEvent) -> Dict[str, Any]:
        """Handle sprint started event."""
        payload = event.payload
        sprint = payload.get("sprint", {})

        return {
            "action": "sprint_started",
            "sprint_name": sprint.get("name"),
            "sprint_id": sprint.get("id"),
            "start_date": sprint.get("startDate"),
            "end_date": sprint.get("endDate"),
        }

    async def _handle_sprint_closed(self, event: WebhookEvent) -> Dict[str, Any]:
        """Handle sprint closed event."""
        payload = event.payload
        sprint = payload.get("sprint", {})

        return {
            "action": "sprint_closed",
            "sprint_name": sprint.get("name"),
            "sprint_id": sprint.get("id"),
            "completed_issues": payload.get("completedIssuesCount", 0),
            "incomplete_issues": payload.get("incompleteIssuesCount", 0),
        }


class SlackWebhookHandler(WebhookHandler):
    """Handler for Slack webhooks."""

    def __init__(self):
        super().__init__(WebhookSource.SLACK)
        self._register_default_handlers()

    def _register_default_handlers(self):
        """Register default Slack event handlers."""
        self.register_handler("message", self._handle_message)
        self.register_handler("app_mention", self._handle_app_mention)
        self.register_handler("slash_command", self._handle_slash_command)
        self.register_handler("interactive_message", self._handle_interactive)

    async def _handle_message(self, event: WebhookEvent) -> Dict[str, Any]:
        """Handle message event."""
        payload = event.payload
        event_data = payload.get("event", {})

        return {
            "action": "message_received",
            "channel": event_data.get("channel"),
            "user": event_data.get("user"),
            "text": event_data.get("text", "")[:100],  # Truncate
            "ts": event_data.get("ts"),
        }

    async def _handle_app_mention(self, event: WebhookEvent) -> Dict[str, Any]:
        """Handle app mention event."""
        payload = event.payload
        event_data = payload.get("event", {})

        return {
            "action": "app_mentioned",
            "channel": event_data.get("channel"),
            "user": event_data.get("user"),
            "text": event_data.get("text", "")[:100],
        }

    async def _handle_slash_command(self, event: WebhookEvent) -> Dict[str, Any]:
        """Handle slash command event."""
        payload = event.payload

        return {
            "action": "slash_command",
            "command": payload.get("command"),
            "text": payload.get("text"),
            "user_id": payload.get("user_id"),
            "channel_id": payload.get("channel_id"),
            "response_url": payload.get("response_url"),
        }

    async def _handle_interactive(self, event: WebhookEvent) -> Dict[str, Any]:
        """Handle interactive message event."""
        payload = event.payload

        return {
            "action": "interactive",
            "callback_id": payload.get("callback_id"),
            "action_type": payload.get("type"),
            "user": payload.get("user", {}).get("id"),
            "actions": [a.get("name") for a in payload.get("actions", [])],
        }


class EventRouter:
    """Route webhook events to appropriate handlers/agents."""

    def __init__(self):
        self._routes: Dict[str, List[str]] = {}  # event_pattern -> agent_ids
        self._filters: Dict[str, Callable] = {}

    def add_route(
        self,
        source: WebhookSource,
        event_type: str,
        agent_ids: List[str],
        filter_func: Optional[Callable] = None,
    ):
        """Add a routing rule."""
        key = f"{source.value}:{event_type}"
        self._routes[key] = agent_ids
        if filter_func:
            self._filters[key] = filter_func

    def get_targets(self, event: WebhookEvent) -> List[str]:
        """Get target agents for an event."""
        key = f"{event.source.value}:{event.event_type}"
        wildcard_key = f"{event.source.value}:*"

        targets = set()

        # Check exact match
        if key in self._routes:
            filter_func = self._filters.get(key)
            if not filter_func or filter_func(event):
                targets.update(self._routes[key])

        # Check wildcard
        if wildcard_key in self._routes:
            filter_func = self._filters.get(wildcard_key)
            if not filter_func or filter_func(event):
                targets.update(self._routes[wildcard_key])

        return list(targets)


class WebhookReplay:
    """Replay failed webhook deliveries."""

    def __init__(self):
        self._failed_events: List[WebhookEvent] = []
        self._replay_history: List[Dict[str, Any]] = []

    def add_failed_event(self, event: WebhookEvent, error: str):
        """Add a failed event for replay."""
        self._failed_events.append(event)
        self._replay_history.append({
            "event_id": event.id,
            "source": event.source.value,
            "event_type": event.event_type,
            "failed_at": datetime.now().isoformat(),
            "error": error,
            "replayed": False,
        })

    async def replay_event(
        self,
        event_id: str,
        handler: WebhookHandler,
    ) -> Dict[str, Any]:
        """Replay a failed event."""
        event = next(
            (e for e in self._failed_events if e.id == event_id),
            None
        )

        if not event:
            return {"success": False, "error": "Event not found"}

        try:
            result = await handler.handle(event)

            # Update history
            for record in self._replay_history:
                if record["event_id"] == event_id:
                    record["replayed"] = True
                    record["replayed_at"] = datetime.now().isoformat()
                    break

            # Remove from failed list
            self._failed_events = [e for e in self._failed_events if e.id != event_id]

            return {"success": True, "result": result}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_failed_events(
        self,
        source: Optional[WebhookSource] = None,
        limit: int = 50,
    ) -> List[WebhookEvent]:
        """Get failed events."""
        events = self._failed_events
        if source:
            events = [e for e in events if e.source == source]
        return events[:limit]

    def get_replay_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get replay history."""
        return self._replay_history[-limit:]


class WebhookTransformer:
    """Transform and normalize webhook payloads."""

    def __init__(self):
        self._transformers: Dict[WebhookSource, Callable] = {}
        self._register_default_transformers()

    def _register_default_transformers(self):
        """Register default transformers."""
        self._transformers[WebhookSource.GITHUB] = self._transform_github
        self._transformers[WebhookSource.JIRA] = self._transform_jira
        self._transformers[WebhookSource.SLACK] = self._transform_slack

    def transform(self, event: WebhookEvent) -> Dict[str, Any]:
        """Transform event to normalized format."""
        transformer = self._transformers.get(event.source)
        if transformer:
            return transformer(event)
        return event.payload

    def _transform_github(self, event: WebhookEvent) -> Dict[str, Any]:
        """Transform GitHub webhook to normalized format."""
        payload = event.payload

        return {
            "source": "github",
            "event_type": event.event_type,
            "timestamp": event.received_at.isoformat(),
            "repository": payload.get("repository", {}).get("full_name"),
            "sender": payload.get("sender", {}).get("login"),
            "action": payload.get("action"),
            "original_payload": payload,
        }

    def _transform_jira(self, event: WebhookEvent) -> Dict[str, Any]:
        """Transform Jira webhook to normalized format."""
        payload = event.payload

        return {
            "source": "jira",
            "event_type": event.event_type,
            "timestamp": event.received_at.isoformat(),
            "issue_key": payload.get("issue", {}).get("key"),
            "user": payload.get("user", {}).get("displayName"),
            "project": payload.get("issue", {}).get("fields", {}).get("project", {}).get("key"),
            "original_payload": payload,
        }

    def _transform_slack(self, event: WebhookEvent) -> Dict[str, Any]:
        """Transform Slack webhook to normalized format."""
        payload = event.payload

        return {
            "source": "slack",
            "event_type": event.event_type,
            "timestamp": event.received_at.isoformat(),
            "team_id": payload.get("team_id"),
            "channel": payload.get("event", {}).get("channel"),
            "user": payload.get("event", {}).get("user"),
            "original_payload": payload,
        }


class WebhookSimulator:
    """Simulate webhooks for testing."""

    def __init__(self):
        self._templates: Dict[str, Dict[str, Any]] = {}
        self._load_templates()

    def _load_templates(self):
        """Load webhook templates."""
        self._templates["github:push"] = {
            "ref": "refs/heads/main",
            "repository": {"full_name": "test/repo", "name": "repo"},
            "pusher": {"name": "testuser"},
            "commits": [
                {"id": "abc123", "message": "Test commit", "author": {"name": "Test"}}
            ],
        }

        self._templates["github:pull_request"] = {
            "action": "opened",
            "number": 1,
            "pull_request": {
                "number": 1,
                "title": "Test PR",
                "user": {"login": "testuser"},
                "base": {"ref": "main"},
                "head": {"ref": "feature-branch"},
            },
        }

        self._templates["jira:issue_created"] = {
            "webhookEvent": "jira:issue_created",
            "issue": {
                "key": "TEST-123",
                "fields": {
                    "summary": "Test issue",
                    "issuetype": {"name": "Bug"},
                    "project": {"key": "TEST"},
                    "reporter": {"displayName": "Test User"},
                },
            },
        }

        self._templates["slack:message"] = {
            "type": "event_callback",
            "event": {
                "type": "message",
                "channel": "C123",
                "user": "U123",
                "text": "Hello world",
                "ts": "1234567890.123456",
            },
        }

    def create_event(
        self,
        source: WebhookSource,
        event_type: str,
        payload_overrides: Optional[Dict[str, Any]] = None,
    ) -> WebhookEvent:
        """Create a simulated webhook event."""
        template_key = f"{source.value}:{event_type}"
        template = self._templates.get(template_key, {})

        payload = {**template}
        if payload_overrides:
            payload.update(payload_overrides)

        return WebhookEvent(
            id=str(uuid.uuid4()),
            source=source,
            event_type=event_type,
            payload=payload,
            headers={"X-Simulated": "true"},
            signature_valid=True,
        )

    def list_templates(self) -> List[str]:
        """List available templates."""
        return list(self._templates.keys())


class WebhookReceiver:
    """
    Main webhook receiver.

    Features:
    - Multi-source webhook handling
    - Signature verification
    - Event routing
    - Replay for failed deliveries
    - Payload transformation
    """

    def __init__(self):
        self._verifier = SignatureVerifier()
        self._router = EventRouter()
        self._replay = WebhookReplay()
        self._transformer = WebhookTransformer()
        self._simulator = WebhookSimulator()

        self._handlers: Dict[WebhookSource, WebhookHandler] = {
            WebhookSource.GITHUB: GitHubWebhookHandler(),
            WebhookSource.JIRA: JiraWebhookHandler(),
            WebhookSource.SLACK: SlackWebhookHandler(),
        }

        self._events: List[WebhookEvent] = []
        self._stats: Dict[str, int] = {
            "received": 0,
            "processed": 0,
            "failed": 0,
        }

    def set_secret(self, source: WebhookSource, secret: str):
        """Set webhook secret for a source."""
        self._verifier.set_secret(source, secret)

    async def receive(
        self,
        source: WebhookSource,
        event_type: str,
        payload: Dict[str, Any],
        headers: Dict[str, str],
        raw_payload: Optional[bytes] = None,
    ) -> WebhookEvent:
        """Receive and process a webhook."""
        event = WebhookEvent(
            id=str(uuid.uuid4()),
            source=source,
            event_type=event_type,
            payload=payload,
            headers=headers,
        )

        self._stats["received"] += 1

        # Verify signature
        signature = self._get_signature_header(source, headers)
        if signature and raw_payload:
            event.signature_valid = self._verifier.verify(
                source, raw_payload, signature
            )
            event.signature_header = signature

        # Get handler
        handler = self._handlers.get(source)
        if not handler:
            event.processed = False
            self._stats["failed"] += 1
            return event

        # Process event
        try:
            result = await handler.handle(event)
            event.processed = True
            event.processed_at = datetime.now()
            event.processing_result = result
            self._stats["processed"] += 1

            # Route to agents
            targets = self._router.get_targets(event)
            event.routed_to = targets

        except Exception as e:
            event.processed = False
            self._stats["failed"] += 1
            self._replay.add_failed_event(event, str(e))

        self._events.append(event)
        return event

    def _get_signature_header(
        self,
        source: WebhookSource,
        headers: Dict[str, str],
    ) -> Optional[str]:
        """Get signature header for source."""
        header_names = {
            WebhookSource.GITHUB: "X-Hub-Signature-256",
            WebhookSource.SLACK: "X-Slack-Signature",
            WebhookSource.JIRA: "X-Atlassian-Webhook-Signature",
        }

        header_name = header_names.get(source)
        if header_name:
            return headers.get(header_name)
        return None

    def add_route(
        self,
        source: WebhookSource,
        event_type: str,
        agent_ids: List[str],
    ):
        """Add a routing rule."""
        self._router.add_route(source, event_type, agent_ids)

    def register_handler(
        self,
        source: WebhookSource,
        event_type: str,
        handler: Callable,
    ):
        """Register a custom event handler."""
        webhook_handler = self._handlers.get(source)
        if webhook_handler:
            webhook_handler.register_handler(event_type, handler)

    async def replay_failed(
        self,
        event_id: str,
    ) -> Dict[str, Any]:
        """Replay a failed event."""
        # Find the event
        event = next(
            (e for e in self._replay.get_failed_events() if e.id == event_id),
            None
        )

        if not event:
            return {"success": False, "error": "Event not found"}

        handler = self._handlers.get(event.source)
        if not handler:
            return {"success": False, "error": "No handler for source"}

        return await self._replay.replay_event(event_id, handler)

    def get_events(
        self,
        source: Optional[WebhookSource] = None,
        event_type: Optional[str] = None,
        limit: int = 100,
    ) -> List[WebhookEvent]:
        """Get received events."""
        events = self._events

        if source:
            events = [e for e in events if e.source == source]

        if event_type:
            events = [e for e in events if e.event_type == event_type]

        return events[-limit:]

    def get_stats(self) -> Dict[str, Any]:
        """Get receiver statistics."""
        return {
            **self._stats,
            "events_stored": len(self._events),
            "failed_pending": len(self._replay.get_failed_events()),
        }

    def transform_event(self, event: WebhookEvent) -> Dict[str, Any]:
        """Transform event to normalized format."""
        return self._transformer.transform(event)

    def simulate_event(
        self,
        source: WebhookSource,
        event_type: str,
        payload_overrides: Optional[Dict[str, Any]] = None,
    ) -> WebhookEvent:
        """Create a simulated event for testing."""
        return self._simulator.create_event(source, event_type, payload_overrides)

    @property
    def verifier(self) -> SignatureVerifier:
        """Get signature verifier."""
        return self._verifier

    @property
    def router(self) -> EventRouter:
        """Get event router."""
        return self._router

    @property
    def replay(self) -> WebhookReplay:
        """Get replay manager."""
        return self._replay

    @property
    def transformer(self) -> WebhookTransformer:
        """Get transformer."""
        return self._transformer

    @property
    def simulator(self) -> WebhookSimulator:
        """Get simulator."""
        return self._simulator


# Global webhook receiver instance
webhook_receiver = WebhookReceiver()
