"""
Personalization Engine

User profiling, preferences, and behavior-based personalization.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
import math


@dataclass
class UserPreferences:
    """User preferences for personalization."""
    # Content preferences
    preferred_categories: Dict[str, float] = field(default_factory=dict)  # category -> weight
    preferred_tags: Dict[str, float] = field(default_factory=dict)
    preferred_formats: Dict[str, float] = field(default_factory=dict)

    # Time preferences
    active_hours: List[int] = field(default_factory=list)  # 0-23
    preferred_frequency: str = "daily"  # daily, weekly, etc.

    # Notification preferences
    email_notifications: bool = True
    in_app_notifications: bool = True

    # Display preferences
    items_per_page: int = 10
    default_view: str = "list"  # list, grid, etc.


@dataclass
class UserBehavior:
    """Tracked user behavior."""
    user_id: str

    # Interaction history
    views: List[Dict[str, Any]] = field(default_factory=list)
    clicks: List[Dict[str, Any]] = field(default_factory=list)
    searches: List[Dict[str, Any]] = field(default_factory=list)
    saves: List[str] = field(default_factory=list)  # item_ids

    # Session data
    session_count: int = 0
    total_time_seconds: float = 0.0
    last_session: Optional[datetime] = None

    # Engagement metrics
    avg_session_duration: float = 0.0
    bounce_rate: float = 0.0
    return_rate: float = 0.0


@dataclass
class UserProfile:
    """Complete user profile for personalization."""
    user_id: str
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    # Preferences
    preferences: UserPreferences = field(default_factory=UserPreferences)

    # Behavior
    behavior: UserBehavior = field(default_factory=lambda: UserBehavior(user_id=""))

    # Computed features
    interest_vector: List[float] = field(default_factory=list)
    segments: List[str] = field(default_factory=list)

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not self.behavior.user_id:
            self.behavior.user_id = self.user_id


class BehaviorTracker:
    """
    Tracks and analyzes user behavior.
    """

    def __init__(self, history_limit: int = 1000):
        self.history_limit = history_limit
        self._behaviors: Dict[str, UserBehavior] = {}

    def track_view(
        self,
        user_id: str,
        item_id: str,
        item_type: str,
        duration_seconds: float = 0,
        context: Optional[Dict[str, Any]] = None
    ) -> None:
        """Track a view event."""
        behavior = self._get_or_create_behavior(user_id)

        event = {
            "item_id": item_id,
            "item_type": item_type,
            "duration": duration_seconds,
            "timestamp": datetime.now().isoformat(),
            "context": context or {},
        }

        behavior.views.append(event)
        self._trim_history(behavior.views)

    def track_click(
        self,
        user_id: str,
        item_id: str,
        source: str,
        context: Optional[Dict[str, Any]] = None
    ) -> None:
        """Track a click event."""
        behavior = self._get_or_create_behavior(user_id)

        event = {
            "item_id": item_id,
            "source": source,
            "timestamp": datetime.now().isoformat(),
            "context": context or {},
        }

        behavior.clicks.append(event)
        self._trim_history(behavior.clicks)

    def track_search(
        self,
        user_id: str,
        query: str,
        results_count: int,
        clicked_results: Optional[List[str]] = None
    ) -> None:
        """Track a search event."""
        behavior = self._get_or_create_behavior(user_id)

        event = {
            "query": query,
            "results_count": results_count,
            "clicked_results": clicked_results or [],
            "timestamp": datetime.now().isoformat(),
        }

        behavior.searches.append(event)
        self._trim_history(behavior.searches)

    def track_save(self, user_id: str, item_id: str) -> None:
        """Track a save/bookmark event."""
        behavior = self._get_or_create_behavior(user_id)

        if item_id not in behavior.saves:
            behavior.saves.append(item_id)
            self._trim_history(behavior.saves)

    def track_session(
        self,
        user_id: str,
        duration_seconds: float
    ) -> None:
        """Track a session."""
        behavior = self._get_or_create_behavior(user_id)

        behavior.session_count += 1
        behavior.total_time_seconds += duration_seconds
        behavior.avg_session_duration = (
            behavior.total_time_seconds / behavior.session_count
        )
        behavior.last_session = datetime.now()

    def get_behavior(self, user_id: str) -> Optional[UserBehavior]:
        """Get behavior for a user."""
        return self._behaviors.get(user_id)

    def _get_or_create_behavior(self, user_id: str) -> UserBehavior:
        """Get or create behavior record."""
        if user_id not in self._behaviors:
            self._behaviors[user_id] = UserBehavior(user_id=user_id)
        return self._behaviors[user_id]

    def _trim_history(self, history: List) -> None:
        """Trim history to limit."""
        while len(history) > self.history_limit:
            history.pop(0)


class PersonalizationEngine:
    """
    Personalization engine for user-specific experiences.

    Features:
    - User profiling
    - Preference learning
    - Behavior analysis
    - Segment assignment
    """

    def __init__(self):
        self._profiles: Dict[str, UserProfile] = {}
        self.behavior_tracker = BehaviorTracker()
        self._segments: Dict[str, Dict[str, Any]] = {}

        self._setup_default_segments()

    def _setup_default_segments(self) -> None:
        """Set up default user segments."""
        self._segments = {
            "power_user": {
                "criteria": {
                    "min_sessions": 20,
                    "min_avg_duration": 300,
                },
                "description": "Highly engaged users",
            },
            "casual_user": {
                "criteria": {
                    "max_sessions": 10,
                    "max_avg_duration": 120,
                },
                "description": "Occasional users",
            },
            "new_user": {
                "criteria": {
                    "max_sessions": 5,
                    "max_days_since_created": 7,
                },
                "description": "Recently joined users",
            },
            "returning_user": {
                "criteria": {
                    "min_sessions": 5,
                    "last_active_days": 30,
                },
                "description": "Users who return regularly",
            },
            "at_risk": {
                "criteria": {
                    "min_sessions": 3,
                    "inactive_days": 14,
                },
                "description": "Users at risk of churning",
            },
        }

    def get_or_create_profile(self, user_id: str) -> UserProfile:
        """Get or create user profile."""
        if user_id not in self._profiles:
            self._profiles[user_id] = UserProfile(user_id=user_id)
        return self._profiles[user_id]

    def update_preferences(
        self,
        user_id: str,
        preferences: Dict[str, Any]
    ) -> UserProfile:
        """Update user preferences."""
        profile = self.get_or_create_profile(user_id)

        # Update preference fields
        prefs = profile.preferences
        if "categories" in preferences:
            prefs.preferred_categories.update(preferences["categories"])
        if "tags" in preferences:
            prefs.preferred_tags.update(preferences["tags"])
        if "formats" in preferences:
            prefs.preferred_formats.update(preferences["formats"])
        if "active_hours" in preferences:
            prefs.active_hours = preferences["active_hours"]

        profile.updated_at = datetime.now()
        return profile

    def learn_preferences(self, user_id: str) -> UserProfile:
        """Learn preferences from user behavior."""
        profile = self.get_or_create_profile(user_id)
        behavior = self.behavior_tracker.get_behavior(user_id)

        if not behavior:
            return profile

        # Learn from views
        category_counts: Dict[str, int] = defaultdict(int)
        tag_counts: Dict[str, int] = defaultdict(int)

        for view in behavior.views:
            item_type = view.get("item_type", "")
            if item_type:
                category_counts[item_type] += 1

            context = view.get("context", {})
            for tag in context.get("tags", []):
                tag_counts[tag] += 1

        # Normalize to weights
        total_views = len(behavior.views) or 1

        profile.preferences.preferred_categories = {
            cat: count / total_views
            for cat, count in category_counts.items()
        }

        total_tags = sum(tag_counts.values()) or 1
        profile.preferences.preferred_tags = {
            tag: count / total_tags
            for tag, count in tag_counts.items()
        }

        # Learn active hours
        hour_counts: Dict[int, int] = defaultdict(int)
        for view in behavior.views:
            try:
                ts = datetime.fromisoformat(view.get("timestamp", ""))
                hour_counts[ts.hour] += 1
            except (ValueError, TypeError):
                pass

        if hour_counts:
            avg_count = sum(hour_counts.values()) / len(hour_counts)
            profile.preferences.active_hours = [
                h for h, c in hour_counts.items()
                if c > avg_count
            ]

        profile.updated_at = datetime.now()
        return profile

    def compute_interest_vector(
        self,
        user_id: str,
        dimension: int = 50
    ) -> List[float]:
        """Compute user interest vector from behavior."""
        profile = self.get_or_create_profile(user_id)
        behavior = self.behavior_tracker.get_behavior(user_id)

        # Simple interest vector based on preferences
        vector = [0.0] * dimension

        # Encode category preferences
        categories = list(profile.preferences.preferred_categories.keys())
        for i, cat in enumerate(categories[:dimension // 2]):
            weight = profile.preferences.preferred_categories.get(cat, 0)
            vector[i] = weight

        # Encode tag preferences
        tags = list(profile.preferences.preferred_tags.keys())
        for i, tag in enumerate(tags[:dimension // 2]):
            weight = profile.preferences.preferred_tags.get(tag, 0)
            vector[dimension // 2 + i] = weight

        # Normalize
        norm = math.sqrt(sum(v * v for v in vector))
        if norm > 0:
            vector = [v / norm for v in vector]

        profile.interest_vector = vector
        return vector

    def assign_segments(self, user_id: str) -> List[str]:
        """Assign user to segments based on behavior."""
        profile = self.get_or_create_profile(user_id)
        behavior = self.behavior_tracker.get_behavior(user_id)

        assigned = []

        if not behavior:
            assigned.append("new_user")
            profile.segments = assigned
            return assigned

        now = datetime.now()
        days_since_created = (now - profile.created_at).days
        days_since_active = (
            (now - behavior.last_session).days
            if behavior.last_session else days_since_created
        )

        for segment_name, segment_def in self._segments.items():
            criteria = segment_def.get("criteria", {})

            matches = True

            # Check session count
            if "min_sessions" in criteria:
                if behavior.session_count < criteria["min_sessions"]:
                    matches = False
            if "max_sessions" in criteria:
                if behavior.session_count > criteria["max_sessions"]:
                    matches = False

            # Check duration
            if "min_avg_duration" in criteria:
                if behavior.avg_session_duration < criteria["min_avg_duration"]:
                    matches = False
            if "max_avg_duration" in criteria:
                if behavior.avg_session_duration > criteria["max_avg_duration"]:
                    matches = False

            # Check days since created
            if "max_days_since_created" in criteria:
                if days_since_created > criteria["max_days_since_created"]:
                    matches = False

            # Check activity
            if "last_active_days" in criteria:
                if days_since_active > criteria["last_active_days"]:
                    matches = False
            if "inactive_days" in criteria:
                if days_since_active < criteria["inactive_days"]:
                    matches = False

            if matches:
                assigned.append(segment_name)

        profile.segments = assigned
        return assigned

    def get_personalized_config(self, user_id: str) -> Dict[str, Any]:
        """Get personalized configuration for user."""
        profile = self.get_or_create_profile(user_id)

        return {
            "items_per_page": profile.preferences.items_per_page,
            "default_view": profile.preferences.default_view,
            "preferred_categories": list(
                profile.preferences.preferred_categories.keys()
            )[:5],
            "preferred_tags": list(
                profile.preferences.preferred_tags.keys()
            )[:10],
            "segments": profile.segments,
            "notifications": {
                "email": profile.preferences.email_notifications,
                "in_app": profile.preferences.in_app_notifications,
            },
        }

    def get_recommendation_weights(
        self,
        user_id: str
    ) -> Dict[str, float]:
        """Get personalized recommendation weights."""
        profile = self.get_or_create_profile(user_id)

        # Adjust weights based on user behavior
        behavior = self.behavior_tracker.get_behavior(user_id)

        # Default weights
        weights = {
            "collaborative": 0.4,
            "content": 0.3,
            "popularity": 0.2,
            "context": 0.1,
        }

        if not behavior:
            # New user: emphasize popularity
            weights["popularity"] = 0.4
            weights["collaborative"] = 0.2
        elif behavior.session_count > 20:
            # Power user: emphasize collaborative
            weights["collaborative"] = 0.5
            weights["content"] = 0.3
            weights["popularity"] = 0.1
        elif len(behavior.views) < 10:
            # Low interaction: balance content and popularity
            weights["content"] = 0.35
            weights["popularity"] = 0.35

        return weights

    def calculate_engagement_score(self, user_id: str) -> float:
        """Calculate user engagement score."""
        behavior = self.behavior_tracker.get_behavior(user_id)

        if not behavior:
            return 0.0

        # Factors
        session_score = min(behavior.session_count / 50, 1.0) * 0.3
        duration_score = min(behavior.avg_session_duration / 600, 1.0) * 0.3
        interaction_score = min(len(behavior.views) / 100, 1.0) * 0.2
        save_score = min(len(behavior.saves) / 20, 1.0) * 0.2

        return session_score + duration_score + interaction_score + save_score

    def get_user_summary(self, user_id: str) -> Dict[str, Any]:
        """Get summary of user profile and behavior."""
        profile = self.get_or_create_profile(user_id)
        behavior = self.behavior_tracker.get_behavior(user_id)

        return {
            "user_id": user_id,
            "created_at": profile.created_at.isoformat(),
            "segments": profile.segments,
            "engagement_score": self.calculate_engagement_score(user_id),
            "preferences": {
                "top_categories": list(
                    profile.preferences.preferred_categories.keys()
                )[:3],
                "top_tags": list(
                    profile.preferences.preferred_tags.keys()
                )[:5],
            },
            "behavior": {
                "session_count": behavior.session_count if behavior else 0,
                "total_views": len(behavior.views) if behavior else 0,
                "total_saves": len(behavior.saves) if behavior else 0,
            } if behavior else {},
        }


# Global personalization engine
personalization_engine = PersonalizationEngine()
