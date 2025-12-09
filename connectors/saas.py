"""
SaaS Connectors

Connectors for popular SaaS platforms.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime
import aiohttp
import json

from .base import Connector, ConnectorConfig, ConnectorStatus, AuthType


@dataclass
class OAuthConfig(ConnectorConfig):
    """Configuration for OAuth-based connectors."""
    client_id: str = ""
    client_secret: str = ""
    access_token: str = ""
    refresh_token: str = ""
    token_expires_at: Optional[datetime] = None
    scopes: List[str] = field(default_factory=list)


class SalesforceConnector(Connector):
    """Salesforce CRM connector."""

    BASE_URL = "https://login.salesforce.com"

    def __init__(self, config: OAuthConfig):
        super().__init__(config)
        self._session: Optional[aiohttp.ClientSession] = None
        self._instance_url: str = ""

    async def connect(self) -> bool:
        """Connect to Salesforce."""
        try:
            self.status = ConnectorStatus.CONNECTING
            self._session = aiohttp.ClientSession()

            # Authenticate
            if self.config.refresh_token:
                await self._refresh_access_token()
            elif self.config.credentials.get("username"):
                await self._password_authenticate()
            else:
                raise ValueError("No authentication credentials provided")

            self.status = ConnectorStatus.CONNECTED
            self._connected_at = datetime.now()
            return True

        except Exception as e:
            self.status = ConnectorStatus.ERROR
            self.metrics.last_error = str(e)
            return False

    async def disconnect(self) -> None:
        """Disconnect from Salesforce."""
        if self._session:
            await self._session.close()
        self.status = ConnectorStatus.DISCONNECTED

    async def health_check(self) -> bool:
        """Check Salesforce connection."""
        try:
            await self.query("SELECT Id FROM Account LIMIT 1")
            return True
        except Exception:
            return False

    async def query(self, soql: str) -> List[Dict[str, Any]]:
        """Execute a SOQL query."""
        await self.ensure_connected()

        url = f"{self._instance_url}/services/data/v58.0/query"
        params = {"q": soql}

        async with self._session.get(
            url,
            params=params,
            headers=self._get_headers()
        ) as response:
            data = await response.json()
            return data.get("records", [])

    async def create(
        self,
        sobject: str,
        data: Dict[str, Any]
    ) -> str:
        """Create a Salesforce record."""
        await self.ensure_connected()

        url = f"{self._instance_url}/services/data/v58.0/sobjects/{sobject}"

        async with self._session.post(
            url,
            json=data,
            headers=self._get_headers()
        ) as response:
            result = await response.json()
            return result.get("id", "")

    async def update(
        self,
        sobject: str,
        record_id: str,
        data: Dict[str, Any]
    ) -> bool:
        """Update a Salesforce record."""
        await self.ensure_connected()

        url = f"{self._instance_url}/services/data/v58.0/sobjects/{sobject}/{record_id}"

        async with self._session.patch(
            url,
            json=data,
            headers=self._get_headers()
        ) as response:
            return response.status == 204

    async def delete(self, sobject: str, record_id: str) -> bool:
        """Delete a Salesforce record."""
        await self.ensure_connected()

        url = f"{self._instance_url}/services/data/v58.0/sobjects/{sobject}/{record_id}"

        async with self._session.delete(
            url,
            headers=self._get_headers()
        ) as response:
            return response.status == 204

    async def get(self, sobject: str, record_id: str) -> Optional[Dict[str, Any]]:
        """Get a Salesforce record by ID."""
        await self.ensure_connected()

        url = f"{self._instance_url}/services/data/v58.0/sobjects/{sobject}/{record_id}"

        async with self._session.get(
            url,
            headers=self._get_headers()
        ) as response:
            if response.status == 200:
                return await response.json()
            return None

    async def _password_authenticate(self) -> None:
        """Authenticate using username/password."""
        data = {
            "grant_type": "password",
            "client_id": self.config.client_id,
            "client_secret": self.config.client_secret,
            "username": self.config.credentials["username"],
            "password": self.config.credentials["password"],
        }

        async with self._session.post(
            f"{self.BASE_URL}/services/oauth2/token",
            data=data
        ) as response:
            result = await response.json()
            self.config.access_token = result["access_token"]
            self._instance_url = result["instance_url"]

    async def _refresh_access_token(self) -> None:
        """Refresh the access token."""
        data = {
            "grant_type": "refresh_token",
            "client_id": self.config.client_id,
            "client_secret": self.config.client_secret,
            "refresh_token": self.config.refresh_token,
        }

        async with self._session.post(
            f"{self.BASE_URL}/services/oauth2/token",
            data=data
        ) as response:
            result = await response.json()
            self.config.access_token = result["access_token"]
            self._instance_url = result["instance_url"]

    def _get_headers(self) -> Dict[str, str]:
        """Get request headers."""
        return {
            "Authorization": f"Bearer {self.config.access_token}",
            "Content-Type": "application/json",
        }


class HubSpotConnector(Connector):
    """HubSpot CRM connector."""

    BASE_URL = "https://api.hubapi.com"

    def __init__(self, config: ConnectorConfig):
        super().__init__(config)
        self._session: Optional[aiohttp.ClientSession] = None

    async def connect(self) -> bool:
        """Connect to HubSpot."""
        try:
            self.status = ConnectorStatus.CONNECTING
            self._session = aiohttp.ClientSession()

            # Verify API key
            await self.health_check()

            self.status = ConnectorStatus.CONNECTED
            self._connected_at = datetime.now()
            return True

        except Exception as e:
            self.status = ConnectorStatus.ERROR
            self.metrics.last_error = str(e)
            return False

    async def disconnect(self) -> None:
        """Disconnect from HubSpot."""
        if self._session:
            await self._session.close()
        self.status = ConnectorStatus.DISCONNECTED

    async def health_check(self) -> bool:
        """Check HubSpot connection."""
        try:
            async with self._session.get(
                f"{self.BASE_URL}/crm/v3/objects/contacts",
                headers=self._get_headers(),
                params={"limit": 1}
            ) as response:
                return response.status == 200
        except Exception:
            return False

    async def get_contacts(
        self,
        limit: int = 100,
        properties: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """Get contacts."""
        await self.ensure_connected()

        params = {"limit": limit}
        if properties:
            params["properties"] = ",".join(properties)

        async with self._session.get(
            f"{self.BASE_URL}/crm/v3/objects/contacts",
            headers=self._get_headers(),
            params=params
        ) as response:
            data = await response.json()
            return data.get("results", [])

    async def create_contact(self, data: Dict[str, Any]) -> str:
        """Create a contact."""
        await self.ensure_connected()

        async with self._session.post(
            f"{self.BASE_URL}/crm/v3/objects/contacts",
            headers=self._get_headers(),
            json={"properties": data}
        ) as response:
            result = await response.json()
            return result.get("id", "")

    async def get_deals(
        self,
        limit: int = 100,
        properties: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """Get deals."""
        await self.ensure_connected()

        params = {"limit": limit}
        if properties:
            params["properties"] = ",".join(properties)

        async with self._session.get(
            f"{self.BASE_URL}/crm/v3/objects/deals",
            headers=self._get_headers(),
            params=params
        ) as response:
            data = await response.json()
            return data.get("results", [])

    async def create_deal(self, data: Dict[str, Any]) -> str:
        """Create a deal."""
        await self.ensure_connected()

        async with self._session.post(
            f"{self.BASE_URL}/crm/v3/objects/deals",
            headers=self._get_headers(),
            json={"properties": data}
        ) as response:
            result = await response.json()
            return result.get("id", "")

    def _get_headers(self) -> Dict[str, str]:
        """Get request headers."""
        return {
            "Authorization": f"Bearer {self.config.credentials.get('api_key', '')}",
            "Content-Type": "application/json",
        }


class JiraConnector(Connector):
    """Jira project management connector."""

    def __init__(self, config: ConnectorConfig):
        super().__init__(config)
        self._session: Optional[aiohttp.ClientSession] = None
        self._base_url = f"https://{config.host}" if config.host else ""

    async def connect(self) -> bool:
        """Connect to Jira."""
        try:
            self.status = ConnectorStatus.CONNECTING
            self._session = aiohttp.ClientSession()

            await self.health_check()

            self.status = ConnectorStatus.CONNECTED
            self._connected_at = datetime.now()
            return True

        except Exception as e:
            self.status = ConnectorStatus.ERROR
            self.metrics.last_error = str(e)
            return False

    async def disconnect(self) -> None:
        """Disconnect from Jira."""
        if self._session:
            await self._session.close()
        self.status = ConnectorStatus.DISCONNECTED

    async def health_check(self) -> bool:
        """Check Jira connection."""
        try:
            async with self._session.get(
                f"{self._base_url}/rest/api/3/myself",
                headers=self._get_headers()
            ) as response:
                return response.status == 200
        except Exception:
            return False

    async def search_issues(
        self,
        jql: str,
        max_results: int = 50
    ) -> List[Dict[str, Any]]:
        """Search issues using JQL."""
        await self.ensure_connected()

        async with self._session.get(
            f"{self._base_url}/rest/api/3/search",
            headers=self._get_headers(),
            params={"jql": jql, "maxResults": max_results}
        ) as response:
            data = await response.json()
            return data.get("issues", [])

    async def get_issue(self, issue_key: str) -> Optional[Dict[str, Any]]:
        """Get an issue by key."""
        await self.ensure_connected()

        async with self._session.get(
            f"{self._base_url}/rest/api/3/issue/{issue_key}",
            headers=self._get_headers()
        ) as response:
            if response.status == 200:
                return await response.json()
            return None

    async def create_issue(
        self,
        project: str,
        issue_type: str,
        summary: str,
        description: Optional[str] = None,
        **fields
    ) -> str:
        """Create an issue."""
        await self.ensure_connected()

        data = {
            "fields": {
                "project": {"key": project},
                "issuetype": {"name": issue_type},
                "summary": summary,
                **fields
            }
        }

        if description:
            data["fields"]["description"] = {
                "type": "doc",
                "version": 1,
                "content": [{"type": "paragraph", "content": [{"type": "text", "text": description}]}]
            }

        async with self._session.post(
            f"{self._base_url}/rest/api/3/issue",
            headers=self._get_headers(),
            json=data
        ) as response:
            result = await response.json()
            return result.get("key", "")

    async def update_issue(
        self,
        issue_key: str,
        fields: Dict[str, Any]
    ) -> bool:
        """Update an issue."""
        await self.ensure_connected()

        async with self._session.put(
            f"{self._base_url}/rest/api/3/issue/{issue_key}",
            headers=self._get_headers(),
            json={"fields": fields}
        ) as response:
            return response.status == 204

    async def add_comment(
        self,
        issue_key: str,
        comment: str
    ) -> str:
        """Add a comment to an issue."""
        await self.ensure_connected()

        data = {
            "body": {
                "type": "doc",
                "version": 1,
                "content": [{"type": "paragraph", "content": [{"type": "text", "text": comment}]}]
            }
        }

        async with self._session.post(
            f"{self._base_url}/rest/api/3/issue/{issue_key}/comment",
            headers=self._get_headers(),
            json=data
        ) as response:
            result = await response.json()
            return result.get("id", "")

    def _get_headers(self) -> Dict[str, str]:
        """Get request headers."""
        import base64
        email = self.config.credentials.get("email", "")
        token = self.config.credentials.get("api_token", "")
        auth = base64.b64encode(f"{email}:{token}".encode()).decode()

        return {
            "Authorization": f"Basic {auth}",
            "Content-Type": "application/json",
        }


class SlackConnector(Connector):
    """Slack messaging connector."""

    BASE_URL = "https://slack.com/api"

    def __init__(self, config: ConnectorConfig):
        super().__init__(config)
        self._session: Optional[aiohttp.ClientSession] = None

    async def connect(self) -> bool:
        """Connect to Slack."""
        try:
            self.status = ConnectorStatus.CONNECTING
            self._session = aiohttp.ClientSession()

            # Verify token
            await self.health_check()

            self.status = ConnectorStatus.CONNECTED
            self._connected_at = datetime.now()
            return True

        except Exception as e:
            self.status = ConnectorStatus.ERROR
            self.metrics.last_error = str(e)
            return False

    async def disconnect(self) -> None:
        """Disconnect from Slack."""
        if self._session:
            await self._session.close()
        self.status = ConnectorStatus.DISCONNECTED

    async def health_check(self) -> bool:
        """Check Slack connection."""
        try:
            async with self._session.post(
                f"{self.BASE_URL}/auth.test",
                headers=self._get_headers()
            ) as response:
                data = await response.json()
                return data.get("ok", False)
        except Exception:
            return False

    async def send_message(
        self,
        channel: str,
        text: str,
        blocks: Optional[List[Dict]] = None
    ) -> str:
        """Send a message to a channel."""
        await self.ensure_connected()

        data = {"channel": channel, "text": text}
        if blocks:
            data["blocks"] = json.dumps(blocks)

        async with self._session.post(
            f"{self.BASE_URL}/chat.postMessage",
            headers=self._get_headers(),
            data=data
        ) as response:
            result = await response.json()
            return result.get("ts", "")

    async def get_channels(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get list of channels."""
        await self.ensure_connected()

        async with self._session.get(
            f"{self.BASE_URL}/conversations.list",
            headers=self._get_headers(),
            params={"limit": limit}
        ) as response:
            data = await response.json()
            return data.get("channels", [])

    async def get_channel_history(
        self,
        channel: str,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get channel message history."""
        await self.ensure_connected()

        async with self._session.get(
            f"{self.BASE_URL}/conversations.history",
            headers=self._get_headers(),
            params={"channel": channel, "limit": limit}
        ) as response:
            data = await response.json()
            return data.get("messages", [])

    async def get_users(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get list of users."""
        await self.ensure_connected()

        async with self._session.get(
            f"{self.BASE_URL}/users.list",
            headers=self._get_headers(),
            params={"limit": limit}
        ) as response:
            data = await response.json()
            return data.get("members", [])

    def _get_headers(self) -> Dict[str, str]:
        """Get request headers."""
        return {
            "Authorization": f"Bearer {self.config.credentials.get('bot_token', '')}",
            "Content-Type": "application/x-www-form-urlencoded",
        }
