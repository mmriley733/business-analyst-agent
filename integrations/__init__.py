"""
Third-Party Integrations

Jira, GitHub Advanced, Datadog, and NATS Advanced Patterns.
"""

from .jira import (
    JiraClient,
    JiraIssue,
    JiraProject,
    JiraSprint,
    JiraBoard,
    IssueType,
    IssuePriority,
    IssueStatus,
)

from .github_advanced import (
    GitHubAdvancedClient,
    PullRequestAnalyzer,
    CodeReviewAutomation,
    WorkflowManager,
    DependabotManager,
    SecurityAdvisoryManager,
)

from .datadog import (
    DatadogClient,
    DatadogMetric,
    DatadogMonitor,
    DatadogDashboard,
    DatadogAPM,
    DatadogLogs,
)

from .nats_advanced import (
    NATSAdvancedClient,
    RequestReplyHandler,
    DeadLetterQueue,
    MessageDeduplicator,
    StreamMirror,
    NATSKeyValue,
    NATSObjectStore,
)

__all__ = [
    # Jira
    "JiraClient",
    "JiraIssue",
    "JiraProject",
    "JiraSprint",
    "JiraBoard",
    "IssueType",
    "IssuePriority",
    "IssueStatus",
    # GitHub Advanced
    "GitHubAdvancedClient",
    "PullRequestAnalyzer",
    "CodeReviewAutomation",
    "WorkflowManager",
    "DependabotManager",
    "SecurityAdvisoryManager",
    # Datadog
    "DatadogClient",
    "DatadogMetric",
    "DatadogMonitor",
    "DatadogDashboard",
    "DatadogAPM",
    "DatadogLogs",
    # NATS Advanced
    "NATSAdvancedClient",
    "RequestReplyHandler",
    "DeadLetterQueue",
    "MessageDeduplicator",
    "StreamMirror",
    "NATSKeyValue",
    "NATSObjectStore",
]
