"""
Authentication

OAuth2/OIDC integration, JWT handling, and token management.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from enum import Enum
import secrets
import hashlib
import base64
import json
import aiohttp


class AuthenticationError(Exception):
    """Authentication failed."""
    pass


class TokenType(Enum):
    """Type of token."""
    ACCESS = "access"
    REFRESH = "refresh"
    ID = "id"


@dataclass
class OIDCConfig:
    """OpenID Connect provider configuration."""
    issuer: str
    client_id: str
    client_secret: str
    authorization_endpoint: str
    token_endpoint: str
    userinfo_endpoint: str
    jwks_uri: str
    scopes: List[str] = field(default_factory=lambda: ["openid", "profile", "email"])
    redirect_uri: str = ""

    # Discovery
    @classmethod
    async def from_discovery(cls, issuer: str, client_id: str, client_secret: str) -> "OIDCConfig":
        """Create config from OIDC discovery endpoint."""
        discovery_url = f"{issuer.rstrip('/')}/.well-known/openid-configuration"

        async with aiohttp.ClientSession() as session:
            async with session.get(discovery_url) as response:
                if response.status != 200:
                    raise AuthenticationError(f"Failed to fetch OIDC configuration from {discovery_url}")
                config = await response.json()

        return cls(
            issuer=config["issuer"],
            client_id=client_id,
            client_secret=client_secret,
            authorization_endpoint=config["authorization_endpoint"],
            token_endpoint=config["token_endpoint"],
            userinfo_endpoint=config["userinfo_endpoint"],
            jwks_uri=config["jwks_uri"],
            scopes=config.get("scopes_supported", ["openid", "profile", "email"])[:5],
        )


@dataclass
class TokenInfo:
    """Information about a token."""
    token: str
    token_type: TokenType
    expires_at: datetime
    claims: Dict[str, Any] = field(default_factory=dict)
    scopes: List[str] = field(default_factory=list)

    def is_expired(self) -> bool:
        """Check if token is expired."""
        return datetime.now() >= self.expires_at


class JWTHandler:
    """Handle JWT token operations."""

    def __init__(self, secret_key: str, algorithm: str = "HS256"):
        self.secret_key = secret_key
        self.algorithm = algorithm

    def create_token(
        self,
        subject: str,
        claims: Dict[str, Any],
        expires_delta: timedelta = timedelta(hours=1),
        token_type: TokenType = TokenType.ACCESS
    ) -> TokenInfo:
        """Create a JWT token."""
        import jwt

        now = datetime.utcnow()
        expires_at = now + expires_delta

        payload = {
            "sub": subject,
            "iat": now,
            "exp": expires_at,
            "type": token_type.value,
            **claims
        }

        token = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)

        return TokenInfo(
            token=token,
            token_type=token_type,
            expires_at=expires_at,
            claims=claims
        )

    def verify_token(self, token: str) -> Dict[str, Any]:
        """Verify and decode a JWT token."""
        import jwt

        try:
            payload = jwt.decode(
                token,
                self.secret_key,
                algorithms=[self.algorithm]
            )
            return payload
        except jwt.ExpiredSignatureError:
            raise AuthenticationError("Token has expired")
        except jwt.InvalidTokenError as e:
            raise AuthenticationError(f"Invalid token: {e}")

    def refresh_token(
        self,
        refresh_token: str,
        access_expires: timedelta = timedelta(hours=1)
    ) -> TokenInfo:
        """Create new access token from refresh token."""
        payload = self.verify_token(refresh_token)

        if payload.get("type") != TokenType.REFRESH.value:
            raise AuthenticationError("Invalid refresh token")

        # Create new access token
        return self.create_token(
            subject=payload["sub"],
            claims={k: v for k, v in payload.items() if k not in ["sub", "iat", "exp", "type"]},
            expires_delta=access_expires,
            token_type=TokenType.ACCESS
        )


class OAuth2Provider:
    """OAuth2/OIDC provider integration."""

    def __init__(self, config: OIDCConfig):
        self.config = config
        self._jwks_cache: Optional[Dict] = None
        self._jwks_cache_time: Optional[datetime] = None

    def get_authorization_url(
        self,
        state: str,
        nonce: Optional[str] = None,
        extra_params: Optional[Dict[str, str]] = None
    ) -> str:
        """Generate authorization URL for OAuth2 flow."""
        params = {
            "response_type": "code",
            "client_id": self.config.client_id,
            "redirect_uri": self.config.redirect_uri,
            "scope": " ".join(self.config.scopes),
            "state": state,
        }

        if nonce:
            params["nonce"] = nonce

        if extra_params:
            params.update(extra_params)

        query = "&".join(f"{k}={v}" for k, v in params.items())
        return f"{self.config.authorization_endpoint}?{query}"

    async def exchange_code(self, code: str) -> Dict[str, Any]:
        """Exchange authorization code for tokens."""
        data = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": self.config.redirect_uri,
            "client_id": self.config.client_id,
            "client_secret": self.config.client_secret,
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(
                self.config.token_endpoint,
                data=data,
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            ) as response:
                if response.status != 200:
                    error = await response.text()
                    raise AuthenticationError(f"Token exchange failed: {error}")
                return await response.json()

    async def get_userinfo(self, access_token: str) -> Dict[str, Any]:
        """Get user information from userinfo endpoint."""
        async with aiohttp.ClientSession() as session:
            async with session.get(
                self.config.userinfo_endpoint,
                headers={"Authorization": f"Bearer {access_token}"}
            ) as response:
                if response.status != 200:
                    raise AuthenticationError("Failed to get user info")
                return await response.json()

    async def verify_id_token(self, id_token: str) -> Dict[str, Any]:
        """Verify an ID token using JWKS."""
        import jwt

        # Get JWKS
        jwks = await self._get_jwks()

        # Decode header to get key ID
        header = jwt.get_unverified_header(id_token)
        kid = header.get("kid")

        # Find matching key
        key = None
        for k in jwks.get("keys", []):
            if k.get("kid") == kid:
                key = k
                break

        if not key:
            raise AuthenticationError("No matching key found in JWKS")

        # Verify token
        try:
            from jwt import PyJWKClient
            jwks_client = PyJWKClient(self.config.jwks_uri)
            signing_key = jwks_client.get_signing_key_from_jwt(id_token)

            return jwt.decode(
                id_token,
                signing_key.key,
                algorithms=["RS256"],
                audience=self.config.client_id,
                issuer=self.config.issuer
            )
        except jwt.InvalidTokenError as e:
            raise AuthenticationError(f"Invalid ID token: {e}")

    async def _get_jwks(self) -> Dict:
        """Get JWKS with caching."""
        cache_duration = timedelta(hours=1)

        if (self._jwks_cache and self._jwks_cache_time and
                datetime.now() - self._jwks_cache_time < cache_duration):
            return self._jwks_cache

        async with aiohttp.ClientSession() as session:
            async with session.get(self.config.jwks_uri) as response:
                if response.status != 200:
                    raise AuthenticationError("Failed to fetch JWKS")
                self._jwks_cache = await response.json()
                self._jwks_cache_time = datetime.now()
                return self._jwks_cache


class TokenManager:
    """Manage user sessions and tokens."""

    def __init__(
        self,
        jwt_handler: JWTHandler,
        redis_client=None,
        access_token_ttl: timedelta = timedelta(hours=1),
        refresh_token_ttl: timedelta = timedelta(days=7)
    ):
        self.jwt = jwt_handler
        self.redis = redis_client
        self.access_token_ttl = access_token_ttl
        self.refresh_token_ttl = refresh_token_ttl

    async def create_session(
        self,
        user_id: str,
        tenant_id: str,
        roles: List[str],
        extra_claims: Optional[Dict[str, Any]] = None
    ) -> Dict[str, TokenInfo]:
        """Create a new session with access and refresh tokens."""
        claims = {
            "tenant_id": tenant_id,
            "roles": roles,
            **(extra_claims or {})
        }

        access_token = self.jwt.create_token(
            subject=user_id,
            claims=claims,
            expires_delta=self.access_token_ttl,
            token_type=TokenType.ACCESS
        )

        refresh_token = self.jwt.create_token(
            subject=user_id,
            claims=claims,
            expires_delta=self.refresh_token_ttl,
            token_type=TokenType.REFRESH
        )

        # Store refresh token hash for revocation
        if self.redis:
            refresh_hash = hashlib.sha256(refresh_token.token.encode()).hexdigest()
            await self.redis.setex(
                f"refresh_token:{user_id}:{refresh_hash}",
                int(self.refresh_token_ttl.total_seconds()),
                "valid"
            )

        return {
            "access_token": access_token,
            "refresh_token": refresh_token
        }

    async def refresh_session(self, refresh_token: str) -> Dict[str, TokenInfo]:
        """Refresh an existing session."""
        payload = self.jwt.verify_token(refresh_token)

        # Check if refresh token is revoked
        if self.redis:
            refresh_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
            is_valid = await self.redis.get(f"refresh_token:{payload['sub']}:{refresh_hash}")
            if not is_valid:
                raise AuthenticationError("Refresh token has been revoked")

        # Create new tokens
        return await self.create_session(
            user_id=payload["sub"],
            tenant_id=payload["tenant_id"],
            roles=payload["roles"],
            extra_claims={k: v for k, v in payload.items()
                         if k not in ["sub", "iat", "exp", "type", "tenant_id", "roles"]}
        )

    async def revoke_session(self, user_id: str, refresh_token: str) -> None:
        """Revoke a session by invalidating its refresh token."""
        if self.redis:
            refresh_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
            await self.redis.delete(f"refresh_token:{user_id}:{refresh_hash}")

    async def revoke_all_sessions(self, user_id: str) -> None:
        """Revoke all sessions for a user."""
        if self.redis:
            pattern = f"refresh_token:{user_id}:*"
            keys = []
            async for key in self.redis.scan_iter(pattern):
                keys.append(key)
            if keys:
                await self.redis.delete(*keys)

    def verify_access_token(self, token: str) -> Dict[str, Any]:
        """Verify an access token."""
        payload = self.jwt.verify_token(token)

        if payload.get("type") != TokenType.ACCESS.value:
            raise AuthenticationError("Invalid access token")

        return payload


# Pre-configured providers
class OIDCProviders:
    """Pre-configured OIDC provider templates."""

    @staticmethod
    def google(client_id: str, client_secret: str, redirect_uri: str) -> OIDCConfig:
        """Google OIDC configuration."""
        return OIDCConfig(
            issuer="https://accounts.google.com",
            client_id=client_id,
            client_secret=client_secret,
            authorization_endpoint="https://accounts.google.com/o/oauth2/v2/auth",
            token_endpoint="https://oauth2.googleapis.com/token",
            userinfo_endpoint="https://openidconnect.googleapis.com/v1/userinfo",
            jwks_uri="https://www.googleapis.com/oauth2/v3/certs",
            redirect_uri=redirect_uri
        )

    @staticmethod
    def microsoft(client_id: str, client_secret: str, redirect_uri: str, tenant: str = "common") -> OIDCConfig:
        """Microsoft/Azure AD OIDC configuration."""
        base = f"https://login.microsoftonline.com/{tenant}"
        return OIDCConfig(
            issuer=f"{base}/v2.0",
            client_id=client_id,
            client_secret=client_secret,
            authorization_endpoint=f"{base}/oauth2/v2.0/authorize",
            token_endpoint=f"{base}/oauth2/v2.0/token",
            userinfo_endpoint="https://graph.microsoft.com/oidc/userinfo",
            jwks_uri=f"{base}/discovery/v2.0/keys",
            redirect_uri=redirect_uri
        )

    @staticmethod
    def okta(domain: str, client_id: str, client_secret: str, redirect_uri: str) -> OIDCConfig:
        """Okta OIDC configuration."""
        return OIDCConfig(
            issuer=f"https://{domain}",
            client_id=client_id,
            client_secret=client_secret,
            authorization_endpoint=f"https://{domain}/oauth2/v1/authorize",
            token_endpoint=f"https://{domain}/oauth2/v1/token",
            userinfo_endpoint=f"https://{domain}/oauth2/v1/userinfo",
            jwks_uri=f"https://{domain}/oauth2/v1/keys",
            redirect_uri=redirect_uri
        )

    @staticmethod
    def auth0(domain: str, client_id: str, client_secret: str, redirect_uri: str) -> OIDCConfig:
        """Auth0 OIDC configuration."""
        return OIDCConfig(
            issuer=f"https://{domain}/",
            client_id=client_id,
            client_secret=client_secret,
            authorization_endpoint=f"https://{domain}/authorize",
            token_endpoint=f"https://{domain}/oauth2/token",
            userinfo_endpoint=f"https://{domain}/userinfo",
            jwks_uri=f"https://{domain}/.well-known/jwks.json",
            redirect_uri=redirect_uri
        )
