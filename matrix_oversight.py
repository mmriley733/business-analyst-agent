#!/usr/bin/env python3
"""
Matrix Oversight Client - Human Oversight for AI Agent Suite

Provides human oversight capabilities via Matrix chat protocol.
Allows humans to observe agent activities, approve actions, and intervene when needed.

Features:
- Real-time activity feed from all agents
- Approval workflows for sensitive operations
- Activity dashboard with agent status
- Human intervention capabilities

Usage:
    python3 matrix_oversight.py --demo
    python3 matrix_oversight.py --dashboard
    python3 matrix_oversight.py --pending-approvals
    python3 matrix_oversight.py --activity-feed
"""

AGENT_NAME = "Matrix Oversight"
AGENT_ROLE = "Human Interface"

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional, List, Dict, Any, Callable
from enum import Enum


# =============================================================================
# ENUMS AND CONSTANTS
# =============================================================================

class ApprovalStatus(Enum):
    """Status of approval requests."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"
    AUTO_APPROVED = "auto_approved"


class ActivityType(Enum):
    """Types of agent activities."""
    WORK_STARTED = "work_started"
    WORK_COMPLETED = "work_completed"
    SECURITY_FINDING = "security_finding"
    BLOCKER_REPORTED = "blocker_reported"
    DEPLOYMENT_REQUESTED = "deployment_requested"
    RELEASE_PREPARED = "release_prepared"
    APPROVAL_REQUESTED = "approval_requested"
    MESSAGE_SENT = "message_sent"
    ERROR = "error"


class ApprovalType(Enum):
    """Types of actions requiring approval."""
    PRODUCTION_DEPLOY = "production_deploy"
    SECURITY_EXCEPTION = "security_exception"
    MAJOR_RELEASE = "major_release"
    INFRASTRUCTURE_CHANGE = "infrastructure_change"
    DATA_ACCESS = "data_access"
    COST_THRESHOLD = "cost_threshold"


# Approval thresholds
APPROVAL_THRESHOLDS = {
    ApprovalType.COST_THRESHOLD: 500.00,  # Monthly cost above $500 needs approval
    ApprovalType.PRODUCTION_DEPLOY: True,  # All prod deploys need approval
    ApprovalType.MAJOR_RELEASE: True,      # Major version bumps need approval
}


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class ActivityEntry:
    """A single activity in the feed."""
    timestamp: str
    agent: str
    activity_type: ActivityType
    summary: str
    details: Dict[str, Any] = field(default_factory=dict)
    severity: str = "info"  # info, warning, error, critical

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "agent": self.agent,
            "activity_type": self.activity_type.value,
            "summary": self.summary,
            "details": self.details,
            "severity": self.severity
        }


@dataclass
class ApprovalRequest:
    """A request for human approval."""
    request_id: str
    timestamp: str
    requesting_agent: str
    approval_type: ApprovalType
    title: str
    description: str
    context: Dict[str, Any] = field(default_factory=dict)
    status: ApprovalStatus = ApprovalStatus.PENDING
    expires_at: Optional[str] = None
    approved_by: Optional[str] = None
    approved_at: Optional[str] = None
    rejection_reason: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "request_id": self.request_id,
            "timestamp": self.timestamp,
            "requesting_agent": self.requesting_agent,
            "approval_type": self.approval_type.value,
            "title": self.title,
            "description": self.description,
            "context": self.context,
            "status": self.status.value,
            "expires_at": self.expires_at,
            "approved_by": self.approved_by,
            "approved_at": self.approved_at,
            "rejection_reason": self.rejection_reason
        }


@dataclass
class AgentStatus:
    """Status of an agent."""
    agent_id: str
    agent_name: str
    role: str
    status: str  # online, busy, offline, error
    current_task: Optional[str] = None
    last_heartbeat: Optional[str] = None
    messages_sent: int = 0
    messages_received: int = 0
    tasks_completed: int = 0
    errors: int = 0


# =============================================================================
# MATRIX OVERSIGHT CLIENT
# =============================================================================

class MatrixOversightClient:
    """
    Matrix-based human oversight for the AI Agent Suite.

    In production, this would connect to a Matrix homeserver.
    For now, it provides the interface and local simulation.
    """

    def __init__(self, room_id: str = "!ai-agents:matrix.local"):
        self.room_id = room_id
        self.activity_feed: List[ActivityEntry] = []
        self.pending_approvals: Dict[str, ApprovalRequest] = {}
        self.agent_statuses: Dict[str, AgentStatus] = {}
        self.approval_handlers: Dict[ApprovalType, Callable] = {}
        self._initialize_agents()

    def _initialize_agents(self):
        """Initialize agent status tracking."""
        agents = [
            ("betty-pm", "Betty", "Project Manager"),
            ("max-ba", "Max", "Business Analyst"),
            ("gideon-git", "Gideon", "Git Expert"),
            ("vera-mcp-security", "Vera", "MCP Security"),
            ("sage-python-security", "Sage", "Python Security"),
            ("stratos-cfn", "Stratos", "CloudFormation"),
            ("mercury-nats", "Mercury", "Communications"),
        ]
        for agent_id, name, role in agents:
            self.agent_statuses[agent_id] = AgentStatus(
                agent_id=agent_id,
                agent_name=name,
                role=role,
                status="online",
                last_heartbeat=datetime.now().isoformat()
            )

    # -------------------------------------------------------------------------
    # Activity Feed
    # -------------------------------------------------------------------------

    def log_activity(self, agent: str, activity_type: ActivityType,
                     summary: str, details: Dict[str, Any] = None,
                     severity: str = "info"):
        """Log an activity to the feed."""
        entry = ActivityEntry(
            timestamp=datetime.now().isoformat(),
            agent=agent,
            activity_type=activity_type,
            summary=summary,
            details=details or {},
            severity=severity
        )
        self.activity_feed.append(entry)

        # Update agent stats
        if agent in self.agent_statuses:
            self.agent_statuses[agent].messages_sent += 1

        return entry

    def get_activity_feed(self, limit: int = 50,
                          agent: str = None,
                          severity: str = None) -> List[ActivityEntry]:
        """Get recent activities, optionally filtered."""
        feed = self.activity_feed

        if agent:
            feed = [a for a in feed if a.agent == agent]

        if severity:
            feed = [a for a in feed if a.severity == severity]

        return feed[-limit:]

    def format_activity_feed(self, limit: int = 20) -> str:
        """Format activity feed for display."""
        lines = ["# AI Agent Activity Feed\n"]
        lines.append(f"Last {limit} activities:\n")

        severity_icons = {
            "info": "ℹ️",
            "warning": "⚠️",
            "error": "❌",
            "critical": "🚨"
        }

        for entry in reversed(self.get_activity_feed(limit)):
            icon = severity_icons.get(entry.severity, "•")
            time = entry.timestamp[11:19]  # HH:MM:SS
            lines.append(f"{icon} [{time}] **{entry.agent}**: {entry.summary}")

        return "\n".join(lines)

    # -------------------------------------------------------------------------
    # Approval Workflows
    # -------------------------------------------------------------------------

    def request_approval(self, requesting_agent: str,
                         approval_type: ApprovalType,
                         title: str, description: str,
                         context: Dict[str, Any] = None) -> ApprovalRequest:
        """Request human approval for an action."""
        import hashlib

        request_id = hashlib.sha256(
            f"{requesting_agent}{datetime.now().isoformat()}{title}".encode()
        ).hexdigest()[:12]

        request = ApprovalRequest(
            request_id=request_id,
            timestamp=datetime.now().isoformat(),
            requesting_agent=requesting_agent,
            approval_type=approval_type,
            title=title,
            description=description,
            context=context or {},
            status=ApprovalStatus.PENDING
        )

        self.pending_approvals[request_id] = request

        # Log the activity
        self.log_activity(
            agent=requesting_agent,
            activity_type=ActivityType.APPROVAL_REQUESTED,
            summary=f"Approval requested: {title}",
            details={"request_id": request_id, "type": approval_type.value},
            severity="warning"
        )

        return request

    def approve(self, request_id: str, approved_by: str,
                notes: str = "") -> Optional[ApprovalRequest]:
        """Approve a pending request."""
        if request_id not in self.pending_approvals:
            return None

        request = self.pending_approvals[request_id]
        request.status = ApprovalStatus.APPROVED
        request.approved_by = approved_by
        request.approved_at = datetime.now().isoformat()

        # Log the approval
        self.log_activity(
            agent="human",
            activity_type=ActivityType.WORK_COMPLETED,
            summary=f"Approved: {request.title}",
            details={"request_id": request_id, "approved_by": approved_by},
            severity="info"
        )

        # Call handler if registered
        if request.approval_type in self.approval_handlers:
            self.approval_handlers[request.approval_type](request)

        return request

    def reject(self, request_id: str, rejected_by: str,
               reason: str) -> Optional[ApprovalRequest]:
        """Reject a pending request."""
        if request_id not in self.pending_approvals:
            return None

        request = self.pending_approvals[request_id]
        request.status = ApprovalStatus.REJECTED
        request.approved_by = rejected_by
        request.approved_at = datetime.now().isoformat()
        request.rejection_reason = reason

        # Log the rejection
        self.log_activity(
            agent="human",
            activity_type=ActivityType.BLOCKER_REPORTED,
            summary=f"Rejected: {request.title}",
            details={"request_id": request_id, "reason": reason},
            severity="warning"
        )

        return request

    def get_pending_approvals(self) -> List[ApprovalRequest]:
        """Get all pending approval requests."""
        return [r for r in self.pending_approvals.values()
                if r.status == ApprovalStatus.PENDING]

    def format_pending_approvals(self) -> str:
        """Format pending approvals for display."""
        pending = self.get_pending_approvals()

        if not pending:
            return "# Pending Approvals\n\nNo pending approvals."

        lines = ["# Pending Approvals\n"]
        lines.append(f"{len(pending)} approval(s) waiting:\n")

        for req in pending:
            lines.append(f"## [{req.request_id}] {req.title}")
            lines.append(f"- **Type:** {req.approval_type.value}")
            lines.append(f"- **From:** {req.requesting_agent}")
            lines.append(f"- **Time:** {req.timestamp}")
            lines.append(f"- **Description:** {req.description}")
            if req.context:
                lines.append(f"- **Context:** {json.dumps(req.context, indent=2)}")
            lines.append("")

        return "\n".join(lines)

    def register_approval_handler(self, approval_type: ApprovalType,
                                   handler: Callable[[ApprovalRequest], None]):
        """Register a handler for when an approval is granted."""
        self.approval_handlers[approval_type] = handler

    # -------------------------------------------------------------------------
    # Dashboard
    # -------------------------------------------------------------------------

    def update_agent_status(self, agent_id: str, status: str,
                            current_task: str = None):
        """Update an agent's status."""
        if agent_id in self.agent_statuses:
            self.agent_statuses[agent_id].status = status
            self.agent_statuses[agent_id].current_task = current_task
            self.agent_statuses[agent_id].last_heartbeat = datetime.now().isoformat()

    def record_task_completion(self, agent_id: str):
        """Record a completed task for an agent."""
        if agent_id in self.agent_statuses:
            self.agent_statuses[agent_id].tasks_completed += 1

    def record_error(self, agent_id: str):
        """Record an error for an agent."""
        if agent_id in self.agent_statuses:
            self.agent_statuses[agent_id].errors += 1

    def get_dashboard(self) -> Dict[str, Any]:
        """Get dashboard data."""
        return {
            "timestamp": datetime.now().isoformat(),
            "agents": {k: asdict(v) for k, v in self.agent_statuses.items()},
            "pending_approvals": len(self.get_pending_approvals()),
            "recent_activities": len(self.activity_feed),
            "total_tasks_completed": sum(
                a.tasks_completed for a in self.agent_statuses.values()
            ),
            "total_errors": sum(
                a.errors for a in self.agent_statuses.values()
            )
        }

    def format_dashboard(self) -> str:
        """Format dashboard for display."""
        lines = ["# AI Agent Suite Dashboard\n"]
        lines.append(f"_Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}_\n")

        # Agent Status Table
        lines.append("## Agent Status\n")
        lines.append("| Agent | Role | Status | Current Task | Tasks Done |")
        lines.append("|-------|------|--------|--------------|------------|")

        status_icons = {
            "online": "🟢",
            "busy": "🟡",
            "offline": "⚫",
            "error": "🔴"
        }

        for status in self.agent_statuses.values():
            icon = status_icons.get(status.status, "⚪")
            task = status.current_task or "-"
            if len(task) > 20:
                task = task[:17] + "..."
            lines.append(
                f"| {icon} {status.agent_name} | {status.role} | "
                f"{status.status} | {task} | {status.tasks_completed} |"
            )

        # Summary
        pending = len(self.get_pending_approvals())
        lines.append(f"\n## Summary\n")
        lines.append(f"- **Pending Approvals:** {pending}")
        lines.append(f"- **Recent Activities:** {len(self.activity_feed)}")
        lines.append(f"- **Total Tasks Completed:** {sum(a.tasks_completed for a in self.agent_statuses.values())}")

        if pending > 0:
            lines.append(f"\n⚠️ **{pending} approval(s) require attention!**")

        return "\n".join(lines)

    # -------------------------------------------------------------------------
    # Matrix Message Formatting
    # -------------------------------------------------------------------------

    def format_matrix_message(self, content: str,
                               msg_type: str = "m.text") -> Dict[str, Any]:
        """Format a message for Matrix protocol."""
        return {
            "msgtype": msg_type,
            "body": content,
            "format": "org.matrix.custom.html" if msg_type == "m.text" else None,
            "formatted_body": self._markdown_to_html(content) if msg_type == "m.text" else None
        }

    def _markdown_to_html(self, content: str) -> str:
        """Simple markdown to HTML conversion."""
        # This is a simplified version - in production use a proper markdown parser
        html = content
        html = html.replace("\n", "<br>")
        # Bold
        import re
        html = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html)
        # Headers
        html = re.sub(r'^# (.+)$', r'<h1>\1</h1>', html, flags=re.MULTILINE)
        html = re.sub(r'^## (.+)$', r'<h2>\1</h2>', html, flags=re.MULTILINE)
        return html


# =============================================================================
# CLI INTERFACE
# =============================================================================

def print_banner():
    """Print CLI banner."""
    banner = """
╔══════════════════════════════════════════════════════════════════╗
║              Matrix Oversight - Human Interface                   ║
║                                                                   ║
║  Activity Feed | Approvals | Dashboard | Agent Monitoring         ║
╚══════════════════════════════════════════════════════════════════╝
"""
    print(banner)


def demo():
    """Run demonstration."""
    print("\n## Matrix Oversight Demo\n")

    client = MatrixOversightClient()

    # Simulate agent activities
    print("### Simulating Agent Activities...\n")

    # Betty dispatches work
    client.log_activity(
        agent="betty-pm",
        activity_type=ActivityType.WORK_STARTED,
        summary="Dispatched feature analysis to Max",
        details={"feature": "User Authentication", "priority": "high"}
    )
    client.update_agent_status("betty-pm", "busy", "Coordinating Phase 4.1")

    # Max completes analysis
    client.log_activity(
        agent="max-ba",
        activity_type=ActivityType.WORK_COMPLETED,
        summary="Completed analysis: User Authentication",
        details={"rice_score": 85, "recommendation": "proceed"}
    )
    client.record_task_completion("max-ba")

    # Sage finds vulnerability
    client.log_activity(
        agent="sage-python-security",
        activity_type=ActivityType.SECURITY_FINDING,
        summary="HIGH: SQL Injection in auth module",
        details={"file": "src/auth/queries.py", "line": 45},
        severity="warning"
    )

    # Stratos requests approval for infrastructure
    approval = client.request_approval(
        requesting_agent="stratos-cfn",
        approval_type=ApprovalType.INFRASTRUCTURE_CHANGE,
        title="Deploy EKS Cluster to Production",
        description="Deploy production EKS cluster with 3 nodes",
        context={
            "monthly_cost": 450.00,
            "template": "eks",
            "environment": "production",
            "nodes": 3
        }
    )
    print(f"  ✓ Approval requested: {approval.request_id}")

    # Show dashboard
    print("\n### Agent Dashboard\n")
    print(client.format_dashboard())

    # Show pending approvals
    print("\n" + client.format_pending_approvals())

    # Show activity feed
    print("\n" + client.format_activity_feed(10))

    # Approve the request
    print("\n### Approving Infrastructure Request...\n")
    client.approve(approval.request_id, "admin@example.com", "Approved for Q1 deployment")
    print(f"  ✓ Request {approval.request_id} approved")

    # Show updated dashboard
    print("\n### Updated Dashboard\n")
    print(client.format_dashboard())


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Matrix Oversight - Human Interface for AI Agent Suite"
    )
    parser.add_argument("--demo", action="store_true", help="Run demonstration")
    parser.add_argument("--dashboard", action="store_true", help="Show dashboard")
    parser.add_argument("--pending-approvals", action="store_true",
                        help="Show pending approvals")
    parser.add_argument("--activity-feed", action="store_true",
                        help="Show activity feed")

    args = parser.parse_args()
    print_banner()

    if args.demo:
        demo()
    elif args.dashboard or args.pending_approvals or args.activity_feed:
        client = MatrixOversightClient()
        if args.dashboard:
            print(client.format_dashboard())
        if args.pending_approvals:
            print(client.format_pending_approvals())
        if args.activity_feed:
            print(client.format_activity_feed())
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
