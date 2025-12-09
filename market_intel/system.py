"""
Market Intelligence System
Owner: Max (Business Analyst Agent)

Automated tracking of competitor features, pricing, and market moves
for strategic planning and business insights.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple
import json
import re
import uuid


class InsightType(Enum):
    """Types of strategic insights."""
    OPPORTUNITY = "opportunity"
    THREAT = "threat"
    TREND = "trend"
    RECOMMENDATION = "recommendation"
    WARNING = "warning"


class FeatureStatus(Enum):
    """Feature development status."""
    LAUNCHED = "launched"
    BETA = "beta"
    ANNOUNCED = "announced"
    RUMORED = "rumored"
    DEPRECATED = "deprecated"


class TrendDirection(Enum):
    """Direction of a market trend."""
    UP = "up"
    DOWN = "down"
    STABLE = "stable"
    EMERGING = "emerging"
    DECLINING = "declining"


@dataclass
class CompetitorFeature:
    """A feature offered by a competitor."""
    id: str
    name: str
    description: str
    category: str

    # Status
    status: FeatureStatus = FeatureStatus.LAUNCHED
    launch_date: Optional[datetime] = None

    # Comparison
    we_have_it: bool = False
    our_implementation: Optional[str] = None
    gap_analysis: str = ""

    # Impact
    importance: str = "medium"  # low, medium, high, critical
    customer_demand: int = 0  # 0-100

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category,
            "status": self.status.value,
            "we_have_it": self.we_have_it,
            "importance": self.importance,
            "customer_demand": self.customer_demand,
        }


@dataclass
class PricingTier:
    """A pricing tier."""
    name: str
    price_monthly: float
    price_annual: float
    features: List[str] = field(default_factory=list)
    limits: Dict[str, Any] = field(default_factory=dict)
    is_popular: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "price_monthly": self.price_monthly,
            "price_annual": self.price_annual,
            "features": self.features,
            "is_popular": self.is_popular,
        }


@dataclass
class PricingIntel:
    """Pricing intelligence for a competitor."""
    competitor_id: str
    tiers: List[PricingTier] = field(default_factory=list)
    has_free_tier: bool = False
    has_enterprise: bool = True
    pricing_model: str = "subscription"  # subscription, usage, hybrid, one-time
    last_price_change: Optional[datetime] = None
    price_change_history: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "competitor_id": self.competitor_id,
            "tiers": [t.to_dict() for t in self.tiers],
            "has_free_tier": self.has_free_tier,
            "has_enterprise": self.has_enterprise,
            "pricing_model": self.pricing_model,
        }


@dataclass
class Competitor:
    """A competitor profile."""
    id: str
    name: str
    description: str
    website: str

    # Classification
    tier: str = "direct"  # direct, indirect, emerging, incumbent
    market_share: float = 0.0  # Percentage
    founded_year: Optional[int] = None
    headquarters: str = ""

    # Features
    features: List[CompetitorFeature] = field(default_factory=list)

    # Pricing
    pricing: Optional[PricingIntel] = None

    # Strengths and weaknesses
    strengths: List[str] = field(default_factory=list)
    weaknesses: List[str] = field(default_factory=list)

    # Recent activity
    recent_funding: Optional[Dict[str, Any]] = None
    recent_acquisitions: List[Dict[str, Any]] = field(default_factory=list)
    recent_partnerships: List[Dict[str, Any]] = field(default_factory=list)

    # Tracking
    last_updated: datetime = field(default_factory=datetime.now)
    data_sources: List[str] = field(default_factory=list)

    def get_feature(self, feature_id: str) -> Optional[CompetitorFeature]:
        """Get feature by ID."""
        for feature in self.features:
            if feature.id == feature_id:
                return feature
        return None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "website": self.website,
            "tier": self.tier,
            "market_share": self.market_share,
            "strengths": self.strengths,
            "weaknesses": self.weaknesses,
            "feature_count": len(self.features),
            "last_updated": self.last_updated.isoformat(),
        }


@dataclass
class MarketTrend:
    """A market trend."""
    id: str
    name: str
    description: str
    category: str

    # Direction and momentum
    direction: TrendDirection = TrendDirection.STABLE
    momentum: int = 50  # 0-100
    confidence: float = 0.8  # 0-1

    # Timeline
    identified_date: datetime = field(default_factory=datetime.now)
    expected_peak: Optional[datetime] = None

    # Impact
    relevance_to_us: str = "medium"  # low, medium, high, critical
    affected_segments: List[str] = field(default_factory=list)

    # Evidence
    supporting_data: List[Dict[str, Any]] = field(default_factory=list)
    key_players: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category,
            "direction": self.direction.value,
            "momentum": self.momentum,
            "relevance_to_us": self.relevance_to_us,
        }


@dataclass
class NewsItem:
    """A news or announcement item."""
    id: str
    title: str
    summary: str
    source: str
    url: str
    published_date: datetime

    # Classification
    category: str = "general"  # product, funding, partnership, acquisition, executive
    sentiment: str = "neutral"  # positive, negative, neutral
    importance: str = "medium"  # low, medium, high

    # Related entities
    competitors_mentioned: List[str] = field(default_factory=list)
    topics: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "summary": self.summary,
            "source": self.source,
            "published_date": self.published_date.isoformat(),
            "category": self.category,
            "sentiment": self.sentiment,
            "importance": self.importance,
        }


@dataclass
class PositioningMatrix:
    """Competitive positioning matrix."""
    id: str
    name: str
    x_axis: str  # e.g., "Price"
    y_axis: str  # e.g., "Feature Completeness"
    competitors: Dict[str, Tuple[float, float]] = field(default_factory=dict)  # competitor_id -> (x, y)
    our_position: Tuple[float, float] = (50, 50)
    quadrant_labels: Dict[str, str] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "x_axis": self.x_axis,
            "y_axis": self.y_axis,
            "competitors": self.competitors,
            "our_position": self.our_position,
            "quadrant_labels": self.quadrant_labels,
        }

    def generate_svg(self) -> str:
        """Generate SVG visualization of the matrix."""
        width, height = 400, 400
        padding = 40

        svg_parts = [
            f'<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg">',
            f'<rect width="100%" height="100%" fill="white"/>',
            # Axes
            f'<line x1="{padding}" y1="{height/2}" x2="{width-padding}" y2="{height/2}" stroke="gray" stroke-dasharray="5,5"/>',
            f'<line x1="{width/2}" y1="{padding}" x2="{width/2}" y2="{height-padding}" stroke="gray" stroke-dasharray="5,5"/>',
            # Labels
            f'<text x="{width/2}" y="{height-10}" text-anchor="middle" font-size="12">{self.x_axis}</text>',
            f'<text x="10" y="{height/2}" transform="rotate(-90 10 {height/2})" text-anchor="middle" font-size="12">{self.y_axis}</text>',
        ]

        # Plot competitors
        for comp_id, (x, y) in self.competitors.items():
            cx = padding + (x / 100) * (width - 2 * padding)
            cy = height - padding - (y / 100) * (height - 2 * padding)
            svg_parts.append(f'<circle cx="{cx}" cy="{cy}" r="8" fill="blue" opacity="0.7"/>')
            svg_parts.append(f'<text x="{cx+10}" y="{cy}" font-size="10">{comp_id[:10]}</text>')

        # Plot our position
        our_x = padding + (self.our_position[0] / 100) * (width - 2 * padding)
        our_y = height - padding - (self.our_position[1] / 100) * (height - 2 * padding)
        svg_parts.append(f'<circle cx="{our_x}" cy="{our_y}" r="10" fill="green"/>')
        svg_parts.append(f'<text x="{our_x+12}" y="{our_y}" font-size="10" font-weight="bold">Us</text>')

        svg_parts.append('</svg>')
        return '\n'.join(svg_parts)


@dataclass
class StrategicInsight:
    """A strategic insight derived from market intelligence."""
    id: str
    title: str
    description: str
    insight_type: InsightType

    # Priority
    priority: str = "medium"  # low, medium, high, critical
    urgency: str = "normal"  # low, normal, high, immediate

    # Source
    source_data: List[str] = field(default_factory=list)  # IDs of source items
    confidence: float = 0.8

    # Recommendations
    recommendations: List[str] = field(default_factory=list)
    action_items: List[str] = field(default_factory=list)

    # Timeline
    created_at: datetime = field(default_factory=datetime.now)
    valid_until: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "insight_type": self.insight_type.value,
            "priority": self.priority,
            "urgency": self.urgency,
            "confidence": self.confidence,
            "recommendations": self.recommendations,
        }


class CompetitorTracker:
    """Tracks competitor features and updates."""

    def __init__(self):
        self._competitors: Dict[str, Competitor] = {}
        self._feature_changes: List[Dict[str, Any]] = []

    def add_competitor(self, competitor: Competitor):
        """Add a competitor to track."""
        self._competitors[competitor.id] = competitor

    def get_competitor(self, competitor_id: str) -> Optional[Competitor]:
        """Get competitor by ID."""
        return self._competitors.get(competitor_id)

    def update_feature(
        self,
        competitor_id: str,
        feature: CompetitorFeature,
    ) -> bool:
        """Update or add a feature for a competitor."""
        competitor = self._competitors.get(competitor_id)
        if not competitor:
            return False

        existing = competitor.get_feature(feature.id)
        if existing:
            # Track change
            self._feature_changes.append({
                "competitor_id": competitor_id,
                "feature_id": feature.id,
                "change_type": "update",
                "old_status": existing.status.value,
                "new_status": feature.status.value,
                "timestamp": datetime.now().isoformat(),
            })
            # Update
            for i, f in enumerate(competitor.features):
                if f.id == feature.id:
                    competitor.features[i] = feature
                    break
        else:
            competitor.features.append(feature)
            self._feature_changes.append({
                "competitor_id": competitor_id,
                "feature_id": feature.id,
                "change_type": "new",
                "timestamp": datetime.now().isoformat(),
            })

        competitor.last_updated = datetime.now()
        return True

    def compare_features(
        self,
        competitor_ids: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Compare features across competitors."""
        competitors = (
            [self._competitors[cid] for cid in competitor_ids if cid in self._competitors]
            if competitor_ids
            else list(self._competitors.values())
        )

        # Collect all feature categories
        categories: Set[str] = set()
        for comp in competitors:
            for feature in comp.features:
                categories.add(feature.category)

        comparison = {}
        for category in categories:
            comparison[category] = {}
            for comp in competitors:
                comp_features = [f for f in comp.features if f.category == category]
                comparison[category][comp.name] = [f.name for f in comp_features]

        return comparison

    def get_feature_gaps(self) -> List[Dict[str, Any]]:
        """Identify features we don't have that competitors do."""
        gaps = []
        seen_features: Set[str] = set()

        for competitor in self._competitors.values():
            for feature in competitor.features:
                if not feature.we_have_it and feature.id not in seen_features:
                    gaps.append({
                        "feature": feature.name,
                        "category": feature.category,
                        "competitors_with_feature": [
                            c.name for c in self._competitors.values()
                            if any(f.id == feature.id for f in c.features)
                        ],
                        "importance": feature.importance,
                        "customer_demand": feature.customer_demand,
                    })
                    seen_features.add(feature.id)

        # Sort by importance and customer demand
        importance_order = {"critical": 4, "high": 3, "medium": 2, "low": 1}
        gaps.sort(
            key=lambda x: (importance_order.get(x["importance"], 0), x["customer_demand"]),
            reverse=True,
        )

        return gaps

    def get_recent_changes(self, days: int = 30) -> List[Dict[str, Any]]:
        """Get recent feature changes."""
        cutoff = datetime.now() - timedelta(days=days)
        return [
            change for change in self._feature_changes
            if datetime.fromisoformat(change["timestamp"]) > cutoff
        ]

    def list_competitors(self, tier: Optional[str] = None) -> List[Competitor]:
        """List all competitors."""
        competitors = list(self._competitors.values())
        if tier:
            competitors = [c for c in competitors if c.tier == tier]
        return competitors


class PricingMonitor:
    """Monitors competitor pricing."""

    def __init__(self):
        self._pricing: Dict[str, PricingIntel] = {}
        self._price_history: List[Dict[str, Any]] = []

    def update_pricing(self, pricing: PricingIntel):
        """Update pricing for a competitor."""
        old_pricing = self._pricing.get(pricing.competitor_id)

        if old_pricing:
            # Track changes
            self._detect_price_changes(old_pricing, pricing)

        self._pricing[pricing.competitor_id] = pricing

    def _detect_price_changes(
        self,
        old: PricingIntel,
        new: PricingIntel,
    ):
        """Detect price changes between old and new pricing."""
        for new_tier in new.tiers:
            for old_tier in old.tiers:
                if new_tier.name == old_tier.name:
                    if new_tier.price_monthly != old_tier.price_monthly:
                        change_pct = (
                            (new_tier.price_monthly - old_tier.price_monthly)
                            / old_tier.price_monthly * 100
                        ) if old_tier.price_monthly else 0

                        self._price_history.append({
                            "competitor_id": new.competitor_id,
                            "tier": new_tier.name,
                            "old_price": old_tier.price_monthly,
                            "new_price": new_tier.price_monthly,
                            "change_percentage": change_pct,
                            "timestamp": datetime.now().isoformat(),
                        })

    def get_pricing(self, competitor_id: str) -> Optional[PricingIntel]:
        """Get pricing for a competitor."""
        return self._pricing.get(competitor_id)

    def compare_pricing(
        self,
        competitor_ids: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Compare pricing across competitors."""
        pricing_list = (
            [self._pricing[cid] for cid in competitor_ids if cid in self._pricing]
            if competitor_ids
            else list(self._pricing.values())
        )

        if not pricing_list:
            return {}

        # Find all tier names
        tier_names: Set[str] = set()
        for p in pricing_list:
            for tier in p.tiers:
                tier_names.add(tier.name)

        comparison = {}
        for tier_name in tier_names:
            comparison[tier_name] = {}
            for pricing in pricing_list:
                for tier in pricing.tiers:
                    if tier.name == tier_name:
                        comparison[tier_name][pricing.competitor_id] = {
                            "monthly": tier.price_monthly,
                            "annual": tier.price_annual,
                        }

        return comparison

    def get_price_changes(self, days: int = 90) -> List[Dict[str, Any]]:
        """Get recent price changes."""
        cutoff = datetime.now() - timedelta(days=days)
        return [
            change for change in self._price_history
            if datetime.fromisoformat(change["timestamp"]) > cutoff
        ]


class TrendAnalyzer:
    """Analyzes market trends."""

    def __init__(self):
        self._trends: Dict[str, MarketTrend] = {}

    def add_trend(self, trend: MarketTrend):
        """Add a market trend."""
        self._trends[trend.id] = trend

    def get_trend(self, trend_id: str) -> Optional[MarketTrend]:
        """Get trend by ID."""
        return self._trends.get(trend_id)

    def analyze_trends(self) -> Dict[str, Any]:
        """Analyze current market trends."""
        trends = list(self._trends.values())

        rising = [t for t in trends if t.direction in (TrendDirection.UP, TrendDirection.EMERGING)]
        declining = [t for t in trends if t.direction in (TrendDirection.DOWN, TrendDirection.DECLINING)]
        stable = [t for t in trends if t.direction == TrendDirection.STABLE]

        high_relevance = [t for t in trends if t.relevance_to_us in ("high", "critical")]

        return {
            "total_trends": len(trends),
            "rising_count": len(rising),
            "declining_count": len(declining),
            "stable_count": len(stable),
            "high_relevance_trends": [t.to_dict() for t in high_relevance],
            "top_momentum": sorted(trends, key=lambda t: t.momentum, reverse=True)[:5],
        }

    def list_trends(
        self,
        direction: Optional[TrendDirection] = None,
        relevance: Optional[str] = None,
    ) -> List[MarketTrend]:
        """List trends with optional filters."""
        trends = list(self._trends.values())

        if direction:
            trends = [t for t in trends if t.direction == direction]

        if relevance:
            trends = [t for t in trends if t.relevance_to_us == relevance]

        return trends


class NewsMonitor:
    """Monitors market news and announcements."""

    def __init__(self):
        self._news: List[NewsItem] = []
        self._alerts: List[Dict[str, Any]] = []

    def add_news(self, news: NewsItem):
        """Add a news item."""
        self._news.append(news)

        # Check if it triggers any alerts
        if news.importance == "high":
            self._alerts.append({
                "news_id": news.id,
                "title": news.title,
                "reason": "High importance news",
                "timestamp": datetime.now().isoformat(),
            })

    def search_news(
        self,
        query: Optional[str] = None,
        category: Optional[str] = None,
        competitor_id: Optional[str] = None,
        days: int = 30,
    ) -> List[NewsItem]:
        """Search news items."""
        cutoff = datetime.now() - timedelta(days=days)
        results = [n for n in self._news if n.published_date > cutoff]

        if query:
            query_lower = query.lower()
            results = [
                n for n in results
                if query_lower in n.title.lower() or query_lower in n.summary.lower()
            ]

        if category:
            results = [n for n in results if n.category == category]

        if competitor_id:
            results = [n for n in results if competitor_id in n.competitors_mentioned]

        return sorted(results, key=lambda n: n.published_date, reverse=True)

    def get_alerts(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent alerts."""
        return self._alerts[-limit:]

    def get_news_summary(self, days: int = 7) -> Dict[str, Any]:
        """Get news summary for a period."""
        cutoff = datetime.now() - timedelta(days=days)
        recent_news = [n for n in self._news if n.published_date > cutoff]

        by_category: Dict[str, int] = {}
        by_sentiment: Dict[str, int] = {"positive": 0, "negative": 0, "neutral": 0}

        for news in recent_news:
            by_category[news.category] = by_category.get(news.category, 0) + 1
            by_sentiment[news.sentiment] += 1

        return {
            "total_news": len(recent_news),
            "by_category": by_category,
            "by_sentiment": by_sentiment,
            "high_importance": [n.to_dict() for n in recent_news if n.importance == "high"],
        }


class ReportGenerator:
    """Generates market intelligence reports."""

    def __init__(
        self,
        competitor_tracker: CompetitorTracker,
        pricing_monitor: PricingMonitor,
        trend_analyzer: TrendAnalyzer,
        news_monitor: NewsMonitor,
    ):
        self._competitor_tracker = competitor_tracker
        self._pricing_monitor = pricing_monitor
        self._trend_analyzer = trend_analyzer
        self._news_monitor = news_monitor

    def generate_executive_summary(self) -> str:
        """Generate executive summary report."""
        lines = [
            "# Market Intelligence Executive Summary",
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "",
            "## Key Highlights",
            "",
        ]

        # Competitor overview
        competitors = self._competitor_tracker.list_competitors()
        lines.extend([
            f"### Competitors Tracked: {len(competitors)}",
            "",
        ])

        for comp in competitors[:5]:
            lines.append(f"- **{comp.name}** ({comp.tier}): {len(comp.features)} features tracked")

        # Feature gaps
        gaps = self._competitor_tracker.get_feature_gaps()[:5]
        if gaps:
            lines.extend([
                "",
                "### Top Feature Gaps",
                "",
            ])
            for gap in gaps:
                lines.append(f"- {gap['feature']} ({gap['importance']} priority)")

        # Pricing changes
        price_changes = self._pricing_monitor.get_price_changes(30)
        if price_changes:
            lines.extend([
                "",
                "### Recent Pricing Changes",
                "",
            ])
            for change in price_changes[:5]:
                direction = "↑" if change["change_percentage"] > 0 else "↓"
                lines.append(
                    f"- {change['competitor_id']}: {direction} {abs(change['change_percentage']):.1f}%"
                )

        # Trends
        trend_analysis = self._trend_analyzer.analyze_trends()
        lines.extend([
            "",
            "### Market Trends",
            "",
            f"- Rising trends: {trend_analysis['rising_count']}",
            f"- Declining trends: {trend_analysis['declining_count']}",
            "",
        ])

        # News summary
        news_summary = self._news_monitor.get_news_summary(7)
        lines.extend([
            "### News Summary (Last 7 Days)",
            "",
            f"- Total news items: {news_summary['total_news']}",
            f"- Positive sentiment: {news_summary['by_sentiment']['positive']}",
            f"- Negative sentiment: {news_summary['by_sentiment']['negative']}",
            "",
        ])

        return "\n".join(lines)

    def generate_competitor_report(self, competitor_id: str) -> str:
        """Generate detailed competitor report."""
        competitor = self._competitor_tracker.get_competitor(competitor_id)
        if not competitor:
            return f"Competitor not found: {competitor_id}"

        pricing = self._pricing_monitor.get_pricing(competitor_id)
        news = self._news_monitor.search_news(competitor_id=competitor_id, days=30)

        lines = [
            f"# Competitor Report: {competitor.name}",
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "",
            "## Overview",
            "",
            f"- **Tier:** {competitor.tier}",
            f"- **Market Share:** {competitor.market_share}%",
            f"- **Website:** {competitor.website}",
            "",
            "## Strengths",
            "",
        ]

        for strength in competitor.strengths:
            lines.append(f"- {strength}")

        lines.extend([
            "",
            "## Weaknesses",
            "",
        ])

        for weakness in competitor.weaknesses:
            lines.append(f"- {weakness}")

        lines.extend([
            "",
            f"## Features ({len(competitor.features)})",
            "",
        ])

        by_category: Dict[str, List[CompetitorFeature]] = {}
        for feature in competitor.features:
            if feature.category not in by_category:
                by_category[feature.category] = []
            by_category[feature.category].append(feature)

        for category, features in by_category.items():
            lines.append(f"### {category}")
            for f in features:
                status_icon = "✅" if f.we_have_it else "❌"
                lines.append(f"- {status_icon} {f.name} ({f.status.value})")
            lines.append("")

        if pricing:
            lines.extend([
                "## Pricing",
                "",
                f"- **Model:** {pricing.pricing_model}",
                f"- **Free Tier:** {'Yes' if pricing.has_free_tier else 'No'}",
                "",
            ])

            for tier in pricing.tiers:
                lines.append(f"### {tier.name}")
                lines.append(f"- Monthly: ${tier.price_monthly}")
                lines.append(f"- Annual: ${tier.price_annual}")
                lines.append("")

        if news:
            lines.extend([
                "## Recent News",
                "",
            ])
            for n in news[:5]:
                lines.append(f"- [{n.published_date.strftime('%Y-%m-%d')}] {n.title}")

        return "\n".join(lines)


class MarketIntelligenceEngine:
    """
    Main market intelligence engine.

    Features:
    - Competitor tracking and comparison
    - Pricing intelligence
    - Market trend analysis
    - News monitoring
    - Strategic insights generation
    """

    def __init__(self):
        self._competitor_tracker = CompetitorTracker()
        self._pricing_monitor = PricingMonitor()
        self._trend_analyzer = TrendAnalyzer()
        self._news_monitor = NewsMonitor()
        self._report_generator = ReportGenerator(
            self._competitor_tracker,
            self._pricing_monitor,
            self._trend_analyzer,
            self._news_monitor,
        )

        self._insights: Dict[str, StrategicInsight] = {}
        self._positioning_matrices: Dict[str, PositioningMatrix] = {}

        self._initialize_sample_data()

    def _initialize_sample_data(self):
        """Initialize with sample market intelligence data."""
        # Add sample competitors
        self.add_competitor(Competitor(
            id="comp-alpha",
            name="Alpha Corp",
            description="Market leader in enterprise solutions",
            website="https://alpha.example.com",
            tier="direct",
            market_share=35.0,
            founded_year=2010,
            strengths=["Strong brand", "Large customer base", "Feature-rich"],
            weaknesses=["High pricing", "Slow innovation", "Complex UX"],
            features=[
                CompetitorFeature(
                    id="feat-1",
                    name="Advanced Analytics",
                    description="ML-powered analytics dashboard",
                    category="Analytics",
                    status=FeatureStatus.LAUNCHED,
                    we_have_it=True,
                    importance="high",
                ),
                CompetitorFeature(
                    id="feat-2",
                    name="Real-time Collaboration",
                    description="Live editing and commenting",
                    category="Collaboration",
                    status=FeatureStatus.LAUNCHED,
                    we_have_it=False,
                    importance="high",
                    customer_demand=85,
                ),
            ],
        ))

        self.add_competitor(Competitor(
            id="comp-beta",
            name="Beta Inc",
            description="Fast-growing startup disrupting the market",
            website="https://beta.example.com",
            tier="emerging",
            market_share=8.0,
            founded_year=2020,
            strengths=["Modern UX", "Competitive pricing", "Fast innovation"],
            weaknesses=["Limited features", "Small team", "New to market"],
        ))

        # Add sample pricing
        self.update_pricing(PricingIntel(
            competitor_id="comp-alpha",
            tiers=[
                PricingTier(
                    name="Starter",
                    price_monthly=29,
                    price_annual=290,
                    features=["Basic features", "5 users"],
                ),
                PricingTier(
                    name="Pro",
                    price_monthly=99,
                    price_annual=990,
                    features=["All features", "25 users", "Priority support"],
                    is_popular=True,
                ),
                PricingTier(
                    name="Enterprise",
                    price_monthly=299,
                    price_annual=2990,
                    features=["Unlimited users", "Custom integrations", "SLA"],
                ),
            ],
            has_free_tier=True,
            pricing_model="subscription",
        ))

        # Add sample trends
        self.add_trend(MarketTrend(
            id="trend-ai",
            name="AI-Powered Features",
            description="Growing demand for AI and ML capabilities",
            category="Technology",
            direction=TrendDirection.UP,
            momentum=85,
            relevance_to_us="critical",
            key_players=["comp-alpha", "comp-beta"],
        ))

        self.add_trend(MarketTrend(
            id="trend-privacy",
            name="Privacy-First Solutions",
            description="Increased focus on data privacy and compliance",
            category="Compliance",
            direction=TrendDirection.EMERGING,
            momentum=70,
            relevance_to_us="high",
        ))

        # Add sample news
        self.add_news(NewsItem(
            id="news-1",
            title="Alpha Corp Announces Q4 Results",
            summary="Strong growth with 25% revenue increase",
            source="TechCrunch",
            url="https://example.com/news/1",
            published_date=datetime.now() - timedelta(days=2),
            category="funding",
            sentiment="positive",
            importance="high",
            competitors_mentioned=["comp-alpha"],
        ))

    # Competitor methods
    def add_competitor(self, competitor: Competitor):
        """Add a competitor."""
        self._competitor_tracker.add_competitor(competitor)

    def get_competitor(self, competitor_id: str) -> Optional[Competitor]:
        """Get competitor by ID."""
        return self._competitor_tracker.get_competitor(competitor_id)

    def update_competitor_feature(
        self,
        competitor_id: str,
        feature: CompetitorFeature,
    ) -> bool:
        """Update a competitor feature."""
        return self._competitor_tracker.update_feature(competitor_id, feature)

    def compare_competitors(
        self,
        competitor_ids: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Compare features across competitors."""
        return self._competitor_tracker.compare_features(competitor_ids)

    def get_feature_gaps(self) -> List[Dict[str, Any]]:
        """Get feature gaps."""
        return self._competitor_tracker.get_feature_gaps()

    # Pricing methods
    def update_pricing(self, pricing: PricingIntel):
        """Update competitor pricing."""
        self._pricing_monitor.update_pricing(pricing)

    def compare_pricing(
        self,
        competitor_ids: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Compare pricing across competitors."""
        return self._pricing_monitor.compare_pricing(competitor_ids)

    # Trend methods
    def add_trend(self, trend: MarketTrend):
        """Add a market trend."""
        self._trend_analyzer.add_trend(trend)

    def analyze_trends(self) -> Dict[str, Any]:
        """Analyze market trends."""
        return self._trend_analyzer.analyze_trends()

    # News methods
    def add_news(self, news: NewsItem):
        """Add a news item."""
        self._news_monitor.add_news(news)

    def search_news(
        self,
        query: Optional[str] = None,
        category: Optional[str] = None,
        days: int = 30,
    ) -> List[NewsItem]:
        """Search news."""
        return self._news_monitor.search_news(query, category, days=days)

    # Positioning methods
    def create_positioning_matrix(
        self,
        name: str,
        x_axis: str,
        y_axis: str,
    ) -> PositioningMatrix:
        """Create a competitive positioning matrix."""
        matrix = PositioningMatrix(
            id=str(uuid.uuid4()),
            name=name,
            x_axis=x_axis,
            y_axis=y_axis,
        )
        self._positioning_matrices[matrix.id] = matrix
        return matrix

    def update_positioning(
        self,
        matrix_id: str,
        competitor_id: str,
        x: float,
        y: float,
    ) -> bool:
        """Update competitor position in matrix."""
        matrix = self._positioning_matrices.get(matrix_id)
        if not matrix:
            return False
        matrix.competitors[competitor_id] = (x, y)
        return True

    # Insight methods
    def add_insight(self, insight: StrategicInsight):
        """Add a strategic insight."""
        self._insights[insight.id] = insight

    def generate_insights(self) -> List[StrategicInsight]:
        """Generate strategic insights from collected data."""
        insights = []

        # Generate insights from feature gaps
        gaps = self.get_feature_gaps()
        if gaps:
            top_gap = gaps[0]
            insight = StrategicInsight(
                id=str(uuid.uuid4()),
                title=f"Feature Gap: {top_gap['feature']}",
                description=f"Competitors have {top_gap['feature']} which we don't offer. Customer demand is {top_gap['customer_demand']}%.",
                insight_type=InsightType.OPPORTUNITY,
                priority=top_gap["importance"],
                recommendations=[
                    f"Evaluate building {top_gap['feature']}",
                    "Conduct customer research on demand",
                ],
            )
            insights.append(insight)
            self._insights[insight.id] = insight

        # Generate insights from price changes
        price_changes = self._pricing_monitor.get_price_changes(30)
        for change in price_changes:
            if abs(change["change_percentage"]) > 10:
                insight = StrategicInsight(
                    id=str(uuid.uuid4()),
                    title=f"Pricing Change: {change['competitor_id']}",
                    description=f"{change['competitor_id']} changed pricing by {change['change_percentage']:.1f}%",
                    insight_type=InsightType.THREAT if change["change_percentage"] < 0 else InsightType.OPPORTUNITY,
                    priority="medium",
                    recommendations=[
                        "Review our pricing strategy",
                        "Monitor customer reactions",
                    ],
                )
                insights.append(insight)
                self._insights[insight.id] = insight

        return insights

    def get_insights(
        self,
        insight_type: Optional[InsightType] = None,
        priority: Optional[str] = None,
    ) -> List[StrategicInsight]:
        """Get strategic insights."""
        insights = list(self._insights.values())

        if insight_type:
            insights = [i for i in insights if i.insight_type == insight_type]

        if priority:
            insights = [i for i in insights if i.priority == priority]

        return insights

    # Report methods
    def generate_executive_summary(self) -> str:
        """Generate executive summary."""
        return self._report_generator.generate_executive_summary()

    def generate_competitor_report(self, competitor_id: str) -> str:
        """Generate competitor report."""
        return self._report_generator.generate_competitor_report(competitor_id)

    @property
    def competitor_tracker(self) -> CompetitorTracker:
        """Get competitor tracker."""
        return self._competitor_tracker

    @property
    def pricing_monitor(self) -> PricingMonitor:
        """Get pricing monitor."""
        return self._pricing_monitor

    @property
    def trend_analyzer(self) -> TrendAnalyzer:
        """Get trend analyzer."""
        return self._trend_analyzer

    @property
    def news_monitor(self) -> NewsMonitor:
        """Get news monitor."""
        return self._news_monitor


# Global market intelligence engine instance
market_intel_engine = MarketIntelligenceEngine()
