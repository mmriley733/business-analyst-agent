"""
GDPR Compliance Engine

Automated GDPR compliance including data subject requests,
processing activities, and legal basis management.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable, Awaitable
from enum import Enum
from datetime import datetime, timedelta
import uuid
import json


class LegalBasis(Enum):
    """GDPR legal basis for processing."""
    CONSENT = "consent"
    CONTRACT = "contract"
    LEGAL_OBLIGATION = "legal_obligation"
    VITAL_INTERESTS = "vital_interests"
    PUBLIC_TASK = "public_task"
    LEGITIMATE_INTERESTS = "legitimate_interests"


class RequestType(Enum):
    """Data subject request types."""
    ACCESS = "access"                    # Right to access (Art. 15)
    RECTIFICATION = "rectification"      # Right to rectification (Art. 16)
    ERASURE = "erasure"                  # Right to erasure (Art. 17)
    RESTRICTION = "restriction"          # Right to restriction (Art. 18)
    PORTABILITY = "portability"          # Right to data portability (Art. 20)
    OBJECTION = "objection"              # Right to object (Art. 21)
    AUTOMATED_DECISION = "automated"     # Rights related to automated decision-making (Art. 22)


class RequestStatus(Enum):
    """Request processing status."""
    RECEIVED = "received"
    IDENTITY_VERIFICATION = "identity_verification"
    IN_PROGRESS = "in_progress"
    PENDING_APPROVAL = "pending_approval"
    COMPLETED = "completed"
    REJECTED = "rejected"
    EXTENDED = "extended"


class DataCategory(Enum):
    """Categories of personal data."""
    BASIC_IDENTITY = "basic_identity"
    CONTACT = "contact"
    FINANCIAL = "financial"
    EMPLOYMENT = "employment"
    HEALTH = "health"
    BIOMETRIC = "biometric"
    GENETIC = "genetic"
    POLITICAL = "political"
    RELIGIOUS = "religious"
    SEXUAL_ORIENTATION = "sexual_orientation"
    CRIMINAL = "criminal"
    LOCATION = "location"
    BEHAVIORAL = "behavioral"
    TECHNICAL = "technical"


@dataclass
class DataSubjectRequest:
    """GDPR data subject request."""
    id: str
    request_type: RequestType
    subject_id: str  # Data subject identifier
    subject_email: str
    status: RequestStatus = RequestStatus.RECEIVED
    received_at: datetime = field(default_factory=datetime.now)
    deadline: datetime = field(default_factory=lambda: datetime.now() + timedelta(days=30))
    completed_at: Optional[datetime] = None
    details: Dict[str, Any] = field(default_factory=dict)
    verification_method: Optional[str] = None
    verified_at: Optional[datetime] = None
    processing_notes: List[str] = field(default_factory=list)
    response_data: Optional[Dict[str, Any]] = None
    rejection_reason: Optional[str] = None

    def is_overdue(self) -> bool:
        """Check if request is overdue."""
        if self.status in [RequestStatus.COMPLETED, RequestStatus.REJECTED]:
            return False
        return datetime.now() > self.deadline

    def days_remaining(self) -> int:
        """Get days remaining until deadline."""
        return max(0, (self.deadline - datetime.now()).days)

    def extend_deadline(self, days: int, reason: str) -> None:
        """Extend deadline (max 2 months per GDPR)."""
        max_extension = timedelta(days=60)
        new_deadline = self.deadline + timedelta(days=days)

        if new_deadline - self.received_at > timedelta(days=90):  # Original 30 + max 60
            raise ValueError("Cannot extend beyond 90 days from receipt")

        self.deadline = new_deadline
        self.status = RequestStatus.EXTENDED
        self.processing_notes.append(f"Deadline extended by {days} days: {reason}")

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "request_type": self.request_type.value,
            "subject_id": self.subject_id,
            "subject_email": self.subject_email,
            "status": self.status.value,
            "received_at": self.received_at.isoformat(),
            "deadline": self.deadline.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "days_remaining": self.days_remaining(),
            "is_overdue": self.is_overdue()
        }


@dataclass
class ProcessingActivity:
    """Record of processing activity (ROPA)."""
    id: str
    name: str
    description: str
    purposes: List[str]
    legal_basis: LegalBasis
    data_categories: List[DataCategory]
    data_subjects: List[str]  # Categories of data subjects
    recipients: List[str]     # Categories of recipients
    retention_period: str     # e.g., "2 years", "until contract end"
    controller_name: str
    controller_contact: str
    processor_name: Optional[str] = None
    processor_contact: Optional[str] = None
    third_country_transfers: List[Dict[str, str]] = field(default_factory=list)
    safeguards: List[str] = field(default_factory=list)
    technical_measures: List[str] = field(default_factory=list)
    organizational_measures: List[str] = field(default_factory=list)
    dpia_required: bool = False
    dpia_conducted: bool = False
    dpia_date: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def requires_dpia(self) -> bool:
        """Determine if DPIA is required."""
        sensitive_categories = [
            DataCategory.HEALTH,
            DataCategory.BIOMETRIC,
            DataCategory.GENETIC,
            DataCategory.POLITICAL,
            DataCategory.RELIGIOUS,
            DataCategory.SEXUAL_ORIENTATION,
            DataCategory.CRIMINAL
        ]

        # Check for sensitive data
        has_sensitive = any(cat in sensitive_categories for cat in self.data_categories)

        # Check for large scale processing
        large_scale = "large scale" in self.description.lower()

        # Check for systematic monitoring
        systematic = "systematic" in self.description.lower() or "monitoring" in self.description.lower()

        return has_sensitive or large_scale or systematic

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "purposes": self.purposes,
            "legal_basis": self.legal_basis.value,
            "data_categories": [dc.value for dc in self.data_categories],
            "data_subjects": self.data_subjects,
            "recipients": self.recipients,
            "retention_period": self.retention_period,
            "controller": {"name": self.controller_name, "contact": self.controller_contact},
            "dpia_required": self.dpia_required or self.requires_dpia(),
            "dpia_conducted": self.dpia_conducted
        }


@dataclass
class ConsentRecord:
    """Record of consent given by data subject."""
    id: str
    subject_id: str
    purpose: str
    granted: bool
    granted_at: datetime
    expires_at: Optional[datetime] = None
    withdrawn_at: Optional[datetime] = None
    version: str = "1.0"
    proof: Optional[str] = None  # Evidence of consent
    collection_method: str = "web_form"
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None

    def is_valid(self) -> bool:
        """Check if consent is currently valid."""
        if not self.granted or self.withdrawn_at:
            return False
        if self.expires_at and datetime.now() > self.expires_at:
            return False
        return True


class GDPRComplianceEngine:
    """
    GDPR compliance management engine.

    Handles data subject requests, processing activities,
    and compliance automation.
    """

    def __init__(self):
        self.requests: Dict[str, DataSubjectRequest] = {}
        self.processing_activities: Dict[str, ProcessingActivity] = {}
        self.consents: Dict[str, List[ConsentRecord]] = {}  # subject_id -> consents
        self._data_handlers: Dict[str, Callable] = {}

    def register_data_handler(
        self,
        data_source: str,
        handler: Callable[[str, RequestType], Awaitable[Dict[str, Any]]]
    ) -> None:
        """Register handler for data source."""
        self._data_handlers[data_source] = handler

    # Data Subject Request Management
    def create_request(
        self,
        request_type: RequestType,
        subject_id: str,
        subject_email: str,
        details: Optional[Dict[str, Any]] = None
    ) -> DataSubjectRequest:
        """Create new data subject request."""
        request = DataSubjectRequest(
            id=f"DSR-{uuid.uuid4().hex[:8].upper()}",
            request_type=request_type,
            subject_id=subject_id,
            subject_email=subject_email,
            details=details or {}
        )
        self.requests[request.id] = request
        return request

    def verify_identity(
        self,
        request_id: str,
        verification_method: str,
        verified: bool = True
    ) -> None:
        """Verify data subject identity."""
        if request_id not in self.requests:
            raise ValueError("Request not found")

        request = self.requests[request_id]

        if verified:
            request.verification_method = verification_method
            request.verified_at = datetime.now()
            request.status = RequestStatus.IN_PROGRESS
            request.processing_notes.append(f"Identity verified via {verification_method}")
        else:
            request.status = RequestStatus.REJECTED
            request.rejection_reason = "Identity verification failed"

    async def process_request(
        self,
        request_id: str
    ) -> Dict[str, Any]:
        """Process data subject request."""
        if request_id not in self.requests:
            raise ValueError("Request not found")

        request = self.requests[request_id]

        if request.status != RequestStatus.IN_PROGRESS:
            raise ValueError(f"Request cannot be processed in status: {request.status}")

        results = {}

        # Collect data from all registered handlers
        for source, handler in self._data_handlers.items():
            try:
                data = await handler(request.subject_id, request.request_type)
                results[source] = data
            except Exception as e:
                results[source] = {"error": str(e)}

        # Process based on request type
        if request.request_type == RequestType.ACCESS:
            request.response_data = self._format_access_response(results)

        elif request.request_type == RequestType.ERASURE:
            request.response_data = {"deleted_from": list(results.keys())}

        elif request.request_type == RequestType.PORTABILITY:
            request.response_data = self._format_portability_response(results)

        elif request.request_type == RequestType.RECTIFICATION:
            request.response_data = {"updated_in": list(results.keys())}

        request.status = RequestStatus.COMPLETED
        request.completed_at = datetime.now()

        return request.response_data

    def _format_access_response(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Format data for access request response."""
        return {
            "data_collected": data,
            "processing_purposes": [
                pa.purposes for pa in self.processing_activities.values()
            ],
            "recipients": list(set(
                recipient
                for pa in self.processing_activities.values()
                for recipient in pa.recipients
            )),
            "retention_info": {
                pa.name: pa.retention_period
                for pa in self.processing_activities.values()
            },
            "rights_info": {
                "rectification": "You can request correction of your data",
                "erasure": "You can request deletion of your data",
                "restriction": "You can request restriction of processing",
                "portability": "You can request your data in a portable format",
                "objection": "You can object to processing"
            }
        }

    def _format_portability_response(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Format data for portability request (machine-readable)."""
        return {
            "format": "JSON",
            "version": "1.0",
            "exported_at": datetime.now().isoformat(),
            "data": data
        }

    def reject_request(
        self,
        request_id: str,
        reason: str
    ) -> None:
        """Reject a data subject request."""
        if request_id not in self.requests:
            raise ValueError("Request not found")

        request = self.requests[request_id]
        request.status = RequestStatus.REJECTED
        request.rejection_reason = reason
        request.processing_notes.append(f"Rejected: {reason}")

    def get_request_status(self, request_id: str) -> Dict[str, Any]:
        """Get request status."""
        if request_id not in self.requests:
            return {"error": "Request not found"}

        request = self.requests[request_id]
        return request.to_dict()

    def get_overdue_requests(self) -> List[DataSubjectRequest]:
        """Get all overdue requests."""
        return [r for r in self.requests.values() if r.is_overdue()]

    def get_requests_summary(self) -> Dict[str, Any]:
        """Get summary of all requests."""
        summary = {
            "total": len(self.requests),
            "by_status": {},
            "by_type": {},
            "overdue": 0,
            "average_processing_time_days": 0
        }

        processing_times = []

        for request in self.requests.values():
            # By status
            status = request.status.value
            summary["by_status"][status] = summary["by_status"].get(status, 0) + 1

            # By type
            req_type = request.request_type.value
            summary["by_type"][req_type] = summary["by_type"].get(req_type, 0) + 1

            # Overdue
            if request.is_overdue():
                summary["overdue"] += 1

            # Processing time
            if request.completed_at:
                days = (request.completed_at - request.received_at).days
                processing_times.append(days)

        if processing_times:
            summary["average_processing_time_days"] = sum(processing_times) / len(processing_times)

        return summary

    # Processing Activity Management
    def register_processing_activity(
        self,
        activity: ProcessingActivity
    ) -> None:
        """Register a processing activity."""
        activity.dpia_required = activity.requires_dpia()
        self.processing_activities[activity.id] = activity

    def get_ropa(self) -> List[Dict[str, Any]]:
        """Get Record of Processing Activities."""
        return [pa.to_dict() for pa in self.processing_activities.values()]

    def get_activities_requiring_dpia(self) -> List[ProcessingActivity]:
        """Get activities requiring DPIA."""
        return [
            pa for pa in self.processing_activities.values()
            if pa.requires_dpia() and not pa.dpia_conducted
        ]

    # Consent Management
    def record_consent(
        self,
        subject_id: str,
        purpose: str,
        granted: bool,
        **kwargs
    ) -> ConsentRecord:
        """Record consent from data subject."""
        consent = ConsentRecord(
            id=f"CONSENT-{uuid.uuid4().hex[:8]}",
            subject_id=subject_id,
            purpose=purpose,
            granted=granted,
            granted_at=datetime.now(),
            **kwargs
        )

        if subject_id not in self.consents:
            self.consents[subject_id] = []
        self.consents[subject_id].append(consent)

        return consent

    def withdraw_consent(
        self,
        subject_id: str,
        purpose: str
    ) -> bool:
        """Withdraw consent for a purpose."""
        if subject_id not in self.consents:
            return False

        for consent in self.consents[subject_id]:
            if consent.purpose == purpose and consent.is_valid():
                consent.withdrawn_at = datetime.now()
                return True

        return False

    def check_consent(
        self,
        subject_id: str,
        purpose: str
    ) -> bool:
        """Check if valid consent exists."""
        if subject_id not in self.consents:
            return False

        return any(
            c.purpose == purpose and c.is_valid()
            for c in self.consents[subject_id]
        )

    def get_subject_consents(
        self,
        subject_id: str
    ) -> List[Dict[str, Any]]:
        """Get all consents for a subject."""
        if subject_id not in self.consents:
            return []

        return [
            {
                "id": c.id,
                "purpose": c.purpose,
                "granted": c.granted,
                "is_valid": c.is_valid(),
                "granted_at": c.granted_at.isoformat(),
                "withdrawn_at": c.withdrawn_at.isoformat() if c.withdrawn_at else None
            }
            for c in self.consents[subject_id]
        ]

    # Compliance Reporting
    def generate_compliance_report(self) -> Dict[str, Any]:
        """Generate GDPR compliance report."""
        return {
            "generated_at": datetime.now().isoformat(),
            "processing_activities": {
                "total": len(self.processing_activities),
                "requiring_dpia": len(self.get_activities_requiring_dpia()),
                "by_legal_basis": self._count_by_legal_basis()
            },
            "data_subject_requests": self.get_requests_summary(),
            "consent_statistics": self._get_consent_statistics(),
            "compliance_score": self._calculate_compliance_score(),
            "recommendations": self._generate_recommendations()
        }

    def _count_by_legal_basis(self) -> Dict[str, int]:
        """Count processing activities by legal basis."""
        counts = {}
        for pa in self.processing_activities.values():
            basis = pa.legal_basis.value
            counts[basis] = counts.get(basis, 0) + 1
        return counts

    def _get_consent_statistics(self) -> Dict[str, Any]:
        """Get consent statistics."""
        total_subjects = len(self.consents)
        total_consents = sum(len(c) for c in self.consents.values())
        valid_consents = sum(
            1 for consents in self.consents.values()
            for c in consents if c.is_valid()
        )

        return {
            "total_subjects": total_subjects,
            "total_consents": total_consents,
            "valid_consents": valid_consents,
            "withdrawn_consents": total_consents - valid_consents
        }

    def _calculate_compliance_score(self) -> float:
        """Calculate overall compliance score (0-100)."""
        score = 100.0
        penalties = []

        # Check DPIA requirements
        dpia_needed = self.get_activities_requiring_dpia()
        if dpia_needed:
            penalties.append(("DPIA not conducted", len(dpia_needed) * 5))

        # Check overdue requests
        overdue = self.get_overdue_requests()
        if overdue:
            penalties.append(("Overdue requests", len(overdue) * 10))

        # Check processing activities documentation
        undocumented = [
            pa for pa in self.processing_activities.values()
            if not pa.purposes or not pa.data_categories
        ]
        if undocumented:
            penalties.append(("Undocumented activities", len(undocumented) * 5))

        for reason, penalty in penalties:
            score -= penalty

        return max(0, score)

    def _generate_recommendations(self) -> List[str]:
        """Generate compliance recommendations."""
        recommendations = []

        dpia_needed = self.get_activities_requiring_dpia()
        if dpia_needed:
            recommendations.append(
                f"Conduct DPIA for {len(dpia_needed)} processing activities"
            )

        overdue = self.get_overdue_requests()
        if overdue:
            recommendations.append(
                f"URGENT: {len(overdue)} data subject requests are overdue"
            )

        # Check for consent-based processing without valid consents
        consent_based = [
            pa for pa in self.processing_activities.values()
            if pa.legal_basis == LegalBasis.CONSENT
        ]
        if consent_based and not self.consents:
            recommendations.append(
                "Implement consent collection for consent-based processing"
            )

        if not recommendations:
            recommendations.append("No immediate compliance actions required")

        return recommendations
