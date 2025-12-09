"""
OpenID Connect Provider
Owner: Dev (Coder Agent)

OIDC authentication provider implementation.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, Optional, Tuple
import base64
import hashlib
import json
import logging
import secrets

from .models import OIDCConfig, SSOUser, SSOAuthRequest

logger = logging.getLogger(__name__)


@dataclass
class OIDCTokens:
    """OIDC token response."""
    access_token: str
    token_type: str
    expires_in: int
    refresh_token: Optional[str]
    id_token: Optional[str]
    scope: Optional[str]


@dataclass
class OIDCResponse:
    """Parsed OIDC response."""
    is_valid: bool
    user: Optional[SSOUser]
    tokens: Optional[OIDCTokens]
    error: Optional[str]
    raw_response: Dict[str, Any]


class OIDCProvider:
    """
    OpenID Connect authentication provider.

    Handles OIDC authentication flow including:
    - Authorization URL generation
    - Token exchange
    - ID token validation
    - UserInfo fetching
    """

    def __init__(self, config: OIDCConfig, provider_id: str):
        self.config = config
        self.provider_id = provider_id
        self._discovery_cache: Optional[Dict[str, Any]] = None
        self._jwks_cache: Optional[Dict[str, Any]] = None

    async def discover(self) -> Dict[str, Any]:
        """
        Fetch OIDC discovery document.

        Returns:
            Discovery document data
        """
        if self._discovery_cache:
            return self._discovery_cache

        discovery_url = self.config.discovery_url
        if not discovery_url:
            discovery_url = f"{self.config.issuer.rstrip('/')}/.well-known/openid-configuration"

        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.get(discovery_url) as response:
                    if response.status == 200:
                        self._discovery_cache = await response.json()
                        return self._discovery_cache
                    else:
                        logger.error(f"Discovery failed: {response.status}")
                        return {}
        except ImportError:
            logger.warning("aiohttp not installed, using config values")
            return {}

    async def get_authorization_url(
        self,
        request: SSOAuthRequest,
    ) -> str:
        """
        Generate authorization URL.

        Args:
            request: SSO auth request

        Returns:
            Authorization URL
        """
        # Get authorization endpoint
        auth_endpoint = self.config.authorization_endpoint
        if not auth_endpoint:
            discovery = await self.discover()
            auth_endpoint = discovery.get("authorization_endpoint")

        if not auth_endpoint:
            raise ValueError("Authorization endpoint not configured")

        # Build parameters
        import urllib.parse

        params = {
            "client_id": self.config.client_id,
            "response_type": self.config.response_type,
            "redirect_uri": request.redirect_uri,
            "scope": " ".join(self.config.scopes),
            "state": request.state,
        }

        if request.nonce:
            params["nonce"] = request.nonce

        if self.config.response_mode != "query":
            params["response_mode"] = self.config.response_mode

        query_string = urllib.parse.urlencode(params)
        return f"{auth_endpoint}?{query_string}"

    async def exchange_code(
        self,
        code: str,
        redirect_uri: str,
    ) -> OIDCTokens:
        """
        Exchange authorization code for tokens.

        Args:
            code: Authorization code
            redirect_uri: Redirect URI used in auth request

        Returns:
            Token response
        """
        # Get token endpoint
        token_endpoint = self.config.token_endpoint
        if not token_endpoint:
            discovery = await self.discover()
            token_endpoint = discovery.get("token_endpoint")

        if not token_endpoint:
            raise ValueError("Token endpoint not configured")

        # Build request
        data = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": redirect_uri,
            "client_id": self.config.client_id,
        }

        headers = {"Content-Type": "application/x-www-form-urlencoded"}

        # Add client authentication
        if self.config.token_endpoint_auth_method == "client_secret_post":
            data["client_secret"] = self.config.client_secret
        elif self.config.token_endpoint_auth_method == "client_secret_basic":
            credentials = base64.b64encode(
                f"{self.config.client_id}:{self.config.client_secret}".encode()
            ).decode()
            headers["Authorization"] = f"Basic {credentials}"

        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.post(token_endpoint, data=data, headers=headers) as response:
                    response_data = await response.json()

                    if response.status != 200:
                        error = response_data.get("error", "unknown_error")
                        raise ValueError(f"Token exchange failed: {error}")

                    return OIDCTokens(
                        access_token=response_data["access_token"],
                        token_type=response_data.get("token_type", "Bearer"),
                        expires_in=response_data.get("expires_in", 3600),
                        refresh_token=response_data.get("refresh_token"),
                        id_token=response_data.get("id_token"),
                        scope=response_data.get("scope"),
                    )
        except ImportError:
            raise ValueError("aiohttp not installed")

    async def refresh_tokens(
        self,
        refresh_token: str,
    ) -> OIDCTokens:
        """
        Refresh access token.

        Args:
            refresh_token: Refresh token

        Returns:
            New token response
        """
        token_endpoint = self.config.token_endpoint
        if not token_endpoint:
            discovery = await self.discover()
            token_endpoint = discovery.get("token_endpoint")

        data = {
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
            "client_id": self.config.client_id,
            "client_secret": self.config.client_secret,
        }

        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.post(token_endpoint, data=data) as response:
                    response_data = await response.json()

                    if response.status != 200:
                        error = response_data.get("error", "unknown_error")
                        raise ValueError(f"Token refresh failed: {error}")

                    return OIDCTokens(
                        access_token=response_data["access_token"],
                        token_type=response_data.get("token_type", "Bearer"),
                        expires_in=response_data.get("expires_in", 3600),
                        refresh_token=response_data.get("refresh_token", refresh_token),
                        id_token=response_data.get("id_token"),
                        scope=response_data.get("scope"),
                    )
        except ImportError:
            raise ValueError("aiohttp not installed")

    async def validate_id_token(
        self,
        id_token: str,
        nonce: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Validate and decode ID token.

        Args:
            id_token: JWT ID token
            nonce: Expected nonce value

        Returns:
            Decoded token claims
        """
        # Split JWT
        parts = id_token.split(".")
        if len(parts) != 3:
            raise ValueError("Invalid JWT format")

        # Decode header and payload
        header = json.loads(self._base64url_decode(parts[0]))
        payload = json.loads(self._base64url_decode(parts[1]))

        # Validate claims
        now = datetime.utcnow().timestamp()

        # Check issuer
        if payload.get("iss") != self.config.issuer:
            raise ValueError(f"Invalid issuer: {payload.get('iss')}")

        # Check audience
        aud = payload.get("aud")
        if isinstance(aud, list):
            if self.config.client_id not in aud:
                raise ValueError("Invalid audience")
        elif aud != self.config.client_id:
            raise ValueError("Invalid audience")

        # Check expiration
        if payload.get("exp", 0) < now:
            raise ValueError("Token has expired")

        # Check not before
        if payload.get("nbf", 0) > now:
            raise ValueError("Token not yet valid")

        # Check nonce
        if nonce and payload.get("nonce") != nonce:
            raise ValueError("Invalid nonce")

        # Verify signature (requires JWKS)
        if self.config.jwks_uri:
            await self._verify_signature(id_token, header)

        return payload

    def _base64url_decode(self, data: str) -> bytes:
        """Decode base64url string."""
        padding = 4 - len(data) % 4
        if padding != 4:
            data += "=" * padding
        return base64.urlsafe_b64decode(data)

    async def _verify_signature(self, token: str, header: Dict[str, Any]):
        """Verify JWT signature using JWKS."""
        try:
            import jwt
            from jwt import PyJWKClient

            jwks_client = PyJWKClient(self.config.jwks_uri)
            signing_key = jwks_client.get_signing_key_from_jwt(token)

            jwt.decode(
                token,
                signing_key.key,
                algorithms=[header.get("alg", "RS256")],
                audience=self.config.client_id,
                issuer=self.config.issuer,
            )
        except ImportError:
            logger.warning("PyJWT not installed, skipping signature verification")

    async def get_userinfo(self, access_token: str) -> Dict[str, Any]:
        """
        Fetch user info from userinfo endpoint.

        Args:
            access_token: Access token

        Returns:
            User info data
        """
        userinfo_endpoint = self.config.userinfo_endpoint
        if not userinfo_endpoint:
            discovery = await self.discover()
            userinfo_endpoint = discovery.get("userinfo_endpoint")

        if not userinfo_endpoint:
            raise ValueError("UserInfo endpoint not configured")

        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                headers = {"Authorization": f"Bearer {access_token}"}
                async with session.get(userinfo_endpoint, headers=headers) as response:
                    if response.status != 200:
                        raise ValueError(f"UserInfo request failed: {response.status}")
                    return await response.json()
        except ImportError:
            raise ValueError("aiohttp not installed")

    async def authenticate(
        self,
        code: str,
        redirect_uri: str,
        nonce: Optional[str] = None,
    ) -> OIDCResponse:
        """
        Complete OIDC authentication flow.

        Args:
            code: Authorization code
            redirect_uri: Redirect URI
            nonce: Expected nonce

        Returns:
            Authentication response
        """
        try:
            # Exchange code for tokens
            tokens = await self.exchange_code(code, redirect_uri)

            # Validate ID token
            id_claims = {}
            if tokens.id_token:
                id_claims = await self.validate_id_token(tokens.id_token, nonce)

            # Get user info
            userinfo = await self.get_userinfo(tokens.access_token)

            # Merge claims
            all_claims = {**id_claims, **userinfo}

            # Extract user
            user = self._extract_user(all_claims)

            return OIDCResponse(
                is_valid=True,
                user=user,
                tokens=tokens,
                error=None,
                raw_response=all_claims,
            )

        except Exception as e:
            logger.error(f"OIDC authentication failed: {e}")
            return OIDCResponse(
                is_valid=False,
                user=None,
                tokens=None,
                error=str(e),
                raw_response={},
            )

    def _extract_user(self, claims: Dict[str, Any]) -> SSOUser:
        """Extract user from OIDC claims."""
        mapping = self.config.claim_mapping

        email = claims.get(mapping.get("email", "email"), "")
        first_name = claims.get(mapping.get("first_name", "given_name"))
        last_name = claims.get(mapping.get("last_name", "family_name"))
        groups = claims.get(mapping.get("groups", "groups"), [])

        if isinstance(groups, str):
            groups = [groups]

        return SSOUser(
            email=email,
            external_id=claims.get("sub", email),
            provider_id=self.provider_id,
            first_name=first_name,
            last_name=last_name,
            display_name=claims.get("name"),
            groups=groups,
            attributes=claims,
            raw_response=claims,
        )

    async def get_logout_url(
        self,
        id_token: Optional[str] = None,
        post_logout_redirect_uri: Optional[str] = None,
        state: Optional[str] = None,
    ) -> Optional[str]:
        """
        Generate logout URL.

        Args:
            id_token: ID token hint
            post_logout_redirect_uri: Where to redirect after logout
            state: State parameter

        Returns:
            Logout URL or None if not supported
        """
        end_session_endpoint = self.config.end_session_endpoint
        if not end_session_endpoint:
            discovery = await self.discover()
            end_session_endpoint = discovery.get("end_session_endpoint")

        if not end_session_endpoint:
            return None

        import urllib.parse

        params = {}
        if id_token:
            params["id_token_hint"] = id_token
        if post_logout_redirect_uri:
            params["post_logout_redirect_uri"] = post_logout_redirect_uri
        if state:
            params["state"] = state

        if params:
            query_string = urllib.parse.urlencode(params)
            return f"{end_session_endpoint}?{query_string}"

        return end_session_endpoint
