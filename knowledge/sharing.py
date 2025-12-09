"""
Knowledge Sharing
Owner: Dev (Coder Agent)

Inter-agent knowledge sharing and collaboration.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set

from .models import Document, SearchResult, KnowledgeSource, SourceType
from .vectordb import VectorStore
from .embeddings import EmbeddingProvider
from .rag import RAGPipeline, RAGConfig, RAGResponse

logger = logging.getLogger(__name__)


class AccessLevel(str, Enum):
    """Access levels for knowledge sharing."""
    PRIVATE = "private"
    TEAM = "team"
    ORGANIZATION = "organization"
    PUBLIC = "public"


class SharePermission(str, Enum):
    """Permissions for shared knowledge."""
    READ = "read"
    WRITE = "write"
    ADMIN = "admin"


@dataclass
class KnowledgeShare:
    """A knowledge sharing relationship."""
    id: str = ""
    source_agent_id: str = ""
    target_agent_id: str = ""  # Empty for team/org sharing

    # What's shared
    collection: str = ""
    document_ids: List[str] = field(default_factory=list)

    # Access control
    access_level: AccessLevel = AccessLevel.PRIVATE
    permission: SharePermission = SharePermission.READ

    # Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None
    is_active: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "source_agent_id": self.source_agent_id,
            "target_agent_id": self.target_agent_id,
            "collection": self.collection,
            "access_level": self.access_level.value,
            "permission": self.permission.value,
            "is_active": self.is_active,
        }


@dataclass
class SharedKnowledgeBase:
    """A shared knowledge base accessible by multiple agents."""
    id: str = ""
    name: str = ""
    description: str = ""

    # Ownership
    owner_id: str = ""
    access_level: AccessLevel = AccessLevel.TEAM

    # Participants
    member_ids: List[str] = field(default_factory=list)
    member_permissions: Dict[str, SharePermission] = field(default_factory=dict)

    # Collections
    collections: List[str] = field(default_factory=list)

    # Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    document_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "owner_id": self.owner_id,
            "access_level": self.access_level.value,
            "member_count": len(self.member_ids),
            "collections": self.collections,
            "document_count": self.document_count,
        }


@dataclass
class ContributionRecord:
    """Record of knowledge contribution."""
    id: str = ""
    agent_id: str = ""
    shared_kb_id: str = ""

    # Contribution details
    document_id: str = ""
    action: str = ""  # "add", "update", "delete"

    # Metadata
    timestamp: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)


class KnowledgeSharing:
    """
    Knowledge sharing between agents.

    Features:
    - Share knowledge collections
    - Create shared knowledge bases
    - Access control
    - Contribution tracking
    """

    def __init__(
        self,
        vector_store: VectorStore,
        embedding_provider: EmbeddingProvider,
    ):
        self.vector_store = vector_store
        self.embedding_provider = embedding_provider

        self._shares: Dict[str, KnowledgeShare] = {}
        self._shared_kbs: Dict[str, SharedKnowledgeBase] = {}
        self._contributions: List[ContributionRecord] = []
        self._agent_access: Dict[str, Set[str]] = {}  # agent_id -> kb_ids

    def create_shared_kb(
        self,
        name: str,
        owner_id: str,
        description: str = "",
        access_level: AccessLevel = AccessLevel.TEAM,
    ) -> SharedKnowledgeBase:
        """Create a shared knowledge base."""
        import uuid

        kb = SharedKnowledgeBase(
            id=str(uuid.uuid4()),
            name=name,
            description=description,
            owner_id=owner_id,
            access_level=access_level,
            member_ids=[owner_id],
            member_permissions={owner_id: SharePermission.ADMIN},
            collections=[f"shared_{name.lower().replace(' ', '_')}"],
        )

        self._shared_kbs[kb.id] = kb
        self._update_agent_access(owner_id, kb.id)

        logger.info(f"Created shared KB: {name} (owner: {owner_id})")
        return kb

    def get_shared_kb(self, kb_id: str) -> Optional[SharedKnowledgeBase]:
        """Get a shared knowledge base."""
        return self._shared_kbs.get(kb_id)

    def list_shared_kbs(
        self,
        agent_id: str = None,
    ) -> List[SharedKnowledgeBase]:
        """List shared knowledge bases."""
        kbs = list(self._shared_kbs.values())

        if agent_id:
            accessible_ids = self._agent_access.get(agent_id, set())
            kbs = [kb for kb in kbs if kb.id in accessible_ids or kb.owner_id == agent_id]

        return kbs

    def add_member(
        self,
        kb_id: str,
        agent_id: str,
        permission: SharePermission = SharePermission.READ,
        requester_id: str = None,
    ) -> bool:
        """Add a member to a shared knowledge base."""
        kb = self._shared_kbs.get(kb_id)
        if not kb:
            return False

        # Check requester permissions
        if requester_id:
            requester_perm = kb.member_permissions.get(requester_id)
            if requester_perm != SharePermission.ADMIN:
                logger.warning(f"Agent {requester_id} lacks admin permission")
                return False

        if agent_id not in kb.member_ids:
            kb.member_ids.append(agent_id)
        kb.member_permissions[agent_id] = permission
        kb.updated_at = datetime.utcnow()

        self._update_agent_access(agent_id, kb_id)

        logger.info(f"Added {agent_id} to KB {kb.name} with {permission.value} permission")
        return True

    def remove_member(
        self,
        kb_id: str,
        agent_id: str,
        requester_id: str = None,
    ) -> bool:
        """Remove a member from a shared knowledge base."""
        kb = self._shared_kbs.get(kb_id)
        if not kb:
            return False

        # Can't remove owner
        if agent_id == kb.owner_id:
            return False

        # Check requester permissions
        if requester_id:
            requester_perm = kb.member_permissions.get(requester_id)
            if requester_perm != SharePermission.ADMIN:
                return False

        if agent_id in kb.member_ids:
            kb.member_ids.remove(agent_id)
        if agent_id in kb.member_permissions:
            del kb.member_permissions[agent_id]

        if agent_id in self._agent_access:
            self._agent_access[agent_id].discard(kb_id)

        kb.updated_at = datetime.utcnow()

        logger.info(f"Removed {agent_id} from KB {kb.name}")
        return True

    def _update_agent_access(self, agent_id: str, kb_id: str):
        """Update agent access tracking."""
        if agent_id not in self._agent_access:
            self._agent_access[agent_id] = set()
        self._agent_access[agent_id].add(kb_id)

    def check_access(
        self,
        agent_id: str,
        kb_id: str,
        required_permission: SharePermission = SharePermission.READ,
    ) -> bool:
        """Check if agent has required access."""
        kb = self._shared_kbs.get(kb_id)
        if not kb:
            return False

        # Owner has all permissions
        if agent_id == kb.owner_id:
            return True

        # Check membership
        if agent_id not in kb.member_ids:
            # Check access level
            if kb.access_level == AccessLevel.PUBLIC:
                return required_permission == SharePermission.READ
            return False

        # Check permission level
        agent_perm = kb.member_permissions.get(agent_id, SharePermission.READ)

        permission_hierarchy = {
            SharePermission.READ: 1,
            SharePermission.WRITE: 2,
            SharePermission.ADMIN: 3,
        }

        return permission_hierarchy[agent_perm] >= permission_hierarchy[required_permission]

    async def contribute_document(
        self,
        kb_id: str,
        document: Document,
        agent_id: str,
    ) -> bool:
        """Contribute a document to a shared knowledge base."""
        if not self.check_access(agent_id, kb_id, SharePermission.WRITE):
            logger.warning(f"Agent {agent_id} lacks write access to KB {kb_id}")
            return False

        kb = self._shared_kbs.get(kb_id)
        if not kb:
            return False

        # Update document metadata
        document.collection = kb.collections[0] if kb.collections else "default"
        document.owner_id = agent_id
        document.shared_with = kb.member_ids

        # Record contribution
        import uuid
        contribution = ContributionRecord(
            id=str(uuid.uuid4()),
            agent_id=agent_id,
            shared_kb_id=kb_id,
            document_id=document.id,
            action="add",
        )
        self._contributions.append(contribution)

        # Update KB stats
        kb.document_count += 1
        kb.updated_at = datetime.utcnow()

        logger.info(f"Agent {agent_id} contributed document to KB {kb.name}")
        return True

    async def search_shared(
        self,
        query: str,
        agent_id: str,
        kb_ids: List[str] = None,
        top_k: int = 5,
    ) -> List[SearchResult]:
        """Search across shared knowledge bases."""
        # Get accessible KBs
        if kb_ids:
            accessible_kbs = [
                kb for kb in [self._shared_kbs.get(id) for id in kb_ids]
                if kb and self.check_access(agent_id, kb.id)
            ]
        else:
            accessible_kbs = [
                kb for kb in self._shared_kbs.values()
                if self.check_access(agent_id, kb.id)
            ]

        if not accessible_kbs:
            return []

        # Generate query embedding
        query_result = await self.embedding_provider.embed(query)

        # Search across all accessible collections
        all_results = []
        for kb in accessible_kbs:
            for collection in kb.collections:
                results = await self.vector_store.search(
                    query_embedding=query_result.embedding,
                    collection=collection,
                    top_k=top_k,
                )
                for r in results:
                    r.metadata["shared_kb_id"] = kb.id
                    r.metadata["shared_kb_name"] = kb.name
                all_results.extend(results)

        # Sort by score and return top_k
        all_results.sort(key=lambda x: x.score, reverse=True)
        return all_results[:top_k]

    def create_share(
        self,
        source_agent_id: str,
        target_agent_id: str,
        collection: str,
        permission: SharePermission = SharePermission.READ,
    ) -> KnowledgeShare:
        """Create a direct knowledge share between agents."""
        import uuid

        share = KnowledgeShare(
            id=str(uuid.uuid4()),
            source_agent_id=source_agent_id,
            target_agent_id=target_agent_id,
            collection=collection,
            permission=permission,
        )

        self._shares[share.id] = share

        logger.info(f"Created share from {source_agent_id} to {target_agent_id}")
        return share

    def revoke_share(self, share_id: str) -> bool:
        """Revoke a knowledge share."""
        if share_id in self._shares:
            self._shares[share_id].is_active = False
            return True
        return False

    def get_contributions(
        self,
        kb_id: str = None,
        agent_id: str = None,
        limit: int = 100,
    ) -> List[ContributionRecord]:
        """Get contribution records."""
        contributions = self._contributions

        if kb_id:
            contributions = [c for c in contributions if c.shared_kb_id == kb_id]
        if agent_id:
            contributions = [c for c in contributions if c.agent_id == agent_id]

        return contributions[-limit:]

    def get_contribution_stats(
        self,
        kb_id: str = None,
    ) -> Dict[str, Any]:
        """Get contribution statistics."""
        contributions = self._contributions
        if kb_id:
            contributions = [c for c in contributions if c.shared_kb_id == kb_id]

        by_agent: Dict[str, int] = {}
        by_action: Dict[str, int] = {}

        for c in contributions:
            by_agent[c.agent_id] = by_agent.get(c.agent_id, 0) + 1
            by_action[c.action] = by_action.get(c.action, 0) + 1

        return {
            "total_contributions": len(contributions),
            "by_agent": by_agent,
            "by_action": by_action,
            "top_contributors": sorted(
                by_agent.items(),
                key=lambda x: x[1],
                reverse=True
            )[:10],
        }


class FederatedKnowledge:
    """
    Federated knowledge access across multiple knowledge bases.

    Provides unified access while respecting access controls.
    """

    def __init__(
        self,
        sharing: KnowledgeSharing,
        local_rag: RAGPipeline = None,
    ):
        self.sharing = sharing
        self.local_rag = local_rag
        self._federation_config: Dict[str, Any] = {}

    async def federated_search(
        self,
        query: str,
        agent_id: str,
        include_local: bool = True,
        include_shared: bool = True,
        top_k: int = 5,
    ) -> List[SearchResult]:
        """Search across local and shared knowledge."""
        all_results = []

        # Search local knowledge
        if include_local and self.local_rag:
            local_context = await self.local_rag.retrieve(query)
            for chunk in local_context.chunks:
                chunk.metadata["source"] = "local"
            all_results.extend(local_context.chunks)

        # Search shared knowledge
        if include_shared:
            shared_results = await self.sharing.search_shared(
                query=query,
                agent_id=agent_id,
                top_k=top_k,
            )
            for result in shared_results:
                result.metadata["source"] = "shared"
            all_results.extend(shared_results)

        # Merge and rank
        all_results.sort(key=lambda x: x.score, reverse=True)

        # Deduplicate by content similarity
        seen_content = set()
        unique_results = []
        for result in all_results:
            content_key = result.content[:100]  # First 100 chars
            if content_key not in seen_content:
                seen_content.add(content_key)
                unique_results.append(result)

        return unique_results[:top_k]

    async def federated_query(
        self,
        query: str,
        agent_id: str,
        generate_fn: Callable[[str, str], str] = None,
    ) -> RAGResponse:
        """Full federated RAG query."""
        # Get federated context
        results = await self.federated_search(
            query=query,
            agent_id=agent_id,
        )

        # Format context
        context_parts = []
        for i, result in enumerate(results, 1):
            source = result.metadata.get("source", "unknown")
            kb_name = result.metadata.get("shared_kb_name", "")
            source_label = f"{source}"
            if kb_name:
                source_label += f" ({kb_name})"

            context_parts.append(f"[{i}] {source_label}:\n{result.content}")

        context_text = "\n\n".join(context_parts)

        # Generate response
        if generate_fn:
            response_text = await generate_fn(query, context_text)
        else:
            response_text = f"Found {len(results)} relevant passages.\n\n{context_text}"

        return RAGResponse(
            query=query,
            response=response_text,
            sources=[
                {
                    "chunk_id": r.chunk_id,
                    "source": r.metadata.get("source"),
                    "kb_name": r.metadata.get("shared_kb_name"),
                    "score": r.score,
                }
                for r in results
            ],
        )

    def get_federation_stats(self, agent_id: str) -> Dict[str, Any]:
        """Get federation statistics for an agent."""
        accessible_kbs = self.sharing.list_shared_kbs(agent_id)

        return {
            "accessible_shared_kbs": len(accessible_kbs),
            "total_shared_documents": sum(kb.document_count for kb in accessible_kbs),
            "kb_names": [kb.name for kb in accessible_kbs],
        }
