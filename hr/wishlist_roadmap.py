"""
Wishlist-Roadmap Integration
Owner: Betty (Project Manager Agent)

Integrates the agent wishlist with the project roadmap system.
Allows wishes to be converted into roadmap items and tracked through batches.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from .wishlist import Wish, WishStatus, WishCategory, WishPriority, AgentWishlist


class RoadmapPriority(Enum):
    """Priority for roadmap placement."""
    NEXT_BATCH = "next_batch"       # Include in the very next batch
    UPCOMING = "upcoming"           # Within next 2-3 batches
    BACKLOG = "backlog"             # Future consideration
    DEFERRED = "deferred"           # Not currently planned


@dataclass
class WishRoadmapItem:
    """A wish that has been promoted to a roadmap item."""
    wish_id: str
    title: str
    description: str
    source_agent: str
    category: WishCategory

    # Roadmap placement
    roadmap_priority: RoadmapPriority = RoadmapPriority.BACKLOG
    target_batch: Optional[int] = None
    phase_id: Optional[str] = None

    # Requirements derived from wish
    requirements: List[str] = field(default_factory=list)
    affected_agents: List[str] = field(default_factory=list)
    estimated_effort: str = "M"  # S, M, L

    # Tracking
    promoted_at: datetime = field(default_factory=datetime.now)
    promoted_by: str = ""
    status: str = "planned"  # planned, scheduled, in_progress, completed

    def to_dict(self) -> Dict[str, Any]:
        return {
            "wish_id": self.wish_id,
            "title": self.title,
            "description": self.description,
            "source_agent": self.source_agent,
            "category": self.category.value,
            "roadmap_priority": self.roadmap_priority.value,
            "target_batch": self.target_batch,
            "phase_id": self.phase_id,
            "estimated_effort": self.estimated_effort,
            "status": self.status,
        }


class WishlistRoadmapIntegration:
    """
    Integrates agent wishes with the project roadmap.

    Responsibilities:
    - Promote wishes to roadmap items
    - Schedule wishes into batches
    - Track implementation progress
    - Generate reports on wishlist-roadmap status
    """

    def __init__(self, wishlist: AgentWishlist = None):
        self._wishlist = wishlist or AgentWishlist()
        self._roadmap_items: Dict[str, WishRoadmapItem] = {}
        self._batch_wishes: Dict[int, List[str]] = {}  # batch_number -> wish_ids

    def promote_wish_to_roadmap(
        self,
        wish_id: str,
        priority: RoadmapPriority = RoadmapPriority.BACKLOG,
        target_batch: Optional[int] = None,
        requirements: List[str] = None,
        effort: str = "M",
        promoted_by: str = "Betty",
    ) -> Optional[WishRoadmapItem]:
        """
        Promote a wish to a roadmap item.

        Args:
            wish_id: ID of the wish to promote
            priority: Roadmap priority level
            target_batch: Optional specific batch number
            requirements: Technical requirements for implementation
            effort: Estimated effort (S, M, L)
            promoted_by: Who promoted this wish

        Returns:
            WishRoadmapItem or None if wish not found
        """
        wish = self._wishlist.get_wish(wish_id)
        if not wish:
            return None

        # Update wish status
        self._wishlist.update_status(
            wish_id,
            WishStatus.APPROVED,
            promoted_by,
            f"Promoted to roadmap with priority: {priority.value}"
        )

        # Create roadmap item
        item = WishRoadmapItem(
            wish_id=wish_id,
            title=wish.title,
            description=wish.description,
            source_agent=wish.agent_name,
            category=wish.category,
            roadmap_priority=priority,
            target_batch=target_batch,
            requirements=requirements or [],
            affected_agents=wish.affected_agents,
            estimated_effort=effort,
            promoted_by=promoted_by,
        )

        self._roadmap_items[wish_id] = item

        # Add to batch tracking if target specified
        if target_batch:
            if target_batch not in self._batch_wishes:
                self._batch_wishes[target_batch] = []
            self._batch_wishes[target_batch].append(wish_id)

        return item

    def schedule_wish_to_batch(
        self,
        wish_id: str,
        batch_number: int,
        phase_id: Optional[str] = None,
    ) -> bool:
        """Schedule a promoted wish to a specific batch."""
        if wish_id not in self._roadmap_items:
            return False

        item = self._roadmap_items[wish_id]

        # Remove from old batch if any
        if item.target_batch and item.target_batch in self._batch_wishes:
            if wish_id in self._batch_wishes[item.target_batch]:
                self._batch_wishes[item.target_batch].remove(wish_id)

        # Add to new batch
        item.target_batch = batch_number
        item.phase_id = phase_id
        item.status = "scheduled"

        if batch_number not in self._batch_wishes:
            self._batch_wishes[batch_number] = []
        self._batch_wishes[batch_number].append(wish_id)

        # Update wishlist status
        self._wishlist.update_status(
            wish_id,
            WishStatus.IN_PROGRESS if phase_id else WishStatus.APPROVED,
            "Betty",
            f"Scheduled for Batch {batch_number}" + (f", Phase {phase_id}" if phase_id else "")
        )

        return True

    def mark_wish_completed(
        self,
        wish_id: str,
        completion_notes: str = "",
    ) -> bool:
        """Mark a wish as completed."""
        if wish_id not in self._roadmap_items:
            # Check if it's in the wishlist
            wish = self._wishlist.get_wish(wish_id)
            if wish:
                self._wishlist.update_status(
                    wish_id,
                    WishStatus.COMPLETED,
                    "Betty",
                    completion_notes or "Wish implemented successfully"
                )
                return True
            return False

        item = self._roadmap_items[wish_id]
        item.status = "completed"

        # Update wishlist
        self._wishlist.update_status(
            wish_id,
            WishStatus.COMPLETED,
            "Betty",
            completion_notes or "Wish implemented successfully"
        )

        return True

    def get_wishes_for_batch(self, batch_number: int) -> List[WishRoadmapItem]:
        """Get all wishes scheduled for a batch."""
        wish_ids = self._batch_wishes.get(batch_number, [])
        return [self._roadmap_items[wid] for wid in wish_ids if wid in self._roadmap_items]

    def get_pending_high_priority_wishes(self) -> List[Wish]:
        """Get high priority wishes not yet on roadmap."""
        all_wishes = self._wishlist.get_all_wishes(
            priority=WishPriority.HIGH,
            status=WishStatus.SUBMITTED
        )
        # Filter out those already on roadmap
        return [w for w in all_wishes if w.id not in self._roadmap_items]

    def suggest_wishes_for_next_batch(self, limit: int = 5) -> List[Dict[str, Any]]:
        """
        Suggest wishes to include in the next batch based on:
        - Priority
        - Number of upvotes
        - Impact on team
        """
        # Get all pending wishes
        pending = self._wishlist.get_all_wishes(status=WishStatus.SUBMITTED)

        # Score wishes
        scored = []
        for wish in pending:
            if wish.id in self._roadmap_items:
                continue

            score = 0

            # Priority score
            priority_scores = {
                WishPriority.CRITICAL: 100,
                WishPriority.HIGH: 50,
                WishPriority.MEDIUM: 20,
                WishPriority.LOW: 5,
            }
            score += priority_scores.get(wish.priority, 10)

            # Upvote score
            score += len(wish.upvotes) * 10

            # Impact score (more affected agents = higher impact)
            score += len(wish.affected_agents) * 5

            # Category bonus for tools (often high impact)
            if wish.category == WishCategory.TOOL:
                score += 15

            scored.append({
                "wish": wish,
                "score": score,
                "reason": self._generate_suggestion_reason(wish, score),
            })

        # Sort by score and return top suggestions
        scored.sort(key=lambda x: x["score"], reverse=True)

        return [
            {
                "wish_id": s["wish"].id,
                "title": s["wish"].title,
                "agent": s["wish"].agent_name,
                "priority": s["wish"].priority.value,
                "score": s["score"],
                "reason": s["reason"],
            }
            for s in scored[:limit]
        ]

    def _generate_suggestion_reason(self, wish: Wish, score: int) -> str:
        """Generate reason for suggesting a wish."""
        reasons = []

        if wish.priority == WishPriority.CRITICAL:
            reasons.append("Critical priority - blocking work")
        elif wish.priority == WishPriority.HIGH:
            reasons.append("High priority item")

        if len(wish.upvotes) > 0:
            reasons.append(f"{len(wish.upvotes)} team upvotes")

        if len(wish.affected_agents) > 2:
            reasons.append(f"Impacts {len(wish.affected_agents)} agents")

        if wish.category == WishCategory.TOOL:
            reasons.append("New capability request")

        return "; ".join(reasons) if reasons else "Standard priority item"

    def get_roadmap_integration_summary(self) -> Dict[str, Any]:
        """Get summary of wishlist-roadmap integration status."""
        all_wishes = self._wishlist.get_all_wishes()

        # Count by status
        on_roadmap = len(self._roadmap_items)
        completed = len([w for w in all_wishes if w.status == WishStatus.COMPLETED])
        in_progress = len([w for w in all_wishes if w.status == WishStatus.IN_PROGRESS])
        pending = len([w for w in all_wishes if w.status == WishStatus.SUBMITTED])

        # Wishes per batch
        batch_summary = {}
        for batch_num, wish_ids in self._batch_wishes.items():
            batch_summary[f"Batch {batch_num}"] = len(wish_ids)

        return {
            "total_wishes": len(all_wishes),
            "on_roadmap": on_roadmap,
            "completed": completed,
            "in_progress": in_progress,
            "pending_review": pending,
            "wishes_per_batch": batch_summary,
            "completion_rate": f"{(completed / len(all_wishes) * 100):.1f}%" if all_wishes else "0%",
        }

    def generate_batch_planning_report(self, batch_number: int) -> str:
        """Generate a report for batch planning including wish candidates."""
        lines = [
            f"# Batch {batch_number} - Wishlist Integration Report",
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "",
        ]

        # Scheduled wishes
        scheduled = self.get_wishes_for_batch(batch_number)
        if scheduled:
            lines.extend([
                "## Scheduled Wishes",
                "",
                "| Title | Agent | Effort | Status |",
                "|-------|-------|--------|--------|",
            ])
            for item in scheduled:
                lines.append(f"| {item.title} | {item.source_agent} | {item.estimated_effort} | {item.status} |")
            lines.append("")
        else:
            lines.extend(["## Scheduled Wishes", "", "No wishes scheduled for this batch yet.", ""])

        # Suggestions for this batch
        suggestions = self.suggest_wishes_for_next_batch(5)
        if suggestions:
            lines.extend([
                "## Suggested Wishes to Consider",
                "",
                "| Title | Agent | Priority | Score | Reason |",
                "|-------|-------|----------|-------|--------|",
            ])
            for s in suggestions:
                lines.append(f"| {s['title'][:30]}... | {s['agent']} | {s['priority']} | {s['score']} | {s['reason'][:40]}... |")
            lines.append("")

        # Overall status
        summary = self.get_roadmap_integration_summary()
        lines.extend([
            "## Wishlist Status Summary",
            "",
            f"- Total Wishes: {summary['total_wishes']}",
            f"- On Roadmap: {summary['on_roadmap']}",
            f"- Completed: {summary['completed']}",
            f"- In Progress: {summary['in_progress']}",
            f"- Pending Review: {summary['pending_review']}",
            f"- Completion Rate: {summary['completion_rate']}",
            "",
        ])

        return "\n".join(lines)


# Global integration instance
wishlist_roadmap = WishlistRoadmapIntegration()
