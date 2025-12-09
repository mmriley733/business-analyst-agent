"""
Data Residency
Owner: Dev (Coder Agent)

Data residency management for compliance with regional data regulations.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Set
import uuid

logger = logging.getLogger(__name__)


class Region(str, Enum):
    """Geographic regions."""
    US_EAST = "us-east"
    US_WEST = "us-west"
    EU_WEST = "eu-west"
    EU_CENTRAL = "eu-central"
    UK = "uk"
    APAC_SOUTHEAST = "apac-southeast"
    APAC_NORTHEAST = "apac-northeast"
    CANADA = "canada"
    AUSTRALIA = "australia"
    BRAZIL = "brazil"
    INDIA = "india"


class DataClassification(str, Enum):
    """Data classification levels."""
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"


class TransferMechanism(str, Enum):
    """Legal mechanisms for cross-border transfer."""
    ADEQUACY = "adequacy"  # Adequacy decision
    SCC = "scc"  # Standard Contractual Clauses
    BCR = "bcr"  # Binding Corporate Rules
    CONSENT = "consent"  # Explicit consent
    DEROGATION = "derogation"  # Specific derogations
    NOT_ALLOWED = "not_allowed"


@dataclass
class DataLocation:
    """A data storage location."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    region: Region = Region.US_EAST

    # Provider info
    provider: str = ""  # AWS, GCP, Azure, etc.
    provider_region: str = ""  # Provider-specific region code

    # Compliance
    certifications: List[str] = field(default_factory=list)  # SOC 2, ISO 27001, etc.
    compliant_regulations: List[str] = field(default_factory=list)  # GDPR, HIPAA, etc.

    # Capabilities
    supports_encryption_at_rest: bool = True
    supports_encryption_in_transit: bool = True
    supports_key_management: bool = True

    # Status
    active: bool = True
    primary: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "region": self.region.value,
            "provider": self.provider,
            "certifications": self.certifications,
            "active": self.active,
            "primary": self.primary,
        }


@dataclass
class ResidencyPolicy:
    """Data residency policy."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""

    # Scope
    organization_id: str = ""
    applies_to_data_types: List[str] = field(default_factory=list)
    applies_to_classifications: List[DataClassification] = field(default_factory=list)

    # Requirements
    allowed_regions: List[Region] = field(default_factory=list)
    prohibited_regions: List[Region] = field(default_factory=list)
    required_location_id: Optional[str] = None  # Specific location requirement

    # Transfer rules
    allow_cross_border: bool = False
    allowed_transfer_mechanisms: List[TransferMechanism] = field(default_factory=list)
    require_encryption: bool = True

    # Retention
    max_retention_days: Optional[int] = None
    require_deletion_verification: bool = False

    # Status
    active: bool = True
    enforcement_mode: str = "warn"  # warn, block

    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def is_region_allowed(self, region: Region) -> bool:
        """Check if region is allowed."""
        if region in self.prohibited_regions:
            return False
        if self.allowed_regions and region not in self.allowed_regions:
            return False
        return True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "allowed_regions": [r.value for r in self.allowed_regions],
            "prohibited_regions": [r.value for r in self.prohibited_regions],
            "allow_cross_border": self.allow_cross_border,
            "enforcement_mode": self.enforcement_mode,
            "active": self.active,
        }


@dataclass
class DataTransfer:
    """A data transfer record."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # Source and destination
    source_region: Region = Region.US_EAST
    source_location_id: str = ""
    destination_region: Region = Region.US_EAST
    destination_location_id: str = ""

    # Data info
    data_type: str = ""
    data_classification: DataClassification = DataClassification.INTERNAL
    data_size_bytes: int = 0
    record_count: int = 0

    # Legal basis
    transfer_mechanism: TransferMechanism = TransferMechanism.SCC
    legal_basis: str = ""

    # Security
    encrypted: bool = True
    encryption_algorithm: str = "AES-256-GCM"

    # Status
    status: str = "pending"  # pending, in_progress, completed, failed, blocked
    error: Optional[str] = None

    # Audit
    requested_by: str = ""
    approved_by: str = ""

    # Timestamps
    requested_at: datetime = field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    @property
    def is_cross_border(self) -> bool:
        """Check if transfer is cross-border."""
        return self.source_region != self.destination_region

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "source_region": self.source_region.value,
            "destination_region": self.destination_region.value,
            "data_type": self.data_type,
            "classification": self.data_classification.value,
            "is_cross_border": self.is_cross_border,
            "transfer_mechanism": self.transfer_mechanism.value,
            "status": self.status,
        }


@dataclass
class DataInventoryItem:
    """An item in the data inventory."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # Identification
    data_type: str = ""
    description: str = ""
    classification: DataClassification = DataClassification.INTERNAL

    # Location
    current_region: Region = Region.US_EAST
    current_location_id: str = ""
    replicated_regions: List[Region] = field(default_factory=list)

    # Ownership
    owner: str = ""
    steward: str = ""

    # Regulatory
    subject_to_regulations: List[str] = field(default_factory=list)  # GDPR, CCPA, etc.
    contains_pii: bool = False
    contains_phi: bool = False  # Protected Health Information
    contains_pci: bool = False  # Payment Card Data

    # Retention
    retention_policy: str = ""
    retention_days: Optional[int] = None
    scheduled_deletion: Optional[datetime] = None

    # Stats
    record_count: int = 0
    size_bytes: int = 0

    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_accessed: Optional[datetime] = None
    last_modified: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "data_type": self.data_type,
            "classification": self.classification.value,
            "current_region": self.current_region.value,
            "contains_pii": self.contains_pii,
            "subject_to_regulations": self.subject_to_regulations,
        }


class DataResidencyManager:
    """
    Manages data residency and compliance.

    Features:
    - Location management
    - Policy enforcement
    - Transfer validation
    - Data inventory
    """

    def __init__(self):
        self._locations: Dict[str, DataLocation] = {}
        self._policies: Dict[str, ResidencyPolicy] = {}
        self._transfers: Dict[str, DataTransfer] = {}
        self._inventory: Dict[str, DataInventoryItem] = {}

        # Initialize default locations
        self._init_default_locations()

    def _init_default_locations(self):
        """Initialize default data locations."""
        locations = [
            DataLocation(
                name="US East Primary",
                region=Region.US_EAST,
                provider="AWS",
                provider_region="us-east-1",
                certifications=["SOC 2", "ISO 27001"],
                compliant_regulations=["HIPAA", "SOX"],
                primary=True,
            ),
            DataLocation(
                name="EU West",
                region=Region.EU_WEST,
                provider="AWS",
                provider_region="eu-west-1",
                certifications=["SOC 2", "ISO 27001"],
                compliant_regulations=["GDPR"],
            ),
            DataLocation(
                name="EU Central",
                region=Region.EU_CENTRAL,
                provider="AWS",
                provider_region="eu-central-1",
                certifications=["SOC 2", "ISO 27001", "C5"],
                compliant_regulations=["GDPR"],
            ),
            DataLocation(
                name="APAC Singapore",
                region=Region.APAC_SOUTHEAST,
                provider="AWS",
                provider_region="ap-southeast-1",
                certifications=["SOC 2", "ISO 27001"],
                compliant_regulations=["PDPA"],
            ),
        ]

        for location in locations:
            self._locations[location.id] = location

    def add_location(self, location: DataLocation) -> DataLocation:
        """Add a data location."""
        self._locations[location.id] = location
        logger.info(f"Location added: {location.name}")
        return location

    def get_location(self, location_id: str) -> Optional[DataLocation]:
        """Get a location by ID."""
        return self._locations.get(location_id)

    def get_locations_by_region(self, region: Region) -> List[DataLocation]:
        """Get locations in a region."""
        return [l for l in self._locations.values() if l.region == region and l.active]

    def list_locations(
        self,
        region: Region = None,
        provider: str = None,
    ) -> List[DataLocation]:
        """List data locations."""
        locations = [l for l in self._locations.values() if l.active]

        if region:
            locations = [l for l in locations if l.region == region]
        if provider:
            locations = [l for l in locations if l.provider == provider]

        return locations

    def create_policy(
        self,
        name: str,
        organization_id: str,
        allowed_regions: List[Region] = None,
        prohibited_regions: List[Region] = None,
        allow_cross_border: bool = False,
        **kwargs,
    ) -> ResidencyPolicy:
        """Create a residency policy."""
        policy = ResidencyPolicy(
            name=name,
            organization_id=organization_id,
            allowed_regions=allowed_regions or [],
            prohibited_regions=prohibited_regions or [],
            allow_cross_border=allow_cross_border,
            **kwargs,
        )

        self._policies[policy.id] = policy
        logger.info(f"Residency policy created: {name}")
        return policy

    def get_policy(self, policy_id: str) -> Optional[ResidencyPolicy]:
        """Get a policy."""
        return self._policies.get(policy_id)

    def get_policies_for_org(self, organization_id: str) -> List[ResidencyPolicy]:
        """Get policies for an organization."""
        return [
            p for p in self._policies.values()
            if p.organization_id == organization_id and p.active
        ]

    def validate_transfer(
        self,
        source_region: Region,
        destination_region: Region,
        data_classification: DataClassification,
        organization_id: str,
    ) -> Dict[str, Any]:
        """Validate a data transfer against policies."""
        result = {
            "allowed": True,
            "warnings": [],
            "errors": [],
            "required_mechanism": None,
        }

        policies = self.get_policies_for_org(organization_id)

        for policy in policies:
            # Check classification
            if policy.applies_to_classifications:
                if data_classification not in policy.applies_to_classifications:
                    continue

            # Check source region
            if not policy.is_region_allowed(source_region):
                result["errors"].append(
                    f"Source region {source_region.value} not allowed by policy {policy.name}"
                )
                if policy.enforcement_mode == "block":
                    result["allowed"] = False

            # Check destination region
            if not policy.is_region_allowed(destination_region):
                result["errors"].append(
                    f"Destination region {destination_region.value} not allowed by policy {policy.name}"
                )
                if policy.enforcement_mode == "block":
                    result["allowed"] = False

            # Check cross-border
            if source_region != destination_region:
                if not policy.allow_cross_border:
                    result["errors"].append(
                        f"Cross-border transfer not allowed by policy {policy.name}"
                    )
                    if policy.enforcement_mode == "block":
                        result["allowed"] = False
                else:
                    # Determine required mechanism
                    if policy.allowed_transfer_mechanisms:
                        result["required_mechanism"] = policy.allowed_transfer_mechanisms[0]

            # Check encryption requirement
            if policy.require_encryption:
                result["warnings"].append("Encryption required for this transfer")

        return result

    async def request_transfer(
        self,
        source_location_id: str,
        destination_location_id: str,
        data_type: str,
        data_classification: DataClassification,
        organization_id: str,
        requested_by: str,
        data_size_bytes: int = 0,
        record_count: int = 0,
    ) -> DataTransfer:
        """Request a data transfer."""
        source = self._locations.get(source_location_id)
        dest = self._locations.get(destination_location_id)

        if not source or not dest:
            raise ValueError("Invalid location")

        # Validate transfer
        validation = self.validate_transfer(
            source.region,
            dest.region,
            data_classification,
            organization_id,
        )

        transfer = DataTransfer(
            source_region=source.region,
            source_location_id=source_location_id,
            destination_region=dest.region,
            destination_location_id=destination_location_id,
            data_type=data_type,
            data_classification=data_classification,
            data_size_bytes=data_size_bytes,
            record_count=record_count,
            requested_by=requested_by,
        )

        if validation.get("required_mechanism"):
            transfer.transfer_mechanism = validation["required_mechanism"]

        if not validation["allowed"]:
            transfer.status = "blocked"
            transfer.error = "; ".join(validation["errors"])
        else:
            transfer.status = "pending"

        self._transfers[transfer.id] = transfer
        logger.info(f"Transfer requested: {transfer.id}")

        return transfer

    async def approve_transfer(
        self,
        transfer_id: str,
        approved_by: str,
    ) -> Optional[DataTransfer]:
        """Approve a pending transfer."""
        transfer = self._transfers.get(transfer_id)
        if not transfer or transfer.status != "pending":
            return None

        transfer.approved_by = approved_by
        transfer.status = "in_progress"
        transfer.started_at = datetime.utcnow()

        logger.info(f"Transfer approved: {transfer_id}")
        return transfer

    async def complete_transfer(
        self,
        transfer_id: str,
        success: bool = True,
        error: str = None,
    ) -> Optional[DataTransfer]:
        """Complete a transfer."""
        transfer = self._transfers.get(transfer_id)
        if not transfer:
            return None

        transfer.completed_at = datetime.utcnow()
        transfer.status = "completed" if success else "failed"
        if error:
            transfer.error = error

        logger.info(f"Transfer completed: {transfer_id} ({transfer.status})")
        return transfer

    def add_to_inventory(
        self,
        data_type: str,
        classification: DataClassification,
        region: Region,
        location_id: str,
        owner: str,
        contains_pii: bool = False,
        subject_to_regulations: List[str] = None,
        **kwargs,
    ) -> DataInventoryItem:
        """Add item to data inventory."""
        item = DataInventoryItem(
            data_type=data_type,
            classification=classification,
            current_region=region,
            current_location_id=location_id,
            owner=owner,
            contains_pii=contains_pii,
            subject_to_regulations=subject_to_regulations or [],
            **kwargs,
        )

        self._inventory[item.id] = item
        logger.info(f"Inventory item added: {data_type}")
        return item

    def get_inventory_item(self, item_id: str) -> Optional[DataInventoryItem]:
        """Get inventory item."""
        return self._inventory.get(item_id)

    def search_inventory(
        self,
        region: Region = None,
        classification: DataClassification = None,
        contains_pii: bool = None,
        regulation: str = None,
    ) -> List[DataInventoryItem]:
        """Search data inventory."""
        items = list(self._inventory.values())

        if region:
            items = [i for i in items if i.current_region == region]
        if classification:
            items = [i for i in items if i.classification == classification]
        if contains_pii is not None:
            items = [i for i in items if i.contains_pii == contains_pii]
        if regulation:
            items = [i for i in items if regulation in i.subject_to_regulations]

        return items

    def get_region_summary(self) -> Dict[str, Any]:
        """Get summary of data by region."""
        summary = {}

        for region in Region:
            items = [i for i in self._inventory.values() if i.current_region == region]
            summary[region.value] = {
                "data_types": len(items),
                "pii_items": len([i for i in items if i.contains_pii]),
                "total_records": sum(i.record_count for i in items),
                "total_size_bytes": sum(i.size_bytes for i in items),
            }

        return summary

    def get_stats(self) -> Dict[str, Any]:
        """Get residency statistics."""
        transfers = list(self._transfers.values())

        return {
            "total_locations": len(self._locations),
            "active_locations": len([l for l in self._locations.values() if l.active]),
            "total_policies": len(self._policies),
            "inventory_items": len(self._inventory),
            "total_transfers": len(transfers),
            "completed_transfers": len([t for t in transfers if t.status == "completed"]),
            "blocked_transfers": len([t for t in transfers if t.status == "blocked"]),
        }
