#!/usr/bin/env python3
"""
Message Protocols - Standard Communication Protocols for AI Agent Suite

Defines the standard message formats, workflows, and protocols for inter-agent
communication via Mercury (NATS).

This ensures all agents speak the same language and follow consistent patterns.
"""

from dataclasses import dataclass, field, asdict
from typing import Dict, Any, List, Optional
from enum import Enum
from datetime import datetime
import json


# =============================================================================
# MESSAGE SCHEMAS
# =============================================================================

@dataclass
class WorkRequestPayload:
    """Standard payload for work requests."""
    task: str
    priority: str = "normal"  # low, normal, high, urgent
    deadline: Optional[str] = None
    context: Dict[str, Any] = field(default_factory=dict)
    files: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2)

    @classmethod
    def from_json(cls, data: str) -> "WorkRequestPayload":
        return cls(**json.loads(data))


@dataclass
class WorkResponsePayload:
    """Standard payload for work responses."""
    status: str  # completed, failed, blocked, in_progress
    result: Dict[str, Any] = field(default_factory=dict)
    artifacts: List[str] = field(default_factory=list)
    notes: str = ""
    next_steps: List[str] = field(default_factory=list)

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2)


@dataclass
class SecurityFindingPayload:
    """Standard payload for security findings."""
    severity: str  # CRITICAL, HIGH, MEDIUM, LOW, INFO
    finding_type: str
    title: str
    description: str
    file: Optional[str] = None
    line: Optional[int] = None
    remediation: str = ""
    cwe_id: Optional[str] = None
    owasp_category: Optional[str] = None

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2)


@dataclass
class InfrastructureRequestPayload:
    """Standard payload for infrastructure requests."""
    template_type: str  # vpc, eks, ecs-fargate, lambda, etc.
    environment: str  # dev, staging, prod
    parameters: Dict[str, Any] = field(default_factory=dict)
    estimate_cost: bool = True
    generate_cdk: bool = False

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2)


@dataclass
class CostEstimatePayload:
    """Standard payload for cost estimates."""
    template_name: str
    monthly_cost: float
    yearly_cost: float
    breakdown: Dict[str, float] = field(default_factory=dict)
    assumptions: List[str] = field(default_factory=list)

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2)


@dataclass
class AnalysisResultPayload:
    """Standard payload for business analysis results."""
    feature_name: str
    frameworks_applied: List[str] = field(default_factory=list)
    scores: Dict[str, Any] = field(default_factory=dict)
    recommendation: str = ""
    risks: List[str] = field(default_factory=list)
    opportunities: List[str] = field(default_factory=list)

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2)


@dataclass
class GitOperationPayload:
    """Standard payload for git operations."""
    operation: str  # commit, branch, pr, release, tag
    details: Dict[str, Any] = field(default_factory=dict)
    files: List[str] = field(default_factory=list)
    message: str = ""

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2)


# =============================================================================
# WORKFLOW DEFINITIONS
# =============================================================================

class Workflow(Enum):
    """Standard cross-agent workflows."""

    # Feature Development Workflow
    FEATURE_ANALYSIS = "feature_analysis"
    # Betty -> Max: Analyze feature
    # Max -> Betty: Analysis results
    # Betty -> Sage: Security review
    # Sage -> Betty: Security findings

    # Security Audit Workflow
    SECURITY_AUDIT = "security_audit"
    # Betty -> Vera + Sage: Request audit
    # Vera -> Betty: MCP security findings
    # Sage -> Betty: Python security findings
    # Betty -> Gideon: Create security fix branch

    # Infrastructure Deployment Workflow
    INFRA_DEPLOYMENT = "infra_deployment"
    # Betty -> Stratos: Generate template
    # Stratos -> Vera: Security review
    # Vera -> Stratos: Security approval/findings
    # Stratos -> Betty: Cost estimate + template ready
    # Betty -> Gideon: Commit template

    # Release Workflow
    RELEASE = "release"
    # Betty -> Gideon: Prepare release
    # Gideon -> Betty: Changelog generated
    # Betty -> Vera + Sage: Final security check
    # Vera + Sage -> Betty: Security clearance
    # Gideon -> All: Release notification


@dataclass
class WorkflowStep:
    """A step in a workflow."""
    step_id: str
    from_agent: str
    to_agent: str
    message_type: str
    payload_type: str
    description: str
    timeout_minutes: int = 30


# Standard Workflow Definitions
WORKFLOW_STEPS = {
    Workflow.FEATURE_ANALYSIS: [
        WorkflowStep("FA-1", "betty", "max", "WORK_REQUEST", "WorkRequestPayload",
                     "Betty requests feature analysis from Max"),
        WorkflowStep("FA-2", "max", "betty", "WORK_RESPONSE", "AnalysisResultPayload",
                     "Max returns analysis results to Betty"),
        WorkflowStep("FA-3", "betty", "sage", "WORK_REQUEST", "WorkRequestPayload",
                     "Betty requests security review from Sage"),
        WorkflowStep("FA-4", "sage", "betty", "WORK_RESPONSE", "SecurityFindingPayload",
                     "Sage returns security findings to Betty"),
    ],

    Workflow.SECURITY_AUDIT: [
        WorkflowStep("SA-1", "betty", "vera", "WORK_REQUEST", "WorkRequestPayload",
                     "Betty requests MCP security audit from Vera"),
        WorkflowStep("SA-2", "betty", "sage", "WORK_REQUEST", "WorkRequestPayload",
                     "Betty requests Python security audit from Sage"),
        WorkflowStep("SA-3", "vera", "betty", "WORK_RESPONSE", "SecurityFindingPayload",
                     "Vera returns MCP security findings"),
        WorkflowStep("SA-4", "sage", "betty", "WORK_RESPONSE", "SecurityFindingPayload",
                     "Sage returns Python security findings"),
        WorkflowStep("SA-5", "betty", "gideon", "WORK_REQUEST", "GitOperationPayload",
                     "Betty requests security fix branch from Gideon"),
    ],

    Workflow.INFRA_DEPLOYMENT: [
        WorkflowStep("ID-1", "betty", "stratos", "WORK_REQUEST", "InfrastructureRequestPayload",
                     "Betty requests infrastructure template from Stratos"),
        WorkflowStep("ID-2", "stratos", "vera", "WORK_REQUEST", "WorkRequestPayload",
                     "Stratos requests security review from Vera"),
        WorkflowStep("ID-3", "vera", "stratos", "WORK_RESPONSE", "SecurityFindingPayload",
                     "Vera returns infrastructure security review"),
        WorkflowStep("ID-4", "stratos", "betty", "WORK_RESPONSE", "CostEstimatePayload",
                     "Stratos returns cost estimate and template"),
        WorkflowStep("ID-5", "betty", "gideon", "WORK_REQUEST", "GitOperationPayload",
                     "Betty requests template commit from Gideon"),
    ],

    Workflow.RELEASE: [
        WorkflowStep("RL-1", "betty", "gideon", "WORK_REQUEST", "GitOperationPayload",
                     "Betty requests release preparation from Gideon"),
        WorkflowStep("RL-2", "gideon", "betty", "WORK_RESPONSE", "GitOperationPayload",
                     "Gideon returns changelog and release notes"),
        WorkflowStep("RL-3", "betty", "vera", "WORK_REQUEST", "WorkRequestPayload",
                     "Betty requests final security check from Vera"),
        WorkflowStep("RL-4", "betty", "sage", "WORK_REQUEST", "WorkRequestPayload",
                     "Betty requests final security check from Sage"),
        WorkflowStep("RL-5", "vera", "betty", "WORK_RESPONSE", "WorkResponsePayload",
                     "Vera returns security clearance"),
        WorkflowStep("RL-6", "sage", "betty", "WORK_RESPONSE", "WorkResponsePayload",
                     "Sage returns security clearance"),
        WorkflowStep("RL-7", "gideon", "all", "STATUS_UPDATE", "GitOperationPayload",
                     "Gideon broadcasts release notification"),
    ],
}


# =============================================================================
# MESSAGE ROUTING
# =============================================================================

# Agent capabilities - what each agent can handle
AGENT_CAPABILITIES = {
    "betty": {
        "can_send": ["WORK_REQUEST", "STATUS_UPDATE", "COORDINATION"],
        "can_receive": ["WORK_RESPONSE", "STATUS_UPDATE", "BLOCKER", "HEARTBEAT"],
        "specialties": ["coordination", "planning", "tracking", "dispatch"]
    },
    "max": {
        "can_send": ["WORK_RESPONSE", "STATUS_UPDATE", "WORK_REQUEST"],
        "can_receive": ["WORK_REQUEST"],
        "specialties": ["business_analysis", "frameworks", "market_sizing", "competitive_analysis"]
    },
    "gideon": {
        "can_send": ["WORK_RESPONSE", "STATUS_UPDATE"],
        "can_receive": ["WORK_REQUEST"],
        "specialties": ["git", "commits", "branches", "releases", "changelogs", "versioning"]
    },
    "vera": {
        "can_send": ["WORK_RESPONSE", "BLOCKER", "STATUS_UPDATE"],
        "can_receive": ["WORK_REQUEST"],
        "specialties": ["mcp_security", "maestro", "compliance", "posture_scoring", "remediation"]
    },
    "sage": {
        "can_send": ["WORK_RESPONSE", "BLOCKER", "STATUS_UPDATE"],
        "can_receive": ["WORK_REQUEST"],
        "specialties": ["python_security", "vulnerability_scanning", "owasp", "framework_patterns"]
    },
    "stratos": {
        "can_send": ["WORK_RESPONSE", "STATUS_UPDATE", "WORK_REQUEST"],
        "can_receive": ["WORK_REQUEST"],
        "specialties": ["cloudformation", "infrastructure", "cost_estimation", "cdk", "stacksets"]
    },
    "mercury": {
        "can_send": ["STATUS_UPDATE", "HEARTBEAT", "COORDINATION"],
        "can_receive": ["*"],
        "specialties": ["routing", "replay", "monitoring", "coordination"]
    },
    "dev": {
        "can_send": ["WORK_RESPONSE", "STATUS_UPDATE", "WORK_REQUEST"],
        "can_receive": ["WORK_REQUEST"],
        "specialties": ["coding", "tdd", "testing", "implementation", "refactoring"]
    }
}


# =============================================================================
# PROTOCOL HELPERS
# =============================================================================

def create_work_request(task: str, **kwargs) -> str:
    """Create a standard work request payload."""
    payload = WorkRequestPayload(task=task, **kwargs)
    return payload.to_json()


def create_work_response(status: str, **kwargs) -> str:
    """Create a standard work response payload."""
    payload = WorkResponsePayload(status=status, **kwargs)
    return payload.to_json()


def create_security_finding(severity: str, finding_type: str,
                            title: str, description: str, **kwargs) -> str:
    """Create a standard security finding payload."""
    payload = SecurityFindingPayload(
        severity=severity,
        finding_type=finding_type,
        title=title,
        description=description,
        **kwargs
    )
    return payload.to_json()


def create_infrastructure_request(template_type: str, environment: str, **kwargs) -> str:
    """Create a standard infrastructure request payload."""
    payload = InfrastructureRequestPayload(
        template_type=template_type,
        environment=environment,
        **kwargs
    )
    return payload.to_json()


def get_workflow_steps(workflow: Workflow) -> List[WorkflowStep]:
    """Get the steps for a workflow."""
    return WORKFLOW_STEPS.get(workflow, [])


def get_agent_capabilities(agent_name: str) -> Dict[str, Any]:
    """Get the capabilities for an agent."""
    return AGENT_CAPABILITIES.get(agent_name.lower(), {})


def can_agent_handle(agent_name: str, message_type: str) -> bool:
    """Check if an agent can handle a message type."""
    caps = get_agent_capabilities(agent_name)
    can_receive = caps.get("can_receive", [])
    return "*" in can_receive or message_type in can_receive


# =============================================================================
# DEMO
# =============================================================================

def demo():
    """Demonstrate message protocols."""
    print("\n## Message Protocols Demo\n")

    # Show a work request
    print("### Work Request Payload")
    request = create_work_request(
        task="Analyze user authentication feature",
        priority="high",
        context={"requirements": ["OAuth2", "MFA"]},
        files=["src/auth/"]
    )
    print(request)

    # Show a security finding
    print("\n### Security Finding Payload")
    finding = create_security_finding(
        severity="HIGH",
        finding_type="SQL_INJECTION",
        title="SQL Injection in user query",
        description="User input directly concatenated into SQL query",
        file="src/db/queries.py",
        line=45,
        remediation="Use parameterized queries",
        cwe_id="CWE-89"
    )
    print(finding)

    # Show workflow steps
    print("\n### Feature Analysis Workflow")
    steps = get_workflow_steps(Workflow.FEATURE_ANALYSIS)
    for step in steps:
        print(f"  {step.step_id}: {step.from_agent} -> {step.to_agent}: {step.description}")

    # Show agent capabilities
    print("\n### Agent Capabilities")
    for agent in ["betty", "max", "vera", "stratos"]:
        caps = get_agent_capabilities(agent)
        print(f"  {agent.title()}: {', '.join(caps.get('specialties', []))}")


if __name__ == "__main__":
    demo()
