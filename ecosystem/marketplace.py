"""
Agent Marketplace
Owner: Dev (Coder Agent)

Discover, publish, and install pre-built agents.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid

logger = logging.getLogger(__name__)


class ListingStatus(str, Enum):
    """Listing status."""
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    PUBLISHED = "published"
    SUSPENDED = "suspended"
    ARCHIVED = "archived"


class PricingModel(str, Enum):
    """Pricing models."""
    FREE = "free"
    ONE_TIME = "one_time"
    SUBSCRIPTION = "subscription"
    USAGE_BASED = "usage_based"


class AgentCategory(str, Enum):
    """Agent categories."""
    AUTOMATION = "automation"
    ANALYTICS = "analytics"
    CUSTOMER_SERVICE = "customer_service"
    DATA_PROCESSING = "data_processing"
    DEVELOPMENT = "development"
    INTEGRATION = "integration"
    SECURITY = "security"
    UTILITIES = "utilities"
    OTHER = "other"


@dataclass
class Review:
    """A marketplace review."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    listing_id: str = ""
    user_id: str = ""
    user_name: str = ""

    # Content
    rating: int = 5  # 1-5
    title: str = ""
    body: str = ""

    # Metadata
    verified_purchase: bool = False
    helpful_count: int = 0

    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "user_name": self.user_name,
            "rating": self.rating,
            "title": self.title,
            "body": self.body,
            "verified_purchase": self.verified_purchase,
            "helpful_count": self.helpful_count,
            "created_at": self.created_at.isoformat(),
        }


@dataclass
class Purchase:
    """A marketplace purchase."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    listing_id: str = ""
    user_id: str = ""
    organization_id: str = ""

    # Pricing
    pricing_model: PricingModel = PricingModel.FREE
    price_paid: float = 0.0
    currency: str = "USD"

    # License
    license_key: str = ""
    license_type: str = "standard"
    seats: int = 1

    # Status
    is_active: bool = True
    expires_at: Optional[datetime] = None

    # Timestamps
    purchased_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "listing_id": self.listing_id,
            "pricing_model": self.pricing_model.value,
            "price_paid": self.price_paid,
            "is_active": self.is_active,
            "purchased_at": self.purchased_at.isoformat(),
        }


@dataclass
class MarketplaceAgent:
    """An agent package for the marketplace."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    version: str = "1.0.0"
    description: str = ""

    # Code
    source_url: str = ""
    package_url: str = ""
    checksum: str = ""

    # Configuration
    config_schema: Dict[str, Any] = field(default_factory=dict)
    required_permissions: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)

    # Requirements
    min_platform_version: str = "1.0.0"
    supported_features: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "required_permissions": self.required_permissions,
        }


@dataclass
class AgentListing:
    """A marketplace listing."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    slug: str = ""

    # Agent
    agent: MarketplaceAgent = field(default_factory=MarketplaceAgent)

    # Publisher
    publisher_id: str = ""
    publisher_name: str = ""
    publisher_verified: bool = False

    # Metadata
    title: str = ""
    short_description: str = ""
    long_description: str = ""
    category: AgentCategory = AgentCategory.OTHER
    tags: List[str] = field(default_factory=list)

    # Media
    icon_url: str = ""
    screenshots: List[str] = field(default_factory=list)
    demo_url: str = ""
    documentation_url: str = ""

    # Pricing
    pricing_model: PricingModel = PricingModel.FREE
    price: float = 0.0
    currency: str = "USD"

    # Status
    status: ListingStatus = ListingStatus.DRAFT
    featured: bool = False

    # Stats
    install_count: int = 0
    rating_average: float = 0.0
    rating_count: int = 0
    reviews: List[Review] = field(default_factory=list)

    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    published_at: Optional[datetime] = None

    def update_rating(self):
        """Update average rating."""
        if self.reviews:
            self.rating_average = sum(r.rating for r in self.reviews) / len(self.reviews)
            self.rating_count = len(self.reviews)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "slug": self.slug,
            "title": self.title,
            "short_description": self.short_description,
            "category": self.category.value,
            "publisher_name": self.publisher_name,
            "publisher_verified": self.publisher_verified,
            "pricing_model": self.pricing_model.value,
            "price": self.price,
            "status": self.status.value,
            "install_count": self.install_count,
            "rating_average": self.rating_average,
            "rating_count": self.rating_count,
            "featured": self.featured,
        }

    def to_full_dict(self) -> Dict[str, Any]:
        """Full listing details."""
        base = self.to_dict()
        base.update({
            "long_description": self.long_description,
            "tags": self.tags,
            "icon_url": self.icon_url,
            "screenshots": self.screenshots,
            "documentation_url": self.documentation_url,
            "agent": self.agent.to_dict(),
            "reviews": [r.to_dict() for r in self.reviews[:10]],
        })
        return base


class AgentMarketplace:
    """
    Agent marketplace for discovering and publishing agents.

    Features:
    - Browse and search agents
    - Publish new agents
    - Reviews and ratings
    - Purchase and licensing
    """

    def __init__(self):
        self._listings: Dict[str, AgentListing] = {}
        self._purchases: Dict[str, Purchase] = {}
        self._user_purchases: Dict[str, List[str]] = {}  # user_id -> purchase_ids

    async def create_listing(
        self,
        publisher_id: str,
        publisher_name: str,
        agent: MarketplaceAgent,
        title: str,
        short_description: str,
        category: AgentCategory = AgentCategory.OTHER,
    ) -> AgentListing:
        """Create a new listing."""
        slug = title.lower().replace(" ", "-")

        listing = AgentListing(
            slug=slug,
            agent=agent,
            publisher_id=publisher_id,
            publisher_name=publisher_name,
            title=title,
            short_description=short_description,
            category=category,
        )

        self._listings[listing.id] = listing
        logger.info(f"Created listing: {title}")
        return listing

    async def update_listing(
        self,
        listing_id: str,
        updates: Dict[str, Any],
    ) -> Optional[AgentListing]:
        """Update a listing."""
        listing = self._listings.get(listing_id)
        if not listing:
            return None

        for key, value in updates.items():
            if hasattr(listing, key):
                setattr(listing, key, value)

        listing.updated_at = datetime.utcnow()
        return listing

    async def submit_for_review(
        self,
        listing_id: str,
    ) -> bool:
        """Submit listing for review."""
        listing = self._listings.get(listing_id)
        if not listing:
            return False

        if listing.status != ListingStatus.DRAFT:
            return False

        listing.status = ListingStatus.PENDING_REVIEW
        logger.info(f"Listing {listing_id} submitted for review")
        return True

    async def publish_listing(
        self,
        listing_id: str,
    ) -> bool:
        """Publish a listing (admin action)."""
        listing = self._listings.get(listing_id)
        if not listing:
            return False

        listing.status = ListingStatus.PUBLISHED
        listing.published_at = datetime.utcnow()
        logger.info(f"Listing {listing_id} published")
        return True

    async def get_listing(
        self,
        listing_id: str = None,
        slug: str = None,
    ) -> Optional[AgentListing]:
        """Get a listing by ID or slug."""
        if listing_id:
            return self._listings.get(listing_id)

        if slug:
            for listing in self._listings.values():
                if listing.slug == slug:
                    return listing
        return None

    async def search_listings(
        self,
        query: str = None,
        category: AgentCategory = None,
        pricing: PricingModel = None,
        min_rating: float = None,
        featured_only: bool = False,
        limit: int = 20,
        offset: int = 0,
    ) -> List[AgentListing]:
        """Search marketplace listings."""
        results = [
            l for l in self._listings.values()
            if l.status == ListingStatus.PUBLISHED
        ]

        # Apply filters
        if query:
            query_lower = query.lower()
            results = [
                l for l in results
                if query_lower in l.title.lower()
                or query_lower in l.short_description.lower()
                or any(query_lower in tag for tag in l.tags)
            ]

        if category:
            results = [l for l in results if l.category == category]

        if pricing:
            results = [l for l in results if l.pricing_model == pricing]

        if min_rating:
            results = [l for l in results if l.rating_average >= min_rating]

        if featured_only:
            results = [l for l in results if l.featured]

        # Sort by popularity
        results = sorted(results, key=lambda l: l.install_count, reverse=True)

        return results[offset:offset + limit]

    async def get_featured(self, limit: int = 10) -> List[AgentListing]:
        """Get featured listings."""
        return await self.search_listings(featured_only=True, limit=limit)

    async def get_popular(self, limit: int = 10) -> List[AgentListing]:
        """Get popular listings."""
        return await self.search_listings(limit=limit)

    async def get_by_category(
        self,
        category: AgentCategory,
        limit: int = 20,
    ) -> List[AgentListing]:
        """Get listings by category."""
        return await self.search_listings(category=category, limit=limit)

    async def purchase(
        self,
        listing_id: str,
        user_id: str,
        organization_id: str = "",
    ) -> Purchase:
        """Purchase a listing."""
        listing = self._listings.get(listing_id)
        if not listing:
            raise ValueError("Listing not found")

        if listing.status != ListingStatus.PUBLISHED:
            raise ValueError("Listing not available")

        # Check if already purchased
        existing = await self.get_user_purchase(user_id, listing_id)
        if existing and existing.is_active:
            raise ValueError("Already purchased")

        purchase = Purchase(
            listing_id=listing_id,
            user_id=user_id,
            organization_id=organization_id,
            pricing_model=listing.pricing_model,
            price_paid=listing.price,
            currency=listing.currency,
            license_key=str(uuid.uuid4()),
        )

        self._purchases[purchase.id] = purchase

        if user_id not in self._user_purchases:
            self._user_purchases[user_id] = []
        self._user_purchases[user_id].append(purchase.id)

        # Update install count
        listing.install_count += 1

        logger.info(f"Purchase completed: {purchase.id}")
        return purchase

    async def get_user_purchase(
        self,
        user_id: str,
        listing_id: str,
    ) -> Optional[Purchase]:
        """Get user's purchase for a listing."""
        purchase_ids = self._user_purchases.get(user_id, [])
        for pid in purchase_ids:
            purchase = self._purchases.get(pid)
            if purchase and purchase.listing_id == listing_id:
                return purchase
        return None

    async def get_user_purchases(self, user_id: str) -> List[Purchase]:
        """Get all purchases for a user."""
        purchase_ids = self._user_purchases.get(user_id, [])
        return [self._purchases[pid] for pid in purchase_ids if pid in self._purchases]

    async def add_review(
        self,
        listing_id: str,
        user_id: str,
        user_name: str,
        rating: int,
        title: str,
        body: str,
    ) -> Review:
        """Add a review to a listing."""
        listing = self._listings.get(listing_id)
        if not listing:
            raise ValueError("Listing not found")

        # Check for verified purchase
        purchase = await self.get_user_purchase(user_id, listing_id)

        review = Review(
            listing_id=listing_id,
            user_id=user_id,
            user_name=user_name,
            rating=max(1, min(5, rating)),  # Clamp to 1-5
            title=title,
            body=body,
            verified_purchase=purchase is not None,
        )

        listing.reviews.append(review)
        listing.update_rating()

        logger.info(f"Review added to {listing_id}")
        return review

    async def get_reviews(
        self,
        listing_id: str,
        limit: int = 20,
        offset: int = 0,
    ) -> List[Review]:
        """Get reviews for a listing."""
        listing = self._listings.get(listing_id)
        if not listing:
            return []

        # Sort by helpful count, then date
        reviews = sorted(
            listing.reviews,
            key=lambda r: (r.helpful_count, r.created_at),
            reverse=True,
        )
        return reviews[offset:offset + limit]

    async def mark_review_helpful(
        self,
        listing_id: str,
        review_id: str,
    ) -> bool:
        """Mark a review as helpful."""
        listing = self._listings.get(listing_id)
        if not listing:
            return False

        for review in listing.reviews:
            if review.id == review_id:
                review.helpful_count += 1
                return True
        return False

    async def install_agent(
        self,
        listing_id: str,
        user_id: str,
    ) -> Dict[str, Any]:
        """Install an agent from a listing."""
        listing = self._listings.get(listing_id)
        if not listing:
            raise ValueError("Listing not found")

        # Check purchase for paid agents
        if listing.pricing_model != PricingModel.FREE:
            purchase = await self.get_user_purchase(user_id, listing_id)
            if not purchase or not purchase.is_active:
                raise ValueError("Purchase required")

        # Return installation info
        return {
            "agent_id": listing.agent.id,
            "name": listing.agent.name,
            "version": listing.agent.version,
            "package_url": listing.agent.package_url,
            "config_schema": listing.agent.config_schema,
            "required_permissions": listing.agent.required_permissions,
        }

    def get_stats(self) -> Dict[str, Any]:
        """Get marketplace statistics."""
        listings = list(self._listings.values())
        published = [l for l in listings if l.status == ListingStatus.PUBLISHED]

        return {
            "total_listings": len(listings),
            "published_listings": len(published),
            "total_installs": sum(l.install_count for l in published),
            "total_purchases": len(self._purchases),
            "by_category": {
                cat.value: len([l for l in published if l.category == cat])
                for cat in AgentCategory
            },
        }
