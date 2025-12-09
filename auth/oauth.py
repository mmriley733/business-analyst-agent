"""
OAuth2 Provider Integration
Owner: Dev (Coder Agent)

Supports Google and GitHub OAuth2 authentication.
"""

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, Optional
import logging

logger = logging.getLogger(__name__)


@dataclass
class OAuthUserInfo:
    """User information from OAuth provider."""
    id: str
    email: str
    name: Optional[str] = None
    picture: Optional[str] = None
    email_verified: bool = False
    raw_data: Optional[Dict[str, Any]] = None


class OAuthProvider(ABC):
    """Abstract base class for OAuth providers."""

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
    ):
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name."""
        pass

    @property
    @abstractmethod
    def authorization_url(self) -> str:
        """OAuth authorization URL."""
        pass

    @property
    @abstractmethod
    def token_url(self) -> str:
        """OAuth token URL."""
        pass

    @property
    @abstractmethod
    def user_info_url(self) -> str:
        """User info API URL."""
        pass

    @abstractmethod
    def get_authorization_url(self, state: str, scopes: Optional[list] = None) -> str:
        """Get the authorization URL for user redirect."""
        pass

    @abstractmethod
    async def exchange_code(self, code: str) -> Dict[str, Any]:
        """Exchange authorization code for tokens."""
        pass

    @abstractmethod
    async def get_user_info(self, access_token: str) -> OAuthUserInfo:
        """Get user information using access token."""
        pass


class GoogleOAuth(OAuthProvider):
    """Google OAuth2 provider."""

    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        redirect_uri: Optional[str] = None,
    ):
        super().__init__(
            client_id=client_id or os.getenv("GOOGLE_CLIENT_ID", ""),
            client_secret=client_secret or os.getenv("GOOGLE_CLIENT_SECRET", ""),
            redirect_uri=redirect_uri or os.getenv("GOOGLE_REDIRECT_URI", ""),
        )

    @property
    def name(self) -> str:
        return "google"

    @property
    def authorization_url(self) -> str:
        return "https://accounts.google.com/o/oauth2/v2/auth"

    @property
    def token_url(self) -> str:
        return "https://oauth2.googleapis.com/token"

    @property
    def user_info_url(self) -> str:
        return "https://www.googleapis.com/oauth2/v2/userinfo"

    def get_authorization_url(self, state: str, scopes: Optional[list] = None) -> str:
        """Get Google authorization URL."""
        from urllib.parse import urlencode

        scopes = scopes or ["openid", "email", "profile"]

        params = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "scope": " ".join(scopes),
            "state": state,
            "access_type": "offline",
            "prompt": "consent",
        }

        return f"{self.authorization_url}?{urlencode(params)}"

    async def exchange_code(self, code: str) -> Dict[str, Any]:
        """Exchange authorization code for Google tokens."""
        try:
            import aiohttp
        except ImportError:
            raise ImportError("aiohttp required for OAuth: pip install aiohttp")

        data = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "code": code,
            "redirect_uri": self.redirect_uri,
            "grant_type": "authorization_code",
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(self.token_url, data=data) as response:
                if response.status != 200:
                    error = await response.text()
                    raise Exception(f"Token exchange failed: {error}")
                return await response.json()

    async def get_user_info(self, access_token: str) -> OAuthUserInfo:
        """Get user info from Google."""
        try:
            import aiohttp
        except ImportError:
            raise ImportError("aiohttp required for OAuth: pip install aiohttp")

        headers = {"Authorization": f"Bearer {access_token}"}

        async with aiohttp.ClientSession() as session:
            async with session.get(self.user_info_url, headers=headers) as response:
                if response.status != 200:
                    error = await response.text()
                    raise Exception(f"Failed to get user info: {error}")

                data = await response.json()
                return OAuthUserInfo(
                    id=data["id"],
                    email=data["email"],
                    name=data.get("name"),
                    picture=data.get("picture"),
                    email_verified=data.get("verified_email", False),
                    raw_data=data,
                )


class GitHubOAuth(OAuthProvider):
    """GitHub OAuth2 provider."""

    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        redirect_uri: Optional[str] = None,
    ):
        super().__init__(
            client_id=client_id or os.getenv("GITHUB_CLIENT_ID", ""),
            client_secret=client_secret or os.getenv("GITHUB_CLIENT_SECRET", ""),
            redirect_uri=redirect_uri or os.getenv("GITHUB_REDIRECT_URI", ""),
        )

    @property
    def name(self) -> str:
        return "github"

    @property
    def authorization_url(self) -> str:
        return "https://github.com/login/oauth/authorize"

    @property
    def token_url(self) -> str:
        return "https://github.com/login/oauth/access_token"

    @property
    def user_info_url(self) -> str:
        return "https://api.github.com/user"

    def get_authorization_url(self, state: str, scopes: Optional[list] = None) -> str:
        """Get GitHub authorization URL."""
        from urllib.parse import urlencode

        scopes = scopes or ["read:user", "user:email"]

        params = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "scope": " ".join(scopes),
            "state": state,
        }

        return f"{self.authorization_url}?{urlencode(params)}"

    async def exchange_code(self, code: str) -> Dict[str, Any]:
        """Exchange authorization code for GitHub tokens."""
        try:
            import aiohttp
        except ImportError:
            raise ImportError("aiohttp required for OAuth: pip install aiohttp")

        data = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "code": code,
            "redirect_uri": self.redirect_uri,
        }

        headers = {"Accept": "application/json"}

        async with aiohttp.ClientSession() as session:
            async with session.post(self.token_url, data=data, headers=headers) as response:
                if response.status != 200:
                    error = await response.text()
                    raise Exception(f"Token exchange failed: {error}")
                return await response.json()

    async def get_user_info(self, access_token: str) -> OAuthUserInfo:
        """Get user info from GitHub."""
        try:
            import aiohttp
        except ImportError:
            raise ImportError("aiohttp required for OAuth: pip install aiohttp")

        headers = {
            "Authorization": f"token {access_token}",
            "Accept": "application/json",
        }

        async with aiohttp.ClientSession() as session:
            # Get user profile
            async with session.get(self.user_info_url, headers=headers) as response:
                if response.status != 200:
                    error = await response.text()
                    raise Exception(f"Failed to get user info: {error}")
                data = await response.json()

            # Get user emails (may need separate request)
            email = data.get("email")
            if not email:
                async with session.get(
                    "https://api.github.com/user/emails",
                    headers=headers
                ) as email_response:
                    if email_response.status == 200:
                        emails = await email_response.json()
                        primary = next(
                            (e for e in emails if e.get("primary")),
                            emails[0] if emails else None
                        )
                        if primary:
                            email = primary["email"]

            return OAuthUserInfo(
                id=str(data["id"]),
                email=email or "",
                name=data.get("name") or data.get("login"),
                picture=data.get("avatar_url"),
                email_verified=True,  # GitHub emails are verified
                raw_data=data,
            )


# Provider registry
_OAUTH_PROVIDERS: Dict[str, type] = {
    "google": GoogleOAuth,
    "github": GitHubOAuth,
}


def get_oauth_provider(name: str, **kwargs) -> OAuthProvider:
    """Get an OAuth provider by name."""
    if name not in _OAUTH_PROVIDERS:
        raise ValueError(f"Unknown OAuth provider: {name}")
    return _OAUTH_PROVIDERS[name](**kwargs)


def list_oauth_providers() -> list:
    """List available OAuth providers."""
    return list(_OAUTH_PROVIDERS.keys())


def register_oauth_provider(name: str, provider_class: type):
    """Register a custom OAuth provider."""
    _OAUTH_PROVIDERS[name] = provider_class
