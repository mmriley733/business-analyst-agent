"""
Threat Intelligence Integration
Owner: Vera (MCP Security Agent)

Integrate with threat intelligence feeds to proactively identify emerging
security risks with IOC tracking, STIX/TAXII sharing, and threat hunting.
"""

from .engine import (
    ThreatIntelligenceEngine,
    ThreatType,
    IOCType,
    ThreatSeverity,
    AlertStatus,
    FeedType,
    ThreatFeed,
    IOC,
    ThreatActor,
    ThreatAlert,
    HuntingRule,
    FeedAggregator,
    IOCTracker,
    ThreatCorrelator,
    ThreatHunter,
    STIXTAXIIHandler,
    threat_intelligence_engine,
)

__all__ = [
    "ThreatIntelligenceEngine",
    "ThreatType",
    "IOCType",
    "ThreatSeverity",
    "AlertStatus",
    "FeedType",
    "ThreatFeed",
    "IOC",
    "ThreatActor",
    "ThreatAlert",
    "HuntingRule",
    "FeedAggregator",
    "IOCTracker",
    "ThreatCorrelator",
    "ThreatHunter",
    "STIXTAXIIHandler",
    "threat_intelligence_engine",
]
