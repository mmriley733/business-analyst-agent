"""
Compliance Automation Suite Engine
Owner: Vera (Compliance Agent)

Automated compliance checking, regulatory framework management,
control testing, evidence collection, and compliance reporting.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Optional, Callable
import json
import hashlib


class ComplianceFramework(Enum):
    """Supported compliance frameworks."""
    SOC2 = "soc2"
    ISO27001 = "iso27001"
    HIPAA = "hipaa"
    PCI_DSS = "pci_dss"
    GDPR = "gdpr"
    CCPA = "ccpa"
    NIST = "nist"
    FedRAMP = "fedramp"
    SOX = "sox"
    CUSTOM = "custom"


class ControlStatus(Enum):
    """Status of a compliance control."""
    NOT_IMPLEMENTED = "not_implemented"
    PARTIALLY_IMPLEMENTED = "partially_implemented"
    IMPLEMENTED = "implemented"
    NOT_APPLICABLE = "not_applicable"
    UNDER_REVIEW = "under_review"


class TestResult(Enum):
    """Result of a control test."""
    PASSED = "passed"
    FAILED = "failed"
    WARNING = "warning"
    ERROR = "error"
    SKIPPED = "skipped"
    NOT_TESTED = "not_tested"


class EvidenceType(Enum):
    """Types of compliance evidence."""
    DOCUMENT = "document"
    SCREENSHOT = "screenshot"
    LOG = "log"
    CONFIGURATION = "configuration"
    REPORT = "report"
    ATTESTATION = "attestation"
    AUTOMATED_SCAN = "automated_scan"


class RiskRating(Enum):
    """Risk rating for findings."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFORMATIONAL = "informational"


class RemediationStatus(Enum):
    """Status of remediation efforts."""
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    VERIFIED = "verified"
    ACCEPTED_RISK = "accepted_risk"


@dataclass
class Control:
    """Compliance control definition."""
    control_id: str
    framework: ComplianceFramework
    category: str
    name: str
    description: str
    requirements: list[str]
    status: ControlStatus = ControlStatus.NOT_IMPLEMENTED
    owner: Optional[str] = None
    implementation_notes: str = ""
    test_procedures: list[str] = field(default_factory=list)
    evidence_requirements: list[str] = field(default_factory=list)
    related_controls: list[str] = field(default_factory=list)
    risk_if_not_implemented: RiskRating = RiskRating.MEDIUM
    last_tested: Optional[datetime] = None
    next_review_date: Optional[datetime] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "control_id": self.control_id,
            "framework": self.framework.value,
            "category": self.category,
            "name": self.name,
            "description": self.description,
            "requirements": self.requirements,
            "status": self.status.value,
            "owner": self.owner,
            "implementation_notes": self.implementation_notes,
            "test_procedures": self.test_procedures,
            "evidence_requirements": self.evidence_requirements,
            "related_controls": self.related_controls,
            "risk_if_not_implemented": self.risk_if_not_implemented.value,
            "last_tested": self.last_tested.isoformat() if self.last_tested else None,
            "next_review_date": self.next_review_date.isoformat() if self.next_review_date else None,
        }


@dataclass
class Evidence:
    """Compliance evidence record."""
    evidence_id: str
    control_id: str
    evidence_type: EvidenceType
    title: str
    description: str
    file_path: Optional[str] = None
    url: Optional[str] = None
    content: Optional[str] = None
    collected_at: datetime = field(default_factory=datetime.now)
    collected_by: str = ""
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    hash: str = ""
    tags: list[str] = field(default_factory=list)

    def __post_init__(self):
        if not self.hash and self.content:
            self.hash = hashlib.sha256(self.content.encode()).hexdigest()[:16]

    def is_valid(self) -> bool:
        """Check if evidence is currently valid."""
        now = datetime.now()
        if self.valid_from and now < self.valid_from:
            return False
        if self.valid_until and now > self.valid_until:
            return False
        return True

    def to_dict(self) -> dict[str, Any]:
        return {
            "evidence_id": self.evidence_id,
            "control_id": self.control_id,
            "evidence_type": self.evidence_type.value,
            "title": self.title,
            "description": self.description,
            "file_path": self.file_path,
            "url": self.url,
            "collected_at": self.collected_at.isoformat(),
            "collected_by": self.collected_by,
            "valid_from": self.valid_from.isoformat() if self.valid_from else None,
            "valid_until": self.valid_until.isoformat() if self.valid_until else None,
            "hash": self.hash,
            "is_valid": self.is_valid(),
            "tags": self.tags,
        }


@dataclass
class TestCase:
    """Automated test case for a control."""
    test_id: str
    control_id: str
    name: str
    description: str
    test_type: str  # automated, manual, hybrid
    test_script: Optional[str] = None
    expected_result: str = ""
    frequency: str = "monthly"  # daily, weekly, monthly, quarterly, annual
    last_run: Optional[datetime] = None
    last_result: TestResult = TestResult.NOT_TESTED
    timeout_seconds: int = 300

    def to_dict(self) -> dict[str, Any]:
        return {
            "test_id": self.test_id,
            "control_id": self.control_id,
            "name": self.name,
            "description": self.description,
            "test_type": self.test_type,
            "expected_result": self.expected_result,
            "frequency": self.frequency,
            "last_run": self.last_run.isoformat() if self.last_run else None,
            "last_result": self.last_result.value,
            "timeout_seconds": self.timeout_seconds,
        }


@dataclass
class TestExecution:
    """Record of a test execution."""
    execution_id: str
    test_id: str
    control_id: str
    result: TestResult
    started_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    duration_seconds: float = 0.0
    output: str = ""
    error_message: str = ""
    evidence_collected: list[str] = field(default_factory=list)
    executed_by: str = "automated"

    def to_dict(self) -> dict[str, Any]:
        return {
            "execution_id": self.execution_id,
            "test_id": self.test_id,
            "control_id": self.control_id,
            "result": self.result.value,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "duration_seconds": self.duration_seconds,
            "output": self.output,
            "error_message": self.error_message,
            "evidence_collected": self.evidence_collected,
            "executed_by": self.executed_by,
        }


@dataclass
class Finding:
    """Compliance finding or gap."""
    finding_id: str
    control_id: str
    title: str
    description: str
    risk_rating: RiskRating
    identified_date: datetime = field(default_factory=datetime.now)
    identified_by: str = ""
    root_cause: str = ""
    impact: str = ""
    remediation_plan: str = ""
    remediation_status: RemediationStatus = RemediationStatus.NOT_STARTED
    remediation_owner: Optional[str] = None
    due_date: Optional[datetime] = None
    closed_date: Optional[datetime] = None
    related_findings: list[str] = field(default_factory=list)

    def is_overdue(self) -> bool:
        """Check if finding is overdue."""
        if self.remediation_status in [RemediationStatus.COMPLETED, RemediationStatus.VERIFIED]:
            return False
        if self.due_date and datetime.now() > self.due_date:
            return True
        return False

    def to_dict(self) -> dict[str, Any]:
        return {
            "finding_id": self.finding_id,
            "control_id": self.control_id,
            "title": self.title,
            "description": self.description,
            "risk_rating": self.risk_rating.value,
            "identified_date": self.identified_date.isoformat(),
            "identified_by": self.identified_by,
            "root_cause": self.root_cause,
            "impact": self.impact,
            "remediation_plan": self.remediation_plan,
            "remediation_status": self.remediation_status.value,
            "remediation_owner": self.remediation_owner,
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "closed_date": self.closed_date.isoformat() if self.closed_date else None,
            "is_overdue": self.is_overdue(),
        }


@dataclass
class ComplianceReport:
    """Compliance status report."""
    report_id: str
    framework: ComplianceFramework
    report_date: datetime = field(default_factory=datetime.now)
    period_start: Optional[datetime] = None
    period_end: Optional[datetime] = None
    overall_score: float = 0.0
    control_summary: dict[str, int] = field(default_factory=dict)
    category_scores: dict[str, float] = field(default_factory=dict)
    critical_findings: list[Finding] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)
    generated_by: str = "automated"

    def to_dict(self) -> dict[str, Any]:
        return {
            "report_id": self.report_id,
            "framework": self.framework.value,
            "report_date": self.report_date.isoformat(),
            "period_start": self.period_start.isoformat() if self.period_start else None,
            "period_end": self.period_end.isoformat() if self.period_end else None,
            "overall_score": self.overall_score,
            "control_summary": self.control_summary,
            "category_scores": self.category_scores,
            "critical_findings": [f.to_dict() for f in self.critical_findings],
            "recommendations": self.recommendations,
            "generated_by": self.generated_by,
        }


class ControlRegistry:
    """Manage compliance controls across frameworks."""

    def __init__(self):
        self.controls: dict[str, Control] = {}
        self._load_framework_templates()

    def _load_framework_templates(self) -> None:
        """Load standard framework control templates."""
        # SOC2 Trust Service Criteria
        soc2_controls = [
            ("CC1.1", "Security", "COSO Principle 1",
             "The entity demonstrates commitment to integrity and ethical values"),
            ("CC1.2", "Security", "COSO Principle 2",
             "Board exercises oversight responsibility"),
            ("CC2.1", "Security", "Communication & Information",
             "Internal communication of objectives"),
            ("CC3.1", "Security", "Risk Assessment",
             "Risk assessment process is established"),
            ("CC4.1", "Security", "Monitoring",
             "Ongoing monitoring and evaluation"),
            ("CC5.1", "Security", "Control Activities",
             "Selection and development of control activities"),
            ("CC6.1", "Security", "Logical Access",
             "Logical access security implemented"),
            ("CC6.6", "Security", "Encryption",
             "Encryption used for data protection"),
            ("CC7.1", "Security", "Change Management",
             "Infrastructure and software changes controlled"),
            ("CC7.2", "Security", "System Monitoring",
             "System components monitored for anomalies"),
            ("CC8.1", "Security", "Incident Response",
             "Incident identification and response"),
            ("CC9.1", "Security", "Vendor Management",
             "Vendor and business partner risks managed"),
        ]

        for control_id, category, name, description in soc2_controls:
            self.controls[f"SOC2-{control_id}"] = Control(
                control_id=f"SOC2-{control_id}",
                framework=ComplianceFramework.SOC2,
                category=category,
                name=name,
                description=description,
                requirements=[description],
            )

        # ISO 27001 controls (sample)
        iso_controls = [
            ("A.5.1", "Information Security Policies", "Policies for information security"),
            ("A.6.1", "Organization of Information Security", "Internal organization"),
            ("A.7.1", "Human Resource Security", "Prior to employment"),
            ("A.8.1", "Asset Management", "Responsibility for assets"),
            ("A.9.1", "Access Control", "Business requirements of access control"),
            ("A.10.1", "Cryptography", "Cryptographic controls"),
            ("A.11.1", "Physical Security", "Secure areas"),
            ("A.12.1", "Operations Security", "Operational procedures"),
            ("A.13.1", "Communications Security", "Network security management"),
            ("A.14.1", "System Acquisition", "Security requirements of systems"),
            ("A.15.1", "Supplier Relationships", "Information security in relationships"),
            ("A.16.1", "Incident Management", "Management of security incidents"),
            ("A.17.1", "Business Continuity", "Information security continuity"),
            ("A.18.1", "Compliance", "Compliance with legal requirements"),
        ]

        for control_id, category, description in iso_controls:
            self.controls[f"ISO27001-{control_id}"] = Control(
                control_id=f"ISO27001-{control_id}",
                framework=ComplianceFramework.ISO27001,
                category=category,
                name=category,
                description=description,
                requirements=[description],
            )

    def add_control(self, control: Control) -> None:
        """Add a custom control."""
        self.controls[control.control_id] = control

    def get_control(self, control_id: str) -> Optional[Control]:
        """Get a control by ID."""
        return self.controls.get(control_id)

    def get_controls_by_framework(self, framework: ComplianceFramework) -> list[Control]:
        """Get all controls for a framework."""
        return [c for c in self.controls.values() if c.framework == framework]

    def get_controls_by_status(self, status: ControlStatus) -> list[Control]:
        """Get controls by status."""
        return [c for c in self.controls.values() if c.status == status]


class TestRunner:
    """Execute compliance tests."""

    def __init__(self):
        self.test_cases: dict[str, TestCase] = {}
        self.test_handlers: dict[str, Callable[[TestCase], TestExecution]] = {}
        self.executions: list[TestExecution] = []

    def register_test(self, test: TestCase) -> None:
        """Register a test case."""
        self.test_cases[test.test_id] = test

    def register_handler(self, test_type: str, handler: Callable) -> None:
        """Register a test type handler."""
        self.test_handlers[test_type] = handler

    def run_test(self, test_id: str) -> TestExecution:
        """Run a specific test."""
        test = self.test_cases.get(test_id)
        if not test:
            return TestExecution(
                execution_id=f"exec-{datetime.now().timestamp():.0f}",
                test_id=test_id,
                control_id="unknown",
                result=TestResult.ERROR,
                error_message="Test not found",
            )

        handler = self.test_handlers.get(test.test_type)
        if handler:
            execution = handler(test)
        else:
            # Default execution for tests without handlers
            execution = self._default_execution(test)

        test.last_run = datetime.now()
        test.last_result = execution.result
        self.executions.append(execution)

        return execution

    def _default_execution(self, test: TestCase) -> TestExecution:
        """Default test execution (manual verification required)."""
        return TestExecution(
            execution_id=f"exec-{datetime.now().timestamp():.0f}",
            test_id=test.test_id,
            control_id=test.control_id,
            result=TestResult.SKIPPED,
            output="Manual verification required",
            completed_at=datetime.now(),
        )

    def run_all_tests(self, control_id: Optional[str] = None) -> list[TestExecution]:
        """Run all tests, optionally filtered by control."""
        results = []
        for test_id, test in self.test_cases.items():
            if control_id and test.control_id != control_id:
                continue
            results.append(self.run_test(test_id))
        return results

    def get_test_results(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> list[TestExecution]:
        """Get test results with optional date filter."""
        results = self.executions

        if start_date:
            results = [e for e in results if e.started_at >= start_date]
        if end_date:
            results = [e for e in results if e.started_at <= end_date]

        return results


class EvidenceCollector:
    """Collect and manage compliance evidence."""

    def __init__(self):
        self.evidence: dict[str, Evidence] = {}
        self.collectors: dict[str, Callable[[], Evidence]] = {}

    def add_evidence(self, evidence: Evidence) -> None:
        """Add evidence record."""
        self.evidence[evidence.evidence_id] = evidence

    def register_collector(self, evidence_type: str, collector: Callable) -> None:
        """Register an automated evidence collector."""
        self.collectors[evidence_type] = collector

    def collect_automated(self, control_id: str, evidence_type: str) -> Optional[Evidence]:
        """Run automated evidence collection."""
        collector = self.collectors.get(evidence_type)
        if not collector:
            return None

        try:
            evidence = collector()
            evidence.control_id = control_id
            self.add_evidence(evidence)
            return evidence
        except Exception as e:
            return None

    def get_evidence_for_control(self, control_id: str) -> list[Evidence]:
        """Get all evidence for a control."""
        return [e for e in self.evidence.values() if e.control_id == control_id]

    def get_valid_evidence(self) -> list[Evidence]:
        """Get all currently valid evidence."""
        return [e for e in self.evidence.values() if e.is_valid()]

    def get_expiring_evidence(self, days: int = 30) -> list[Evidence]:
        """Get evidence expiring within given days."""
        cutoff = datetime.now() + timedelta(days=days)
        return [
            e for e in self.evidence.values()
            if e.valid_until and e.valid_until <= cutoff and e.is_valid()
        ]


class FindingTracker:
    """Track compliance findings and remediation."""

    def __init__(self):
        self.findings: dict[str, Finding] = {}

    def add_finding(self, finding: Finding) -> None:
        """Add a new finding."""
        self.findings[finding.finding_id] = finding

    def update_finding(
        self,
        finding_id: str,
        status: Optional[RemediationStatus] = None,
        notes: Optional[str] = None,
    ) -> bool:
        """Update finding status."""
        finding = self.findings.get(finding_id)
        if not finding:
            return False

        if status:
            finding.remediation_status = status
            if status == RemediationStatus.COMPLETED:
                finding.closed_date = datetime.now()

        if notes:
            finding.remediation_plan += f"\n{datetime.now().isoformat()}: {notes}"

        return True

    def get_open_findings(self) -> list[Finding]:
        """Get all open findings."""
        return [
            f for f in self.findings.values()
            if f.remediation_status not in [
                RemediationStatus.COMPLETED,
                RemediationStatus.VERIFIED,
            ]
        ]

    def get_overdue_findings(self) -> list[Finding]:
        """Get overdue findings."""
        return [f for f in self.findings.values() if f.is_overdue()]

    def get_findings_by_risk(self, risk: RiskRating) -> list[Finding]:
        """Get findings by risk rating."""
        return [f for f in self.findings.values() if f.risk_rating == risk]

    def get_findings_summary(self) -> dict[str, Any]:
        """Get findings summary statistics."""
        by_status: dict[str, int] = {}
        by_risk: dict[str, int] = {}

        for finding in self.findings.values():
            status = finding.remediation_status.value
            by_status[status] = by_status.get(status, 0) + 1

            risk = finding.risk_rating.value
            by_risk[risk] = by_risk.get(risk, 0) + 1

        return {
            "total": len(self.findings),
            "open": len(self.get_open_findings()),
            "overdue": len(self.get_overdue_findings()),
            "by_status": by_status,
            "by_risk": by_risk,
        }


class ComplianceReporter:
    """Generate compliance reports."""

    def __init__(
        self,
        control_registry: ControlRegistry,
        test_runner: TestRunner,
        evidence_collector: EvidenceCollector,
        finding_tracker: FindingTracker,
    ):
        self.controls = control_registry
        self.tests = test_runner
        self.evidence = evidence_collector
        self.findings = finding_tracker

    def generate_report(
        self,
        framework: ComplianceFramework,
        period_days: int = 90,
    ) -> ComplianceReport:
        """Generate compliance report for a framework."""
        controls = self.controls.get_controls_by_framework(framework)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=period_days)

        # Calculate control summary
        control_summary = {
            "total": len(controls),
            "implemented": 0,
            "partially_implemented": 0,
            "not_implemented": 0,
            "not_applicable": 0,
        }

        category_scores: dict[str, list[float]] = {}

        for control in controls:
            if control.status == ControlStatus.IMPLEMENTED:
                control_summary["implemented"] += 1
                score = 1.0
            elif control.status == ControlStatus.PARTIALLY_IMPLEMENTED:
                control_summary["partially_implemented"] += 1
                score = 0.5
            elif control.status == ControlStatus.NOT_APPLICABLE:
                control_summary["not_applicable"] += 1
                continue  # Skip N/A in scoring
            else:
                control_summary["not_implemented"] += 1
                score = 0.0

            if control.category not in category_scores:
                category_scores[control.category] = []
            category_scores[control.category].append(score)

        # Calculate scores
        total_applicable = (
            control_summary["implemented"] +
            control_summary["partially_implemented"] +
            control_summary["not_implemented"]
        )

        overall_score = 0.0
        if total_applicable > 0:
            overall_score = (
                control_summary["implemented"] +
                (control_summary["partially_implemented"] * 0.5)
            ) / total_applicable * 100

        category_averages = {
            cat: sum(scores) / len(scores) * 100 if scores else 0
            for cat, scores in category_scores.items()
        }

        # Get critical findings
        critical_findings = [
            f for f in self.findings.findings.values()
            if f.risk_rating in [RiskRating.CRITICAL, RiskRating.HIGH]
            and f.remediation_status not in [
                RemediationStatus.COMPLETED,
                RemediationStatus.VERIFIED,
            ]
        ]

        # Generate recommendations
        recommendations = self._generate_recommendations(
            controls, control_summary, critical_findings
        )

        return ComplianceReport(
            report_id=f"report-{framework.value}-{datetime.now().timestamp():.0f}",
            framework=framework,
            period_start=start_date,
            period_end=end_date,
            overall_score=overall_score,
            control_summary=control_summary,
            category_scores=category_averages,
            critical_findings=critical_findings,
            recommendations=recommendations,
        )

    def _generate_recommendations(
        self,
        controls: list[Control],
        summary: dict[str, int],
        critical_findings: list[Finding],
    ) -> list[str]:
        """Generate compliance recommendations."""
        recommendations = []

        # Address critical findings
        if critical_findings:
            recommendations.append(
                f"Priority: Address {len(critical_findings)} critical/high findings"
            )

        # Implementation gaps
        not_impl = summary.get("not_implemented", 0)
        if not_impl > 0:
            recommendations.append(
                f"Implement {not_impl} controls currently not in place"
            )

        # Partial implementations
        partial = summary.get("partially_implemented", 0)
        if partial > 0:
            recommendations.append(
                f"Complete implementation of {partial} partially implemented controls"
            )

        # Evidence gaps
        for control in controls:
            evidence = self.evidence.get_evidence_for_control(control.control_id)
            if control.status == ControlStatus.IMPLEMENTED and not evidence:
                recommendations.append(
                    f"Collect evidence for control {control.control_id}"
                )
                break  # Just one example

        return recommendations

    def generate_executive_summary(
        self,
        frameworks: list[ComplianceFramework],
    ) -> dict[str, Any]:
        """Generate executive summary across frameworks."""
        framework_scores = {}
        total_findings = 0
        critical_count = 0

        for framework in frameworks:
            report = self.generate_report(framework)
            framework_scores[framework.value] = {
                "score": report.overall_score,
                "controls_total": report.control_summary.get("total", 0),
                "controls_implemented": report.control_summary.get("implemented", 0),
            }
            total_findings += len(report.critical_findings)
            critical_count += len([
                f for f in report.critical_findings
                if f.risk_rating == RiskRating.CRITICAL
            ])

        overall_avg = sum(
            f["score"] for f in framework_scores.values()
        ) / len(framework_scores) if framework_scores else 0

        return {
            "generated_at": datetime.now().isoformat(),
            "overall_compliance_score": overall_avg,
            "frameworks": framework_scores,
            "total_open_findings": total_findings,
            "critical_findings": critical_count,
            "status": "compliant" if overall_avg >= 80 else "needs_attention",
        }


class ComplianceAutomationEngine:
    """Main compliance automation engine."""

    def __init__(self):
        self.control_registry = ControlRegistry()
        self.test_runner = TestRunner()
        self.evidence_collector = EvidenceCollector()
        self.finding_tracker = FindingTracker()
        self.reporter = ComplianceReporter(
            self.control_registry,
            self.test_runner,
            self.evidence_collector,
            self.finding_tracker,
        )

    def assess_control(
        self,
        control_id: str,
        status: ControlStatus,
        notes: str = "",
        owner: Optional[str] = None,
    ) -> bool:
        """Assess a control's implementation status."""
        control = self.control_registry.get_control(control_id)
        if not control:
            return False

        control.status = status
        control.implementation_notes = notes
        if owner:
            control.owner = owner
        control.last_tested = datetime.now()

        return True

    def run_compliance_check(
        self,
        framework: Optional[ComplianceFramework] = None,
    ) -> dict[str, Any]:
        """Run automated compliance checks."""
        results = {
            "started_at": datetime.now().isoformat(),
            "test_results": [],
            "new_findings": [],
        }

        # Run tests
        if framework:
            controls = self.control_registry.get_controls_by_framework(framework)
            for control in controls:
                executions = self.test_runner.run_all_tests(control.control_id)
                results["test_results"].extend([e.to_dict() for e in executions])

                # Create findings for failures
                for execution in executions:
                    if execution.result == TestResult.FAILED:
                        finding = Finding(
                            finding_id=f"finding-{execution.execution_id}",
                            control_id=execution.control_id,
                            title=f"Test failure: {execution.test_id}",
                            description=execution.output,
                            risk_rating=RiskRating.MEDIUM,
                            identified_by="automated",
                        )
                        self.finding_tracker.add_finding(finding)
                        results["new_findings"].append(finding.to_dict())
        else:
            executions = self.test_runner.run_all_tests()
            results["test_results"] = [e.to_dict() for e in executions]

        results["completed_at"] = datetime.now().isoformat()
        return results

    def get_compliance_status(
        self,
        framework: ComplianceFramework,
    ) -> dict[str, Any]:
        """Get current compliance status for a framework."""
        report = self.reporter.generate_report(framework)
        findings = self.finding_tracker.get_findings_summary()

        return {
            "framework": framework.value,
            "overall_score": report.overall_score,
            "control_summary": report.control_summary,
            "category_scores": report.category_scores,
            "findings_summary": findings,
            "status": "compliant" if report.overall_score >= 80 else "needs_attention",
        }

    def schedule_review(
        self,
        control_id: str,
        review_date: datetime,
        owner: str,
    ) -> bool:
        """Schedule a control review."""
        control = self.control_registry.get_control(control_id)
        if not control:
            return False

        control.next_review_date = review_date
        control.owner = owner
        return True

    def get_upcoming_reviews(self, days: int = 30) -> list[Control]:
        """Get controls with upcoming reviews."""
        cutoff = datetime.now() + timedelta(days=days)
        return [
            c for c in self.control_registry.controls.values()
            if c.next_review_date and c.next_review_date <= cutoff
        ]

    def export_compliance_data(self, format: str = "json") -> str:
        """Export all compliance data."""
        data = {
            "controls": [c.to_dict() for c in self.control_registry.controls.values()],
            "evidence": [e.to_dict() for e in self.evidence_collector.evidence.values()],
            "findings": [f.to_dict() for f in self.finding_tracker.findings.values()],
            "test_results": [
                e.to_dict() for e in self.test_runner.executions[-100:]
            ],
            "exported_at": datetime.now().isoformat(),
        }

        if format == "json":
            return json.dumps(data, indent=2)
        return json.dumps(data)


# Global instance
compliance_automation_engine = ComplianceAutomationEngine()
