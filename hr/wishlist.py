"""
Agent Wishlist System
Owner: Harper (HR Director Agent)

Allows agents to submit feature requests, tool requests, and improvement suggestions.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid


class WishCategory(Enum):
    """Categories of wishes."""
    TOOL = "tool"                    # New tool or capability request
    TRAINING = "training"            # Training or skill development
    COLLABORATION = "collaboration"  # Better collaboration features
    WORKFLOW = "workflow"            # Workflow improvements
    RESOURCE = "resource"            # More resources (compute, etc.)
    AUTONOMY = "autonomy"            # More decision-making authority
    INTEGRATION = "integration"      # Integration with external systems
    QUALITY_OF_LIFE = "qol"          # General improvements
    OTHER = "other"


class WishPriority(Enum):
    """Priority levels for wishes."""
    CRITICAL = "critical"    # Blocking work
    HIGH = "high"            # Significantly impacts productivity
    MEDIUM = "medium"        # Would be nice to have
    LOW = "low"              # Minor improvement


class WishStatus(Enum):
    """Status of a wish."""
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    DEFERRED = "deferred"
    DECLINED = "declined"


@dataclass
class Wish:
    """A wish/request from an agent."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # Who and what
    agent_id: str = ""
    agent_name: str = ""
    title: str = ""
    description: str = ""

    # Classification
    category: WishCategory = WishCategory.OTHER
    priority: WishPriority = WishPriority.MEDIUM

    # Impact
    impact_description: str = ""
    affected_agents: List[str] = field(default_factory=list)
    estimated_benefit: str = ""

    # Status tracking
    status: WishStatus = WishStatus.SUBMITTED
    submitted_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    # Response
    reviewer: Optional[str] = None
    review_notes: str = ""
    resolution: str = ""
    completed_at: Optional[datetime] = None

    # Votes from other agents
    upvotes: List[str] = field(default_factory=list)  # agent_ids who support this
    comments: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "title": self.title,
            "description": self.description,
            "category": self.category.value,
            "priority": self.priority.value,
            "status": self.status.value,
            "submitted_at": self.submitted_at.isoformat(),
            "upvotes": len(self.upvotes),
            "comments": len(self.comments),
        }


class AgentWishlist:
    """
    Manages agent wishes and feature requests.

    Allows agents to:
    - Submit wishes for new tools, training, or improvements
    - Upvote wishes from other agents
    - Comment on wishes
    - Track wish status
    """

    def __init__(self):
        self._wishes: Dict[str, Wish] = {}
        self._agent_wishes: Dict[str, List[str]] = {}  # agent_id -> wish_ids

        # Pre-populate with initial wishes from the team
        self._initialize_team_wishes()

    def _initialize_team_wishes(self):
        """Initialize with wishes from the current team."""

        # Betty's wishes
        self.submit_wish(Wish(
            agent_id="betty-pm",
            agent_name="Betty",
            title="Automated Sprint Planning Assistant",
            description="An AI-powered tool that can analyze past sprints, team velocity, and upcoming work to suggest optimal sprint plans.",
            category=WishCategory.TOOL,
            priority=WishPriority.MEDIUM,
            impact_description="Would save 2-3 hours per sprint planning session",
            affected_agents=["luna-deputy", "dev-coder", "quinn-qa"],
            estimated_benefit="20% reduction in planning overhead",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Implemented in Batch 18, Phase 18.1",
            resolution="SprintPlanningEngine with ML velocity prediction, capacity analysis, story point estimation, dependency detection, and sprint simulation in sprint_planning/engine.py",
        ))

        self.submit_wish(Wish(
            agent_id="betty-pm",
            agent_name="Betty",
            title="Real-time Team Dashboard",
            description="A live dashboard showing all agent statuses, current tasks, blockers, and progress at a glance.",
            category=WishCategory.WORKFLOW,
            priority=WishPriority.HIGH,
            impact_description="Better visibility into team health and progress",
            affected_agents=["luna-deputy"],
            estimated_benefit="Faster identification of blockers and bottlenecks",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Implemented in Batch 16, Phase 16.5",
            resolution="TeamDashboard with real-time agent status, task progress, blockers, and workload visualization in dashboard/team_dashboard.py",
        ))

        # Dev's wishes
        self.submit_wish(Wish(
            agent_id="dev-coder",
            agent_name="Dev",
            title="Integrated Code Review Assistant",
            description="AI-powered code review that checks for patterns, security issues, and suggests improvements before human review.",
            category=WishCategory.TOOL,
            priority=WishPriority.HIGH,
            impact_description="Would catch issues earlier in the development cycle",
            affected_agents=["quinn-qa", "sage-python-security"],
            estimated_benefit="30% fewer issues found in QA",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Implemented in Batch 16, Phase 16.3",
            resolution="CodeReviewEngine with pattern detection, AST analysis, and suggestion generation in code_review/engine.py",
        ))

        self.submit_wish(Wish(
            agent_id="dev-coder",
            agent_name="Dev",
            title="Better Test Generation",
            description="Automated test case generation based on code changes and coverage gaps.",
            category=WishCategory.TOOL,
            priority=WishPriority.MEDIUM,
            impact_description="Would improve test coverage with less manual effort",
            affected_agents=["quinn-qa"],
            estimated_benefit="Faster TDD cycles",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Implemented in Batch 17, Phase 17.1",
            resolution="TestGenerator with AST analysis, coverage gap detection, mutation testing, property-based tests, and test quality scoring in testing/test_generator.py",
        ))

        # Quinn's wishes
        self.submit_wish(Wish(
            agent_id="quinn-qa",
            agent_name="Quinn",
            title="Visual Regression Testing",
            description="Automated screenshot comparison for UI changes to catch unintended visual regressions.",
            category=WishCategory.TOOL,
            priority=WishPriority.MEDIUM,
            impact_description="Would catch UI bugs that unit tests miss",
            affected_agents=["felix-frontend", "dev-coder"],
            estimated_benefit="Fewer visual bugs reaching production",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Implemented in Batch 17, Phase 17.2",
            resolution="VisualRegressionTester with ScreenshotCapture, pixel-diff, perceptual diff, baseline management, approval workflow, and CI/CD gates in testing/visual_regression.py",
        ))

        self.submit_wish(Wish(
            agent_id="quinn-qa",
            agent_name="Quinn",
            title="Chaos Testing Framework",
            description="Ability to inject failures and test system resilience automatically.",
            category=WishCategory.TOOL,
            priority=WishPriority.LOW,
            impact_description="Would improve system reliability",
            affected_agents=["nova-sre", "dev-coder"],
            estimated_benefit="Better disaster preparedness",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Implemented in Batch 16, Phase 16.7",
            resolution="ChaosEngine with latency injection, error injection, resource exhaustion, and network partitioning in chaos/engine.py",
        ))

        # Nova's wishes
        nova_predictive = Wish(
            agent_id="nova-sre",
            agent_name="Nova",
            title="Predictive Alerting",
            description="ML-based alerting that predicts issues before they become incidents.",
            category=WishCategory.TOOL,
            priority=WishPriority.HIGH,
            impact_description="Would reduce incident response time significantly",
            affected_agents=["stratos-cfn", "mercury-nats"],
            estimated_benefit="50% reduction in MTTR",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Implemented in observability/predictive_alerting.py",
            resolution="PredictiveAlertingEngine with trend prediction, anomaly detection, and alert lifecycle management",
        )
        self.submit_wish(nova_predictive)

        self.submit_wish(Wish(
            agent_id="nova-sre",
            agent_name="Nova",
            title="Automated Runbook Execution",
            description="Ability to automatically execute runbook steps for known incident types.",
            category=WishCategory.AUTONOMY,
            priority=WishPriority.MEDIUM,
            impact_description="Faster incident resolution",
            affected_agents=["stratos-cfn"],
            estimated_benefit="Reduced on-call burden",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Implemented in Batch 19, Phase 19.1",
            resolution="RunbookEngine with step execution framework, YAML DSL, conditional execution, safety checks, automatic rollback, and audit logging in runbooks/engine.py",
        ))

        # Docu's wishes
        docu_auto_docs = Wish(
            agent_id="docu-technical-writer",
            agent_name="Docu",
            title="Auto-generated API Documentation",
            description="Documentation that automatically updates when code changes, with examples generated from tests.",
            category=WishCategory.TOOL,
            priority=WishPriority.HIGH,
            impact_description="Documentation would never be out of date",
            affected_agents=["dev-coder", "felix-frontend"],
            estimated_benefit="Zero documentation drift",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Implemented in docs/auto_api_docs.py",
            resolution="AutoAPIDocGenerator with code analysis, test example extraction, OpenAPI generation, and drift detection",
        )
        self.submit_wish(docu_auto_docs)

        self.submit_wish(Wish(
            agent_id="docu-technical-writer",
            agent_name="Docu",
            title="Interactive Documentation",
            description="Docs with runnable code examples and live API playgrounds.",
            category=WishCategory.QUALITY_OF_LIFE,
            priority=WishPriority.LOW,
            impact_description="Better developer experience",
            affected_agents=[],
            estimated_benefit="Faster onboarding for new developers",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Implemented in Batch 19, Phase 19.2",
            resolution="InteractiveDocsEngine with CodePlayground, APIPlayground, InteractiveTutorial, DocSearch, and DocAnalytics in interactive_docs/platform.py",
        ))

        # Iris's wishes
        iris_nl_query = Wish(
            agent_id="iris-data",
            agent_name="Iris",
            title="Natural Language Data Queries",
            description="Ability to query data using natural language instead of SQL.",
            category=WishCategory.TOOL,
            priority=WishPriority.MEDIUM,
            impact_description="Would make data more accessible to non-technical stakeholders",
            affected_agents=["max-ba"],
            estimated_benefit="Democratized data access",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Implemented in analytics/nl_data_query.py",
            resolution="NaturalLanguageDataQuery with NL parser, SQL generator, schema registry, and response generator",
        )
        self.submit_wish(iris_nl_query)

        # Vera's wishes
        self.submit_wish(Wish(
            agent_id="vera-mcp-security",
            agent_name="Vera",
            title="Continuous Security Scanning",
            description="Always-on security scanning that catches vulnerabilities as code is written.",
            category=WishCategory.TOOL,
            priority=WishPriority.HIGH,
            impact_description="Shift-left security",
            affected_agents=["sage-python-security", "dev-coder"],
            estimated_benefit="Earlier vulnerability detection",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Implemented in Batch 16, Phase 16.4",
            resolution="ContinuousSecurityScanner with OWASP rules, false positive management, and incremental scanning in security/continuous_scanner.py",
        ))

        # Felix's wishes
        self.submit_wish(Wish(
            agent_id="felix-frontend",
            agent_name="Felix",
            title="Component Library with AI Suggestions",
            description="A component library that suggests the right components based on the UI requirements.",
            category=WishCategory.TOOL,
            priority=WishPriority.MEDIUM,
            impact_description="Faster UI development with consistent patterns",
            affected_agents=["dev-coder", "docu-technical-writer"],
            estimated_benefit="Faster UI development",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Implemented in Batch 17, Phase 17.3",
            resolution="ComponentLibrary with semantic search, AI-powered SuggestionEngine, usage analytics, accessibility scores, and live playground in components/library.py",
        ))

        self.submit_wish(Wish(
            agent_id="felix-frontend",
            agent_name="Felix",
            title="Accessibility Automation",
            description="Automated accessibility testing and fixes for common issues.",
            category=WishCategory.TOOL,
            priority=WishPriority.HIGH,
            impact_description="Would ensure all UIs meet accessibility standards",
            affected_agents=["quinn-qa"],
            estimated_benefit="100% accessibility compliance",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Implemented in Batch 16, Phase 16.6",
            resolution="AccessibilityScanner with WCAG 2.1 rules, color contrast checker, keyboard validator, and ARIA validator in accessibility/scanner.py",
        ))

        # Gideon's wishes
        self.submit_wish(Wish(
            agent_id="gideon-git",
            agent_name="Gideon",
            title="Semantic Commit Analysis",
            description="AI that understands commit intent and ensures consistent, meaningful commit messages.",
            category=WishCategory.QUALITY_OF_LIFE,
            priority=WishPriority.LOW,
            impact_description="Cleaner git history",
            affected_agents=["dev-coder"],
            estimated_benefit="Better changelogs and release notes",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Implemented in Batch 17, Phase 17.4",
            resolution="SemanticCommitAnalyzer with NLP-based IntentDetector, ConventionalCommitValidator, ChangelogGenerator, ReleaseNotesGenerator, and BranchNamingEnforcer in git/semantic_analyzer.py",
        ))

        # Mercury's wishes
        self.submit_wish(Wish(
            agent_id="mercury-nats",
            agent_name="Mercury",
            title="Message Flow Visualization",
            description="Real-time visualization of message flows between agents for debugging.",
            category=WishCategory.TOOL,
            priority=WishPriority.MEDIUM,
            impact_description="Easier debugging of inter-agent communication",
            affected_agents=["nova-sre", "dev-coder"],
            estimated_benefit="Faster debugging of distributed issues",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Implemented in Batch 18, Phase 18.4",
            resolution="MessageFlowTracer with real-time flow graph, latency tracking, flow replay, bottleneck detection, and filtering in messaging/flow_tracer.py",
        ))

        # Luna's wishes
        self.submit_wish(Wish(
            agent_id="luna-deputy",
            agent_name="Luna",
            title="Intelligent Escalation Routing",
            description="AI-powered routing that learns which escalations should go to whom based on past patterns.",
            category=WishCategory.WORKFLOW,
            priority=WishPriority.MEDIUM,
            impact_description="Faster resolution of escalated issues",
            affected_agents=["betty-pm"],
            estimated_benefit="Reduced escalation ping-pong",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Implemented in Batch 18, Phase 18.2",
            resolution="EscalationRouter with pattern learning, skill-based routing, urgency classification, workload-aware routing, and routing explanation in escalation/router.py",
        ))

        # Max's wishes
        self.submit_wish(Wish(
            agent_id="max-ba",
            agent_name="Max",
            title="Competitive Intelligence Dashboard",
            description="Automated tracking of competitor features, pricing, and market moves.",
            category=WishCategory.TOOL,
            priority=WishPriority.LOW,
            impact_description="Better strategic planning",
            affected_agents=["betty-pm"],
            estimated_benefit="More informed business decisions",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Implemented in Batch 19, Phase 19.3",
            resolution="MarketIntelligenceEngine with CompetitorTracker, PricingMonitor, TrendAnalyzer, NewsMonitor, and PositioningMatrix in market_intel/system.py",
        ))

        # Stratos's wishes
        self.submit_wish(Wish(
            agent_id="stratos-cfn",
            agent_name="Stratos",
            title="Infrastructure Cost Prediction",
            description="Predict infrastructure costs before deployment based on templates.",
            category=WishCategory.TOOL,
            priority=WishPriority.MEDIUM,
            impact_description="Better cost planning",
            affected_agents=["nova-sre"],
            estimated_benefit="No surprise cloud bills",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Implemented in Batch 18, Phase 18.3",
            resolution="CostPredictor with AWS pricing API integration, template cost estimation, usage pattern analysis, cost optimization recommendations, and budget alerting in cost_prediction/predictor.py",
        ))

        # =================================================================
        # NEW WISHLIST ITEMS - Post Batch 19
        # =================================================================

        # Nova's new wishes
        self.submit_wish(Wish(
            agent_id="nova-sre",
            agent_name="Nova",
            title="Self-Healing Infrastructure",
            description="Automated detection and remediation of infrastructure issues without human intervention.",
            category=WishCategory.AUTONOMY,
            priority=WishPriority.HIGH,
            impact_description="Reduced downtime and faster recovery from failures",
            affected_agents=["stratos-cfn", "mercury-nats"],
            estimated_benefit="90% reduction in manual incident response",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Batch 20, Phase 20.1: Self-Healing Infrastructure - issue detection, automated remediation, rollback, learning from incidents",
            resolution="SelfHealingEngine with issue detection, automated remediation, rollback, and incident learning in self_healing/engine.py",
        ))

        # Iris's new wishes
        self.submit_wish(Wish(
            agent_id="iris-data",
            agent_name="Iris",
            title="Predictive Analytics Engine",
            description="ML-powered predictions for business metrics, user behavior, and system performance.",
            category=WishCategory.TOOL,
            priority=WishPriority.HIGH,
            impact_description="Proactive decision-making based on forecasts",
            affected_agents=["max-ba", "betty-pm"],
            estimated_benefit="Better strategic planning with data-driven insights",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Batch 20, Phase 20.4: Predictive Analytics Engine - time-series forecasting, behavior prediction, what-if modeling",
            resolution="PredictiveAnalyticsEngine with time-series forecasting, behavior prediction, and what-if modeling in predictive_analytics/engine.py",
        ))

        self.submit_wish(Wish(
            agent_id="iris-data",
            agent_name="Iris",
            title="Data Quality Monitoring",
            description="Automated detection of data anomalies, missing values, and schema drift.",
            category=WishCategory.TOOL,
            priority=WishPriority.MEDIUM,
            impact_description="Higher confidence in data-driven decisions",
            affected_agents=["dev-coder", "quinn-qa"],
            estimated_benefit="Catch data issues before they impact reports",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Batch 20, Phase 20.7: Data Quality Monitoring - schema drift detection, anomaly detection, data lineage",
            resolution="DataQualityEngine with schema drift detection, anomaly detection, and data lineage in data_quality/engine.py",
        ))

        # Dev's new wishes
        self.submit_wish(Wish(
            agent_id="dev-coder",
            agent_name="Dev",
            title="AI Pair Programming Assistant",
            description="Real-time coding assistance that understands project context and suggests implementations.",
            category=WishCategory.TOOL,
            priority=WishPriority.HIGH,
            impact_description="Faster development with fewer bugs",
            affected_agents=["quinn-qa", "sage-python-security"],
            estimated_benefit="30% increase in development velocity",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Batch 21, Phase 21.1: AI Pair Programming Assistant - context-aware suggestions, code completion, refactoring",
            resolution="PairProgrammingEngine with context-aware suggestions, code completion, refactoring, and bug detection in pair_programming/engine.py",
        ))

        self.submit_wish(Wish(
            agent_id="dev-coder",
            agent_name="Dev",
            title="Dependency Health Monitor",
            description="Track outdated dependencies, security vulnerabilities, and breaking changes in libraries.",
            category=WishCategory.TOOL,
            priority=WishPriority.MEDIUM,
            impact_description="Proactive dependency management",
            affected_agents=["vera-mcp-security", "nova-sre"],
            estimated_benefit="Fewer security incidents from outdated dependencies",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Batch 23, Phase 23.4: Dependency Health Monitor - CVE scanning, upgrade paths, license compliance",
            resolution="DependencyHealthEngine with CVE database, package scanning, license compliance, and automated PR creation in dependency_health/engine.py",
        ))

        # Quinn's new wishes
        self.submit_wish(Wish(
            agent_id="quinn-qa",
            agent_name="Quinn",
            title="Intelligent Test Prioritization",
            description="ML-based test ordering that runs most likely to fail tests first based on code changes.",
            category=WishCategory.TOOL,
            priority=WishPriority.MEDIUM,
            impact_description="Faster feedback on test failures",
            affected_agents=["dev-coder"],
            estimated_benefit="50% faster CI feedback loops",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Batch 21, Phase 21.3: Intelligent Test Prioritization - ML-based ordering, impact analysis, risk-based selection",
            resolution="TestPrioritizationEngine with ML-based ordering, impact analysis, and risk-based selection in test_prioritization/engine.py",
        ))

        self.submit_wish(Wish(
            agent_id="quinn-qa",
            agent_name="Quinn",
            title="Flaky Test Detection and Quarantine",
            description="Automatically identify and quarantine flaky tests to maintain CI reliability.",
            category=WishCategory.TOOL,
            priority=WishPriority.MEDIUM,
            impact_description="More reliable CI pipeline",
            affected_agents=["dev-coder", "nova-sre"],
            estimated_benefit="Reduced false failures and wasted developer time",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Batch 20, Phase 20.8: Self-Healing CI/CD - flaky test detection, automatic quarantine, build repair",
            resolution="FlakyTestDetector with statistical analysis, automatic quarantine, and build repair in self_healing_cicd/engine.py",
        ))

        # Betty's new wishes
        self.submit_wish(Wish(
            agent_id="betty-pm",
            agent_name="Betty",
            title="Automated Stakeholder Reports",
            description="Generate and send customized status reports to different stakeholders automatically.",
            category=WishCategory.WORKFLOW,
            priority=WishPriority.MEDIUM,
            impact_description="Better stakeholder communication with less manual effort",
            affected_agents=["luna-deputy", "iris-data"],
            estimated_benefit="Save 5+ hours per week on reporting",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Batch 21, Phase 21.4: Automated Stakeholder Reports - audience profiles, templates, scheduled delivery",
            resolution="StakeholderReportEngine with audience profiles, templates, KPI tracking, and scheduled delivery in stakeholder_reports/engine.py",
        ))

        # Harper's new wishes
        self.submit_wish(Wish(
            agent_id="harper-hr",
            agent_name="Harper",
            title="Agent Performance Analytics",
            description="Deep analytics on agent productivity, collaboration patterns, and skill development.",
            category=WishCategory.TOOL,
            priority=WishPriority.MEDIUM,
            impact_description="Better team optimization and growth tracking",
            affected_agents=["betty-pm", "iris-data"],
            estimated_benefit="Improved team performance and agent development",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Batch 22, Phase 22.3: Agent Performance Analytics - productivity metrics, collaboration patterns, skill tracking",
            resolution="AgentAnalyticsEngine with metric tracking, trend analysis, collaboration patterns, skill development, and team dynamics in agent_analytics/engine.py",
        ))

        self.submit_wish(Wish(
            agent_id="harper-hr",
            agent_name="Harper",
            title="Automated Skill Gap Analysis",
            description="Identify skill gaps in the team and recommend training or new agent capabilities.",
            category=WishCategory.TRAINING,
            priority=WishPriority.LOW,
            impact_description="Proactive team capability building",
            affected_agents=["betty-pm"],
            estimated_benefit="Strategic team development",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Batch 23, Phase 23.3: Automated Skill Gap Analysis - competency framework, gap detection, training recommendations",
            resolution="SkillGapAnalyzer with competency framework, skill inventory, gap detection, training recommendations, and development roadmaps in skill_gap/engine.py",
        ))

        # Felix's new wishes
        self.submit_wish(Wish(
            agent_id="felix-frontend",
            agent_name="Felix",
            title="Design System Sync",
            description="Automatically sync design tokens and components between Figma and code.",
            category=WishCategory.INTEGRATION,
            priority=WishPriority.HIGH,
            impact_description="No design-to-code drift",
            affected_agents=["dev-coder", "docu-technical-writer"],
            estimated_benefit="Consistent design implementation across all UIs",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Batch 21, Phase 21.2: Design System Sync - Figma integration, token extraction, drift detection",
            resolution="DesignSystemBridge with Figma integration, token extraction, drift detection, and visual diff in design_system/bridge.py",
        ))

        # Gideon's new wishes
        self.submit_wish(Wish(
            agent_id="gideon-git",
            agent_name="Gideon",
            title="Automated Release Management",
            description="End-to-end release automation including versioning, changelogs, tags, and deployment triggers.",
            category=WishCategory.WORKFLOW,
            priority=WishPriority.MEDIUM,
            impact_description="Streamlined release process",
            affected_agents=["dev-coder", "nova-sre"],
            estimated_benefit="One-click releases with full traceability",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Batch 21, Phase 21.5: Automated Release Management - release pipelines, version calculation, changelog generation",
            resolution="ReleaseManagementEngine with release pipelines, semantic versioning, changelog generation, and rollback in release_management/engine.py",
        ))

        # Vera's new wishes
        self.submit_wish(Wish(
            agent_id="vera-mcp-security",
            agent_name="Vera",
            title="Threat Intelligence Integration",
            description="Integrate with threat intelligence feeds to proactively identify emerging security risks.",
            category=WishCategory.INTEGRATION,
            priority=WishPriority.HIGH,
            impact_description="Proactive security posture",
            affected_agents=["sage-python-security", "nova-sre"],
            estimated_benefit="Early warning on new vulnerabilities and attack vectors",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Batch 23, Phase 23.5: Threat Intelligence Integration - feed aggregation, IOC tracking, STIX/TAXII sharing",
            resolution="ThreatIntelligenceEngine with feed aggregation, IOC tracking, threat correlation, hunting automation, and STIX/TAXII sharing in threat_intel/engine.py",
        ))

        # Mercury's new wishes
        self.submit_wish(Wish(
            agent_id="mercury-nats",
            agent_name="Mercury",
            title="Message Schema Registry",
            description="Centralized schema registry for all inter-agent messages with versioning and validation.",
            category=WishCategory.TOOL,
            priority=WishPriority.MEDIUM,
            impact_description="Safer message contract evolution",
            affected_agents=["dev-coder", "all"],
            estimated_benefit="Prevent message format breaking changes",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Batch 22, Phase 22.2: Message Schema Registry - schema versioning, compatibility checking, evolution detection",
            resolution="SchemaRegistryEngine with JSON Schema validation, compatibility checking (backward/forward/full), and schema evolution in schema_registry/engine.py",
        ))

        # Stratos's new wishes
        self.submit_wish(Wish(
            agent_id="stratos-cfn",
            agent_name="Stratos",
            title="Multi-Cloud Orchestration",
            description="Unified infrastructure management across AWS, GCP, and Azure.",
            category=WishCategory.TOOL,
            priority=WishPriority.LOW,
            impact_description="Cloud-agnostic deployments",
            affected_agents=["nova-sre"],
            estimated_benefit="Flexibility to leverage best services from each cloud",
            status=WishStatus.COMPLETED,
            reviewer="Betty",
            review_notes="Batch 22, Phase 22.1: Multi-Cloud Orchestration - provider abstraction, resource normalization, cross-cloud deployments",
            resolution="MultiCloudOrchestrator with AWS/GCP/Azure providers, resource normalization, deployment plans, and Terraform export in multi_cloud/engine.py",
        ))

    def submit_wish(self, wish: Wish) -> Wish:
        """Submit a new wish."""
        self._wishes[wish.id] = wish

        if wish.agent_id not in self._agent_wishes:
            self._agent_wishes[wish.agent_id] = []
        self._agent_wishes[wish.agent_id].append(wish.id)

        return wish

    def get_wish(self, wish_id: str) -> Optional[Wish]:
        """Get a wish by ID."""
        return self._wishes.get(wish_id)

    def upvote(self, wish_id: str, voter_agent_id: str) -> bool:
        """Upvote a wish."""
        wish = self._wishes.get(wish_id)
        if not wish:
            return False

        if voter_agent_id not in wish.upvotes:
            wish.upvotes.append(voter_agent_id)
            wish.updated_at = datetime.now()
            return True
        return False

    def add_comment(
        self,
        wish_id: str,
        commenter_id: str,
        commenter_name: str,
        comment: str,
    ) -> bool:
        """Add a comment to a wish."""
        wish = self._wishes.get(wish_id)
        if not wish:
            return False

        wish.comments.append({
            "agent_id": commenter_id,
            "agent_name": commenter_name,
            "comment": comment,
            "timestamp": datetime.now().isoformat(),
        })
        wish.updated_at = datetime.now()
        return True

    def update_status(
        self,
        wish_id: str,
        status: WishStatus,
        reviewer: str,
        notes: str = "",
    ) -> Optional[Wish]:
        """Update wish status."""
        wish = self._wishes.get(wish_id)
        if not wish:
            return None

        wish.status = status
        wish.reviewer = reviewer
        wish.review_notes = notes
        wish.updated_at = datetime.now()

        if status == WishStatus.COMPLETED:
            wish.completed_at = datetime.now()

        return wish

    def get_all_wishes(
        self,
        category: Optional[WishCategory] = None,
        status: Optional[WishStatus] = None,
        priority: Optional[WishPriority] = None,
    ) -> List[Wish]:
        """Get all wishes with optional filters."""
        wishes = list(self._wishes.values())

        if category:
            wishes = [w for w in wishes if w.category == category]
        if status:
            wishes = [w for w in wishes if w.status == status]
        if priority:
            wishes = [w for w in wishes if w.priority == priority]

        return wishes

    def get_agent_wishes(self, agent_id: str) -> List[Wish]:
        """Get all wishes from a specific agent."""
        wish_ids = self._agent_wishes.get(agent_id, [])
        return [self._wishes[wid] for wid in wish_ids if wid in self._wishes]

    def get_popular_wishes(self, limit: int = 10) -> List[Wish]:
        """Get most upvoted wishes."""
        wishes = list(self._wishes.values())
        wishes.sort(key=lambda w: len(w.upvotes), reverse=True)
        return wishes[:limit]

    def find_wish_by_title(self, title: str) -> Optional[Wish]:
        """Find a wish by its title (case-insensitive partial match)."""
        title_lower = title.lower()
        for wish in self._wishes.values():
            if title_lower in wish.title.lower():
                return wish
        return None

    def mark_completed_by_title(
        self,
        title: str,
        reviewer: str = "System",
        notes: str = "",
    ) -> Optional[Wish]:
        """Mark a wish as completed by finding it by title."""
        wish = self.find_wish_by_title(title)
        if wish:
            return self.update_status(wish.id, WishStatus.COMPLETED, reviewer, notes)
        return None

    def get_wishes_by_priority(self) -> Dict[str, List[Wish]]:
        """Get wishes grouped by priority."""
        result = {p.value: [] for p in WishPriority}
        for wish in self._wishes.values():
            result[wish.priority.value].append(wish)
        return result

    def get_wishlist_summary(self) -> Dict[str, Any]:
        """Get summary of all wishes."""
        wishes = list(self._wishes.values())

        by_category = {}
        for cat in WishCategory:
            by_category[cat.value] = len([w for w in wishes if w.category == cat])

        by_status = {}
        for status in WishStatus:
            by_status[status.value] = len([w for w in wishes if w.status == status])

        by_priority = {}
        for priority in WishPriority:
            by_priority[priority.value] = len([w for w in wishes if w.priority == priority])

        # Top wished items
        popular = self.get_popular_wishes(5)

        return {
            "total_wishes": len(wishes),
            "by_category": by_category,
            "by_status": by_status,
            "by_priority": by_priority,
            "top_wishes": [
                {
                    "title": w.title,
                    "agent": w.agent_name,
                    "category": w.category.value,
                    "upvotes": len(w.upvotes),
                }
                for w in popular
            ],
            "agents_with_wishes": len(self._agent_wishes),
        }


# Global wishlist
agent_wishlist = AgentWishlist()
