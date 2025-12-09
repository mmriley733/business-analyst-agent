"""
GitHub Advanced Integration

Advanced GitHub features including PR analysis, code review automation,
workflow management, Dependabot, and security advisories.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Set
from enum import Enum
from datetime import datetime, timedelta
import asyncio
import re


class PRState(Enum):
    """Pull request state."""
    OPEN = "open"
    CLOSED = "closed"
    MERGED = "merged"


class ReviewState(Enum):
    """Review state."""
    APPROVED = "APPROVED"
    CHANGES_REQUESTED = "CHANGES_REQUESTED"
    COMMENTED = "COMMENTED"
    PENDING = "PENDING"
    DISMISSED = "DISMISSED"


class WorkflowStatus(Enum):
    """Workflow run status."""
    QUEUED = "queued"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    WAITING = "waiting"
    REQUESTED = "requested"
    PENDING = "pending"


class WorkflowConclusion(Enum):
    """Workflow run conclusion."""
    SUCCESS = "success"
    FAILURE = "failure"
    CANCELLED = "cancelled"
    SKIPPED = "skipped"
    TIMED_OUT = "timed_out"
    ACTION_REQUIRED = "action_required"


class SeverityLevel(Enum):
    """Security severity levels."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class PullRequest:
    """GitHub pull request."""
    number: int
    title: str
    body: str
    state: PRState
    author: str
    base_branch: str
    head_branch: str
    created_at: datetime
    updated_at: datetime
    merged_at: Optional[datetime] = None
    merged_by: Optional[str] = None
    labels: List[str] = field(default_factory=list)
    reviewers: List[str] = field(default_factory=list)
    assignees: List[str] = field(default_factory=list)
    commits: int = 0
    additions: int = 0
    deletions: int = 0
    changed_files: int = 0
    draft: bool = False
    mergeable: Optional[bool] = None
    reviews: List[Dict[str, Any]] = field(default_factory=list)
    checks: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class CodeReview:
    """Code review."""
    id: int
    pr_number: int
    reviewer: str
    state: ReviewState
    body: str
    submitted_at: datetime
    comments: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class WorkflowRun:
    """GitHub Actions workflow run."""
    id: int
    name: str
    workflow_id: int
    status: WorkflowStatus
    conclusion: Optional[WorkflowConclusion]
    head_branch: str
    head_sha: str
    created_at: datetime
    updated_at: datetime
    run_number: int
    jobs: List[Dict[str, Any]] = field(default_factory=list)
    duration_seconds: Optional[int] = None


@dataclass
class DependabotAlert:
    """Dependabot security alert."""
    number: int
    state: str  # open, fixed, dismissed
    dependency_name: str
    dependency_version: str
    severity: SeverityLevel
    vulnerability_id: str
    vulnerability_summary: str
    created_at: datetime
    fixed_at: Optional[datetime] = None
    dismissed_at: Optional[datetime] = None
    dismissed_reason: Optional[str] = None
    fix_available: bool = False
    patched_version: Optional[str] = None


@dataclass
class SecurityAdvisory:
    """GitHub security advisory."""
    ghsa_id: str
    cve_id: Optional[str]
    summary: str
    description: str
    severity: SeverityLevel
    published_at: datetime
    updated_at: datetime
    vulnerabilities: List[Dict[str, Any]] = field(default_factory=list)
    references: List[str] = field(default_factory=list)


class GitHubAdvancedClient:
    """
    Advanced GitHub client.

    Provides comprehensive GitHub integration including PR analysis,
    workflow management, and security features.
    """

    def __init__(
        self,
        token: str,
        owner: str,
        repo: str,
        api_url: str = "https://api.github.com"
    ):
        self.token = token
        self.owner = owner
        self.repo = repo
        self.api_url = api_url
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
        url = f"{self.api_url}/repos/{self.owner}/{self.repo}/{endpoint}"
        return {"status": "ok"}

    async def _graphql(self, query: str, variables: Optional[Dict] = None) -> Dict[str, Any]:
        """Make GraphQL request."""
        # In real implementation, use aiohttp
        return {"data": {}}


class PullRequestAnalyzer:
    """Analyze pull requests for quality and risk."""

    def __init__(self, client: GitHubAdvancedClient):
        self.client = client
        self.risk_patterns = [
            {"pattern": r"\.env", "risk": "high", "reason": "Environment file changes"},
            {"pattern": r"secret|password|api_key", "risk": "critical", "reason": "Potential secrets"},
            {"pattern": r"migration", "risk": "medium", "reason": "Database migration"},
            {"pattern": r"security|auth", "risk": "high", "reason": "Security-related changes"},
        ]

    async def analyze_pr(self, pr: PullRequest) -> Dict[str, Any]:
        """Comprehensive PR analysis."""
        analysis = {
            "pr_number": pr.number,
            "title": pr.title,
            "size_analysis": self._analyze_size(pr),
            "risk_analysis": await self._analyze_risk(pr),
            "review_readiness": self._check_review_readiness(pr),
            "quality_signals": await self._analyze_quality_signals(pr),
            "recommendations": []
        }

        # Generate recommendations
        if analysis["size_analysis"]["category"] == "xlarge":
            analysis["recommendations"].append("Consider breaking into smaller PRs")
        if not pr.body or len(pr.body) < 50:
            analysis["recommendations"].append("Add more detailed description")
        if not pr.labels:
            analysis["recommendations"].append("Add labels for categorization")

        return analysis

    def _analyze_size(self, pr: PullRequest) -> Dict[str, Any]:
        """Analyze PR size."""
        total_changes = pr.additions + pr.deletions

        if total_changes < 50:
            category = "small"
            risk = "low"
        elif total_changes < 200:
            category = "medium"
            risk = "low"
        elif total_changes < 500:
            category = "large"
            risk = "medium"
        else:
            category = "xlarge"
            risk = "high"

        return {
            "additions": pr.additions,
            "deletions": pr.deletions,
            "total_changes": total_changes,
            "files_changed": pr.changed_files,
            "category": category,
            "risk": risk
        }

    async def _analyze_risk(self, pr: PullRequest) -> Dict[str, Any]:
        """Analyze PR risk factors."""
        risks = []
        overall_risk = "low"

        # Get changed files
        files = await self.client._request("GET", f"pulls/{pr.number}/files")

        for file_data in files.get("files", []):
            filename = file_data.get("filename", "")
            for pattern in self.risk_patterns:
                if re.search(pattern["pattern"], filename, re.IGNORECASE):
                    risks.append({
                        "file": filename,
                        "risk": pattern["risk"],
                        "reason": pattern["reason"]
                    })
                    if pattern["risk"] == "critical":
                        overall_risk = "critical"
                    elif pattern["risk"] == "high" and overall_risk != "critical":
                        overall_risk = "high"
                    elif pattern["risk"] == "medium" and overall_risk == "low":
                        overall_risk = "medium"

        return {
            "overall_risk": overall_risk,
            "risk_factors": risks,
            "requires_security_review": overall_risk in ["high", "critical"]
        }

    def _check_review_readiness(self, pr: PullRequest) -> Dict[str, Any]:
        """Check if PR is ready for review."""
        readiness = {
            "ready": True,
            "issues": []
        }

        if pr.draft:
            readiness["ready"] = False
            readiness["issues"].append("PR is still in draft")

        if not pr.body:
            readiness["issues"].append("Missing description")

        if pr.mergeable is False:
            readiness["ready"] = False
            readiness["issues"].append("Has merge conflicts")

        # Check for failing checks
        failing_checks = [c for c in pr.checks if c.get("conclusion") == "failure"]
        if failing_checks:
            readiness["ready"] = False
            readiness["issues"].append(f"{len(failing_checks)} checks failing")

        return readiness

    async def _analyze_quality_signals(self, pr: PullRequest) -> Dict[str, Any]:
        """Analyze quality signals."""
        return {
            "has_tests": await self._check_for_tests(pr),
            "has_documentation": await self._check_for_docs(pr),
            "follows_conventions": True,  # Would implement convention checking
            "review_coverage": len(pr.reviews) > 0,
            "approval_count": len([r for r in pr.reviews if r.get("state") == "APPROVED"])
        }

    async def _check_for_tests(self, pr: PullRequest) -> bool:
        """Check if PR includes tests."""
        files = await self.client._request("GET", f"pulls/{pr.number}/files")
        for file_data in files.get("files", []):
            filename = file_data.get("filename", "")
            if "test" in filename.lower() or "spec" in filename.lower():
                return True
        return False

    async def _check_for_docs(self, pr: PullRequest) -> bool:
        """Check if PR includes documentation."""
        files = await self.client._request("GET", f"pulls/{pr.number}/files")
        for file_data in files.get("files", []):
            filename = file_data.get("filename", "")
            if filename.endswith(".md") or "doc" in filename.lower():
                return True
        return False


class CodeReviewAutomation:
    """Automated code review capabilities."""

    def __init__(self, client: GitHubAdvancedClient):
        self.client = client
        self.review_rules: List[Dict[str, Any]] = []

    def add_review_rule(
        self,
        name: str,
        pattern: str,
        comment_template: str,
        severity: str = "warning"
    ) -> None:
        """Add automated review rule."""
        self.review_rules.append({
            "name": name,
            "pattern": pattern,
            "comment_template": comment_template,
            "severity": severity
        })

    async def auto_review_pr(self, pr_number: int) -> Dict[str, Any]:
        """Perform automated code review."""
        # Get PR diff
        diff = await self.client._request("GET", f"pulls/{pr_number}", params={"accept": "application/vnd.github.v3.diff"})

        findings = []
        for rule in self.review_rules:
            matches = re.finditer(rule["pattern"], str(diff), re.MULTILINE)
            for match in matches:
                findings.append({
                    "rule": rule["name"],
                    "severity": rule["severity"],
                    "line": match.start(),
                    "comment": rule["comment_template"]
                })

        # Submit review if findings
        if findings:
            review_body = f"Automated review found {len(findings)} issue(s):\n\n"
            for finding in findings:
                review_body += f"- **{finding['rule']}** ({finding['severity']}): {finding['comment']}\n"

            await self.client._request(
                "POST",
                f"pulls/{pr_number}/reviews",
                data={
                    "body": review_body,
                    "event": "COMMENT"
                }
            )

        return {
            "pr_number": pr_number,
            "findings": findings,
            "review_submitted": len(findings) > 0
        }

    async def request_reviewers(
        self,
        pr_number: int,
        reviewers: Optional[List[str]] = None,
        team_reviewers: Optional[List[str]] = None
    ) -> None:
        """Request reviewers for PR."""
        payload = {}
        if reviewers:
            payload["reviewers"] = reviewers
        if team_reviewers:
            payload["team_reviewers"] = team_reviewers

        await self.client._request(
            "POST",
            f"pulls/{pr_number}/requested_reviewers",
            data=payload
        )

    async def merge_pr(
        self,
        pr_number: int,
        merge_method: str = "squash",
        commit_title: Optional[str] = None,
        commit_message: Optional[str] = None,
        delete_branch: bool = True
    ) -> Dict[str, Any]:
        """Merge a pull request."""
        payload = {"merge_method": merge_method}
        if commit_title:
            payload["commit_title"] = commit_title
        if commit_message:
            payload["commit_message"] = commit_message

        result = await self.client._request(
            "PUT",
            f"pulls/{pr_number}/merge",
            data=payload
        )

        if delete_branch and result.get("merged"):
            # Get PR to find head branch
            pr = await self.client._request("GET", f"pulls/{pr_number}")
            head_ref = pr.get("head", {}).get("ref")
            if head_ref:
                await self.client._request("DELETE", f"git/refs/heads/{head_ref}")

        return result


class WorkflowManager:
    """GitHub Actions workflow management."""

    def __init__(self, client: GitHubAdvancedClient):
        self.client = client

    async def list_workflows(self) -> List[Dict[str, Any]]:
        """List all workflows."""
        result = await self.client._request("GET", "actions/workflows")
        return result.get("workflows", [])

    async def get_workflow_runs(
        self,
        workflow_id: Optional[int] = None,
        branch: Optional[str] = None,
        status: Optional[WorkflowStatus] = None,
        per_page: int = 30
    ) -> List[WorkflowRun]:
        """Get workflow runs."""
        params = {"per_page": per_page}
        if branch:
            params["branch"] = branch
        if status:
            params["status"] = status.value

        endpoint = f"actions/workflows/{workflow_id}/runs" if workflow_id else "actions/runs"
        result = await self.client._request("GET", endpoint, params=params)

        runs = []
        for run_data in result.get("workflow_runs", []):
            runs.append(WorkflowRun(
                id=run_data.get("id", 0),
                name=run_data.get("name", ""),
                workflow_id=run_data.get("workflow_id", 0),
                status=WorkflowStatus(run_data.get("status", "pending")),
                conclusion=WorkflowConclusion(run_data["conclusion"]) if run_data.get("conclusion") else None,
                head_branch=run_data.get("head_branch", ""),
                head_sha=run_data.get("head_sha", ""),
                created_at=datetime.fromisoformat(run_data["created_at"].replace("Z", "+00:00")),
                updated_at=datetime.fromisoformat(run_data["updated_at"].replace("Z", "+00:00")),
                run_number=run_data.get("run_number", 0)
            ))

        return runs

    async def trigger_workflow(
        self,
        workflow_id: int,
        ref: str = "main",
        inputs: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """Trigger a workflow dispatch."""
        payload = {"ref": ref}
        if inputs:
            payload["inputs"] = inputs

        return await self.client._request(
            "POST",
            f"actions/workflows/{workflow_id}/dispatches",
            data=payload
        )

    async def cancel_workflow_run(self, run_id: int) -> None:
        """Cancel a workflow run."""
        await self.client._request("POST", f"actions/runs/{run_id}/cancel")

    async def rerun_workflow(
        self,
        run_id: int,
        failed_only: bool = False
    ) -> None:
        """Rerun a workflow."""
        endpoint = f"actions/runs/{run_id}/rerun-failed-jobs" if failed_only else f"actions/runs/{run_id}/rerun"
        await self.client._request("POST", endpoint)

    async def get_workflow_usage(
        self,
        workflow_id: int
    ) -> Dict[str, Any]:
        """Get workflow usage statistics."""
        result = await self.client._request(
            "GET",
            f"actions/workflows/{workflow_id}/timing"
        )
        return {
            "billable": result.get("billable", {}),
            "total_ms": sum(
                runner.get("total_ms", 0)
                for runner in result.get("billable", {}).values()
            )
        }

    async def analyze_workflow_performance(
        self,
        workflow_id: int,
        days: int = 30
    ) -> Dict[str, Any]:
        """Analyze workflow performance over time."""
        runs = await self.get_workflow_runs(workflow_id, per_page=100)

        cutoff = datetime.now() - timedelta(days=days)
        recent_runs = [r for r in runs if r.created_at >= cutoff]

        if not recent_runs:
            return {"error": "No recent runs found"}

        successful = [r for r in recent_runs if r.conclusion == WorkflowConclusion.SUCCESS]
        failed = [r for r in recent_runs if r.conclusion == WorkflowConclusion.FAILURE]

        durations = [r.duration_seconds for r in recent_runs if r.duration_seconds]

        return {
            "period_days": days,
            "total_runs": len(recent_runs),
            "success_rate": len(successful) / len(recent_runs) * 100 if recent_runs else 0,
            "failure_count": len(failed),
            "average_duration_seconds": sum(durations) / len(durations) if durations else 0,
            "p50_duration": sorted(durations)[len(durations) // 2] if durations else 0,
            "p95_duration": sorted(durations)[int(len(durations) * 0.95)] if len(durations) > 1 else 0
        }


class DependabotManager:
    """Manage Dependabot alerts and updates."""

    def __init__(self, client: GitHubAdvancedClient):
        self.client = client

    async def list_alerts(
        self,
        state: str = "open",
        severity: Optional[SeverityLevel] = None
    ) -> List[DependabotAlert]:
        """List Dependabot alerts."""
        params = {"state": state}
        if severity:
            params["severity"] = severity.value

        result = await self.client._request("GET", "dependabot/alerts", params=params)

        alerts = []
        for alert_data in result:
            alerts.append(DependabotAlert(
                number=alert_data.get("number", 0),
                state=alert_data.get("state", "open"),
                dependency_name=alert_data.get("dependency", {}).get("package", {}).get("name", ""),
                dependency_version=alert_data.get("dependency", {}).get("manifest_path", ""),
                severity=SeverityLevel(alert_data.get("security_advisory", {}).get("severity", "low")),
                vulnerability_id=alert_data.get("security_advisory", {}).get("ghsa_id", ""),
                vulnerability_summary=alert_data.get("security_advisory", {}).get("summary", ""),
                created_at=datetime.now(),
                fix_available=alert_data.get("security_vulnerability", {}).get("first_patched_version") is not None,
                patched_version=alert_data.get("security_vulnerability", {}).get("first_patched_version", {}).get("identifier")
            ))

        return alerts

    async def dismiss_alert(
        self,
        alert_number: int,
        reason: str,
        comment: Optional[str] = None
    ) -> None:
        """Dismiss a Dependabot alert."""
        payload = {
            "state": "dismissed",
            "dismissed_reason": reason
        }
        if comment:
            payload["dismissed_comment"] = comment

        await self.client._request(
            "PATCH",
            f"dependabot/alerts/{alert_number}",
            data=payload
        )

    async def get_security_updates(self) -> List[Dict[str, Any]]:
        """Get pending security update PRs."""
        prs = await self.client._request(
            "GET",
            "pulls",
            params={"state": "open"}
        )

        security_prs = []
        for pr in prs:
            if pr.get("user", {}).get("login") == "dependabot[bot]":
                labels = [l["name"] for l in pr.get("labels", [])]
                if "security" in labels or "dependencies" in labels:
                    security_prs.append({
                        "number": pr["number"],
                        "title": pr["title"],
                        "labels": labels,
                        "created_at": pr["created_at"]
                    })

        return security_prs

    async def generate_security_report(self) -> Dict[str, Any]:
        """Generate security report."""
        alerts = await self.list_alerts()

        by_severity = {}
        for sev in SeverityLevel:
            by_severity[sev.value] = len([a for a in alerts if a.severity == sev])

        fixable = [a for a in alerts if a.fix_available]

        return {
            "total_alerts": len(alerts),
            "by_severity": by_severity,
            "fixable_count": len(fixable),
            "fix_rate": len(fixable) / len(alerts) * 100 if alerts else 100,
            "critical_unfixed": [
                {"dependency": a.dependency_name, "vulnerability": a.vulnerability_id}
                for a in alerts
                if a.severity == SeverityLevel.CRITICAL and not a.fix_available
            ],
            "recommendations": self._generate_recommendations(alerts)
        }

    def _generate_recommendations(self, alerts: List[DependabotAlert]) -> List[str]:
        """Generate security recommendations."""
        recommendations = []

        critical = [a for a in alerts if a.severity == SeverityLevel.CRITICAL]
        if critical:
            recommendations.append(f"URGENT: {len(critical)} critical vulnerabilities require immediate attention")

        fixable = [a for a in alerts if a.fix_available]
        if fixable:
            recommendations.append(f"Apply available patches for {len(fixable)} vulnerabilities")

        return recommendations or ["No critical security issues found"]


class SecurityAdvisoryManager:
    """Manage GitHub security advisories."""

    def __init__(self, client: GitHubAdvancedClient):
        self.client = client

    async def list_advisories(
        self,
        state: str = "published"
    ) -> List[SecurityAdvisory]:
        """List repository security advisories."""
        result = await self.client._request(
            "GET",
            "security-advisories",
            params={"state": state}
        )

        advisories = []
        for adv_data in result:
            advisories.append(SecurityAdvisory(
                ghsa_id=adv_data.get("ghsa_id", ""),
                cve_id=adv_data.get("cve_id"),
                summary=adv_data.get("summary", ""),
                description=adv_data.get("description", ""),
                severity=SeverityLevel(adv_data.get("severity", "low")),
                published_at=datetime.now(),
                updated_at=datetime.now(),
                vulnerabilities=adv_data.get("vulnerabilities", [])
            ))

        return advisories

    async def create_advisory(
        self,
        summary: str,
        description: str,
        severity: SeverityLevel,
        vulnerabilities: List[Dict[str, Any]],
        cve_id: Optional[str] = None
    ) -> SecurityAdvisory:
        """Create a security advisory."""
        payload = {
            "summary": summary,
            "description": description,
            "severity": severity.value,
            "vulnerabilities": vulnerabilities
        }
        if cve_id:
            payload["cve_id"] = cve_id

        result = await self.client._request(
            "POST",
            "security-advisories",
            data=payload
        )

        return SecurityAdvisory(
            ghsa_id=result.get("ghsa_id", ""),
            cve_id=cve_id,
            summary=summary,
            description=description,
            severity=severity,
            published_at=datetime.now(),
            updated_at=datetime.now(),
            vulnerabilities=vulnerabilities
        )

    async def request_cve(self, ghsa_id: str) -> Dict[str, Any]:
        """Request CVE for advisory."""
        return await self.client._request(
            "POST",
            f"security-advisories/{ghsa_id}/cve"
        )

    async def publish_advisory(self, ghsa_id: str) -> None:
        """Publish a security advisory."""
        await self.client._request(
            "PATCH",
            f"security-advisories/{ghsa_id}",
            data={"state": "published"}
        )
