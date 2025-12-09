"""
Threat Intelligence Integration Engine
Owner: Vera (MCP Security Agent)

Integrate with threat intelligence feeds to proactively identify emerging
security risks with IOC tracking, STIX/TAXII sharing, and threat hunting.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Set
import hashlib
import uuid


class ThreatType(Enum):
    """Types of threats."""
    MALWARE = "malware"
    PHISHING = "phishing"
    RANSOMWARE = "ransomware"
    APT = "apt"
    BOTNET = "botnet"
    EXPLOIT = "exploit"
    VULNERABILITY = "vulnerability"
    DATA_BREACH = "data_breach"
    DDOS = "ddos"
    OTHER = "other"


class IOCType(Enum):
    """Types of Indicators of Compromise."""
    IP_ADDRESS = "ip_address"
    DOMAIN = "domain"
    URL = "url"
    EMAIL = "email"
    FILE_HASH_MD5 = "file_hash_md5"
    FILE_HASH_SHA1 = "file_hash_sha1"
    FILE_HASH_SHA256 = "file_hash_sha256"
    REGISTRY_KEY = "registry_key"
    MUTEX = "mutex"
    CERTIFICATE = "certificate"


class ThreatSeverity(Enum):
    """Threat severity levels."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class AlertStatus(Enum):
    """Status of a threat alert."""
    NEW = "new"
    INVESTIGATING = "investigating"
    CONFIRMED = "confirmed"
    FALSE_POSITIVE = "false_positive"
    RESOLVED = "resolved"


class FeedType(Enum):
    """Types of threat intelligence feeds."""
    TAXII = "taxii"
    STIX = "stix"
    CSV = "csv"
    JSON = "json"
    MISP = "misp"
    CUSTOM = "custom"


@dataclass
class ThreatFeed:
    """A threat intelligence feed."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    url: str = ""
    feed_type: FeedType = FeedType.STIX
    description: str = ""
    provider: str = ""
    is_active: bool = True
    last_sync: Optional[datetime] = None
    sync_interval_hours: int = 1
    ioc_count: int = 0
    confidence_score: float = 0.8

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "feed_type": self.feed_type.value,
            "provider": self.provider,
            "is_active": self.is_active,
            "last_sync": self.last_sync.isoformat() if self.last_sync else None,
            "ioc_count": self.ioc_count,
        }


@dataclass
class IOC:
    """An Indicator of Compromise."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    ioc_type: IOCType = IOCType.IP_ADDRESS
    value: str = ""
    threat_types: List[ThreatType] = field(default_factory=list)
    severity: ThreatSeverity = ThreatSeverity.MEDIUM
    confidence: float = 0.8
    first_seen: datetime = field(default_factory=datetime.now)
    last_seen: datetime = field(default_factory=datetime.now)
    source_feeds: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    context: Dict[str, Any] = field(default_factory=dict)
    is_active: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "ioc_type": self.ioc_type.value,
            "value": self.value,
            "threat_types": [t.value for t in self.threat_types],
            "severity": self.severity.value,
            "confidence": self.confidence,
            "first_seen": self.first_seen.isoformat(),
            "is_active": self.is_active,
        }

    def to_stix(self) -> Dict[str, Any]:
        """Convert to STIX 2.1 format."""
        return {
            "type": "indicator",
            "spec_version": "2.1",
            "id": f"indicator--{self.id}",
            "created": self.first_seen.isoformat(),
            "modified": self.last_seen.isoformat(),
            "pattern": f"[{self.ioc_type.value}:value = '{self.value}']",
            "pattern_type": "stix",
            "valid_from": self.first_seen.isoformat(),
            "labels": self.tags,
        }


@dataclass
class ThreatActor:
    """A threat actor profile."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    aliases: List[str] = field(default_factory=list)
    description: str = ""
    motivation: str = ""
    sophistication: str = "intermediate"
    threat_types: List[ThreatType] = field(default_factory=list)
    target_sectors: List[str] = field(default_factory=list)
    target_regions: List[str] = field(default_factory=list)
    ttps: List[str] = field(default_factory=list)  # MITRE ATT&CK TTPs
    associated_iocs: List[str] = field(default_factory=list)
    first_seen: datetime = field(default_factory=datetime.now)
    last_activity: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "aliases": self.aliases,
            "motivation": self.motivation,
            "sophistication": self.sophistication,
            "threat_types": [t.value for t in self.threat_types],
            "target_sectors": self.target_sectors,
        }


@dataclass
class ThreatAlert:
    """A threat alert."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    description: str = ""
    severity: ThreatSeverity = ThreatSeverity.MEDIUM
    threat_type: ThreatType = ThreatType.OTHER
    status: AlertStatus = AlertStatus.NEW
    matched_iocs: List[str] = field(default_factory=list)
    affected_assets: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    assigned_to: Optional[str] = None
    resolution: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "severity": self.severity.value,
            "threat_type": self.threat_type.value,
            "status": self.status.value,
            "matched_iocs": len(self.matched_iocs),
            "created_at": self.created_at.isoformat(),
        }


@dataclass
class HuntingRule:
    """A threat hunting rule."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    rule_type: str = "yara"  # yara, sigma, custom
    rule_content: str = ""
    threat_types: List[ThreatType] = field(default_factory=list)
    severity: ThreatSeverity = ThreatSeverity.MEDIUM
    is_active: bool = True
    match_count: int = 0
    last_match: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "rule_type": self.rule_type,
            "severity": self.severity.value,
            "is_active": self.is_active,
            "match_count": self.match_count,
        }


class FeedAggregator:
    """Aggregates threat intelligence from multiple feeds."""

    def __init__(self):
        self._feeds: Dict[str, ThreatFeed] = {}
        self._initialize_sample_feeds()

    def _initialize_sample_feeds(self):
        """Initialize with sample threat feeds."""
        feeds = [
            ThreatFeed(
                name="AlienVault OTX",
                url="https://otx.alienvault.com/api/v1/pulses",
                feed_type=FeedType.JSON,
                provider="AlienVault",
                ioc_count=50000,
            ),
            ThreatFeed(
                name="Abuse.ch URLhaus",
                url="https://urlhaus.abuse.ch/api/",
                feed_type=FeedType.JSON,
                provider="Abuse.ch",
                ioc_count=30000,
            ),
            ThreatFeed(
                name="MISP Community",
                url="https://misp.community/feed",
                feed_type=FeedType.MISP,
                provider="MISP Project",
                ioc_count=75000,
            ),
        ]

        for feed in feeds:
            self._feeds[feed.id] = feed

    def add_feed(self, feed: ThreatFeed) -> ThreatFeed:
        """Add a threat feed."""
        self._feeds[feed.id] = feed
        return feed

    def get_feed(self, feed_id: str) -> Optional[ThreatFeed]:
        """Get a feed by ID."""
        return self._feeds.get(feed_id)

    def sync_feed(self, feed_id: str) -> Dict[str, Any]:
        """Sync a threat feed (simulated)."""
        feed = self._feeds.get(feed_id)
        if not feed:
            return {"error": "Feed not found"}

        # Simulate sync
        feed.last_sync = datetime.now()
        feed.ioc_count += 50  # New IOCs

        return {
            "feed_id": feed_id,
            "synced_at": feed.last_sync.isoformat(),
            "new_iocs": 50,
            "total_iocs": feed.ioc_count,
        }

    def get_all_feeds(self) -> List[ThreatFeed]:
        """Get all feeds."""
        return list(self._feeds.values())


class IOCTracker:
    """Tracks Indicators of Compromise."""

    def __init__(self):
        self._iocs: Dict[str, IOC] = {}
        self._by_type: Dict[IOCType, Set[str]] = {t: set() for t in IOCType}
        self._by_value: Dict[str, str] = {}  # value -> id
        self._initialize_sample_iocs()

    def _initialize_sample_iocs(self):
        """Initialize with sample IOCs."""
        sample_iocs = [
            IOC(
                ioc_type=IOCType.IP_ADDRESS,
                value="192.168.1.100",
                threat_types=[ThreatType.BOTNET],
                severity=ThreatSeverity.HIGH,
                tags=["c2", "botnet"],
            ),
            IOC(
                ioc_type=IOCType.DOMAIN,
                value="malicious-domain.example",
                threat_types=[ThreatType.PHISHING],
                severity=ThreatSeverity.MEDIUM,
                tags=["phishing", "credential-theft"],
            ),
            IOC(
                ioc_type=IOCType.FILE_HASH_SHA256,
                value="a" * 64,
                threat_types=[ThreatType.MALWARE],
                severity=ThreatSeverity.CRITICAL,
                tags=["ransomware", "encryption"],
            ),
        ]

        for ioc in sample_iocs:
            self.add_ioc(ioc)

    def add_ioc(self, ioc: IOC) -> IOC:
        """Add an IOC."""
        self._iocs[ioc.id] = ioc
        self._by_type[ioc.ioc_type].add(ioc.id)
        self._by_value[ioc.value] = ioc.id
        return ioc

    def get_ioc(self, ioc_id: str) -> Optional[IOC]:
        """Get an IOC by ID."""
        return self._iocs.get(ioc_id)

    def lookup(self, value: str) -> Optional[IOC]:
        """Look up an IOC by value."""
        ioc_id = self._by_value.get(value)
        return self._iocs.get(ioc_id) if ioc_id else None

    def search(
        self,
        ioc_type: Optional[IOCType] = None,
        threat_type: Optional[ThreatType] = None,
        severity: Optional[ThreatSeverity] = None,
        tags: Optional[List[str]] = None,
        limit: int = 100,
    ) -> List[IOC]:
        """Search IOCs."""
        results = []

        for ioc in self._iocs.values():
            if not ioc.is_active:
                continue

            if ioc_type and ioc.ioc_type != ioc_type:
                continue

            if threat_type and threat_type not in ioc.threat_types:
                continue

            if severity and ioc.severity != severity:
                continue

            if tags and not any(t in ioc.tags for t in tags):
                continue

            results.append(ioc)

        return results[:limit]

    def get_by_type(self, ioc_type: IOCType) -> List[IOC]:
        """Get IOCs by type."""
        return [
            self._iocs[ioc_id]
            for ioc_id in self._by_type.get(ioc_type, set())
        ]


class ThreatCorrelator:
    """Correlates threats with system vulnerabilities."""

    def __init__(self, ioc_tracker: IOCTracker):
        self._ioc_tracker = ioc_tracker

    def correlate_with_vulnerabilities(
        self,
        vulnerabilities: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """Correlate threats with known vulnerabilities."""
        correlations = []

        for vuln in vulnerabilities:
            cve_id = vuln.get("cve_id", "")

            # Check if any IOCs reference this vulnerability
            related_iocs = [
                ioc for ioc in self._ioc_tracker._iocs.values()
                if cve_id in str(ioc.context) or
                   ThreatType.EXPLOIT in ioc.threat_types
            ]

            if related_iocs:
                correlations.append({
                    "vulnerability": cve_id,
                    "related_iocs": [ioc.to_dict() for ioc in related_iocs],
                    "risk_level": "high" if len(related_iocs) > 2 else "medium",
                    "recommendation": "Prioritize patching - active exploitation detected",
                })

        return correlations

    def correlate_network_traffic(
        self,
        connections: List[Dict[str, str]],
    ) -> List[ThreatAlert]:
        """Correlate network traffic with IOCs."""
        alerts = []

        for conn in connections:
            ip = conn.get("ip", "")
            domain = conn.get("domain", "")

            # Check IP
            if ip:
                ioc = self._ioc_tracker.lookup(ip)
                if ioc:
                    alerts.append(ThreatAlert(
                        title=f"Malicious IP Detected: {ip}",
                        description=f"Connection to known malicious IP",
                        severity=ioc.severity,
                        threat_type=ioc.threat_types[0] if ioc.threat_types else ThreatType.OTHER,
                        matched_iocs=[ioc.id],
                    ))

            # Check domain
            if domain:
                ioc = self._ioc_tracker.lookup(domain)
                if ioc:
                    alerts.append(ThreatAlert(
                        title=f"Malicious Domain Detected: {domain}",
                        description=f"Connection to known malicious domain",
                        severity=ioc.severity,
                        threat_type=ioc.threat_types[0] if ioc.threat_types else ThreatType.OTHER,
                        matched_iocs=[ioc.id],
                    ))

        return alerts


class ThreatHunter:
    """Automated threat hunting."""

    def __init__(self):
        self._rules: Dict[str, HuntingRule] = {}

    def add_rule(self, rule: HuntingRule) -> HuntingRule:
        """Add a hunting rule."""
        self._rules[rule.id] = rule
        return rule

    def hunt(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Run threat hunting against data."""
        matches = []

        for rule in self._rules.values():
            if not rule.is_active:
                continue

            # Simulate rule matching
            if self._match_rule(rule, data):
                rule.match_count += 1
                rule.last_match = datetime.now()

                matches.append({
                    "rule_id": rule.id,
                    "rule_name": rule.name,
                    "severity": rule.severity.value,
                    "matched_at": datetime.now().isoformat(),
                })

        return matches

    def _match_rule(self, rule: HuntingRule, data: Dict[str, Any]) -> bool:
        """Check if data matches a rule (simplified)."""
        # In production, this would use YARA/Sigma engines
        return False


class STIXTAXIIHandler:
    """Handles STIX/TAXII intelligence sharing."""

    def export_stix_bundle(self, iocs: List[IOC]) -> Dict[str, Any]:
        """Export IOCs as a STIX 2.1 bundle."""
        return {
            "type": "bundle",
            "id": f"bundle--{uuid.uuid4()}",
            "objects": [ioc.to_stix() for ioc in iocs],
        }

    def import_stix_bundle(self, bundle: Dict[str, Any]) -> List[IOC]:
        """Import IOCs from a STIX bundle."""
        iocs = []

        for obj in bundle.get("objects", []):
            if obj.get("type") == "indicator":
                # Parse STIX indicator to IOC
                ioc = IOC(
                    value=obj.get("pattern", ""),
                    tags=obj.get("labels", []),
                    first_seen=datetime.fromisoformat(
                        obj.get("created", datetime.now().isoformat())
                    ),
                )
                iocs.append(ioc)

        return iocs


class ThreatIntelligenceEngine:
    """
    Main threat intelligence engine.

    Features:
    - Feed aggregation from multiple sources
    - IOC tracking and lookup
    - Threat correlation with vulnerabilities
    - Automated threat hunting
    - STIX/TAXII intelligence sharing
    """

    def __init__(self):
        self.feeds = FeedAggregator()
        self.iocs = IOCTracker()
        self.correlator = ThreatCorrelator(self.iocs)
        self.hunter = ThreatHunter()
        self.stix_handler = STIXTAXIIHandler()
        self._alerts: Dict[str, ThreatAlert] = {}
        self._actors: Dict[str, ThreatActor] = {}

    def add_ioc(
        self,
        ioc_type: IOCType,
        value: str,
        threat_types: List[ThreatType],
        severity: ThreatSeverity,
        tags: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Add an IOC to the tracker."""
        ioc = IOC(
            ioc_type=ioc_type,
            value=value,
            threat_types=threat_types,
            severity=severity,
            tags=tags or [],
        )
        self.iocs.add_ioc(ioc)
        return ioc.to_dict()

    def lookup_ioc(self, value: str) -> Optional[Dict[str, Any]]:
        """Look up an IOC by value."""
        ioc = self.iocs.lookup(value)
        return ioc.to_dict() if ioc else None

    def check_indicators(
        self,
        indicators: List[str],
    ) -> Dict[str, Any]:
        """Check multiple indicators against the IOC database."""
        results = {
            "checked": len(indicators),
            "matches": [],
            "clean": [],
        }

        for indicator in indicators:
            ioc = self.iocs.lookup(indicator)
            if ioc:
                results["matches"].append({
                    "indicator": indicator,
                    "ioc": ioc.to_dict(),
                })
            else:
                results["clean"].append(indicator)

        return results

    def correlate_with_system(
        self,
        vulnerabilities: List[Dict[str, Any]],
        network_connections: List[Dict[str, str]],
    ) -> Dict[str, Any]:
        """Correlate threat intel with system state."""
        vuln_correlations = self.correlator.correlate_with_vulnerabilities(
            vulnerabilities
        )
        network_alerts = self.correlator.correlate_network_traffic(
            network_connections
        )

        # Store alerts
        for alert in network_alerts:
            self._alerts[alert.id] = alert

        return {
            "vulnerability_correlations": vuln_correlations,
            "network_alerts": [a.to_dict() for a in network_alerts],
            "total_alerts": len(network_alerts),
        }

    def export_intelligence(
        self,
        ioc_type: Optional[IOCType] = None,
        format: str = "stix",
    ) -> Dict[str, Any]:
        """Export threat intelligence."""
        iocs = self.iocs.search(ioc_type=ioc_type)

        if format == "stix":
            return self.stix_handler.export_stix_bundle(iocs)
        else:
            return {"iocs": [ioc.to_dict() for ioc in iocs]}

    def get_threat_summary(self) -> Dict[str, Any]:
        """Get threat intelligence summary."""
        all_iocs = list(self.iocs._iocs.values())

        return {
            "total_iocs": len(all_iocs),
            "active_iocs": len([i for i in all_iocs if i.is_active]),
            "by_severity": {
                sev.value: len([i for i in all_iocs if i.severity == sev])
                for sev in ThreatSeverity
            },
            "by_type": {
                t.value: len([i for i in all_iocs if i.ioc_type == t])
                for t in IOCType
            },
            "active_feeds": len([f for f in self.feeds._feeds.values() if f.is_active]),
            "total_alerts": len(self._alerts),
            "open_alerts": len([
                a for a in self._alerts.values()
                if a.status in [AlertStatus.NEW, AlertStatus.INVESTIGATING]
            ]),
        }


# Global instance
threat_intelligence_engine = ThreatIntelligenceEngine()
