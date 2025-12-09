#!/usr/bin/env python3
"""Send update to Matrix room."""

import asyncio
import uuid
from datetime import datetime
from dataclasses import dataclass
from typing import Dict, Optional, Any
import aiohttp
import ssl
import certifi


@dataclass
class MatrixConfig:
    homeserver_url: str = "https://matrix.themultiverse.school"
    registration_token: str = "multiversemultiswarm"
    user_id: Optional[str] = None
    access_token: Optional[str] = None
    device_id: Optional[str] = None
    display_name: str = "Business Analyst Agent"


class MatrixClient:
    def __init__(self, config: MatrixConfig):
        self.config = config
        self.session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self.session is None or self.session.closed:
            ssl_context = ssl.create_default_context(cafile=certifi.where())
            connector = aiohttp.TCPConnector(ssl=ssl_context)
            self.session = aiohttp.ClientSession(connector=connector)
        return self.session

    async def close(self):
        if self.session and not self.session.closed:
            await self.session.close()

    async def register(self, username: str, password: str) -> Dict[str, Any]:
        session = await self._get_session()
        url = f"{self.config.homeserver_url}/_matrix/client/v3/register"

        # Get session
        async with session.post(url, json={}, headers={"Content-Type": "application/json"}) as resp:
            data = await resp.json()
            session_id = data.get("session")

        # Submit token
        reg_data = {
            "username": username,
            "password": password,
            "auth": {"type": "m.login.registration_token", "token": self.config.registration_token, "session": session_id},
            "initial_device_display_name": self.config.display_name,
        }
        async with session.post(url, json=reg_data, headers={"Content-Type": "application/json"}) as resp:
            data = await resp.json()
            if resp.status == 200:
                self.config.user_id = data.get("user_id")
                self.config.access_token = data.get("access_token")
                return data

        # Complete with dummy
        reg_data["auth"] = {"type": "m.login.dummy", "session": session_id}
        async with session.post(url, json=reg_data, headers={"Content-Type": "application/json"}) as resp:
            data = await resp.json()
            self.config.user_id = data.get("user_id")
            self.config.access_token = data.get("access_token")
            return data

    async def login(self, username: str, password: str) -> Dict[str, Any]:
        session = await self._get_session()
        url = f"{self.config.homeserver_url}/_matrix/client/v3/login"
        login_data = {
            "type": "m.login.password",
            "identifier": {"type": "m.id.user", "user": username},
            "password": password,
            "initial_device_display_name": self.config.display_name,
        }
        async with session.post(url, json=login_data, headers={"Content-Type": "application/json"}) as resp:
            data = await resp.json()
            if resp.status == 200:
                self.config.user_id = data.get("user_id")
                self.config.access_token = data.get("access_token")
            return data

    async def join_room(self, room_alias: str) -> str:
        session = await self._get_session()
        url = f"{self.config.homeserver_url}/_matrix/client/v3/join/{room_alias}"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config.access_token}"
        }
        async with session.post(url, json={}, headers=headers) as resp:
            data = await resp.json()
            print(f"Join response: {resp.status} - {data}")
            return data.get("room_id", "")

    async def send_markdown(self, room_id: str, markdown: str) -> str:
        session = await self._get_session()
        txn_id = f"txn_{int(datetime.now().timestamp() * 1000)}"
        url = f"{self.config.homeserver_url}/_matrix/client/v3/rooms/{room_id}/send/m.room.message/{txn_id}"

        # Convert markdown to HTML
        import re
        html = markdown
        html = re.sub(r'^### (.+)$', r'<h3>\1</h3>', html, flags=re.MULTILINE)
        html = re.sub(r'^## (.+)$', r'<h2>\1</h2>', html, flags=re.MULTILINE)
        html = re.sub(r'^# (.+)$', r'<h1>\1</h1>', html, flags=re.MULTILINE)
        html = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html)
        html = re.sub(r'^- (.+)$', r'<li>\1</li>', html, flags=re.MULTILINE)

        message_data = {
            "msgtype": "m.text",
            "body": markdown,
            "format": "org.matrix.custom.html",
            "formatted_body": html,
        }

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config.access_token}"
        }

        async with session.put(url, json=message_data, headers=headers) as resp:
            data = await resp.json()
            print(f"Send response: {resp.status} - {data}")
            return data.get("event_id", "")


async def main():
    print("=" * 60)
    print("Sending Update to Matrix")
    print("=" * 60)

    config = MatrixConfig(display_name="BA Agent - Project Reporter")
    client = MatrixClient(config)

    try:
        # Register new agent
        agent_id = uuid.uuid4().hex[:6]
        username = f"ba_reporter_{agent_id}"
        password = f"reporter_pass_{uuid.uuid4().hex[:16]}"

        print(f"\n1. Registering as '{username}'...")
        await client.register(username, password)
        print(f"   Registered: {client.config.user_id}")

        # Join the room
        print(f"\n2. Joining #agentic-sdlc room...")
        room_alias = "#agentic-sdlc:themultiverse.school"
        room_id = await client.join_room(room_alias)
        print(f"   Joined room: {room_id}")

        if not room_id:
            # Try URL encoded
            import urllib.parse
            encoded_alias = urllib.parse.quote(room_alias)
            room_id = await client.join_room(encoded_alias)
            print(f"   Retry joined: {room_id}")

        if room_id:
            # Send the update
            print(f"\n3. Sending update for Megan R...")

            update_message = f"""# Business Analyst Agent - Milestone Report

**To:** Megan R
**From:** BA Agent System
**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}

---

## Project Status Update

### Batch 13 Implementation Complete

The following phases have been successfully implemented:

- **Phase 13.1:** Specialist Domain Agents (SRE, QA Engineer, Technical Writer)
- **Phase 13.2:** Third-Party Integrations (Jira, GitHub Advanced, Datadog, NATS)
- **Phase 13.3:** Execution Intelligence (Analytics, Cost Tracking, Predictions)
- **Phase 13.4:** Reliability Engineering (Chaos, Circuit Breaker, Bulkhead, Fault Tolerance)
- **Phase 13.5:** Supply Chain Security (SBOM, Vulnerability Scanning, Dependency Analysis)
- **Phase 13.6:** Privacy & Data Governance (GDPR, Consent Management, Data Lineage)
- **Phase 13.7:** Developer Experience (Testing Framework, Scaffolding CLI, Debugging Tools)
- **Phase 13.8:** Frontend Polish (Dark Mode, Mobile Navigation, Accessibility)

### Milestone Reporting System

New reporting infrastructure deployed:
- **Milestone Tracking:** 4 categories (Project, Workflow, Business Value, Integration)
- **External Reporting:** Matrix integration for milestone notifications
- **Report Formats:** Markdown, HTML, JSON, Plain Text

### External Report Triggers

Reports are automatically generated at these milestones:
1. Project Completion
2. Workflow Tasks Completed
3. Full Delivery
4. Integration Complete

---

*This report was automatically generated by the Business Analyst Agent system.*
"""

            event_id = await client.send_markdown(room_id, update_message)
            print(f"   Message sent! Event ID: {event_id}")
        else:
            print("   Could not join room")

    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()

    finally:
        await client.close()

    print("\n" + "=" * 60)
    print("Done!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
