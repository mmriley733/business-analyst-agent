"""
SOC 2 Compliance
Owner: Dev (Coder Agent)

SOC 2 Type II compliance management and evidence collection.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
import uuid

logger = logging.getLogger(__name__)


class ControlCategory(str, Enum):
    """SOC 2 Trust Service Criteria categories."""
    SECURITY = "security"  # CC1-CC9
    AVAILABILITY = "availability"  # A1
    PROCESSING_INTEGRITY = "processing_integrity"  # PI1
    CONFIDENTIALITY = "confidentiality"  # C1
    PRIVACY = "privacy"  # P1-P8


class ControlStatus(str, Enum):
    """Control status."""
    NOT_IMPLEMENTED = "not_implemented"
    PARTIALLY_IMPLEMENTED = "partially_implemented"
    IMPLEMENTED = "implemented"
    EFFECTIVE = "effective"
    NOT_APPLICABLE = "not_applicable"


class EvidenceType(str, Enum):
    """Types of evidence."""
    POLICY = "policy"
    PROCEDURE = "procedure"
    SCREENSHOT = "screenshot"
    LOG = "log"
    CONFIGURATION = "configuration"
    REPORT = "report"
    ATTESTATION = "attestation"
    INTERVIEW = "interview"


class TestResult(str, Enum):
    """Control test result."""
    PASS = "pass"
    FAIL = "fail"
    PARTIAL = "partial"
    NOT_TESTED = "not_tested"


@dataclass
class Evidence:
    """Evidence for a control."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    control_id: str = ""
    evidence_type: EvidenceType = EvidenceType.POLICY

    # Content
    title: str = ""
    description: str = ""
    file_path: str = ""
    url: str = ""
    content_hash: str = ""

    # Metadata
    collected_by: str = ""
    collected_at: datetime = field(default_factory=datetime.utcnow)
    valid_from: datetime = field(default_factory=datetime.utcnow)
    valid_until: Optional[datetime] = None

    # Verification
    verified: bool = False
    verified_by: str = ""
    verified_at: Optional[datetime] = None

    def is_valid(self) -> bool:
        """Check if evidence is still valid."""
        now = datetime.utcnow()
        if self.valid_until and now > self.valid_until:
            return False
        return True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "control_id": self.control_id,
            "evidence_type": self.evidence_type.value,
            "title": self.title,
            "collected_at": self.collected_at.isoformat(),
            "verified": self.verified,
            "is_valid": self.is_valid(),
        }


@dataclass
class ControlTest:
    """A test of control effectiveness."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    control_id: str = ""

    # Test info
    test_procedure: str = ""
    expected_result: str = ""

    # Results
    result: TestResult = TestResult.NOT_TESTED
    actual_result: str = ""
    deviations: List[str] = field(default_factory=list)

    # Tester
    tested_by: str = ""
    tested_at: Optional[datetime] = None

    # Period
    period_start: datetime = field(default_factory=datetime.utcnow)
    period_end: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "result": self.result.value,
            "tested_at": self.tested_at.isoformat() if self.tested_at else None,
            "deviation_count": len(self.deviations),
        }


@dataclass
class Control:
    """A SOC 2 control."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    reference: str = ""  # e.g., CC6.1
    category: ControlCategory = ControlCategory.SECURITY

    # Description
    title: str = ""
    description: str = ""
    criteria: str = ""

    # Implementation
    status: ControlStatus = ControlStatus.NOT_IMPLEMENTED
    implementation_notes: str = ""
    owner: str = ""

    # Evidence
    evidence: List[Evidence] = field(default_factory=list)
    required_evidence_types: List[EvidenceType] = field(default_factory=list)

    # Testing
    tests: List[ControlTest] = field(default_factory=list)
    last_test_result: TestResult = TestResult.NOT_TESTED
    last_tested: Optional[datetime] = None

    # Relationships
    related_controls: List[str] = field(default_factory=list)

    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def add_evidence(self, evidence: Evidence) -> None:
        """Add evidence to control."""
        evidence.control_id = self.id
        self.evidence.append(evidence)
        self.updated_at = datetime.utcnow()

    def add_test(self, test: ControlTest) -> None:
        """Add test result."""
        test.control_id = self.id
        self.tests.append(test)
        self.last_test_result = test.result
        self.last_tested = test.tested_at
        self.updated_at = datetime.utcnow()

    def get_evidence_coverage(self) -> float:
        """Calculate evidence coverage percentage."""
        if not self.required_evidence_types:
            return 1.0 if self.evidence else 0.0

        collected_types = {e.evidence_type for e in self.evidence if e.is_valid()}
        required = set(self.required_evidence_types)
        return len(collected_types & required) / len(required) if required else 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "reference": self.reference,
            "category": self.category.value,
            "title": self.title,
            "status": self.status.value,
            "owner": self.owner,
            "evidence_count": len(self.evidence),
            "evidence_coverage": self.get_evidence_coverage(),
            "last_test_result": self.last_test_result.value,
            "last_tested": self.last_tested.isoformat() if self.last_tested else None,
        }


@dataclass
class ComplianceReport:
    """A compliance report."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    report_type: str = "soc2_type2"

    # Period
    period_start: datetime = field(default_factory=datetime.utcnow)
    period_end: datetime = field(default_factory=datetime.utcnow)

    # Summary
    total_controls: int = 0
    implemented_controls: int = 0
    effective_controls: int = 0
    failed_controls: int = 0

    # By category
    category_summary: Dict[str, Dict[str, int]] = field(default_factory=dict)

    # Findings
    findings: List[Dict[str, Any]] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)

    # Timestamps
    generated_at: datetime = field(default_factory=datetime.utcnow)
    generated_by: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "report_type": self.report_type,
            "period_start": self.period_start.isoformat(),
            "period_end": self.period_end.isoformat(),
            "summary": {
                "total": self.total_controls,
                "implemented": self.implemented_controls,
                "effective": self.effective_controls,
                "failed": self.failed_controls,
            },
            "category_summary": self.category_summary,
            "finding_count": len(self.findings),
            "generated_at": self.generated_at.isoformat(),
        }


class SOC2Compliance:
    """
    SOC 2 Type II compliance management.

    Features:
    - Control framework
    - Evidence collection
    - Testing and monitoring
    - Report generation
    """

    def __init__(self):
        self._controls: Dict[str, Control] = {}
        self._evidence: Dict[str, Evidence] = {}
        self._reports: Dict[str, ComplianceReport] = {}
        self._evidence_collectors: Dict[str, Callable] = {}

        # Initialize standard controls
        self._init_standard_controls()

    def _init_standard_controls(self):
        """Initialize standard SOC 2 controls."""
        controls = [
            # Security (CC)
            Control(
                reference="CC1.1",
                category=ControlCategory.SECURITY,
                title="Control Environment",
                description="The entity demonstrates a commitment to integrity and ethical values.",
                required_evidence_types=[EvidenceType.POLICY, EvidenceType.ATTESTATION],
            ),
            Control(
                reference="CC1.2",
                category=ControlCategory.SECURITY,
                title="Board Oversight",
                description="The board of directors demonstrates independence and exercises oversight.",
                required_evidence_types=[EvidenceType.POLICY, EvidenceType.REPORT],
            ),
            Control(
                reference="CC2.1",
                category=ControlCategory.SECURITY,
                title="Communication and Information",
                description="Relevant information is identified and communicated.",
                required_evidence_types=[EvidenceType.POLICY, EvidenceType.PROCEDURE],
            ),
            Control(
                reference="CC3.1",
                category=ControlCategory.SECURITY,
                title="Risk Assessment",
                description="The entity specifies objectives with clarity.",
                required_evidence_types=[EvidenceType.REPORT],
            ),
            Control(
                reference="CC5.1",
                category=ControlCategory.SECURITY,
                title="Control Activities",
                description="The entity selects and develops control activities.",
                required_evidence_types=[EvidenceType.POLICY, EvidenceType.PROCEDURE],
            ),
            Control(
                reference="CC6.1",
                category=ControlCategory.SECURITY,
                title="Logical Access Security",
                description="Logical access to information assets is protected.",
                required_evidence_types=[EvidenceType.CONFIGURATION, EvidenceType.LOG],
            ),
            Control(
                reference="CC6.2",
                category=ControlCategory.SECURITY,
                title="System Component Access",
                description="Access to system components is restricted.",
                required_evidence_types=[EvidenceType.CONFIGURATION],
            ),
            Control(
                reference="CC6.6",
                category=ControlCategory.SECURITY,
                title="Boundary Protection",
                description="The entity implements boundary protection.",
                required_evidence_types=[EvidenceType.CONFIGURATION, EvidenceType.SCREENSHOT],
            ),
            Control(
                reference="CC6.7",
                category=ControlCategory.SECURITY,
                title="Data Transmission Protection",
                description="Data transmission is protected.",
                required_evidence_types=[EvidenceType.CONFIGURATION],
            ),
            Control(
                reference="CC7.1",
                category=ControlCategory.SECURITY,
                title="Detection and Monitoring",
                description="The entity monitors systems to detect anomalies.",
                required_evidence_types=[EvidenceType.LOG, EvidenceType.CONFIGURATION],
            ),
            Control(
                reference="CC7.2",
                category=ControlCategory.SECURITY,
                title="Incident Response",
                description="The entity responds to identified security incidents.",
                required_evidence_types=[EvidenceType.PROCEDURE, EvidenceType.REPORT],
            ),
            Control(
                reference="CC8.1",
                category=ControlCategory.SECURITY,
                title="Change Management",
                description="Changes to infrastructure are authorized and tested.",
                required_evidence_types=[EvidenceType.PROCEDURE, EvidenceType.LOG],
            ),

            # Availability (A)
            Control(
                reference="A1.1",
                category=ControlCategory.AVAILABILITY,
                title="Availability Requirements",
                description="Current availability commitments are maintained.",
                required_evidence_types=[EvidenceType.POLICY, EvidenceType.REPORT],
            ),
            Control(
                reference="A1.2",
                category=ControlCategory.AVAILABILITY,
                title="System Recovery",
                description="System recovery is tested periodically.",
                required_evidence_types=[EvidenceType.PROCEDURE, EvidenceType.REPORT],
            ),

            # Confidentiality (C)
            Control(
                reference="C1.1",
                category=ControlCategory.CONFIDENTIALITY,
                title="Confidential Information",
                description="Confidential information is identified and protected.",
                required_evidence_types=[EvidenceType.POLICY, EvidenceType.CONFIGURATION],
            ),
            Control(
                reference="C1.2",
                category=ControlCategory.CONFIDENTIALITY,
                title="Data Disposal",
                description="Confidential information is disposed of securely.",
                required_evidence_types=[EvidenceType.PROCEDURE, EvidenceType.LOG],
            ),

            # Privacy (P)
            Control(
                reference="P1.1",
                category=ControlCategory.PRIVACY,
                title="Privacy Notice",
                description="Privacy notice is provided to data subjects.",
                required_evidence_types=[EvidenceType.POLICY],
            ),
            Control(
                reference="P2.1",
                category=ControlCategory.PRIVACY,
                title="Consent",
                description="Consent is obtained for personal information collection.",
                required_evidence_types=[EvidenceType.PROCEDURE, EvidenceType.SCREENSHOT],
            ),
            Control(
                reference="P3.1",
                category=ControlCategory.PRIVACY,
                title="Data Collection",
                description="Personal information collection is limited.",
                required_evidence_types=[EvidenceType.POLICY, EvidenceType.CONFIGURATION],
            ),
            Control(
                reference="P4.1",
                category=ControlCategory.PRIVACY,
                title="Data Use",
                description="Personal information is used as described.",
                required_evidence_types=[EvidenceType.POLICY],
            ),
            Control(
                reference="P5.1",
                category=ControlCategory.PRIVACY,
                title="Data Retention",
                description="Personal information is retained as necessary.",
                required_evidence_types=[EvidenceType.POLICY, EvidenceType.PROCEDURE],
            ),
            Control(
                reference="P6.1",
                category=ControlCategory.PRIVACY,
                title="Data Disposal",
                description="Personal information is disposed of securely.",
                required_evidence_types=[EvidenceType.PROCEDURE],
            ),
            Control(
                reference="P7.1",
                category=ControlCategory.PRIVACY,
                title="Data Quality",
                description="Personal information is accurate and complete.",
                required_evidence_types=[EvidenceType.PROCEDURE],
            ),
            Control(
                reference="P8.1",
                category=ControlCategory.PRIVACY,
                title="Monitoring and Enforcement",
                description="Privacy policies are monitored and enforced.",
                required_evidence_types=[EvidenceType.REPORT],
            ),
        ]

        for control in controls:
            self._controls[control.id] = control

    def get_control(
        self,
        control_id: str = None,
        reference: str = None,
    ) -> Optional[Control]:
        """Get a control."""
        if control_id:
            return self._controls.get(control_id)

        if reference:
            for control in self._controls.values():
                if control.reference == reference:
                    return control
        return None

    def list_controls(
        self,
        category: ControlCategory = None,
        status: ControlStatus = None,
    ) -> List[Control]:
        """List controls."""
        controls = list(self._controls.values())

        if category:
            controls = [c for c in controls if c.category == category]
        if status:
            controls = [c for c in controls if c.status == status]

        return sorted(controls, key=lambda c: c.reference)

    async def update_control_status(
        self,
        control_id: str,
        status: ControlStatus,
        implementation_notes: str = "",
        owner: str = "",
    ) -> Optional[Control]:
        """Update control status."""
        control = self._controls.get(control_id)
        if not control:
            return None

        control.status = status
        if implementation_notes:
            control.implementation_notes = implementation_notes
        if owner:
            control.owner = owner
        control.updated_at = datetime.utcnow()

        logger.info(f"Control {control.reference} status updated to {status.value}")
        return control

    async def add_evidence(
        self,
        control_id: str,
        evidence_type: EvidenceType,
        title: str,
        description: str = "",
        file_path: str = "",
        url: str = "",
        collected_by: str = "",
    ) -> Evidence:
        """Add evidence to a control."""
        control = self._controls.get(control_id)
        if not control:
            raise ValueError("Control not found")

        evidence = Evidence(
            control_id=control_id,
            evidence_type=evidence_type,
            title=title,
            description=description,
            file_path=file_path,
            url=url,
            collected_by=collected_by,
        )

        control.add_evidence(evidence)
        self._evidence[evidence.id] = evidence

        logger.info(f"Evidence added to {control.reference}: {title}")
        return evidence

    async def verify_evidence(
        self,
        evidence_id: str,
        verified_by: str,
    ) -> Optional[Evidence]:
        """Verify evidence."""
        evidence = self._evidence.get(evidence_id)
        if not evidence:
            return None

        evidence.verified = True
        evidence.verified_by = verified_by
        evidence.verified_at = datetime.utcnow()

        return evidence

    async def test_control(
        self,
        control_id: str,
        test_procedure: str,
        expected_result: str,
        actual_result: str,
        result: TestResult,
        deviations: List[str] = None,
        tested_by: str = "",
        period_start: datetime = None,
        period_end: datetime = None,
    ) -> ControlTest:
        """Test a control."""
        control = self._controls.get(control_id)
        if not control:
            raise ValueError("Control not found")

        test = ControlTest(
            control_id=control_id,
            test_procedure=test_procedure,
            expected_result=expected_result,
            actual_result=actual_result,
            result=result,
            deviations=deviations or [],
            tested_by=tested_by,
            tested_at=datetime.utcnow(),
            period_start=period_start or datetime.utcnow() - timedelta(days=365),
            period_end=period_end or datetime.utcnow(),
        )

        control.add_test(test)

        # Update status based on test result
        if result == TestResult.PASS:
            control.status = ControlStatus.EFFECTIVE
        elif result == TestResult.FAIL:
            control.status = ControlStatus.IMPLEMENTED

        logger.info(f"Control {control.reference} tested: {result.value}")
        return test

    def register_evidence_collector(
        self,
        evidence_type: EvidenceType,
        collector: Callable,
    ) -> None:
        """Register automatic evidence collector."""
        self._evidence_collectors[evidence_type.value] = collector

    async def collect_automated_evidence(
        self,
        control_id: str,
    ) -> List[Evidence]:
        """Collect automated evidence for a control."""
        control = self._controls.get(control_id)
        if not control:
            return []

        collected = []
        for evidence_type in control.required_evidence_types:
            collector = self._evidence_collectors.get(evidence_type.value)
            if collector:
                try:
                    evidence_data = await collector(control)
                    if evidence_data:
                        evidence = await self.add_evidence(
                            control_id=control_id,
                            evidence_type=evidence_type,
                            **evidence_data,
                        )
                        collected.append(evidence)
                except Exception as e:
                    logger.error(f"Evidence collection failed: {e}")

        return collected

    async def generate_report(
        self,
        period_start: datetime,
        period_end: datetime,
        generated_by: str = "",
    ) -> ComplianceReport:
        """Generate compliance report."""
        report = ComplianceReport(
            period_start=period_start,
            period_end=period_end,
            generated_by=generated_by,
        )

        controls = list(self._controls.values())
        report.total_controls = len(controls)
        report.implemented_controls = len([c for c in controls if c.status in [
            ControlStatus.IMPLEMENTED, ControlStatus.EFFECTIVE
        ]])
        report.effective_controls = len([c for c in controls if c.status == ControlStatus.EFFECTIVE])
        report.failed_controls = len([c for c in controls if c.last_test_result == TestResult.FAIL])

        # Category summary
        for category in ControlCategory:
            cat_controls = [c for c in controls if c.category == category]
            report.category_summary[category.value] = {
                "total": len(cat_controls),
                "implemented": len([c for c in cat_controls if c.status in [
                    ControlStatus.IMPLEMENTED, ControlStatus.EFFECTIVE
                ]]),
                "effective": len([c for c in cat_controls if c.status == ControlStatus.EFFECTIVE]),
            }

        # Add findings for failed/missing controls
        for control in controls:
            if control.status == ControlStatus.NOT_IMPLEMENTED:
                report.findings.append({
                    "control": control.reference,
                    "type": "not_implemented",
                    "description": f"Control {control.reference} has not been implemented",
                })
            elif control.last_test_result == TestResult.FAIL:
                report.findings.append({
                    "control": control.reference,
                    "type": "test_failure",
                    "description": f"Control {control.reference} failed testing",
                })
            elif control.get_evidence_coverage() < 1.0:
                report.findings.append({
                    "control": control.reference,
                    "type": "incomplete_evidence",
                    "description": f"Control {control.reference} has incomplete evidence",
                })

        # Add recommendations
        if report.failed_controls > 0:
            report.recommendations.append(
                "Address control test failures and re-test affected controls"
            )
        if report.implemented_controls < report.total_controls:
            report.recommendations.append(
                "Prioritize implementation of remaining controls"
            )

        self._reports[report.id] = report
        logger.info(f"Compliance report generated: {report.id}")

        return report

    def get_compliance_score(self) -> float:
        """Calculate overall compliance score."""
        controls = list(self._controls.values())
        if not controls:
            return 0.0

        effective = len([c for c in controls if c.status == ControlStatus.EFFECTIVE])
        return effective / len(controls)

    def get_stats(self) -> Dict[str, Any]:
        """Get compliance statistics."""
        controls = list(self._controls.values())

        return {
            "total_controls": len(controls),
            "by_status": {
                status.value: len([c for c in controls if c.status == status])
                for status in ControlStatus
            },
            "by_category": {
                cat.value: len([c for c in controls if c.category == cat])
                for cat in ControlCategory
            },
            "total_evidence": len(self._evidence),
            "compliance_score": self.get_compliance_score(),
            "reports_generated": len(self._reports),
        }
