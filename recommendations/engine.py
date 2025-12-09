"""
Recommendation Engine

Core recommendation system with multiple algorithms.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Set
from datetime import datetime, timedelta
from enum import Enum
import uuid
import math


class RecommendationType(Enum):
    """Types of recommendations."""
    CONTENT = "content"          # Content/document recommendations
    ACTION = "action"            # Suggested actions
    QUERY = "query"              # Query suggestions
    WORKFLOW = "workflow"        # Workflow suggestions
    INSIGHT = "insight"          # Insight recommendations
    USER = "user"                # User recommendations
    LEARNING = "learning"        # Learning resources


class RecommendationReason(Enum):
    """Reasons for recommendations."""
    SIMILAR_USERS = "similar_users"
    SIMILAR_CONTENT = "similar_content"
    TRENDING = "trending"
    FREQUENTLY_USED = "frequently_used"
    RECENTLY_VIEWED = "recently_viewed"
    COMPLEMENTARY = "complementary"
    PERSONALIZED = "personalized"
    POPULAR = "popular"


@dataclass
class Recommendation:
    """A single recommendation."""
    id: str
    item_id: str
    item_type: RecommendationType
    title: str
    description: str = ""

    # Scoring
    score: float = 0.0
    confidence: float = 0.0

    # Reasoning
    reason: RecommendationReason = RecommendationReason.PERSONALIZED
    explanation: str = ""

    # Context
    context: Dict[str, Any] = field(default_factory=dict)

    # Metadata
    created_at: datetime = field(default_factory=datetime.now)
    expires_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "item_id": self.item_id,
            "type": self.item_type.value,
            "title": self.title,
            "description": self.description,
            "score": self.score,
            "confidence": self.confidence,
            "reason": self.reason.value,
            "explanation": self.explanation,
        }


@dataclass
class RecommendationContext:
    """Context for generating recommendations."""
    user_id: str
    session_id: Optional[str] = None

    # Current activity
    current_item: Optional[str] = None
    current_page: Optional[str] = None
    current_action: Optional[str] = None

    # History
    recent_items: List[str] = field(default_factory=list)
    recent_queries: List[str] = field(default_factory=list)
    recent_actions: List[str] = field(default_factory=list)

    # Filters
    exclude_items: Set[str] = field(default_factory=set)
    include_types: List[RecommendationType] = field(default_factory=list)

    # Preferences
    max_recommendations: int = 10
    diversity_factor: float = 0.3  # 0 = most relevant, 1 = most diverse


@dataclass
class Item:
    """An item that can be recommended."""
    id: str
    item_type: RecommendationType
    title: str
    description: str = ""

    # Features for content-based filtering
    features: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)

    # Popularity metrics
    view_count: int = 0
    interaction_count: int = 0
    rating_sum: float = 0.0
    rating_count: int = 0

    # Metadata
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    @property
    def average_rating(self) -> float:
        return self.rating_sum / self.rating_count if self.rating_count > 0 else 0.0


@dataclass
class UserInteraction:
    """A user interaction with an item."""
    user_id: str
    item_id: str
    interaction_type: str  # view, click, like, save, share
    rating: Optional[float] = None
    timestamp: datetime = field(default_factory=datetime.now)
    context: Dict[str, Any] = field(default_factory=dict)


class RecommendationEngine:
    """
    Core recommendation engine.

    Combines multiple recommendation strategies:
    - Collaborative filtering
    - Content-based filtering
    - Popularity-based
    - Context-aware
    """

    def __init__(self):
        self._items: Dict[str, Item] = {}
        self._interactions: List[UserInteraction] = []
        self._user_interactions: Dict[str, List[UserInteraction]] = {}
        self._item_interactions: Dict[str, List[UserInteraction]] = {}

        # Algorithm weights
        self._weights = {
            "collaborative": 0.4,
            "content": 0.3,
            "popularity": 0.2,
            "context": 0.1,
        }

        # Caches
        self._similarity_cache: Dict[str, Dict[str, float]] = {}
        self._user_vectors: Dict[str, List[float]] = {}

    def add_item(self, item: Item) -> None:
        """Add an item to the recommendation system."""
        self._items[item.id] = item

    def record_interaction(self, interaction: UserInteraction) -> None:
        """Record a user interaction."""
        self._interactions.append(interaction)

        # Index by user
        if interaction.user_id not in self._user_interactions:
            self._user_interactions[interaction.user_id] = []
        self._user_interactions[interaction.user_id].append(interaction)

        # Index by item
        if interaction.item_id not in self._item_interactions:
            self._item_interactions[interaction.item_id] = []
        self._item_interactions[interaction.item_id].append(interaction)

        # Update item stats
        item = self._items.get(interaction.item_id)
        if item:
            if interaction.interaction_type == "view":
                item.view_count += 1
            item.interaction_count += 1
            if interaction.rating is not None:
                item.rating_sum += interaction.rating
                item.rating_count += 1

        # Invalidate caches
        self._invalidate_user_cache(interaction.user_id)

    def get_recommendations(
        self,
        context: RecommendationContext
    ) -> List[Recommendation]:
        """Get recommendations for a user."""
        candidates = self._get_candidates(context)

        # Score candidates using multiple algorithms
        scored = []
        for item_id in candidates:
            item = self._items.get(item_id)
            if not item:
                continue

            scores = {
                "collaborative": self._collaborative_score(context.user_id, item_id),
                "content": self._content_score(context, item),
                "popularity": self._popularity_score(item),
                "context": self._context_score(context, item),
            }

            # Weighted combination
            total_score = sum(
                scores[algo] * self._weights[algo]
                for algo in scores
            )

            # Determine primary reason
            reason = self._get_recommendation_reason(scores)

            scored.append({
                "item": item,
                "score": total_score,
                "scores": scores,
                "reason": reason,
            })

        # Sort by score
        scored.sort(key=lambda x: x["score"], reverse=True)

        # Apply diversity
        diverse = self._apply_diversity(scored, context.diversity_factor)

        # Convert to recommendations
        recommendations = []
        for i, entry in enumerate(diverse[:context.max_recommendations]):
            item = entry["item"]
            recommendations.append(Recommendation(
                id=str(uuid.uuid4()),
                item_id=item.id,
                item_type=item.item_type,
                title=item.title,
                description=item.description,
                score=entry["score"],
                confidence=min(entry["score"], 1.0),
                reason=entry["reason"],
                explanation=self._generate_explanation(entry),
            ))

        return recommendations

    def _get_candidates(self, context: RecommendationContext) -> List[str]:
        """Get candidate items for recommendation."""
        candidates = set()

        for item_id, item in self._items.items():
            # Exclude already excluded items
            if item_id in context.exclude_items:
                continue

            # Filter by type if specified
            if context.include_types:
                if item.item_type not in context.include_types:
                    continue

            candidates.add(item_id)

        return list(candidates)

    def _collaborative_score(self, user_id: str, item_id: str) -> float:
        """Calculate collaborative filtering score."""
        # User-based collaborative filtering
        user_interactions = self._user_interactions.get(user_id, [])
        if not user_interactions:
            return 0.0

        # Find similar users who interacted with this item
        item_interactions = self._item_interactions.get(item_id, [])
        if not item_interactions:
            return 0.0

        # Get users who liked this item
        item_users = {
            i.user_id for i in item_interactions
            if i.rating and i.rating >= 4.0
        }

        if not item_users:
            return 0.0

        # Calculate similarity to current user
        current_user_items = {i.item_id for i in user_interactions}

        max_similarity = 0.0
        for other_user_id in item_users:
            if other_user_id == user_id:
                continue

            other_interactions = self._user_interactions.get(other_user_id, [])
            other_items = {i.item_id for i in other_interactions}

            # Jaccard similarity
            intersection = len(current_user_items & other_items)
            union = len(current_user_items | other_items)
            similarity = intersection / union if union > 0 else 0

            max_similarity = max(max_similarity, similarity)

        return max_similarity

    def _content_score(self, context: RecommendationContext, item: Item) -> float:
        """Calculate content-based score."""
        if not context.recent_items:
            return 0.0

        # Get features of recent items
        recent_features: List[Set[str]] = []
        for recent_id in context.recent_items[-5:]:
            recent_item = self._items.get(recent_id)
            if recent_item:
                recent_features.append(set(recent_item.tags))

        if not recent_features:
            return 0.0

        # Calculate similarity to item
        item_features = set(item.tags)
        if not item_features:
            return 0.0

        # Average similarity to recent items
        similarities = []
        for features in recent_features:
            intersection = len(item_features & features)
            union = len(item_features | features)
            similarity = intersection / union if union > 0 else 0
            similarities.append(similarity)

        return sum(similarities) / len(similarities)

    def _popularity_score(self, item: Item) -> float:
        """Calculate popularity-based score."""
        # Combine view count and rating
        view_score = math.log(1 + item.view_count) / 10
        rating_score = item.average_rating / 5.0 if item.rating_count > 0 else 0.5

        return 0.3 * view_score + 0.7 * rating_score

    def _context_score(self, context: RecommendationContext, item: Item) -> float:
        """Calculate context-aware score."""
        score = 0.0

        # Boost if similar to current item
        if context.current_item:
            current_item = self._items.get(context.current_item)
            if current_item:
                current_tags = set(current_item.tags)
                item_tags = set(item.tags)
                if current_tags and item_tags:
                    overlap = len(current_tags & item_tags)
                    score += overlap * 0.1

        # Boost based on recent actions
        if context.recent_actions:
            # Map actions to item types
            action_type_map = {
                "view_report": RecommendationType.CONTENT,
                "run_query": RecommendationType.QUERY,
                "view_insight": RecommendationType.INSIGHT,
            }
            recent_action = context.recent_actions[-1] if context.recent_actions else None
            if recent_action:
                expected_type = action_type_map.get(recent_action)
                if expected_type and item.item_type == expected_type:
                    score += 0.2

        return min(score, 1.0)

    def _get_recommendation_reason(
        self,
        scores: Dict[str, float]
    ) -> RecommendationReason:
        """Determine primary recommendation reason."""
        max_algo = max(scores, key=scores.get)

        reason_map = {
            "collaborative": RecommendationReason.SIMILAR_USERS,
            "content": RecommendationReason.SIMILAR_CONTENT,
            "popularity": RecommendationReason.POPULAR,
            "context": RecommendationReason.PERSONALIZED,
        }

        return reason_map.get(max_algo, RecommendationReason.PERSONALIZED)

    def _apply_diversity(
        self,
        scored: List[Dict],
        diversity_factor: float
    ) -> List[Dict]:
        """Apply diversity to recommendations."""
        if diversity_factor == 0 or len(scored) <= 1:
            return scored

        # Use maximal marginal relevance (MMR)
        selected = [scored[0]]
        remaining = scored[1:]

        while remaining and len(selected) < len(scored):
            best_score = -1
            best_idx = 0

            for i, candidate in enumerate(remaining):
                # Relevance score
                relevance = candidate["score"]

                # Diversity score (dissimilarity to selected items)
                max_similarity = 0
                for selected_item in selected:
                    similarity = self._item_similarity(
                        candidate["item"].id,
                        selected_item["item"].id
                    )
                    max_similarity = max(max_similarity, similarity)

                diversity = 1 - max_similarity

                # MMR score
                mmr = (1 - diversity_factor) * relevance + diversity_factor * diversity

                if mmr > best_score:
                    best_score = mmr
                    best_idx = i

            selected.append(remaining.pop(best_idx))

        return selected

    def _item_similarity(self, item_id_1: str, item_id_2: str) -> float:
        """Calculate similarity between two items."""
        # Check cache
        cache_key = f"{item_id_1}:{item_id_2}"
        if cache_key in self._similarity_cache:
            return self._similarity_cache.get(cache_key, {}).get("similarity", 0)

        item1 = self._items.get(item_id_1)
        item2 = self._items.get(item_id_2)

        if not item1 or not item2:
            return 0.0

        # Tag-based similarity
        tags1 = set(item1.tags)
        tags2 = set(item2.tags)

        if not tags1 or not tags2:
            return 0.0

        intersection = len(tags1 & tags2)
        union = len(tags1 | tags2)

        similarity = intersection / union if union > 0 else 0

        # Cache result
        self._similarity_cache[cache_key] = {"similarity": similarity}

        return similarity

    def _generate_explanation(self, entry: Dict) -> str:
        """Generate explanation for recommendation."""
        reason = entry["reason"]
        item = entry["item"]

        explanations = {
            RecommendationReason.SIMILAR_USERS: f"Users like you often view {item.title}",
            RecommendationReason.SIMILAR_CONTENT: f"Similar to items you've viewed recently",
            RecommendationReason.POPULAR: f"Popular among all users",
            RecommendationReason.PERSONALIZED: f"Recommended based on your activity",
            RecommendationReason.TRENDING: f"Trending right now",
            RecommendationReason.FREQUENTLY_USED: f"Frequently used by you",
        }

        return explanations.get(reason, "Recommended for you")

    def _invalidate_user_cache(self, user_id: str) -> None:
        """Invalidate caches for a user."""
        self._user_vectors.pop(user_id, None)

    def set_algorithm_weights(self, weights: Dict[str, float]) -> None:
        """Set algorithm weights."""
        total = sum(weights.values())
        self._weights = {k: v / total for k, v in weights.items()}

    def get_similar_items(
        self,
        item_id: str,
        limit: int = 10
    ) -> List[Tuple[str, float]]:
        """Get items similar to a given item."""
        similarities = []

        for other_id in self._items:
            if other_id == item_id:
                continue

            similarity = self._item_similarity(item_id, other_id)
            if similarity > 0:
                similarities.append((other_id, similarity))

        similarities.sort(key=lambda x: x[1], reverse=True)
        return similarities[:limit]

    def get_trending_items(
        self,
        item_type: Optional[RecommendationType] = None,
        hours: int = 24,
        limit: int = 10
    ) -> List[Item]:
        """Get trending items."""
        cutoff = datetime.now() - timedelta(hours=hours)

        # Count recent interactions
        item_counts: Dict[str, int] = {}
        for interaction in self._interactions:
            if interaction.timestamp >= cutoff:
                item_id = interaction.item_id
                item_counts[item_id] = item_counts.get(item_id, 0) + 1

        # Filter and sort
        trending = []
        for item_id, count in item_counts.items():
            item = self._items.get(item_id)
            if item:
                if item_type and item.item_type != item_type:
                    continue
                trending.append((item, count))

        trending.sort(key=lambda x: x[1], reverse=True)
        return [item for item, _ in trending[:limit]]


# Global recommendation engine
recommendation_engine = RecommendationEngine()


# Helper to create Tuple type hint
from typing import Tuple
