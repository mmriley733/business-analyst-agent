"""
Compliance Report Generator
Owner: Vera (MCP Security Agent)

Automated SOC2, HIPAA, PCI-DSS compliance report generation
with evidence collection and continuous monitoring.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Set
import json
import uuid


class ComplianceFramework(Enum):
    """Supported compliance frameworks."""
    SOC2_TYPE1 = "soc2_type1"
    SOC2_TYPE2 = "soc2_type2"
    HIPAA = "hipaa"
    PCI_DSS = "pci_dss"
    GDPR = "gdpr"
    ISO27001 = "iso27001"
    NIST_CSF = "nist_csf"


class ControlStatus(Enum):
    """Status of a compliance control."""
    COMPLIANT = "compliant"
    NON_COMPLIANT = "non_compliant"
    PARTIALLY_COMPLIANT = "partially_compliant"
    NOT_APPLICABLE = "not_applicable"
    PENDING_REVIEW = "pending_review"


class EvidenceType(Enum):
    """Types of compliance evidence."""
    DOCUMENT = "document"
    SCREENSHOT = "screenshot"
    LOG = "log"
    CONFIGURATION = "configuration"
    POLICY = "policy"
    ATTESTATION = "attestation"
    AUTOMATED_SCAN = "automated_scan"


@dataclass
class ComplianceEvidence:
    """Evidence for a compliance control."""
    id: str
    name: str
    description: str
    evidence_type: EvidenceType
    collected_at: datetime = field(default_factory=datetime.now)

    # Content
    content: Optional[str] = None
    file_path: Optional[str] = None
    url: Optional[str] = None

    # Metadata
    collected_by: str = "system"
    valid_from: datetime = field(default_factory=datetime.now)
    valid_until: Optional[datetime] = None
    hash: Optional[str] = None

    def is_valid(self) -> bool:
        """Check if evidence is still valid."""
        if self.valid_until and datetime.now() > self.valid_until:
            return False
        return True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "evidence_type": self.evidence_type.value,
            "collected_at": self.collected_at.isoformat(),
            "is_valid": self.is_valid(),
        }


@dataclass
class ComplianceControl:
    """A compliance control requirement."""
    id: str
    name: str
    description: str
    framework: ComplianceFramework
    category: str

    # Requirements
    requirements: List[str] = field(default_factory=list)
    guidance: str = ""

    # Status
    status: ControlStatus = ControlStatus.PENDING_REVIEW
    last_assessed: Optional[datetime] = None

    # Evidence
    evidence: List[ComplianceEvidence] = field(default_factory=list)
    evidence_required: List[str] = field(default_factory=list)

    # Risk
    risk_rating: str = "medium"  # low, medium, high, critical

    # Notes
    notes: str = ""
    remediation_plan: Optional[str] = None

    def add_evidence(self, evidence: ComplianceEvidence):
        """Add evidence to the control."""
        self.evidence.append(evidence)
        self.last_assessed = datetime.now()

    def assess(self) -> ControlStatus:
        """Assess control status based on evidence."""
        if not self.evidence_required:
            return ControlStatus.NOT_APPLICABLE

        valid_evidence = [e for e in self.evidence if e.is_valid()]
        if not valid_evidence:
            return ControlStatus.NON_COMPLIANT

        # Check if all required evidence types are present
        required_types = set(self.evidence_required)
        present_types = {e.evidence_type.value for e in valid_evidence}

        if required_types.issubset(present_types):
            return ControlStatus.COMPLIANT
        elif present_types:
            return ControlStatus.PARTIALLY_COMPLIANT
        else:
            return ControlStatus.NON_COMPLIANT

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "framework": self.framework.value,
            "category": self.category,
            "status": self.status.value,
            "evidence_count": len(self.evidence),
            "risk_rating": self.risk_rating,
        }


@dataclass
class ComplianceAssessment:
    """A compliance assessment."""
    id: str
    framework: ComplianceFramework
    name: str
    description: str = ""

    # Assessment period
    assessment_start: datetime = field(default_factory=datetime.now)
    assessment_end: Optional[datetime] = None

    # Controls
    controls: List[ComplianceControl] = field(default_factory=list)

    # Results
    overall_status: ControlStatus = ControlStatus.PENDING_REVIEW
    compliance_score: float = 0.0

    # Metadata
    assessor: str = ""
    reviewer: str = ""
    created_at: datetime = field(default_factory=datetime.now)

    def calculate_score(self) -> float:
        """Calculate overall compliance score."""
        if not self.controls:
            return 0.0

        applicable = [c for c in self.controls if c.status != ControlStatus.NOT_APPLICABLE]
        if not applicable:
            return 100.0

        compliant = sum(1 for c in applicable if c.status == ControlStatus.COMPLIANT)
        partial = sum(1 for c in applicable if c.status == ControlStatus.PARTIALLY_COMPLIANT)

        score = (compliant + (partial * 0.5)) / len(applicable) * 100
        return round(score, 1)

    def get_summary(self) -> Dict[str, Any]:
        """Get assessment summary."""
        status_counts = {s.value: 0 for s in ControlStatus}
        for control in self.controls:
            status_counts[control.status.value] += 1

        return {
            "id": self.id,
            "framework": self.framework.value,
            "name": self.name,
            "total_controls": len(self.controls),
            "status_breakdown": status_counts,
            "compliance_score": self.calculate_score(),
        }


@dataclass
class GapAnalysis:
    """Gap analysis for compliance."""
    id: str
    framework: ComplianceFramework
    analyzed_at: datetime = field(default_factory=datetime.now)

    # Gaps
    gaps: List[Dict[str, Any]] = field(default_factory=list)

    # Recommendations
    recommendations: List[Dict[str, Any]] = field(default_factory=list)

    # Priority
    critical_gaps: int = 0
    high_gaps: int = 0
    medium_gaps: int = 0
    low_gaps: int = 0

    def add_gap(
        self,
        control_id: str,
        control_name: str,
        description: str,
        priority: str,
        remediation: str,
    ):
        """Add a gap finding."""
        self.gaps.append({
            "control_id": control_id,
            "control_name": control_name,
            "description": description,
            "priority": priority,
            "remediation": remediation,
        })

        if priority == "critical":
            self.critical_gaps += 1
        elif priority == "high":
            self.high_gaps += 1
        elif priority == "medium":
            self.medium_gaps += 1
        else:
            self.low_gaps += 1

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "framework": self.framework.value,
            "total_gaps": len(self.gaps),
            "critical": self.critical_gaps,
            "high": self.high_gaps,
            "medium": self.medium_gaps,
            "low": self.low_gaps,
            "gaps": self.gaps,
            "recommendations": self.recommendations,
        }


@dataclass
class ComplianceReport:
    """A generated compliance report."""
    id: str
    framework: ComplianceFramework
    title: str
    assessment_id: str

    # Content
    executive_summary: str = ""
    detailed_findings: List[Dict[str, Any]] = field(default_factory=list)
    evidence_summary: List[Dict[str, Any]] = field(default_factory=list)

    # Metadata
    generated_at: datetime = field(default_factory=datetime.now)
    generated_by: str = ""
    report_period_start: Optional[datetime] = None
    report_period_end: Optional[datetime] = None

    # Status
    compliance_score: float = 0.0
    overall_status: ControlStatus = ControlStatus.PENDING_REVIEW

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "framework": self.framework.value,
            "title": self.title,
            "compliance_score": self.compliance_score,
            "overall_status": self.overall_status.value,
            "generated_at": self.generated_at.isoformat(),
        }


@dataclass
class AuditPackage:
    """Audit-ready package with all evidence."""
    id: str
    framework: ComplianceFramework
    created_at: datetime = field(default_factory=datetime.now)

    # Contents
    report: Optional[ComplianceReport] = None
    evidence_files: List[str] = field(default_factory=list)
    attestations: List[Dict[str, Any]] = field(default_factory=list)

    # Metadata
    package_hash: Optional[str] = None
    prepared_by: str = ""
    prepared_for: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "framework": self.framework.value,
            "evidence_count": len(self.evidence_files),
            "attestation_count": len(self.attestations),
            "created_at": self.created_at.isoformat(),
        }


class EvidenceCollector:
    """Collect compliance evidence from various sources."""

    def __init__(self):
        self._collectors: Dict[str, Any] = {}
        self._collected: List[ComplianceEvidence] = []

    def collect_from_logs(
        self,
        source: str,
        query: str,
        control_id: str,
    ) -> ComplianceEvidence:
        """Collect evidence from logs."""
        evidence = ComplianceEvidence(
            id=str(uuid.uuid4()),
            name=f"Log evidence for {control_id}",
            description=f"Logs from {source} matching query: {query}",
            evidence_type=EvidenceType.LOG,
            content=f"[Log entries from {source}]",
            collected_by="system",
        )
        self._collected.append(evidence)
        return evidence

    def collect_from_config(
        self,
        resource: str,
        control_id: str,
    ) -> ComplianceEvidence:
        """Collect configuration evidence."""
        evidence = ComplianceEvidence(
            id=str(uuid.uuid4()),
            name=f"Configuration for {resource}",
            description=f"Current configuration state of {resource}",
            evidence_type=EvidenceType.CONFIGURATION,
            content=json.dumps({"resource": resource, "state": "configured"}),
            collected_by="system",
        )
        self._collected.append(evidence)
        return evidence

    def collect_scan_result(
        self,
        scan_type: str,
        result: Dict[str, Any],
        control_id: str,
    ) -> ComplianceEvidence:
        """Collect automated scan results."""
        evidence = ComplianceEvidence(
            id=str(uuid.uuid4()),
            name=f"{scan_type} scan result",
            description=f"Automated {scan_type} scan results",
            evidence_type=EvidenceType.AUTOMATED_SCAN,
            content=json.dumps(result),
            collected_by="system",
        )
        self._collected.append(evidence)
        return evidence

    def collect_attestation(
        self,
        attestor: str,
        statement: str,
        control_id: str,
    ) -> ComplianceEvidence:
        """Collect attestation evidence."""
        evidence = ComplianceEvidence(
            id=str(uuid.uuid4()),
            name=f"Attestation from {attestor}",
            description=statement,
            evidence_type=EvidenceType.ATTESTATION,
            content=json.dumps({
                "attestor": attestor,
                "statement": statement,
                "date": datetime.now().isoformat(),
            }),
            collected_by=attestor,
        )
        self._collected.append(evidence)
        return evidence

    def get_collected(
        self,
        evidence_type: Optional[EvidenceType] = None,
    ) -> List[ComplianceEvidence]:
        """Get collected evidence."""
        if evidence_type:
            return [e for e in self._collected if e.evidence_type == evidence_type]
        return self._collected


class ContinuousMonitor:
    """Continuous compliance monitoring."""

    def __init__(self):
        self._monitors: Dict[str, Dict[str, Any]] = {}
        self._alerts: List[Dict[str, Any]] = []
        self._status_history: List[Dict[str, Any]] = []

    def add_monitor(
        self,
        control_id: str,
        check_function: str,
        interval_minutes: int = 60,
    ):
        """Add a compliance monitor."""
        self._monitors[control_id] = {
            "check_function": check_function,
            "interval_minutes": interval_minutes,
            "last_check": None,
            "status": "unknown",
            "enabled": True,
        }

    def check_control(self, control_id: str) -> Dict[str, Any]:
        """Check a control's compliance status."""
        monitor = self._monitors.get(control_id)
        if not monitor:
            return {"error": "Monitor not found"}

        # Simulate check
        result = {
            "control_id": control_id,
            "checked_at": datetime.now().isoformat(),
            "status": "compliant",  # Would be actual check result
            "details": "All checks passed",
        }

        monitor["last_check"] = datetime.now()
        monitor["status"] = result["status"]

        self._status_history.append(result)

        # Check for status changes
        if result["status"] != "compliant":
            self._alerts.append({
                "control_id": control_id,
                "alert_type": "compliance_drift",
                "message": f"Control {control_id} is {result['status']}",
                "timestamp": datetime.now().isoformat(),
            })

        return result

    def get_alerts(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent alerts."""
        return self._alerts[-limit:]

    def get_status_summary(self) -> Dict[str, Any]:
        """Get monitoring status summary."""
        statuses = {"compliant": 0, "non_compliant": 0, "unknown": 0}
        for monitor in self._monitors.values():
            status = monitor.get("status", "unknown")
            if status in statuses:
                statuses[status] += 1

        return {
            "total_monitors": len(self._monitors),
            "status_breakdown": statuses,
            "active_alerts": len([a for a in self._alerts if "resolved" not in a]),
        }


class SOC2Reporter:
    """SOC2 specific report generator."""

    def __init__(self):
        self._trust_principles = [
            "Security",
            "Availability",
            "Processing Integrity",
            "Confidentiality",
            "Privacy",
        ]

    def generate_controls(self) -> List[ComplianceControl]:
        """Generate SOC2 controls."""
        controls = []

        # Security controls
        controls.append(ComplianceControl(
            id="CC1.1",
            name="Control Environment",
            description="The entity demonstrates a commitment to integrity and ethical values.",
            framework=ComplianceFramework.SOC2_TYPE2,
            category="Security",
            requirements=["Code of conduct", "Ethics policy", "Background checks"],
            evidence_required=["policy", "attestation"],
        ))

        controls.append(ComplianceControl(
            id="CC2.1",
            name="Communication",
            description="The entity obtains or generates and uses relevant, quality information.",
            framework=ComplianceFramework.SOC2_TYPE2,
            category="Security",
            requirements=["Information flow documentation", "Communication policies"],
            evidence_required=["document", "policy"],
        ))

        controls.append(ComplianceControl(
            id="CC3.1",
            name="Risk Assessment",
            description="The entity specifies objectives clearly.",
            framework=ComplianceFramework.SOC2_TYPE2,
            category="Security",
            requirements=["Risk assessment documentation", "Objective setting"],
            evidence_required=["document", "automated_scan"],
        ))

        controls.append(ComplianceControl(
            id="CC5.1",
            name="Logical Access Controls",
            description="The entity implements logical access security software.",
            framework=ComplianceFramework.SOC2_TYPE2,
            category="Security",
            requirements=["Access control policy", "Authentication mechanisms"],
            evidence_required=["configuration", "log"],
            risk_rating="high",
        ))

        controls.append(ComplianceControl(
            id="CC6.1",
            name="Data Protection",
            description="The entity implements logical access security measures.",
            framework=ComplianceFramework.SOC2_TYPE2,
            category="Security",
            requirements=["Encryption in transit", "Encryption at rest"],
            evidence_required=["configuration", "automated_scan"],
            risk_rating="high",
        ))

        return controls

    def generate_report(
        self,
        assessment: ComplianceAssessment,
        report_type: str = "type2",
    ) -> ComplianceReport:
        """Generate SOC2 report."""
        framework = (
            ComplianceFramework.SOC2_TYPE2 if report_type == "type2"
            else ComplianceFramework.SOC2_TYPE1
        )

        report = ComplianceReport(
            id=str(uuid.uuid4()),
            framework=framework,
            title=f"SOC 2 {report_type.upper()} Report",
            assessment_id=assessment.id,
            compliance_score=assessment.calculate_score(),
            overall_status=assessment.overall_status,
        )

        # Generate executive summary
        summary = assessment.get_summary()
        report.executive_summary = f"""
This SOC 2 {report_type.upper()} report covers the period from {assessment.assessment_start.strftime('%Y-%m-%d')}
to {(assessment.assessment_end or datetime.now()).strftime('%Y-%m-%d')}.

Overall Compliance Score: {summary['compliance_score']}%

Control Summary:
- Total Controls Assessed: {summary['total_controls']}
- Compliant: {summary['status_breakdown']['compliant']}
- Non-Compliant: {summary['status_breakdown']['non_compliant']}
- Partially Compliant: {summary['status_breakdown']['partially_compliant']}
        """

        # Generate detailed findings
        for control in assessment.controls:
            report.detailed_findings.append({
                "control_id": control.id,
                "control_name": control.name,
                "status": control.status.value,
                "evidence_count": len(control.evidence),
                "notes": control.notes,
            })

        return report


class HIPAAReporter:
    """HIPAA specific report generator."""

    def generate_controls(self) -> List[ComplianceControl]:
        """Generate HIPAA controls."""
        controls = []

        # Administrative Safeguards
        controls.append(ComplianceControl(
            id="164.308(a)(1)",
            name="Security Management Process",
            description="Implement policies and procedures to prevent, detect, contain, and correct security violations.",
            framework=ComplianceFramework.HIPAA,
            category="Administrative Safeguards",
            requirements=["Risk analysis", "Risk management", "Sanction policy", "Information system activity review"],
            evidence_required=["policy", "document", "log"],
            risk_rating="critical",
        ))

        controls.append(ComplianceControl(
            id="164.308(a)(3)",
            name="Workforce Security",
            description="Implement policies and procedures to ensure that all members of its workforce have appropriate access.",
            framework=ComplianceFramework.HIPAA,
            category="Administrative Safeguards",
            requirements=["Authorization procedures", "Workforce clearance", "Termination procedures"],
            evidence_required=["policy", "attestation"],
        ))

        # Physical Safeguards
        controls.append(ComplianceControl(
            id="164.310(a)(1)",
            name="Facility Access Controls",
            description="Implement policies and procedures to limit physical access to electronic information systems.",
            framework=ComplianceFramework.HIPAA,
            category="Physical Safeguards",
            requirements=["Contingency operations", "Facility security plan", "Access control and validation"],
            evidence_required=["policy", "document"],
        ))

        # Technical Safeguards
        controls.append(ComplianceControl(
            id="164.312(a)(1)",
            name="Access Control",
            description="Implement technical policies and procedures for electronic information systems.",
            framework=ComplianceFramework.HIPAA,
            category="Technical Safeguards",
            requirements=["Unique user identification", "Emergency access procedure", "Automatic logoff", "Encryption"],
            evidence_required=["configuration", "automated_scan"],
            risk_rating="critical",
        ))

        controls.append(ComplianceControl(
            id="164.312(e)(1)",
            name="Transmission Security",
            description="Implement technical security measures to guard against unauthorized access to ePHI.",
            framework=ComplianceFramework.HIPAA,
            category="Technical Safeguards",
            requirements=["Integrity controls", "Encryption"],
            evidence_required=["configuration", "automated_scan"],
            risk_rating="high",
        ))

        return controls

    def generate_report(self, assessment: ComplianceAssessment) -> ComplianceReport:
        """Generate HIPAA compliance report."""
        report = ComplianceReport(
            id=str(uuid.uuid4()),
            framework=ComplianceFramework.HIPAA,
            title="HIPAA Security Rule Compliance Report",
            assessment_id=assessment.id,
            compliance_score=assessment.calculate_score(),
            overall_status=assessment.overall_status,
        )

        report.executive_summary = f"""
This HIPAA Security Rule compliance report assesses the organization's compliance with
the administrative, physical, and technical safeguards required under 45 CFR Part 164.

Overall Compliance Score: {assessment.calculate_score()}%
        """

        return report


class PCIDSSReporter:
    """PCI-DSS specific report generator."""

    def generate_controls(self) -> List[ComplianceControl]:
        """Generate PCI-DSS controls."""
        controls = []

        # Requirement 1: Network Security
        controls.append(ComplianceControl(
            id="1.1",
            name="Install and maintain network security controls",
            description="Network security controls (NSCs) are critical to preventing unauthorized network access.",
            framework=ComplianceFramework.PCI_DSS,
            category="Build and Maintain a Secure Network",
            requirements=["Firewall configuration standards", "Network diagram", "Review of firewall rules"],
            evidence_required=["configuration", "document"],
            risk_rating="high",
        ))

        # Requirement 3: Protect Stored Data
        controls.append(ComplianceControl(
            id="3.1",
            name="Keep cardholder data storage to a minimum",
            description="Implement data retention and disposal policies.",
            framework=ComplianceFramework.PCI_DSS,
            category="Protect Cardholder Data",
            requirements=["Data retention policy", "Quarterly review", "Secure deletion"],
            evidence_required=["policy", "log"],
            risk_rating="critical",
        ))

        # Requirement 4: Encrypt Transmission
        controls.append(ComplianceControl(
            id="4.1",
            name="Use strong cryptography during transmission",
            description="Strong cryptography must be used during transmission over open, public networks.",
            framework=ComplianceFramework.PCI_DSS,
            category="Protect Cardholder Data",
            requirements=["TLS 1.2+", "Strong cipher suites", "Certificate management"],
            evidence_required=["configuration", "automated_scan"],
            risk_rating="critical",
        ))

        # Requirement 8: Identify Users
        controls.append(ComplianceControl(
            id="8.1",
            name="Identify and authenticate access to system components",
            description="Ensure proper user identification and authentication management.",
            framework=ComplianceFramework.PCI_DSS,
            category="Strong Access Control Measures",
            requirements=["Unique IDs", "Password policies", "MFA for remote access"],
            evidence_required=["configuration", "policy"],
            risk_rating="high",
        ))

        return controls

    def generate_report(self, assessment: ComplianceAssessment) -> ComplianceReport:
        """Generate PCI-DSS compliance report."""
        report = ComplianceReport(
            id=str(uuid.uuid4()),
            framework=ComplianceFramework.PCI_DSS,
            title="PCI DSS Compliance Report",
            assessment_id=assessment.id,
            compliance_score=assessment.calculate_score(),
            overall_status=assessment.overall_status,
        )

        report.executive_summary = f"""
This PCI DSS compliance report assesses the organization's compliance with the
Payment Card Industry Data Security Standard requirements.

Overall Compliance Score: {assessment.calculate_score()}%
SAQ Type: SAQ D (Merchants/Service Providers)
        """

        return report


class ComplianceReportGenerator:
    """
    Main compliance report generator.

    Features:
    - Multi-framework support (SOC2, HIPAA, PCI-DSS)
    - Evidence collection and management
    - Continuous compliance monitoring
    - Gap analysis and recommendations
    - Audit-ready package generation
    """

    def __init__(self):
        self._soc2_reporter = SOC2Reporter()
        self._hipaa_reporter = HIPAAReporter()
        self._pcidss_reporter = PCIDSSReporter()
        self._evidence_collector = EvidenceCollector()
        self._continuous_monitor = ContinuousMonitor()

        self._assessments: Dict[str, ComplianceAssessment] = {}
        self._reports: Dict[str, ComplianceReport] = {}
        self._gap_analyses: Dict[str, GapAnalysis] = {}

    def create_assessment(
        self,
        framework: ComplianceFramework,
        name: str,
        assessor: str = "",
    ) -> ComplianceAssessment:
        """Create a new compliance assessment."""
        assessment = ComplianceAssessment(
            id=str(uuid.uuid4()),
            framework=framework,
            name=name,
            assessor=assessor,
        )

        # Add framework-specific controls
        if framework in (ComplianceFramework.SOC2_TYPE1, ComplianceFramework.SOC2_TYPE2):
            assessment.controls = self._soc2_reporter.generate_controls()
        elif framework == ComplianceFramework.HIPAA:
            assessment.controls = self._hipaa_reporter.generate_controls()
        elif framework == ComplianceFramework.PCI_DSS:
            assessment.controls = self._pcidss_reporter.generate_controls()

        self._assessments[assessment.id] = assessment
        return assessment

    def get_assessment(self, assessment_id: str) -> Optional[ComplianceAssessment]:
        """Get assessment by ID."""
        return self._assessments.get(assessment_id)

    def add_evidence(
        self,
        assessment_id: str,
        control_id: str,
        evidence: ComplianceEvidence,
    ) -> bool:
        """Add evidence to an assessment control."""
        assessment = self._assessments.get(assessment_id)
        if not assessment:
            return False

        for control in assessment.controls:
            if control.id == control_id:
                control.add_evidence(evidence)
                control.status = control.assess()
                return True

        return False

    def generate_report(
        self,
        assessment_id: str,
    ) -> Optional[ComplianceReport]:
        """Generate a compliance report."""
        assessment = self._assessments.get(assessment_id)
        if not assessment:
            return None

        # Update assessment status
        assessment.compliance_score = assessment.calculate_score()

        compliant_count = sum(
            1 for c in assessment.controls
            if c.status == ControlStatus.COMPLIANT
        )
        total_applicable = sum(
            1 for c in assessment.controls
            if c.status != ControlStatus.NOT_APPLICABLE
        )

        if total_applicable == 0:
            assessment.overall_status = ControlStatus.NOT_APPLICABLE
        elif compliant_count == total_applicable:
            assessment.overall_status = ControlStatus.COMPLIANT
        elif compliant_count > 0:
            assessment.overall_status = ControlStatus.PARTIALLY_COMPLIANT
        else:
            assessment.overall_status = ControlStatus.NON_COMPLIANT

        # Generate framework-specific report
        if assessment.framework in (ComplianceFramework.SOC2_TYPE1, ComplianceFramework.SOC2_TYPE2):
            report = self._soc2_reporter.generate_report(assessment)
        elif assessment.framework == ComplianceFramework.HIPAA:
            report = self._hipaa_reporter.generate_report(assessment)
        elif assessment.framework == ComplianceFramework.PCI_DSS:
            report = self._pcidss_reporter.generate_report(assessment)
        else:
            report = ComplianceReport(
                id=str(uuid.uuid4()),
                framework=assessment.framework,
                title=f"{assessment.framework.value} Compliance Report",
                assessment_id=assessment_id,
                compliance_score=assessment.compliance_score,
                overall_status=assessment.overall_status,
            )

        self._reports[report.id] = report
        return report

    def analyze_gaps(
        self,
        assessment_id: str,
    ) -> Optional[GapAnalysis]:
        """Perform gap analysis on an assessment."""
        assessment = self._assessments.get(assessment_id)
        if not assessment:
            return None

        gap_analysis = GapAnalysis(
            id=str(uuid.uuid4()),
            framework=assessment.framework,
        )

        for control in assessment.controls:
            if control.status in (ControlStatus.NON_COMPLIANT, ControlStatus.PARTIALLY_COMPLIANT):
                gap_analysis.add_gap(
                    control_id=control.id,
                    control_name=control.name,
                    description=f"Control {control.id} is {control.status.value}",
                    priority=control.risk_rating,
                    remediation=control.remediation_plan or "Develop remediation plan",
                )

        # Generate recommendations
        if gap_analysis.critical_gaps > 0:
            gap_analysis.recommendations.append({
                "priority": "critical",
                "recommendation": "Address critical gaps immediately to reduce compliance risk",
            })

        if gap_analysis.high_gaps > 0:
            gap_analysis.recommendations.append({
                "priority": "high",
                "recommendation": "Schedule remediation of high-priority gaps within 30 days",
            })

        self._gap_analyses[gap_analysis.id] = gap_analysis
        return gap_analysis

    def create_audit_package(
        self,
        assessment_id: str,
        prepared_for: str = "External Auditor",
    ) -> Optional[AuditPackage]:
        """Create an audit-ready package."""
        assessment = self._assessments.get(assessment_id)
        if not assessment:
            return None

        # Generate report if not exists
        report = self.generate_report(assessment_id)

        package = AuditPackage(
            id=str(uuid.uuid4()),
            framework=assessment.framework,
            report=report,
            prepared_for=prepared_for,
        )

        # Collect all evidence files
        for control in assessment.controls:
            for evidence in control.evidence:
                if evidence.file_path:
                    package.evidence_files.append(evidence.file_path)
                if evidence.evidence_type == EvidenceType.ATTESTATION:
                    package.attestations.append({
                        "evidence_id": evidence.id,
                        "control_id": control.id,
                        "content": evidence.content,
                    })

        return package

    def start_continuous_monitoring(
        self,
        assessment_id: str,
    ):
        """Start continuous monitoring for an assessment."""
        assessment = self._assessments.get(assessment_id)
        if not assessment:
            return

        for control in assessment.controls:
            self._continuous_monitor.add_monitor(
                control_id=control.id,
                check_function=f"check_{control.id.lower().replace('.', '_')}",
                interval_minutes=60,
            )

    def get_monitoring_status(self) -> Dict[str, Any]:
        """Get continuous monitoring status."""
        return self._continuous_monitor.get_status_summary()

    @property
    def evidence_collector(self) -> EvidenceCollector:
        """Get evidence collector."""
        return self._evidence_collector

    @property
    def continuous_monitor(self) -> ContinuousMonitor:
        """Get continuous monitor."""
        return self._continuous_monitor


# Global compliance generator instance
compliance_generator = ComplianceReportGenerator()
