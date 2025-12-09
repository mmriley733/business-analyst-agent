"""
Matrix Client Integration

Connect to Matrix homeserver for external milestone reporting.
Supports registration, authentication, room management, and message sending.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime
import asyncio
import aiohttp
import json
import hashlib
import hmac


@dataclass
class MatrixConfig:
    """Matrix server configuration."""
    homeserver_url: str = "https://matrix.themultiverse.school"
    registration_token: str = "multiversemultiswarm"
    user_id: Optional[str] = None
    access_token: Optional[str] = None
    device_id: Optional[str] = None
    display_name: str = "Business Analyst Agent"

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary (excluding sensitive data)."""
        return {
            "homeserver_url": self.homeserver_url,
            "user_id": self.user_id,
            "device_id": self.device_id,
            "display_name": self.display_name,
        }


@dataclass
class MatrixRoom:
    """Matrix room information."""
    room_id: str
    name: Optional[str] = None
    alias: Optional[str] = None
    topic: Optional[str] = None
    joined: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "room_id": self.room_id,
            "name": self.name,
            "alias": self.alias,
            "topic": self.topic,
            "joined": self.joined,
        }


@dataclass
class MatrixMessage:
    """Matrix message."""
    event_id: str
    room_id: str
    sender: str
    content: str
    timestamp: datetime
    msg_type: str = "m.text"

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "event_id": self.event_id,
            "room_id": self.room_id,
            "sender": self.sender,
            "content": self.content,
            "timestamp": self.timestamp.isoformat(),
            "msg_type": self.msg_type,
        }


class MatrixReporter:
    """
    Matrix client for reporting milestones.

    Handles registration, authentication, room management,
    and sending formatted reports to Matrix rooms.
    """

    def __init__(self, config: Optional[MatrixConfig] = None):
        self.config = config or MatrixConfig()
        self.session: Optional[aiohttp.ClientSession] = None
        self.rooms: Dict[str, MatrixRoom] = {}
        self.transaction_id = 0

    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create HTTP session."""
        if self.session is None or self.session.closed:
            import ssl
            import certifi
            ssl_context = ssl.create_default_context(cafile=certifi.where())
            connector = aiohttp.TCPConnector(ssl=ssl_context)
            self.session = aiohttp.ClientSession(connector=connector)
        return self.session

    async def close(self) -> None:
        """Close the HTTP session."""
        if self.session and not self.session.closed:
            await self.session.close()

    def _get_next_txn_id(self) -> str:
        """Get next transaction ID."""
        self.transaction_id += 1
        return f"txn_{self.transaction_id}_{int(datetime.now().timestamp() * 1000)}"

    async def _request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict] = None,
        params: Optional[Dict] = None,
        auth: bool = True
    ) -> Dict[str, Any]:
        """Make API request to Matrix homeserver."""
        session = await self._get_session()
        url = f"{self.config.homeserver_url}/_matrix/client/v3{endpoint}"

        headers = {"Content-Type": "application/json"}
        if auth and self.config.access_token:
            headers["Authorization"] = f"Bearer {self.config.access_token}"

        async with session.request(
            method,
            url,
            json=data,
            params=params,
            headers=headers
        ) as response:
            result = await response.json()

            if response.status >= 400:
                error_msg = result.get("error", "Unknown error")
                error_code = result.get("errcode", "M_UNKNOWN")
                raise MatrixError(f"{error_code}: {error_msg}", response.status)

            return result

    # Registration and Authentication

    async def check_registration_available(self, username: str) -> bool:
        """Check if username is available."""
        try:
            await self._request(
                "GET",
                f"/register/available",
                params={"username": username},
                auth=False
            )
            return True
        except MatrixError as e:
            if "M_USER_IN_USE" in str(e):
                return False
            raise

    async def register(
        self,
        username: str,
        password: str,
        display_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Register a new user with registration token.

        Uses the token-based registration flow with UIA.
        """
        session = await self._get_session()
        url = f"{self.config.homeserver_url}/_matrix/client/v3/register"

        # Step 1: Get session ID from registration flows
        async with session.post(url, json={}, headers={"Content-Type": "application/json"}) as resp:
            data = await resp.json()
            session_id = data.get("session")

        if not session_id:
            raise MatrixError("Could not get UIA session", 400)

        # Step 2: Submit registration token
        reg_data = {
            "username": username,
            "password": password,
            "auth": {
                "type": "m.login.registration_token",
                "token": self.config.registration_token,
                "session": session_id,
            },
            "initial_device_display_name": display_name or self.config.display_name,
        }

        async with session.post(url, json=reg_data, headers={"Content-Type": "application/json"}) as resp:
            data = await resp.json()
            if resp.status == 200:
                self.config.user_id = data.get("user_id")
                self.config.access_token = data.get("access_token")
                self.config.device_id = data.get("device_id")
                return data

        # Step 3: Complete with dummy auth (required by some servers)
        reg_data = {
            "username": username,
            "password": password,
            "auth": {
                "type": "m.login.dummy",
                "session": session_id,
            },
            "initial_device_display_name": display_name or self.config.display_name,
        }

        async with session.post(url, json=reg_data, headers={"Content-Type": "application/json"}) as resp:
            data = await resp.json()
            if resp.status != 200:
                raise MatrixError(data.get("error", "Registration failed"), resp.status)

            self.config.user_id = data.get("user_id")
            self.config.access_token = data.get("access_token")
            self.config.device_id = data.get("device_id")

            # Set display name if provided
            if display_name:
                try:
                    await self.set_display_name(display_name)
                except Exception:
                    pass

            return data

    async def login(
        self,
        username: str,
        password: str,
        device_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """Login with username and password."""
        login_data = {
            "type": "m.login.password",
            "identifier": {
                "type": "m.id.user",
                "user": username,
            },
            "password": password,
            "initial_device_display_name": device_name or self.config.display_name,
        }

        result = await self._request(
            "POST",
            "/login",
            data=login_data,
            auth=False
        )

        self.config.user_id = result.get("user_id")
        self.config.access_token = result.get("access_token")
        self.config.device_id = result.get("device_id")

        return result

    async def logout(self) -> None:
        """Logout and invalidate access token."""
        await self._request("POST", "/logout")
        self.config.access_token = None
        self.config.device_id = None

    async def whoami(self) -> Dict[str, Any]:
        """Get current user information."""
        return await self._request("GET", "/account/whoami")

    # Profile Management

    async def set_display_name(self, display_name: str) -> None:
        """Set user display name."""
        if not self.config.user_id:
            raise MatrixError("Not logged in", 401)

        await self._request(
            "PUT",
            f"/profile/{self.config.user_id}/displayname",
            data={"displayname": display_name}
        )
        self.config.display_name = display_name

    async def get_display_name(self, user_id: Optional[str] = None) -> str:
        """Get user display name."""
        user_id = user_id or self.config.user_id
        if not user_id:
            raise MatrixError("No user ID", 400)

        result = await self._request(
            "GET",
            f"/profile/{user_id}/displayname"
        )
        return result.get("displayname", "")

    # Room Management

    async def join_room(self, room_id_or_alias: str) -> MatrixRoom:
        """Join a room by ID or alias."""
        result = await self._request(
            "POST",
            f"/join/{room_id_or_alias}"
        )

        room_id = result.get("room_id", room_id_or_alias)
        room = MatrixRoom(
            room_id=room_id,
            alias=room_id_or_alias if room_id_or_alias.startswith("#") else None,
            joined=True
        )
        self.rooms[room_id] = room

        # Try to get room name
        try:
            state = await self.get_room_state(room_id, "m.room.name")
            room.name = state.get("name")
        except MatrixError:
            pass

        return room

    async def leave_room(self, room_id: str) -> None:
        """Leave a room."""
        await self._request("POST", f"/rooms/{room_id}/leave")
        if room_id in self.rooms:
            self.rooms[room_id].joined = False

    async def get_joined_rooms(self) -> List[str]:
        """Get list of joined room IDs."""
        result = await self._request("GET", "/joined_rooms")
        return result.get("joined_rooms", [])

    async def get_room_state(
        self,
        room_id: str,
        event_type: str,
        state_key: str = ""
    ) -> Dict[str, Any]:
        """Get room state event."""
        endpoint = f"/rooms/{room_id}/state/{event_type}"
        if state_key:
            endpoint += f"/{state_key}"
        return await self._request("GET", endpoint)

    async def create_room(
        self,
        name: Optional[str] = None,
        topic: Optional[str] = None,
        alias: Optional[str] = None,
        is_public: bool = False,
        invite: Optional[List[str]] = None
    ) -> MatrixRoom:
        """Create a new room."""
        room_data: Dict[str, Any] = {
            "visibility": "public" if is_public else "private",
            "preset": "public_chat" if is_public else "private_chat",
        }

        if name:
            room_data["name"] = name
        if topic:
            room_data["topic"] = topic
        if alias:
            room_data["room_alias_name"] = alias
        if invite:
            room_data["invite"] = invite

        result = await self._request("POST", "/createRoom", data=room_data)

        room = MatrixRoom(
            room_id=result["room_id"],
            name=name,
            alias=f"#{alias}:{self.config.homeserver_url.split('//')[1]}" if alias else None,
            topic=topic,
            joined=True
        )
        self.rooms[room.room_id] = room

        return room

    # Messaging

    async def send_message(
        self,
        room_id: str,
        content: str,
        msg_type: str = "m.text",
        formatted: bool = False,
        format_type: str = "org.matrix.custom.html"
    ) -> str:
        """Send a text message to a room."""
        txn_id = self._get_next_txn_id()

        message_data: Dict[str, Any] = {
            "msgtype": msg_type,
            "body": content,
        }

        if formatted:
            message_data["format"] = format_type
            message_data["formatted_body"] = content

        result = await self._request(
            "PUT",
            f"/rooms/{room_id}/send/m.room.message/{txn_id}",
            data=message_data
        )

        return result.get("event_id", "")

    async def send_markdown(self, room_id: str, markdown: str) -> str:
        """Send a markdown-formatted message."""
        # Convert markdown to HTML for Matrix
        html = self._markdown_to_html(markdown)

        message_data = {
            "msgtype": "m.text",
            "body": markdown,  # Plain text fallback
            "format": "org.matrix.custom.html",
            "formatted_body": html,
        }

        txn_id = self._get_next_txn_id()
        result = await self._request(
            "PUT",
            f"/rooms/{room_id}/send/m.room.message/{txn_id}",
            data=message_data
        )

        return result.get("event_id", "")

    async def send_notice(self, room_id: str, content: str) -> str:
        """Send a notice (bot message) to a room."""
        return await self.send_message(room_id, content, msg_type="m.notice")

    async def send_report(
        self,
        room_id: str,
        report: Any,  # BaseReport from reports.py
        format_type: str = "markdown"
    ) -> str:
        """Send a formatted report to a room."""
        if format_type == "markdown":
            content = report.to_markdown()
            return await self.send_markdown(room_id, content)
        elif format_type == "html":
            content = report.to_html()
            return await self.send_message(
                room_id,
                report.to_plain_text(),  # Fallback
                formatted=True
            )
        else:
            content = report.to_plain_text()
            return await self.send_notice(room_id, content)

    # Sync and Events

    async def sync(
        self,
        since: Optional[str] = None,
        timeout: int = 30000,
        filter_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Sync with server to get latest events."""
        params: Dict[str, Any] = {"timeout": timeout}
        if since:
            params["since"] = since
        if filter_id:
            params["filter"] = filter_id

        return await self._request("GET", "/sync", params=params)

    async def get_room_messages(
        self,
        room_id: str,
        limit: int = 10,
        direction: str = "b"  # b = backwards, f = forwards
    ) -> List[MatrixMessage]:
        """Get recent messages from a room."""
        # First get the room's end token
        result = await self._request(
            "GET",
            f"/rooms/{room_id}/messages",
            params={"dir": direction, "limit": limit}
        )

        messages = []
        for event in result.get("chunk", []):
            if event.get("type") == "m.room.message":
                content = event.get("content", {})
                messages.append(MatrixMessage(
                    event_id=event.get("event_id", ""),
                    room_id=room_id,
                    sender=event.get("sender", ""),
                    content=content.get("body", ""),
                    timestamp=datetime.fromtimestamp(
                        event.get("origin_server_ts", 0) / 1000
                    ),
                    msg_type=content.get("msgtype", "m.text")
                ))

        return messages

    # Helper Methods

    def _markdown_to_html(self, markdown: str) -> str:
        """Convert markdown to HTML for Matrix."""
        # Simple markdown to HTML conversion
        import re

        html = markdown

        # Headers
        html = re.sub(r'^### (.+)$', r'<h3>\1</h3>', html, flags=re.MULTILINE)
        html = re.sub(r'^## (.+)$', r'<h2>\1</h2>', html, flags=re.MULTILINE)
        html = re.sub(r'^# (.+)$', r'<h1>\1</h1>', html, flags=re.MULTILINE)

        # Bold and italic
        html = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html)
        html = re.sub(r'\*(.+?)\*', r'<em>\1</em>', html)

        # Code blocks
        html = re.sub(r'```(\w*)\n([\s\S]*?)```', r'<pre><code>\2</code></pre>', html)
        html = re.sub(r'`(.+?)`', r'<code>\1</code>', html)

        # Lists
        html = re.sub(r'^- (.+)$', r'<li>\1</li>', html, flags=re.MULTILINE)
        html = re.sub(r'(<li>.*</li>\n?)+', r'<ul>\g<0></ul>', html)

        # Line breaks
        html = re.sub(r'\n\n', r'<br/><br/>', html)

        # Horizontal rules
        html = re.sub(r'^---$', r'<hr/>', html, flags=re.MULTILINE)

        return html

    def is_authenticated(self) -> bool:
        """Check if client is authenticated."""
        return self.config.access_token is not None

    def get_status(self) -> Dict[str, Any]:
        """Get client status."""
        return {
            "authenticated": self.is_authenticated(),
            "user_id": self.config.user_id,
            "homeserver": self.config.homeserver_url,
            "rooms_joined": len([r for r in self.rooms.values() if r.joined]),
        }


class MatrixError(Exception):
    """Matrix API error."""

    def __init__(self, message: str, status_code: int = 0):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


# Convenience function for quick reporting
async def report_to_matrix(
    room_id_or_alias: str,
    report: Any,
    config: Optional[MatrixConfig] = None,
    username: Optional[str] = None,
    password: Optional[str] = None,
) -> str:
    """
    Quick function to send a report to Matrix.

    Handles authentication and room joining automatically.
    """
    client = MatrixReporter(config)

    try:
        # Login if credentials provided
        if username and password:
            await client.login(username, password)
        elif not client.is_authenticated():
            raise MatrixError("Not authenticated and no credentials provided", 401)

        # Join room
        room = await client.join_room(room_id_or_alias)

        # Send report
        event_id = await client.send_report(room.room_id, report)

        return event_id

    finally:
        await client.close()
