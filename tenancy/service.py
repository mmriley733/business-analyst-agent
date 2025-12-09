"""
Tenant Service
Owner: Dev (Coder Agent)

Core service for tenant management operations.
"""

import hashlib
import secrets
import uuid
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
import logging
import re

from .models import (
    Tenant,
    TenantCreate,
    TenantUpdate,
    TenantMember,
    TenantInvitation,
    TenantAPIKey,
    TenantStatus,
    TenantPlan,
    TenantSettings,
    MemberRole,
)

logger = logging.getLogger(__name__)


class TenantError(Exception):
    """Tenant-related error."""
    pass


class TenantService:
    """
    Tenant management service.

    Features:
    - Tenant CRUD operations
    - Member management
    - API key management
    - Quota enforcement
    """

    def __init__(self, store: Optional[Any] = None):
        """
        Initialize tenant service.

        Args:
            store: Tenant storage backend (defaults to in-memory)
        """
        self.store = store or InMemoryTenantStore()

    async def create_tenant(self, data: TenantCreate) -> Tenant:
        """
        Create a new tenant.

        Args:
            data: Tenant creation data

        Returns:
            Created tenant

        Raises:
            TenantError: If creation fails
        """
        # Validate slug
        if not self._is_valid_slug(data.slug):
            raise TenantError("Invalid slug format. Use lowercase letters, numbers, and hyphens only.")

        # Check if slug exists
        existing = await self.store.get_by_slug(data.slug)
        if existing:
            raise TenantError(f"Tenant with slug '{data.slug}' already exists")

        # Create tenant
        tenant = Tenant(
            id=str(uuid.uuid4()),
            name=data.name,
            slug=data.slug,
            status=TenantStatus.ACTIVE,
            plan=data.plan,
            settings=TenantSettings.for_plan(data.plan),
            owner_id=data.owner_id,
        )

        # Start trial for non-free plans
        if data.plan != TenantPlan.FREE:
            tenant.status = TenantStatus.TRIAL
            tenant.trial_ends_at = datetime.utcnow() + timedelta(days=14)

        await self.store.create(tenant)

        # Add owner as member
        member = TenantMember(
            id=str(uuid.uuid4()),
            tenant_id=tenant.id,
            user_id=data.owner_id,
            role=MemberRole.OWNER,
        )
        await self.store.add_member(member)

        logger.info(f"Tenant created: {tenant.name} ({tenant.slug})")
        return tenant

    async def get_tenant(self, tenant_id: str) -> Optional[Tenant]:
        """Get tenant by ID."""
        return await self.store.get(tenant_id)

    async def get_tenant_by_slug(self, slug: str) -> Optional[Tenant]:
        """Get tenant by slug."""
        return await self.store.get_by_slug(slug)

    async def update_tenant(
        self,
        tenant_id: str,
        update: TenantUpdate,
    ) -> Tenant:
        """
        Update tenant.

        Args:
            tenant_id: Tenant ID
            update: Update data

        Returns:
            Updated tenant
        """
        tenant = await self.store.get(tenant_id)
        if not tenant:
            raise TenantError("Tenant not found")

        update_data = update.to_dict()
        update_data["updated_at"] = datetime.utcnow()

        await self.store.update(tenant_id, update_data)
        return await self.store.get(tenant_id)

    async def delete_tenant(self, tenant_id: str) -> bool:
        """
        Delete tenant (soft delete by setting status to suspended).

        Args:
            tenant_id: Tenant ID

        Returns:
            True if deleted
        """
        tenant = await self.store.get(tenant_id)
        if not tenant:
            raise TenantError("Tenant not found")

        await self.store.update(tenant_id, {
            "status": TenantStatus.SUSPENDED.value,
            "updated_at": datetime.utcnow(),
        })

        logger.info(f"Tenant deleted: {tenant.name}")
        return True

    async def list_tenants(
        self,
        status: Optional[TenantStatus] = None,
        plan: Optional[TenantPlan] = None,
    ) -> List[Tenant]:
        """List tenants with optional filters."""
        return await self.store.list(status=status, plan=plan)

    # Member management

    async def add_member(
        self,
        tenant_id: str,
        user_id: str,
        role: MemberRole,
        invited_by: Optional[str] = None,
    ) -> TenantMember:
        """Add a member to tenant."""
        tenant = await self.store.get(tenant_id)
        if not tenant:
            raise TenantError("Tenant not found")

        # Check if already member
        existing = await self.store.get_member(tenant_id, user_id)
        if existing:
            raise TenantError("User is already a member")

        member = TenantMember(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            user_id=user_id,
            role=role,
            invited_by=invited_by,
        )

        await self.store.add_member(member)
        logger.info(f"Member added to tenant {tenant.name}: {user_id}")
        return member

    async def remove_member(
        self,
        tenant_id: str,
        user_id: str,
    ) -> bool:
        """Remove a member from tenant."""
        member = await self.store.get_member(tenant_id, user_id)
        if not member:
            raise TenantError("Member not found")

        if member.role == MemberRole.OWNER:
            raise TenantError("Cannot remove tenant owner")

        await self.store.remove_member(tenant_id, user_id)
        return True

    async def update_member_role(
        self,
        tenant_id: str,
        user_id: str,
        role: MemberRole,
    ) -> TenantMember:
        """Update member role."""
        member = await self.store.get_member(tenant_id, user_id)
        if not member:
            raise TenantError("Member not found")

        if member.role == MemberRole.OWNER and role != MemberRole.OWNER:
            raise TenantError("Cannot demote tenant owner")

        await self.store.update_member(tenant_id, user_id, {"role": role.value})
        return await self.store.get_member(tenant_id, user_id)

    async def get_members(self, tenant_id: str) -> List[TenantMember]:
        """Get all members of a tenant."""
        return await self.store.get_members(tenant_id)

    async def get_user_tenants(self, user_id: str) -> List[Tenant]:
        """Get all tenants a user belongs to."""
        return await self.store.get_user_tenants(user_id)

    # Invitation management

    async def create_invitation(
        self,
        tenant_id: str,
        email: str,
        role: MemberRole = MemberRole.MEMBER,
        invited_by: Optional[str] = None,
    ) -> TenantInvitation:
        """Create a tenant invitation."""
        tenant = await self.store.get(tenant_id)
        if not tenant:
            raise TenantError("Tenant not found")

        invitation = TenantInvitation.create(
            tenant_id=tenant_id,
            email=email,
            role=role,
        )

        await self.store.create_invitation(invitation)
        logger.info(f"Invitation created for {email} to tenant {tenant.name}")
        return invitation

    async def accept_invitation(
        self,
        token: str,
        user_id: str,
    ) -> TenantMember:
        """Accept a tenant invitation."""
        invitation = await self.store.get_invitation_by_token(token)
        if not invitation or not invitation.is_valid:
            raise TenantError("Invalid or expired invitation")

        # Add member
        member = await self.add_member(
            tenant_id=invitation.tenant_id,
            user_id=user_id,
            role=invitation.role,
        )

        # Mark invitation as accepted
        await self.store.update_invitation(invitation.id, {"accepted": True})

        return member

    # API key management

    async def create_api_key(
        self,
        tenant_id: str,
        name: str,
        scopes: Optional[List[str]] = None,
        expires_days: Optional[int] = None,
        created_by: Optional[str] = None,
    ) -> tuple[TenantAPIKey, str]:
        """
        Create a tenant API key.

        Returns:
            Tuple of (API key object, raw key value)
            The raw key is only returned once and should be saved by the user.
        """
        tenant = await self.store.get(tenant_id)
        if not tenant:
            raise TenantError("Tenant not found")

        # Generate key
        raw_key = f"tsk_{secrets.token_urlsafe(32)}"
        key_hash = hashlib.sha256(raw_key.encode()).hexdigest()

        api_key = TenantAPIKey(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            name=name,
            key_hash=key_hash,
            prefix=raw_key[:12],
            scopes=scopes or ["*"],
            expires_at=datetime.utcnow() + timedelta(days=expires_days) if expires_days else None,
            created_by=created_by,
        )

        await self.store.create_api_key(api_key)
        logger.info(f"API key created for tenant {tenant.name}: {name}")

        return api_key, raw_key

    async def verify_api_key(self, key: str) -> Optional[TenantAPIKey]:
        """Verify an API key and return the key object if valid."""
        key_hash = hashlib.sha256(key.encode()).hexdigest()
        api_key = await self.store.get_api_key_by_hash(key_hash)

        if not api_key:
            return None

        if api_key.is_expired:
            return None

        # Update last used
        await self.store.update_api_key(api_key.id, {
            "last_used_at": datetime.utcnow(),
        })

        return api_key

    async def revoke_api_key(self, api_key_id: str) -> bool:
        """Revoke an API key."""
        await self.store.delete_api_key(api_key_id)
        return True

    async def get_api_keys(self, tenant_id: str) -> List[TenantAPIKey]:
        """Get all API keys for a tenant."""
        return await self.store.get_api_keys(tenant_id)

    # Quota checking

    async def check_quota(
        self,
        tenant_id: str,
        resource: str,
        current_count: int,
    ) -> tuple[bool, str]:
        """
        Check if tenant is within quota for a resource.

        Returns:
            Tuple of (is_within_quota, message)
        """
        tenant = await self.store.get(tenant_id)
        if not tenant:
            return False, "Tenant not found"

        settings = tenant.settings
        limits = {
            "workflows": settings.max_workflows,
            "agents": settings.max_agents,
            "executions": settings.max_executions_per_day,
        }

        limit = limits.get(resource)
        if limit is None:
            return True, "No quota for this resource"

        if current_count >= limit:
            return False, f"Quota exceeded for {resource}: {current_count}/{limit}"

        return True, f"Within quota: {current_count}/{limit}"

    def _is_valid_slug(self, slug: str) -> bool:
        """Validate tenant slug format."""
        return bool(re.match(r'^[a-z0-9][a-z0-9-]*[a-z0-9]$', slug)) and len(slug) >= 3


class InMemoryTenantStore:
    """In-memory tenant storage for development."""

    def __init__(self):
        self._tenants: Dict[str, Tenant] = {}
        self._members: Dict[str, List[TenantMember]] = {}
        self._invitations: Dict[str, TenantInvitation] = {}
        self._api_keys: Dict[str, TenantAPIKey] = {}

    async def create(self, tenant: Tenant):
        self._tenants[tenant.id] = tenant
        self._members[tenant.id] = []

    async def get(self, tenant_id: str) -> Optional[Tenant]:
        return self._tenants.get(tenant_id)

    async def get_by_slug(self, slug: str) -> Optional[Tenant]:
        for tenant in self._tenants.values():
            if tenant.slug == slug:
                return tenant
        return None

    async def update(self, tenant_id: str, data: Dict[str, Any]):
        tenant = self._tenants.get(tenant_id)
        if tenant:
            for key, value in data.items():
                if hasattr(tenant, key):
                    if key == "status" and isinstance(value, str):
                        value = TenantStatus(value)
                    elif key == "plan" and isinstance(value, str):
                        value = TenantPlan(value)
                    setattr(tenant, key, value)

    async def delete(self, tenant_id: str):
        if tenant_id in self._tenants:
            del self._tenants[tenant_id]
        if tenant_id in self._members:
            del self._members[tenant_id]

    async def list(
        self,
        status: Optional[TenantStatus] = None,
        plan: Optional[TenantPlan] = None,
    ) -> List[Tenant]:
        result = []
        for tenant in self._tenants.values():
            if status and tenant.status != status:
                continue
            if plan and tenant.plan != plan:
                continue
            result.append(tenant)
        return result

    async def add_member(self, member: TenantMember):
        if member.tenant_id not in self._members:
            self._members[member.tenant_id] = []
        self._members[member.tenant_id].append(member)

    async def get_member(
        self,
        tenant_id: str,
        user_id: str,
    ) -> Optional[TenantMember]:
        members = self._members.get(tenant_id, [])
        for member in members:
            if member.user_id == user_id:
                return member
        return None

    async def remove_member(self, tenant_id: str, user_id: str):
        members = self._members.get(tenant_id, [])
        self._members[tenant_id] = [m for m in members if m.user_id != user_id]

    async def update_member(
        self,
        tenant_id: str,
        user_id: str,
        data: Dict[str, Any],
    ):
        member = await self.get_member(tenant_id, user_id)
        if member:
            for key, value in data.items():
                if hasattr(member, key):
                    if key == "role" and isinstance(value, str):
                        value = MemberRole(value)
                    setattr(member, key, value)

    async def get_members(self, tenant_id: str) -> List[TenantMember]:
        return self._members.get(tenant_id, [])

    async def get_user_tenants(self, user_id: str) -> List[Tenant]:
        tenant_ids = set()
        for tenant_id, members in self._members.items():
            for member in members:
                if member.user_id == user_id:
                    tenant_ids.add(tenant_id)
        return [self._tenants[tid] for tid in tenant_ids if tid in self._tenants]

    async def create_invitation(self, invitation: TenantInvitation):
        self._invitations[invitation.id] = invitation

    async def get_invitation_by_token(
        self,
        token: str,
    ) -> Optional[TenantInvitation]:
        for invitation in self._invitations.values():
            if invitation.token == token:
                return invitation
        return None

    async def update_invitation(self, invitation_id: str, data: Dict[str, Any]):
        invitation = self._invitations.get(invitation_id)
        if invitation:
            for key, value in data.items():
                if hasattr(invitation, key):
                    setattr(invitation, key, value)

    async def create_api_key(self, api_key: TenantAPIKey):
        self._api_keys[api_key.id] = api_key

    async def get_api_key_by_hash(self, key_hash: str) -> Optional[TenantAPIKey]:
        for api_key in self._api_keys.values():
            if api_key.key_hash == key_hash:
                return api_key
        return None

    async def update_api_key(self, api_key_id: str, data: Dict[str, Any]):
        api_key = self._api_keys.get(api_key_id)
        if api_key:
            for key, value in data.items():
                if hasattr(api_key, key):
                    setattr(api_key, key, value)

    async def delete_api_key(self, api_key_id: str):
        if api_key_id in self._api_keys:
            del self._api_keys[api_key_id]

    async def get_api_keys(self, tenant_id: str) -> List[TenantAPIKey]:
        return [k for k in self._api_keys.values() if k.tenant_id == tenant_id]
