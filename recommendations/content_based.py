"""
Content-Based Filtering

Feature extraction and content similarity for recommendations.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Set, Tuple
from datetime import datetime
import math
import re
from collections import Counter


@dataclass
class ContentFeatures:
    """Features extracted from content."""
    item_id: str

    # Text features
    keywords: List[str] = field(default_factory=list)
    entities: List[str] = field(default_factory=list)
    topics: List[str] = field(default_factory=list)

    # Categorical features
    category: str = ""
    subcategory: str = ""
    tags: List[str] = field(default_factory=list)

    # Numerical features
    numeric_features: Dict[str, float] = field(default_factory=dict)

    # Vector representation
    feature_vector: List[float] = field(default_factory=list)


@dataclass
class ContentSimilarity:
    """Similarity between two content items."""
    item_id_1: str
    item_id_2: str
    similarity: float
    feature_contributions: Dict[str, float] = field(default_factory=dict)


class FeatureExtractor:
    """
    Extracts features from content for similarity computation.
    """

    def __init__(self):
        self._stop_words = {
            "the", "a", "an", "is", "are", "was", "were", "be", "been",
            "being", "have", "has", "had", "do", "does", "did", "will",
            "would", "could", "should", "may", "might", "must", "shall",
            "can", "need", "dare", "ought", "used", "to", "of", "in",
            "for", "on", "with", "at", "by", "from", "as", "into",
            "through", "during", "before", "after", "above", "below",
            "between", "under", "again", "further", "then", "once",
            "here", "there", "when", "where", "why", "how", "all",
            "each", "few", "more", "most", "other", "some", "such",
            "no", "nor", "not", "only", "own", "same", "so", "than",
            "too", "very", "just", "and", "but", "if", "or", "because",
            "until", "while", "this", "that", "these", "those", "what",
            "which", "who", "whom", "their", "its", "his", "her", "your"
        }

    def extract(
        self,
        item_id: str,
        text: str,
        category: str = "",
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> ContentFeatures:
        """Extract features from content."""
        features = ContentFeatures(item_id=item_id)

        # Extract text features
        features.keywords = self._extract_keywords(text)
        features.entities = self._extract_entities(text)

        # Set categorical features
        features.category = category
        features.tags = tags or []

        # Extract topics (simplified)
        features.topics = self._extract_topics(text, features.keywords)

        # Process metadata
        if metadata:
            for key, value in metadata.items():
                if isinstance(value, (int, float)):
                    features.numeric_features[key] = float(value)
                elif isinstance(value, str):
                    if key not in ["id", "title", "description"]:
                        features.tags.append(f"{key}:{value}")

        return features

    def _extract_keywords(self, text: str, top_n: int = 20) -> List[str]:
        """Extract keywords from text using TF."""
        # Tokenize
        words = re.findall(r'\b[a-z]+\b', text.lower())

        # Remove stop words
        words = [w for w in words if w not in self._stop_words and len(w) > 2]

        # Count frequencies
        word_counts = Counter(words)

        # Return top keywords
        return [word for word, _ in word_counts.most_common(top_n)]

    def _extract_entities(self, text: str) -> List[str]:
        """Extract named entities from text (simplified)."""
        # Look for capitalized words (simple NER)
        entities = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', text)

        # Deduplicate and limit
        return list(set(entities))[:20]

    def _extract_topics(
        self,
        text: str,
        keywords: List[str]
    ) -> List[str]:
        """Extract topics from text (simplified topic modeling)."""
        # Map keywords to predefined topics
        topic_keywords = {
            "finance": {"revenue", "profit", "cost", "budget", "financial", "sales", "margin"},
            "operations": {"process", "workflow", "efficiency", "productivity", "operations"},
            "marketing": {"campaign", "marketing", "customer", "brand", "engagement"},
            "technology": {"system", "software", "data", "platform", "technology", "api"},
            "analytics": {"analysis", "report", "metrics", "dashboard", "kpi", "insight"},
            "hr": {"employee", "team", "performance", "training", "recruitment"},
        }

        keyword_set = set(keywords)
        topics = []

        for topic, topic_words in topic_keywords.items():
            overlap = len(keyword_set & topic_words)
            if overlap > 0:
                topics.append((topic, overlap))

        topics.sort(key=lambda x: x[1], reverse=True)
        return [t[0] for t in topics[:3]]


class ContentBasedFilter:
    """
    Content-based filtering for recommendations.

    Uses feature similarity to find related items.
    """

    def __init__(self):
        self.extractor = FeatureExtractor()
        self._features: Dict[str, ContentFeatures] = {}
        self._similarity_cache: Dict[str, ContentSimilarity] = {}

        # Feature weights
        self._weights = {
            "keywords": 0.3,
            "entities": 0.15,
            "topics": 0.2,
            "category": 0.2,
            "tags": 0.15,
        }

    def add_item(
        self,
        item_id: str,
        text: str,
        category: str = "",
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> ContentFeatures:
        """Add an item with its content."""
        features = self.extractor.extract(
            item_id, text, category, tags, metadata
        )
        self._features[item_id] = features

        # Invalidate cache
        self._invalidate_cache(item_id)

        return features

    def add_features(self, features: ContentFeatures) -> None:
        """Add pre-computed features."""
        self._features[features.item_id] = features
        self._invalidate_cache(features.item_id)

    def get_similar_items(
        self,
        item_id: str,
        n: int = 10,
        min_similarity: float = 0.1
    ) -> List[Tuple[str, float]]:
        """Get items similar to a given item."""
        if item_id not in self._features:
            return []

        similarities = []
        for other_id in self._features:
            if other_id == item_id:
                continue

            similarity = self.calculate_similarity(item_id, other_id)
            if similarity.similarity >= min_similarity:
                similarities.append((other_id, similarity.similarity))

        similarities.sort(key=lambda x: x[1], reverse=True)
        return similarities[:n]

    def get_recommendations(
        self,
        user_profile: Dict[str, List[str]],
        n: int = 10
    ) -> List[Tuple[str, float]]:
        """Get recommendations based on user profile."""
        # User profile contains liked items or preferences
        liked_items = user_profile.get("liked_items", [])
        preferred_categories = user_profile.get("categories", [])
        preferred_tags = user_profile.get("tags", [])

        scores: Dict[str, float] = {}

        # Score based on similarity to liked items
        for liked_id in liked_items:
            similar = self.get_similar_items(liked_id, n=20)
            for other_id, similarity in similar:
                if other_id not in liked_items:
                    scores[other_id] = scores.get(other_id, 0) + similarity

        # Boost for matching categories/tags
        for item_id, features in self._features.items():
            if item_id in liked_items:
                continue

            boost = 0.0
            if features.category in preferred_categories:
                boost += 0.2
            if any(tag in preferred_tags for tag in features.tags):
                boost += 0.1

            if boost > 0:
                scores[item_id] = scores.get(item_id, 0) + boost

        # Sort by score
        recommendations = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        return recommendations[:n]

    def calculate_similarity(
        self,
        item_id_1: str,
        item_id_2: str
    ) -> ContentSimilarity:
        """Calculate similarity between two items."""
        cache_key = f"{item_id_1}:{item_id_2}"
        if cache_key in self._similarity_cache:
            return self._similarity_cache[cache_key]

        features1 = self._features.get(item_id_1)
        features2 = self._features.get(item_id_2)

        if not features1 or not features2:
            return ContentSimilarity(item_id_1, item_id_2, 0.0)

        contributions = {}

        # Keyword similarity (Jaccard)
        kw_sim = self._jaccard_similarity(
            set(features1.keywords),
            set(features2.keywords)
        )
        contributions["keywords"] = kw_sim

        # Entity similarity
        ent_sim = self._jaccard_similarity(
            set(features1.entities),
            set(features2.entities)
        )
        contributions["entities"] = ent_sim

        # Topic similarity
        topic_sim = self._jaccard_similarity(
            set(features1.topics),
            set(features2.topics)
        )
        contributions["topics"] = topic_sim

        # Category match
        cat_sim = 1.0 if features1.category == features2.category else 0.0
        contributions["category"] = cat_sim

        # Tag similarity
        tag_sim = self._jaccard_similarity(
            set(features1.tags),
            set(features2.tags)
        )
        contributions["tags"] = tag_sim

        # Weighted sum
        total_similarity = sum(
            contributions[feature] * self._weights[feature]
            for feature in contributions
        )

        result = ContentSimilarity(
            item_id_1,
            item_id_2,
            total_similarity,
            contributions
        )

        self._similarity_cache[cache_key] = result
        return result

    def _jaccard_similarity(self, set1: Set[str], set2: Set[str]) -> float:
        """Calculate Jaccard similarity."""
        if not set1 and not set2:
            return 0.0

        intersection = len(set1 & set2)
        union = len(set1 | set2)

        return intersection / union if union > 0 else 0.0

    def _cosine_similarity(
        self,
        vec1: List[float],
        vec2: List[float]
    ) -> float:
        """Calculate cosine similarity."""
        if not vec1 or not vec2 or len(vec1) != len(vec2):
            return 0.0

        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = math.sqrt(sum(a * a for a in vec1))
        norm2 = math.sqrt(sum(b * b for b in vec2))

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return dot_product / (norm1 * norm2)

    def _invalidate_cache(self, item_id: str) -> None:
        """Invalidate cache entries for an item."""
        keys_to_remove = [
            k for k in self._similarity_cache
            if item_id in k.split(":")
        ]
        for key in keys_to_remove:
            del self._similarity_cache[key]

    def set_weights(self, weights: Dict[str, float]) -> None:
        """Set feature weights."""
        total = sum(weights.values())
        self._weights = {k: v / total for k, v in weights.items()}

    def get_item_features(self, item_id: str) -> Optional[ContentFeatures]:
        """Get features for an item."""
        return self._features.get(item_id)

    def get_stats(self) -> Dict[str, Any]:
        """Get filter statistics."""
        return {
            "total_items": len(self._features),
            "cached_similarities": len(self._similarity_cache),
            "feature_weights": self._weights,
        }
