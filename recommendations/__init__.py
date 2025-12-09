"""
Recommendation Engine

Content recommendations, workflow suggestions, and personalization.
"""

from .engine import (
    RecommendationEngine,
    Recommendation,
    RecommendationType,
    RecommendationContext,
)

from .collaborative import (
    CollaborativeFilter,
    UserSimilarity,
    ItemSimilarity,
)

from .content_based import (
    ContentBasedFilter,
    FeatureExtractor,
    ContentSimilarity,
)

from .personalization import (
    PersonalizationEngine,
    UserProfile,
    UserPreferences,
    BehaviorTracker,
)

__all__ = [
    # Engine
    "RecommendationEngine",
    "Recommendation",
    "RecommendationType",
    "RecommendationContext",
    # Collaborative
    "CollaborativeFilter",
    "UserSimilarity",
    "ItemSimilarity",
    # Content-based
    "ContentBasedFilter",
    "FeatureExtractor",
    "ContentSimilarity",
    # Personalization
    "PersonalizationEngine",
    "UserProfile",
    "UserPreferences",
    "BehaviorTracker",
]
