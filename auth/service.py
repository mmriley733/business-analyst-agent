"""
Authentication Service
Owner: Dev (Coder Agent)

Core authentication service handling user management,
login, registration, and password reset.
"""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
import logging

from .models import (
    User,
    UserCreate,
    UserUpdate,
    UserRole,
    UserStatus,
    Token,
    EmailVerification,
    PasswordResetToken,
)
from .jwt import create_access_token, create_refresh_token, verify_token
from .password import hash_password, verify_password, check_password_strength
from .oauth import OAuthProvider, OAuthUserInfo

logger = logging.getLogger(__name__)


class AuthenticationError(Exception):
    """Authentication error."""
    pass


class RegistrationError(Exception):
    """Registration error."""
    pass


class AuthService:
    """
    Authentication service for user management.

    Features:
    - User registration and login
    - Password reset flow
    - Email verification
    - OAuth integration
    - Session management
    """

    def __init__(self, user_store: Optional[Any] = None):
        """
        Initialize auth service.

        Args:
            user_store: User storage backend (defaults to in-memory)
        """
        self.user_store = user_store or InMemoryUserStore()
        self._verification_tokens: Dict[str, EmailVerification] = {}
        self._reset_tokens: Dict[str, PasswordResetToken] = {}

    async def register(
        self,
        user_data: UserCreate,
        verify_email: bool = True,
    ) -> User:
        """
        Register a new user.

        Args:
            user_data: User registration data
            verify_email: Whether to require email verification

        Returns:
            Created user

        Raises:
            RegistrationError: If registration fails
        """
        # Check password strength
        is_valid, message = check_password_strength(user_data.password)
        if not is_valid:
            raise RegistrationError(message)

        # Check if email already exists
        existing = await self.user_store.get_by_email(user_data.email)
        if existing:
            raise RegistrationError("Email already registered")

        # Check if username already exists
        existing = await self.user_store.get_by_username(user_data.username)
        if existing:
            raise RegistrationError("Username already taken")

        # Create user
        user = User(
            id=str(uuid.uuid4()),
            email=user_data.email,
            username=user_data.username,
            hashed_password=hash_password(user_data.password),
            full_name=user_data.full_name,
            role=user_data.role,
            status=UserStatus.PENDING if verify_email else UserStatus.ACTIVE,
            tenant_id=user_data.tenant_id,
            email_verified=not verify_email,
        )

        await self.user_store.create(user)

        if verify_email:
            # Create verification token
            verification = EmailVerification.create(user.id)
            self._verification_tokens[verification.token] = verification
            # In production, send email here
            logger.info(f"Verification token for {user.email}: {verification.token}")

        logger.info(f"User registered: {user.email}")
        return user

    async def login(
        self,
        email: str,
        password: str,
    ) -> Token:
        """
        Authenticate user and return tokens.

        Args:
            email: User email
            password: User password

        Returns:
            Token with access and refresh tokens

        Raises:
            AuthenticationError: If authentication fails
        """
        user = await self.user_store.get_by_email(email)
        if not user:
            raise AuthenticationError("Invalid email or password")

        if not verify_password(password, user.hashed_password or ""):
            raise AuthenticationError("Invalid email or password")

        if user.status == UserStatus.SUSPENDED:
            raise AuthenticationError("Account suspended")

        if user.status == UserStatus.PENDING:
            raise AuthenticationError("Please verify your email first")

        # Update last login
        user.last_login = datetime.utcnow()
        await self.user_store.update(user.id, {"last_login": user.last_login})

        # Generate tokens
        access_token = create_access_token(
            user_id=user.id,
            email=user.email,
            role=user.role,
            tenant_id=user.tenant_id,
        )
        refresh_token = create_refresh_token(user_id=user.id)

        logger.info(f"User logged in: {user.email}")

        return Token(
            access_token=access_token,
            refresh_token=refresh_token,
        )

    async def oauth_login(
        self,
        provider: OAuthProvider,
        code: str,
    ) -> Token:
        """
        Authenticate user via OAuth.

        Args:
            provider: OAuth provider
            code: Authorization code

        Returns:
            Token with access and refresh tokens
        """
        # Exchange code for tokens
        tokens = await provider.exchange_code(code)
        access_token = tokens.get("access_token")
        if not access_token:
            raise AuthenticationError("Failed to get access token")

        # Get user info
        user_info = await provider.get_user_info(access_token)

        # Find or create user
        user = await self.user_store.get_by_oauth(provider.name, user_info.id)
        if not user:
            # Check if email already exists
            user = await self.user_store.get_by_email(user_info.email)
            if user:
                # Link OAuth to existing user
                user.oauth_provider = provider.name
                user.oauth_id = user_info.id
                await self.user_store.update(user.id, {
                    "oauth_provider": provider.name,
                    "oauth_id": user_info.id,
                })
            else:
                # Create new user
                user = User(
                    id=str(uuid.uuid4()),
                    email=user_info.email,
                    username=user_info.email.split("@")[0],
                    role=UserRole.USER,
                    status=UserStatus.ACTIVE,
                    full_name=user_info.name,
                    avatar_url=user_info.picture,
                    oauth_provider=provider.name,
                    oauth_id=user_info.id,
                    email_verified=user_info.email_verified,
                )
                await self.user_store.create(user)

        # Update last login
        user.last_login = datetime.utcnow()
        await self.user_store.update(user.id, {"last_login": user.last_login})

        # Generate tokens
        access_token = create_access_token(
            user_id=user.id,
            email=user.email,
            role=user.role,
            tenant_id=user.tenant_id,
        )
        refresh_token = create_refresh_token(user_id=user.id)

        logger.info(f"OAuth login: {user.email} via {provider.name}")

        return Token(
            access_token=access_token,
            refresh_token=refresh_token,
        )

    async def verify_email(self, token: str) -> bool:
        """
        Verify user email with token.

        Args:
            token: Verification token

        Returns:
            True if verification successful

        Raises:
            AuthenticationError: If token is invalid
        """
        verification = self._verification_tokens.get(token)
        if not verification:
            raise AuthenticationError("Invalid verification token")

        if verification.is_expired:
            del self._verification_tokens[token]
            raise AuthenticationError("Verification token expired")

        user = await self.user_store.get(verification.user_id)
        if not user:
            raise AuthenticationError("User not found")

        # Update user
        await self.user_store.update(user.id, {
            "email_verified": True,
            "status": UserStatus.ACTIVE.value,
        })

        del self._verification_tokens[token]
        logger.info(f"Email verified: {user.email}")

        return True

    async def request_password_reset(self, email: str) -> Optional[str]:
        """
        Request password reset.

        Args:
            email: User email

        Returns:
            Reset token (in production, this would be sent via email)
        """
        user = await self.user_store.get_by_email(email)
        if not user:
            # Don't reveal whether email exists
            return None

        # Create reset token
        reset = PasswordResetToken.create(user.id)
        self._reset_tokens[reset.token] = reset

        # In production, send email here
        logger.info(f"Password reset token for {user.email}: {reset.token}")

        return reset.token

    async def reset_password(self, token: str, new_password: str) -> bool:
        """
        Reset password with token.

        Args:
            token: Reset token
            new_password: New password

        Returns:
            True if reset successful

        Raises:
            AuthenticationError: If token is invalid
        """
        reset = self._reset_tokens.get(token)
        if not reset or not reset.is_valid:
            raise AuthenticationError("Invalid or expired reset token")

        # Check password strength
        is_valid, message = check_password_strength(new_password)
        if not is_valid:
            raise AuthenticationError(message)

        user = await self.user_store.get(reset.user_id)
        if not user:
            raise AuthenticationError("User not found")

        # Update password
        hashed = hash_password(new_password)
        await self.user_store.update(user.id, {"hashed_password": hashed})

        # Invalidate token
        reset.used = True
        del self._reset_tokens[token]

        logger.info(f"Password reset: {user.email}")

        return True

    async def change_password(
        self,
        user_id: str,
        current_password: str,
        new_password: str,
    ) -> bool:
        """
        Change user password.

        Args:
            user_id: User ID
            current_password: Current password
            new_password: New password

        Returns:
            True if change successful
        """
        user = await self.user_store.get(user_id)
        if not user:
            raise AuthenticationError("User not found")

        if not verify_password(current_password, user.hashed_password or ""):
            raise AuthenticationError("Current password is incorrect")

        # Check password strength
        is_valid, message = check_password_strength(new_password)
        if not is_valid:
            raise AuthenticationError(message)

        # Update password
        hashed = hash_password(new_password)
        await self.user_store.update(user.id, {"hashed_password": hashed})

        logger.info(f"Password changed: {user.email}")

        return True

    async def get_user(self, user_id: str) -> Optional[User]:
        """Get user by ID."""
        return await self.user_store.get(user_id)

    async def update_user(self, user_id: str, update: UserUpdate) -> User:
        """Update user profile."""
        user = await self.user_store.get(user_id)
        if not user:
            raise AuthenticationError("User not found")

        await self.user_store.update(user_id, update.to_dict())
        return await self.user_store.get(user_id)

    async def list_users(
        self,
        tenant_id: Optional[str] = None,
        role: Optional[UserRole] = None,
        status: Optional[UserStatus] = None,
    ) -> List[User]:
        """List users with optional filters."""
        return await self.user_store.list(
            tenant_id=tenant_id,
            role=role,
            status=status,
        )


class InMemoryUserStore:
    """Simple in-memory user storage for development."""

    def __init__(self):
        self._users: Dict[str, User] = {}

    async def create(self, user: User):
        """Create a user."""
        self._users[user.id] = user

    async def get(self, user_id: str) -> Optional[User]:
        """Get user by ID."""
        return self._users.get(user_id)

    async def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        for user in self._users.values():
            if user.email == email:
                return user
        return None

    async def get_by_username(self, username: str) -> Optional[User]:
        """Get user by username."""
        for user in self._users.values():
            if user.username == username:
                return user
        return None

    async def get_by_oauth(self, provider: str, oauth_id: str) -> Optional[User]:
        """Get user by OAuth provider and ID."""
        for user in self._users.values():
            if user.oauth_provider == provider and user.oauth_id == oauth_id:
                return user
        return None

    async def update(self, user_id: str, data: Dict[str, Any]):
        """Update user."""
        user = self._users.get(user_id)
        if user:
            for key, value in data.items():
                if hasattr(user, key):
                    setattr(user, key, value)
            user.updated_at = datetime.utcnow()

    async def delete(self, user_id: str):
        """Delete user."""
        if user_id in self._users:
            del self._users[user_id]

    async def list(
        self,
        tenant_id: Optional[str] = None,
        role: Optional[UserRole] = None,
        status: Optional[UserStatus] = None,
    ) -> List[User]:
        """List users with filters."""
        result = []
        for user in self._users.values():
            if tenant_id and user.tenant_id != tenant_id:
                continue
            if role and user.role != role:
                continue
            if status and user.status != status:
                continue
            result.append(user)
        return result
