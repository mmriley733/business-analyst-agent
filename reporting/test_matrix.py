#!/usr/bin/env python3
"""
Test Matrix Integration

Test registration, authentication, and reporting to Matrix server.
"""

import asyncio
import uuid
from datetime import datetime
from dataclasses import dataclass, field
from typing import Dict, Optional, Any
import aiohttp


@dataclass
class MatrixConfig:
    """Matrix server configuration."""
    homeserver_url: str = "https://matrix.themultiverse.school"
    registration_token: str = "multiversemultiswarm"
    user_id: Optional[str] = None
    access_token: Optional[str] = None
    device_id: Optional[str] = None
    display_name: str = "Business Analyst Agent"


class MatrixError(Exception):
    """Matrix API error."""
    def __init__(self, message: str, status_code: int = 0):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class MatrixTestClient:
    """Simplified Matrix client for testing."""

    def __init__(self, config: MatrixConfig):
        self.config = config
        self.session: Optional[aiohttp.ClientSession] = None
        self.transaction_id = 0

    async def _get_session(self) -> aiohttp.ClientSession:
        if self.session is None or self.session.closed:
            # Create connector with SSL context for certificate verification
            import ssl
            import certifi
            ssl_context = ssl.create_default_context(cafile=certifi.where())
            connector = aiohttp.TCPConnector(ssl=ssl_context)
            self.session = aiohttp.ClientSession(connector=connector)
        return self.session

    async def close(self):
        if self.session and not self.session.closed:
            await self.session.close()

    async def _request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict] = None,
        params: Optional[Dict] = None,
        auth: bool = True
    ) -> Dict[str, Any]:
        session = await self._get_session()
        url = f"{self.config.homeserver_url}/_matrix/client/v3{endpoint}"

        headers = {"Content-Type": "application/json"}
        if auth and self.config.access_token:
            headers["Authorization"] = f"Bearer {self.config.access_token}"

        async with session.request(
            method, url, json=data, params=params, headers=headers
        ) as response:
            result = await response.json()
            if response.status >= 400:
                error_msg = result.get("error", "Unknown error")
                error_code = result.get("errcode", "M_UNKNOWN")
                raise MatrixError(f"{error_code}: {error_msg}", response.status)
            return result

    async def register(self, username: str, password: str) -> Dict[str, Any]:
        """Register with token-based auth using UIA flow."""
        session = await self._get_session()
        url = f"{self.config.homeserver_url}/_matrix/client/v3/register"

        # Step 1: Get session ID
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
            "initial_device_display_name": self.config.display_name,
        }

        async with session.post(url, json=reg_data, headers={"Content-Type": "application/json"}) as resp:
            data = await resp.json()
            if resp.status == 200:
                # Registration complete in one step
                self.config.user_id = data.get("user_id")
                self.config.access_token = data.get("access_token")
                self.config.device_id = data.get("device_id")
                return data

        # Step 3: Complete with dummy auth
        reg_data = {
            "username": username,
            "password": password,
            "auth": {
                "type": "m.login.dummy",
                "session": session_id,
            },
            "initial_device_display_name": self.config.display_name,
        }

        async with session.post(url, json=reg_data, headers={"Content-Type": "application/json"}) as resp:
            data = await resp.json()
            if resp.status != 200:
                raise MatrixError(data.get("error", "Registration failed"), resp.status)

            self.config.user_id = data.get("user_id")
            self.config.access_token = data.get("access_token")
            self.config.device_id = data.get("device_id")
            return data

    async def login(self, username: str, password: str) -> Dict[str, Any]:
        """Login with password."""
        login_data = {
            "type": "m.login.password",
            "identifier": {"type": "m.id.user", "user": username},
            "password": password,
            "initial_device_display_name": self.config.display_name,
        }

        result = await self._request("POST", "/login", data=login_data, auth=False)
        self.config.user_id = result.get("user_id")
        self.config.access_token = result.get("access_token")
        self.config.device_id = result.get("device_id")
        return result

    async def whoami(self) -> Dict[str, Any]:
        return await self._request("GET", "/account/whoami")

    async def get_joined_rooms(self) -> list:
        result = await self._request("GET", "/joined_rooms")
        return result.get("joined_rooms", [])

    async def join_room(self, room_id_or_alias: str) -> Dict[str, Any]:
        return await self._request("POST", f"/join/{room_id_or_alias}")

    async def send_message(self, room_id: str, message: str) -> str:
        self.transaction_id += 1
        txn_id = f"txn_{self.transaction_id}_{int(datetime.now().timestamp() * 1000)}"

        message_data = {
            "msgtype": "m.text",
            "body": message,
        }

        result = await self._request(
            "PUT",
            f"/rooms/{room_id}/send/m.room.message/{txn_id}",
            data=message_data
        )
        return result.get("event_id", "")

    async def send_markdown(self, room_id: str, markdown: str) -> str:
        """Send markdown message with HTML formatting."""
        self.transaction_id += 1
        txn_id = f"txn_{self.transaction_id}_{int(datetime.now().timestamp() * 1000)}"

        # Simple markdown to HTML
        html = markdown
        import re
        html = re.sub(r'^### (.+)$', r'<h3>\1</h3>', html, flags=re.MULTILINE)
        html = re.sub(r'^## (.+)$', r'<h2>\1</h2>', html, flags=re.MULTILINE)
        html = re.sub(r'^# (.+)$', r'<h1>\1</h1>', html, flags=re.MULTILINE)
        html = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html)
        html = re.sub(r'\*(.+?)\*', r'<em>\1</em>', html)
        html = re.sub(r'^- (.+)$', r'<li>\1</li>', html, flags=re.MULTILINE)

        message_data = {
            "msgtype": "m.text",
            "body": markdown,
            "format": "org.matrix.custom.html",
            "formatted_body": html,
        }

        result = await self._request(
            "PUT",
            f"/rooms/{room_id}/send/m.room.message/{txn_id}",
            data=message_data
        )
        return result.get("event_id", "")


async def test_matrix_connection():
    """Test Matrix server connection and registration."""

    print("=" * 60)
    print("Matrix Integration Test")
    print("=" * 60)

    config = MatrixConfig()
    client = MatrixTestClient(config)

    try:
        # Generate unique username
        agent_id = uuid.uuid4().hex[:8]
        username = f"ba_agent_{agent_id}"
        password = f"agent_pass_{uuid.uuid4().hex[:16]}"

        print(f"\n1. Registering user '{username}'...")
        try:
            result = await client.register(username, password)
            print(f"   SUCCESS! Registered as: {result.get('user_id')}")
            print(f"   Device ID: {result.get('device_id')}")
        except MatrixError as e:
            print(f"   Registration failed: {e}")
            if "M_USER_IN_USE" in str(e):
                print("   User already exists, trying login...")
                try:
                    result = await client.login(username, password)
                    print(f"   Logged in as: {result.get('user_id')}")
                except MatrixError as e2:
                    print(f"   Login failed: {e2}")
                    return None
            else:
                return None

        print(f"\n2. Verifying authentication...")
        whoami = await client.whoami()
        print(f"   Authenticated as: {whoami.get('user_id')}")

        print(f"\n3. Getting joined rooms...")
        rooms = await client.get_joined_rooms()
        print(f"   Currently in {len(rooms)} rooms")

        # Return credentials for use
        return {
            "username": username,
            "password": password,
            "user_id": client.config.user_id,
            "access_token": client.config.access_token,
            "device_id": client.config.device_id,
        }

    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        return None

    finally:
        await client.close()


async def test_join_and_send(credentials: dict, room_alias: str):
    """Test joining a room and sending a message."""

    print("\n" + "=" * 60)
    print("Room Join and Message Test")
    print("=" * 60)

    config = MatrixConfig(
        access_token=credentials["access_token"],
        user_id=credentials["user_id"],
    )
    client = MatrixTestClient(config)

    try:
        print(f"\n1. Joining room: {room_alias}")
        try:
            result = await client.join_room(room_alias)
            room_id = result.get("room_id", room_alias)
            print(f"   Joined room: {room_id}")
        except MatrixError as e:
            print(f"   Join failed: {e}")
            return False

        print(f"\n2. Sending test message...")
        test_message = f"""# Business Analyst Agent - Status Report

**Agent ID:** {credentials['user_id']}
**Timestamp:** {datetime.now().isoformat()}

## Milestone Report

This is a test report from the Business Analyst Agent system.

### Project Status
- Project Completion: Ready
- Workflow Execution: Active
- Business Value: Tracking
- Integration: Complete

---
*Report generated automatically by BA Agent*
"""
        try:
            event_id = await client.send_markdown(room_id, test_message)
            print(f"   Message sent! Event ID: {event_id}")
            return True
        except MatrixError as e:
            print(f"   Send failed: {e}")
            return False

    finally:
        await client.close()


async def main():
    """Run Matrix integration tests."""
    print("\nStarting Matrix integration tests...\n")

    # Test 1: Register/Login
    credentials = await test_matrix_connection()

    if credentials:
        print("\n" + "=" * 60)
        print("Registration/Login successful!")
        print("=" * 60)
        print(f"\nCredentials:")
        print(f"  User ID: {credentials['user_id']}")
        print(f"  Username: {credentials['username']}")

        # Note: To send to a specific room, you would call:
        # await test_join_and_send(credentials, "#your-room:matrix.themultiverse.school")

        print("\n" + "=" * 60)
        print("To send reports to a room, provide the room alias.")
        print("Example: #reports:matrix.themultiverse.school")
        print("=" * 60)

    else:
        print("\n" + "=" * 60)
        print("Test failed - could not authenticate")
        print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
