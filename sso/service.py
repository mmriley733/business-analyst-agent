"""
SSO Service
Owner: Dev (Coder Agent)

High-level SSO management service.
"""

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
import logging

from .models import (
    SSOProvider,
    SSOProviderType,
    SSOConfig,
    SSOSession,
    SSOUser,
    SSOAuthRequest,
    SSOStatus,
)
from .saml import SAMLProvider, SAMLResponse
from .oidc import OIDCProvider, OIDCResponse

logger = logging.getLogger(__name__)


class SSOService:
    """
    SSO management service.

    Features:
    - Provider management
    - Authentication flow handling
    - Session management
    - User provisioning
    """

    def __init__(self):
        self._providers: Dict[str, SSOProvider] = {}
        self._auth_requests: Dict[str, SSOAuthRequest] = {}
        self._sessions: Dict[str, SSOSession] = {}
        self._saml_providers: Dict[str, SAMLProvider] = {}
        self._oidc_providers: Dict[str, OIDCProvider] = {}

    # Provider Management

    async def create_provider(
        self,
        name: str,
        tenant_id: str,
        provider_type: SSOProviderType,
        config: SSOConfig,
        is_default: bool = False,
    ) -> SSOProvider:
        """Create a new SSO provider."""
        provider = SSOProvider.create(
            name=name,
            tenant_id=tenant_id,
            provider_type=provider_type,
            config=config,
            is_default=is_default,
        )

        # Initialize provider instance
        if provider_type == SSOProviderType.SAML and config.saml:
            self._saml_providers[provider.id] = SAMLProvider(
                config.saml, provider.id
            )
        elif provider_type == SSOProviderType.OIDC and config.oidc:
            self._oidc_providers[provider.id] = OIDCProvider(
                config.oidc, provider.id
            )

        # Validate configuration
        try:
            await self._validate_provider(provider)
            provider.status = SSOStatus.ACTIVE
        except Exception as e:
            logger.error(f"Provider validation failed: {e}")
            provider.status = SSOStatus.ERROR
            provider.metadata["error"] = str(e)

        # If default, unset other defaults for tenant
        if is_default:
            for p in self._providers.values():
                if p.tenant_id == tenant_id and p.is_default:
                    p.is_default = False

        self._providers[provider.id] = provider
        logger.info(f"Created SSO provider: {name} ({provider_type.value})")

        return provider

    async def _validate_provider(self, provider: SSOProvider):
        """Validate provider configuration."""
        if provider.provider_type == SSOProviderType.OIDC:
            oidc = self._oidc_providers.get(provider.id)
            if oidc:
                # Try to fetch discovery document
                await oidc.discover()

    async def update_provider(
        self,
        provider_id: str,
        **updates,
    ) -> Optional[SSOProvider]:
        """Update SSO provider."""
        provider = self._providers.get(provider_id)
        if not provider:
            return None

        for key, value in updates.items():
            if hasattr(provider, key):
                setattr(provider, key, value)

        provider.updated_at = datetime.utcnow()

        # Re-initialize provider instance if config changed
        if "config" in updates:
            config = updates["config"]
            if provider.provider_type == SSOProviderType.SAML and config.saml:
                self._saml_providers[provider.id] = SAMLProvider(
                    config.saml, provider.id
                )
            elif provider.provider_type == SSOProviderType.OIDC and config.oidc:
                self._oidc_providers[provider.id] = OIDCProvider(
                    config.oidc, provider.id
                )

        return provider

    async def delete_provider(self, provider_id: str) -> bool:
        """Delete SSO provider."""
        if provider_id not in self._providers:
            return False

        del self._providers[provider_id]
        self._saml_providers.pop(provider_id, None)
        self._oidc_providers.pop(provider_id, None)

        # Clean up sessions
        to_delete = [
            sid for sid, s in self._sessions.items()
            if s.provider_id == provider_id
        ]
        for sid in to_delete:
            del self._sessions[sid]

        return True

    async def get_provider(self, provider_id: str) -> Optional[SSOProvider]:
        """Get provider by ID."""
        return self._providers.get(provider_id)

    async def list_providers(
        self,
        tenant_id: Optional[str] = None,
        status: Optional[SSOStatus] = None,
    ) -> List[SSOProvider]:
        """List SSO providers."""
        providers = list(self._providers.values())

        if tenant_id:
            providers = [p for p in providers if p.tenant_id == tenant_id]

        if status:
            providers = [p for p in providers if p.status == status]

        return providers

    async def get_default_provider(self, tenant_id: str) -> Optional[SSOProvider]:
        """Get default provider for tenant."""
        for provider in self._providers.values():
            if provider.tenant_id == tenant_id and provider.is_default:
                return provider
        return None

    # Authentication Flow

    async def initiate_login(
        self,
        provider_id: str,
        redirect_uri: str,
    ) -> Dict[str, Any]:
        """
        Initiate SSO login flow.

        Returns:
            Dict with 'url' for redirect and 'request_id' for tracking
        """
        provider = self._providers.get(provider_id)
        if not provider:
            raise ValueError(f"Provider not found: {provider_id}")

        if provider.status != SSOStatus.ACTIVE:
            raise ValueError(f"Provider not active: {provider.status.value}")

        # Create auth request
        auth_request = SSOAuthRequest.create(
            provider_id=provider_id,
            tenant_id=provider.tenant_id,
            redirect_uri=redirect_uri,
        )
        self._auth_requests[auth_request.state] = auth_request

        # Generate auth URL
        if provider.provider_type == SSOProviderType.SAML:
            saml = self._saml_providers.get(provider_id)
            if not saml:
                raise ValueError("SAML provider not initialized")

            url, _ = saml.generate_auth_request(auth_request)
            return {
                "url": url,
                "request_id": auth_request.id,
                "state": auth_request.state,
                "relay_state": auth_request.relay_state,
            }

        elif provider.provider_type == SSOProviderType.OIDC:
            oidc = self._oidc_providers.get(provider_id)
            if not oidc:
                raise ValueError("OIDC provider not initialized")

            url = await oidc.get_authorization_url(auth_request)
            return {
                "url": url,
                "request_id": auth_request.id,
                "state": auth_request.state,
                "nonce": auth_request.nonce,
            }

        raise ValueError(f"Unsupported provider type: {provider.provider_type}")

    async def handle_callback(
        self,
        state: str,
        **params,
    ) -> Dict[str, Any]:
        """
        Handle SSO callback.

        Args:
            state: State parameter from callback
            **params: Additional callback parameters (code, SAMLResponse, etc.)

        Returns:
            Dict with 'user', 'session', and 'is_new_user'
        """
        # Find auth request
        auth_request = self._auth_requests.pop(state, None)
        if not auth_request:
            raise ValueError("Invalid or expired state")

        if datetime.utcnow() > auth_request.expires_at:
            raise ValueError("Auth request expired")

        provider = self._providers.get(auth_request.provider_id)
        if not provider:
            raise ValueError("Provider not found")

        # Process callback based on provider type
        if provider.provider_type == SSOProviderType.SAML:
            result = await self._handle_saml_callback(provider, auth_request, params)
        elif provider.provider_type == SSOProviderType.OIDC:
            result = await self._handle_oidc_callback(provider, auth_request, params)
        else:
            raise ValueError(f"Unsupported provider type: {provider.provider_type}")

        # Update provider stats
        provider.last_login_at = datetime.utcnow()
        provider.login_count += 1

        return result

    async def _handle_saml_callback(
        self,
        provider: SSOProvider,
        auth_request: SSOAuthRequest,
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Handle SAML callback."""
        saml_response = params.get("SAMLResponse")
        if not saml_response:
            raise ValueError("Missing SAMLResponse")

        saml = self._saml_providers.get(provider.id)
        if not saml:
            raise ValueError("SAML provider not initialized")

        # Parse response
        response = saml.parse_response(
            saml_response,
            auth_request.relay_state,
        )

        if not response.is_valid:
            raise ValueError(f"SAML authentication failed: {response.error}")

        if not response.user:
            raise ValueError("No user data in SAML response")

        # Create session
        session = SSOSession.create(
            provider_id=provider.id,
            user_id=response.user.external_id,
            tenant_id=provider.tenant_id,
            session_index=response.session_index,
            name_id=response.name_id,
        )
        self._sessions[session.id] = session

        # Check if user should be provisioned
        is_new_user = await self._should_provision_user(provider, response.user)

        return {
            "user": response.user,
            "session": session,
            "is_new_user": is_new_user,
            "redirect_uri": auth_request.redirect_uri,
        }

    async def _handle_oidc_callback(
        self,
        provider: SSOProvider,
        auth_request: SSOAuthRequest,
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Handle OIDC callback."""
        code = params.get("code")
        if not code:
            error = params.get("error", "unknown")
            error_description = params.get("error_description", "")
            raise ValueError(f"OIDC authentication failed: {error} - {error_description}")

        oidc = self._oidc_providers.get(provider.id)
        if not oidc:
            raise ValueError("OIDC provider not initialized")

        # Complete authentication
        response = await oidc.authenticate(
            code=code,
            redirect_uri=auth_request.redirect_uri,
            nonce=auth_request.nonce,
        )

        if not response.is_valid:
            raise ValueError(f"OIDC authentication failed: {response.error}")

        if not response.user:
            raise ValueError("No user data in OIDC response")

        # Create session
        expires_at = None
        if response.tokens:
            expires_at = datetime.utcnow() + timedelta(seconds=response.tokens.expires_in)

        session = SSOSession.create(
            provider_id=provider.id,
            user_id=response.user.external_id,
            tenant_id=provider.tenant_id,
            id_token=response.tokens.id_token if response.tokens else None,
            access_token=response.tokens.access_token if response.tokens else None,
            refresh_token=response.tokens.refresh_token if response.tokens else None,
            expires_at=expires_at,
        )
        self._sessions[session.id] = session

        # Check if user should be provisioned
        is_new_user = await self._should_provision_user(provider, response.user)

        return {
            "user": response.user,
            "session": session,
            "is_new_user": is_new_user,
            "redirect_uri": auth_request.redirect_uri,
        }

    async def _should_provision_user(
        self,
        provider: SSOProvider,
        user: SSOUser,
    ) -> bool:
        """Check if user should be auto-provisioned."""
        config = provider.config

        # Check domain restrictions
        if config.allowed_domains:
            domain = user.email.split("@")[-1] if "@" in user.email else ""
            if domain not in config.allowed_domains:
                raise ValueError(f"Domain not allowed: {domain}")

        # Check if auto-create is enabled
        return config.auto_create_users

    def get_user_role(
        self,
        provider: SSOProvider,
        user: SSOUser,
    ) -> str:
        """Determine user role based on groups."""
        config = provider.config

        # Check admin groups
        if config.admin_groups:
            for group in user.groups:
                if group in config.admin_groups:
                    return "admin"

        # Check developer groups
        if config.developer_groups:
            for group in user.groups:
                if group in config.developer_groups:
                    return "developer"

        return config.default_role

    # Session Management

    async def get_session(self, session_id: str) -> Optional[SSOSession]:
        """Get SSO session."""
        session = self._sessions.get(session_id)
        if session and session.is_expired:
            del self._sessions[session_id]
            return None
        return session

    async def refresh_session(self, session_id: str) -> Optional[SSOSession]:
        """Refresh SSO session tokens."""
        session = self._sessions.get(session_id)
        if not session:
            return None

        provider = self._providers.get(session.provider_id)
        if not provider or provider.provider_type != SSOProviderType.OIDC:
            return None

        if not session.refresh_token:
            return None

        oidc = self._oidc_providers.get(provider.id)
        if not oidc:
            return None

        try:
            tokens = await oidc.refresh_tokens(session.refresh_token)

            session.access_token = tokens.access_token
            session.refresh_token = tokens.refresh_token or session.refresh_token
            session.id_token = tokens.id_token
            session.expires_at = datetime.utcnow() + timedelta(seconds=tokens.expires_in)
            session.last_activity_at = datetime.utcnow()

            return session
        except Exception as e:
            logger.error(f"Session refresh failed: {e}")
            return None

    async def terminate_session(self, session_id: str) -> Optional[str]:
        """
        Terminate SSO session.

        Returns:
            Logout URL if available, None otherwise
        """
        session = self._sessions.pop(session_id, None)
        if not session:
            return None

        provider = self._providers.get(session.provider_id)
        if not provider:
            return None

        # Get logout URL
        if provider.provider_type == SSOProviderType.SAML:
            saml = self._saml_providers.get(provider.id)
            if saml and session.name_id:
                url, _ = saml.generate_logout_request(
                    session.name_id,
                    session.session_index,
                )
                return url

        elif provider.provider_type == SSOProviderType.OIDC:
            oidc = self._oidc_providers.get(provider.id)
            if oidc:
                return await oidc.get_logout_url(session.id_token)

        return None

    async def list_sessions(
        self,
        user_id: Optional[str] = None,
        tenant_id: Optional[str] = None,
    ) -> List[SSOSession]:
        """List SSO sessions."""
        sessions = list(self._sessions.values())

        if user_id:
            sessions = [s for s in sessions if s.user_id == user_id]

        if tenant_id:
            sessions = [s for s in sessions if s.tenant_id == tenant_id]

        # Filter expired
        sessions = [s for s in sessions if not s.is_expired]

        return sessions

    # Metadata

    async def get_sp_metadata(self, provider_id: str) -> Optional[str]:
        """Get SAML SP metadata for a provider."""
        provider = self._providers.get(provider_id)
        if not provider or provider.provider_type != SSOProviderType.SAML:
            return None

        saml = self._saml_providers.get(provider_id)
        if not saml:
            return None

        return saml.get_metadata()
