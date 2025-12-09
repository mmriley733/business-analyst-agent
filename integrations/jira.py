"""
Jira Integration

Full Jira Cloud/Server integration for issue tracking,
sprint management, and project coordination.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, AsyncIterator
from enum import Enum
from datetime import datetime, timedelta
import asyncio
import json


class IssueType(Enum):
    """Jira issue types."""
    EPIC = "Epic"
    STORY = "Story"
    TASK = "Task"
    BUG = "Bug"
    SUBTASK = "Sub-task"
    SPIKE = "Spike"
    IMPROVEMENT = "Improvement"


class IssuePriority(Enum):
    """Issue priority levels."""
    HIGHEST = "Highest"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"
    LOWEST = "Lowest"


class IssueStatus(Enum):
    """Issue status workflow."""
    BACKLOG = "Backlog"
    TODO = "To Do"
    IN_PROGRESS = "In Progress"
    IN_REVIEW = "In Review"
    TESTING = "Testing"
    DONE = "Done"
    CLOSED = "Closed"


@dataclass
class JiraUser:
    """Jira user."""
    account_id: str
    display_name: str
    email: Optional[str] = None
    avatar_url: Optional[str] = None
    active: bool = True


@dataclass
class JiraIssue:
    """Jira issue."""
    key: str
    summary: str
    description: str
    issue_type: IssueType
    status: IssueStatus
    priority: IssuePriority
    project_key: str
    created: datetime
    updated: datetime
    reporter: Optional[JiraUser] = None
    assignee: Optional[JiraUser] = None
    labels: List[str] = field(default_factory=list)
    components: List[str] = field(default_factory=list)
    fix_versions: List[str] = field(default_factory=list)
    story_points: Optional[float] = None
    parent_key: Optional[str] = None
    subtasks: List[str] = field(default_factory=list)
    linked_issues: List[Dict[str, str]] = field(default_factory=list)
    comments: List[Dict[str, Any]] = field(default_factory=list)
    attachments: List[str] = field(default_factory=list)
    custom_fields: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "key": self.key,
            "summary": self.summary,
            "description": self.description,
            "issue_type": self.issue_type.value,
            "status": self.status.value,
            "priority": self.priority.value,
            "project_key": self.project_key,
            "labels": self.labels,
            "story_points": self.story_points,
            "assignee": self.assignee.display_name if self.assignee else None
        }


@dataclass
class JiraSprint:
    """Jira sprint."""
    id: int
    name: str
    state: str  # future, active, closed
    board_id: int
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    goal: Optional[str] = None
    issues: List[str] = field(default_factory=list)

    def calculate_velocity(self, completed_points: float) -> Dict[str, float]:
        """Calculate sprint velocity metrics."""
        if not self.start_date or not self.end_date:
            return {"error": "Sprint dates not set"}

        duration_days = (self.end_date - self.start_date).days
        return {
            "completed_points": completed_points,
            "duration_days": duration_days,
            "points_per_day": completed_points / duration_days if duration_days > 0 else 0
        }


@dataclass
class JiraBoard:
    """Jira board."""
    id: int
    name: str
    board_type: str  # scrum, kanban
    project_key: str
    columns: List[Dict[str, Any]] = field(default_factory=list)
    filter_id: Optional[int] = None


@dataclass
class JiraProject:
    """Jira project."""
    key: str
    name: str
    description: str
    lead: JiraUser
    project_type: str  # software, business
    style: str  # classic, next-gen
    url: Optional[str] = None
    issue_types: List[IssueType] = field(default_factory=list)
    components: List[str] = field(default_factory=list)
    versions: List[Dict[str, Any]] = field(default_factory=list)


class JiraClient:
    """
    Jira Cloud/Server client.

    Provides comprehensive Jira integration including issue management,
    sprint tracking, and project administration.
    """

    def __init__(
        self,
        base_url: str,
        username: str,
        api_token: str,
        cloud: bool = True
    ):
        self.base_url = base_url.rstrip('/')
        self.username = username
        self.api_token = api_token
        self.cloud = cloud
        self._session = None

    async def _request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict] = None,
        params: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Make API request."""
        # In real implementation, use aiohttp
        url = f"{self.base_url}/rest/api/3/{endpoint}"
        # Simulated response
        return {"status": "ok"}

    # Issue Management
    async def create_issue(
        self,
        project_key: str,
        summary: str,
        description: str,
        issue_type: IssueType,
        priority: IssuePriority = IssuePriority.MEDIUM,
        assignee: Optional[str] = None,
        labels: Optional[List[str]] = None,
        components: Optional[List[str]] = None,
        story_points: Optional[float] = None,
        parent_key: Optional[str] = None,
        custom_fields: Optional[Dict[str, Any]] = None
    ) -> JiraIssue:
        """Create a new issue."""
        payload = {
            "fields": {
                "project": {"key": project_key},
                "summary": summary,
                "description": {
                    "type": "doc",
                    "version": 1,
                    "content": [{"type": "paragraph", "content": [{"type": "text", "text": description}]}]
                },
                "issuetype": {"name": issue_type.value},
                "priority": {"name": priority.value}
            }
        }

        if assignee:
            payload["fields"]["assignee"] = {"accountId": assignee}
        if labels:
            payload["fields"]["labels"] = labels
        if components:
            payload["fields"]["components"] = [{"name": c} for c in components]
        if story_points:
            payload["fields"]["customfield_10016"] = story_points  # Standard story points field
        if parent_key:
            payload["fields"]["parent"] = {"key": parent_key}
        if custom_fields:
            payload["fields"].update(custom_fields)

        result = await self._request("POST", "issue", data=payload)

        return JiraIssue(
            key=result.get("key", f"{project_key}-1"),
            summary=summary,
            description=description,
            issue_type=issue_type,
            status=IssueStatus.TODO,
            priority=priority,
            project_key=project_key,
            created=datetime.now(),
            updated=datetime.now(),
            labels=labels or [],
            story_points=story_points
        )

    async def get_issue(self, issue_key: str) -> JiraIssue:
        """Get issue by key."""
        result = await self._request("GET", f"issue/{issue_key}")
        fields = result.get("fields", {})

        return JiraIssue(
            key=issue_key,
            summary=fields.get("summary", ""),
            description=fields.get("description", ""),
            issue_type=IssueType(fields.get("issuetype", {}).get("name", "Task")),
            status=IssueStatus(fields.get("status", {}).get("name", "To Do")),
            priority=IssuePriority(fields.get("priority", {}).get("name", "Medium")),
            project_key=fields.get("project", {}).get("key", ""),
            created=datetime.now(),
            updated=datetime.now()
        )

    async def update_issue(
        self,
        issue_key: str,
        updates: Dict[str, Any]
    ) -> JiraIssue:
        """Update an issue."""
        payload = {"fields": updates}
        await self._request("PUT", f"issue/{issue_key}", data=payload)
        return await self.get_issue(issue_key)

    async def transition_issue(
        self,
        issue_key: str,
        transition_name: str,
        resolution: Optional[str] = None,
        comment: Optional[str] = None
    ) -> None:
        """Transition issue to new status."""
        # Get available transitions
        transitions = await self._request("GET", f"issue/{issue_key}/transitions")

        transition_id = None
        for t in transitions.get("transitions", []):
            if t["name"].lower() == transition_name.lower():
                transition_id = t["id"]
                break

        if transition_id:
            payload: Dict[str, Any] = {"transition": {"id": transition_id}}
            if resolution:
                payload["fields"] = {"resolution": {"name": resolution}}
            if comment:
                payload["update"] = {
                    "comment": [{"add": {"body": comment}}]
                }
            await self._request("POST", f"issue/{issue_key}/transitions", data=payload)

    async def add_comment(
        self,
        issue_key: str,
        body: str,
        visibility: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """Add comment to issue."""
        payload = {
            "body": {
                "type": "doc",
                "version": 1,
                "content": [{"type": "paragraph", "content": [{"type": "text", "text": body}]}]
            }
        }
        if visibility:
            payload["visibility"] = visibility

        return await self._request("POST", f"issue/{issue_key}/comment", data=payload)

    async def link_issues(
        self,
        inward_issue: str,
        outward_issue: str,
        link_type: str = "Relates"
    ) -> None:
        """Link two issues together."""
        payload = {
            "type": {"name": link_type},
            "inwardIssue": {"key": inward_issue},
            "outwardIssue": {"key": outward_issue}
        }
        await self._request("POST", "issueLink", data=payload)

    async def search_issues(
        self,
        jql: str,
        start_at: int = 0,
        max_results: int = 50,
        fields: Optional[List[str]] = None
    ) -> List[JiraIssue]:
        """Search issues using JQL."""
        params = {
            "jql": jql,
            "startAt": start_at,
            "maxResults": max_results
        }
        if fields:
            params["fields"] = ",".join(fields)

        result = await self._request("GET", "search", params=params)

        issues = []
        for issue_data in result.get("issues", []):
            fields_data = issue_data.get("fields", {})
            issues.append(JiraIssue(
                key=issue_data.get("key", ""),
                summary=fields_data.get("summary", ""),
                description=fields_data.get("description", ""),
                issue_type=IssueType.TASK,
                status=IssueStatus.TODO,
                priority=IssuePriority.MEDIUM,
                project_key=fields_data.get("project", {}).get("key", ""),
                created=datetime.now(),
                updated=datetime.now()
            ))

        return issues

    # Sprint Management
    async def get_sprints(
        self,
        board_id: int,
        state: Optional[str] = None
    ) -> List[JiraSprint]:
        """Get sprints for a board."""
        params = {}
        if state:
            params["state"] = state

        result = await self._request("GET", f"board/{board_id}/sprint", params=params)

        sprints = []
        for sprint_data in result.get("values", []):
            sprints.append(JiraSprint(
                id=sprint_data.get("id", 0),
                name=sprint_data.get("name", ""),
                state=sprint_data.get("state", "future"),
                board_id=board_id,
                start_date=datetime.fromisoformat(sprint_data["startDate"]) if sprint_data.get("startDate") else None,
                end_date=datetime.fromisoformat(sprint_data["endDate"]) if sprint_data.get("endDate") else None,
                goal=sprint_data.get("goal")
            ))

        return sprints

    async def create_sprint(
        self,
        board_id: int,
        name: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        goal: Optional[str] = None
    ) -> JiraSprint:
        """Create a new sprint."""
        payload = {
            "name": name,
            "originBoardId": board_id
        }
        if start_date:
            payload["startDate"] = start_date.isoformat()
        if end_date:
            payload["endDate"] = end_date.isoformat()
        if goal:
            payload["goal"] = goal

        result = await self._request("POST", "sprint", data=payload)

        return JiraSprint(
            id=result.get("id", 0),
            name=name,
            state="future",
            board_id=board_id,
            start_date=start_date,
            end_date=end_date,
            goal=goal
        )

    async def start_sprint(self, sprint_id: int) -> None:
        """Start a sprint."""
        await self._request("POST", f"sprint/{sprint_id}/start")

    async def close_sprint(self, sprint_id: int) -> None:
        """Close a sprint."""
        await self._request("POST", f"sprint/{sprint_id}/close")

    async def add_issues_to_sprint(
        self,
        sprint_id: int,
        issue_keys: List[str]
    ) -> None:
        """Add issues to sprint."""
        payload = {"issues": issue_keys}
        await self._request("POST", f"sprint/{sprint_id}/issue", data=payload)

    async def get_sprint_report(
        self,
        board_id: int,
        sprint_id: int
    ) -> Dict[str, Any]:
        """Get sprint report with velocity metrics."""
        result = await self._request(
            "GET",
            f"rapid/charts/sprintreport?rapidViewId={board_id}&sprintId={sprint_id}"
        )

        completed_issues = result.get("contents", {}).get("completedIssues", [])
        incomplete_issues = result.get("contents", {}).get("issuesNotCompletedInCurrentSprint", [])

        completed_points = sum(
            issue.get("estimateStatistic", {}).get("statFieldValue", {}).get("value", 0)
            for issue in completed_issues
        )
        incomplete_points = sum(
            issue.get("estimateStatistic", {}).get("statFieldValue", {}).get("value", 0)
            for issue in incomplete_issues
        )

        return {
            "sprint_id": sprint_id,
            "completed_issues": len(completed_issues),
            "incomplete_issues": len(incomplete_issues),
            "completed_points": completed_points,
            "incomplete_points": incomplete_points,
            "velocity": completed_points,
            "completion_rate": completed_points / (completed_points + incomplete_points) * 100
            if (completed_points + incomplete_points) > 0 else 0
        }

    # Board Management
    async def get_boards(
        self,
        project_key: Optional[str] = None
    ) -> List[JiraBoard]:
        """Get boards."""
        params = {}
        if project_key:
            params["projectKeyOrId"] = project_key

        result = await self._request("GET", "board", params=params)

        boards = []
        for board_data in result.get("values", []):
            boards.append(JiraBoard(
                id=board_data.get("id", 0),
                name=board_data.get("name", ""),
                board_type=board_data.get("type", "scrum"),
                project_key=board_data.get("location", {}).get("projectKey", "")
            ))

        return boards

    async def get_board_configuration(
        self,
        board_id: int
    ) -> Dict[str, Any]:
        """Get board configuration including columns."""
        result = await self._request("GET", f"board/{board_id}/configuration")
        return {
            "columns": result.get("columnConfig", {}).get("columns", []),
            "estimation": result.get("estimation", {}),
            "ranking": result.get("ranking", {})
        }

    # Project Management
    async def get_project(self, project_key: str) -> JiraProject:
        """Get project details."""
        result = await self._request("GET", f"project/{project_key}")

        return JiraProject(
            key=result.get("key", project_key),
            name=result.get("name", ""),
            description=result.get("description", ""),
            lead=JiraUser(
                account_id=result.get("lead", {}).get("accountId", ""),
                display_name=result.get("lead", {}).get("displayName", "")
            ),
            project_type=result.get("projectTypeKey", "software"),
            style=result.get("style", "classic"),
            url=result.get("url")
        )

    async def get_project_versions(
        self,
        project_key: str
    ) -> List[Dict[str, Any]]:
        """Get project versions."""
        result = await self._request("GET", f"project/{project_key}/versions")
        return result

    async def create_version(
        self,
        project_key: str,
        name: str,
        description: Optional[str] = None,
        release_date: Optional[datetime] = None,
        start_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Create a new version."""
        payload = {
            "project": project_key,
            "name": name
        }
        if description:
            payload["description"] = description
        if release_date:
            payload["releaseDate"] = release_date.strftime("%Y-%m-%d")
        if start_date:
            payload["startDate"] = start_date.strftime("%Y-%m-%d")

        return await self._request("POST", "version", data=payload)

    # Reporting
    async def get_velocity_chart(
        self,
        board_id: int,
        sprints: int = 7
    ) -> Dict[str, Any]:
        """Get velocity chart data."""
        result = await self._request(
            "GET",
            f"rapid/charts/velocity?rapidViewId={board_id}"
        )

        velocities = result.get("velocityStatEntries", {})

        return {
            "sprints": [
                {
                    "sprint_id": sprint_id,
                    "committed": data.get("estimated", {}).get("value", 0),
                    "completed": data.get("completed", {}).get("value", 0)
                }
                for sprint_id, data in list(velocities.items())[-sprints:]
            ],
            "average_velocity": sum(
                data.get("completed", {}).get("value", 0)
                for data in velocities.values()
            ) / len(velocities) if velocities else 0
        }

    async def get_burndown_chart(
        self,
        board_id: int,
        sprint_id: int
    ) -> Dict[str, Any]:
        """Get burndown chart data."""
        result = await self._request(
            "GET",
            f"rapid/charts/scopechangeburndownchart?rapidViewId={board_id}&sprintId={sprint_id}"
        )
        return result

    # Bulk Operations
    async def bulk_create_issues(
        self,
        issues: List[Dict[str, Any]]
    ) -> List[JiraIssue]:
        """Bulk create issues."""
        payload = {"issueUpdates": [{"fields": issue} for issue in issues]}
        result = await self._request("POST", "issue/bulk", data=payload)

        created_issues = []
        for issue_data in result.get("issues", []):
            created_issues.append(await self.get_issue(issue_data["key"]))

        return created_issues

    async def bulk_transition_issues(
        self,
        issue_keys: List[str],
        transition_name: str
    ) -> Dict[str, Any]:
        """Bulk transition issues."""
        results = {"success": [], "failed": []}

        for key in issue_keys:
            try:
                await self.transition_issue(key, transition_name)
                results["success"].append(key)
            except Exception as e:
                results["failed"].append({"key": key, "error": str(e)})

        return results

    # JQL Builder Helper
    def build_jql(
        self,
        project: Optional[str] = None,
        issue_type: Optional[IssueType] = None,
        status: Optional[IssueStatus] = None,
        assignee: Optional[str] = None,
        labels: Optional[List[str]] = None,
        sprint: Optional[str] = None,
        created_after: Optional[datetime] = None,
        updated_after: Optional[datetime] = None,
        text_search: Optional[str] = None,
        order_by: str = "created DESC"
    ) -> str:
        """Build JQL query from parameters."""
        conditions = []

        if project:
            conditions.append(f'project = "{project}"')
        if issue_type:
            conditions.append(f'issuetype = "{issue_type.value}"')
        if status:
            conditions.append(f'status = "{status.value}"')
        if assignee:
            if assignee == "currentUser":
                conditions.append("assignee = currentUser()")
            else:
                conditions.append(f'assignee = "{assignee}"')
        if labels:
            label_conditions = " AND ".join(f'labels = "{label}"' for label in labels)
            conditions.append(f"({label_conditions})")
        if sprint:
            conditions.append(f'sprint = "{sprint}"')
        if created_after:
            conditions.append(f'created >= "{created_after.strftime("%Y-%m-%d")}"')
        if updated_after:
            conditions.append(f'updated >= "{updated_after.strftime("%Y-%m-%d")}"')
        if text_search:
            conditions.append(f'text ~ "{text_search}"')

        jql = " AND ".join(conditions) if conditions else ""
        if order_by:
            jql += f" ORDER BY {order_by}"

        return jql.strip()
