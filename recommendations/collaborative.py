"""
Collaborative Filtering

User-based and item-based collaborative filtering algorithms.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Set, Tuple
from datetime import datetime
import math


@dataclass
class UserProfile:
    """User profile for collaborative filtering."""
    user_id: str
    ratings: Dict[str, float] = field(default_factory=dict)  # item_id -> rating
    interactions: Dict[str, int] = field(default_factory=dict)  # item_id -> count
    preferences: Dict[str, float] = field(default_factory=dict)  # category -> weight


@dataclass
class UserSimilarity:
    """Similarity between two users."""
    user_id_1: str
    user_id_2: str
    similarity: float
    common_items: int
    method: str = "cosine"


@dataclass
class ItemSimilarity:
    """Similarity between two items."""
    item_id_1: str
    item_id_2: str
    similarity: float
    common_users: int
    method: str = "cosine"


class CollaborativeFilter:
    """
    Collaborative filtering for recommendations.

    Supports both user-based and item-based approaches.
    """

    def __init__(self, min_common_items: int = 2, k_neighbors: int = 50):
        self.min_common_items = min_common_items
        self.k_neighbors = k_neighbors

        self._users: Dict[str, UserProfile] = {}
        self._item_users: Dict[str, Set[str]] = {}  # item_id -> set of user_ids

        # Similarity caches
        self._user_similarity_cache: Dict[str, UserSimilarity] = {}
        self._item_similarity_cache: Dict[str, ItemSimilarity] = {}

    def add_user(self, user: UserProfile) -> None:
        """Add or update a user profile."""
        self._users[user.user_id] = user

        # Update item-user index
        for item_id in user.ratings:
            if item_id not in self._item_users:
                self._item_users[item_id] = set()
            self._item_users[item_id].add(user.user_id)

        # Invalidate cache
        self._invalidate_user_cache(user.user_id)

    def add_rating(
        self,
        user_id: str,
        item_id: str,
        rating: float
    ) -> None:
        """Add a rating."""
        if user_id not in self._users:
            self._users[user_id] = UserProfile(user_id=user_id)

        self._users[user_id].ratings[item_id] = rating

        if item_id not in self._item_users:
            self._item_users[item_id] = set()
        self._item_users[item_id].add(user_id)

        # Invalidate caches
        self._invalidate_user_cache(user_id)
        self._invalidate_item_cache(item_id)

    def predict_user_based(
        self,
        user_id: str,
        item_id: str
    ) -> Tuple[float, float]:
        """Predict rating using user-based CF."""
        user = self._users.get(user_id)
        if not user:
            return 0.0, 0.0

        # Already rated
        if item_id in user.ratings:
            return user.ratings[item_id], 1.0

        # Find similar users who rated this item
        similar_users = self._get_similar_users(user_id)
        relevant_users = [
            (other_id, sim)
            for other_id, sim in similar_users
            if item_id in self._users.get(other_id, UserProfile(user_id="")).ratings
        ]

        if not relevant_users:
            return 0.0, 0.0

        # Weighted average of similar users' ratings
        weighted_sum = 0.0
        similarity_sum = 0.0

        user_mean = self._user_mean_rating(user_id)

        for other_id, similarity in relevant_users[:self.k_neighbors]:
            other = self._users[other_id]
            other_mean = self._user_mean_rating(other_id)
            other_rating = other.ratings[item_id]

            weighted_sum += similarity * (other_rating - other_mean)
            similarity_sum += abs(similarity)

        if similarity_sum == 0:
            return user_mean, 0.0

        prediction = user_mean + (weighted_sum / similarity_sum)

        # Clamp to valid rating range
        prediction = max(1.0, min(5.0, prediction))

        # Confidence based on number of neighbors and similarity
        confidence = min(1.0, len(relevant_users) / 10) * (similarity_sum / len(relevant_users))

        return prediction, confidence

    def predict_item_based(
        self,
        user_id: str,
        item_id: str
    ) -> Tuple[float, float]:
        """Predict rating using item-based CF."""
        user = self._users.get(user_id)
        if not user:
            return 0.0, 0.0

        # Already rated
        if item_id in user.ratings:
            return user.ratings[item_id], 1.0

        # Find similar items that user has rated
        similar_items = self._get_similar_items(item_id)
        relevant_items = [
            (other_id, sim)
            for other_id, sim in similar_items
            if other_id in user.ratings
        ]

        if not relevant_items:
            return 0.0, 0.0

        # Weighted average of user's ratings for similar items
        weighted_sum = 0.0
        similarity_sum = 0.0

        for other_id, similarity in relevant_items[:self.k_neighbors]:
            user_rating = user.ratings[other_id]
            weighted_sum += similarity * user_rating
            similarity_sum += abs(similarity)

        if similarity_sum == 0:
            return 0.0, 0.0

        prediction = weighted_sum / similarity_sum

        # Clamp to valid rating range
        prediction = max(1.0, min(5.0, prediction))

        # Confidence
        confidence = min(1.0, len(relevant_items) / 5) * (similarity_sum / len(relevant_items))

        return prediction, confidence

    def get_recommendations(
        self,
        user_id: str,
        n: int = 10,
        method: str = "hybrid"
    ) -> List[Tuple[str, float, float]]:
        """Get top-N recommendations for a user."""
        user = self._users.get(user_id)
        if not user:
            return []

        # Get all items user hasn't rated
        rated_items = set(user.ratings.keys())
        candidate_items = set(self._item_users.keys()) - rated_items

        predictions = []
        for item_id in candidate_items:
            if method == "user":
                pred, conf = self.predict_user_based(user_id, item_id)
            elif method == "item":
                pred, conf = self.predict_item_based(user_id, item_id)
            else:  # hybrid
                user_pred, user_conf = self.predict_user_based(user_id, item_id)
                item_pred, item_conf = self.predict_item_based(user_id, item_id)

                # Weighted combination
                total_conf = user_conf + item_conf
                if total_conf > 0:
                    pred = (user_pred * user_conf + item_pred * item_conf) / total_conf
                    conf = (user_conf + item_conf) / 2
                else:
                    pred, conf = 0.0, 0.0

            if pred > 0:
                predictions.append((item_id, pred, conf))

        # Sort by predicted rating
        predictions.sort(key=lambda x: (x[1], x[2]), reverse=True)

        return predictions[:n]

    def _get_similar_users(self, user_id: str) -> List[Tuple[str, float]]:
        """Get users similar to a given user."""
        user = self._users.get(user_id)
        if not user:
            return []

        similarities = []
        for other_id in self._users:
            if other_id == user_id:
                continue

            similarity = self._calculate_user_similarity(user_id, other_id)
            if similarity.similarity > 0 and similarity.common_items >= self.min_common_items:
                similarities.append((other_id, similarity.similarity))

        similarities.sort(key=lambda x: x[1], reverse=True)
        return similarities

    def _get_similar_items(self, item_id: str) -> List[Tuple[str, float]]:
        """Get items similar to a given item."""
        if item_id not in self._item_users:
            return []

        similarities = []
        for other_id in self._item_users:
            if other_id == item_id:
                continue

            similarity = self._calculate_item_similarity(item_id, other_id)
            if similarity.similarity > 0:
                similarities.append((other_id, similarity.similarity))

        similarities.sort(key=lambda x: x[1], reverse=True)
        return similarities

    def _calculate_user_similarity(
        self,
        user_id_1: str,
        user_id_2: str
    ) -> UserSimilarity:
        """Calculate similarity between two users."""
        cache_key = f"{user_id_1}:{user_id_2}"
        if cache_key in self._user_similarity_cache:
            return self._user_similarity_cache[cache_key]

        user1 = self._users.get(user_id_1)
        user2 = self._users.get(user_id_2)

        if not user1 or not user2:
            return UserSimilarity(user_id_1, user_id_2, 0.0, 0)

        # Find common items
        common_items = set(user1.ratings.keys()) & set(user2.ratings.keys())

        if len(common_items) < self.min_common_items:
            return UserSimilarity(user_id_1, user_id_2, 0.0, len(common_items))

        # Calculate Pearson correlation
        mean1 = self._user_mean_rating(user_id_1)
        mean2 = self._user_mean_rating(user_id_2)

        numerator = 0.0
        denominator1 = 0.0
        denominator2 = 0.0

        for item_id in common_items:
            r1 = user1.ratings[item_id] - mean1
            r2 = user2.ratings[item_id] - mean2

            numerator += r1 * r2
            denominator1 += r1 * r1
            denominator2 += r2 * r2

        denominator = math.sqrt(denominator1) * math.sqrt(denominator2)

        if denominator == 0:
            similarity = 0.0
        else:
            similarity = numerator / denominator

        result = UserSimilarity(
            user_id_1,
            user_id_2,
            similarity,
            len(common_items),
            "pearson"
        )

        self._user_similarity_cache[cache_key] = result
        return result

    def _calculate_item_similarity(
        self,
        item_id_1: str,
        item_id_2: str
    ) -> ItemSimilarity:
        """Calculate similarity between two items."""
        cache_key = f"{item_id_1}:{item_id_2}"
        if cache_key in self._item_similarity_cache:
            return self._item_similarity_cache[cache_key]

        users1 = self._item_users.get(item_id_1, set())
        users2 = self._item_users.get(item_id_2, set())

        # Find common users
        common_users = users1 & users2

        if len(common_users) < self.min_common_items:
            return ItemSimilarity(item_id_1, item_id_2, 0.0, len(common_users))

        # Calculate adjusted cosine similarity
        numerator = 0.0
        denominator1 = 0.0
        denominator2 = 0.0

        for user_id in common_users:
            user = self._users[user_id]
            user_mean = self._user_mean_rating(user_id)

            r1 = user.ratings.get(item_id_1, 0) - user_mean
            r2 = user.ratings.get(item_id_2, 0) - user_mean

            numerator += r1 * r2
            denominator1 += r1 * r1
            denominator2 += r2 * r2

        denominator = math.sqrt(denominator1) * math.sqrt(denominator2)

        if denominator == 0:
            similarity = 0.0
        else:
            similarity = numerator / denominator

        result = ItemSimilarity(
            item_id_1,
            item_id_2,
            similarity,
            len(common_users),
            "adjusted_cosine"
        )

        self._item_similarity_cache[cache_key] = result
        return result

    def _user_mean_rating(self, user_id: str) -> float:
        """Get mean rating for a user."""
        user = self._users.get(user_id)
        if not user or not user.ratings:
            return 3.0  # Default middle rating

        return sum(user.ratings.values()) / len(user.ratings)

    def _invalidate_user_cache(self, user_id: str) -> None:
        """Invalidate cache entries for a user."""
        keys_to_remove = [
            k for k in self._user_similarity_cache
            if user_id in k.split(":")
        ]
        for key in keys_to_remove:
            del self._user_similarity_cache[key]

    def _invalidate_item_cache(self, item_id: str) -> None:
        """Invalidate cache entries for an item."""
        keys_to_remove = [
            k for k in self._item_similarity_cache
            if item_id in k.split(":")
        ]
        for key in keys_to_remove:
            del self._item_similarity_cache[key]

    def get_stats(self) -> Dict[str, Any]:
        """Get filter statistics."""
        return {
            "total_users": len(self._users),
            "total_items": len(self._item_users),
            "total_ratings": sum(
                len(u.ratings) for u in self._users.values()
            ),
            "avg_ratings_per_user": (
                sum(len(u.ratings) for u in self._users.values()) / len(self._users)
                if self._users else 0
            ),
            "cached_user_similarities": len(self._user_similarity_cache),
            "cached_item_similarities": len(self._item_similarity_cache),
        }
