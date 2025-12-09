"""
Agent Marketplace Engine
Owner: Dev (Coder Agent)

Marketplace for discovering, sharing, and installing pre-built agents and workflows
with ratings, reviews, publisher verification, and trust levels.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Set
import hashlib
import uuid


class AgentCategory(Enum):
    """Categories for marketplace agents."""
    DEVELOPMENT = "development"
    SECURITY = "security"
    INFRASTRUCTURE = "infrastructure"
    DATA = "data"
    TESTING = "testing"
    DOCUMENTATION = "documentation"
    INTEGRATION = "integration"
    AUTOMATION = "automation"
    ANALYTICS = "analytics"
    OTHER = "other"


class PublisherTier(Enum):
    """Publisher verification tiers."""
    UNVERIFIED = "unverified"
    VERIFIED = "verified"
    TRUSTED = "trusted"
    OFFICIAL = "official"


class ListingStatus(Enum):
    """Status of a marketplace listing."""
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    PUBLISHED = "published"
    SUSPENDED = "suspended"
    DEPRECATED = "deprecated"
    REMOVED = "removed"


class InstallStatus(Enum):
    """Status of an agent installation."""
    PENDING = "pending"
    INSTALLING = "installing"
    INSTALLED = "installed"
    UPDATING = "updating"
    FAILED = "failed"
    UNINSTALLED = "uninstalled"


@dataclass
class Publisher:
    """A publisher in the marketplace."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    display_name: str = ""
    email: str = ""
    website: str = ""
    description: str = ""
    tier: PublisherTier = PublisherTier.UNVERIFIED
    verified_at: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.now)
    agent_count: int = 0
    total_downloads: int = 0
    average_rating: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "display_name": self.display_name,
            "tier": self.tier.value,
            "agent_count": self.agent_count,
            "total_downloads": self.total_downloads,
            "average_rating": self.average_rating,
        }


@dataclass
class AgentVersion:
    """A version of an agent."""
    version: str = ""
    release_notes: str = ""
    min_platform_version: str = "1.0.0"
    dependencies: List[str] = field(default_factory=list)
    package_hash: str = ""
    package_size: int = 0
    released_at: datetime = field(default_factory=datetime.now)
    downloads: int = 0
    is_latest: bool = False
    is_prerelease: bool = False


@dataclass
class Review:
    """A review for an agent."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    user_name: str = ""
    rating: int = 5  # 1-5 stars
    title: str = ""
    content: str = ""
    helpful_count: int = 0
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    verified_purchase: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "user_name": self.user_name,
            "rating": self.rating,
            "title": self.title,
            "content": self.content,
            "helpful_count": self.helpful_count,
            "created_at": self.created_at.isoformat(),
            "verified_purchase": self.verified_purchase,
        }


@dataclass
class AgentListing:
    """A marketplace listing for an agent."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    display_name: str = ""
    description: str = ""
    long_description: str = ""
    category: AgentCategory = AgentCategory.OTHER
    tags: List[str] = field(default_factory=list)

    # Publisher info
    publisher_id: str = ""
    publisher_name: str = ""
    publisher_tier: PublisherTier = PublisherTier.UNVERIFIED

    # Status
    status: ListingStatus = ListingStatus.DRAFT
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    published_at: Optional[datetime] = None

    # Versions
    versions: List[AgentVersion] = field(default_factory=list)
    current_version: str = ""

    # Metrics
    total_downloads: int = 0
    weekly_downloads: int = 0
    rating_count: int = 0
    average_rating: float = 0.0

    # Pricing
    is_free: bool = True
    price: float = 0.0

    # Media
    icon_url: str = ""
    screenshots: List[str] = field(default_factory=list)
    documentation_url: str = ""
    repository_url: str = ""

    # Reviews
    reviews: List[Review] = field(default_factory=list)

    def add_version(self, version: AgentVersion) -> None:
        """Add a new version."""
        # Mark previous latest as not latest
        for v in self.versions:
            v.is_latest = False
        version.is_latest = True
        self.versions.append(version)
        self.current_version = version.version
        self.updated_at = datetime.now()

    def add_review(self, review: Review) -> None:
        """Add a review and update average rating."""
        self.reviews.append(review)
        self.rating_count = len(self.reviews)
        total = sum(r.rating for r in self.reviews)
        self.average_rating = total / self.rating_count

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "display_name": self.display_name,
            "description": self.description,
            "category": self.category.value,
            "tags": self.tags,
            "publisher_name": self.publisher_name,
            "publisher_tier": self.publisher_tier.value,
            "status": self.status.value,
            "current_version": self.current_version,
            "total_downloads": self.total_downloads,
            "average_rating": self.average_rating,
            "rating_count": self.rating_count,
            "is_free": self.is_free,
            "price": self.price,
        }


@dataclass
class Installation:
    """An installed agent."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    listing_id: str = ""
    listing_name: str = ""
    installed_version: str = ""
    latest_version: str = ""
    status: InstallStatus = InstallStatus.PENDING
    installed_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    auto_update: bool = True

    @property
    def update_available(self) -> bool:
        return self.installed_version != self.latest_version


class AgentCatalog:
    """Manages the agent catalog."""

    def __init__(self):
        self._listings: Dict[str, AgentListing] = {}
        self._by_category: Dict[AgentCategory, Set[str]] = {
            cat: set() for cat in AgentCategory
        }
        self._by_tag: Dict[str, Set[str]] = {}
        self._featured: List[str] = []

    def add_listing(self, listing: AgentListing) -> AgentListing:
        """Add a listing to the catalog."""
        self._listings[listing.id] = listing
        self._by_category[listing.category].add(listing.id)
        for tag in listing.tags:
            if tag not in self._by_tag:
                self._by_tag[tag] = set()
            self._by_tag[tag].add(listing.id)
        return listing

    def get_listing(self, listing_id: str) -> Optional[AgentListing]:
        """Get a listing by ID."""
        return self._listings.get(listing_id)

    def search(
        self,
        query: str = "",
        category: Optional[AgentCategory] = None,
        tags: Optional[List[str]] = None,
        publisher_tier: Optional[PublisherTier] = None,
        min_rating: float = 0.0,
        free_only: bool = False,
        limit: int = 50,
    ) -> List[AgentListing]:
        """Search listings."""
        results = []

        for listing in self._listings.values():
            if listing.status != ListingStatus.PUBLISHED:
                continue

            # Apply filters
            if category and listing.category != category:
                continue

            if tags:
                if not any(t in listing.tags for t in tags):
                    continue

            if publisher_tier and listing.publisher_tier != publisher_tier:
                continue

            if listing.average_rating < min_rating:
                continue

            if free_only and not listing.is_free:
                continue

            # Query matching
            if query:
                query_lower = query.lower()
                if not any([
                    query_lower in listing.name.lower(),
                    query_lower in listing.display_name.lower(),
                    query_lower in listing.description.lower(),
                    any(query_lower in tag.lower() for tag in listing.tags),
                ]):
                    continue

            results.append(listing)

        # Sort by downloads and rating
        results.sort(
            key=lambda x: (x.total_downloads, x.average_rating),
            reverse=True
        )

        return results[:limit]

    def get_featured(self) -> List[AgentListing]:
        """Get featured listings."""
        return [
            self._listings[lid]
            for lid in self._featured
            if lid in self._listings
        ]

    def get_by_category(self, category: AgentCategory) -> List[AgentListing]:
        """Get listings by category."""
        return [
            self._listings[lid]
            for lid in self._by_category.get(category, set())
            if lid in self._listings and
               self._listings[lid].status == ListingStatus.PUBLISHED
        ]

    def get_trending(self, limit: int = 10) -> List[AgentListing]:
        """Get trending listings based on weekly downloads."""
        published = [
            l for l in self._listings.values()
            if l.status == ListingStatus.PUBLISHED
        ]
        published.sort(key=lambda x: x.weekly_downloads, reverse=True)
        return published[:limit]

    def get_top_rated(self, min_reviews: int = 5, limit: int = 10) -> List[AgentListing]:
        """Get top rated listings."""
        published = [
            l for l in self._listings.values()
            if l.status == ListingStatus.PUBLISHED and l.rating_count >= min_reviews
        ]
        published.sort(key=lambda x: x.average_rating, reverse=True)
        return published[:limit]


class PublisherRegistry:
    """Manages publisher accounts."""

    def __init__(self):
        self._publishers: Dict[str, Publisher] = {}

    def register(self, publisher: Publisher) -> Publisher:
        """Register a new publisher."""
        self._publishers[publisher.id] = publisher
        return publisher

    def get(self, publisher_id: str) -> Optional[Publisher]:
        """Get a publisher by ID."""
        return self._publishers.get(publisher_id)

    def verify(self, publisher_id: str, tier: PublisherTier) -> bool:
        """Verify a publisher."""
        publisher = self._publishers.get(publisher_id)
        if not publisher:
            return False
        publisher.tier = tier
        publisher.verified_at = datetime.now()
        return True

    def get_by_tier(self, tier: PublisherTier) -> List[Publisher]:
        """Get publishers by tier."""
        return [p for p in self._publishers.values() if p.tier == tier]


class InstallationManager:
    """Manages agent installations."""

    def __init__(self, catalog: AgentCatalog):
        self._catalog = catalog
        self._installations: Dict[str, Installation] = {}

    def install(self, listing_id: str, version: Optional[str] = None) -> Optional[Installation]:
        """Install an agent."""
        listing = self._catalog.get_listing(listing_id)
        if not listing or listing.status != ListingStatus.PUBLISHED:
            return None

        # Get version to install
        target_version = version or listing.current_version
        version_obj = next(
            (v for v in listing.versions if v.version == target_version),
            None
        )
        if not version_obj:
            return None

        # Create installation
        installation = Installation(
            listing_id=listing_id,
            listing_name=listing.name,
            installed_version=target_version,
            latest_version=listing.current_version,
            status=InstallStatus.INSTALLING,
        )

        # Simulate installation
        installation.status = InstallStatus.INSTALLED
        installation.installed_at = datetime.now()

        # Update download counts
        listing.total_downloads += 1
        listing.weekly_downloads += 1
        version_obj.downloads += 1

        self._installations[installation.id] = installation
        return installation

    def uninstall(self, installation_id: str) -> bool:
        """Uninstall an agent."""
        installation = self._installations.get(installation_id)
        if not installation:
            return False
        installation.status = InstallStatus.UNINSTALLED
        return True

    def update(self, installation_id: str) -> bool:
        """Update an installed agent."""
        installation = self._installations.get(installation_id)
        if not installation:
            return False

        listing = self._catalog.get_listing(installation.listing_id)
        if not listing:
            return False

        installation.status = InstallStatus.UPDATING
        installation.installed_version = listing.current_version
        installation.latest_version = listing.current_version
        installation.status = InstallStatus.INSTALLED
        installation.updated_at = datetime.now()

        return True

    def get_installed(self) -> List[Installation]:
        """Get all installed agents."""
        return [
            i for i in self._installations.values()
            if i.status == InstallStatus.INSTALLED
        ]

    def get_updates_available(self) -> List[Installation]:
        """Get installations with updates available."""
        return [
            i for i in self._installations.values()
            if i.status == InstallStatus.INSTALLED and i.update_available
        ]


class MarketplaceEngine:
    """
    Main marketplace engine for agent discovery and distribution.

    Features:
    - Agent catalog with search and filtering
    - Publisher verification and trust levels
    - Version management
    - Reviews and ratings
    - Installation management
    """

    def __init__(self):
        self.catalog = AgentCatalog()
        self.publishers = PublisherRegistry()
        self.installations = InstallationManager(self.catalog)
        self._initialize_sample_data()

    def _initialize_sample_data(self):
        """Initialize with sample marketplace data."""
        # Create official publisher
        official = Publisher(
            name="anthropic",
            display_name="Anthropic Official",
            email="agents@anthropic.com",
            description="Official agents from the platform team",
            tier=PublisherTier.OFFICIAL,
        )
        self.publishers.register(official)

        # Create sample listings
        listings = [
            AgentListing(
                name="code-reviewer",
                display_name="Code Review Assistant",
                description="AI-powered code review with pattern detection and suggestions",
                category=AgentCategory.DEVELOPMENT,
                tags=["code-review", "quality", "ai"],
                publisher_id=official.id,
                publisher_name=official.display_name,
                publisher_tier=official.tier,
                status=ListingStatus.PUBLISHED,
                total_downloads=5420,
                weekly_downloads=342,
                average_rating=4.7,
                rating_count=128,
            ),
            AgentListing(
                name="security-scanner",
                display_name="Security Scanner",
                description="Continuous security scanning with OWASP detection",
                category=AgentCategory.SECURITY,
                tags=["security", "owasp", "vulnerability"],
                publisher_id=official.id,
                publisher_name=official.display_name,
                publisher_tier=official.tier,
                status=ListingStatus.PUBLISHED,
                total_downloads=3210,
                weekly_downloads=189,
                average_rating=4.8,
                rating_count=89,
            ),
            AgentListing(
                name="test-generator",
                display_name="AI Test Generator",
                description="Automatically generate test cases from code",
                category=AgentCategory.TESTING,
                tags=["testing", "automation", "ai"],
                publisher_id=official.id,
                publisher_name=official.display_name,
                publisher_tier=official.tier,
                status=ListingStatus.PUBLISHED,
                total_downloads=4150,
                weekly_downloads=267,
                average_rating=4.5,
                rating_count=156,
            ),
        ]

        for listing in listings:
            listing.add_version(AgentVersion(
                version="1.0.0",
                release_notes="Initial release",
            ))
            self.catalog.add_listing(listing)

    def publish_agent(
        self,
        name: str,
        display_name: str,
        description: str,
        category: AgentCategory,
        publisher_id: str,
        version: str = "1.0.0",
        tags: Optional[List[str]] = None,
    ) -> Optional[AgentListing]:
        """Publish a new agent to the marketplace."""
        publisher = self.publishers.get(publisher_id)
        if not publisher:
            return None

        listing = AgentListing(
            name=name,
            display_name=display_name,
            description=description,
            category=category,
            tags=tags or [],
            publisher_id=publisher_id,
            publisher_name=publisher.display_name,
            publisher_tier=publisher.tier,
            status=ListingStatus.PENDING_REVIEW if publisher.tier == PublisherTier.UNVERIFIED else ListingStatus.PUBLISHED,
        )

        listing.add_version(AgentVersion(
            version=version,
            release_notes="Initial release",
        ))

        if listing.status == ListingStatus.PUBLISHED:
            listing.published_at = datetime.now()

        self.catalog.add_listing(listing)
        publisher.agent_count += 1

        return listing

    def search_agents(
        self,
        query: str = "",
        category: Optional[AgentCategory] = None,
        tags: Optional[List[str]] = None,
        min_rating: float = 0.0,
        free_only: bool = True,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Search for agents in the marketplace."""
        results = self.catalog.search(
            query=query,
            category=category,
            tags=tags,
            min_rating=min_rating,
            free_only=free_only,
            limit=limit,
        )
        return [r.to_dict() for r in results]

    def install_agent(self, listing_id: str, version: Optional[str] = None) -> Optional[str]:
        """Install an agent from the marketplace."""
        installation = self.installations.install(listing_id, version)
        return installation.id if installation else None

    def get_marketplace_stats(self) -> Dict[str, Any]:
        """Get overall marketplace statistics."""
        listings = list(self.catalog._listings.values())
        published = [l for l in listings if l.status == ListingStatus.PUBLISHED]

        return {
            "total_listings": len(published),
            "total_publishers": len(self.publishers._publishers),
            "total_downloads": sum(l.total_downloads for l in published),
            "categories": {
                cat.value: len(self.catalog._by_category.get(cat, set()))
                for cat in AgentCategory
            },
            "top_rated": [l.to_dict() for l in self.catalog.get_top_rated(5)],
            "trending": [l.to_dict() for l in self.catalog.get_trending(5)],
        }


# Global instance
marketplace_engine = MarketplaceEngine()
