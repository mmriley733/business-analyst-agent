"""
Development Metrics Dashboard
Owner: Iris (Data Analyst Agent)

Real-time developer productivity metrics with DORA metrics,
code quality trends, and team insights.
"""

import json
import statistics
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple


class MetricType(Enum):
    """Types of development metrics."""
    DORA = "dora"
    CODE_QUALITY = "code_quality"
    PRODUCTIVITY = "productivity"
    COLLABORATION = "collaboration"
    VELOCITY = "velocity"


class TimeRange(Enum):
    """Time ranges for metric aggregation."""
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
    QUARTER = "quarter"


@dataclass
class Deployment:
    """A deployment event."""
    id: str
    timestamp: datetime
    environment: str  # production, staging, development
    success: bool
    duration_seconds: float
    commit_sha: str
    deployed_by: str
    rollback: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "environment": self.environment,
            "success": self.success,
            "duration_seconds": self.duration_seconds,
        }


@dataclass
class Incident:
    """A production incident."""
    id: str
    started_at: datetime
    resolved_at: Optional[datetime]
    severity: str  # critical, high, medium, low
    description: str
    caused_by_change: bool = False

    @property
    def time_to_restore(self) -> Optional[float]:
        """Time to restore in hours."""
        if self.resolved_at:
            delta = self.resolved_at - self.started_at
            return delta.total_seconds() / 3600
        return None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "started_at": self.started_at.isoformat(),
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "severity": self.severity,
            "ttr_hours": self.time_to_restore,
        }


@dataclass
class PullRequest:
    """A pull request."""
    id: str
    title: str
    author: str
    created_at: datetime
    merged_at: Optional[datetime]
    first_commit_at: datetime
    additions: int
    deletions: int
    files_changed: int
    review_count: int
    comments_count: int

    @property
    def lead_time_hours(self) -> Optional[float]:
        """Lead time from first commit to merge."""
        if self.merged_at:
            delta = self.merged_at - self.first_commit_at
            return delta.total_seconds() / 3600
        return None

    @property
    def cycle_time_hours(self) -> Optional[float]:
        """Cycle time from PR creation to merge."""
        if self.merged_at:
            delta = self.merged_at - self.created_at
            return delta.total_seconds() / 3600
        return None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "author": self.author,
            "lead_time_hours": self.lead_time_hours,
            "cycle_time_hours": self.cycle_time_hours,
            "changes": self.additions + self.deletions,
        }


@dataclass
class CodeQualityMetric:
    """Code quality measurement."""
    timestamp: datetime
    coverage_percentage: float
    complexity_average: float
    duplication_percentage: float
    tech_debt_hours: float
    critical_issues: int
    total_issues: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
            "coverage": f"{self.coverage_percentage:.1f}%",
            "complexity": f"{self.complexity_average:.1f}",
            "duplication": f"{self.duplication_percentage:.1f}%",
            "tech_debt_hours": self.tech_debt_hours,
            "critical_issues": self.critical_issues,
        }


@dataclass
class DORAMetrics:
    """DORA (DevOps Research and Assessment) metrics."""
    deployment_frequency: float  # deployments per day
    lead_time_hours: float       # hours from commit to production
    change_failure_rate: float   # percentage of deployments causing incidents
    mttr_hours: float            # mean time to restore
    time_range: TimeRange = TimeRange.WEEK

    @property
    def performance_level(self) -> str:
        """Determine DORA performance level."""
        # Based on DORA research benchmarks
        if (self.deployment_frequency >= 1 and
            self.lead_time_hours < 24 and
            self.change_failure_rate < 0.15 and
            self.mttr_hours < 1):
            return "Elite"
        elif (self.deployment_frequency >= 0.14 and  # weekly
              self.lead_time_hours < 168 and         # 1 week
              self.change_failure_rate < 0.30 and
              self.mttr_hours < 24):
            return "High"
        elif (self.deployment_frequency >= 0.033 and  # monthly
              self.lead_time_hours < 720 and          # 1 month
              self.change_failure_rate < 0.45 and
              self.mttr_hours < 168):                 # 1 week
            return "Medium"
        else:
            return "Low"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "deployment_frequency": f"{self.deployment_frequency:.2f}/day",
            "lead_time_hours": f"{self.lead_time_hours:.1f}h",
            "change_failure_rate": f"{self.change_failure_rate:.1%}",
            "mttr_hours": f"{self.mttr_hours:.1f}h",
            "performance_level": self.performance_level,
            "time_range": self.time_range.value,
        }


@dataclass
class DeveloperInsights:
    """Individual developer insights (privacy-preserving)."""
    developer_id: str
    time_range: TimeRange
    prs_merged: int
    commits: int
    lines_added: int
    lines_removed: int
    code_reviews: int
    avg_pr_cycle_time_hours: float
    focus_areas: List[str]
    improvement_suggestions: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "developer_id": self.developer_id[:8] + "...",  # Anonymized
            "prs_merged": self.prs_merged,
            "commits": self.commits,
            "code_reviews": self.code_reviews,
            "avg_cycle_time": f"{self.avg_pr_cycle_time_hours:.1f}h",
            "focus_areas": self.focus_areas,
        }


@dataclass
class TeamVelocity:
    """Team velocity metrics."""
    time_range: TimeRange
    story_points_completed: int
    stories_completed: int
    bugs_fixed: int
    tech_debt_resolved: int
    avg_velocity: float
    velocity_trend: str  # up, down, stable

    def to_dict(self) -> Dict[str, Any]:
        return {
            "time_range": self.time_range.value,
            "story_points": self.story_points_completed,
            "stories": self.stories_completed,
            "bugs_fixed": self.bugs_fixed,
            "avg_velocity": f"{self.avg_velocity:.1f} pts/sprint",
            "trend": self.velocity_trend,
        }


@dataclass
class BottleneckAnalysis:
    """Analysis of development bottlenecks."""
    area: str
    severity: str  # high, medium, low
    description: str
    impact: str
    suggestion: str
    metrics: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "area": self.area,
            "severity": self.severity,
            "description": self.description,
            "impact": self.impact,
            "suggestion": self.suggestion,
        }


class MetricsCollector:
    """
    Collects development metrics from various sources.
    """

    def __init__(self, storage_path: str = "./dev_metrics"):
        self._storage_path = Path(storage_path)
        self._storage_path.mkdir(parents=True, exist_ok=True)

        self._deployments: List[Deployment] = []
        self._incidents: List[Incident] = []
        self._pull_requests: List[PullRequest] = []
        self._quality_metrics: List[CodeQualityMetric] = []

    def record_deployment(self, deployment: Deployment):
        """Record a deployment event."""
        self._deployments.append(deployment)

    def record_incident(self, incident: Incident):
        """Record an incident."""
        self._incidents.append(incident)

    def record_pull_request(self, pr: PullRequest):
        """Record a pull request."""
        self._pull_requests.append(pr)

    def record_quality_metric(self, metric: CodeQualityMetric):
        """Record a code quality metric."""
        self._quality_metrics.append(metric)

    def get_deployments(
        self,
        time_range: TimeRange,
        environment: Optional[str] = None,
    ) -> List[Deployment]:
        """Get deployments within time range."""
        cutoff = self._get_cutoff_date(time_range)

        deployments = [
            d for d in self._deployments
            if d.timestamp >= cutoff
        ]

        if environment:
            deployments = [d for d in deployments if d.environment == environment]

        return deployments

    def get_incidents(self, time_range: TimeRange) -> List[Incident]:
        """Get incidents within time range."""
        cutoff = self._get_cutoff_date(time_range)
        return [i for i in self._incidents if i.started_at >= cutoff]

    def get_pull_requests(self, time_range: TimeRange) -> List[PullRequest]:
        """Get merged PRs within time range."""
        cutoff = self._get_cutoff_date(time_range)
        return [
            pr for pr in self._pull_requests
            if pr.merged_at and pr.merged_at >= cutoff
        ]

    def _get_cutoff_date(self, time_range: TimeRange) -> datetime:
        """Get cutoff date for time range."""
        now = datetime.now()
        deltas = {
            TimeRange.DAY: timedelta(days=1),
            TimeRange.WEEK: timedelta(weeks=1),
            TimeRange.MONTH: timedelta(days=30),
            TimeRange.QUARTER: timedelta(days=90),
        }
        return now - deltas[time_range]


class DORACalculator:
    """
    Calculates DORA metrics.
    """

    def __init__(self, collector: MetricsCollector):
        self._collector = collector

    def calculate(self, time_range: TimeRange = TimeRange.WEEK) -> DORAMetrics:
        """Calculate DORA metrics."""
        deployments = self._collector.get_deployments(time_range, "production")
        incidents = self._collector.get_incidents(time_range)
        prs = self._collector.get_pull_requests(time_range)

        # Deployment Frequency
        days = self._get_days_in_range(time_range)
        deployment_frequency = len(deployments) / days if days > 0 else 0

        # Lead Time for Changes
        lead_times = [pr.lead_time_hours for pr in prs if pr.lead_time_hours]
        lead_time = statistics.mean(lead_times) if lead_times else 0

        # Change Failure Rate
        successful_deployments = [d for d in deployments if d.success]
        failed_changes = len([i for i in incidents if i.caused_by_change])
        change_failure_rate = (
            failed_changes / len(successful_deployments)
            if successful_deployments else 0
        )

        # Mean Time to Restore
        restore_times = [i.time_to_restore for i in incidents if i.time_to_restore]
        mttr = statistics.mean(restore_times) if restore_times else 0

        return DORAMetrics(
            deployment_frequency=deployment_frequency,
            lead_time_hours=lead_time,
            change_failure_rate=change_failure_rate,
            mttr_hours=mttr,
            time_range=time_range,
        )

    def _get_days_in_range(self, time_range: TimeRange) -> int:
        """Get number of days in time range."""
        return {
            TimeRange.DAY: 1,
            TimeRange.WEEK: 7,
            TimeRange.MONTH: 30,
            TimeRange.QUARTER: 90,
        }[time_range]


class VelocityTracker:
    """
    Tracks team velocity.
    """

    def __init__(self):
        self._sprints: List[Dict[str, Any]] = []

    def record_sprint(
        self,
        sprint_name: str,
        story_points: int,
        stories: int,
        bugs: int,
        tech_debt: int,
    ):
        """Record sprint completion data."""
        self._sprints.append({
            "name": sprint_name,
            "completed_at": datetime.now(),
            "story_points": story_points,
            "stories": stories,
            "bugs": bugs,
            "tech_debt": tech_debt,
        })

    def get_velocity(self, time_range: TimeRange = TimeRange.MONTH) -> TeamVelocity:
        """Calculate team velocity."""
        # Get recent sprints
        recent = self._sprints[-6:] if len(self._sprints) >= 6 else self._sprints

        if not recent:
            return TeamVelocity(
                time_range=time_range,
                story_points_completed=0,
                stories_completed=0,
                bugs_fixed=0,
                tech_debt_resolved=0,
                avg_velocity=0,
                velocity_trend="stable",
            )

        total_points = sum(s["story_points"] for s in recent)
        total_stories = sum(s["stories"] for s in recent)
        total_bugs = sum(s["bugs"] for s in recent)
        total_debt = sum(s["tech_debt"] for s in recent)

        avg_velocity = total_points / len(recent)

        # Calculate trend
        if len(recent) >= 3:
            first_half = statistics.mean([s["story_points"] for s in recent[:len(recent)//2]])
            second_half = statistics.mean([s["story_points"] for s in recent[len(recent)//2:]])

            if second_half > first_half * 1.1:
                trend = "up"
            elif second_half < first_half * 0.9:
                trend = "down"
            else:
                trend = "stable"
        else:
            trend = "stable"

        return TeamVelocity(
            time_range=time_range,
            story_points_completed=total_points,
            stories_completed=total_stories,
            bugs_fixed=total_bugs,
            tech_debt_resolved=total_debt,
            avg_velocity=avg_velocity,
            velocity_trend=trend,
        )


class BottleneckDetector:
    """
    Detects development bottlenecks.
    """

    def __init__(self, collector: MetricsCollector):
        self._collector = collector

    def detect(self, time_range: TimeRange = TimeRange.WEEK) -> List[BottleneckAnalysis]:
        """Detect bottlenecks in the development process."""
        bottlenecks = []

        prs = self._collector.get_pull_requests(time_range)
        deployments = self._collector.get_deployments(time_range)

        # Check for slow code reviews
        review_times = [
            pr.cycle_time_hours for pr in prs
            if pr.cycle_time_hours and pr.cycle_time_hours > 24
        ]
        if len(review_times) > len(prs) * 0.3:  # 30% of PRs taking > 24h
            bottlenecks.append(BottleneckAnalysis(
                area="Code Review",
                severity="high" if len(review_times) > len(prs) * 0.5 else "medium",
                description=f"{len(review_times)} PRs took more than 24 hours to merge",
                impact="Slows delivery velocity and developer feedback loop",
                suggestion="Consider adding more reviewers or implementing async reviews",
                metrics={"slow_prs": len(review_times), "total_prs": len(prs)},
            ))

        # Check for deployment issues
        failed_deployments = [d for d in deployments if not d.success]
        if len(failed_deployments) > len(deployments) * 0.2:
            bottlenecks.append(BottleneckAnalysis(
                area="Deployment Pipeline",
                severity="high",
                description=f"{len(failed_deployments)} deployments failed",
                impact="Increases lead time and reduces team confidence",
                suggestion="Review deployment process and add pre-deployment checks",
                metrics={"failed": len(failed_deployments), "total": len(deployments)},
            ))

        # Check for large PRs
        large_prs = [
            pr for pr in prs
            if pr.additions + pr.deletions > 500
        ]
        if len(large_prs) > len(prs) * 0.2:
            bottlenecks.append(BottleneckAnalysis(
                area="PR Size",
                severity="medium",
                description=f"{len(large_prs)} PRs had more than 500 line changes",
                impact="Large PRs are harder to review and more likely to have issues",
                suggestion="Encourage smaller, more focused PRs",
                metrics={"large_prs": len(large_prs), "total_prs": len(prs)},
            ))

        return bottlenecks


class ReportGenerator:
    """
    Generates development metrics reports.
    """

    def __init__(self):
        pass

    def generate_weekly_report(
        self,
        dora: DORAMetrics,
        velocity: TeamVelocity,
        quality: Optional[CodeQualityMetric],
        bottlenecks: List[BottleneckAnalysis],
    ) -> str:
        """Generate weekly metrics report."""
        report = f"""# Development Metrics Report
*Week ending {datetime.now().strftime('%Y-%m-%d')}*

## DORA Metrics

| Metric | Value | Target |
|--------|-------|--------|
| Deployment Frequency | {dora.deployment_frequency:.2f}/day | ≥1/day |
| Lead Time | {dora.lead_time_hours:.1f} hours | <24h |
| Change Failure Rate | {dora.change_failure_rate:.1%} | <15% |
| MTTR | {dora.mttr_hours:.1f} hours | <1h |

**Performance Level: {dora.performance_level}**

## Team Velocity

- Story Points: {velocity.story_points_completed}
- Stories Completed: {velocity.stories_completed}
- Bugs Fixed: {velocity.bugs_fixed}
- Tech Debt Resolved: {velocity.tech_debt_resolved}
- Trend: {velocity.velocity_trend}

"""

        if quality:
            report += f"""## Code Quality

- Test Coverage: {quality.coverage_percentage:.1f}%
- Avg Complexity: {quality.complexity_average:.1f}
- Duplication: {quality.duplication_percentage:.1f}%
- Tech Debt: {quality.tech_debt_hours:.0f} hours
- Critical Issues: {quality.critical_issues}

"""

        if bottlenecks:
            report += "## Bottlenecks Identified\n\n"
            for b in bottlenecks:
                report += f"### {b.area} ({b.severity})\n"
                report += f"{b.description}\n\n"
                report += f"**Impact:** {b.impact}\n\n"
                report += f"**Suggestion:** {b.suggestion}\n\n"

        return report

    def generate_json_report(
        self,
        dora: DORAMetrics,
        velocity: TeamVelocity,
        quality: Optional[CodeQualityMetric],
        bottlenecks: List[BottleneckAnalysis],
    ) -> Dict[str, Any]:
        """Generate JSON report."""
        return {
            "generated_at": datetime.now().isoformat(),
            "dora_metrics": dora.to_dict(),
            "velocity": velocity.to_dict(),
            "code_quality": quality.to_dict() if quality else None,
            "bottlenecks": [b.to_dict() for b in bottlenecks],
        }


class MetricAlert:
    """
    Alert for metric thresholds.
    """

    def __init__(
        self,
        metric_name: str,
        threshold: float,
        condition: str,  # above, below
        severity: str,
        message: str,
    ):
        self.metric_name = metric_name
        self.threshold = threshold
        self.condition = condition
        self.severity = severity
        self.message = message

    def check(self, value: float) -> bool:
        """Check if alert should trigger."""
        if self.condition == "above":
            return value > self.threshold
        else:
            return value < self.threshold

    def to_dict(self) -> Dict[str, Any]:
        return {
            "metric": self.metric_name,
            "threshold": self.threshold,
            "condition": self.condition,
            "severity": self.severity,
            "message": self.message,
        }


class DevMetricsDashboard:
    """
    Main development metrics dashboard.
    """

    def __init__(self, storage_path: str = "./dev_metrics"):
        self._collector = MetricsCollector(storage_path)
        self._dora_calc = DORACalculator(self._collector)
        self._velocity_tracker = VelocityTracker()
        self._bottleneck_detector = BottleneckDetector(self._collector)
        self._report_generator = ReportGenerator()

        self._alerts: List[MetricAlert] = self._create_default_alerts()
        self._initialize_sample_data()

    def _create_default_alerts(self) -> List[MetricAlert]:
        """Create default metric alerts."""
        return [
            MetricAlert(
                "deployment_frequency",
                0.5,
                "below",
                "warning",
                "Deployment frequency is below target",
            ),
            MetricAlert(
                "change_failure_rate",
                0.25,
                "above",
                "critical",
                "Change failure rate is too high",
            ),
            MetricAlert(
                "mttr_hours",
                4,
                "above",
                "warning",
                "Mean time to restore is above 4 hours",
            ),
            MetricAlert(
                "lead_time_hours",
                48,
                "above",
                "warning",
                "Lead time exceeds 48 hours",
            ),
        ]

    def _initialize_sample_data(self):
        """Initialize with sample data for demonstration."""
        # Sample deployments
        for i in range(10):
            self._collector.record_deployment(Deployment(
                id=f"deploy-{i}",
                timestamp=datetime.now() - timedelta(days=i),
                environment="production",
                success=i != 3,  # One failed
                duration_seconds=120 + i * 10,
                commit_sha=f"abc{i}123",
                deployed_by="dev-user",
            ))

        # Sample incidents
        self._collector.record_incident(Incident(
            id="inc-1",
            started_at=datetime.now() - timedelta(days=3, hours=2),
            resolved_at=datetime.now() - timedelta(days=3),
            severity="high",
            description="Database connection pool exhausted",
            caused_by_change=True,
        ))

        # Sample PRs
        for i in range(15):
            self._collector.record_pull_request(PullRequest(
                id=f"pr-{i}",
                title=f"Feature {i}",
                author=f"dev-{i % 3}",
                created_at=datetime.now() - timedelta(days=i+1, hours=4),
                merged_at=datetime.now() - timedelta(days=i, hours=2),
                first_commit_at=datetime.now() - timedelta(days=i+2),
                additions=50 + i * 20,
                deletions=10 + i * 5,
                files_changed=3 + i,
                review_count=2,
                comments_count=i,
            ))

        # Sample velocity data
        self._velocity_tracker.record_sprint("Sprint 1", 32, 8, 3, 2)
        self._velocity_tracker.record_sprint("Sprint 2", 28, 7, 4, 1)
        self._velocity_tracker.record_sprint("Sprint 3", 35, 9, 2, 3)

    def get_dora_metrics(self, time_range: TimeRange = TimeRange.WEEK) -> DORAMetrics:
        """Get DORA metrics."""
        return self._dora_calc.calculate(time_range)

    def get_velocity(self, time_range: TimeRange = TimeRange.MONTH) -> TeamVelocity:
        """Get team velocity."""
        return self._velocity_tracker.get_velocity(time_range)

    def detect_bottlenecks(
        self,
        time_range: TimeRange = TimeRange.WEEK,
    ) -> List[BottleneckAnalysis]:
        """Detect development bottlenecks."""
        return self._bottleneck_detector.detect(time_range)

    def check_alerts(self) -> List[Dict[str, Any]]:
        """Check all metric alerts."""
        triggered = []
        dora = self.get_dora_metrics()

        metric_values = {
            "deployment_frequency": dora.deployment_frequency,
            "lead_time_hours": dora.lead_time_hours,
            "change_failure_rate": dora.change_failure_rate,
            "mttr_hours": dora.mttr_hours,
        }

        for alert in self._alerts:
            if alert.metric_name in metric_values:
                value = metric_values[alert.metric_name]
                if alert.check(value):
                    triggered.append({
                        **alert.to_dict(),
                        "current_value": value,
                        "triggered_at": datetime.now().isoformat(),
                    })

        return triggered

    def generate_report(
        self,
        time_range: TimeRange = TimeRange.WEEK,
        format: str = "markdown",
    ) -> str:
        """Generate metrics report."""
        dora = self.get_dora_metrics(time_range)
        velocity = self.get_velocity(time_range)
        bottlenecks = self.detect_bottlenecks(time_range)

        # Get latest quality metric
        quality = None
        if self._collector._quality_metrics:
            quality = self._collector._quality_metrics[-1]

        if format == "json":
            return json.dumps(
                self._report_generator.generate_json_report(
                    dora, velocity, quality, bottlenecks
                ),
                indent=2,
            )
        else:
            return self._report_generator.generate_weekly_report(
                dora, velocity, quality, bottlenecks
            )

    def record_deployment(self, deployment: Deployment):
        """Record a deployment."""
        self._collector.record_deployment(deployment)

    def record_incident(self, incident: Incident):
        """Record an incident."""
        self._collector.record_incident(incident)

    def record_pull_request(self, pr: PullRequest):
        """Record a pull request."""
        self._collector.record_pull_request(pr)

    def record_sprint(
        self,
        sprint_name: str,
        story_points: int,
        stories: int,
        bugs: int,
        tech_debt: int,
    ):
        """Record sprint completion."""
        self._velocity_tracker.record_sprint(
            sprint_name, story_points, stories, bugs, tech_debt
        )

    def record_quality_metric(self, metric: CodeQualityMetric):
        """Record a code quality metric."""
        self._collector.record_quality_metric(metric)

    def get_dashboard_data(self) -> Dict[str, Any]:
        """Get all dashboard data."""
        dora = self.get_dora_metrics()
        velocity = self.get_velocity()
        bottlenecks = self.detect_bottlenecks()
        alerts = self.check_alerts()

        return {
            "generated_at": datetime.now().isoformat(),
            "dora_metrics": dora.to_dict(),
            "velocity": velocity.to_dict(),
            "bottlenecks": [b.to_dict() for b in bottlenecks],
            "alerts": alerts,
            "summary": {
                "dora_level": dora.performance_level,
                "velocity_trend": velocity.velocity_trend,
                "bottleneck_count": len(bottlenecks),
                "active_alerts": len(alerts),
            },
        }

    def add_alert(self, alert: MetricAlert):
        """Add a custom alert."""
        self._alerts.append(alert)

    def get_trend_data(
        self,
        metric: str,
        time_range: TimeRange = TimeRange.MONTH,
    ) -> List[Dict[str, Any]]:
        """Get trend data for a metric."""
        # Would return historical data points for charting
        # Simplified for demonstration
        return [
            {"date": (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d"), "value": 0}
            for i in range(30)
        ]


# Global dashboard instance
dev_metrics_dashboard = DevMetricsDashboard()
