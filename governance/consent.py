"""
Consent Management

Comprehensive consent collection, storage, and management
for privacy compliance.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Set
from enum import Enum
from datetime import datetime, timedelta
import uuid
import json


class ConsentPurpose(Enum):
    """Standard consent purposes."""
    ESSENTIAL = "essential"                 # Essential for service
    ANALYTICS = "analytics"                 # Analytics and statistics
    MARKETING = "marketing"                 # Marketing communications
    PERSONALIZATION = "personalization"     # Personalized experience
    THIRD_PARTY = "third_party"            # Third-party sharing
    RESEARCH = "research"                   # Research purposes
    PROFILING = "profiling"                # User profiling
    AUTOMATED_DECISIONS = "automated"       # Automated decision-making
    LOCATION = "location"                   # Location tracking
    COOKIES = "cookies"                     # Cookie consent
    EMAIL = "email"                         # Email marketing
    SMS = "sms"                            # SMS marketing
    PUSH = "push"                          # Push notifications


class ConsentStatus(Enum):
    """Consent status."""
    GRANTED = "granted"
    DENIED = "denied"
    WITHDRAWN = "withdrawn"
    EXPIRED = "expired"
    PENDING = "pending"


class ConsentAction(Enum):
    """Consent audit actions."""
    GRANTED = "granted"
    DENIED = "denied"
    WITHDRAWN = "withdrawn"
    UPDATED = "updated"
    EXPIRED = "expired"
    VIEWED = "viewed"


@dataclass
class ConsentPurposeConfig:
    """Configuration for a consent purpose."""
    purpose: ConsentPurpose
    name: str
    description: str
    required: bool = False
    default_granted: bool = False
    retention_days: Optional[int] = None
    third_parties: List[str] = field(default_factory=list)
    data_categories: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for display."""
        return {
            "purpose": self.purpose.value,
            "name": self.name,
            "description": self.description,
            "required": self.required,
            "default_granted": self.default_granted,
            "data_categories": self.data_categories,
            "third_parties": self.third_parties
        }


@dataclass
class ConsentPreferences:
    """User consent preferences."""
    subject_id: str
    preferences: Dict[str, bool] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    version: int = 1

    def grant(self, purpose: str) -> None:
        """Grant consent for purpose."""
        self.preferences[purpose] = True
        self.updated_at = datetime.now()
        self.version += 1

    def deny(self, purpose: str) -> None:
        """Deny consent for purpose."""
        self.preferences[purpose] = False
        self.updated_at = datetime.now()
        self.version += 1

    def is_granted(self, purpose: str) -> bool:
        """Check if consent is granted."""
        return self.preferences.get(purpose, False)

    def get_granted_purposes(self) -> List[str]:
        """Get all granted purposes."""
        return [p for p, granted in self.preferences.items() if granted]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "subject_id": self.subject_id,
            "preferences": self.preferences,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "version": self.version
        }


@dataclass
class ConsentAuditLog:
    """Consent audit log entry."""
    id: str
    subject_id: str
    action: ConsentAction
    purpose: str
    timestamp: datetime
    previous_value: Optional[bool] = None
    new_value: Optional[bool] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    consent_text_version: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "subject_id": self.subject_id,
            "action": self.action.value,
            "purpose": self.purpose,
            "timestamp": self.timestamp.isoformat(),
            "previous_value": self.previous_value,
            "new_value": self.new_value,
            "ip_address": self.ip_address,
            "user_agent": self.user_agent
        }


class ConsentManager:
    """
    Consent management system.

    Handles consent collection, storage, validation,
    and audit logging.
    """

    def __init__(self):
        self.purpose_configs: Dict[str, ConsentPurposeConfig] = {}
        self.preferences: Dict[str, ConsentPreferences] = {}  # subject_id -> preferences
        self.audit_log: List[ConsentAuditLog] = []
        self.consent_text_versions: Dict[str, Dict[str, str]] = {}  # purpose -> version -> text
        self._initialize_default_purposes()

    def _initialize_default_purposes(self) -> None:
        """Initialize default consent purposes."""
        defaults = [
            ConsentPurposeConfig(
                purpose=ConsentPurpose.ESSENTIAL,
                name="Essential Services",
                description="Required for the basic functionality of our service.",
                required=True,
                default_granted=True,
                data_categories=["account", "authentication"]
            ),
            ConsentPurposeConfig(
                purpose=ConsentPurpose.ANALYTICS,
                name="Analytics",
                description="Help us understand how you use our service to improve it.",
                data_categories=["usage", "device", "browser"]
            ),
            ConsentPurposeConfig(
                purpose=ConsentPurpose.MARKETING,
                name="Marketing Communications",
                description="Receive updates, offers, and promotional content.",
                data_categories=["contact", "preferences"]
            ),
            ConsentPurposeConfig(
                purpose=ConsentPurpose.PERSONALIZATION,
                name="Personalization",
                description="Personalize your experience based on your activity.",
                data_categories=["usage", "preferences", "behavior"]
            ),
            ConsentPurposeConfig(
                purpose=ConsentPurpose.THIRD_PARTY,
                name="Third-Party Sharing",
                description="Share data with trusted partners for improved services.",
                third_parties=["analytics_provider", "payment_processor"]
            ),
            ConsentPurposeConfig(
                purpose=ConsentPurpose.COOKIES,
                name="Cookies",
                description="Use cookies for functionality and analytics.",
                data_categories=["cookies", "tracking"]
            )
        ]

        for config in defaults:
            self.purpose_configs[config.purpose.value] = config

    def register_purpose(self, config: ConsentPurposeConfig) -> None:
        """Register a consent purpose."""
        self.purpose_configs[config.purpose.value] = config

    def get_available_purposes(self) -> List[Dict[str, Any]]:
        """Get all available consent purposes."""
        return [config.to_dict() for config in self.purpose_configs.values()]

    def get_consent_form_data(self) -> Dict[str, Any]:
        """Get data for consent form."""
        return {
            "purposes": self.get_available_purposes(),
            "required_purposes": [
                p.purpose.value for p in self.purpose_configs.values() if p.required
            ],
            "version": "1.0"
        }

    # Consent Management
    def get_or_create_preferences(
        self,
        subject_id: str
    ) -> ConsentPreferences:
        """Get or create consent preferences."""
        if subject_id not in self.preferences:
            prefs = ConsentPreferences(subject_id=subject_id)

            # Set default values
            for purpose, config in self.purpose_configs.items():
                if config.required or config.default_granted:
                    prefs.preferences[purpose] = True
                else:
                    prefs.preferences[purpose] = False

            self.preferences[subject_id] = prefs

        return self.preferences[subject_id]

    def update_consent(
        self,
        subject_id: str,
        purpose: str,
        granted: bool,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> ConsentPreferences:
        """Update consent for a purpose."""
        prefs = self.get_or_create_preferences(subject_id)

        # Check if purpose is required
        if purpose in self.purpose_configs:
            if self.purpose_configs[purpose].required and not granted:
                raise ValueError(f"Cannot deny required consent: {purpose}")

        previous_value = prefs.preferences.get(purpose)

        if granted:
            prefs.grant(purpose)
            action = ConsentAction.GRANTED
        else:
            prefs.deny(purpose)
            action = ConsentAction.DENIED if previous_value is None else ConsentAction.WITHDRAWN

        # Audit log
        self._log_action(
            subject_id=subject_id,
            action=action,
            purpose=purpose,
            previous_value=previous_value,
            new_value=granted,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata=metadata
        )

        return prefs

    def update_bulk_consent(
        self,
        subject_id: str,
        consents: Dict[str, bool],
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> ConsentPreferences:
        """Update multiple consents at once."""
        for purpose, granted in consents.items():
            self.update_consent(
                subject_id=subject_id,
                purpose=purpose,
                granted=granted,
                ip_address=ip_address,
                user_agent=user_agent
            )

        return self.preferences[subject_id]

    def check_consent(
        self,
        subject_id: str,
        purpose: str
    ) -> bool:
        """Check if consent is granted for a purpose."""
        if subject_id not in self.preferences:
            # Check if purpose is required/default granted
            if purpose in self.purpose_configs:
                config = self.purpose_configs[purpose]
                return config.required or config.default_granted
            return False

        return self.preferences[subject_id].is_granted(purpose)

    def check_multiple_consents(
        self,
        subject_id: str,
        purposes: List[str]
    ) -> Dict[str, bool]:
        """Check multiple consents at once."""
        return {
            purpose: self.check_consent(subject_id, purpose)
            for purpose in purposes
        }

    def withdraw_all_consent(
        self,
        subject_id: str,
        ip_address: Optional[str] = None
    ) -> None:
        """Withdraw all non-required consents."""
        prefs = self.get_or_create_preferences(subject_id)

        for purpose in list(prefs.preferences.keys()):
            config = self.purpose_configs.get(purpose)
            if config and not config.required:
                self.update_consent(
                    subject_id=subject_id,
                    purpose=purpose,
                    granted=False,
                    ip_address=ip_address
                )

    def delete_consent_data(
        self,
        subject_id: str
    ) -> bool:
        """Delete all consent data for a subject (GDPR erasure)."""
        if subject_id in self.preferences:
            # Log deletion
            for purpose in self.preferences[subject_id].preferences:
                self._log_action(
                    subject_id=subject_id,
                    action=ConsentAction.WITHDRAWN,
                    purpose=purpose,
                    previous_value=True,
                    new_value=None,
                    metadata={"reason": "erasure_request"}
                )

            del self.preferences[subject_id]
            return True

        return False

    # Audit Logging
    def _log_action(
        self,
        subject_id: str,
        action: ConsentAction,
        purpose: str,
        previous_value: Optional[bool] = None,
        new_value: Optional[bool] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Log consent action."""
        log_entry = ConsentAuditLog(
            id=f"LOG-{uuid.uuid4().hex[:8]}",
            subject_id=subject_id,
            action=action,
            purpose=purpose,
            timestamp=datetime.now(),
            previous_value=previous_value,
            new_value=new_value,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata=metadata or {}
        )
        self.audit_log.append(log_entry)

    def get_audit_log(
        self,
        subject_id: Optional[str] = None,
        purpose: Optional[str] = None,
        action: Optional[ConsentAction] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get audit log with filters."""
        results = self.audit_log

        if subject_id:
            results = [r for r in results if r.subject_id == subject_id]
        if purpose:
            results = [r for r in results if r.purpose == purpose]
        if action:
            results = [r for r in results if r.action == action]
        if start_date:
            results = [r for r in results if r.timestamp >= start_date]
        if end_date:
            results = [r for r in results if r.timestamp <= end_date]

        return [r.to_dict() for r in sorted(results, key=lambda x: x.timestamp, reverse=True)[:limit]]

    # Consent Text Management
    def set_consent_text(
        self,
        purpose: str,
        version: str,
        text: str
    ) -> None:
        """Set consent text for a purpose version."""
        if purpose not in self.consent_text_versions:
            self.consent_text_versions[purpose] = {}
        self.consent_text_versions[purpose][version] = text

    def get_consent_text(
        self,
        purpose: str,
        version: Optional[str] = None
    ) -> Optional[str]:
        """Get consent text."""
        if purpose not in self.consent_text_versions:
            return None

        versions = self.consent_text_versions[purpose]
        if version:
            return versions.get(version)

        # Return latest version
        if versions:
            latest = max(versions.keys())
            return versions[latest]

        return None

    # Analytics and Reporting
    def get_consent_statistics(self) -> Dict[str, Any]:
        """Get consent statistics."""
        total_subjects = len(self.preferences)

        stats = {
            "total_subjects": total_subjects,
            "by_purpose": {},
            "consent_rate": {},
            "total_actions": len(self.audit_log)
        }

        for purpose in self.purpose_configs:
            granted = sum(
                1 for prefs in self.preferences.values()
                if prefs.is_granted(purpose)
            )
            stats["by_purpose"][purpose] = {
                "granted": granted,
                "denied": total_subjects - granted
            }
            stats["consent_rate"][purpose] = (
                granted / total_subjects * 100 if total_subjects > 0 else 0
            )

        return stats

    def get_subject_consent_history(
        self,
        subject_id: str
    ) -> Dict[str, Any]:
        """Get complete consent history for a subject."""
        prefs = self.preferences.get(subject_id)
        audit = self.get_audit_log(subject_id=subject_id, limit=1000)

        return {
            "subject_id": subject_id,
            "current_preferences": prefs.to_dict() if prefs else None,
            "history": audit
        }

    def export_consent_proof(
        self,
        subject_id: str
    ) -> Dict[str, Any]:
        """Export consent proof for compliance."""
        prefs = self.preferences.get(subject_id)
        if not prefs:
            return {"error": "No consent data found"}

        # Get most recent grant for each purpose
        recent_grants = {}
        for entry in reversed(self.audit_log):
            if entry.subject_id == subject_id and entry.action == ConsentAction.GRANTED:
                if entry.purpose not in recent_grants:
                    recent_grants[entry.purpose] = entry.to_dict()

        return {
            "subject_id": subject_id,
            "export_timestamp": datetime.now().isoformat(),
            "current_preferences": prefs.to_dict(),
            "consent_proof": recent_grants,
            "version": prefs.version
        }
